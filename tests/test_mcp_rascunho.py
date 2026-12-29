import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import mcp_oficina


class TestMcpRascunho(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.processo = subprocess.Popen(
            [sys.executable, str(Path(mcp_oficina.__file__).resolve())], cwd=self.raiz,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.encerrar)
        self.dados = {"titulo": "Visita", "texto": "Confira o trajeto."}

    def encerrar(self):
        self.processo.stdin.close()
        self.processo.wait(timeout=3)
        self.processo.stdout.close()

    def enviar(self, msg, esperar=True):
        self.processo.stdin.write(json.dumps(dict(jsonrpc="2.0", **msg)) + "\n")
        self.processo.stdin.flush()
        if esperar:
            return json.loads(self.processo.stdout.readline())

    def iniciar(self):
        self.enviar(dict(id=1, method="initialize", params={"capabilities": {"elicitation": {}}}))

    def chamar(self, nome="salvar_rascunho", dados=None):
        return self.enviar(dict(id=2, method="tools/call", params={
            "name": nome, "arguments": self.dados if dados is None else dados}))

    def confirmar(self, pedido, aceitar=True):
        return self.enviar(dict(id=pedido["id"], result={
            "action": "accept", "content": {"confirmar": aceitar}}))

    def conteudo(self, resposta):
        return json.loads(resposta["result"]["content"][0]["text"])

    def test_confirmacao_vinculada_uma_vez(self):
        self.assertIn("error", self.chamar())
        self.iniciar()
        pedido = self.chamar()
        self.assertEqual(pedido["method"], "elicitation/create")
        self.assertIn(self.dados["texto"], pedido["params"]["message"])
        self.assertIn("error", self.confirmar({"id":"outro"}))
        self.assertEqual(list(self.raiz.iterdir()), [])
        self.assertFalse(self.conteudo(self.confirmar(pedido, False))["gravado"])
        self.assertEqual(list(self.raiz.iterdir()), [])
        pedido = self.chamar()
        salvo = self.conteudo(self.confirmar(pedido))
        self.assertTrue(salvo["gravado"])
        self.assertIn("error", self.confirmar(pedido))
        self.assertEqual(len(list(self.raiz.rglob("*.json"))), 1)
        item = json.loads((self.raiz/salvo["arquivo"]).read_text())
        self.assertEqual(item["status"], "rascunho")
        self.assertEqual(self.conteudo(self.chamar("listar_rascunhos", {})), [salvo["id"]])
        self.assertEqual(self.conteudo(self.chamar("ler_rascunho", {"id":salvo["id"]})), item)

    def test_cancelamento_escopo_limites(self):
        self.iniciar()
        for extra in ({"texto":"a"*2001}, {"titulo":"a"*121}, {"arquivo":"teste"}, {"confirmar":True}):
            self.assertIn("error", self.chamar(dados={**self.dados, **extra}))
        for nome in ("publicar","aprovar","ler_arquivo","agendar"):
            self.assertIn("error", self.chamar(nome))
        self.assertIn("error", self.chamar("ler_rascunho", {"id":"../app.py"}))
        pedido = self.chamar()
        self.enviar(dict(method="notifications/cancelled", params={"requestId":2}), False)
        self.assertIn("error", self.confirmar(pedido))
        self.assertEqual(list(self.raiz.iterdir()), [])
        self.assertIn("gancho", self.conteudo(self.chamar("analisar_referencia",{"texto":"Qual bairro?"})))
        for i in range(20):
            self.assertTrue(self.conteudo(self.confirmar(self.chamar()))["gravado"])
        self.assertIn("error", self.chamar())
