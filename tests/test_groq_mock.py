import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.pop("GROQ_API_KEY", None)
import compliance, editorial, groq_client

class GroqMockTest(unittest.TestCase):
    def tearDown(self):
        groq_client.TRANSPORT = None
    def test_groq_real_mock_peca_por_peca(self):
        chamadas=[]
        def transport(payload):
            chamadas.append(payload)
            self.assertEqual(payload["model"], "openai/gpt-oss-120b")
            return {"model":"openai/gpt-oss-120b",
                    "choices":[{"message":{"content":json.dumps({
                        "titulo":"Aluguel todo mês, e o seu plano?",
                        "corpo":"Antes da visita, entenda renda, rotina e região. A conversa organiza o próximo passo sem promessa e sem visita aleatória.",
                        "cena":"Mostre a rua no fim do dia e pergunte o que faria diferença na sua rotina."})}}],
                    "usage":{"prompt_tokens":120,"completion_tokens":80}}
        groq_client.TRANSPORT = transport
        pecas, reg = editorial.gerar_semana("mock-job", {}, 0, 7)
        self.assertEqual(len(chamadas), 7)
        self.assertEqual(reg["modelo"], "groq:openai/gpt-oss-120b")
        self.assertEqual((reg["tokens_in"], reg["tokens_out"], reg["custo_usd"]), (840,560,0.0))
        self.assertEqual([p["keyword"] for p in pecas],
                         ["COMECO","FGTS","VISITA","PROCESSO","CONTA","FAMILIA","CONVERSA"])
        self.assertTrue(all(p["compliance_ok"] for p in pecas), [p["compliance_faltando"] for p in pecas])
        self.assertIn("[0-3s gancho]", pecas[0]["script"])
    def test_fallback_local_rotulado(self):
        def transport(payload): raise RuntimeError("mock fora do ar")
        groq_client.TRANSPORT = transport
        pecas, reg = editorial.gerar_semana("mock-fallback", {}, 1, 7)
        self.assertIn("fallback", reg["modelo"])
        self.assertEqual(len(pecas), 7)
        self.assertNotIn("COMECO2", [p["keyword"] for p in pecas])
    def test_promessa_indireta_nova(self):
        gates = compliance.avaliar_texto("Pode ficar tranquilo, vai sair sim para qualquer renda.")
        self.assertFalse(gates["Sem promessa de aprovação ou resultado"])
if __name__ == "__main__":
    unittest.main(verbosity=2)
