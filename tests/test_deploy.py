import http.client
import json
import secrets
import socket
import sys
import tempfile
import time
import unittest
from http.server import ThreadingHTTPServer
from threading import Event, Thread
from unittest.mock import MagicMock, patch

import app


class DeployTest(unittest.TestCase):
    def setUp(self):
        self.pg = MagicMock()
        for config in (patch.dict(sys.modules, {"psycopg": self.pg}),
                       patch.multiple(app, DATABASE_URL="postgresql://teste@localhost/falso",
                                      PRODUCAO=False, PORT=0, BANCO=None, BANCO_ERRO="", _sonda=None)):
            config.start()
            self.addCleanup(config.stop)

    def test_prazos_postgres(self):
        c = self.pg.connect.return_value.__enter__.return_value
        c.execute.return_value.fetchone.return_value = (app.SCHEMA_VERSAO,)
        banco = app.Banco(app.DATABASE_URL, producao=True)
        for verificar in (False, True):
            if verificar:
                self.assertTrue(banco.saude()["ok"])
            self.pg.connect.assert_called_once_with(app.DATABASE_URL, connect_timeout=2)
            self.assertEqual(c.execute.call_args_list[0].args, ("SET LOCAL statement_timeout = 1500",))
            self.pg.reset_mock()

    def test_porta_log_degradacao_e_recuperacao(self):
        entrou, liberar = Event(), Event()
        eventos = []

        def servidor(*args):
            self.http = ThreadingHTTPServer(*args)
            eventos.append(self.http.socket.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN))
            return self.http

        def lento(*args, **kwargs):
            eventos.append("postgres")
            entrou.set()
            liberar.wait(5)
            raise OSError("detalhe interno")

        def verificar(codigo):
            cliente = http.client.HTTPConnection("127.0.0.1", self.http.server_port, timeout=2)
            inicio = time.monotonic()
            try:
                cliente.request("GET", "/healthz")
                resposta = cliente.getresponse()
                dados = json.loads(resposta.read())
                self.assertLess(time.monotonic() - inicio, 1)
                self.assertEqual(resposta.status, codigo)
                self.assertEqual(dados["ok"], codigo == 200)
                self.assertEqual(dados["infraestrutura_pendente"], codigo == 503)
                self.assertNotIn("detalhe interno", str(dados))
            finally:
                cliente.close()

        self.pg.connect.side_effect = lento
        with patch.object(app, "ThreadingHTTPServer", servidor), patch.object(
                app, "print", lambda msg, flush: eventos.append((msg, flush)), create=True):
            thread = Thread(target=app.main, daemon=True)
            thread.start()
            try:
                self.assertTrue(entrou.wait(2))
                self.assertEqual(eventos, [1, (f"Plataforma escutando em 127.0.0.1:{self.http.server_port} producao=False", True), "postgres"])
                verificar(503)
                verificar(503)
                self.assertEqual(self.pg.connect.call_count, 1)
                liberar.set()
                app._sonda.result(2)
                verificar(503)
                self.pg.connect.side_effect = None
                c = self.pg.connect.return_value.__enter__.return_value
                c.execute.return_value.fetchone.return_value = (app.SCHEMA_VERSAO,)
                verificar(200)
                liberar.clear()
                self.pg.connect.side_effect = lento
                verificar(503)
            finally:
                liberar.set()
                if hasattr(self, "http"):
                    self.http.shutdown()
                thread.join(2)


class CalendarioTest(unittest.TestCase):
    dono = "titular@example.invalid"
    outro = "outro@example.invalid"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        banco = app.Banco("", caminho=temp.name + "/teste.db", producao=False)
        config = patch.multiple(app, BANCO=banco, SEGREDO=secrets.token_hex(32),
                                EMAIL_ANDRE=self.dono, PUBLIC_HOST="", PRODUCAO=False,
                                EMAILS_AUTORIZADOS=self.dono + "," + self.outro)
        config.start()
        self.addCleanup(config.stop)
        estado = app.estado_padrao()
        estado["pecas"] = [dict(id="p1", titulo="Visita ao bairro", calendario_id="AF-001",
                                status="rascunho", origem="calendario-90")]
        banco.set("estado", app.normalizar_estado(estado))
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)

    def post(self, ator, rota, codigo, **dados):
        token = app.criar_sessao(ator)
        c = http.client.HTTPConnection("127.0.0.1", self.http.server_port, timeout=3)
        try:
            c.request("POST", "/api/" + rota, json.dumps(dados), {
                "Cookie": "sessao=" + token, "Content-Type": "application/json",
                "X-CSRF": app.csrf_da_sessao(token)})
            r = c.getresponse()
            self.assertEqual(r.status, codigo, r.read()[:200])
        finally:
            c.close()

    def test_sem_aprovacao_em_bloco_ou_status_forjado(self):
        for acao in ("aprovar", "publicar"):
            self.post(self.dono, "calendario/" + acao, 403, aprovado=True)
        for status in app.STATUS_DERIVADOS:
            self.post(self.dono, "calendario/atualizar", 422, id="AF-001", status_calendario=status)
        with patch.object(app, "EMAIL_ANDRE", ""):
            self.post(self.dono, "pecas/status", 403, id="p1", status="aprovada")
        self.post(self.outro, "pecas/status", 403, id="p1", status="aprovada", aprovado_por=self.dono)
        self.post(self.dono, "pecas/status", 403, id="p1", status="publicada", publicado_manual=True)

    def test_decisao_individual_nao_transferivel(self):
        self.post(self.dono, "pecas/status", 200, id="p1", status="aprovada")
        estado = app.BANCO.get("estado", {})
        peca = estado["pecas"][0]
        self.assertFalse(estado["calendario"]["aprovado"])
        base = {"esteira": [{"ID": i, "Gancho": peca["titulo"]} for i in ("AF-001", "AF-002")]}
        self.assertEqual([i["status_calendario"] for i in app.calendario_itens(estado, base)],
                         ["aprovado", "planejado"])
        self.post(self.outro, "pecas/status", 403, id="p1", status="publicada", publicado_manual=True)
        self.post(self.dono, "calendario/atualizar", 422, id="AF-001", status_calendario="aprovado")
        estado["calendario"]["itens"]["AF-001"] = {"status_calendario": "publicado"}
        peca.update(titulo="Outra versão", exportado_em="antigo")
        self.assertEqual(app.calendario_itens(estado, base)[0]["status_calendario"], "rascunho")
        self.post(self.dono, "pecas/atualizar", 200, id="p1", campos={"calendario_id": "AF-002"})
        nova = app.BANCO.get("estado", {})["pecas"][0]
        self.assertEqual((nova["calendario_id"], nova["status"]), ("AF-002", "rascunho"))
        self.assertFalse(app._aprovacao_do_item(nova))

    def test_lote_autonomo_exige_titular_e_versao_integra(self):
        estado = app.estado_padrao()
        estado["pecas"] = [app.peca_p2_001()]
        app.BANCO.set("estado", app.normalizar_estado(estado))
        alvo = {"id": "p2-001"}
        self.post(self.outro, "pecas/status", 403, **alvo, status="aprovada", aprovado_por=self.dono)
        self.post(self.dono, "pecas/exportar", 403, **alvo)
        self.post(self.dono, "pecas/status", 200, **alvo, status="aprovada")
        self.post(self.dono, "pecas/exportar", 200, **alvo)
        estado = app.BANCO.get("estado", {})
        estado["pecas"][0]["paginas"][-1]["texto"] = "Página trocada"
        app.BANCO.set("estado", estado)
        self.post(self.dono, "pecas/exportar", 403, **alvo)
        self.post(self.dono, "pecas/status", 403, **alvo, status="agendada")
        self.post(self.dono, "pecas/atualizar", 200, **alvo, campos={"data": "2027-01-01"})
        self.assertEqual(app.BANCO.get("estado", {})["pecas"][0]["status"], "rascunho")
        self.post(self.dono, "pecas/exportar", 403, **alvo)
