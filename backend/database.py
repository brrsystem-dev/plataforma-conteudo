"""Driver, limites, migrações, unidade de trabalho e repositório legado."""
import json
import sqlite3
import time
from contextlib import contextmanager
from threading import local
from urllib.parse import urlparse

from backend import crm_repo, projects

SCHEMA_VERSAO = 4
MIGRACOES = [
    (1, "estado chave/valor"),
    (2, "auditoria e versao de schema"),
    (3, "ativos privados com miniatura webp e metadados"),
    (4, "CRM por identidade, escopo e intenção"),
]
PG_CONNECT_S = 2
PG_SQL_MS = 1500
HEALTH_WAIT_S = 0.65
HEALTH_MAX_AGE_S = 3
HEALTH_PERIOD_S = 15

MAX_ATIVOS = 95
MAX_MINIATURA_BYTES = 120_000
MAX_MINIATURAS_TOTAL_BYTES = 12_000_000
MAX_UPLOAD_BYTES = 8_000_000
MAX_LOTE_ATIVOS = 4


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


class Database:
    """Estado JSON com schema idempotente.

    Produção exige Postgres. SQLite existe somente para desenvolvimento e
    testes locais explicitamente fora de produção.
    """

    def __init__(self, url, caminho, producao):
        self._local = local()
        self.url = (url or "").strip()
        self.producao = producao
        self.caminho = caminho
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
                return psycopg.connect(self.url, connect_timeout=PG_CONNECT_S)
            except Exception as exc:
                raise BancoIndisponivel("Postgres indisponível.") from exc
        conn = sqlite3.connect(self.caminho)
        conn.execute("PRAGMA foreign_keys=ON")
        conn.row_factory = sqlite3.Row
        return conn

    @property
    def ph(self):
        return "%s" if self.url else "?"

    def _init(self):
        try:
            with self._sessao() as c:
                if not self.url:
                    c.execute("BEGIN IMMEDIATE")
                if self.url:
                    c.execute(f"SET LOCAL statement_timeout = {PG_SQL_MS}")
                c.execute("CREATE TABLE IF NOT EXISTS estado (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS schema_migrations (versao INTEGER PRIMARY KEY, descricao TEXT NOT NULL, aplicada_em TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, evento TEXT NOT NULL, ator TEXT NOT NULL, detalhe TEXT NOT NULL, criado_em TEXT NOT NULL)" if not self.url else "CREATE TABLE IF NOT EXISTS audit_logs (id BIGSERIAL PRIMARY KEY, evento TEXT NOT NULL, ator TEXT NOT NULL, detalhe TEXT NOT NULL, criado_em TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS ativos (id TEXT PRIMARY KEY, metadados TEXT NOT NULL, miniatura " + ("BYTEA" if self.url else "BLOB") + " NOT NULL)")
                projects.init(c)
                crm_repo.migrar(c, self.ph)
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
        etapa = "conexao"
        try:
            with self._sessao() as c:
                if self.url:
                    c.execute(f"SET LOCAL statement_timeout = {PG_SQL_MS}")
                etapa = "consulta"
                c.execute("SELECT 1")
                cur = c.execute("SELECT MAX(versao) FROM schema_migrations")
                versao = cur.fetchone()[0]
            return {"ok": versao == SCHEMA_VERSAO, "persistencia": self.tipo,
                    "schema_versao": versao, "infraestrutura_pendente": versao != SCHEMA_VERSAO}
        except Exception:
            return {"ok": False, "persistencia": "indisponivel",
                    "schema_versao": None, "infraestrutura_pendente": True, "estado": etapa}

    @contextmanager
    def _sessao(self):
        ativa = getattr(self._local, "conexao", None)
        if ativa is not None:
            yield ativa
            return
        c = self._conn()
        try:
            with c as session:
                yield session
        except Exception as exc:
            if self.url:
                import psycopg
                if isinstance(exc, psycopg.Error):
                    raise BancoIndisponivel("Transação indisponível.") from exc
            raise
        finally:
            if not self.url:  # psycopg fecha ao sair do contexto
                c.close()

    @contextmanager
    def transacao(self):
        """Uma unidade de trabalho por thread, inclusive durante provas de backup."""
        if getattr(self._local, "conexao", None) is not None:
            yield
            return
        with self._sessao() as c:
            if self.url:
                c.execute(f"SET LOCAL statement_timeout = {PG_SQL_MS}")
                # Inclui o primeiro acesso, quando ainda não há linha para FOR UPDATE.
                c.execute("LOCK TABLE estado, ativos IN SHARE ROW EXCLUSIVE MODE")
            else:
                c.execute("BEGIN IMMEDIATE")
            self._local.crm = None
            self._local.conexao = c
            try:
                yield
            finally:
                del self._local.conexao, self._local.crm

    def get(self, chave, padrao):
        try:
            with self._sessao() as c:
                cur = c.execute(f"SELECT valor FROM estado WHERE chave={self.ph}", (chave,))
                row = cur.fetchone()
        except BancoIndisponivel:
            raise
        except Exception as exc:
            raise BancoIndisponivel("Falha ao ler persistência.") from exc
        value = padrao if not row else json.loads(row[0])
        if chave == "estado" and isinstance(value, dict) and hasattr(self._local,"conexao"):
            self._local.crm = json.dumps(value.get("conversas", []), ensure_ascii=False)
        return value

    def set(self, chave, valor):
        sql = (f"INSERT INTO estado (chave, valor) VALUES ({self.ph},{self.ph}) "
               "ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor")
        try:
            with self._sessao() as c:
                c.execute(sql, (chave, json.dumps(valor, ensure_ascii=False)))
                if chave == "estado" and isinstance(valor, dict):
                    # Quando uma peça muda sem alterar o CRM, a projeção continua válida.
                    lista = valor.get("conversas", [])
                    current = json.dumps(lista, ensure_ascii=False)
                    if current != getattr(self._local, "crm", None):
                        crm_repo.sincronizar(c, self.ph, lista)
                        if hasattr(self._local, "conexao"):
                            self._local.crm = current
        except BancoIndisponivel:
            raise
        except Exception as exc:
            raise BancoIndisponivel("Falha ao gravar persistência.") from exc

    def auditar(self, evento, ator, detalhe):
        # Somente metadado operacional curto; nunca token, documento ou payload.
        try:
            with self._sessao() as c:
                c.execute(
                    f"INSERT INTO audit_logs (evento, ator, detalhe, criado_em) VALUES ({self.ph},{self.ph},{self.ph},{self.ph})",
                    (str(evento)[:60], str(ator)[:120], str(detalhe)[:200],
                     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
                )
        except Exception as exc:
            if getattr(self._local, "conexao", None) is not None:
                raise BancoIndisponivel("Falha na auditoria da transação.") from exc

    def salvar_ativo(self, ativo_id, metadados, miniatura_bytes):
        if len(miniatura_bytes) > MAX_MINIATURA_BYTES:
            raise ValueError("Miniatura acima do limite privado.")
        sql = (f"INSERT INTO ativos (id, metadados, miniatura) VALUES ({self.ph},{self.ph},{self.ph}) "
               "ON CONFLICT(id) DO UPDATE SET metadados=excluded.metadados, miniatura=excluded.miniatura")
        with self._sessao() as c:
            c.execute(sql, (ativo_id, json.dumps(metadados, ensure_ascii=False), miniatura_bytes))

    def obter_ativo(self, ativo_id):
        with self._sessao() as c:
            cur = c.execute(f"SELECT metadados, miniatura FROM ativos WHERE id={self.ph}", (ativo_id,))
            row = cur.fetchone()
        if not row:
            return None
        return json.loads(row[0]), bytes(row[1])

    def listar_ativos(self):
        with self._sessao() as c:
            cur = c.execute("SELECT metadados, miniatura FROM ativos ORDER BY id")
            rows = cur.fetchall()
        return [(json.loads(r[0]), bytes(r[1])) for r in rows]

    def listar_metadados_ativos(self):
        with self._sessao() as c:
            cur = c.execute("SELECT metadados FROM ativos ORDER BY id")
            rows = cur.fetchall()
        return [json.loads(r[0]) for r in rows]

    def uso_miniaturas(self):
        metadados = self.listar_metadados_ativos()
        total = sum(int(a.get("miniatura_bytes") or 0) for a in metadados)
        return {"ativos": len(metadados), "miniaturas_bytes": total,
                "limite_ativos": MAX_ATIVOS,
                "limite_bytes": MAX_MINIATURAS_TOTAL_BYTES,
                "restante_bytes": max(0, MAX_MINIATURAS_TOTAL_BYTES - total)}
