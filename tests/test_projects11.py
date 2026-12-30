import tempfile
import unittest
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import app
import test_visual_af8 as visual
from backend import projects


def design():
    return dict(version=1,width=1080,height=1350,safeZones=[dict(type="signature",height=80)],
                assets={}, pages=[dict(family="Paulista",layers=[dict(type="text",text="Visita ao bairro",
                font="Arial",size=55,x=20,y=20,w=500,h=250,opacity=100)])])


class ProjetosHTTP(unittest.TestCase):
    setUpClass = classmethod(visual.EditorialTest.setUpClass.__func__)
    setUp = visual.EditorialTest.setUp
    post = visual.EditorialTest.post

    def test_identidade_versao_duplicacao_e_rollback(self):
        base = "v1/projects"
        novo = dict(document=design(),title="Visita")
        self.post(base,novo,403,csrf=False)
        p = self.post(base,novo)["project"]
        path = base+"/"+p["id"]
        v=dict(version=1)
        self.post(path+"/export",v,403)
        self.post(path+"/approve",v,403)
        with patch.object(app,"EMAIL_ANDRE",app.EMAILS_AUTORIZADOS):
            self.post(path+"/approve",v)
            self.assertEqual(self.post(path+"/export",v)["project"]["document"],novo["document"])
            copia=self.post(path+"/duplicate",v)["project"]
            self.assertEqual((copia["status"],copia["parent_id"]),("draft",p["id"]))
            self.post(path,dict(v,title="Revisão"))
            self.post(path,dict(v,title="Antiga"),409)
            self.post(path+"/export",dict(version=2),403)
            r=self.post(path+"/restore",dict(version=2,source_version=1))["project"]
            self.assertEqual((r["version"],r["status"],r["title"]),(3,"draft","Visita"))
        with patch.object(app,"EMAILS_AUTORIZADOS","outra@example.invalid"), patch.object(
                self,"token",app.criar_sessao("outra@example.invalid")):
            self.post(path,dict(version=3,title="Alteração"),404)
        backup = app.exportar_backup(app.BANCO)
        with tempfile.TemporaryDirectory() as tmp:
            db = app.Banco("",str(Path(tmp)/"rest.db"),False)
            app.restaurar_backup(db,deepcopy(backup))
            self.assertEqual(app.exportar_backup(db)["checksum_sha256"],backup["checksum_sha256"])
            with self.assertRaises(ValueError):
                app.restaurar_backup(db,deepcopy(backup))

    def test_faixa_e_compliance(self):
        doc=design()
        layer=doc["pages"][0]["layers"][0]
        layer.update(y=1200)
        self.post("v1/projects",dict(title="Teste",document=doc),422)
        layer.update(y=20,text="Crédito certo")
        p=self.post("v1/projects",dict(title="Teste",document=doc))["project"]
        with patch.object(app,"EMAIL_ANDRE",app.EMAILS_AUTORIZADOS):
            self.post("v1/projects/"+p["id"]+"/approve",dict(version=1),422)


def check_concurrency(db):
    def call(path="",body=None,params=None):
        return projects.handle(db,"fixture","/api/v1/projects"+path,params or {},body,False,None)
    p=call(body=dict(title="Teste",document=design()))["project"]
    path="/"+p["id"]
    def update(i):
        try:
            return call(path,dict(title=str(i),version=1))["project"]["version"]
        except projects.Fault as e:
            return e.status
    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(update,range(4)))==[2,409,409,409]
    assert len(call(path+"/versions")["items"])==2
    assert call(params={"offset":["1"]})["items"]==[]


class Concorrencia(unittest.TestCase):
    def test_mesma_versao(self):
        with tempfile.TemporaryDirectory() as tmp:
            check_concurrency(app.Banco("",str(Path(tmp)/"teste.db"),False))


class RenderConcorrente(unittest.TestCase):
    setUpClass = classmethod(visual.EditorialTest.setUpClass.__func__)
    setUp = visual.EditorialTest.setUp
    post = visual.EditorialTest.post
    foto = visual.EditorialTest.foto

    def test_crm_durante_render_e_revogacao_antes_do_commit(self):
        from threading import Event
        _, _, config, img = next(iter(visual.casos()))
        config["foto"] = self.foto(img)
        dados = dict(capa=config)
        dados["token"] = self.post("af/preview", dados)["token"]
        entrou, continuar = Event(), Event()
        original = app.af.render

        def pausar(*args):
            entrou.set()
            if not continuar.wait(6):
                raise AssertionError("A gravação do CRM ficou bloqueada")
            return original(*args)

        with ThreadPoolExecutor(2) as pool, patch.object(app.af, "render", pausar):
            futuro = pool.submit(self.post, "af/salvar", dados, 400)
            try:
                self.assertTrue(entrou.wait(3))
                crm = pool.submit(self.post, "v1/crm/conversations",
                                  dict(nome="Ensaio", chave_idempotencia="render-1"))
                self.assertTrue(crm.result(timeout=3)["ok"])
                banco = app.BANCO
                meta, imagem = banco.obter_ativo(config["foto"])
                banco.salvar_ativo(config["foto"], dict(meta, direitos_confirmados=False), imagem)
            finally:
                continuar.set()
            self.assertIn("foto", futuro.result()["error"].lower())
        self.assertEqual(banco.get("estado", {})["pecas"], [])
        self.assertEqual(len(banco.get("estado", {})["conversas"]), 1)
