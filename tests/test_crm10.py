"""CRM R10. SQLite descartável e sessões sintéticas, inclusive entre processos."""
import http.client
import json
import multiprocessing
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app


@contextmanager
def servidor(caminho):
    db = app.Banco("", caminho=caminho, producao=False)
    with patch.multiple(app, BANCO=db, EMAILS_AUTORIZADOS="fixture@example.invalid",
                        PRODUCAO=False, DATABASE_URL="", SEGREDO="teste-local"), \
            ThreadingHTTPServer(("127.0.0.1", 0), app.App) as httpd:
        t = threading.Thread(target=httpd.serve_forever, args=(0.02,))
        t.start()
        try:
            yield httpd.server_port
        finally:
            httpd.shutdown()
            t.join()


def enviar(porta, chave="r10-op-1", rota="/api/conversas", **extras):
    token = app.criar_sessao("fixture@example.invalid")
    corpo = dict(nome="Fixture", palavra_chave="SIMULAR", chave_idempotencia=chave)
    with closing(http.client.HTTPConnection("127.0.0.1", porta, timeout=8)) as conn:
        conn.request("POST", rota, json.dumps({**corpo, **extras}), {
            "Content-Type": "application/json", "Cookie": f"sessao={token}",
            "X-CSRF": app.csrf_da_sessao(token)})
        r = conn.getresponse()
        return r.status, json.loads(r.read())


def processo(caminho, barreira, fila, segunda):
    with servidor(caminho) as porta:
        for chave in ("mesma", segunda):
            barreira.wait(timeout=8)
            status, dados = enviar(porta, chave)
            fila.put((chave, status, dados["conversa"]["id"]))


class TestCRM10(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.db = str(Path(pasta.name) / "crm.db")

    def test_reenvio_apos_reinicio_e_edicao(self):
        with servidor(self.db) as porta:
            primeira = enviar(porta)[1]["conversa"]
        with servidor(self.db) as porta:
            self.assertEqual(enviar(porta, "intrusa", "/api/conversas/atualizar",
                                    id=primeira["id"], nome="Editado",
                                    assinatura_criacao="falsa")[0], 200)
            status, resposta = enviar(porta)
            self.assertEqual(status, 200)
            self.assertTrue(resposta["duplicado_evitado"])
            self.assertEqual(resposta["conversa"]["id"], primeira["id"])
            self.assertEqual(resposta["conversa"]["nome"], "Editado")
            self.assertEqual(len(resposta["conversa"]["historico"]), 2)
            self.assertEqual(enviar(porta, nome="Outra operação")[0], 409)
            self.assertEqual(enviar(porta, cpf="bloqueado")[0], 400)
            self.assertEqual(len(app.BANCO.get("estado", {})["conversas"]), 1)

    def test_threads_isolamento_e_nova_intencao(self):
        with servidor(self.db) as porta, ThreadPoolExecutor(4) as pool:
            respostas = list(pool.map(lambda _: enviar(porta), range(4)))
            self.assertEqual([s for s, _ in respostas], [200] * 4)
            self.assertEqual(sum(d["duplicado_evitado"] for _, d in respostas), 3)
            self.assertEqual(len({d["conversa"]["id"] for _, d in respostas}), 1)
            teste = enviar(porta, rota="/api/conversas/teste")[1]["conversa"]
            self.assertTrue(teste["teste"])
            lista = enviar(porta, "r10-op-2")[1]["estado"]["conversas"]
            self.assertEqual(len({c["id"] for c in lista}), 3)
            self.assertEqual(sum(not c["teste"] for c in lista), 2)
            for invalida in ("", "a" * 81, 42, ["x"]):
                self.assertEqual(enviar(porta, invalida)[0], 400)

    def test_dois_processos_mesma_e_distintas(self):
        ctx = multiprocessing.get_context("spawn")
        fila, barreira = ctx.Queue(), ctx.Barrier(2)
        processos = [ctx.Process(target=processo, args=(self.db, barreira, fila, k))
                     for k in ("outra-a", "outra-b")]
        for p in processos:
            p.start()
        for p in processos:
            p.join(20)
            if p.is_alive():
                p.terminate()
                p.join()
            self.assertEqual(p.exitcode, 0)
        resultados = [fila.get(timeout=2) for _ in range(4)]
        self.assertTrue(all(s == 200 for _, s, _ in resultados))
        self.assertEqual(len({i for k, _, i in resultados if k == "mesma"}), 1)
        db = app.Banco("", caminho=self.db, producao=False)
        salvas = db.get("estado", {})["conversas"]
        self.assertCountEqual([c["chave_idempotencia"] for c in salvas],
                              ["mesma", "outra-a", "outra-b"])
