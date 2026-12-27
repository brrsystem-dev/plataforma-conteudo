import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
_tmp = tempfile.mkdtemp()
os.environ["DB"] = os.path.join(_tmp, "teste.sqlite3")
os.environ.pop("OLLAMA_MODEL", None)

import compliance  # noqa: E402
import editorial  # noqa: E402
import engine  # noqa: E402
import studio  # noqa: E402


class ComplianceTest(unittest.TestCase):
    def test_promessa_indireta_bloqueada(self):
        gates = compliance.avaliar_texto("Seu financiamento já está certo.")
        self.assertFalse(gates["Sem promessa de aprovação ou resultado"])

    def test_promessas_diretas_bloqueadas(self):
        for frase in ("Financiamento aprovado para você", "Taxa baixa garantida",
                      "Subsídio garantido", "Entrada zero", "Vai viralizar",
                      "Crédito certo sem análise", "Com certeza você consegue"):
            gates = compliance.avaliar_texto(frase)
            self.assertFalse(all(gates.values()), frase)

    def test_texto_seguro_passa(self):
        gates = compliance.avaliar_texto(
            "Cada situação precisa ser analisada pela instituição responsável.")
        self.assertTrue(all(gates.values()))


class GeracaoTest(unittest.TestCase):
    def test_tres_semanas_21_propostas_sem_duplicacao(self):
        keywords, titulos = set(), []
        for offset in range(3):
            job = engine.generate(f"teste-semana-{offset}-chave", 7, offset)
            st = engine.state()
            pecas = [p for p in st["pieces"] if p["job"] == job]
            self.assertEqual(len(pecas), 7)
            for p in pecas:
                self.assertNotIn(p["keyword"], keywords)
                keywords.add(p["keyword"])
                titulos.append(p["title"])
                self.assertTrue(p["compliance_ok"], p["compliance_faltando"])
                for campo in ("objective", "justification", "script", "caption",
                              "visual_text", "cta"):
                    self.assertTrue(p[campo], campo)
            job_row = next(j for j in st["jobs"] if j["id"] == job)
            self.assertEqual(job_row["status"], "Concluída")
            self.assertEqual(job_row["modelo"], "motor-local-deterministico")
            etapas = [s["etapa"] for s in job_row["steps"]]
            for etapa in ("tentativa-registrada", "estrategia", "geracao",
                          "compliance-9-gates", "persistido"):
                self.assertIn(etapa, etapas)
        self.assertEqual(len(keywords), 21)

    def test_idempotencia_mesma_chave(self):
        a = engine.generate("teste-idempotente-1", 7, 5)
        b = engine.generate("teste-idempotente-1", 7, 5)
        self.assertEqual(a, b)
        pecas = [p for p in engine.state()["pieces"] if p["job"] == a]
        self.assertEqual(len(pecas), 7)

    def test_persistencia_reabrir_banco(self):
        job = engine.generate("teste-persistencia-1", 1, 9)
        # Nova leitura = nova conexão SQLite (simula reinicialização do processo)
        st = engine.state()
        self.assertTrue(any(j["id"] == job and j["status"] == "Concluída"
                            for j in st["jobs"]))


class VersaoAprovacaoTest(unittest.TestCase):
    def _peca(self):
        job = engine.generate("teste-versao-" + os.urandom(4).hex(), 1, 11)
        return next(p for p in engine.state()["pieces"] if p["job"] == job)

    def test_aprovacao_exclusiva_e_bloqueio_apos_alteracao(self):
        p = self._peca()
        with self.assertRaises(PermissionError):
            engine.approve(p["id"], "agente")
        r = engine.approve(p["id"], "andre")
        self.assertEqual(r["version"], 1)
        engine.edit_piece(p["id"], {"title": "Título editado pelo André"})
        atual = next(x for x in engine.state()["pieces"] if x["id"] == p["id"])
        self.assertEqual(atual["version"], 2)
        self.assertIsNone(atual["approved_version"])
        with self.assertRaises(ValueError):
            engine.export_package(p["id"])

    def test_export_trava_sem_marca_e_libera_com_marca(self):
        p = self._peca()
        engine.approve(p["id"], "andre")
        with self.assertRaises(ValueError):
            engine.export_package(p["id"])  # logo/foto pendentes
        engine.set_brand(logo="data:image/png;base64,AAAA",
                         foto="data:image/png;base64,BBBB",
                         telefone="5511999999999")
        pacote = engine.export_package(p["id"])
        self.assertIn(p["keyword"], pacote["link_whatsapp"])
        self.assertIn("CRECI 265764-F", pacote["legenda"])

    def test_regeneracao_parcial(self):
        p = self._peca()
        r = engine.regenerate_field(p["id"], "title")
        self.assertEqual(r["version"], 2)

    def test_edicao_com_promessa_bloqueia_aprovacao(self):
        p = self._peca()
        engine.edit_piece(p["id"], {"caption": "Seu financiamento já está certo. "
                                    "Envie " + p["keyword"] + " no WhatsApp para conversar "
                                    "sobre seu primeiro imóvel. André Fernandes | "
                                    "Corretor de Imóveis | CRECI 265764-F"})
        with self.assertRaises(ValueError):
            engine.approve(p["id"], "andre")


class FunilMarcaArteTest(unittest.TestCase):
    def test_funil_completo(self):
        job = engine.generate("teste-funil-" + os.urandom(4).hex(), 1, 13)
        p = next(x for x in engine.state()["pieces"] if x["job"] == job)
        contato = engine.advance(p["id"], "")
        for _ in range(4):
            contato = engine.advance(p["id"], contato)
        c = next(x for x in engine.state()["contacts"] if x["id"] == contato)
        self.assertEqual(c["stage"], "Realizada")
        with self.assertRaises(ValueError):
            engine.advance(p["id"], contato)

    def test_marca_persistente(self):
        engine.set_brand(telefone="5511988887777", bairro="Zona Leste/SP")
        marca = engine.brand_state()
        self.assertEqual(marca["telefone"], "5511988887777")
        self.assertEqual(marca["bairro"], "Zona Leste/SP")

    def test_arte_dimensoes(self):
        from PIL import Image
        import io
        pecas, _ = editorial.gerar_semana("arte-teste", {}, 0, 7)
        for formato, esperado in (("1080x1350", (1080, 1350)),
                                  ("1080x1920", (1080, 1920))):
            img = Image.open(io.BytesIO(studio.render(pecas[0], formato)))
            self.assertEqual(img.size, esperado)


if __name__ == "__main__":
    unittest.main(verbosity=2)
