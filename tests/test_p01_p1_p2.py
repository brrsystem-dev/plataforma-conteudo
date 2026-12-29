import base64
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("PLATAFORMA_SEGREDO", "segredo-de-teste-com-mais-de-32-caracteres!!")
os.environ.setdefault("GOOGLE_CLIENT_ID", "cliente-teste")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "segredo-google-teste")
os.environ.setdefault("GOOGLE_REDIRECT_URI",
                      "https://plataforma.andrefernandescorretor.com.br/auth/google/callback")
os.environ.setdefault("EMAILS_AUTORIZADOS", "andre@exemplo.com")
import app  # noqa: E402


def png_teste(largura=900, altura=1100):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (largura, altura), (32, 39, 34)).save(buf, "PNG")
    return buf.getvalue()


class TestBackupIsoladoEAtivos(unittest.TestCase):
    def test_backup_v2_checksum_ativos_e_prova_isolada(self):
        with tempfile.TemporaryDirectory() as tmp:
            banco = app.Banco("", caminho=str(Path(tmp) / "origem.db"), producao=False)
            estado = app.estado_padrao()
            estado["pecas"].append(app.peca_p2_001())
            bruto = png_teste()
            miniatura, largura, altura = app.gerar_miniatura_webp(bruto)
            self.assertLessEqual(max(largura, altura), 480)
            self.assertTrue(miniatura[:4] == b"RIFF" and miniatura[8:12] == b"WEBP")
            meta = {"id": "ativo-teste", "nome": "Ativo de teste", "categoria": "autorizado",
                    "direitos_confirmados": True,
                    "original_sha256": hashlib.sha256(bruto).hexdigest(),
                    "miniatura_largura": largura, "miniatura_altura": altura,
                    "miniatura_bytes": len(miniatura)}
            banco.salvar_ativo("ativo-teste", meta, miniatura)
            estado["ativos"] = [meta]
            banco.set("estado", estado)

            prova = app.provar_backup_isolado(banco)
            self.assertTrue(prova["ok"])
            self.assertTrue(prova["p2_001_presente"])
            self.assertTrue(prova["miniaturas_ok"])
            self.assertEqual(prova["ativos"], 1)

            backup = app.exportar_backup(banco)
            self.assertEqual(backup["formato"], "plataforma-conteudo-backup-v2")
            adulterado = json.loads(json.dumps(backup))
            adulterado["estado"]["pecas"][0]["titulo"] = "adulterado"
            destino = app.Banco("", caminho=str(Path(tmp) / "destino.db"), producao=False)
            with self.assertRaises(ValueError):
                app.restaurar_backup(destino, adulterado)
            restaurado = app.restaurar_backup(destino, backup)
            self.assertEqual(restaurado["pecas"][0]["id"], "p2-001")
            meta2, miniatura2 = destino.obter_ativo("ativo-teste")
            self.assertEqual(miniatura2, miniatura)
            self.assertEqual(meta2["nome"], "Ativo de teste")

    def test_miniatura_recusa_arquivo_invalido(self):
        with self.assertRaises(ValueError):
            app.gerar_miniatura_webp(b"nao-e-imagem")
        with self.assertRaises(ValueError):
            app.gerar_miniatura_webp(b"")


class TestComplianceBackend(unittest.TestCase):
    def bloqueios(self, peca, ativos=None):
        return app.avaliar_compliance(peca, ativos or [])["bloqueios"]

    def test_p2_001_sem_bloqueio_sem_numero(self):
        peca = app.peca_p2_001()
        self.assertEqual(len(peca["paginas"]), 6)
        self.assertEqual(peca["cta"], "SIMULAR")
        self.assertEqual(peca["status"], "rascunho")
        self.assertFalse(peca["exportavel"])
        self.assertEqual(self.bloqueios(peca), [])
        texto = app._texto_peca(peca)
        self.assertNotRegex(texto, r"R\$|\d+\s*%")

    def test_fonte_oferta_promessa(self):
        self.assertTrue(self.bloqueios(
            {"titulo": "Parcela de R$ 900 para você", "legenda": "SIMULAR", "cta": "SIMULAR"}))
        self.assertTrue(self.bloqueios(
            {"titulo": "Aprovação garantida no banco", "legenda": "CASA", "cta": "CASA"}))
        com_fonte = {"titulo": "Taxa oficial de 7% ao ano", "legenda": "CONTA", "cta": "CONTA",
                     "fonte_oficial": "Caixa, página oficial", "data_fonte": "2027-01-02",
                     "premissas": "Faixa e renda informadas na peça"}
        self.assertEqual(self.bloqueios(com_fonte), [])

    def test_depoimento_copia_faceless_gasto_avatar_direitos(self):
        self.assertTrue(self.bloqueios(
            {"titulo": "Depoimento de cliente que comprou", "legenda": "CASA", "cta": "CASA"}))
        self.assertTrue(self.bloqueios(
            {"titulo": "Vamos copiar exatamente esse post", "legenda": "CASA", "cta": "CASA"}))
        self.assertTrue(self.bloqueios(
            {"titulo": "Vídeo faceless da semana", "legenda": "CASA", "cta": "CASA",
             "faceless": True, "voz_licenciada": False}))
        self.assertEqual(self.bloqueios(
            {"titulo": "Vídeo faceless da semana", "legenda": "CASA", "cta": "CASA",
             "faceless": True, "voz_licenciada": True}), [])
        self.assertTrue(self.bloqueios(
            {"titulo": "Impulsionar agora", "legenda": "CASA", "cta": "CASA",
             "gasto_solicitado": True, "gasto_autorizado": False}))
        ativo = {"id": "a1", "categoria": "andre-3d", "direitos_confirmados": True}
        self.assertTrue(self.bloqueios(
            {"titulo": "Capa com avatar", "legenda": "CASA", "cta": "CASA",
             "ativos_vinculados": ["a1"]}, [ativo]))
        sem_direitos = {"id": "a2", "categoria": "autorizado", "direitos_confirmados": False}
        self.assertTrue(self.bloqueios(
            {"titulo": "Capa com foto", "legenda": "CASA", "cta": "CASA",
             "ativos_vinculados": ["a2"]}, [sem_direitos]))
        self.assertTrue(self.bloqueios(
            {"titulo": "Capa com foto", "legenda": "CASA", "cta": "CASA",
             "ativos_vinculados": ["inexistente"]}, []))

    def test_generico_perde_score_e_cta_invalido_bloqueia(self):
        generica = app.avaliar_compliance(
            {"titulo": "Realize seu sonho", "legenda": "CASA", "cta": "CASA"})
        self.assertTrue(any("genérico" in a for a in generica["alertas"]))
        self.assertTrue(self.bloqueios(
            {"titulo": "Conta antes da visita", "legenda": "x", "cta": "QUERO SABER"}))

    def test_arte_deterministica_1080x1350(self):
        peca = app.peca_p2_001()
        svg1 = app.arte_pagina_svg(peca, 5)
        svg2 = app.arte_pagina_svg(peca, 5)
        self.assertEqual(svg1, svg2)
        self.assertIn(b"width='1080' height='1350'", svg1)
        self.assertIn(b"COMENTE SIMULAR", svg1)
        self.assertIn(b"6/6", svg1)
        with self.assertRaises(IndexError):
            app.arte_pagina_svg(peca, 6)


class TestSkillComportamento(unittest.TestCase):
    def test_skill_cobre_cenarios(self):
        skill = (Path.home() / "workspace/custom-skills/agencia360sp/SKILL.md")
        if not skill.exists():
            self.skipTest("skill fora do pacote de deploy")
        texto = skill.read_text(encoding="utf-8").lower()
        for termo in ("official source", "authorized current table", "testimonial",
                      "copying a third party", "faceless", "licensed synthetic voice",
                      "publication, export and spending", "generic hook",
                      "complete piece", "briefing", "post post material",
                      "three qualification questions", "compliance", "version"):
            self.assertIn(termo, texto)


class TestInterfaceP1P2(unittest.TestCase):
    def test_hoje_biblioteca_calendario_estudio(self):
        js = (Path(app.BASE) / "static" / "app.js").read_text(encoding="utf-8")
        for termo in ("Prioridade nº 1", "Primeira peça completa", "numeroOuTraco",
                      "Traço significa ainda sem medição", "Planejamento não é aprovação",
                      "planejada · rascunho", "Estoque criativo pesquisável",
                      "opção(ões) encontradas de 720", "b-objetivo",
                      "Miniaturas reais sincronizadas", "miniatura.webp",
                      "Sincronizar lote autenticado", "Detalhe da peça",
                      "Histórico de versões", "Compliance bloqueou",
                      "Carregar peça de validação P2-001", "Nenhuma conversa registrada"):
            self.assertIn(termo, js)

    def test_sem_original_no_pacote(self):
        imagens = [p for p in Path(app.BASE).rglob("*")
                   if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
        self.assertEqual(imagens, [])


if __name__ == "__main__":
    unittest.main()


class TestHttpP2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import http.client
        import threading
        from http.server import ThreadingHTTPServer
        cls.http_client = http.client
        cls.tmp = tempfile.TemporaryDirectory()
        cls.banco_original = app.BANCO
        app.BANCO = app.Banco("", caminho=str(Path(cls.tmp.name) / "http2.db"))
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

    def req(self, method, path, body=None, auth=True):
        conn = self.http_client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Host": "127.0.0.1"}
        if auth:
            headers["Cookie"] = self.sessao
        if body is not None:
            headers["Content-Type"] = "application/json"
            headers["X-CSRF"] = self.csrf
            body = json.dumps(body)
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        data = resp.read()
        result = resp.status, dict(resp.getheaders()), data
        conn.close()
        return result

    def test_ativo_real_autenticado_e_anonimo_recusado(self):
        bruto = png_teste()
        status, _, body = self.req("POST", "/api/ativos", {
            "nome": "Ativo autorizado de teste", "categoria": "autorizado",
            "origem": "teste automatizado", "direitos_confirmados": True,
            "imagem_base64": base64.b64encode(bruto).decode()})
        self.assertEqual(status, 200)
        ativo = json.loads(body)["estado"]["ativos"][-1]
        self.assertLessEqual(max(ativo["miniatura_largura"], ativo["miniatura_altura"]), 480)
        status, headers, data = self.req(
            "GET", f"/api/ativos/{ativo['id']}/miniatura.webp")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "image/webp")
        self.assertTrue(data[:4] == b"RIFF")
        self.assertEqual(self.req(
            "GET", f"/api/ativos/{ativo['id']}/miniatura.webp", auth=False)[0], 401)
        self.assertEqual(self.req("GET", "/api/pecas/p2-001/arte/0.svg", auth=False)[0], 401)

    def test_p2_001_fluxo_versao_compliance_e_exportacao(self):
        status, _, body = self.req("POST", "/api/estudio/p2-001", {})
        self.assertEqual(status, 200)
        pecas = json.loads(body)["estado"]["pecas"]
        p2 = next(p for p in pecas if p["id"] == "p2-001")
        self.assertEqual(p2["status"], "rascunho")
        self.assertEqual(len(p2["paginas"]), 6)
        # idempotente
        status, _, body = self.req("POST", "/api/estudio/p2-001", {})
        self.assertEqual(sum(1 for p in json.loads(body)["estado"]["pecas"]
                             if p["id"] == "p2-001"), 1)
        # exportação bloqueada em rascunho
        status, _, _ = self.req("POST", "/api/pecas/exportar", {"id": "p2-001"})
        self.assertEqual(status, 403)
        # arte autenticada
        status, headers, data = self.req("GET", "/api/pecas/p2-001/arte/5.svg")
        self.assertEqual(status, 200)
        self.assertIn(b"COMENTE SIMULAR", data)
        # edição substancial cria versão e histórico
        status, _, body = self.req("POST", "/api/pecas/atualizar", {
            "id": "p2-001", "campos": {"titulo": "Comprar um apê começa pela conta"}})
        p2 = next(p for p in json.loads(body)["estado"]["pecas"] if p["id"] == "p2-001")
        self.assertEqual(p2["versao"], 2)
        self.assertEqual(len(p2["historico"]), 1)
        # restaurar versão 1 como nova versão
        status, _, body = self.req("POST", "/api/pecas/restaurar-versao",
                                   {"id": "p2-001", "versao": 1})
        p2 = next(p for p in json.loads(body)["estado"]["pecas"] if p["id"] == "p2-001")
        self.assertEqual(p2["titulo"], "Comprar um apê começa antes da visita")
        self.assertEqual(p2["versao"], 3)
        # publicação sem aprovação bloqueada
        status, _, _ = self.req("POST", "/api/pecas/status",
                                {"id": "p2-001", "status": "publicada",
                                 "publicado_manual": True})
        self.assertEqual(status, 422)

    def test_aprovacao_bloqueada_por_compliance(self):
        status, _, body = self.req("POST", "/api/pecas", {
            "titulo": "Parcela de R$ 900 com aprovação garantida",
            "formato": "Carrossel", "cta": "CASA", "legenda": "Comente CASA"})
        peca = json.loads(body)["estado"]["pecas"][-1]
        status, _, body = self.req("POST", "/api/pecas/status",
                                   {"id": peca["id"], "status": "aprovada"})
        self.assertEqual(status, 422)
        self.assertTrue(json.loads(body)["bloqueios"])
