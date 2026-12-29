import base64
import http.client
import json
import os
import sys
import tempfile
import types
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("PLATAFORMA_SEGREDO", "segredo-de-teste-com-mais-de-32-caracteres!!")
os.environ.setdefault("GOOGLE_CLIENT_ID", "cliente-teste")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "segredo-google-teste")
os.environ.setdefault("GOOGLE_REDIRECT_URI", "https://plataforma.andrefernandescorretor.com.br/auth/google/callback")
os.environ.setdefault("EMAILS_AUTORIZADOS", "andre@exemplo.com")
import app  # noqa: E402


def id_token(nonce):
    def b64(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")
    return b64({"alg": "RS256"}) + "." + b64({
        "iss": "https://accounts.google.com", "aud": app.GOOGLE_CLIENT_ID,
        "exp": int(time.time()) + 300, "nonce": nonce}) + ".assinatura-mock"


class TestPacote(unittest.TestCase):
    def setUp(self):
        app._tentativas.clear()

    def test_base_agencia360(self):
        base = app.carregar_base()
        self.assertEqual(len(base["esteira"]), 90)
        self.assertEqual(len(base["biblia"]), 720)
        self.assertEqual(len(base["calendario_janeiro"]), 7)
        self.assertGreaterEqual(len(base["galeria"]), 90)
        self.assertEqual(len({(b["_fonte"], b["_formato"]) for b in base["biblia"]}), 8)

    def test_sem_referencia_privada_na_galeria(self):
        texto = json.dumps(app.carregar_base()["galeria"]).lower()
        self.assertNotIn("captura de tela", texto)
        self.assertNotIn("referencias", texto)

    def test_conflitos_sinalizados(self):
        junto = " ".join(app.CONFLITOS)
        for termo in ("São Paulo inteira", "Marca dágua", "Cor livre", "Cury",
                      "fonte oficial", "autorizado", "Família exata", "avatar"):
            self.assertIn(termo, junto)

    def test_sessao_assinada_e_autorizada(self):
        token = app.criar_sessao("Andre@Exemplo.com")
        self.assertTrue(app.sessao_valida(token))
        self.assertEqual(app.email_da_sessao(token), "andre@exemplo.com")
        self.assertFalse(app.sessao_valida(token[:-2] + "xx"))
        self.assertFalse(app.sessao_valida(app.criar_sessao("outro@exemplo.com")))
        self.assertFalse(app.sessao_valida(""))

    def test_sqlite_persiste(self):
        with tempfile.TemporaryDirectory() as tmp:
            banco = app.Banco("", caminho=str(Path(tmp) / "t.db"))
            banco.set("estado", {"pecas": [{"titulo": "Teste"}]})
            banco2 = app.Banco("", caminho=str(Path(tmp) / "t.db"))
            self.assertEqual(banco2.get("estado", {})["pecas"][0]["titulo"], "Teste")

    def test_producao_exige_oauth_sem_senha(self):
        original = (app.PRODUCAO, app.PUBLIC_HOST, app.SEGREDO, app.GOOGLE_CLIENT_ID,
                    app.GOOGLE_CLIENT_SECRET, app.GOOGLE_REDIRECT_URI, app.EMAILS_AUTORIZADOS, app.DATABASE_URL)
        try:
            app.PRODUCAO, app.PUBLIC_HOST = True, "plataforma.andrefernandescorretor.com.br"
            app.SEGREDO = "x" * 40
            app.GOOGLE_CLIENT_ID = app.GOOGLE_CLIENT_SECRET = app.GOOGLE_REDIRECT_URI = app.EMAILS_AUTORIZADOS = ""
            with self.assertRaises(SystemExit) as ctx:
                app.validar_config()
            for nome in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REDIRECT_URI", "EMAILS_AUTORIZADOS"):
                self.assertIn(nome, str(ctx.exception))
            app.GOOGLE_CLIENT_ID = "cliente"
            app.GOOGLE_CLIENT_SECRET = "segredo"
            app.GOOGLE_REDIRECT_URI = "https://plataforma.andrefernandescorretor.com.br/auth/google/callback"
            app.EMAILS_AUTORIZADOS = "andre@exemplo.com"
            app.DATABASE_URL = "postgresql://usuario:segredo@db.exemplo.com:5432/plataforma"
            app.validar_config()  # não exige PLATAFORMA_SENHA
            app.GOOGLE_REDIRECT_URI = "http://plataforma.andrefernandescorretor.com.br/auth/google/callback"
            with self.assertRaises(SystemExit):
                app.validar_config()
        finally:
            (app.PRODUCAO, app.PUBLIC_HOST, app.SEGREDO, app.GOOGLE_CLIENT_ID,
             app.GOOGLE_CLIENT_SECRET, app.GOOGLE_REDIRECT_URI, app.EMAILS_AUTORIZADOS, app.DATABASE_URL) = original

    def test_identidade_autorizada_nao_autorizada_e_nao_verificada(self):
        token = {"access_token": "mock", "token_type": "Bearer", "id_token": id_token("nonce-1")}
        with patch.object(app, "buscar_userinfo", return_value={"email": "ANDRE@exemplo.com", "email_verified": True}):
            self.assertEqual(app.validar_identidade_google(token, "nonce-1"), "andre@exemplo.com")
        with patch.object(app, "buscar_userinfo", return_value={"email": "outro@exemplo.com", "email_verified": True}):
            with self.assertRaises(PermissionError):
                app.validar_identidade_google(token, "nonce-1")
        with patch.object(app, "buscar_userinfo", return_value={"email": "andre@exemplo.com", "email_verified": False}):
            with self.assertRaises(PermissionError):
                app.validar_identidade_google(token, "nonce-1")
        with self.assertRaises(ValueError):
            app.validar_identidade_google(token, "nonce-errado")

    def test_aprovacao_legada_sem_autoria_vira_teste_rascunho(self):
        estado = app.normalizar_estado({"pecas": [{"id": "1", "titulo": "A conta que cabe no seu mês", "cta": "CASA", "status": "aprovada", "origem": "desconhecida"}]})
        peca = estado["pecas"][0]
        self.assertEqual(peca["status"], "rascunho")
        self.assertTrue(peca["teste"])
        self.assertFalse(peca["exportavel"])
        self.assertEqual(peca["formato"], "Não informado")
        self.assertIn("legado sem autoria", peca["origem"])

    def test_interface_travas_status_paginacao_e_vazio(self):
        js = (Path(app.BASE) / "static" / "app.js").read_text(encoding="utf-8")
        for termo in ("Exportar só peça aprovada pelo Andre", "planejada · rascunho",
                      "Nenhuma conversa registrada", "94 referências",
                      "original privado ainda não sincronizado",
                      "opção(ões) encontradas de 720", "Página ${pagina + 1} de ${paginas}",
                      "Detalhe da peça", "Legenda ainda não preenchida"):
            self.assertIn(termo, js)
        self.assertIn('aprovada(p) ? "" : `<button data-status=', js)


    def test_producao_sem_postgres_falha_fechada(self):
        for url in ("", "sqlite:///tmp/x.db", "postgresql://sem-usuario/db", "https://exemplo.com/db"):
            self.assertFalse(app.database_url_valida(url))
            st = app.infraestrutura_status(url, producao=True)
            self.assertFalse(st["ok"]); self.assertTrue(st["infraestrutura_pendente"])
            self.assertEqual(st["persistencia"], "indisponivel")
            with self.assertRaises(app.BancoIndisponivel):
                app.Banco(url, producao=True)
        self.assertTrue(app.database_url_valida("postgresql://usuario:segredo@db.exemplo.com:5432/plataforma"))

    def test_schema_backup_e_peca_teste_sobrevive_nova_instancia(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = str(Path(tmp) / "estado.db")
            banco = app.Banco("", caminho=caminho, producao=False)
            estado = app.estado_padrao()
            estado["pecas"].append({"id": "teste1", "titulo": "Peça de teste de persistência", "status": "rascunho", "teste": True})
            banco.set("estado", estado)
            # Nova instância simula processo após redeploy no mesmo banco durável.
            banco2 = app.Banco("", caminho=caminho, producao=False)
            self.assertEqual(banco2.saude()["schema_versao"], app.SCHEMA_VERSAO)
            self.assertEqual(banco2.get("estado", {})["pecas"][0]["id"], "teste1")
            backup = app.exportar_backup(banco2)
            banco3 = app.Banco("", caminho=str(Path(tmp) / "restaurado.db"), producao=False)
            restaurado = app.restaurar_backup(banco3, backup)
            self.assertTrue(restaurado["pecas"][0]["teste"])
            with self.assertRaises(ValueError):
                app.restaurar_backup(banco3, {"formato": "errado"})

    def test_postgres_mock_schema_crud_e_redeploy(self):
        compartilhado = {"estado": {}, "migrations": {}, "audit": []}
        class Cursor:
            def __init__(self): self.row = None
            def fetchone(self): return self.row
        class Conn:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def execute(self, sql, params=()):
                cur = Cursor(); q = " ".join(sql.split()).lower()
                if q.startswith("insert into schema_migrations"):
                    compartilhado["migrations"].setdefault(params[0], params[1])
                elif q.startswith("insert into estado"):
                    compartilhado["estado"][params[0]] = params[1]
                elif q.startswith("select valor from estado"):
                    valor = compartilhado["estado"].get(params[0])
                    cur.row = (valor,) if valor is not None else None
                elif q.startswith("select max(versao)"):
                    cur.row = (max(compartilhado["migrations"]),)
                elif q.startswith("insert into ativos"):
                    compartilhado.setdefault("ativos", {})[params[0]] = (params[1], params[2])
                elif q.startswith("select metadados, miniatura from ativos where"):
                    row = compartilhado.get("ativos", {}).get(params[0])
                    cur.row = row
                elif q.startswith("select metadados, miniatura from ativos"):
                    cur.row = None
                elif q.startswith("insert into audit_logs"):
                    compartilhado["audit"].append(params)
                return cur
        fake = types.ModuleType("psycopg"); fake.connect = lambda url, connect_timeout=5: Conn()
        url = "postgresql://usuario:segredo@db.exemplo.com:5432/plataforma"
        with patch.dict(sys.modules, {"psycopg": fake}):
            banco = app.Banco(url, producao=True)
            estado = app.estado_padrao(); estado["pecas"].append({"id": "pg1", "titulo": "Teste Postgres", "teste": True, "status": "rascunho"})
            banco.set("estado", estado); banco.auditar("teste", "andre@exemplo.com", "sem sensivel")
            banco2 = app.Banco(url, producao=True)  # novo processo/redeploy simulado
            self.assertEqual(banco2.saude(), {"ok": True, "persistencia": "postgres", "schema_versao": app.SCHEMA_VERSAO, "infraestrutura_pendente": False})
            self.assertEqual(banco2.get("estado", {})["pecas"][0]["id"], "pg1")
            self.assertEqual(len(compartilhado["audit"]), 1)

    def test_interface_p1_dez_areas_e_design(self):
        html = (Path(app.BASE) / "static" / "index.html").read_text(encoding="utf-8")
        js = (Path(app.BASE) / "static" / "app.js").read_text(encoding="utf-8")
        css = (Path(app.BASE) / "static" / "style.css").read_text(encoding="utf-8")
        for aba in ("hoje", "criar", "calendario", "biblioteca", "imagens", "conversas", "agencia", "resultados", "marca", "compliance"):
            self.assertIn(f'data-aba="{aba}"', html); self.assertIn(f'data-painel="{aba}"', html)
        for termo in ("O que precisa avançar para vender hoje?", "Infraestrutura pendente", "Miniatura autenticada", "Estoque criativo pesquisável", "Seleção estratégica", "Sem número inventado", "Peça de teste de persistência"):
            self.assertIn(termo, js)
        for termo in ("#202722", "#F4F4F1", "#E2E7D9", "#E7B746", "232px", "@media(max-width:900px)", "position:fixed", "@media(max-width:430px)", "overflow-x:hidden", "minmax(min(280px,100%),1fr)", ":focus-visible"):
            self.assertIn(termo, css)

    def test_estado_oauth(self):
        state, nonce, cookie = app.criar_estado_oauth()
        self.assertEqual(app.validar_estado_oauth(cookie, state), nonce)
        self.assertEqual(app.validar_estado_oauth(cookie, "invalido"), "")
        self.assertEqual(app.validar_estado_oauth(cookie + "x", state), "")


class TestHttpOAuth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.banco_original = app.BANCO
        app.BANCO = app.Banco("", caminho=str(Path(cls.tmp.name) / "http.db"))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        app.BANCO = cls.banco_original
        cls.tmp.cleanup()

    def req(self, method, path, headers=None, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, body=body, headers={"Host": "127.0.0.1", **(headers or {})})
        resp = conn.getresponse()
        data = resp.read()
        result = resp.status, dict(resp.getheaders()), data
        conn.close()
        return result

    def login_cookie(self):
        status, headers, _ = self.req("GET", "/auth/google/login")
        self.assertEqual(status, 303)
        location = headers["Location"]
        q = parse_qs(urlparse(location).query)
        cookie_estado = headers["Set-Cookie"].split(";")[0]
        return q["state"][0], q["nonce"][0], cookie_estado

    def test_fluxo_completo_e_escrita_csrf(self):
        status, _, body = self.req("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("Entrar com Google", body.decode())
        self.assertNotIn('type="password"', body.decode())
        self.assertEqual(self.req("GET", "/api/state")[0], 401)

        state, nonce, cookie_estado = self.login_cookie()
        token = {"access_token": "mock", "token_type": "Bearer", "id_token": id_token(nonce)}
        with patch.object(app, "trocar_codigo", return_value=token), \
             patch.object(app, "buscar_userinfo", return_value={"email": "andre@exemplo.com", "email_verified": True}):
            status, headers, _ = self.req("GET", f"/auth/google/callback?code=mock&state={state}",
                                          {"Cookie": cookie_estado})
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/")
        # http.client dict guarda só o último Set-Cookie: a sessão.
        sessao = headers["Set-Cookie"].split(";")[0]
        self.assertIn("HttpOnly", headers["Set-Cookie"])
        self.assertIn("SameSite=Strict", headers["Set-Cookie"])

        status, _, body = self.req("GET", "/api/state", {"Cookie": sessao})
        self.assertEqual(status, 200)
        estado = json.loads(body)
        self.assertEqual(estado["usuario"], "andre@exemplo.com")
        self.assertEqual(len(estado["base"]["esteira"]), 90)
        self.assertEqual(len(estado["base"]["biblia"]), 720)

        payload = json.dumps({"titulo": "Peça teste"})
        status, _, _ = self.req("POST", "/api/pecas", {"Cookie": sessao, "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 403)
        status, _, _ = self.req("POST", "/api/pecas",
                                {"Cookie": sessao, "Content-Type": "application/json", "X-CSRF": estado["csrf"]}, payload)
        self.assertEqual(status, 200)
        status, headers, _ = self.req("POST", "/api/logout",
                                      {"Cookie": sessao, "Content-Type": "application/json", "X-CSRF": estado["csrf"]}, "{}")
        self.assertEqual(status, 200)
        self.assertIn("Max-Age=0", headers["Set-Cookie"])

    def test_exportacao_so_aprovada_e_metadados(self):
        state, nonce, cookie_estado = self.login_cookie()
        token = {"access_token": "mock", "token_type": "Bearer", "id_token": id_token(nonce)}
        with patch.object(app, "trocar_codigo", return_value=token), patch.object(app, "buscar_userinfo", return_value={"email": "andre@exemplo.com", "email_verified": True}):
            _, headers, _ = self.req("GET", f"/auth/google/callback?code=mock&state={state}", {"Cookie": cookie_estado})
        sessao = headers["Set-Cookie"].split(";")[0]
        _, _, body = self.req("GET", "/api/state", {"Cookie": sessao}); csrf = json.loads(body)["csrf"]
        h = {"Cookie": sessao, "Content-Type": "application/json", "X-CSRF": csrf}
        payload = json.dumps({"titulo": "Peça exportável", "formato": "Carrossel", "data": "2027-01-06", "cta": "casa", "legenda": "Legenda real", "direcao": "Direção real"})
        status, _, body = self.req("POST", "/api/pecas", h, payload); self.assertEqual(status, 200)
        peca = json.loads(body)["estado"]["pecas"][-1]
        self.assertEqual((peca["formato"], peca["data"], peca["cta"], peca["status"]), ("Carrossel", "2027-01-06", "CASA", "rascunho"))
        status, _, body = self.req("POST", "/api/pecas/exportar", h, json.dumps({"id": peca["id"]}))
        self.assertEqual(status, 403); self.assertIn("só peça aprovada", body.decode())
        status, _, body = self.req("POST", "/api/pecas/status", h, json.dumps({"id": peca["id"], "status": "aprovada"}))
        aprovada = json.loads(body)["estado"]["pecas"][-1]
        self.assertEqual(aprovada["aprovado_por"], "andre@exemplo.com"); self.assertTrue(aprovada["exportavel"])
        status, _, body = self.req("POST", "/api/pecas/exportar", h, json.dumps({"id": peca["id"]}))
        self.assertEqual(status, 200); self.assertEqual(json.loads(body)["pacote"]["legenda"], "Legenda real")


    def test_healthz_degradado_sem_postgres_e_escrita_bloqueada(self):
        original = (app.PRODUCAO, app.DATABASE_URL, app.BANCO)
        try:
            app.PRODUCAO = True; app.DATABASE_URL = ""; app.BANCO = None
            status, _, body = self.req("GET", "/healthz")
            dados = json.loads(body)
            self.assertEqual(status, 503); self.assertFalse(dados["ok"])
            self.assertEqual(dados["persistencia"], "indisponivel"); self.assertTrue(dados["infraestrutura_pendente"])
        finally:
            app.PRODUCAO, app.DATABASE_URL, app.BANCO = original

    def test_miniatura_exige_login(self):
        self.assertEqual(self.req("GET", "/api/imagens/0/miniatura.svg")[0], 401)

    def test_callback_state_invalido_e_nao_autorizado(self):
        app._tentativas.clear()
        status, headers, _ = self.req("GET", "/auth/google/callback?code=mock&state=invalido")
        self.assertEqual((status, headers["Location"]), (303, "/?erro=login"))

        state, nonce, cookie_estado = self.login_cookie()
        token = {"access_token": "mock", "token_type": "Bearer", "id_token": id_token(nonce)}
        with patch.object(app, "trocar_codigo", return_value=token), \
             patch.object(app, "buscar_userinfo", return_value={"email": "outro@exemplo.com", "email_verified": True}):
            status, headers, _ = self.req("GET", f"/auth/google/callback?code=mock&state={state}",
                                          {"Cookie": cookie_estado})
        self.assertEqual((status, headers["Location"]), (303, "/?erro=nao-autorizado"))


if __name__ == "__main__":
    unittest.main()
