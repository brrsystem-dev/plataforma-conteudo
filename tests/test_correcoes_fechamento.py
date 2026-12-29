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

    def test_galeria_lote_95_retomavel_sem_original(self):
        for termo in ("galeria-lote-v1", "Retomar lote pendente",
                      "Checkpoint do lote", "Limpar checkpoint",
                      "Só arquivos idênticos já sincronizados serão pulados",
                      "só os erros e pendentes reenviam",
                      "nunca o original", "slice(0, 95)"):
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

    def test_requisicoes_concorrentes(self):
        import time
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import patch

        criar = app.criar_conversa

        def lento(*args, **kwargs):
            time.sleep(.12)  # amplia a janela entre leitura e gravação
            return criar(*args, **kwargs)

        def enviar(chave):
            status, resposta = self.post("/api/conversas/teste", {
                "nome": "Concorrência", "palavra_chave": "TESTE", "chave_idempotencia": chave})
            self.assertEqual(status, 200)
            return resposta.get("duplicado_evitado", False)

        with patch.object(app, "criar_conversa", lento), ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(enviar, ("par-a", "par-a")), [True, False])
            self.assertEqual(list(pool.map(enviar, ("par-b", "par-c"))), [False, False])
        chaves = [c["chave_idempotencia"] for c in app.BANCO.get("estado", {})["conversas"]]
        self.assertCountEqual([c for c in chaves if c.startswith("par-")], ["par-a", "par-b", "par-c"])

    def test_retomada_nao_sobrescreve(self):
        import base64
        from io import BytesIO
        from PIL import Image

        def enviar(nome, cor):
            buf = BytesIO()
            Image.new("RGB", (5, 5), cor).save(buf, "PNG")
            item = {"arquivo": nome, "imagem_base64": base64.b64encode(buf.getvalue()).decode()}
            return self.post("/api/ativos/lote", {"itens": [item], "retomada": True})

        status, primeira = enviar("inicial.png", "blue")
        self.assertEqual(status, 200)
        status, segunda = enviar("INICIAL.PNG", "red")
        self.assertEqual(status, 400)
        self.assertIn("já sincronizado", segunda["erros"][0]["erro"])
        self.assertEqual(primeira["estado"]["ativos"], segunda["estado"]["ativos"])


class TestDezModelos(unittest.TestCase):
    def test_assinatura_e_arte(self):
        import xml.etree.ElementTree as ET
        import carrossel
        import oficina

        modelos = ["guia", "pergunta", *carrossel.MODELOS]
        self.assertEqual(len(set(modelos)), 10)
        for modelo in modelos:
            memoria = oficina.memoria(dict(tema="Apartamento", publico="Compradores",
                                           tom="direto", modelo=modelo))
            for p in oficina.planejar(memoria):
                for i in range(len(p["paginas"])):
                    arte = app.arte_pagina_svg(p, i)
                    self.assertEqual(arte, app.arte_pagina_svg(p, i))
                    self.assertNotIn(b"CRECI", arte)
                    raiz = ET.fromstring(arte)
                    self.assertFalse(raiz.findall(".//{*}image"))
                    marcas = [t for t in raiz.findall(".//{*}text") if t.text == "@Afernandescorretor"]
                    self.assertEqual(len(marcas), 1)
                    self.assertTrue(1180 <= int(marcas[0].get("y")) <= 1250)
                p["creci_na_peca"] = True
                self.assertIn(b"CRECI", app.arte_pagina_svg(p, 0))


if __name__ == "__main__":
    unittest.main()
