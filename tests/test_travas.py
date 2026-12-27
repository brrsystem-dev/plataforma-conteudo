import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.pop("GROQ_API_KEY", None)
os.environ.pop("OLLAMA_MODEL", None)

import compliance  # noqa: E402
import editorial  # noqa: E402
import fonte_unica  # noqa: E402
import travas  # noqa: E402


def peca_base():
    pecas, _ = editorial.gerar_semana("travas-base", {}, 0, 7)
    return pecas


class TravasTest(unittest.TestCase):
    def test_semana_limpa_passa_travas_e_registra_fonte(self):
        pecas, reg = editorial.gerar_semana("travas-ok", {}, 0, 7)
        self.assertEqual(reg["fonte_unica_versao"], fonte_unica.VERSAO)
        self.assertIn("travas_versao", reg)
        for p in pecas:
            self.assertTrue(all(travas.validar_peca(p).values()), p["keyword"])
            self.assertEqual(p["fonte_unica_versao"], fonte_unica.VERSAO)
            self.assertIn("checklist_visual", p)
            self.assertTrue(p["compliance_ok"], p["compliance_faltando"])

    def test_familia_identidade_contraditoria_bloqueia(self):
        p = copy.deepcopy(next(x for x in peca_base() if x["theme"] == "FAMILIA"))
        p["body"] += " Carlos de óculos e Bob de coleira vermelha passeiam."
        gates = travas.validar_peca(p)
        self.assertFalse(gates["T2. Identidade da família travada"])
        ok, faltando, _ = compliance.aprovavel(p)
        self.assertFalse(ok)

    def test_familia_sem_rotulo_ficticio_bloqueia(self):
        p = copy.deepcopy(next(x for x in peca_base() if x["theme"] == "FAMILIA"))
        p["caption"] = p["caption"].replace("Personagens fictícios", "Família")
        self.assertFalse(travas.validar_peca(p)["T2. Identidade da família travada"])

    def test_numero_sem_fonte_ou_exemplo_bloqueia(self):
        p = copy.deepcopy(peca_base()[0])
        p["body"] = "Parcela de 1400 por mês para você sair do aluguel."
        self.assertFalse(travas.validar_peca(p)[
            "T3. Número só com fonte datada ou exemplo rotulado"])

    def test_numero_com_exemplo_rotulado_passa_t3(self):
        p = copy.deepcopy(peca_base()[0])
        p["body"] = ("Exemplo ilustrativo com premissas claras: parcela de 1400, "
                     "não é promessa de valor nem de aprovação.")
        self.assertTrue(travas.validar_peca(p)[
            "T3. Número só com fonte datada ou exemplo rotulado"])

    def test_inventados_bloqueiam(self):
        casos = [
            "Apartamento por R$ 250 mil esperando você.",
            "Residencial Aurora com 42 m2 perto do metrô.",
            "Opção linda em Moema para sua família.",
            "Taxa de 5 ao ano só esta semana.",
            "Subsídio de 20000 para quem chamar hoje.",
            "Com logo oficial do programa no post.",
            "Depoimento: cliente disse que conseguiu rapidinho.",
        ]
        for texto in casos:
            p = copy.deepcopy(peca_base()[0])
            p["body"] = texto
            self.assertFalse(travas.validar_peca(p)[
                "T4. Sem inventar imóvel/preço/bairro/taxa/subsídio/aprovação/logo/depoimento"],
                texto)

    def test_bairro_autorizado_no_perfil_passa(self):
        pecas, _ = editorial.gerar_semana("travas-bairro", {"bairro": "Moema/SP"}, 0, 7)
        for p in pecas:
            self.assertTrue(travas.validar_peca(p)[
                "T4. Sem inventar imóvel/preço/bairro/taxa/subsídio/aprovação/logo/depoimento"],
                p["keyword"])

    def test_checklist_visual_registrado_e_placeholder_bloqueia(self):
        p = copy.deepcopy(peca_base()[0])
        self.assertTrue(all(v for k, v in p["checklist_visual"].items()
                            if k != "marca_oficial_pendente"))
        p["visual_text"] += "\nLOGO/FOTO OFICIAIS PENDENTES"
        self.assertFalse(travas.validar_peca(p)["T5. Checklist visual completo"])

    def test_fonte_unica_desatualizada_bloqueia(self):
        p = copy.deepcopy(peca_base()[0])
        p["fonte_unica_versao"] = "fonte-antiga"
        self.assertFalse(travas.validar_peca(p)[
            "T1. Fonte única versionada registrada"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
