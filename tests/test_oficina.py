import json
import subprocess
import sys
import unittest
from pathlib import Path

import oficina

PLANO = dict(tema="Apartamento em São Paulo", publico="Primeiro imóvel",
             tom="direto", modelo="guia", referencias="Nota A\nNota B")


class TestOficina(unittest.TestCase):
    def test_modelos(self):
        for modelo, total in [("guia", 4), ("pergunta", 3)]:
            planos = oficina.planejar(oficina.memoria(dict(PLANO, modelo=modelo)))
            self.assertEqual(len({p["roteiro"] for p in planos}), 3)
            for p in planos:
                self.assertEqual(len(p["paginas"]), total)
                self.assertIn(p["cta"], p["roteiro"])
                self.assertFalse(p["creci_na_peca"])
                self.assertNotIn("Nota A", p["roteiro"])
                self.assertEqual(p["referencias"], ["Nota A", "Nota B"])

    def test_campos(self):
        for valor in (None, [], dict(PLANO, tema="C.R.E.C.I"), dict(PLANO, publico=""),
                      dict(PLANO, bio="x"*321), dict(PLANO, status="aprovada")):
            with self.assertRaises(ValueError):
                oficina.memoria(valor)

    def test_mcp_stdio(self):
        pedidos = [("initialize", {"protocolVersion": "2025-06-18"}),
                   ("tools/list", {}), ("tools/call", {"name": "planejar", "arguments": PLANO}),
                   ("tools/call", {"name": "revisar", "arguments": {"bio": ""}}),
                   ("tools/call", {"name": "publicar", "arguments": {}})]
        entrada = "".join(json.dumps(dict(jsonrpc="2.0", id=i, method=m, params=p)) + "\n"
                          for i, (m, p) in enumerate(pedidos))
        saida = subprocess.check_output([sys.executable, str(Path(oficina.__file__).with_name("mcp_oficina.py"))],
                                        input=entrada, text=True, timeout=5)
        inicio, lista, plano, bio, erro = map(json.loads, saida.splitlines())
        self.assertIn("tools", inicio["result"]["capabilities"])
        self.assertEqual(len(lista["result"]["tools"]), 2)
        self.assertEqual(len(json.loads(plano["result"]["content"][0]["text"])), 3)
        self.assertIn("Paulo", bio["result"]["content"][0]["text"])
        self.assertEqual(erro["error"]["code"], -32602)
