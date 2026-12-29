import base64
import http.client
import io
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


def png(cor=(32, 39, 34), tamanho=(900, 1100)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(buf, "PNG")
    return buf.getvalue()


class TestLimitesEArte(unittest.TestCase):
    def test_limite_seguro_94_neon(self):
        self.assertEqual(app.MAX_ATIVOS, 95)
        self.assertLessEqual(
            app.MAX_ATIVOS * app.MAX_MINIATURA_BYTES,
            app.MAX_MINIATURAS_TOTAL_BYTES + app.MAX_MINIATURA_BYTES)
        self.assertLessEqual(app.MAX_MINIATURAS_TOTAL_BYTES, 12_000_000)

    def test_arte_campea_limpa_cta_so_fechamento(self):
        peca = app.peca_p2_001()
        svgs = [app.arte_pagina_svg(peca, i).decode() for i in range(6)]
        self.assertTrue(all("width='1080' height='1350'" in x for x in svgs))
        self.assertTrue(all("polygon" in x for x in svgs))
        self.assertTrue(all("ENTRA. EU TE MOSTRO A CONTA" in x for x in svgs))
        self.assertEqual(sum("COMENTE SIMULAR" in x for x in svgs), 1)
        self.assertIn("COMENTE SIMULAR", svgs[-1])
        for svg in svgs:
            self.assertNotIn("CRECI", svg)
            self.assertNotIn("André Fernandes", svg)
            self.assertNotIn("R$", svg)
        self.assertGreater(len({x.split("fill='")[1].split("'")[0] for x in svgs}), 2)
        self.assertIn("Capa legível em miniatura", peca["arte"]["qualidade"])

    def test_css_larguras_alvo_e_sem_rolagem_horizontal(self):
        css = (Path(app.BASE) / "static" / "style.css").read_text(encoding="utf-8")
        for termo in ("overflow-x:hidden", "@media(max-width:900px)",
                      "@media(max-width:430px)", "@media(max-width:360px)",
                      "@media(min-width:1280px)", "minmax(min(280px,100%),1fr)",
                      ".progresso", "prefers-reduced-motion"):
            self.assertIn(termo, css)


class TestHttpPendencias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.banco_original = app.BANCO
        app.BANCO = app.Banco("", caminho=str(Path(cls.tmp.name) / "pendencias.db"))
        estado = app.estado_padrao()
        estado["pecas"].append(app.peca_p2_001())
        app.BANCO.set("estado", estado)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        token = app.criar_sessao("andre@exemplo.com")
        cls.sessao = f"sessao={token}"
        cls.csrf = app.csrf_da_sessao(token)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        app.BANCO = cls.banco_original
        cls.tmp.cleanup()

    def req(self, method, path, body=None, auth=True, csrf=True):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Host": "127.0.0.1"}
        if auth:
            headers["Cookie"] = self.sessao
        if body is not None:
            headers["Content-Type"] = "application/json"
            if csrf:
                headers["X-CSRF"] = self.csrf
            body = json.dumps(body)
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        data = resp.read()
        result = resp.status, dict(resp.getheaders()), data
        conn.close()
        return result

    def test_backup_isolado_autenticado_status_sem_sobrescrever(self):
        self.assertEqual(
            self.req("POST", "/api/backup/provar-isolado",
                     {"confirmar": True}, auth=False)[0], 401)
        self.assertEqual(
            self.req("POST", "/api/backup/provar-isolado",
                     {"confirmar": True}, csrf=False)[0], 403)
        antes = app.BANCO.get("estado", {})["pecas"][0]["titulo"]
        status, _, body = self.req(
            "POST", "/api/backup/provar-isolado", {"confirmar": True})
        self.assertEqual(status, 200)
        prova = json.loads(body)["prova"]
        self.assertTrue(prova["ok"])
        self.assertFalse(prova["producao_sobrescrita"])
        self.assertFalse(prova["segredo_exposto"])
        self.assertFalse(prova["download_gerado"])
        self.assertTrue(prova["p2_001_presente"])
        estado = app.BANCO.get("estado", {})
        self.assertEqual(estado["pecas"][0]["titulo"], antes)
        self.assertEqual(estado["ultima_prova_backup"]["checksum_prefixo"],
                         prova["checksum_prefixo"])
        status, _, body = self.req("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["estado"]["ultima_prova_backup"]["ok"], True)

    def test_lote_progresso_erros_rota_conhecida_e_anonimo_401(self):
        itens = [
            {"arquivo": "01-familia-reunida-entrada.png",
             "nome": "01-familia-reunida-entrada.png",
             "categoria": "familia-exata", "origem": "teste autorizado",
             "direitos_confirmados": True,
             "imagem_base64": base64.b64encode(png()).decode()},
            {"arquivo": "invalida.png", "nome": "invalida.png",
             "categoria": "autorizado", "direitos_confirmados": True,
             "imagem_base64": base64.b64encode(b"nao-e-imagem").decode()},
            {"arquivo": "02-familia-reunida-sofa.png",
             "nome": "02-familia-reunida-sofa.png",
             "categoria": "familia-exata", "origem": "teste autorizado",
             "direitos_confirmados": True,
             "imagem_base64": base64.b64encode(png((231, 183, 70))).decode()},
        ]
        self.assertEqual(
            self.req("POST", "/api/ativos/lote", {"itens": itens}, auth=False)[0], 401)
        status, _, body = self.req("POST", "/api/ativos/lote", {"itens": itens})
        self.assertEqual(status, 200)
        lote = json.loads(body)
        self.assertEqual(lote["processados"], 3)
        self.assertEqual(lote["sincronizados"], 2)
        self.assertEqual(len(lote["erros"]), 1)
        self.assertEqual(lote["erros"][0]["arquivo"], "invalida.png")
        self.assertEqual(lote["limites_ativos"]["limite_ativos"], 95)
        self.assertLessEqual(lote["limites_ativos"]["miniaturas_bytes"],
                             app.MAX_MINIATURAS_TOTAL_BYTES)
        ativo = lote["resultados"][0]
        rota = f"/api/ativos/{ativo['id']}/miniatura.webp"
        self.assertEqual(self.req("GET", rota, auth=False)[0], 401)
        status, headers, data = self.req("GET", rota)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["Content-Type"], "image/webp")
        self.assertTrue(data[:4] == b"RIFF" and data[8:12] == b"WEBP")
        # Rota placeholder conhecida também exige login.
        self.assertEqual(self.req("GET", "/api/imagens/0/miniatura.svg", auth=False)[0], 401)
        self.assertEqual(self.req("GET", "/api/imagens/0/miniatura.svg")[0], 200)
        # Reenviar mesmo arquivo atualiza, não duplica.
        status, _, body = self.req("POST", "/api/ativos/lote", {"itens": [itens[0]]})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["atualizados"], 1)

    def test_p2_001_detalhe_arte_e_exportacao_bloqueada(self):
        self.assertEqual(
            self.req("POST", "/api/pecas/exportar", {"id": "p2-001"})[0], 403)
        for pagina in range(6):
            status, headers, data = self.req(
                "GET", f"/api/pecas/p2-001/arte/{pagina}.svg")
            self.assertEqual(status, 200)
            self.assertEqual(headers["Content-Type"], "image/svg+xml")
            self.assertIn(b"1080", data)
        self.assertEqual(
            self.req("GET", "/api/pecas/p2-001/arte/0.svg", auth=False)[0], 401)


if __name__ == "__main__":
    unittest.main()
