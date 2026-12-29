import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("PLATAFORMA_SEGREDO", "segredo-de-teste-com-mais-de-32-caracteres!!")
os.environ.setdefault("GOOGLE_CLIENT_ID", "cliente-teste")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "segredo-google-teste")
os.environ.setdefault(
    "GOOGLE_REDIRECT_URI",
    "https://plataforma.andrefernandescorretor.com.br/auth/google/callback")
os.environ.setdefault("EMAILS_AUTORIZADOS", "andre@exemplo.com")
import app  # noqa: E402

BASE = Path(__file__).parent.parent
JS = (BASE / "static/app.js").read_text(encoding="utf-8")
CSS = (BASE / "static/style.css").read_text(encoding="utf-8")
HTML = (BASE / "static/index.html").read_text(encoding="utf-8")


class TestInterfaceFechamento(unittest.TestCase):
    def test_botoes_criticos_disabled_com_feedback(self):
        for termo in ("acaoCritica", "emAndamento", "botao.disabled = true",
                      'setAttribute("aria-busy", "true")', "Criando teste CRM…",
                      "Provando backup…", "Exportando…", "Aprovando…",
                      "protegerFormulario", "Salvando rascunho…",
                      "Registrando conversa…", "Sincronizando lote…",
                      "chave_idempotencia: \"crm-teste-fluxo-v1\""):
            self.assertIn(termo, JS)
        self.assertIn("button.ocupado", CSS)

    def test_paulista_reconhecivel_sem_ativo_de_terceiro(self):
        for termo in ("paulista-cena", "MASP", "AV. PAULISTA", "#C1272D"):
            self.assertIn(termo, JS)
            self.assertIn(termo, HTML)
        # Antena treliçada, torres com janelas e faixa/faixas da avenida.
        self.assertIn("M560 290 L596 42 L632 290", JS)
        self.assertIn("janelas-paulista", JS)
        self.assertIn("stroke-dasharray", JS)
        self.assertNotIn("http://", JS.split("cenaPaulista")[1].split("renderHoje")[0])
        self.assertNotIn("<img", JS.split("cenaPaulista")[1].split("renderHoje")[0])

    def test_galeria_lote_94_retomavel_sem_original(self):
        for termo in ("galeria-lote-v1", "Retomar lote pendente",
                      "Checkpoint do lote", "Limpar checkpoint",
                      "já sincronizado(s) no servidor serão pulados",
                      "só os erros e pendentes reenviam",
                      "nunca o original", "slice(0, 94)"):
            self.assertIn(termo, JS)
        # Checkpoint guarda só metadados: nenhum base64 dentro dele.
        trecho = JS.split("const CHAVE_LOTE")[1].split("cardConversa")[0]
        self.assertNotIn("imagem_base64: cp", trecho)
        self.assertIn("tamanho: a.size", trecho)
        self.assertIn("status: \"pendente\"", trecho)

    def test_marca_dagua_e_creci_preservados(self):
        self.assertIn("@Afernandescorretor", JS)
        self.assertIn("nunca automaticamente", JS)
        svg = app.arte_pagina_svg(app.peca_p2_001(), 0).decode()
        self.assertIn("@Afernandescorretor", svg)
        self.assertNotIn("CRECI", svg)


class TestCrmTesteIdempotente(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.banco_original = app.BANCO
        app.BANCO = app.Banco("", caminho=str(Path(cls.tmp.name) / "t.db"))
        app.BANCO.set("estado", app.estado_padrao())
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()
        cls.token = app.criar_sessao("andre@exemplo.com")
        cls.csrf = app.csrf_da_sessao(cls.token)

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        app.BANCO = cls.banco_original
        cls.tmp.cleanup()

    def post(self, path, body):
        conn = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=10)
        conn.request("POST", path, json.dumps(body), {
            "Content-Type": "application/json", "X-CSRF": self.csrf,
            "Cookie": f"sessao={self.token}", "Host": "127.0.0.1"})
        r = conn.getresponse()
        dados = json.loads(r.read() or b"{}")
        conn.close()
        return r.status, dados

    def test_clique_duplicado_crm_teste_nao_duplica(self):
        corpo = {"nome": "Fluxo CRM", "palavra_chave": "TESTE",
                 "canal": "teste isolado", "etapa": "recepcao",
                 "chave_idempotencia": "crm-teste-fluxo-v1"}
        s1, j1 = self.post("/api/conversas/teste", corpo)
        s2, j2 = self.post("/api/conversas/teste", corpo)
        # Outra aba sem chave também não duplica o teste canônico.
        s3, j3 = self.post("/api/conversas/teste",
                           {k: v for k, v in corpo.items()
                            if k != "chave_idempotencia"})
        self.assertEqual((s1, s2, s3), (200, 200, 200))
        self.assertTrue(j2["duplicado_evitado"])
        self.assertTrue(j3["duplicado_evitado"])
        testes = [c for c in j3["estado"]["conversas"] if c["teste"]]
        self.assertEqual(len(testes), 1)
        self.assertEqual(testes[0]["chave_idempotencia"], "crm-teste-fluxo-v1")


if __name__ == "__main__":
    unittest.main()
