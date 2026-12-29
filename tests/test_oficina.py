import json
import subprocess
import sys
import unittest
from pathlib import Path

import oficina

PLANO = dict(tema="Apartamento em São Paulo", publico="Primeiro imóvel",
             tom="direto", modelo="guia", quantidade="3", referencias="Nota A\nNota B")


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
        self.assertEqual({t["name"] for t in lista["result"]["tools"]}, {"planejar", "revisar", "modelos",
                          "analisar_referencia", "listar_rascunhos", "ler_rascunho", "salvar_rascunho"})
        self.assertEqual(len(json.loads(plano["result"]["content"][0]["text"])), 3)
        self.assertIn("Paulo", bio["result"]["content"][0]["text"])
        self.assertEqual(erro["error"]["code"], -32602)


class TestRodadaDois(unittest.TestCase):
    def test_oito_modelos_e_funil(self):
        import carrossel
        import xml.etree.ElementTree as ET
        sequencias, capas = set(), set()
        for modelo in carrossel.MODELOS:
            m = oficina.memoria(dict(PLANO, modelo=modelo, kit={"fundo": "#abcdef"}))
            plano = oficina.planejar(m)
            self.assertEqual([p["estrategia"]["funil"] for p in plano], ["topo", "meio", "fundo"])
            self.assertEqual(len({p["roteiro"] for p in plano}), 3)
            sequencias.add(json.dumps(plano[0]["paginas"]))
            capas.add(carrossel.svg(plano[0], 0))
            for p in plano:
                oficina.conferir_paginas(p)
                for i in range(len(p["paginas"])):
                    svg = carrossel.svg(p, i)
                    self.assertEqual(svg, carrossel.svg(p, i))
                    self.assertIn(b"#abcdef", svg)
                    self.assertNotIn(b"CRECI", svg)
                    raiz = ET.fromstring(svg)
                    self.assertFalse(raiz.findall(".//{*}image"))
                    self.assertEqual(raiz[-1].text, "@Afernandescorretor")
                    self.assertEqual(raiz[-1].get("y"), "1225")
                    self.assertTrue(all(int(t.get("y")) <= 1080 for t in raiz.findall(".//{*}g/{*}text")))
        self.assertEqual((len(sequencias), len(capas)), (8, 8))

    def test_literal_ajustes_e_contraste(self):
        import carrossel
        import xml.etree.ElementTree as ET
        texto = "  São  Paulo & <script>!\nMinha linha.  "
        kit = dict(fundo="#ffffff", texto="#ededed", destaque="#0055ff", contraste="alto",
                   alinhamento="middle", tamanho="48", espaco="140", posicao="right")
        p = oficina.exato(dict(modelo="lista", textos=[texto], kit=kit))
        svg = carrossel.svg(p, 0)
        self.assertEqual(svg, carrossel.svg(p, 0))
        raiz = ET.fromstring(svg)
        self.assertEqual(raiz.find("{*}desc").text, texto)
        self.assertFalse(raiz.findall(".//{*}script"))
        grupo = raiz.findall("{*}g")[-1]
        self.assertEqual(grupo.get("fill"), "#000000")
        self.assertEqual(grupo[0].get("x"), "540")
        self.assertEqual(grupo[0].get("font-size"), "48")
        self.assertEqual(int(grupo[1].get("y")) - int(grupo[0].get("y")), 67)
        self.assertEqual(raiz[-1].get("x"), "612")
        self.assertEqual("".join(t.text or "" for t in grupo), texto.replace("\n", ""))

    def test_rejeita_sem_cortar(self):
        for kit in ({"fundo": "url(x)"}, {"tamanho": "900"}, {"posicao": "face"}, []):
            with self.assertRaises(ValueError):
                oficina.exato(dict(modelo="mito", textos=["Olá"], kit=kit))
        for t in ("a"*401, "a\n"*80, "C.R.E.C.I", None, "   "):
            with self.assertRaises(ValueError):
                oficina.exato(dict(modelo="mito", textos=[t], kit={}))

    def test_analise_e_perfil(self):
        referencia = "Como pensar a entrada?\n- foto com contraste\n- parcela"
        r = oficina.analisar(referencia)
        self.assertEqual(r["gancho"], "pergunta")
        self.assertEqual(r["modelo"], "lista")
        self.assertIn("fotografia", r["visual"])
        self.assertIn("CONTA", r["proposta"])
        self.assertNotIn(referencia.splitlines()[0], r["proposta"])
        self.assertIn("VISITA", oficina.analisar("planta")["proposta"])
        self.assertIn("promessas", " ".join(oficina.revisar("100% garantido")))

    def test_catalogo_mcp(self):
        import mcp_oficina
        req = dict(jsonrpc="2.0", id=1, method="tools/call", params={"name": "modelos"})
        resposta = mcp_oficina.responder(req)
        self.assertEqual(len(json.loads(resposta["result"]["content"][0]["text"])["modelos"]), 8)
        req["params"]["arguments"] = {"arquivo": "estado"}
        self.assertIn("error", mcp_oficina.responder(req))


class TestMarcaCompleta(unittest.TestCase):
    def test_estilo_positivo_sem_copiar_exemplo(self):
        m = oficina.memoria(dict(PLANO, pilares="Bairro\nRotina", bons="Que tal uma visita?\nOi!"))
        plano = oficina.planejar(m)
        self.assertEqual(plano, oficina.planejar(m))
        self.assertIn("Vamos conferir?", plano[0]["roteiro"])
        self.assertIn("Confira.", plano[1]["roteiro"])
        self.assertNotIn("Que tal uma visita?", json.dumps(plano, ensure_ascii=False))
        self.assertEqual(len({p["titulo"] for p in plano}), 3)

    def test_proibicoes_e_exemplos_ruins(self):
        for veto in (dict(proibicoes="Não dizer CONDOMÍNIO"), dict(maus="compare o trajeto"),
                     dict(proibicoes="Nunca usar medidas dos móveis")):
            with self.assertRaises(ValueError):
                oficina.planejar(oficina.memoria(dict(PLANO, **veto)))
        for dados in (dict(pilares="CRECI"), dict(pilares="C.R.E.C.I"), dict(bons=["x"]),
                      dict(pilares="Custo", proibicoes="custo")):
            with self.assertRaises(ValueError):
                oficina.memoria(dict(PLANO, **dados))
