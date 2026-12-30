import http.client
import json
from pathlib import Path
import secrets
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import app
import base64, io
from PIL import Image
from tools.calibrar_af8 import casos, diversidade
import af_editorial as af


class EditorialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        banco = app.Banco("", caminho=str(Path(temp.name)/"teste.db"))
        config = patch.multiple(app, BANCO=banco, SEGREDO=secrets.token_hex(32),
                                EMAILS_AUTORIZADOS="teste@example.invalid")
        config.start()
        cls.addClassCleanup(config.stop)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        cls.token = app.criar_sessao(app.EMAILS_AUTORIZADOS)

    def setUp(self):
        app.BANCO.set("estado", app.estado_padrao())

    def post(self, rota, dados, esperado=200, csrf=True):
        con = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            con.request("POST", "/api/"+rota, json.dumps(dados), {
                "Cookie": "sessao="+self.token, "Content-Type": "application/json",
                "X-CSRF": app.csrf_da_sessao(self.token) if csrf else ""})
            r = con.getresponse()
            j = json.loads(r.read())
            self.assertEqual(r.status, esperado, j.get("error"))
            return j
        finally:
            con.close()

    def foto(self, bruto, autorizado=True):
        estado = app.BANCO.get("estado", {})
        item,_ = app.sincronizar_ativo(app.BANCO, estado, dict(arquivo="foto.webp",
            imagem_base64=base64.b64encode(bruto).decode(), direitos_confirmados=autorizado))
        app.BANCO.set("estado", estado)
        return item["id"]

    def test_matriz_4x3(self):
        rels = []
        for tema,direcao,d,imagem in casos():
            tela,r = af.render(d, Image.open(io.BytesIO(imagem)))
            self.assertEqual(tela.size,(1080,1350))
            self.assertGreaterEqual(r["nota"],90)
            self.assertGreaterEqual(min(r["contraste"],r["contraste_cta"]),4.5)
            self.assertGreaterEqual(r["margem"],36)
            self.assertEqual(r["familia"],d["familia"])
            self.assertEqual(r["cor"],d["cor"])
            self.assertEqual(r["cta"],d["cta"])
            self.assertEqual(af.inter(r["protegido"],r["foto"]),r["protegido"][2]*r["protegido"][3])
            for caixa in [r["foto"],r["protegido"],r["botao"],*r["linhas"]["titulo"],*r["linhas"]["sub"]]:
                self.assertFalse(af.inter(r["marca"],caixa))
            rels.append(r)
        self.assertEqual(len(rels),12)
        self.assertEqual({r["familia"] for r in rels},set(af.FAMILIAS))
        self.assertGreaterEqual(diversidade(rels),85)
        self.assertEqual(diversidade([rels[0]]*12),0)

    def test_dez_familias_reabertas_e_exportadas(self):
        vistos = set()
        for _,_,d,bruto in casos():
            if d["familia"] in vistos:
                continue
            vistos.add(d["familia"])
            d["foto"] = self.foto(bruto)
            payload = {"capa":d}
            previa = self.post("af/preview",payload)
            payload["token"] = previa["token"]
            p = self.post("af/salvar",payload)["estado"]["pecas"][-1]
            salvo = app.normalizar_estado(app.BANCO.get("estado",{}))["pecas"][-1]
            self.assertEqual(salvo["arte"]["af3"],d)
            self.assertFalse(salvo["creci_na_peca"])
            self.post("pecas/exportar",{"id":p["id"]},403)
            self.post("pecas/status",{"id":p["id"],"status":"aprovada"})
            pacote = self.post("pecas/exportar",{"id":p["id"]})["pacote"]
            self.assertEqual(pacote["arte"]["af3"],d)
            self.assertIn('data-familia="'+d["familia"]+'"',pacote["arte_svg"][0])
            self.assertIn(previa["png"],pacote["arte_svg"][0])
            self.assertNotIn("CRECI",json.dumps(d))
            self.post("pecas/atualizar",{"id":p["id"],"campos":{"arte":{}}},400)
        self.assertEqual(len(vistos),10)

    def test_rejeita_substituicao_foto_e_previa(self):
        _,_,d,b = next(casos())
        d["foto"]=self.foto(b,False)
        self.post("af/preview",{"capa":d},400)
        self.foto(b)
        dados = dict(capa=d)
        self.post("af/preview",dados,403,csrf=False)
        dados["token"] = self.post("af/preview",dados)["token"]
        self.post("af/salvar",dict(dados,capa=dict(d,cor="#ffffff")),400)
        p = self.post("af/salvar",dados)["estado"]["pecas"][-1]
        self.post("af/salvar",dados,400)
        self.post("pecas/status",{"id":p["id"],"status":"aprovada"})
        self.foto(list(casos())[4][3])
        self.post("pecas/exportar",{"id":p["id"]},422)

    def test_cor_e_chamada_livres(self):
        _,_,d,b = next(casos())
        img = Image.open(io.BytesIO(b))
        for estilo in ("Bloco","Pílula","Contorno","Linha"):
            for cor in ("#ffffff","#000000","#777777","#D124b7"):
                dados = dict(d,estilo=estilo,cor=cor,cta="Qual é a dúvida?")
                _,r = af.render(dados,img)
                self.assertGreaterEqual(r["contraste_cta"],4.5)
                self.assertEqual(r["cor"],cor)
                self.assertEqual(r["cta"],dados["cta"])
        _,sem = af.render(dict(d,cta=""),img)
        self.assertIsNone(sem["botao"])
        self.assertNotIn("cta",sem["linhas"])
        self.assertNotEqual(sem["marca"],r["marca"])

    def test_zoom_tipografia_e_familia_invalida(self):
        _,_,d,b = next(casos())
        img = Image.open(io.BytesIO(b))
        for k,v in [("zoom",200),("titulo","W"*120),("cta","M"*60),("familia","desconhecida"),
                    ("area",[0,0,110,100]),("cor","preset")]:
            with self.assertRaises(ValueError):
                af.render({**d,k:v},img)
        _,r = af.render(dict(d,titulo="Meu primeiro\napê"),img)
        self.assertEqual(len(r["linhas"]["titulo"]),2)
        with self.assertRaises(ValueError):
            af.render(dict(d,familia="Portal",zoom=100,area=[0,0,100,100]),img)

    def test_qa_reprova_baixa_resolucao_e_pouca_foto(self):
        _,_,d,b = list(casos())[3]
        dados = dict(capa=dict(d,foto=self.foto(b),area=[0,0,100,100]))
        previa = self.post("af/preview",dados)
        self.assertLess(previa["qa"]["nota"],90)
        self.post("af/salvar",dict(dados,token=previa["token"]),400)
        self.assertFalse(app.BANCO.get("estado",{})["pecas"])

    def test_compliance_da_capa(self):
        _,_,d,b = next(casos())
        d["foto"]=self.foto(b)
        for titulo in ("CRECI", "Aprovação garantida"):
            dados = dict(capa=dict(d,titulo=titulo))
            dados["token"] = self.post("af/preview",dados)["token"]
            self.post("af/salvar",dados,400)
        self.assertFalse(app.BANCO.get("estado",{})["pecas"])
