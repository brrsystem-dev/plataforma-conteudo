import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("PLATAFORMA_SENHA", "senha-de-teste-local")
os.environ.setdefault("PLATAFORMA_SEGREDO", "segredo-de-teste-com-mais-de-32-caracteres!!")
import app  # noqa: E402


class TestPacote(unittest.TestCase):
    def test_base_agencia360(self):
        base = app.carregar_base()
        self.assertEqual(len(base["esteira"]), 90)
        self.assertEqual(len(base["biblia"]), 720)
        self.assertEqual(len(base["calendario_janeiro"]), 7)
        self.assertGreaterEqual(len(base["galeria"]), 90)
        fontes = {(b["_fonte"], b["_formato"]) for b in base["biblia"]}
        self.assertEqual(len(fontes), 8)

    def test_sem_referencia_privada_na_galeria(self):
        texto = json.dumps(app.carregar_base()["galeria"]).lower()
        self.assertNotIn("captura de tela", texto)
        self.assertNotIn("referencias", texto)

    def test_conflitos_sinalizados(self):
        junto = " ".join(app.CONFLITOS)
        for termo in ("São Paulo inteira", "Peça limpa", "Cor livre", "Cury",
                      "fonte oficial", "autorizado", "Família exata", "avatar"):
            self.assertIn(termo, junto)

    def test_sessao_assinada(self):
        token = app.criar_sessao()
        self.assertTrue(app.sessao_valida(token))
        self.assertFalse(app.sessao_valida(token[:-2] + "xx"))
        self.assertFalse(app.sessao_valida(""))

    def test_sqlite_persiste(self):
        with tempfile.TemporaryDirectory() as tmp:
            banco = app.Banco("", caminho=str(Path(tmp) / "t.db"))
            banco.set("estado", {"pecas": [{"titulo": "Teste"}]})
            banco2 = app.Banco("", caminho=str(Path(tmp) / "t.db"))
            self.assertEqual(banco2.get("estado", {})["pecas"][0]["titulo"], "Teste")

    def test_producao_exige_senha(self):
        original = (app.PRODUCAO, app.SENHA)
        try:
            app.PRODUCAO, app.SENHA = True, ""
            with self.assertRaises(SystemExit):
                app.validar_config()
        finally:
            app.PRODUCAO, app.SENHA = original


if __name__ == "__main__":
    unittest.main()
