import json, unittest
from pathlib import Path
import app, oficina
JS=(Path(app.BASE)/"static"/"app.js").read_text(encoding="utf-8")
PLANO=dict(tema="Apartamento",publico="Casais",tom="direto",modelo="guia")
class TestRodada6(unittest.TestCase):
 def test_geracao_padrao_um_e_opcao_tres(self):
  self.assertEqual(len(oficina.planejar(oficina.memoria(PLANO))),1)
  self.assertEqual(len(oficina.planejar(oficina.memoria(dict(PLANO,quantidade="3")))),3)
  with self.assertRaises(ValueError): oficina.memoria(dict(PLANO,quantidade="2"))
 def test_interface_uso(self):
  for termo in ("catalogadas</strong> +","até 95 PNG","slice(0, 95)","porPagina = 24",
   "ligarRetry","retry=","decoding=\"async\"","Público desta geração (independente da Marca)",
   "1 rascunho (padrão)","3 rascunhos","Sem testes (vista principal)",
   "Testes fictícios do CRM (fora da vista principal)","form-marca","Salvar marca",
   "Cores da marca","/api/marca","zona segura, nunca em frente ao rosto",
   "CRECI só quando Andre quiser/comandar explicitamente, nunca automaticamente"):
   self.assertIn(termo,JS)
 def test_marca_normalizada(self):
  estado=app.normalizar_estado({"marca":{"identidade":"AF","publico":"Casais","assinatura":"Entra.","kit":{"fundo":"#123456"},"pilares":"Bairro"}})
  self.assertEqual(estado["marca"]["publico"],"Casais")
  self.assertEqual(estado["marca"]["kit"]["fundo"],"#123456")
  self.assertFalse(estado["calendario"]["aprovado"])

import http.client, os, tempfile, threading
from http.server import ThreadingHTTPServer
os.environ.setdefault("PLATAFORMA_SEGREDO","segredo-de-teste-com-mais-de-32-caracteres!!")
os.environ.setdefault("EMAILS_AUTORIZADOS","andre@exemplo.com")
class TestHttpRodada6(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(); cls.original=app.BANCO
  app.BANCO=app.Banco("",caminho=str(Path(cls.tmp.name)/"r6.db"))
  app.BANCO.set("estado",app.estado_padrao())
  cls.server=ThreadingHTTPServer(("127.0.0.1",0),app.App); cls.port=cls.server.server_address[1]
  threading.Thread(target=cls.server.serve_forever,daemon=True).start()
  token=app.criar_sessao("andre@exemplo.com"); cls.cookie=f"sessao={token}"; cls.csrf=app.csrf_da_sessao(token)
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown(); app.BANCO=cls.original; cls.tmp.cleanup()
 def req(self,path,body):
  c=http.client.HTTPConnection("127.0.0.1",self.port,timeout=10)
  c.request("POST",path,json.dumps(body),{"Host":"127.0.0.1","Cookie":self.cookie,"Content-Type":"application/json","X-CSRF":self.csrf})
  r=c.getresponse(); data=r.read(); c.close(); return r.status,json.loads(data)
 def test_marca_e_publico_independente_gera_um(self):
  codigo,j=self.req("/api/marca",{"identidade":"AF Teste","publico":"Casais","assinatura":"Entra.","kit":{"fundo":"#123456"},"pilares":"Bairro","proibicoes":"","bons":"","maus":""})
  self.assertEqual(codigo,200); self.assertEqual(j["estado"]["marca"]["kit"]["fundo"],"#123456")
  antes=len(j["estado"]["pecas"])
  codigo,j=self.req("/api/oficina/plano",{"tema":"Bairro","publico":"Solteiros","tom":"direto","modelo":"guia"})
  self.assertEqual(codigo,200); self.assertEqual(len(j["estado"]["pecas"]),antes+1)
  self.assertEqual(j["estado"]["marca"]["publico"],"Casais")
  self.assertEqual(j["estado"]["oficina"]["publico"],"Solteiros")
  self.assertFalse(j["estado"]["calendario"]["aprovado"])
