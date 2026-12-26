"""Testes da Plataforma de Conteúdo: compliance, geração, versão, funil, marca e arte."""
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import compliance
import editorial
import engine
import studio


class TestPlataforma(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["DB"] = os.path.join(self.tmp.name, "teste.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def _peca(self):
        pecas, _ = editorial.gerar_semana("job-teste-1", {}, 0, 7)
        return pecas[0]

    def test_compliance_bloqueia_promessa_indireta(self):
        p = self._peca()
        p["body"] = "Seu financiamento já está certo."
        ok, faltando, gates = compliance.aprovavel(p)
        self.assertFalse(ok)
        self.assertTrue(any("promessa" in g.lower() for g in faltando))

    def test_compliance_aprova_peca_gerada(self):
        pecas, _ = editorial.gerar_semana("job-teste-2", {}, 0, 7)
        for p in pecas:
            ok, faltando, gates = compliance.aprovavel(p)
            self.assertTrue(ok, f"{p['keyword']}: {faltando}")
            self.assertEqual(len(gates), 9)

    def test_gerar_semana_cria_7_pecas_em_revisao(self):
        engine.generate("chave-semana-1", 7, 0)
        st = engine.state()
        self.assertEqual(len(st["pieces"]), 7)
        self.assertTrue(all(p["status"] == "revisao" for p in st["pieces"]))
        self.assertTrue(all(p["compliance_ok"] for p in st["pieces"]))

    def test_tres_semanas_21_palavras_chave_unicas(self):
        for offset in (0, 1, 2):
            engine.generate(f"chave-semana-{offset + 10}", 7, offset)
        st = engine.state()
        self.assertEqual(len(st["pieces"]), 21)
        keywords = [p["keyword"] for p in st["pieces"]]
        self.assertEqual(len(set(keywords)), 21)

    def test_gerar_uma_peca(self):
        engine.generate("chave-unica-peca", 1, 0)
        self.assertEqual(len(engine.state()["pieces"]), 1)

    def test_idempotencia_mesma_chave(self):
        j1 = engine.generate("chave-repetida", 7, 0)
        j2 = engine.generate("chave-repetida", 7, 0)
        self.assertEqual(j1, j2)
        self.assertEqual(len(engine.state()["pieces"]), 7)

    def test_chave_invalida(self):
        with self.assertRaises(ValueError):
            engine.generate("curta", 7, 0)

    def test_editar_aumenta_versao_e_reseta_aprovacao(self):
        engine.generate("chave-editar-1", 7, 0)
        piece = engine.state()["pieces"][0]
        r = engine.edit_piece(piece["id"], {"title": "Um lar começa com um plano"})
        self.assertEqual(r["version"], 2)
        st = engine.state()
        self.assertIsNone(st["pieces"][0]["approved_version"])
        self.assertEqual(st["pieces"][0]["status"], "revisao")

    def test_aprovacao_exclusiva_do_andre(self):
        engine.generate("chave-aprovar-1", 7, 0)
        piece = engine.state()["pieces"][0]
        with self.assertRaises(PermissionError):
            engine.approve(piece["id"], "outro")
        r = engine.approve(piece["id"], "andre")
        self.assertEqual(r["version"], 1)

    def test_export_trava_sem_logo_e_foto(self):
        engine.generate("chave-export-1", 7, 0)
        piece = engine.state()["pieces"][0]
        engine.approve(piece["id"], "andre")
        with self.assertRaises(ValueError):
            engine.export_package(piece["id"])

    def test_funil_avanca_etapas(self):
        engine.generate("chave-funil-1", 7, 0)
        piece = engine.state()["pieces"][0]
        contato = engine.advance(piece["id"], "")
        self.assertEqual(engine.state()["funil"]["Conversa"], 1)
        engine.advance(piece["id"], contato)
        self.assertEqual(engine.state()["funil"]["Qualificada"], 1)

    def test_kit_de_marca_persistente(self):
        marca = engine.set_brand(logo="data:image/png;base64,AAA", foto="data:image/png;base64,BBB", telefone="5511999999999")
        self.assertTrue(marca["tem_logo"])
        self.assertTrue(marca["tem_foto"])
        self.assertEqual(engine.brand_state()["telefone"], "5511999999999")

    def test_arte_png_nas_dimensoes(self):
        from PIL import Image
        p = self._peca()
        for formato, tamanho in (("1080x1350", (1080, 1350)), ("1080x1920", (1080, 1920))):
            img = Image.open(io.BytesIO(studio.render(p, formato)))
            self.assertEqual(img.size, tamanho)
            self.assertEqual(img.format, "PNG")


if __name__ == "__main__":
    unittest.main()
