import http.client
import json
from pathlib import Path
import secrets
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import app
import estrategia


class EstrategiaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        banco = app.Banco("", caminho=str(Path(temp.name)/"teste.db"))
        config = patch.multiple(app, BANCO=banco, SEGREDO=secrets.token_hex(32),
                                EMAILS_AUTORIZADOS="teste@example.invalid")
        config.start()
        cls.addClassCleanup(config.stop)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        cls.token = app.criar_sessao(app.EMAILS_AUTORIZADOS)

    def setUp(self):
        app.BANCO.set("estado", app.estado_padrao())

    def post(self, rota, dados, esperado=200, csrf=True):
        con = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            con.request("POST", "/api/estrategia/"+rota, json.dumps(dados), {
                "Cookie": "sessao="+self.token, "Content-Type": "application/json",
                "X-CSRF": app.csrf_da_sessao(self.token) if csrf else ""})
            r = con.getresponse()
            j = json.loads(r.read())
            self.assertEqual(r.status, esperado, j.get("error"))
            return j
        finally:
            con.close()

    def test_perfil_e_validacao(self):
        self.post("perfil", estrategia.PADRAO, 403, csrf=False)
        for k in estrategia.PADRAO:
            self.post("perfil", dict(estrategia.PADRAO, **{k: " "}), 400)
        self.post("perfil", dict(estrategia.PADRAO, promessa="Aprovação garantida"), 400)
        self.post("perfil", dict(estrategia.PADRAO, nome="C.R.E.C.I"), 400)
        dados = dict(estrategia.PADRAO, publico="Casais", pilares="Visita\nTrajeto")
        self.post("perfil", dados)
        self.assertEqual(estrategia.perfil(app.BANCO.get("estado", {})), dados)

    def test_preserva_publico_especifico_e_mostra_gancho_final(self):
        e = app.normalizar_estado({"oficina": {"publico":"Público da rodada"},
                                  "marca":{"publico":"Público da marca"}})
        estrategia.salvar(e, dict(estrategia.perfil(e), foco="Primeiro imóvel"))
        self.assertEqual(e["oficina"]["publico"], "Público da rodada")
        itens = app.calendario_itens(e)
        biblia = app.carregar_base()["biblia"]
        for k, opcoes in estrategia.opcoes(itens, biblia).items():
            lote = estrategia.semana(e, itens, biblia, k)
            self.assertEqual([p["titulo"] for p in lote], [o["gancho"] for o in opcoes])

    def test_semana_atomica_e_sem_agendamento(self):
        estado = app.estado_padrao()
        estado["oficina"] = {"proibicoes": "metrô"}
        app.BANCO.set("estado", estado)
        self.post("semana", {"semana":"2027-W01"}, 400)
        self.assertFalse(app.BANCO.get("estado", {})["pecas"])
        estado["oficina"]["proibicoes"] = ""
        app.BANCO.set("estado", estado)
        self.post("perfil", estrategia.PADRAO)
        final = self.post("semana", {"semana":"2027-W01"})["estado"]
        self.assertEqual(len({p["calendario_id"] for p in final["pecas"]}), 5)
        self.assertTrue(all(p["status"] == "rascunho" and not p["data"] and
                            not p["creci_na_peca"] and not p["exportavel"] for p in final["pecas"]))
        self.assertEqual(final["calendario"], estado["calendario"])
        self.post("semana", {"semana":"2027-W01"}, 400)

    def test_acervo_e_reprogramacao(self):
        e = app.normalizar_estado({})
        e["calendario"]["itens"]["AF-004"] = {"data_planejada":"2027-02-01"}
        itens = app.calendario_itens(e)
        self.assertNotIn("AF-004", [p["id"] for p in estrategia.semanas(itens)["2027-W01"]])
        b = app.carregar_base()["biblia"]
        self.assertEqual(set(estrategia.APOIO), {x["id"] for x in itens})
        self.assertTrue(set(estrategia.APOIO.values()) <= {x["ID"] for x in b})
        for k in estrategia.semanas(itens):
            lote = estrategia.semana(e, itens, b, k)
            self.assertEqual(len(lote), 5)
            for p in lote:
                self.assertIn("Bíblia CA-", p["referencias"][1])
                self.assertFalse(app.avaliar_compliance(p)["bloqueios"])

    def test_fontes_e_limites(self):
        for tipo, ref in [("PDF","Guia.pdf • pág. 1"), ("Texto","Nota"), ("URL","https://example.org/guia")]:
            dados = dict(tipo=tipo, referencia=ref, trecho="Compare os trajetos antes de visitar.")
            p = self.post("fonte", dados)["estado"]["pecas"][-1]
            self.assertIn(ref, p["roteiro"])
            self.assertIn(dados["trecho"], p["roteiro"])
            self.assertIn("apenas", p["direcao"])
            self.post("fonte", dados, 400)
        for trecho in ["", "A"*1501, "Compre com aprovação garantida.", "Meu registro é C.R.E.C.I."]:
            self.post("fonte", dict(dados, trecho=trecho), 400)
        for ref in ["javascript:alert(1)", "https://example.org/?q=x", "https://nome@example.org"]:
            self.post("fonte", dict(dados, referencia=ref), 400)

    def test_preview_exige_confirmacao_e_versao_atual(self):
        original = self.post("fonte", dict(tipo="Texto", referencia="Nota",
                                           trecho="Confira a planta antes de visitar."))["estado"]["pecas"][0]
        dados = dict(id=original["id"], titulo="Minha visita", roteiro="Confira a planta.")
        token = self.post("preview", dados)["token"]
        self.post("refinar", dict(dados, token=token), 400)
        self.post("refinar", dict(dados, token=token, confirmar=True, titulo="Outro"), 400)
        e = app.BANCO.get("estado", {})
        self.assertEqual(e["pecas"], [original])
        e["pecas"][0]["titulo"] = "Outra aba"
        app.BANCO.set("estado", e)
        self.post("refinar", dict(dados, token=token, confirmar=True), 400)
        self.assertEqual(e, app.BANCO.get("estado", {}))
