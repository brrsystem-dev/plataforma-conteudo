"""Regressões R10. Somente HTTP em loopback, identidades fictícias e SQLite descartável."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import test_visual_af8 as visual


class Derivacoes(unittest.TestCase):
    # Mesma fixture autenticada da matriz AF, sem reexecutar a classe original.
    setUpClass = classmethod(visual.EditorialTest.setUpClass.__func__)
    setUp = visual.EditorialTest.setUp
    post = visual.EditorialTest.post
    foto = visual.EditorialTest.foto

    def test_capa_refino_duplicacao_e_reenvio_manual(self):
        titular = "titular@example.invalid"
        with patch.multiple(app, EMAIL_ANDRE=titular,
                            EMAILS_AUTORIZADOS=app.EMAILS_AUTORIZADOS + "," + titular):
            raiz = self.post("pecas", dict(titulo="Visita", origem="calendario-90",
                                           calendario_id="AF-004"))["estado"]["pecas"][-1]
            _, _, capa, imagem = next(iter(visual.casos()))
            capa["foto"] = self.foto(imagem)
            dados = dict(capa=capa, origem=raiz["id"])
            dados["token"] = self.post("af/preview", dados)["token"]
            filha = self.post("af/salvar", dados)["estado"]["pecas"][-1]
            self.assertEqual(filha["derivada_de"], raiz["id"])
            self.assertEqual(filha["calendario_id"], "AF-004")
            aprovar = dict(id=filha["id"], status="aprovada")
            self.post("pecas/status", aprovar, 403)
            with patch.object(self, "token", app.criar_sessao(titular)):
                self.post("pecas/status", aprovar)
                pacote = self.post("pecas/exportar", dict(id=filha["id"]))["pacote"]
                self.assertEqual(pacote["derivada_de"], raiz["id"])
            copia = self.post("pecas/duplicar", dict(id=filha["id"]))["estado"]["pecas"][-1]
            dados = dict(id=copia["id"], titulo="Minha visita", roteiro="Confira a planta.")
            dados.update(token=self.post("estrategia/preview", dados)["token"], confirmar=True)
            neta = self.post("estrategia/refinar", dados)["estado"]["pecas"][-1]
            manual = self.post("pecas", dict(titulo="Outra", derivada_de=neta["id"],
                                              calendario_id=""))["estado"]["pecas"][-1]
            for p in (copia, neta, manual):
                self.assertEqual(p["calendario_id"], "AF-004")
                self.assertEqual(p["status"], "rascunho")
                self.assertFalse(p["aprovacao_hash"] or p["exportavel"] or p["exportado_em"])
                self.post("pecas/status", dict(id=p["id"], status="aprovada"), 403)
                self.post("pecas/exportar", dict(id=p["id"]), 403)
                self.post("pecas/atualizar", dict(id=p["id"], campos={"calendario_id": ""}), 422)
            self.post("calendario/aprovar", {}, 403)

    def test_edicao_e_aprovacao_em_aba_desatualizada(self):
        p = self.post("pecas", dict(titulo="Inicial"))["estado"]["pecas"][-1]
        dados = dict(id=p["id"], versao_esperada=1)
        self.post("pecas/atualizar", dict(**dados, campos={"titulo": "Novo"}))
        self.post("pecas/atualizar", dict(**dados, campos={"titulo": "Aba antiga"}), 409)
        self.post("pecas/status", dict(**dados, status="aprovada"), 409)
        atual = app.BANCO.get("estado", {})["pecas"][-1]
        self.assertEqual((atual["titulo"], atual["status"]), ("Novo", "rascunho"))

    def test_legado_cadeia_invertida_ciclo_e_orfa(self):
        pecas = [dict(id="a", derivada_de="b", status="aprovada", aprovado_por="antigo",
                      aprovacao_hash="antiga"), dict(id="b", derivada_de="c"),
                 dict(id="c", calendario_id="AF-004"), dict(id="d", derivada_de="d"),
                 dict(id="e", derivada_de="ausente")]
        a, b, _, d, e = app.normalizar_estado({"pecas": pecas})["pecas"]
        self.assertEqual((a["calendario_id"], b["calendario_id"]), ("AF-004", "AF-004"))
        self.assertEqual(a["status"], "rascunho")
        for p in (d, e):
            self.assertTrue(p["origem_invalida"])
            self.assertFalse(app._aprovacao_do_item(p))


class Recuperacao(unittest.TestCase):
    def test_falha_no_meio_da_restauracao_e_reabertura(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = str(Path(tmp) / "destino.db")
            destino = app.Banco("", caminho, False)
            destino.set("estado", {"projetos": ["anterior"]})
            destino.salvar_ativo("a", {"id": "a"}, b"anterior")
            origem = app.Banco("", str(Path(tmp) / "origem.db"), False)
            origem.set("estado", {"projetos": [{"id": "novo", "versao": 3}]})
            for chave in ("a", "b"):
                origem.salvar_ativo(chave, {"id": chave}, b"novo")
            backup = app.exportar_backup(origem)
            invalido = dict(backup, formato="plataforma-conteudo-backup-v1",
                            ativos=[backup["ativos"][0], dict(backup["ativos"][1], miniatura_sha256="")])
            with self.assertRaises(ValueError):
                app.restaurar_backup(destino, invalido)
            self.assertEqual(destino.obter_ativo("a")[1], b"anterior")
            self.assertEqual(destino.get("estado", {})["projetos"], ["anterior"])
            with patch.object(destino, "set", side_effect=app.BancoIndisponivel):
                with self.assertRaises(app.BancoIndisponivel):
                    app.restaurar_backup(destino, backup)
            self.assertIsNone(destino.obter_ativo("b"))
            app.restaurar_backup(destino, backup)
            reaberto = app.Banco("", caminho, False)
            self.assertEqual(app.exportar_backup(reaberto)["checksum_sha256"], backup["checksum_sha256"])
