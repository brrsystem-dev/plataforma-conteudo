import unittest
from unittest.mock import patch

import app
import estrategia
import test_visual_af8 as visual
from backend import editorial_local as local


class Editorial(unittest.TestCase):
    setUpClass = classmethod(visual.EditorialTest.setUpClass.__func__)
    setUp = visual.EditorialTest.setUp
    post = visual.EditorialTest.post

    def test_preferencia_explicita_revogavel(self):
        dados=dict(tema="Organização financeira",publico="Autônomo",formato="Reel",estilo="exemplo")
        p=self.post("estrategia/campanha",dados)["estado"]["pecas"][-1]
        self.assertEqual(p["status"],"rascunho")
        pref=dict(id=p["id"],versao=1,usar=True)
        self.post("estrategia/preferencia",pref,403)
        with patch.object(app,"EMAIL_ANDRE",app.EMAILS_AUTORIZADOS):
            self.post("estrategia/preferencia",dict(pref,versao=2),400)
            self.post("estrategia/preferencia",pref)
            estado=app.BANCO.get("estado",{})
            self.assertEqual(local.recomendacao(estado),"exemplo")
            self.assertFalse(estado["pecas"][0]["exportavel"])
            self.post("estrategia/preferencia",dict(pref,usar=False))
            self.assertEqual(local.recomendacao(app.BANCO.get("estado",{})),"pergunta")

    def test_matriz_e_publicos(self):
        biblia=app.carregar_base()["biblia"]
        for tema in local.TEMAS:
            for formato in local.FORMATOS:
                itens=[local.criar(dict(tema=tema,formato=formato,publico=p),{},biblia) for p in local.PUBLICOS]
                for k in ("titulo","roteiro","legenda"):
                    self.assertEqual(len({p[k] for p in itens}),6)
                for p in itens:
                    self.assertFalse(app.avaliar_compliance(dict(p,origem="oficina"))["bloqueios"])

    def test_semana_personalizada(self):
        def textos(publico):
            estado=app.normalizar_estado({"marca":{"publico":publico}})
            itens=app.calendario_itens(estado)
            biblia=app.carregar_base()["biblia"]
            return [p for k in estrategia.semanas(itens) for p in estrategia.semana(estado,itens,biblia,k)]
        a,b=textos("Autônomo"),textos("Aluguel")
        self.assertEqual(len(a),60)
        self.assertEqual(len({p["titulo"] for p in a}),60)
        for p,q in zip(a,b):
            for k in ("titulo","roteiro","legenda"):
                self.assertNotEqual(p[k],q[k])
