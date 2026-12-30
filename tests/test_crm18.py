"""SQLite temporário. Testes isolados da projeção CRM e da API de conversas."""
import http.client
import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import app
from backend import crm_repo
from test_crm10 import enviar, servidor

ROTA = "/api/v1/crm/conversations"
ATOR = "fixture@example.invalid"


class TestCRM18(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.path = str(Path(pasta.name)/"crm.db")

    def get(self, port, route, auth=True):
        with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=6)) as c:
            headers = {"Cookie": "sessao=" + app.criar_sessao(ATOR)} if auth else {}
            c.request("GET", route, headers=headers)
            r = c.getresponse()
            return r.status, json.loads(r.read())

    def test_migracao_legada_reabertura_e_backup(self):
        c = app.criar_conversa({"nome":"Fixture", "chave_idempotencia":"op"}, ATOR)
        legado = {"conversas":[c,dict(c,id="segunda")]}
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE estado (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
            db.execute("INSERT INTO estado VALUES ('estado',?)", (json.dumps(legado),))
        for _ in range(2):
            db = app.Banco("",caminho=self.path,producao=False)
            self.assertEqual(crm_repo.pagina(db,{})["total"],2)
            self.assertEqual(db.get("estado",{}),legado)
            self.assertEqual(crm_repo.procurar(db,ATOR,False,"op")["id"],c["id"])
            self.assertEqual(app.indicadores(legado)["conversas"],1)
        copia = app.Banco("",caminho=self.path+".restaurado",producao=False)
        app.restaurar_backup(copia,app.exportar_backup(db))
        self.assertEqual(crm_repo.pagina(copia,{})["items"],crm_repo.pagina(db,{})["items"])

    def test_unicidade_escopo_e_rollback(self):
        db = app.Banco("",caminho=self.path,producao=False)
        item = app.criar_conversa({"nome":"Fixture","chave_idempotencia":"abc"},ATOR)
        with self.assertRaises(InterruptedError), db.transacao():
            self.assertTrue(crm_repo.reservar(db,item,0))
            self.assertFalse(crm_repo.reservar(db,dict(item,id="outro-id"),1))
            self.assertTrue(crm_repo.reservar(db,dict(item,id="teste",teste=True),1))
            self.assertTrue(crm_repo.reservar(db,dict(item,id="outro",historico=[
                {"ator":"outro@example.invalid"}]),2))
            db.set("estado",{"conversas":[item]})
            raise InterruptedError
        self.assertIsNone(crm_repo.procurar(db,ATOR,False,"abc"))
        self.assertIsNone(db.get("estado",None))

    def test_reenvio_concorrente_paginacao_e_filtros(self):
        with servidor(self.path) as porta, ThreadPoolExecutor(4) as pool:
            self.assertEqual(self.get(porta,ROTA,False)[0],401)
            itens = list(pool.map(lambda i:enviar(porta,"mesma",ROTA),range(4)))
            self.assertEqual([s for s,d in itens],[200]*4)
            self.assertEqual(sum(d["duplicado_evitado"] for _,d in itens),3)
            self.assertTrue(all("estado" not in d for _,d in itens))
            self.assertEqual(enviar(porta,"mesma",ROTA,nome="Alterado")[0],409)
            self.assertEqual(enviar(porta,"mesma",ROTA+"/teste")[0],200)
            self.assertEqual(enviar(porta,"outra",ROTA,etapa="proposta")[0],200)
            self.assertEqual(self.get(porta,ROTA+"?limit=101")[0],400)
            self.assertEqual(self.get(porta,ROTA+"?order=invalida")[0],400)
            p = self.get(porta,ROTA+"?order=asc&limit=1&offset=1")[1]
            self.assertEqual((p["total"],len(p["items"]),p["items"][0]["etapa"]),(2,1,"proposta"))
            self.assertEqual(self.get(porta,ROTA+"?etapa=proposta")[1]["total"],1)
            self.assertEqual(self.get(porta,ROTA+"?incluir_teste=1")[1]["total"],3)
        with servidor(self.path) as porta:
            self.assertEqual(enviar(porta,"mesma",ROTA)[1]["conversa"]["id"],itens[0][1]["conversa"]["id"])

    def test_origem_por_versao_revisao_e_funil(self):
        with servidor(self.path) as porta:
            app.BANCO.set("estado",{"pecas":[{"id":"alvo","titulo":"Visita","versao":3}]})
            origem = dict(publicacao_id="alvo",versao=3,atribuicao="comprovada")
            self.assertEqual(enviar(porta,"ok",ROTA,origem=origem)[0],400)
            origem.update(evidencia="ensaio sintético")
            self.assertEqual(enviar(porta,"ok",ROTA,origem=dict(origem,versao=2))[0],400)
            status,d = enviar(porta,"ok",ROTA,origem=origem)
            self.assertEqual(status,200)
            cid = d["conversa"]["id"]
            for tipo in ["provavel","declarada"]:
                self.assertEqual(enviar(porta,tipo,ROTA,origem=dict(origem,atribuicao=tipo))[0],200)
            for esperado in [200,409]:
                self.assertEqual(enviar(porta,"edicao",ROTA+"/atualizar",id=cid,revisao=1,
                                        etapa="venda",origem={"versao":7})[0],esperado)
            r = self.get(porta,"/api/v1/analytics")[1]["resultados"]
            self.assertEqual(r["por_etapa"]["venda"],1)
            self.assertEqual(r["conversas"],3)
            self.assertIsNone(r["taxas"]["venda"])
            self.assertEqual([r["atribuicao"][k] for k in ("comprovada","provavel","declarada")],[1,1,1])
            self.assertEqual(r["atribuicao"]["por_publicacao"][0]["versao"],3)
