"""Plataforma de Conteúdo André Fernandes — ferramenta pessoal, uso único.

Stack: Python (biblioteca padrão) + Postgres obrigatório em produção; SQLite só desenvolvimento/teste local.
Nada publica, nada envia, nada gasta. Publicação só manual, com aprovação do Andre.

Segurança:
- Login somente Google OAuth, com e-mail verificado e presente em
  EMAILS_AUTORIZADOS. Não existe senha própria da plataforma.
- Em produção, segredo forte, credenciais Google, redirect HTTPS exato,
  lista de e-mails e DATABASE_URL Postgres válida são obrigatórios. Sem
  banco válido, sobe só em modo degradado: aviso/healthz 503 e nenhuma
  escrita ou exportação; nunca há fallback SQLite silencioso.
- State e nonce validados; code trocado no endpoint Google e identidade
  conferida no userinfo via TLS. Sessão HttpOnly, SameSite=Strict, Secure em
  produção, HMAC e validade de 12 horas. CSRF nas escritas.
- Nenhum segredo no código ou em log.
"""
import hashlib
import hmac
import json
import os
import re
import base64
import secrets
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

BASE = Path(__file__).parent
STATIC = BASE / "static"
DATA_FILE = BASE / "data" / "agencia360.json"
def env_limpa(nome, padrao=""):
    return os.getenv(nome, padrao).strip()

PORT = int(env_limpa("PORT", "8050"))
PUBLIC_HOST = env_limpa("PUBLIC_HOST")
PRODUCAO = bool(PUBLIC_HOST) or env_limpa("AMBIENTE") == "producao"
SEGREDO = env_limpa("PLATAFORMA_SEGREDO")
DATABASE_URL = env_limpa("DATABASE_URL")
GOOGLE_CLIENT_ID = env_limpa("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = env_limpa("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = env_limpa("GOOGLE_REDIRECT_URI")
EMAILS_AUTORIZADOS = env_limpa("EMAILS_AUTORIZADOS")
SESSAO_SEGUNDOS = 12 * 3600
OAUTH_SEGUNDOS = 600
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

CONFLITOS = [
    "Posicionamento vigente: São Paulo inteira. Zona Sul só como campanha ou série, nunca fachada.",
    "Peça limpa: sem CRECI, nome ou assinatura na arte. CRECI fica no perfil e no controle interno.",
    "Cor livre por tema. Paleta do manual é referência, não trava.",
    "Cury em formalização e comissão: não confirmados. Não usar em peça sem confirmação do Andre.",
    "Taxas e subfaixa MCMV 2027: fontes divergiram. Nenhum número sem fonte oficial vigente com data.",
    "Imóvel só autorizado, com tabela vigente. Sem tabela, a peça é educativa, não oferta.",
    "Família exata Carlos, Sandra, Duda e Bob, sem selo na arte e nunca como caso real.",
    "Avatar 3D identificado como avatar quando público. Nada publica sem aprovação do Andre.",
]

# ---------------------------------------------------------------- persistência
SCHEMA_VERSAO = 2
MIGRACOES = [
    (1, "estado chave/valor"),
    (2, "auditoria e versao de schema"),
]


class BancoIndisponivel(RuntimeError):
    """Persistência indisponível sem expor URL, credencial ou dado sensível."""


def database_url_valida(url):
    """Aceita somente URL Postgres completa; não devolve nem registra a URL."""
    try:
        u = urlparse((url or "").strip())
        return bool(
            u.scheme in {"postgres", "postgresql"}
            and u.hostname and u.username and u.path.strip("/")
            and not u.fragment
        )
    except (ValueError, AttributeError):
        return False


def infraestrutura_status(url=None, producao=None):
    url = DATABASE_URL if url is None else url
    producao = PRODUCAO if producao is None else producao
    if producao and not database_url_valida(url):
        return {
            "ok": False,
            "persistencia": "indisponivel",
            "infraestrutura_pendente": True,
            "aviso": "Infraestrutura pendente: configure DATABASE_URL Postgres válida no Render. Escrita e exportação bloqueadas; nenhum fallback SQLite em produção.",
        }
    return {
        "ok": True,
        "persistencia": "postgres" if database_url_valida(url) else "sqlite-dev",
        "infraestrutura_pendente": False,
        "aviso": "",
    }


class Banco:
    """Estado JSON com schema idempotente.

    Produção exige Postgres. SQLite existe somente para desenvolvimento e
    testes locais explicitamente fora de produção.
    """

    def __init__(self, url="", caminho=None, producao=None):
        self.url = (url or "").strip()
        self.producao = PRODUCAO if producao is None else producao
        self.caminho = caminho or env_limpa("PLATAFORMA_DB", str(BASE / "plataforma.db"))
        if self.producao and not database_url_valida(self.url):
            raise BancoIndisponivel("DATABASE_URL Postgres válida é obrigatória em produção.")
        if self.url and not database_url_valida(self.url):
            raise BancoIndisponivel("DATABASE_URL inválida; esperado Postgres.")
        self._init()

    @property
    def tipo(self):
        return "postgres" if self.url else "sqlite-dev"

    def _conn(self):
        if self.url:
            try:
                import psycopg
            except ImportError as exc:
                raise BancoIndisponivel("Driver Postgres indisponível.") from exc
            try:
                return psycopg.connect(self.url, connect_timeout=5)
            except Exception as exc:
                raise BancoIndisponivel("Postgres indisponível.") from exc
        conn = sqlite3.connect(self.caminho)
        conn.row_factory = sqlite3.Row
        return conn

    @property
    def ph(self):
        return "%s" if self.url else "?"

    def _init(self):
        try:
            with self._conn() as c:
                c.execute("CREATE TABLE IF NOT EXISTS estado (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS schema_migrations (versao INTEGER PRIMARY KEY, descricao TEXT NOT NULL, aplicada_em TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, evento TEXT NOT NULL, ator TEXT NOT NULL, detalhe TEXT NOT NULL, criado_em TEXT NOT NULL)" if not self.url else "CREATE TABLE IF NOT EXISTS audit_logs (id BIGSERIAL PRIMARY KEY, evento TEXT NOT NULL, ator TEXT NOT NULL, detalhe TEXT NOT NULL, criado_em TEXT NOT NULL)")
                agora = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                for versao, descricao in MIGRACOES:
                    c.execute(
                        f"INSERT INTO schema_migrations (versao, descricao, aplicada_em) VALUES ({self.ph},{self.ph},{self.ph}) ON CONFLICT(versao) DO NOTHING",
                        (versao, descricao, agora),
                    )
        except BancoIndisponivel:
            raise
        except Exception as exc:
            raise BancoIndisponivel("Falha ao preparar schema de persistência.") from exc

    def saude(self):
        try:
            with self._conn() as c:
                c.execute("SELECT 1")
                cur = c.execute("SELECT MAX(versao) FROM schema_migrations")
                versao = cur.fetchone()[0]
            return {"ok": versao == SCHEMA_VERSAO, "persistencia": self.tipo,
                    "schema_versao": versao, "infraestrutura_pendente": versao != SCHEMA_VERSAO}
        except Exception:
            return {"ok": False, "persistencia": "indisponivel",
                    "schema_versao": None, "infraestrutura_pendente": True}

    def get(self, chave, padrao):
        try:
            with self._conn() as c:
                cur = c.execute(f"SELECT valor FROM estado WHERE chave={self.ph}", (chave,))
                row = cur.fetchone()
        except BancoIndisponivel:
            raise
        except Exception as exc:
            raise BancoIndisponivel("Falha ao ler persistência.") from exc
        return padrao if not row else json.loads(row[0])

    def set(self, chave, valor):
        sql = (f"INSERT INTO estado (chave, valor) VALUES ({self.ph},{self.ph}) "
               "ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor")
        try:
            with self._conn() as c:
                c.execute(sql, (chave, json.dumps(valor, ensure_ascii=False)))
        except BancoIndisponivel:
            raise
        except Exception as exc:
            raise BancoIndisponivel("Falha ao gravar persistência.") from exc

    def auditar(self, evento, ator, detalhe):
        # Somente metadado operacional curto; nunca token, documento ou payload.
        try:
            with self._conn() as c:
                c.execute(
                    f"INSERT INTO audit_logs (evento, ator, detalhe, criado_em) VALUES ({self.ph},{self.ph},{self.ph},{self.ph})",
                    (str(evento)[:60], str(ator)[:120], str(detalhe)[:200],
                     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
                )
        except Exception:
            pass


def exportar_backup(banco_obj):
    """Backup lógico do estado, sem URL/segredo. Arquivo deve ficar privado."""
    return {
        "formato": "plataforma-conteudo-backup-v1",
        "schema_versao": SCHEMA_VERSAO,
        "exportado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "estado": normalizar_estado(banco_obj.get("estado", estado_padrao())),
    }


def restaurar_backup(banco_obj, backup):
    if not isinstance(backup, dict) or backup.get("formato") != "plataforma-conteudo-backup-v1":
        raise ValueError("Formato de backup inválido.")
    estado = normalizar_estado(backup.get("estado") or {})
    banco_obj.set("estado", estado)
    return estado


def estado_padrao():
    return {"pecas": [], "conversas": [], "metricas": {}, "imovel_semana": None}


def normalizar_estado(estado):
    """Completa metadados e retira aprovação legada sem autoria comprovada.

    Não há seed de peças no pacote. Uma peça aprovada antiga sem
    ``aprovado_por`` veio de teste/manual persistido e não prova aprovação do
    Andre; volta a rascunho de teste, fora do placar real.
    """
    estado = {**estado_padrao(), **(estado or {})}
    pecas = []
    for original in estado.get("pecas", []):
        peca = dict(original)
        peca.setdefault("formato", "Não informado")
        peca.setdefault("data", "")
        peca.setdefault("cta", "")
        peca.setdefault("legenda", "")
        peca.setdefault("direcao", "")
        peca.setdefault("origem", "manual")
        peca.setdefault("status", "rascunho")
        peca.setdefault("teste", False)
        peca.setdefault("versao", 1)
        peca.setdefault("aprovado_em", "")
        peca.setdefault("aprovacao_hash", "")
        if peca["status"] == "aprovada" and not peca.get("aprovado_por"):
            peca["status"] = "rascunho"
            peca["teste"] = True
            peca["origem"] = (str(peca["origem"]) + " · legado sem autoria de aprovação")[:120]
        peca["exportavel"] = peca["status"] == "aprovada" and bool(peca.get("aprovado_por")) and bool(peca.get("aprovacao_hash"))
        pecas.append(peca)
    estado["pecas"] = pecas
    estado.setdefault("conversas", [])
    estado.setdefault("metricas", {})
    return estado


def carregar_base():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {"esteira": [], "biblia": [], "galeria": [], "calendario_janeiro": []}


# ------------------------------------------------------------------- segurança
def emails_autorizados():
    return {e.strip().lower() for e in re.split(r"[,;\s]+", EMAILS_AUTORIZADOS) if e.strip()}


def validar_config():
    if not PRODUCAO:
        return
    faltando = []
    if len(SEGREDO) < 32:
        faltando.append("PLATAFORMA_SEGREDO forte (mínimo 32 caracteres)")
    if not GOOGLE_CLIENT_ID:
        faltando.append("GOOGLE_CLIENT_ID")
    if not GOOGLE_CLIENT_SECRET:
        faltando.append("GOOGLE_CLIENT_SECRET")
    redirect = urlparse(GOOGLE_REDIRECT_URI)
    if (redirect.scheme != "https" or redirect.path != "/auth/google/callback"
            or redirect.query or redirect.fragment
            or (PUBLIC_HOST and redirect.netloc != PUBLIC_HOST)):
        faltando.append("GOOGLE_REDIRECT_URI HTTPS exato terminando em /auth/google/callback")
    if not emails_autorizados():
        faltando.append("EMAILS_AUTORIZADOS não vazia")
    if faltando:
        raise SystemExit("Produção sem configuração obrigatória: " + ", ".join(faltando) + ".")


def _assinar(payload):
    chave = (SEGREDO or "dev-local").encode()
    return hmac.new(chave, payload.encode(), hashlib.sha256).hexdigest()


def _b64e(texto):
    return base64.urlsafe_b64encode(texto.encode()).decode().rstrip("=")


def _b64d(texto):
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4)).decode()


def criar_sessao(email):
    payload = f"{int(time.time()) + SESSAO_SEGUNDOS}.{_b64e(email.strip().lower())}"
    return f"{payload}.{_assinar(payload)}"


def email_da_sessao(token):
    try:
        exp, email_b64, assinatura = token.split(".", 2)
        payload = f"{exp}.{email_b64}"
        if int(exp) <= time.time() or not hmac.compare_digest(assinatura, _assinar(payload)):
            return ""
        email = _b64d(email_b64).strip().lower()
        return email if email in emails_autorizados() else ""
    except (ValueError, AttributeError, UnicodeDecodeError):
        return ""


def sessao_valida(token):
    return bool(email_da_sessao(token))


def csrf_da_sessao(token):
    return _assinar("csrf:" + token)[:32]


def criar_estado_oauth():
    state, nonce = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    payload = f"{int(time.time()) + OAUTH_SEGUNDOS}.{_b64e(state)}.{_b64e(nonce)}"
    return state, nonce, f"{payload}.{_assinar(payload)}"


def validar_estado_oauth(cookie, state):
    try:
        exp, state_b64, nonce_b64, assinatura = cookie.split(".", 3)
        payload = f"{exp}.{state_b64}.{nonce_b64}"
        if int(exp) <= time.time() or not hmac.compare_digest(assinatura, _assinar(payload)):
            return ""
        if not hmac.compare_digest(_b64d(state_b64), state or ""):
            return ""
        return _b64d(nonce_b64)
    except (ValueError, AttributeError, UnicodeDecodeError):
        return ""


def url_login_google(state, nonce):
    return GOOGLE_AUTH_URL + "?" + urlencode({
        "client_id": GOOGLE_CLIENT_ID, "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code", "scope": "openid email", "state": state,
        "nonce": nonce, "prompt": "select_account"})


def _post_json(url, dados):
    req = urllib.request.Request(url, data=urlencode(dados).encode(), method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded",
                                          "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _get_json(url, access_token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + access_token,
                                                "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def trocar_codigo(code):
    return _post_json(GOOGLE_TOKEN_URL, {
        "code": code, "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET, "redirect_uri": GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code"})


def buscar_userinfo(access_token):
    return _get_json(GOOGLE_USERINFO_URL, access_token)


def validar_identidade_google(token_resposta, nonce_esperado):
    """Userinfo autenticado por access token é a fonte da identidade.

    O id_token, quando presente, ainda precisa ter iss/aud/exp/nonce corretos;
    não confiamos em claims dele para autorizar, evitando aceitar assinatura
    não verificada. A autorização usa email/email_verified do userinfo Google.
    """
    access = token_resposta.get("access_token", "")
    if not access or token_resposta.get("token_type", "Bearer").lower() != "bearer":
        raise ValueError("Token Google inválido.")
    id_token = token_resposta.get("id_token", "")
    if id_token:
        partes = id_token.split(".")
        if len(partes) != 3:
            raise ValueError("ID token inválido.")
        claims = json.loads(_b64d(partes[1]))
        if (claims.get("iss") not in {"https://accounts.google.com", "accounts.google.com"}
                or claims.get("aud") != GOOGLE_CLIENT_ID
                or int(claims.get("exp", 0)) <= time.time()
                or not hmac.compare_digest(str(claims.get("nonce", "")), nonce_esperado)):
            raise ValueError("ID token inválido.")
    info = buscar_userinfo(access)
    email = str(info.get("email", "")).strip().lower()
    verificado = info.get("email_verified") is True or str(info.get("email_verified")).lower() == "true"
    if not verificado:
        raise PermissionError("E-mail Google não verificado.")
    if email not in emails_autorizados():
        raise PermissionError("Este Gmail não está autorizado.")
    return email


_tentativas = {}


def login_bloqueado(ip):
    agora = time.time()
    _tentativas[ip] = [t for t in _tentativas.get(ip, []) if agora - t < 600]
    return len(_tentativas[ip]) >= 10


def registrar_falha_login(ip):
    _tentativas.setdefault(ip, []).append(time.time())


# ----------------------------------------------------------------------- HTTP
BANCO = None  # inicializado em main(); testes injetam o próprio
BANCO_ERRO = ""


def banco():
    global BANCO, BANCO_ERRO
    if BANCO is None:
        try:
            BANCO = Banco(DATABASE_URL)
            BANCO_ERRO = ""
        except BancoIndisponivel as exc:
            BANCO_ERRO = str(exc)
            return None
    return BANCO


def status_persistencia():
    cfg = infraestrutura_status()
    if not cfg["ok"]:
        return cfg
    b = banco()
    if b is None:
        return {"ok": False, "persistencia": "indisponivel", "infraestrutura_pendente": True,
                "aviso": "Infraestrutura pendente: Postgres indisponível. Escrita e exportação bloqueadas."}
    saude = b.saude()
    if not saude["ok"]:
        return {"ok": False, "persistencia": "indisponivel", "infraestrutura_pendente": True,
                "aviso": "Infraestrutura pendente: schema Postgres não confirmado. Escrita e exportação bloqueadas.",
                "schema_versao": saude.get("schema_versao")}
    return {"ok": True, "persistencia": saude["persistencia"], "infraestrutura_pendente": False,
            "aviso": "", "schema_versao": saude["schema_versao"]}


class App(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, data, status=200, mime="application/json", extra=None):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        if PRODUCAO and PUBLIC_HOST:
            return host == PUBLIC_HOST
        return host in {"localhost", "127.0.0.1", PUBLIC_HOST}

    def _cookie(self, nome):
        m = re.search(rf"(?:^|;\s*){re.escape(nome)}=([^;]+)", self.headers.get("Cookie", ""))
        return urllib.parse.unquote(m.group(1)) if m else ""

    def _token(self):
        return self._cookie("sessao")

    def _auth(self):
        return sessao_valida(self._token())

    def _redirect(self, destino, cookies=()):
        self.send_response(303)
        self.send_header("Location", destino)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        for cookie in cookies:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _cookie_sessao(self, email):
        cookie = (f"sessao={criar_sessao(email)}; HttpOnly; SameSite=Strict; "
                  f"Path=/; Max-Age={SESSAO_SEGUNDOS}")
        return cookie + ("; Secure" if PRODUCAO else "")

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/healthz":
            st = status_persistencia()
            return self.reply({"ok": st["ok"], "producao": PRODUCAO,
                               "persistencia": st["persistencia"],
                               "infraestrutura_pendente": st["infraestrutura_pendente"],
                               "schema_versao": st.get("schema_versao")},
                              200 if st["ok"] else 503)
        if not self._host_ok():
            return self.reply({"error": "Host não permitido."}, 403)
        if path == "/auth/google/login":
            if login_bloqueado(self.client_address[0]):
                return self._redirect("/?erro=tentativas")
            state, nonce, cookie_estado = criar_estado_oauth()
            cookie = (f"oauth_estado={cookie_estado}; HttpOnly; SameSite=Lax; "
                      f"Path=/auth/google; Max-Age={OAUTH_SEGUNDOS}")
            if PRODUCAO:
                cookie += "; Secure"
            return self._redirect(url_login_google(state, nonce), [cookie])
        if path == "/auth/google/callback":
            ip = self.client_address[0]
            limpar = "oauth_estado=; HttpOnly; SameSite=Lax; Path=/auth/google; Max-Age=0" + ("; Secure" if PRODUCAO else "")
            if login_bloqueado(ip):
                return self._redirect("/?erro=tentativas", [limpar])
            q = parse_qs(urlparse(self.path).query)
            nonce = validar_estado_oauth(self._cookie("oauth_estado"), q.get("state", [""])[0])
            code = q.get("code", [""])[0]
            if not nonce or not code or q.get("error"):
                registrar_falha_login(ip)
                return self._redirect("/?erro=login", [limpar])
            try:
                email = validar_identidade_google(trocar_codigo(code), nonce)
            except PermissionError:
                registrar_falha_login(ip)
                return self._redirect("/?erro=nao-autorizado", [limpar])
            except (ValueError, KeyError, TypeError, urllib.error.URLError, TimeoutError):
                registrar_falha_login(ip)
                return self._redirect("/?erro=login", [limpar])
            _tentativas.pop(ip, None)
            return self._redirect("/", [limpar, self._cookie_sessao(email)])
        arquivos = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                    "/style.css": ("style.css", "text/css")}
        if path in arquivos:
            nome, mime = arquivos[path]
            return self.reply((STATIC / nome).read_bytes(), 200, mime)
        m = re.fullmatch(r"/api/imagens/(\d+)/miniatura\.svg", path)
        if m:
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            galeria = carregar_base().get("galeria", [])
            idx = int(m.group(1))
            if idx >= len(galeria):
                return self.reply({"error": "Imagem não encontrada."}, 404)
            item = galeria[idx]
            categoria = re.sub(r"[^A-Za-zÀ-ÿ0-9 -]", "", str(item.get("categoria", "ativo")))[:40]
            iniciais = "".join(p[0] for p in categoria.replace("-", " ").split()[:2]).upper() or "AF"
            svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='640' height='800' viewBox='0 0 640 800'>"
                   f"<rect width='640' height='800' fill='#17212B'/><rect x='36' y='36' width='568' height='728' fill='none' stroke='#F4B52C' stroke-width='6'/>"
                   f"<text x='64' y='360' font-family='Arial' font-size='150' font-weight='700' fill='#F7F7F4'>{iniciais}</text>"
                   f"<text x='64' y='450' font-family='Arial' font-size='34' fill='#F4B52C'>{categoria}</text>"
                   f"<text x='64' y='690' font-family='Arial' font-size='25' fill='#F7F7F4'>Miniatura autenticada</text>"
                   f"<text x='64' y='728' font-family='Arial' font-size='21' fill='#CBD5E1'>Original privado ainda não sincronizado</text></svg>")
            return self.reply(svg.encode(), 200, "image/svg+xml")
        if path == "/api/state":
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            base = carregar_base()
            st = status_persistencia()
            estado = normalizar_estado(banco().get("estado", estado_padrao())) if st["ok"] else estado_padrao()
            return self.reply({"base": base, "estado": estado, "conflitos": CONFLITOS,
                               "csrf": csrf_da_sessao(self._token()),
                               "usuario": email_da_sessao(self._token()),
                               "persistencia": st["persistencia"],
                               "infraestrutura_pendente": st["infraestrutura_pendente"],
                               "aviso_infraestrutura": st["aviso"],
                               "schema_versao": st.get("schema_versao")})
        return self.reply({"error": "Não encontrado."}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        if not self._host_ok():
            return self.reply({"error": "Host não permitido."}, 403)
        if self.headers.get("Content-Type") != "application/json":
            return self.reply({"error": "Content-Type inválido."}, 403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n < 1_000_000:
                raise ValueError("Tamanho inválido.")
            d = json.loads(self.rfile.read(n))
        except (ValueError, TypeError):
            return self.reply({"error": "Confira a solicitação."}, 400)

        if not self._auth():
            return self.reply({"error": "Faça login com Google."}, 401)
        if not hmac.compare_digest(self.headers.get("X-CSRF", ""),
                                   csrf_da_sessao(self._token())):
            return self.reply({"error": "Sessão expirada. Recarregue a página."}, 403)
        if path == "/api/logout":
            cookie = "sessao=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0" + ("; Secure" if PRODUCAO else "")
            return self.reply({"ok": True}, extra={"Set-Cookie": cookie})

        st = status_persistencia()
        if not st["ok"]:
            return self.reply({"error": st["aviso"], "infraestrutura_pendente": True}, 503)
        estado = normalizar_estado(banco().get("estado", estado_padrao()))
        if path == "/api/pecas":
            peca = {"id": secrets.token_hex(6), "titulo": str(d.get("titulo", ""))[:200],
                    "origem": str(d.get("origem", "manual"))[:60],
                    "formato": str(d.get("formato", "Não informado"))[:40] or "Não informado",
                    "data": str(d.get("data", ""))[:10],
                    "cta": str(d.get("cta", ""))[:30].upper(),
                    "ativo": str(d.get("ativo", ""))[:200],
                    "direcao": str(d.get("direcao", ""))[:2000],
                    "legenda": str(d.get("legenda", ""))[:2000],
                    "status": "rascunho", "teste": bool(d.get("teste", False)),
                    "aprovado_por": "", "aprovado_em": "", "aprovacao_hash": "", "versao": 1, "exportavel": False}
            if not peca["titulo"]:
                return self.reply({"error": "Título obrigatório."}, 400)
            estado["pecas"].append(peca)
        elif path == "/api/pecas/status":
            peca = next((p for p in estado["pecas"] if p["id"] == d.get("id")), None)
            if not peca:
                return self.reply({"error": "Peça não encontrada."}, 404)
            novo = str(d.get("status", ""))
            if novo not in {"rascunho", "aprovada", "agendada", "publicada", "arquivada"}:
                return self.reply({"error": "Status inválido."}, 400)
            peca["status"] = novo  # publicar aqui só registra; nada sai da plataforma
            if novo == "aprovada":
                peca["aprovado_por"] = email_da_sessao(self._token())
                peca["aprovado_em"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                canonico = json.dumps({k: peca.get(k, "") for k in ("id", "titulo", "formato", "data", "cta", "ativo", "legenda", "direcao", "versao")}, ensure_ascii=False, sort_keys=True)
                peca["aprovacao_hash"] = hashlib.sha256(canonico.encode()).hexdigest()
                peca["teste"] = False
            elif novo == "rascunho":
                peca["aprovado_por"] = ""; peca["aprovado_em"] = ""; peca["aprovacao_hash"] = ""
            peca["exportavel"] = novo == "aprovada" and bool(peca.get("aprovado_por")) and bool(peca.get("aprovacao_hash"))
        elif path == "/api/pecas/exportar":
            peca = next((p for p in estado["pecas"] if p["id"] == d.get("id")), None)
            if not peca:
                return self.reply({"error": "Peça não encontrada."}, 404)
            if peca.get("status") != "aprovada" or not peca.get("aprovado_por") or not peca.get("aprovacao_hash"):
                return self.reply({"error": "Exportação bloqueada: só peça aprovada pelo Andre pode ser exportada."}, 403)
            pacote = {k: peca.get(k, "") for k in ("id", "titulo", "formato", "data", "cta", "ativo", "legenda", "direcao", "status", "aprovado_por", "aprovado_em", "aprovacao_hash", "versao")}
            return self.reply({"ok": True, "pacote": pacote,
                               "regra": "Exportar só peça aprovada pelo Andre. Nada foi publicado."})
        elif path == "/api/conversas":
            estado["conversas"].append({
                "id": secrets.token_hex(6), "nome": str(d.get("nome", ""))[:120],
                "palavra_chave": str(d.get("palavra_chave", ""))[:30],
                "etapa": str(d.get("etapa", "recepcao"))[:30],
                "proximo_retorno": str(d.get("proximo_retorno", ""))[:10]})
        elif path == "/api/metricas":
            estado["metricas"][str(d.get("peca_id", ""))[:40]] = {
                k: int(d.get(k, 0) or 0) for k in
                ("alcance", "salvos", "compartilhamentos", "contatos", "qualificados", "visitas", "vendas")}
        elif path == "/api/imovel-semana":
            # Só dado autorizado e vigente, preenchido pelo Andre. Sem invenção.
            estado["imovel_semana"] = {k: str(d.get(k, ""))[:200] for k in
                                       ("bairro", "transporte", "quartos", "metragem", "preco",
                                        "fonte_tabela", "data_tabela", "autorizado")}
        else:
            return self.reply({"error": "Não encontrado."}, 404)
        banco().set("estado", estado)
        banco().auditar(path, email_da_sessao(self._token()), "escrita autorizada")
        return self.reply({"ok": True, "estado": estado})


def main():
    validar_config()
    st = status_persistencia()
    bind = "0.0.0.0" if PRODUCAO else "127.0.0.1"
    print(f"Plataforma em {bind}:{PORT} producao={PRODUCAO} "
          f"persistencia={st['persistencia']} infraestrutura_pendente={st['infraestrutura_pendente']}", flush=True)
    ThreadingHTTPServer((bind, PORT), App).serve_forever()


if __name__ == "__main__":
    main()
