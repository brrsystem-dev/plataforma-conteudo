import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("PLATAFORMA_SEGREDO", "segredo-de-teste-com-mais-de-32-caracteres!!")
os.environ.setdefault("GOOGLE_CLIENT_ID", "cliente-teste")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "segredo-google-teste")
os.environ.setdefault(
    "GOOGLE_REDIRECT_URI",
    "https://plataforma.andrefernandescorretor.com.br/auth/google/callback")
os.environ.setdefault("EMAILS_AUTORIZADOS", "andre@exemplo.com")
import app  # noqa: E402


def conversa_real(nome="Maria", **extra):
    base = {"nome": nome, "palavra_chave": "SIMULAR", "canal": "Instagram",
            "origem": {"publicacao_id": "p2-001",
                       "publicacao_titulo": "Comprar um apê",
                       "palavra_chave": "SIMULAR", "canal": "Instagram",
                       "atribuicao": "comprovada"},
            "qualificacao": {"renda_faixa": "até 3 salários", "fgts": "sim",
                             "regiao": "Zona Leste", "prazo": "3 meses",
                             "documentos_status": "parcial"},
            "etapa": "qualificacao", "proxima_acao": "Montar a conta",
            "proximo_retorno": "2027-01-05", "modo": "presencial"}
    base.update(extra)
    return app.criar_conversa(base, "andre@exemplo.com")


class TestCrm(unittest.TestCase):
    def test_qualificacao_origem_e_historico(self):
        c = conversa_real()
        self.assertTrue(c["qualificado"])
        self.assertEqual(c["origem"]["atribuicao"], "comprovada")
        c2 = app.atualizar_conversa(
            c, {"etapa": "visita_agendada",
                "visita": {"data": "2027-01-09", "realizada": False},
                "proxima_acao": "Confirmar visita"}, "andre@exemplo.com")
        self.assertEqual(c2["etapa"], "visita_agendada")
        self.assertEqual(len(c2["historico"]), 2)
        self.assertIn("qualificacao → visita_agendada",
                      c2["historico"][-1]["evento"])

    def test_origem_sem_publicacao_nao_recebe_atribuicao(self):
        c = app.criar_conversa({"nome": "João", "palavra_chave": "QUERO"},
                               "andre@exemplo.com")
        self.assertEqual(c["origem"]["atribuicao"], "desconhecida")
        self.assertFalse(c["qualificado"])

    def test_dados_minimos_bloqueia_documento_e_cpf(self):
        with self.assertRaises(ValueError):
            app.criar_conversa({"nome": "X", "cpf": "123"}, "a@b.com")
        with self.assertRaises(ValueError):
            app.criar_conversa({"nome": "123.456.789-00"}, "a@b.com")
        with self.assertRaises(ValueError):
            app.validar_dados_minimos({"qualificacao": {"documentos": "foto"}})

    def test_teste_ficticio_marcado_e_filtro(self):
        t = app.criar_conversa({"nome": "Fluxo"}, "a@b.com", teste=True)
        self.assertTrue(t["teste"])
        self.assertIn("TESTE", t["nome"])
        lista = [conversa_real(), t]
        self.assertEqual(len(app.filtrar_conversas(lista, incluir_teste=False)), 1)
        self.assertEqual(len(app.filtrar_conversas(lista, q="maria")), 1)
        self.assertEqual(len(app.filtrar_conversas(
            lista, etapa="qualificacao")), 1)
        self.assertEqual(len(app.filtrar_conversas(
            lista, origem="comprovada")), 1)


class TestIndicadores(unittest.TestCase):
    def test_ausencia_de_registro_nao_e_zero(self):
        estado = app.estado_padrao()
        estado["conversas"] = [app.criar_conversa({"nome": "Fluxo"}, "a@b.com",
                                                  teste=True)]
        r = app.indicadores(estado)
        self.assertFalse(r["tem_registro"])
        self.assertIsNone(r["conversas"])
        self.assertIsNone(r["vendas"])
        self.assertIsNone(r["por_etapa"]["venda"])
        self.assertEqual(r["excluidos"]["testes"], 1)
        self.assertIn("não é zero", r["recomendacao"]["texto"])

    def test_exclui_teste_duplicidade_e_atribuicao_desconhecida(self):
        estado = app.estado_padrao()
        estado["conversas"] = [
            conversa_real("Maria"),
            conversa_real("Maria"),  # duplicidade suspeita
            app.criar_conversa({"nome": "João", "palavra_chave": "QUERO",
                                "etapa": "perdido",
                                "perda": {"motivo": "renda não fecha"}},
                               "a@b.com"),
            app.criar_conversa({"nome": "Fluxo"}, "a@b.com", teste=True),
        ]
        r = app.indicadores(estado)
        self.assertEqual(r["conversas"], 2)
        self.assertEqual(r["excluidos"], {"testes": 1, "duplicidades": 1})
        self.assertEqual(r["qualificadas"], 1)
        self.assertEqual(r["vendas"], 0)  # zero real: há registro
        self.assertEqual(r["atribuicao"]["comprovada"], 1)
        self.assertEqual(r["atribuicao"]["desconhecida"], 1)
        self.assertEqual(len(r["atribuicao"]["por_publicacao"]), 1)
        self.assertEqual(r["perda_motivos"], {"renda não fecha": 1})
        self.assertIsNone(r["taxas"]["qualificacao"])  # amostra insuficiente

    def test_presencial_faceless_so_com_amostra(self):
        estado = app.estado_padrao()
        estado["conversas"] = (
            [conversa_real(f"P{i}", modo="presencial") for i in range(10)] +
            [conversa_real(f"F{i}", modo="faceless",
                           qualificacao={"renda_faixa": "", "fgts": "sim",
                                         "regiao": "", "prazo": ""})
             for i in range(3)])
        r = app.indicadores(estado)
        self.assertTrue(r["por_modo"]["presencial"]["amostra_suficiente"])
        self.assertEqual(r["por_modo"]["presencial"]["taxa_qualificacao"], 1.0)
        self.assertFalse(r["por_modo"]["faceless"]["amostra_suficiente"])
        self.assertIsNone(r["por_modo"]["faceless"]["taxa_qualificacao"])
        self.assertIsNotNone(r["taxas"]["qualificacao"])


class TestCalendarioManifesto(unittest.TestCase):
    def test_itens_status_pendencias_e_conflitos(self):
        estado = app.normalizar_estado(app.estado_padrao())
        itens = app.calendario_itens(estado)
        self.assertEqual(len(itens), 90)
        self.assertTrue(all(i["status_calendario"] == "planejado"
                            for i in itens))
        self.assertTrue(all(i["pendencias"] for i in itens))
        estado["calendario"]["itens"]["AF-001"] = {
            "status_calendario": "producao", "data_planejada": "2027-01-02",
            "pendencias": ["falta tabela"]}
        itens = app.calendario_itens(estado)
        primeiro = next(i for i in itens if i["id"] == "AF-001")
        self.assertEqual(primeiro["status_calendario"], "producao")
        self.assertEqual(primeiro["data_planejada"], "2027-01-02")
        conflitos = app.conflitos_calendario(itens)
        self.assertTrue(any(c["tipo"] == "mesma_data" for c in conflitos))

    def test_calendario_nunca_aprovado_na_normalizacao(self):
        estado = app.normalizar_estado(
            {"calendario": {"aprovado": True, "itens": {}}})
        self.assertFalse(estado["calendario"]["aprovado"])

    def test_manifesto_marca_dagua_e_creci_nunca_automatico(self):
        peca = app.peca_p2_001()
        peca.update({"status": "aprovada", "aprovado_por": "andre@exemplo.com",
                     "aprovado_em": "2027-01-03T00:00:00Z",
                     "aprovacao_hash": "abc", "tipo_peca": "anuncio_imovel"})
        manifesto = app.manifesto_exportacao(
            peca, app.normalizar_estado(app.estado_padrao()))
        self.assertEqual(manifesto["marca_dagua"], "@Afernandescorretor")
        self.assertIn("nunca em frente ao rosto",
                      manifesto["marca_dagua_regra"])
        self.assertFalse(manifesto["creci_na_peca"])  # nem anúncio liga sozinho
        peca["creci_na_peca"] = True  # comando explícito do Andre
        self.assertTrue(app.manifesto_exportacao(
            peca, app.normalizar_estado(app.estado_padrao()))["creci_na_peca"])


class TestHttpP345(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.banco_original = app.BANCO
        app.BANCO = app.Banco("", caminho=str(Path(cls.tmp.name) / "p345.db"))
        estado = app.estado_padrao()
        estado["pecas"].append(app.peca_p2_001())
        app.BANCO.set("estado", estado)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()
        token = app.criar_sessao("andre@exemplo.com")
        cls.sessao = f"sessao={token}"
        cls.csrf = app.csrf_da_sessao(token)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        app.BANCO = cls.banco_original
        cls.tmp.cleanup()

    def req(self, method, path, body=None, auth=True, csrf=True):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Host": "127.0.0.1"}
        if auth:
            headers["Cookie"] = self.sessao
        if body is not None:
            headers["Content-Type"] = "application/json"
            if csrf:
                headers["X-CSRF"] = self.csrf
            body = json.dumps(body)
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        data = resp.read()
        result = resp.status, data
        conn.close()
        return result

    def test_auth_obrigatoria_nos_endpoints_novos(self):
        for path in ("/api/conversas", "/api/resultados", "/api/calendario"):
            self.assertEqual(self.req("GET", path, auth=False)[0], 401)
        self.assertEqual(self.req("POST", "/api/conversas/teste", {},
                                  auth=False)[0], 401)
        self.assertEqual(self.req("POST", "/api/conversas/teste", {},
                                  csrf=False)[0], 403)

    def test_crm_teste_isolado_fora_dos_indicadores(self):
        status, body = self.req("POST", "/api/conversas/teste",
                                {"nome": "Fluxo CRM", "palavra_chave": "TESTE"})
        self.assertEqual(status, 200)
        estado = json.loads(body)["estado"]
        teste = estado["conversas"][-1]
        self.assertTrue(teste["teste"])
        status, body = self.req("GET", "/api/resultados")
        r = json.loads(body)["resultados"]
        # Teste nunca entra na contagem real (ausência é None, ver unitário).
        reais = [c for c in app.BANCO.get("estado", {})["conversas"]
                 if not c.get("teste")]
        self.assertEqual(r["conversas"], len(reais) or None)
        self.assertGreaterEqual(r["excluidos"]["testes"], 1)
        status, body = self.req("GET", "/api/conversas?incluir_teste=0")
        self.assertTrue(all(not c["teste"]
                            for c in json.loads(body)["conversas"]))

    def test_crm_real_atualizar_e_bloqueio_dado_sensivel(self):
        status, body = self.req("POST", "/api/conversas", {
            "nome": "Maria", "palavra_chave": "SIMULAR", "canal": "Instagram",
            "origem": {"publicacao_id": "p2-001",
                       "publicacao_titulo": "Comprar um apê",
                       "palavra_chave": "SIMULAR", "canal": "Instagram",
                       "atribuicao": "comprovada"},
            "qualificacao": {"renda_faixa": "até 3 salários", "fgts": "sim",
                             "regiao": "Zona Leste", "prazo": "3 meses"},
            "etapa": "qualificacao", "proxima_acao": "Montar a conta",
            "modo": "presencial"})
        self.assertEqual(status, 200)
        conversa = json.loads(body)["estado"]["conversas"][-1]
        self.assertTrue(conversa["qualificado"])
        status, body = self.req("POST", "/api/conversas/atualizar", {
            "id": conversa["id"], "etapa": "proposta",
            "proposta": {"status": "enviada"},
            "visita": {"data": "2027-01-09", "realizada": True}})
        self.assertEqual(status, 200)
        atualizada = next(c for c in json.loads(body)["estado"]["conversas"]
                          if c["id"] == conversa["id"])
        self.assertEqual(atualizada["etapa"], "proposta")
        self.assertGreaterEqual(len(atualizada["historico"]), 2)
        self.assertEqual(self.req("POST", "/api/conversas",
                                  {"nome": "X", "cpf": "1"})[0], 400)

    def test_calendario_reprogramar_e_travas_de_aprovacao(self):
        status, body = self.req("GET", "/api/calendario")
        self.assertEqual(status, 200)
        dados = json.loads(body)
        self.assertFalse(dados["calendario_aprovado"])
        self.assertEqual(len(dados["itens"]), 90)
        self.assertEqual(self.req("POST", "/api/calendario/aprovar", {})[0], 403)
        self.assertEqual(self.req("POST", "/api/calendario/atualizar", {
            "id": "AF-001", "status_calendario": "aprovado"})[0], 422)
        status, _ = self.req("POST", "/api/calendario/atualizar", {
            "id": "AF-001", "status_calendario": "producao",
            "data_planejada": "2027-01-02", "pendencia": "falta tabela"})
        self.assertEqual(status, 200)
        _, body = self.req("GET", "/api/calendario")
        item = next(i for i in json.loads(body)["itens"] if i["id"] == "AF-001")
        self.assertEqual(item["data_planejada"], "2027-01-02")
        self.assertEqual(item["status_calendario"], "producao")
        self.assertIn("falta tabela", item["pendencias"])

    def test_exportacao_so_aprovada_com_manifesto(self):
        self.assertEqual(self.req("POST", "/api/pecas/exportar",
                                  {"id": "p2-001"})[0], 403)
        status, _ = self.req("POST", "/api/pecas/status",
                             {"id": "p2-001", "status": "aprovada"})
        self.assertEqual(status, 200)
        status, body = self.req("POST", "/api/pecas/exportar",
                                {"id": "p2-001"})
        self.assertEqual(status, 200)
        pacote = json.loads(body)["pacote"]
        manifesto = pacote["manifesto"]
        self.assertEqual(manifesto["versao"], pacote["versao"])
        self.assertEqual(manifesto["aprovado_por"], "andre@exemplo.com")
        self.assertTrue(manifesto["aprovacao_hash"])
        self.assertIn("fontes", manifesto)
        self.assertFalse(manifesto["creci_na_peca"])
        self.assertEqual(len(pacote["arte_svg"]), 6)
        self.assertIn("@Afernandescorretor", pacote["arte_svg"][0])
        self.assertNotIn("CRECI", pacote["arte_svg"][0])

    def test_memoria_marca_persistencia_e_travas(self):
        url = "/api/oficina/marca"
        regras = dict(pilares="Mobilidade\nVisita", bons="Como decidir?",
                      proibicoes="renda alta", maus="venha conhecer")
        for kwargs, esperado in (({"auth": False}, 401), ({"csrf": False}, 403)):
            self.assertEqual(self.req("POST", url, regras, **kwargs)[0], esperado)
        self.assertEqual(self.req("POST", url, regras)[0], 200)
        try:
            atual = json.loads(self.req("GET", "/api/state")[1])["estado"]
            for k, v in regras.items():
                self.assertEqual(atual["oficina"][k], v)
            dados = dict(tema="Renda ALTA", publico="Casais", tom="direto", modelo="capa", quantidade="3")
            self.assertEqual(self.req("POST", "/api/oficina/plano", dados)[0], 400)
            self.assertEqual(len(app.BANCO.get("estado", {})["pecas"]), len(atual["pecas"]))
            dados["tema"] = "Bairro"
            codigo, corpo = self.req("POST", "/api/oficina/plano", dados)
            self.assertEqual(codigo, 200)
            plano = json.loads(corpo)["estado"]["pecas"][-3:]
            self.assertEqual([p["estrategia"]["pilar"] for p in plano], ["Mobilidade", "Visita", "Mobilidade"])
            self.assertTrue(all(not p["creci_na_peca"] and not p["data"] for p in plano))
            alvo = {"id": plano[0]["id"]}
            aprovar = dict(alvo, status="aprovada")
            self.assertEqual(self.req("POST", "/api/pecas/status", aprovar)[0], 200)
            self.assertEqual(self.req("POST", url, dict(regras, proibicoes="deslocamento"))[0], 200)
            self.assertEqual(self.req("POST", "/api/pecas/exportar", alvo)[0], 422)
            self.assertEqual(self.req("POST", "/api/pecas/status", aprovar)[0], 422)
        finally:
            self.req("POST", url, dict.fromkeys(regras, ""))

    def test_oficina(self):
        url = "/api/oficina/plano"
        dados = dict(tema="Primeiro imóvel", publico="Casais", tom="direto", modelo="guia", quantidade="3")
        for opcoes, codigo in [({"auth": False}, 401), ({"csrf": False}, 403)]:
            self.assertEqual(self.req("POST", url, dados, **opcoes)[0], codigo)
        self.assertEqual(self.req("POST", url, {})[0], 400)
        antes = len(app.BANCO.get("estado", {})["pecas"])
        self.assertEqual(self.req("POST", url, dados)[0], 200)
        self.assertEqual(self.req("POST", url, dados)[0], 409)
        estado = json.loads(self.req("GET", "/api/state")[1])["estado"]
        self.assertFalse(estado["calendario"]["aprovado"])
        self.assertEqual(estado["oficina"]["tema"], dados["tema"])
        self.assertEqual(len(estado["pecas"]), antes + 3)
        p = estado["pecas"][-1]
        self.assertFalse(p["exportavel"])
        self.assertEqual(p["data"], "")
        self.assertNotIn(b"<image", app.arte_pagina_svg(p, 0))
        alvo = {"id": p["id"]}
        self.assertEqual(self.req("POST", "/api/pecas/exportar", alvo)[0], 403)
        for status in ("aprovada", "rascunho"):
            self.assertEqual(self.req("POST", "/api/pecas/status", dict(alvo, status=status))[0], 200)
            codigo = 200 if status == "aprovada" else 403
            self.assertEqual(self.req("POST", "/api/pecas/exportar", alvo)[0], codigo)

    def test_rodada_dois(self):
        analisar = "/api/oficina/analisar"
        exato = "/api/oficina/exato"
        for path in (analisar, exato):
            self.assertEqual(self.req("POST", path, {}, auth=False)[0], 401)
            self.assertEqual(self.req("POST", path, {}, csrf=False)[0], 403)
        fonte = "CRECI • aprovação garantida • copiar exatamente"
        codigo, corpo = self.req("POST", analisar, {"referencia": fonte})
        self.assertEqual(codigo, 200)
        leitura = json.loads(corpo)
        self.assertGreaterEqual(len(leitura["fonte"]), 3)
        self.assertFalse(leitura["adaptacao"])
        self.assertNotIn(fonte, leitura["proposta"])
        dados = dict(modelo="prova", textos=["Aprovação garantida"], kit={"texto": "#deadbe"})
        codigo, corpo = self.req("POST", exato, dados)
        self.assertEqual(codigo, 200)
        p = json.loads(corpo)["estado"]["pecas"][-1]
        self.assertTrue(p["compliance"]["bloqueios"])
        self.assertEqual(self.req("POST", "/api/pecas/status", dict(id=p["id"], status="aprovada"))[0], 422)
        estado = json.loads(self.req("GET", "/api/state")[1])["estado"]
        self.assertEqual(estado["oficina"]["kit"]["texto"], "#deadbe")
        self.assertFalse(estado["calendario"]["aprovado"])

    def test_exportacao_exata_e_reaprovacao(self):
        import xml.etree.ElementTree as ET
        texto = "  Primeiro imóvel?\n  <Compare> A & B.  "
        dados = dict(modelo="comparar", textos=[texto, "Segunda página"], kit={"fundo": "#123456"})
        codigo, corpo = self.req("POST", "/api/oficina/exato", dados)
        self.assertEqual(codigo, 200)
        p = json.loads(corpo)["estado"]["pecas"][-1]
        alvo = {"id": p["id"]}
        self.assertEqual(self.req("POST", "/api/pecas/status", dict(alvo, status="aprovada"))[0], 200)
        codigo, corpo = self.req("POST", "/api/pecas/exportar", alvo)
        self.assertEqual(codigo, 200)
        paginas = json.loads(corpo)["pacote"]["arte_svg"]
        self.assertEqual(len(paginas), 2)
        self.assertEqual(ET.fromstring(paginas[0]).find("{*}desc").text, texto)
        self.assertIn("#123456", paginas[1])
        arte = p["arte"]
        arte["kit"]["fundo"] = "#567890"
        self.assertEqual(self.req("POST", "/api/pecas/atualizar", dict(alvo, campos={"arte": arte}))[0], 200)
        self.assertEqual(self.req("POST", "/api/pecas/exportar", alvo)[0], 403)
        codigo, svg = self.req("GET", f"/api/pecas/{p['id']}/arte/0.svg")
        self.assertEqual(codigo, 200)
        self.assertIn(b"#567890", svg)
        self.assertNotIn(b"CRECI", svg)

    def test_interface_p345(self):
        js = (Path(app.BASE) / "static" / "app.js").read_text(encoding="utf-8")
        for termo in ("CRM privado", "teste fictícia", "fora dos indicadores",
                      "Planejamento não é aprovação", "não aprovado",
                      "Reprogramar para", "Conflitos para resolver",
                      "ausência de registro, não zero",
                      "Presencial x faceless", "amostra",
                      "Recomendação com evidência", "Motivos de perda",
                      "Atribuição por publicação", "Dados mínimos",
                      "CRECI na peça", "Não incluir (padrão)"):
            self.assertIn(termo, js)


if __name__ == "__main__":
    unittest.main()
