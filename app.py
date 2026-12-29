"""Plataforma de Conteúdo André Fernandes — ferramenta pessoal, uso único.

Stack: Python (biblioteca padrão) + SQLite local ou Postgres via DATABASE_URL.
Nada publica, nada envia, nada gasta. Publicação só manual, com aprovação do Andre.

Segurança:
- Em produção (PUBLIC_HOST definido ou AMBIENTE=producao), PLATAFORMA_SENHA e
  PLATAFORMA_SEGREDO são obrigatórias: o servidor não sobe sem elas.
- Sessão por cookie HttpOnly, SameSite=Strict, Secure em produção, assinada
  com HMAC e validade de 12 horas. CSRF por token em header nas escritas.
- Nenhum segredo no código. Senha comparada com hmac.compare_digest.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE = Path(__file__).parent
STATIC = BASE / "static"
DATA_FILE = BASE / "data" / "agencia360.json"
PORT = int(os.getenv("PORT", "8050"))
PUBLIC_HOST = os.getenv("PUBLIC_HOST", "")
PRODUCAO = bool(PUBLIC_HOST) or os.getenv("AMBIENTE", "") == "producao"
SENHA = os.getenv("PLATAFORMA_SENHA", "")
SEGREDO = os.getenv("PLATAFORMA_SEGREDO", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")
SESSAO_SEGUNDOS = 12 * 3600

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
class Banco:
    """Estado do usuário (peças, conversas, métricas) em tabela chave/valor JSON.

    Postgres quando DATABASE_URL existe (driver psycopg, gratuito);
    SQLite local caso contrário. Em produção sem DATABASE_URL o SQLite pode
    zerar a cada deploy no Render Free: o relatório de deploy trata disso.
    """

    def __init__(self, url="", caminho=None):
        self.url = url
        self.caminho = caminho or os.getenv("PLATAFORMA_DB", str(BASE / "plataforma.db"))
        self._init()

    def _conn(self):
        if self.url:
            import psycopg  # dependência gratuita, só exigida com DATABASE_URL
            return psycopg.connect(self.url)
        conn = sqlite3.connect(self.caminho)
        conn.row_factory = sqlite3.Row
        return conn

    @property
    def ph(self):
        return "%s" if self.url else "?"

    def _init(self):
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS estado (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)")

    def get(self, chave, padrao):
        with self._conn() as c:
            cur = c.execute(f"SELECT valor FROM estado WHERE chave={self.ph}", (chave,))
            row = cur.fetchone()
        if not row:
            return padrao
        return json.loads(row[0])

    def set(self, chave, valor):
        sql = (f"INSERT INTO estado (chave, valor) VALUES ({self.ph},{self.ph}) "
               f"ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor")
        with self._conn() as c:
            c.execute(sql, (chave, json.dumps(valor, ensure_ascii=False)))


def estado_padrao():
    return {"pecas": [], "conversas": [], "metricas": {}, "imovel_semana": None}


def carregar_base():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {"esteira": [], "biblia": [], "galeria": [], "calendario_janeiro": []}


# ------------------------------------------------------------------- segurança
def validar_config():
    if PRODUCAO and not SENHA:
        raise SystemExit("Produção sem PLATAFORMA_SENHA: defina a variável no Render antes do deploy.")
    if PRODUCAO and len(SEGREDO) < 32:
        raise SystemExit("Produção sem PLATAFORMA_SEGREDO forte (mínimo 32 caracteres).")


def _assinar(payload):
    chave = (SEGREDO or "dev-local").encode()
    return hmac.new(chave, payload.encode(), hashlib.sha256).hexdigest()


def criar_sessao():
    exp = str(int(time.time()) + SESSAO_SEGUNDOS)
    return f"{exp}.{_assinar(exp)}"


def sessao_valida(token):
    if not SENHA:
        return not PRODUCAO  # dev local aberto; produção nunca chega aqui sem senha
    try:
        exp, assinatura = token.split(".", 1)
        return int(exp) > time.time() and hmac.compare_digest(assinatura, _assinar(exp))
    except (ValueError, AttributeError):
        return False


def csrf_da_sessao(token):
    return _assinar("csrf:" + token)[:32]


_tentativas = {}


def login_bloqueado(ip):
    agora = time.time()
    _tentativas[ip] = [t for t in _tentativas.get(ip, []) if agora - t < 600]
    return len(_tentativas[ip]) >= 10


# ----------------------------------------------------------------------- HTTP
BANCO = None  # inicializado em main(); testes injetam o próprio


def banco():
    global BANCO
    if BANCO is None:
        BANCO = Banco(DATABASE_URL)
    return BANCO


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

    def _token(self):
        m = re.search(r"sessao=([^;]+)", self.headers.get("Cookie", ""))
        return m.group(1) if m else ""

    def _auth(self):
        return sessao_valida(self._token())

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/healthz":
            return self.reply({"ok": True, "producao": PRODUCAO,
                               "persistencia": "postgres" if DATABASE_URL else "sqlite"})
        if not self._host_ok():
            return self.reply({"error": "Host não permitido."}, 403)
        arquivos = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                    "/style.css": ("style.css", "text/css")}
        if path in arquivos:
            nome, mime = arquivos[path]
            return self.reply((STATIC / nome).read_bytes(), 200, mime)
        if path == "/api/state":
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            base = carregar_base()
            estado = banco().get("estado", estado_padrao())
            return self.reply({"base": base, "estado": estado, "conflitos": CONFLITOS,
                               "csrf": csrf_da_sessao(self._token() or "dev"),
                               "persistencia": "postgres" if DATABASE_URL else "sqlite"})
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

        if path == "/api/login":
            ip = self.client_address[0]
            if login_bloqueado(ip):
                return self.reply({"error": "Muitas tentativas. Aguarde 10 minutos."}, 429)
            if SENHA and not hmac.compare_digest(str(d.get("senha", "")), SENHA):
                _tentativas.setdefault(ip, []).append(time.time())
                return self.reply({"error": "Senha incorreta."}, 401)
            cookie = f"sessao={criar_sessao()}; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSAO_SEGUNDOS}"
            if PRODUCAO:
                cookie += "; Secure"
            return self.reply({"ok": True}, extra={"Set-Cookie": cookie})

        if not self._auth():
            return self.reply({"error": "Faça login."}, 401)
        if SENHA and not hmac.compare_digest(self.headers.get("X-CSRF", ""),
                                              csrf_da_sessao(self._token())):
            return self.reply({"error": "Sessão expirada. Recarregue a página."}, 403)

        estado = banco().get("estado", estado_padrao())
        if path == "/api/pecas":
            peca = {"id": secrets.token_hex(6), "titulo": str(d.get("titulo", ""))[:200],
                    "formato": str(d.get("formato", ""))[:40], "cta": str(d.get("cta", ""))[:30],
                    "data": str(d.get("data", ""))[:10], "status": "rascunho",
                    "origem": str(d.get("origem", "manual"))[:60],
                    "ativo": str(d.get("ativo", ""))[:200],
                    "legenda": str(d.get("legenda", ""))[:2000]}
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
        return self.reply({"ok": True, "estado": estado})


def main():
    validar_config()
    banco()
    bind = "0.0.0.0" if PRODUCAO else "127.0.0.1"
    print(f"Plataforma em {bind}:{PORT} producao={PRODUCAO} "
          f"persistencia={'postgres' if DATABASE_URL else 'sqlite'}", flush=True)
    ThreadingHTTPServer((bind, PORT), App).serve_forever()


if __name__ == "__main__":
    main()
