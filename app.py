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
from contextlib import contextmanager
from threading import local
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
from concurrent.futures import Future
from threading import Event, Lock, Thread
from urllib.parse import parse_qs, urlencode, urlparse

import oficina
import estrategia
import carrossel
import af_editorial as af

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
# Identifica o titular, sem conceder login ou aprovação por si só.
EMAIL_ANDRE = env_limpa("EMAIL_ANDRE").lower()
SESSAO_SEGUNDOS = 12 * 3600
OAUTH_SEGUNDOS = 600
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

CONFLITOS = [
    "Posicionamento vigente: São Paulo inteira. Zona Sul só como campanha ou série, nunca fachada.",
    "Marca dágua @Afernandescorretor nas peças. CRECI na peça só quando Andre quiser/comandar explicitamente, nunca automaticamente; risco legal registrado.",
    "Cor livre por tema. Paleta do manual é referência, não trava.",
    "Cury em formalização e comissão: não confirmados. Não usar em peça sem confirmação do Andre.",
    "Taxas e subfaixa MCMV 2027: fontes divergiram. Nenhum número sem fonte oficial vigente com data.",
    "Imóvel só autorizado, com tabela vigente. Sem tabela, a peça é educativa, não oferta.",
    "Família exata Carlos, Sandra, Duda e Bob, sem selo na arte e nunca como caso real.",
    "Avatar 3D identificado como avatar quando público. Nada publica sem aprovação do Andre.",
]

# ---------------------------------------------------------------- persistência
SCHEMA_VERSAO = 3
MIGRACOES = [
    (1, "estado chave/valor"),
    (2, "auditoria e versao de schema"),
    (3, "ativos privados com miniatura webp e metadados"),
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
        self._local = local()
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
                return psycopg.connect(self.url, connect_timeout=PG_CONNECT_S)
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
                if self.url:
                    c.execute(f"SET LOCAL statement_timeout = {PG_SQL_MS}")
                c.execute("CREATE TABLE IF NOT EXISTS estado (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS schema_migrations (versao INTEGER PRIMARY KEY, descricao TEXT NOT NULL, aplicada_em TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, evento TEXT NOT NULL, ator TEXT NOT NULL, detalhe TEXT NOT NULL, criado_em TEXT NOT NULL)" if not self.url else "CREATE TABLE IF NOT EXISTS audit_logs (id BIGSERIAL PRIMARY KEY, evento TEXT NOT NULL, ator TEXT NOT NULL, detalhe TEXT NOT NULL, criado_em TEXT NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS ativos (id TEXT PRIMARY KEY, metadados TEXT NOT NULL, miniatura " + ("BYTEA" if self.url else "BLOB") + " NOT NULL)")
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
            with self._conn() as c:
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
            with c:
                yield c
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
            self._local.conexao = c
            try:
                yield
            finally:
                del self._local.conexao

    def get(self, chave, padrao):
        try:
            with self._sessao() as c:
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
            with self._sessao() as c:
                c.execute(sql, (chave, json.dumps(valor, ensure_ascii=False)))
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


def _checksum_backup(estado, ativos):
    canonico = json.dumps({"estado": estado, "ativos": ativos}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonico.encode()).hexdigest()


def exportar_backup(banco_obj):
    with banco_obj.transacao():
        return _exportar_backup(banco_obj)


def _exportar_backup(banco_obj):
    """Backup lógico privado: estado, metadados e miniaturas dos ativos.

    Sem URL/segredo. Miniatura vai em base64 porque o arquivo de backup é
    privado e fora do Git; original nunca entra no backup nem no repositório.
    """
    estado = normalizar_estado(banco_obj.get("estado", estado_padrao()))
    ativos = []
    for metadados, miniatura in banco_obj.listar_ativos():
        ativos.append({**metadados,
                       "miniatura_base64": base64.b64encode(miniatura).decode(),
                       "miniatura_sha256": hashlib.sha256(miniatura).hexdigest()})
    return {
        "formato": "plataforma-conteudo-backup-v2",
        "schema_versao": SCHEMA_VERSAO,
        "exportado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "estado": estado,
        "ativos": ativos,
        "checksum_sha256": _checksum_backup(estado, ativos),
    }


def restaurar_backup(banco_obj, backup):
    with banco_obj.transacao():
        return _restaurar_backup(banco_obj, backup)


def _restaurar_backup(banco_obj, backup):
    if not isinstance(backup, dict) or backup.get("formato") not in {
            "plataforma-conteudo-backup-v1", "plataforma-conteudo-backup-v2"}:
        raise ValueError("Formato de backup inválido.")
    if not isinstance(backup.get("estado"), dict) or not backup["estado"]:
        raise ValueError("Estado ausente no backup.")
    estado = backup["estado"]
    ativos = backup.get("ativos") or []
    if backup.get("formato") == "plataforma-conteudo-backup-v2":
        if backup.get("checksum_sha256") != _checksum_backup(estado, ativos):
            raise ValueError("Checksum do backup não confere; restauração recusada.")
    estado = normalizar_estado(estado)
    for ativo in ativos:
        miniatura = base64.b64decode(ativo.get("miniatura_base64", ""), validate=True)
        if hashlib.sha256(miniatura).hexdigest() != ativo.get("miniatura_sha256"):
            raise ValueError("Miniatura do backup não confere; restauração recusada.")
        metadados = {k: v for k, v in ativo.items()
                     if k not in {"miniatura_base64", "miniatura_sha256"}}
        banco_obj.salvar_ativo(str(ativo["id"]), metadados, miniatura)
    banco_obj.set("estado", estado)
    return estado


def provar_backup_isolado(banco_origem):
    """Exporta e restaura em banco temporário isolado, sem tocar produção.

    Devolve só contagens e hashes curtos; nenhum segredo ou conteúdo pessoal.
    """
    import tempfile
    backup = exportar_backup(banco_origem)
    with tempfile.TemporaryDirectory() as tmp:
        destino = Banco("", caminho=str(Path(tmp) / "isolado.db"), producao=False)
        estado = restaurar_backup(destino, backup)
        ativos = destino.listar_ativos()
        p2 = next((p for p in estado["pecas"] if p.get("id") == "p2-001"), None)
        return {
            "ok": True,
            "executado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "origem": "leitura da persistência atual",
            "destino": "banco temporário isolado, descartado ao fim da prova",
            "producao_sobrescrita": False,
            "segredo_exposto": False,
            "download_gerado": False,
            "pecas": len(estado["pecas"]),
            "conversas": len(estado["conversas"]),
            "ativos": len(ativos),
            "miniaturas_bytes": sum(len(m) for _, m in ativos),
            "miniaturas_ok": all(
                hashlib.sha256(m).hexdigest() ==
                next(a["miniatura_sha256"] for a in backup["ativos"] if a["id"] == meta["id"])
                for meta, m in ativos),
            "p2_001_presente": bool(p2),
            "checksum_prefixo": backup["checksum_sha256"][:12],
            "schema_versao": SCHEMA_VERSAO,
        }


def estado_padrao():
    return {"pecas": [], "conversas": [], "metricas": {}, "imovel_semana": None, "ativos": [], "ultima_prova_backup": None, "calendario": {"aprovado": False, "itens": {}},
            "marca": {"identidade": "André Fernandes — Inteligência Imobiliária", "publico": "Primeiro imóvel em São Paulo",
                      "assinatura": "Entra. Eu te mostro a conta.", "kit": {}}}


def normalizar_marca(marca, oficina_estado=None):
    marca = marca if isinstance(marca, dict) else {}
    oficina_estado = oficina_estado if isinstance(oficina_estado, dict) else {}
    kit = {}
    try:
        kit = carrossel.validar(marca.get("kit") or oficina_estado.get("kit") or {})
    except Exception:
        kit = carrossel.validar({})
    regras = {}
    for k in oficina.CAMPOS_MARCA:
        v = marca.get(k, oficina_estado.get(k, ""))
        regras[k] = v.strip()[:oficina.CAMPOS_MARCA[k]] if isinstance(v, str) else ""
    return {"identidade": str(marca.get("identidade") or "André Fernandes — Inteligência Imobiliária")[:200],
            "publico": str(marca.get("publico") or oficina_estado.get("publico") or "Primeiro imóvel em São Paulo")[:60],
            "assinatura": str(marca.get("assinatura") or "Entra. Eu te mostro a conta.")[:120],
            "kit": kit, **regras}


def _herdar_vinculos(pecas):
    """Resolve também cadeias legadas fora de ordem, sem confiar no cliente."""
    indice = {p.get("id"): p for p in pecas}
    for filha in pecas:
        if not filha.get("derivada_de"):
            continue
        atual = filha
        vistos = set()
        while atual.get("derivada_de"):
            origem = atual["derivada_de"]
            if origem in vistos or origem not in indice:
                filha["origem_invalida"] = True
                break
            vistos.add(origem)
            atual = indice[origem]
            if atual.get("calendario_id") and not filha.get("calendario_id"):
                filha["calendario_id"] = atual["calendario_id"]
            if _vinculada(atual):
                filha["exige_titular"] = True
            if atual.get("teste"):
                filha["teste"] = True
        if filha.get("origem_invalida") or (_vinculada(filha) and not _aprovacao_do_item(filha)):
            filha["exportavel"] = False
            if filha["status"] == "aprovada":
                filha.update(status="rascunho", aprovado_por="", aprovado_em="", aprovacao_hash="")


def _derivar(filha, pai):
    filha.update(derivada_de=pai["id"], versao_origem=pai["versao"],
                 calendario_id=pai.get("calendario_id", ""), exige_titular=_vinculada(pai),
                 status="rascunho", versao=1, historico=[], aprovado_por="", aprovado_em="",
                 aprovacao_hash="", exportavel=False, exportado_em="", creci_na_peca=False)


def normalizar_estado(estado):
    """Completa metadados e retira aprovação legada sem autoria comprovada.

    Não há seed de peças no pacote. Uma peça aprovada antiga sem
    ``aprovado_por`` veio de teste/manual persistido e não prova aprovação do
    Andre; volta a rascunho de teste, fora do placar real.
    """
    marca_salva = (estado or {}).get("marca")
    estado = {**estado_padrao(), **(estado or {})}
    estado["marca"] = normalizar_marca(marca_salva, estado.get("oficina"))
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
        peca.setdefault("validacao", False)
        peca.setdefault("briefing", {})
        peca.setdefault("estrategia", {})
        peca.setdefault("referencias", [])
        peca.setdefault("roteiro", "")
        peca.setdefault("paginas", [])
        peca.setdefault("ativos_vinculados", [])
        peca.setdefault("arte", {"resolucao": "1080x1350", "cor_fundo": "#202722",
                                 "cor_texto": "#F4F4F1", "cor_destaque": "#E7B746"})
        peca.setdefault("copy", {"legenda": peca.get("legenda", ""), "hashtags": [],
                                 "comentario_fixado": ""})
        peca.setdefault("pos_post", {"material": "", "perguntas": [], "resposta_rapida": ""})
        peca.setdefault("calendario_id", "")
        peca.setdefault("modo", "desconhecido")
        peca.setdefault("marca_dagua", "@Afernandescorretor")
        # CRECI nunca automático: só True explícito, por comando do Andre.
        peca["creci_na_peca"] = peca.get("creci_na_peca") is True
        peca.setdefault("exportado_em", "")
        peca.setdefault("fonte_oficial", "")
        peca.setdefault("data_fonte", "")
        peca.setdefault("premissas", "")
        peca.setdefault("historico", [])
        peca["compliance"] = avaliar_compliance(peca, estado.get("ativos", []), estado.get("oficina"))
        if peca["status"] == "aprovada" and not peca.get("aprovado_por"):
            peca["status"] = "rascunho"
            peca["teste"] = True
            peca["origem"] = (str(peca["origem"]) + " · legado sem autoria de aprovação")[:120]
        peca["exportavel"] = peca["status"] == "aprovada" and bool(peca.get("aprovado_por")) and bool(peca.get("aprovacao_hash"))
        if _vinculada(peca) and not _aprovacao_do_item(peca):
            peca["exportavel"] = False
        pecas.append(peca)
    _herdar_vinculos(pecas)
    estado["pecas"] = pecas
    estado["conversas"] = [normalizar_conversa(c)
                           for c in estado.get("conversas", [])]
    calendario = estado.get("calendario") if isinstance(
        estado.get("calendario"), dict) else {}
    # Calendário real não aprovado: aprovação é peça a peça pelo Andre.
    estado["calendario"] = {"aprovado": False,
                            "itens": calendario.get("itens") or {}}
    estado.setdefault("metricas", {})
    estado.setdefault("ativos", [])
    estado.setdefault("ultima_prova_backup", None)
    return estado


# ------------------------------------------------------------------ compliance
_PROMESSA = re.compile(
    r"(aprova[cç][aã]o garantida|garantid[oa]\b|sem entrada garantida|"
    r"100% aprovado|viraliza[cç][aã]o garantida|retorno garantido)", re.I)
_NUMERO_FINANCEIRO = re.compile(
    r"(R\$\s*[\d.,]+|\d+[.,]?\d*\s*%|\b(taxa|juros|subs[ií]dio|parcela|"
    r"presta[cç][aã]o|entrada)\b[^.]{0,40}\d)", re.I)
_COPIA = re.compile(r"(copiar exatamente|copia fiel|mesma arte|clonar o post)", re.I)
_DEPOIMENTO = re.compile(
    r"(depoimento de cliente|cliente real|fam[ií]lia (comprou|conquistou|realizou)|"
    r"entrega de chaves da fam[ií]lia)", re.I)
_GENERICO = re.compile(
    r"^(seu sonho|realize seu sonho|oportunidade [uú]nica|n[aã]o perca|"
    r"venha conhecer|imperd[ií]vel)", re.I)


def _texto_peca(peca):
    partes = [peca.get("titulo", ""), peca.get("legenda", ""), peca.get("roteiro", ""),
              peca.get("direcao", "")]
    for pagina in peca.get("paginas", []) or []:
        if isinstance(pagina, dict):
            partes += [str(pagina.get("titulo", "")), str(pagina.get("texto", ""))]
    copy_ = peca.get("copy") or {}
    partes.append(str(copy_.get("legenda", "")))
    return " ".join(str(x) for x in partes)


def avaliar_compliance(peca, ativos_estado=None, marca=None):
    """Bloqueios duros da Agência 360; score é heurística, nunca previsão."""
    bloqueios, alertas = [], []
    texto = _texto_peca(peca)
    if peca.get("origem") in ("oficina", "texto-exato", "af3"):
        if marca and oficina.viola(marca, texto):
            bloqueios.append("Texto contém expressão proibida ou exemplo ruim da memória de marca.")
        if "creci" in re.sub(r"[\W_]", "", texto.casefold()) and peca.get("creci_na_peca") is not True:
            bloqueios.append("Registro profissional exige comando explícito.")
        if re.search(r"sem análise|crédito certo|aprovação imediata|100% de aprovação", texto, re.I):
            bloqueios.append("Reveja a promessa de crédito ou aprovação.")
    if _PROMESSA.search(texto):
        bloqueios.append("Promessa de aprovação, resultado ou viralização. Reformular sem garantia.")
    if _NUMERO_FINANCEIRO.search(texto) and not (
            peca.get("fonte_oficial") and peca.get("data_fonte") and peca.get("premissas")):
        bloqueios.append("Número financeiro sem fonte oficial vigente, data e premissas registradas.")
    if _COPIA.search(texto) or peca.get("referencia_copiada"):
        bloqueios.append("Referência de terceiro não pode ser copiada; usar só o princípio.")
    if _DEPOIMENTO.search(texto):
        bloqueios.append("Família ou personagem nunca aparece como cliente, depoimento ou entrega real.")
    cta = str(peca.get("cta", "")).strip()
    if cta and (not re.fullmatch(r"[A-Z0-9]{2,20}", cta)):
        bloqueios.append("CTA deve ser uma palavra-chave única, sem acento e sem espaço.")
    legenda = str((peca.get("copy") or {}).get("legenda") or peca.get("legenda", ""))
    if cta and legenda and cta not in legenda.upper():
        alertas.append("Palavra-chave do CTA ainda não aparece na legenda.")
    ativos_estado = ativos_estado or []
    por_id = {a.get("id"): a for a in ativos_estado if isinstance(a, dict)}
    for ativo_id in peca.get("ativos_vinculados", []) or []:
        ativo = por_id.get(ativo_id)
        if not ativo:
            bloqueios.append("Ativo vinculado não sincronizado no armazenamento privado.")
        elif not ativo.get("direitos_confirmados"):
            bloqueios.append("Imagem sem direitos de uso confirmados bloqueia aprovação e exportação.")
        elif ativo.get("categoria") == "andre-3d" and not peca.get("avatar_identificado"):
            bloqueios.append("Avatar 3D precisa ser identificado como avatar quando público.")
    if peca.get("faceless") and not peca.get("voz_licenciada"):
        bloqueios.append("Faceless exige voz própria ou licenciada registrada.")
    if peca.get("gasto_solicitado") and not peca.get("gasto_autorizado"):
        bloqueios.append("Gasto sem autorização expressa do Andre.")
    score = 0
    score += 25 if len(str(peca.get("titulo", ""))) >= 18 else 10
    score += 20 if peca.get("paginas") or peca.get("roteiro") else 0
    score += 20 if legenda else 0
    score += 15 if cta else 0
    score += 20 if (peca.get("pos_post") or {}).get("perguntas") else 0
    if _GENERICO.search(str(peca.get("titulo", "")).strip()):
        score = max(0, score - 25)
        alertas.append("Gancho genérico. Trocar por dor, critério ou cena concreta de São Paulo.")
    return {"bloqueios": bloqueios, "alertas": alertas,
            "score_editorial": score, "score_tipo": "heurística, não previsão de alcance",
            "aprovavel": not bloqueios}


def peca_p2_001():
    """Peça de validação do estúdio: educativa, sem número, imóvel ou promessa."""
    paginas = [
        {"titulo": "Comprar um apê começa antes da visita",
         "texto": "Antes do decorado, existe uma conta. É ela que decide o que cabe na sua vida."},
        {"titulo": "Primeiro, a sua renda",
         "texto": "Some o que entra todo mês e o que já sai. O apê certo respeita esse limite, não o contrário."},
        {"titulo": "Depois, o que você já tem",
         "texto": "FGTS, reserva e documentos em ordem encurtam o caminho e evitam surpresa na análise."},
        {"titulo": "Região também é conta",
         "texto": "Trabalho, escola, transporte e família pesam todo dia. São Paulo inteira entra na escolha."},
        {"titulo": "Visita com critério",
         "texto": "Com renda, reserva e região claros, a visita vira conferência. Não vira impulso."},
        {"titulo": "Quer montar essa conta comigo?",
         "texto": "Comente SIMULAR que eu te mostro o passo a passo, sem promessa e sem letra miúda."},
    ]
    legenda = ("Comprar um apê começa antes da visita. Renda, reserva, documentos e região "
               "decidem o que cabe na sua vida. Comente SIMULAR que eu te mostro a conta, "
               "passo a passo e sem promessa.")
    return {
        "id": "p2-001", "titulo": "Comprar um apê começa antes da visita",
        "origem": "validacao-p2", "formato": "Carrossel", "data": "", "cta": "SIMULAR",
        "ativo": "", "direcao": "Tipografia editorial grande, cor livre por página, marca dágua @Afernandescorretor, sem CRECI por ser peça informativa.", "marca_dagua": "@Afernandescorretor", "creci_na_peca": False, "tipo_peca": "informativa",
        "legenda": legenda, "status": "rascunho", "teste": False, "validacao": True,
        "aprovado_por": "", "aprovado_em": "", "aprovacao_hash": "", "versao": 1,
        "exportavel": False,
        "briefing": {"objetivo": "Validar o estúdio de ponta a ponta com peça educativa postável.",
                     "publico": "Quem paga aluguel em São Paulo e pensa no primeiro apê.",
                     "dor": "Medo de visitar decorado sem saber se a conta fecha."},
        "estrategia": {"serie": "Entra. Eu te mostro a conta", "pilar": "Educação",
                       "etapa": "Atração", "metrica": "Conversas qualificadas pela palavra SIMULAR"},
        "referencias": ["Princípio de capa com dor concreta e CTA único; sem copiar arte de terceiro."],
        "roteiro": "\n".join(f"Página {i+1}: {p['titulo']} — {p['texto']}" for i, p in enumerate(paginas)),
        "paginas": paginas, "ativos_vinculados": [],
        "arte": {"resolucao": "1080x1350", "cor_fundo": "#202722",
                 "cor_texto": "#F4F4F1", "cor_destaque": "#E7B746",
                 "qualidade": ["Capa legível em miniatura", "Um fato por página",
                               "Contraste e margem segura conferidos",
                               "CTA único só no fechamento",
                               "Sem número, imóvel ou promessa", "Marca dágua @Afernandescorretor discreta, nunca em frente ao rosto", "Sem CRECI por ser informativa"]},
        "copy": {"legenda": legenda,
                 "hashtags": ["#primeiroape", "#saopaulo", "#minhacasaminhavida"],
                 "comentario_fixado": "Comente SIMULAR e eu te chamo com o passo a passo da conta."},
        "pos_post": {"material": "Checklist da conta antes da visita: renda, reserva, documentos e região.",
                     "perguntas": ["Qual é a renda mensal da família?",
                                   "Você tem FGTS ou alguma reserva guardada?",
                                   "Em qual região de São Paulo você quer morar?"],
                     "resposta_rapida": "Oi! Vi seu SIMULAR. Posso te fazer três perguntas rápidas para montar a conta?"},
        "fonte_oficial": "", "data_fonte": "", "premissas": "", "historico": [],
    }


def gerar_miniatura_webp(imagem_bytes):
    """Valida imagem e gera WebP de até 480px. Original não é persistido."""
    if not imagem_bytes or len(imagem_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Arquivo de imagem inválido ou acima do limite.")
    cabecalho = imagem_bytes[:12]
    if not (cabecalho.startswith(b"\x89PNG") or cabecalho.startswith(b"\xff\xd8")
            or (cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"WEBP")):
        raise ValueError("Formato aceito: PNG, JPEG ou WebP.")
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError("Pillow indisponível para gerar miniatura.") from exc
    import io
    try:
        with Image.open(io.BytesIO(imagem_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(imagem_bytes)) as img:
            base = img.convert("RGB")
        # Reduz dimensão/qualidade até caber no teto seguro do Neon Free.
        # 94 miniaturas no teto individual ainda ficam abaixo do teto total.
        for limite, qualidade in ((480, 78), (480, 68), (420, 68),
                                  (360, 64), (320, 60), (280, 56)):
            img = base.copy()
            img.thumbnail((limite, limite))
            saida = io.BytesIO()
            img.save(saida, "WEBP", quality=qualidade, method=6)
            miniatura = saida.getvalue()
            if len(miniatura) <= MAX_MINIATURA_BYTES:
                return miniatura, img.size[0], img.size[1]
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Imagem corrompida ou não reconhecida.") from exc
    raise ValueError("Miniatura gerada acima do limite privado.")


def _quebrar_texto(texto, limite=24):
    linhas, atual = [], ""
    for palavra in str(texto).split():
        if len(atual) + len(palavra) + 1 > limite and atual:
            linhas.append(atual); atual = palavra
        else:
            atual = (atual + " " + palavra).strip()
    if atual:
        linhas.append(atual)
    return linhas[:8]


def arte_pagina_svg(peca, indice):
    """Arte campeã determinística 1080x1350, limpa e sem retrabalho.

    Hierarquia editorial: série, título condensado gigante, um fato por
    página, diagonal de cor livre por tema, margem segura e CTA único no
    fechamento. Marca dágua @Afernandescorretor; CRECI só comando explícito Andre, nunca automático.
    """
    from xml.sax.saxutils import escape as xesc
    paginas = peca.get("paginas") or [{"titulo": peca.get("titulo", ""), "texto": peca.get("legenda", "")}]
    if not 0 <= indice < len(paginas):
        raise IndexError("Página de arte não encontrada.")
    if "af3" in (peca.get("arte") or {}):
        return af.svg(peca, banco())
    if str((peca.get("arte") or {}).get("modelo")) in carrossel.MODELOS:
        return carrossel.svg(peca, indice)
    pagina = paginas[indice]
    arte = peca.get("arte") or {}
    # Cor livre por página/tema; a identidade da interface não trava a peça.
    paletas = [
        ("#202722", "#F4F4F1", "#E7B746", "#31443A"),
        ("#F4F4F1", "#202722", "#D95D39", "#E2E7D9"),
        ("#173A5E", "#FFFFFF", "#F4B52C", "#0F2B47"),
        ("#E2E7D9", "#202722", "#B3541E", "#CBD8BC"),
        ("#2B2118", "#FFF7E8", "#E7B746", "#4A3423"),
        ("#202722", "#F4F4F1", "#E7B746", "#31443A"),
    ]
    fundo, texto_cor, destaque, diagonal = paletas[indice % len(paletas)]
    if indice == 0 and arte.get("cor_fundo"):
        fundo = arte.get("cor_fundo", fundo)
        texto_cor = arte.get("cor_texto", texto_cor)
        destaque = arte.get("cor_destaque", destaque)
    for cor in (fundo, texto_cor, destaque, diagonal):
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(cor)):
            raise ValueError("Cor da arte inválida.")
    titulo = str(pagina.get("titulo", "")).strip()
    texto = str(pagina.get("texto", "")).strip()
    titulo_linhas = _quebrar_texto(titulo.upper(), 16)
    texto_linhas = _quebrar_texto(texto, 32)
    maior = max((len(x) for x in titulo_linhas), default=1)
    fonte_titulo = 118 if maior <= 12 and len(titulo_linhas) <= 3 else 102
    if len(titulo_linhas) >= 4 or maior > 15:
        fonte_titulo = 88
    altura_linha = int(fonte_titulo * 0.98)
    serie = str((peca.get("estrategia") or {}).get("serie") or "ENTRA. EU TE MOSTRO A CONTA").upper()
    partes = [
        "<svg xmlns='http://www.w3.org/2000/svg' width='1080' height='1350' viewBox='0 0 1080 1350'>",
        f"<rect width='1080' height='1350' fill='{fundo}'/>",
        f"<polygon points='620,0 1080,0 1080,1350 880,1350' fill='{diagonal}' opacity='0.92'/>",
        f"<polygon points='0,1120 1080,900 1080,1350 0,1350' fill='{destaque}' opacity='0.16'/>",
        f"<circle cx='930' cy='190' r='150' fill='{destaque}' opacity='0.22'/>",
        f"<text x='1008' y='300' text-anchor='end' font-family='Anton, Barlow Condensed, Arial Narrow, Arial' "
        f"font-size='250' font-weight='800' fill='{destaque}' opacity='0.20'>{indice + 1:02d}</text>",
        f"<rect x='72' y='70' width='132' height='16' fill='{destaque}'/>",
        f"<text x='72' y='132' font-family='Inter, Arial' font-size='30' font-weight='800' "
        f"letter-spacing='3' fill='{destaque}'>{xesc(serie[:42])}</text>",
    ]
    y = 285
    for linha in titulo_linhas:
        partes.append(
            f"<text x='72' y='{y}' font-family='Anton, Barlow Condensed, Arial Narrow, Arial' "
            f"font-size='{fonte_titulo}' font-weight='800' letter-spacing='-2' "
            f"transform='translate(72 0) scale(0.86 1) translate(-72 0)' "
            f"fill='{texto_cor}'>{xesc(linha)}</text>")
        y += altura_linha
    y = max(y + 52, 760)
    partes.append(f"<rect x='72' y='{y - 82}' width='84' height='10' fill='{destaque}'/>")
    for linha in texto_linhas:
        partes.append(
            f"<text x='72' y='{y}' font-family='Inter, Arial' font-size='43' "
            f"font-weight='600' fill='{texto_cor}'>{xesc(linha)}</text>")
        y += 56
    if indice == len(paginas) - 1 and peca.get("cta"):
        partes.append(f"<rect x='72' y='1086' width='620' height='118' rx='59' fill='{destaque}'/>")
        partes.append(
            f"<text x='382' y='1163' text-anchor='middle' font-family='Inter, Arial' "
            f"font-size='50' font-weight='900' fill='#202722'>COMENTE {xesc(str(peca['cta']))}</text>")
    # Progresso discreto; não é assinatura nem identificação profissional.
    for i in range(len(paginas)):
        x = 72 + i * 54
        largura = 42 if i == indice else 24
        opacidade = "1" if i == indice else "0.35"
        partes.append(f"<rect x='{x}' y='1268' width='{largura}' height='10' rx='5' "
                      f"fill='{destaque}' opacity='{opacidade}'/>")
    marca = str(peca.get("marca_dagua") or "@Afernandescorretor")
    # Zona segura inferior esquerda: estratégica, discreta e nunca sobre rosto.
    partes.append(f"<rect x='58' y='1196' width='392' height='58' rx='29' fill='#202722' opacity='0.62'/>")
    partes.append(f"<text x='82' y='1235' font-family='Inter, Arial' font-size='29' font-weight='800' fill='#F4F4F1' opacity='0.94'>{xesc(marca)}</text>")
    if peca.get("creci_na_peca") is True:
        partes.append(f"<text x='72' y='1282' font-family='Inter, Arial' font-size='27' font-weight='700' fill='{texto_cor}' opacity='0.82'>CRECI-SP 265764-F</text>")
    partes.append(
        f"<text x='1008' y='1280' text-anchor='end' font-family='Inter, Arial' "
        f"font-size='32' font-weight='800' fill='{texto_cor}'>{indice + 1}/{len(paginas)}</text></svg>")
    return "".join(partes).encode()



def _id_ativo(bruto, arquivo=""):
    base = arquivo.strip().lower() if arquivo else hashlib.sha256(bruto).hexdigest()
    return "ativo-" + hashlib.sha256(base.encode()).hexdigest()[:16]


def sincronizar_ativo(banco_obj, estado, item):
    """Grava só WebP privado; original é descartado após gerar a miniatura."""
    bruto = base64.b64decode(str(item.get("imagem_base64", "")), validate=True)
    arquivo = Path(str(item.get("arquivo", ""))).name[:180]
    miniatura, largura, altura = gerar_miniatura_webp(bruto)
    ativo_id = _id_ativo(bruto, arquivo)
    existentes = {a.get("id"): a for a in estado.get("ativos", [])}
    uso = banco_obj.uso_miniaturas()
    bytes_antigos = int((existentes.get(ativo_id) or {}).get("miniatura_bytes") or 0)
    if ativo_id not in existentes and len(existentes) >= MAX_ATIVOS:
        raise ValueError("Limite de 95 miniaturas privadas atingido.")
    if uso["miniaturas_bytes"] - bytes_antigos + len(miniatura) > MAX_MINIATURAS_TOTAL_BYTES:
        raise ValueError("Limite seguro de miniaturas no Neon atingido.")
    metadados = {
        "id": ativo_id,
        "nome": str(item.get("nome") or arquivo or "ativo")[:160],
        "arquivo": arquivo,
        "categoria": str(item.get("categoria", "autorizado"))[:60],
        "origem": str(item.get("origem", ""))[:200],
        "direitos_confirmados": bool(item.get("direitos_confirmados", False)),
        "original_sha256": hashlib.sha256(bruto).hexdigest(),
        "miniatura_largura": largura, "miniatura_altura": altura,
        "miniatura_bytes": len(miniatura),
        "sincronizado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    banco_obj.salvar_ativo(ativo_id, metadados, miniatura)
    estado["ativos"] = [a for a in estado.get("ativos", []) if a.get("id") != ativo_id] + [metadados]
    return metadados, ativo_id in existentes


def carregar_base():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {"esteira": [], "biblia": [], "galeria": [], "calendario_janeiro": []}



# ------------------------------------------------------------- P3/P4/P5
# P3 CRM privado: dados mínimos, sem documento completo, sem WhatsApp
# automático e sem cliente real em teste. Conversa de teste é fictícia,
# marcada e fora de qualquer indicador.
# P4 calendário: estoque (Bíblia), planejamento, aprovação e publicação são
# coisas distintas. O calendário real NÃO está aprovado; aprovação é peça a
# peça pelo Andre e exportação só de versão aprovada, com manifesto.
# P5 resultados: só registros existentes. Ausência de registro não é zero,
# teste não conta, origem desconhecida não recebe atribuição e comparação
# presencial/faceless só conclui com amostra suficiente.
ETAPAS_CRM = ["recepcao", "qualificacao", "simulacao", "selecao",
              "visita_agendada", "visita_realizada", "proposta", "negociacao",
              "venda", "pos_venda", "indicacao", "perdido"]
_ETAPA_LEGADO = {"visita": "visita_agendada", "pos-venda": "pos_venda"}
STATUS_CALENDARIO = ["planejado", "rascunho", "producao", "revisao",
                     "bloqueado", "aguardando_aprovacao", "aprovado",
                     "exportado", "publicado"]
STATUS_DERIVADOS = ("aprovado", "exportado", "publicado")
AMOSTRA_MINIMA = 10
_CAMPOS_PROIBIDOS_CRM = {"cpf", "rg", "cnpj", "documento", "documentos",
                         "conta", "conta_bancaria", "banco", "senha", "cartao",
                         "holerite", "extrato", "comprovante"}
_CPF_RE = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")


def _agora():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _txt(valor, limite=200):
    return str(valor or "").strip()[:limite]


def validar_dados_minimos(dados):
    """CRM guarda o mínimo para vender; documento completo nunca entra."""
    if isinstance(dados, dict):
        for chave, valor in dados.items():
            if str(chave).strip().lower() in _CAMPOS_PROIBIDOS_CRM:
                raise ValueError(
                    "CRM é de dados mínimos: documento completo, CPF, conta ou "
                    "comprovante não entram na plataforma.")
            validar_dados_minimos(valor)
    elif isinstance(dados, list):
        for item in dados:
            validar_dados_minimos(item)
    elif isinstance(dados, str) and _CPF_RE.search(dados):
        raise ValueError("CRM é de dados mínimos: CPF não entra na plataforma.")


def _qualificacao_bruta(d):
    q = d.get("qualificacao") if isinstance(d.get("qualificacao"), dict) else {}
    return {
        # Faixa, não valor exato de renda; FGTS/documentos só como status.
        "renda_faixa": _txt(q.get("renda_faixa") or d.get("renda_faixa"), 60),
        "fgts": _txt(q.get("fgts") or d.get("fgts") or "nao_informado", 30),
        "regiao": _txt(q.get("regiao") or d.get("regiao"), 80),
        "prazo": _txt(q.get("prazo") or d.get("prazo"), 60),
        "documentos_status": _txt(
            q.get("documentos_status") or d.get("documentos_status")
            or "nao_informado", 30),
    }


def _esta_qualificado(q):
    return bool(q.get("renda_faixa") and q.get("regiao") and q.get("prazo")
                and q.get("fgts") not in ("", "nao_informado"))


def normalizar_conversa(original):
    c = dict(original or {})
    origem = c.get("origem") if isinstance(c.get("origem"), dict) else {}
    palavra = _txt(origem.get("palavra_chave") or c.get("palavra_chave"), 30).upper()
    publicacao_id = _txt(origem.get("publicacao_id") or c.get("publicacao_id"), 60)
    atribuicao = _txt(origem.get("atribuicao") or c.get("atribuicao"), 30)
    if atribuicao not in ("comprovada", "desconhecida"):
        # Só é comprovada quando a publicação de origem está identificada.
        atribuicao = "comprovada" if publicacao_id else "desconhecida"
    etapa = _ETAPA_LEGADO.get(_txt(c.get("etapa"), 30), _txt(c.get("etapa"), 30))
    if etapa not in ETAPAS_CRM:
        etapa = "recepcao"
    qualificacao = _qualificacao_bruta(c)
    visita = c.get("visita") if isinstance(c.get("visita"), dict) else {}
    proposta = c.get("proposta") if isinstance(c.get("proposta"), dict) else {}
    perda = c.get("perda") if isinstance(c.get("perda"), dict) else {}
    indicacao = c.get("indicacao") if isinstance(c.get("indicacao"), dict) else {}
    modo = _txt(c.get("modo"), 30)
    return {
        "id": _txt(c.get("id"), 60) or secrets.token_hex(6),
        "nome": _txt(c.get("nome"), 120),
        "teste": bool(c.get("teste", False)),
        "origem": {
            "publicacao_id": publicacao_id,
            "publicacao_titulo": _txt(origem.get("publicacao_titulo"), 200),
            "palavra_chave": palavra,
            "canal": _txt(origem.get("canal") or c.get("canal"), 40),
            "atribuicao": atribuicao,
        },
        "palavra_chave": palavra,
        "qualificacao": qualificacao,
        "qualificado": _esta_qualificado(qualificacao),
        "etapa": etapa,
        "proxima_acao": _txt(c.get("proxima_acao"), 200),
        "proximo_retorno": _txt(c.get("proximo_retorno"), 10),
        "visita": {"data": _txt(visita.get("data") or c.get("visita_data"), 10),
                   "realizada": bool(visita.get("realizada", False))},
        "proposta": {"status": _txt(proposta.get("status") or "nenhuma", 30),
                     "data": _txt(proposta.get("data"), 10)},
        "perda": {"motivo": _txt(perda.get("motivo") or c.get("motivo_perda"), 200)},
        "indicacao": {"pedida": bool(indicacao.get("pedida", False)),
                      "recebida": bool(indicacao.get("recebida", False)),
                      "de": _txt(indicacao.get("de"), 120)},
        "modo": modo if modo in ("presencial", "faceless") else "desconhecido",
        "duplicado_de": _txt(c.get("duplicado_de"), 60),
        "chave_idempotencia": _txt(c.get("chave_idempotencia"), 80),
        "assinatura_criacao": _txt(c.get("assinatura_criacao"), 64),
        "historico": c.get("historico") if isinstance(c.get("historico"), list) else [],
        "criado_em": _txt(c.get("criado_em"), 30),
        "atualizado_em": _txt(c.get("atualizado_em"), 30),
    }


def criar_conversa(dados, ator, teste=False):
    validar_dados_minimos(dados)
    conversa = normalizar_conversa(dados)
    conversa["id"] = secrets.token_hex(6)
    conversa["assinatura_criacao"] = ""
    if conversa["chave_idempotencia"]:
        # A assinatura é do pedido inicial, não do registro editável.
        original = json.dumps(dados, sort_keys=True, separators=(",", ":"))
        conversa["assinatura_criacao"] = hashlib.sha256(original.encode()).hexdigest()
    conversa["teste"] = bool(teste or dados.get("teste", False))
    if conversa["teste"] and "TESTE" not in conversa["nome"].upper():
        conversa["nome"] = ("TESTE CRM (fictício) " + conversa["nome"]).strip()[:120]
    conversa["criado_em"] = conversa["atualizado_em"] = _agora()
    conversa["historico"] = [{"em": _agora(), "ator": _txt(ator, 120),
                              "evento": "criada", "etapa": conversa["etapa"],
                              "detalhe": "teste fictício isolado" if conversa["teste"]
                              else "registro manual, sem WhatsApp automático"}]
    return conversa


def atualizar_conversa(conversa, dados, ator):
    validar_dados_minimos(dados)
    etapa_antes = conversa["etapa"]
    mesclado = {**conversa, **{k: v for k, v in dados.items()
                                if k not in ("id", "teste", "historico",
                                             "criado_em", "chave_idempotencia",
                                             "assinatura_criacao")}}
    for chave in ("origem", "qualificacao", "visita", "proposta", "perda",
                  "indicacao"):
        if isinstance(dados.get(chave), dict):
            mesclado[chave] = {**(conversa.get(chave) or {}), **dados[chave]}
    nova = normalizar_conversa(mesclado)
    nova["id"], nova["teste"] = conversa["id"], conversa["teste"]
    nova["criado_em"] = conversa["criado_em"]
    nova["atualizado_em"] = _agora()
    evento = _txt(dados.get("evento"), 200) or (
        f"etapa {etapa_antes} → {nova['etapa']}"
        if nova["etapa"] != etapa_antes else "atualizada")
    nova["historico"] = list(conversa.get("historico") or []) + [{
        "em": _agora(), "ator": _txt(ator, 120), "evento": evento,
        "etapa": nova["etapa"],
        "detalhe": _txt(dados.get("detalhe"), 200)}]
    return nova


def filtrar_conversas(conversas, q="", etapa="", origem="",
                      incluir_teste=True):
    q = str(q or "").strip().lower()
    resultado = []
    for c in conversas:
        if not incluir_teste and c.get("teste"):
            continue
        if etapa and c.get("etapa") != etapa:
            continue
        if origem and origem not in (
                c["origem"]["palavra_chave"], c["origem"]["publicacao_id"],
                c["origem"]["canal"], c["origem"]["atribuicao"]):
            continue
        if q and q not in json.dumps(c, ensure_ascii=False).lower():
            continue
        resultado.append(c)
    return resultado


def _data_iso(bruta):
    texto = _txt(bruta, 10)
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", texto)
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else texto


def _titular(email):
    return bool(EMAIL_ANDRE and email == EMAIL_ANDRE and email in emails_autorizados())


def _vinculada(peca):
    return bool(peca.get("calendario_id") or peca.get("origem") == "calendario-90"
                or peca.get("exige_titular") or peca.get("origem_invalida"))


def _hash_aprovacao(peca):
    campos = ("id", "titulo", "formato", "data", "cta", "ativo", "legenda", "direcao",
              "versao", "paginas", "roteiro", "arte", "copy", "pos_post", "ativos_vinculados")
    if _vinculada(peca):
        campos += ("calendario_id", "aprovado_por", "aprovado_em")
    if peca.get("derivada_de") and "versao_origem" in peca:
        campos += ("derivada_de", "versao_origem")
    canonico = json.dumps({k: peca.get(k, "") for k in campos}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonico.encode()).hexdigest()


def _aprovacao_do_item(peca):
    return (not peca.get("origem_invalida") and bool(peca.get("calendario_id")) and _titular(peca.get("aprovado_por")) and bool(peca.get("aprovado_em"))
            and peca.get("aprovacao_hash") == _hash_aprovacao(peca))


def calendario_itens(estado, base=None):
    """Esteira de 90 dias + estado salvo. Planejamento nunca vira aprovação."""
    base = base if base is not None else carregar_base()
    salvos = ((estado.get("calendario") or {}).get("itens") or {})
    pecas = estado.get("pecas", [])
    itens = []
    for bruto in base.get("esteira", []):
        salvo = salvos.get(bruto.get("ID")) or {}
        peca = next((p for p in pecas
                     if p.get("calendario_id") == bruto.get("ID")
                     or (not p.get("calendario_id") and p.get("origem") == "calendario-90"
                         and p.get("titulo") == bruto.get("Gancho"))), None)
        status = salvo.get("status_calendario")
        if status not in STATUS_CALENDARIO or status in STATUS_DERIVADOS:
            status = "rascunho" if peca else "planejado"
        pendencias = list(salvo.get("pendencias") or [])
        if not peca:
            pendencias.append("Ainda não virou peça no estúdio.")
        elif (peca.get("compliance") or {}).get("bloqueios"):
            pendencias.append("Compliance bloqueou a peça vinculada.")
            status = "bloqueado"
        cta = _txt(bruto.get("CTA"), 60)
        if not re.fullmatch(r"[A-Z0-9]{2,20}", cta.split()[0].strip(".,") if cta else ""):
            pendencias.append("CTA sem palavra-chave única de conversa.")
        if peca and status != "bloqueado" and _aprovacao_do_item(peca):
            if peca["status"] == "publicada":
                status = "publicado"
            elif peca["status"] == "aprovada":
                status = "exportado" if peca.get("exportado_em") else "aprovado"
        itens.append({
            "id": bruto.get("ID"), "data_original": _data_iso(bruto.get("Data")),
            "data_planejada": _txt(salvo.get("data_planejada"), 10)
            or _data_iso(bruto.get("Data")),
            "fase": bruto.get("Fase", ""), "formato": bruto.get("Formato", ""),
            "gancho": bruto.get("Gancho", ""), "conteudo": bruto.get("Conteúdo", ""),
            "cta": cta, "status_calendario": status,
            "pendencias": pendencias, "peca_id": (peca or {}).get("id", ""),
            "historico": salvo.get("historico") or [],
        })
    return itens


def conflitos_calendario(itens):
    conflitos = []
    por_data = {}
    for item in itens:
        por_data.setdefault(item["data_planejada"], []).append(item)
        if not ("2027-01-01" <= item["data_planejada"] <= "2027-03-31"):
            conflitos.append({"tipo": "fora_da_janela", "ids": [item["id"]],
                              "detalhe": f"{item['id']} planejado para "
                                         f"{item['data_planejada'] or 'sem data'}, "
                                         "fora dos 90 dias."})
    for data, grupo in sorted(por_data.items()):
        if data and len(grupo) > 1:
            conflitos.append({"tipo": "mesma_data",
                              "ids": [g["id"] for g in grupo],
                              "detalhe": f"{len(grupo)} itens principais em {data}; "
                                         "reprogramar ou eleger o principal."})
    return conflitos


def manifesto_exportacao(peca, estado):
    ativos = {a.get("id"): a for a in estado.get("ativos", [])}
    return {
        "formato": "plataforma-conteudo-pacote-v1",
        "peca_id": peca.get("id"), "titulo": peca.get("titulo"),
        "versao": peca.get("versao", 1),
        "aprovado_por": peca.get("aprovado_por"),
        "aprovado_em": peca.get("aprovado_em"),
        "aprovacao_hash": peca.get("aprovacao_hash"),
        "exportado_em": _agora(),
        "calendario_id": peca.get("calendario_id", ""),
        "modo": peca.get("modo", "desconhecido"),
        "marca_dagua": peca.get("marca_dagua") or "@Afernandescorretor",
        "marca_dagua_regra": "zona segura discreta, nunca em frente ao rosto",
        # CRECI só entra por comando explícito do Andre; nunca automático.
        "creci_na_peca": peca.get("creci_na_peca") is True,
        "ativos": [{k: (ativos.get(aid) or {}).get(k, "")
                    for k in ("id", "nome", "arquivo", "categoria",
                              "direitos_confirmados")}
                   for aid in peca.get("ativos_vinculados", [])],
        "fontes": {"fonte_oficial": peca.get("fonte_oficial", ""),
                   "data_fonte": peca.get("data_fonte", ""),
                   "premissas": peca.get("premissas", "")},
        "regra": "Pacote só de versão aprovada pelo Andre. Nada foi publicado.",
    }


def indicadores(estado):
    """P5: só registro existente conta; ausência de registro não é zero."""
    conversas = [normalizar_conversa(c) for c in estado.get("conversas", [])]
    testes = [c for c in conversas if c["teste"]]
    unicas, duplicidades, vistos = [], 0, set()
    for c in conversas:
        if c["teste"]:
            continue
        chave = (c["nome"].strip().lower(), c["palavra_chave"])
        if c["duplicado_de"] or (chave[0] and chave in vistos):
            duplicidades += 1
            continue
        vistos.add(chave)
        unicas.append(c)
    total = len(unicas) if unicas else None

    def conta(predicado):
        return sum(1 for c in unicas if predicado(c)) if unicas else None

    def taxa(numerador):
        if not unicas or len(unicas) < AMOSTRA_MINIMA:
            return None
        return round(numerador / len(unicas), 4)

    qualificadas = conta(lambda c: c["qualificado"])
    visitas_realizadas = conta(lambda c: c["visita"]["realizada"])
    propostas = conta(lambda c: c["proposta"]["status"] in
                      ("enviada", "aceita", "recusada")
                      or c["etapa"] in ("proposta", "negociacao", "venda",
                                        "pos_venda"))
    vendas = conta(lambda c: c["etapa"] in ("venda", "pos_venda", "indicacao"))
    perdas = [c for c in unicas if c["etapa"] == "perdido"]
    motivos = {}
    for c in perdas:
        motivo = c["perda"]["motivo"] or "sem motivo registrado"
        motivos[motivo] = motivos.get(motivo, 0) + 1
    comprovadas = [c for c in unicas if c["origem"]["atribuicao"] == "comprovada"]
    por_publicacao = {}
    for c in comprovadas:
        chave = c["origem"]["publicacao_id"]
        item = por_publicacao.setdefault(chave, {
            "publicacao_id": chave,
            "publicacao_titulo": c["origem"]["publicacao_titulo"],
            "palavra_chave": c["palavra_chave"], "conversas": 0,
            "qualificadas": 0})
        item["conversas"] += 1
        item["qualificadas"] += 1 if c["qualificado"] else 0
    por_modo = {}
    for modo in ("presencial", "faceless", "desconhecido"):
        grupo = [c for c in unicas if c["modo"] == modo]
        suficiente = len(grupo) >= AMOSTRA_MINIMA
        por_modo[modo] = {
            "conversas": len(grupo) if unicas else None,
            "qualificadas": sum(1 for c in grupo if c["qualificado"])
            if unicas else None,
            "taxa_qualificacao": round(
                sum(1 for c in grupo if c["qualificado"]) / len(grupo), 4)
            if suficiente else None,
            "amostra_suficiente": suficiente,
            "leitura": "amostra suficiente para comparar" if suficiente
            else f"amostra insuficiente (mínimo {AMOSTRA_MINIMA}); sem conclusão",
        }
    ids_teste = {p.get("id") for p in estado.get("pecas", []) if p.get("teste")}
    metricas = {k: v for k, v in (estado.get("metricas") or {}).items()
                if k not in ids_teste}
    metricas_resumo = None
    if metricas:
        metricas_resumo = {campo: sum(int(m.get(campo, 0) or 0)
                                      for m in metricas.values())
                           for campo in ("alcance", "salvos",
                                         "compartilhamentos", "contatos",
                                         "qualificados", "visitas", "vendas")}
    if not unicas:
        recomendacao = {
            "texto": "Sem recomendação ainda: nenhum registro real de conversa. "
                     "Ausência de registro não é zero nem resultado ruim.",
            "evidencia": "0 conversas reais registradas; testes excluídos.",
            "limite": "Não altera calendário nem gasto."}
    elif len(unicas) < AMOSTRA_MINIMA:
        recomendacao = {
            "texto": "Coletar mais registros antes de concluir ou mudar a pauta.",
            "evidencia": f"{len(unicas)} conversa(s) real(is); amostra mínima "
                         f"de {AMOSTRA_MINIMA} para taxa comparável.",
            "limite": "Taxas ocultas até a amostra mínima; sem alterar "
                      "calendário nem gasto."}
    elif taxa(qualificadas) is not None and taxa(qualificadas) < 0.3:
        recomendacao = {
            "texto": "Reforçar a qualificação nas três perguntas do pós-post "
                     "antes de produzir mais peças de atração.",
            "evidencia": f"{qualificadas} de {len(unicas)} conversas "
                         "qualificadas nos registros existentes.",
            "limite": "Leitura dos registros, não previsão; não altera "
                      "calendário nem gasto automaticamente."}
    else:
        recomendacao = {
            "texto": "Manter a esteira e repetir o formato das publicações com "
                     "atribuição comprovada e conversa qualificada.",
            "evidencia": f"{qualificadas} de {len(unicas)} conversas "
                         f"qualificadas; {len(comprovadas)} com atribuição "
                         "comprovada.",
            "limite": "Sem atribuição para origem desconhecida; não altera "
                      "calendário nem gasto automaticamente."}
    return {
        "tem_registro": bool(unicas),
        "conversas": total,
        "qualificadas": qualificadas,
        "visitas_agendadas": conta(lambda c: bool(c["visita"]["data"])
                                   or c["etapa"] in ("visita_agendada",
                                                     "visita_realizada")),
        "visitas_realizadas": visitas_realizadas,
        "propostas": propostas,
        "vendas": vendas,
        "perdas": len(perdas) if unicas else None,
        "indicacoes": conta(lambda c: c["indicacao"]["recebida"]
                            or c["etapa"] == "indicacao"),
        "por_etapa": {e: (sum(1 for c in unicas if c["etapa"] == e)
                          if unicas else None) for e in ETAPAS_CRM},
        "taxas": {"qualificacao": taxa(qualificadas or 0),
                  "visita_realizada": taxa(visitas_realizadas or 0),
                  "proposta": taxa(propostas or 0),
                  "venda": taxa(vendas or 0)},
        "amostra_minima": AMOSTRA_MINIMA,
        "atribuicao": {"comprovada": len(comprovadas) if unicas else None,
                       "desconhecida": (len(unicas) - len(comprovadas))
                       if unicas else None,
                       "por_publicacao": sorted(por_publicacao.values(),
                                                key=lambda x: -x["conversas"])},
        "perda_motivos": motivos,
        "por_modo": por_modo,
        "metricas_pecas": metricas_resumo,
        "excluidos": {"testes": len(testes), "duplicidades": duplicidades},
        "recomendacao": recomendacao,
        "regra": "Só registros existentes. Traço é ausência de registro, "
                 "não zero. Teste fora do indicador.",
    }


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
_init_banco = Lock()


def banco():
    if BANCO is not None:
        return BANCO
    with _init_banco:
        return _iniciar_banco()


def _iniciar_banco():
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
                "estado": "conexao",
                "aviso": "Infraestrutura pendente: Postgres indisponível. Escrita e exportação bloqueadas."}
    saude = b.saude()
    if not saude["ok"]:
        return {"ok": False, "persistencia": "indisponivel", "infraestrutura_pendente": True,
                "estado": saude.get("estado", "schema"),
                "aviso": "Infraestrutura pendente: schema Postgres não confirmado. Escrita e exportação bloqueadas.",
                "schema_versao": saude.get("schema_versao")}
    return {"ok": True, "persistencia": saude["persistencia"], "infraestrutura_pendente": False,
            "aviso": "", "schema_versao": saude["schema_versao"]}


# Uma sonda por vez. Uma amostra de pré-aquecimento ou concluída após
# timeout pode servir ao próximo lote de leitores, nunca após sua validade.
_sonda_lock = Lock()
_sonda = None


class Sonda(Future):
    def __init__(self, recuperando):
        super().__init__()
        self.inicio = time.monotonic()
        self.consumida = False
        self.recuperando = recuperando

    def verificar(self):
        try:
            st = status_persistencia()
        except Exception:
            st = {"ok": False, "estado": "erro"}
        self.fim = time.monotonic()
        self.set_result(st)

    def idade(self):
        return time.monotonic() - self.inicio


def iniciar_sonda(*, leitura=False):
    global _sonda
    with _sonda_lock:
        anterior = _sonda
        recuperar = False
        if anterior is not None:
            if not anterior.done():
                return anterior
            recuperar = (not anterior.result()["ok"]
                         or anterior.fim - anterior.inicio >= HEALTH_MAX_AGE_S)
            if (leitura and not recuperar and not anterior.consumida
                    and anterior.idade() < HEALTH_MAX_AGE_S):
                anterior.consumida = True
                return anterior
        _sonda = Sonda(recuperar)
        Thread(target=_sonda.verificar, daemon=True).start()
        return _sonda


def _periodica(parar):
    while not parar.wait(HEALTH_PERIOD_S):
        iniciar_sonda()


def saude_http():
    inicio = time.monotonic()
    sonda = iniciar_sonda(leitura=True)
    try:
        st = sonda.result(timeout=HEALTH_WAIT_S)
    except TimeoutError:
        st = None
    with _sonda_lock:
        idade = sonda.idade()
        if st is None:
            sonda.recuperando = True
        else:
            sonda.consumida = True
        duracao = idade if st is None else sonda.fim - sonda.inicio
        ok = bool(st and st["ok"] and idade < HEALTH_MAX_AGE_S)
        if idade >= HEALTH_MAX_AGE_S:
            estado = "expirado"
        elif st is None:
            estado = "aguardando"
        elif not st["ok"]:
            estado = st.get("estado", "configuracao")
        else:
            estado = "lento" if duracao >= .25 else "pronto"
        return {"ok": ok, "estado": estado, "producao": PRODUCAO,
                "persistencia": st["persistencia"] if ok else "indisponivel",
                "infraestrutura_pendente": not ok,
                "schema_versao": st.get("schema_versao") if st else None,
                "recuperado": ok and sonda.recuperando,
                "sonda_ms": round(duracao * 1000), "idade_ms": round(idade * 1000),
                "validade_ms": round(HEALTH_MAX_AGE_S * 1000),
                "espera_ms": round((time.monotonic() - inicio) * 1000)}


class App(BaseHTTPRequestHandler):
    # O estado inteiro é um único documento compartilhado pelas threads HTTP.
    _escrita = Lock()

    def log_message(self, *a):
        pass

    def reply(self, data, status=200, mime="application/json", extra=None):
        if getattr(self, "_adiar_resposta", False):
            return data, status, mime, extra
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime if mime.startswith("image/") else mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "microphone=()")
        conexoes = ("connect-src 'self' https://www.gov.br https://www.caixa.gov.br; "
                    if mime == "text/html" else "")
        self.send_header("Content-Security-Policy", conexoes +
                         "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "media-src 'self' blob:; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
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
        self.send_header("Permissions-Policy", "microphone=()")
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
        if path == "/livez":
            return self.reply({"ok": True, "estado": "ativo"})
        if path in ("/healthz", "/readyz"):
            st = saude_http()
            return self.reply(st, 200 if st["ok"] else 503)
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
                    "/projeto.js": ("projeto.js", "text/javascript"),
                    "/af.js": ("af.js", "text/javascript"),
                    "/estrategia.js": ("estrategia.js", "text/javascript"),
                    "/pdf.min.mjs": ("pdfjs/pdf.min.mjs", "text/javascript"),
                    "/pdf.worker.min.mjs": ("pdfjs/pdf.worker.min.mjs", "text/javascript"),
                    "/local.js": ("local.js", "text/javascript"),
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
        m = re.fullmatch(r"/api/pecas/([A-Za-z0-9_-]+)/arte/(\d+)\.svg", path)
        if m:
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            st = status_persistencia()
            if not st["ok"]:
                return self.reply({"error": st["aviso"]}, 503)
            estado = normalizar_estado(banco().get("estado", estado_padrao()))
            peca = next((x for x in estado["pecas"] if x["id"] == m.group(1)), None)
            if not peca:
                return self.reply({"error": "Peça não encontrada."}, 404)
            try:
                return self.reply(arte_pagina_svg(peca, int(m.group(2))), 200, "image/svg+xml")
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 422)
            except IndexError:
                return self.reply({"error": "Página de arte não encontrada."}, 404)
        m = re.fullmatch(r"/api/ativos/([A-Za-z0-9_-]+)/miniatura\.webp", path)
        if m:
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            st = status_persistencia()
            if not st["ok"]:
                return self.reply({"error": st["aviso"]}, 503)
            ativo = banco().obter_ativo(m.group(1))
            if not ativo:
                return self.reply({"error": "Ativo não sincronizado."}, 404)
            return self.reply(ativo[1], 200, "image/webp",
                              {"Content-Disposition": "inline"})
        if path in ("/api/conversas", "/api/resultados", "/api/calendario"):
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            st = status_persistencia()
            if not st["ok"]:
                return self.reply({"error": st["aviso"]}, 503)
            estado = normalizar_estado(banco().get("estado", estado_padrao()))
            q = parse_qs(urlparse(self.path).query)
            if path == "/api/conversas":
                return self.reply({"ok": True, "conversas": filtrar_conversas(
                    estado["conversas"], q.get("q", [""])[0],
                    q.get("etapa", [""])[0], q.get("origem", [""])[0],
                    incluir_teste=q.get("incluir_teste", ["1"])[0] != "0")})
            if path == "/api/resultados":
                return self.reply({"ok": True, "resultados": indicadores(estado)})
            itens = calendario_itens(estado)
            return self.reply({"ok": True, "calendario_aprovado": False,
                               "itens": itens,
                               "conflitos": conflitos_calendario(itens),
                               "regra": "Planejamento não é aprovação. "
                                        "Calendário real não aprovado."})
        if path == "/api/state":
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            base = carregar_base()
            st = status_persistencia()
            estado = normalizar_estado(banco().get("estado", estado_padrao())) if st["ok"] else estado_padrao()
            return self.reply({"familias_af": list(af.FAMILIAS), "estrategia": estrategia.perfil(estado), "padrao": estrategia.PADRAO,
                               "semanas": estrategia.opcoes(calendario_itens(estado, base), base["biblia"]),
                               "base": base, "estado": estado, "conflitos": CONFLITOS,
                               "csrf": csrf_da_sessao(self._token()),
                               "usuario": email_da_sessao(self._token()),
                               "persistencia": st["persistencia"],
                               "infraestrutura_pendente": st["infraestrutura_pendente"],
                               "aviso_infraestrutura": st["aviso"],
                               "schema_versao": st.get("schema_versao"),
                               "limites_ativos": banco().uso_miniaturas() if st["ok"] else None,
                               "modelos": carrossel.MODELOS, "kit_padrao": carrossel.PADRAO,
                               "revisao_bio": oficina.revisar(estado.get("oficina", {}).get("bio", "")),
                               "resultados": indicadores(estado),
                               "calendario": {"aprovado": False,
                                              "itens": calendario_itens(estado),
                                              "conflitos": conflitos_calendario(
                                                  calendario_itens(estado))}})
        return self.reply({"error": "Não encontrado."}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        if not self._host_ok():
            return self.reply({"error": "Host não permitido."}, 403)
        if self.headers.get("Content-Type") != "application/json":
            return self.reply({"error": "Content-Type inválido."}, 403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n < 12_000_000:
                raise ValueError("Tamanho inválido.")
            d = json.loads(self.rfile.read(n))
            if not isinstance(d, dict):
                raise ValueError
        except (ValueError, TypeError):
            return self.reply({"error": "Confira a solicitação."}, 400)

        if not self._auth():
            return self.reply({"error": "Faça login com Google."}, 401)
        if not hmac.compare_digest(self.headers.get("X-CSRF", ""),
                                   csrf_da_sessao(self._token())):
            return self.reply({"error": "Sessão expirada. Recarregue a página."}, 403)
        if path in ("/api/calendario/aprovar", "/api/calendario/publicar"):
            return self.reply({"error": "Calendário não aprovado. Só há aprovação individual de peças."}, 403)
        if path == "/api/logout":
            cookie = "sessao=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0" + ("; Secure" if PRODUCAO else "")
            return self.reply({"ok": True}, extra={"Set-Cookie": cookie})

        st = status_persistencia()
        if not st["ok"]:
            return self.reply({"error": st["aviso"], "infraestrutura_pendente": True}, 503)
        # Nunca confirmar ao cliente antes do commit, nem manter o lock durante o envio.
        try:
            with self._escrita, banco().transacao():
                self._adiar_resposta = True
                try:
                    resposta = self._post_estado(path, d)
                finally:
                    self._adiar_resposta = False
        except (BancoIndisponivel, sqlite3.Error):
            return self.reply({"error": "Persistência indisponível. Confira antes de repetir."}, 503)
        return self.reply(*resposta)

    def _post_estado(self, path, d):
        estado = normalizar_estado(banco().get("estado", estado_padrao()))
        if path.startswith("/api/pecas/") and isinstance(d, dict) and "versao_esperada" in d:
            atual = next((p for p in estado["pecas"] if p["id"] == d.get("id")), None)
            if atual and atual["versao"] != d["versao_esperada"]:
                return self.reply({"error": "Peça alterada em outra aba. Recarregue e revise a nova versão."}, 409)
        if path == "/api/oficina/analisar":
            try:
                fonte = d.get("referencia") if isinstance(d, dict) else None
                leitura = oficina.analisar(fonte)
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 400)
            for nome, texto in (("fonte", fonte), ("adaptacao", leitura["proposta"])):
                leitura[nome] = avaliar_compliance({"origem": "oficina", "roteiro": texto}, marca=estado.get("oficina"))["bloqueios"]
            return self.reply(leitura)
        if path in ("/api/af/preview", "/api/af/salvar"):
            try:
                config = af.validar(d.get("capa") if isinstance(d, dict) else None)
                ativo = banco().obter_ativo(config["foto"])
                if not ativo or not ativo[0].get("direitos_confirmados"):
                    raise ValueError("Escolha uma foto autorizada da galeria.")
                sha = hashlib.sha256(ativo[1]).hexdigest()
                tela, qa = af.render(config, af.obter(banco(), config["foto"], sha))
                imagem = af.png(tela)
                arte = dict(af3=config, sha256=sha, resolucao="1080x1350",
                            pixels=hashlib.sha256(tela.tobytes()).hexdigest(), qa=qa["nota"])
                origem = d.get("origem", "")
                anterior = next((p for p in estado["pecas"] if p["id"] == origem and not p["teste"]), None)
                if origem and not anterior:
                    raise ValueError("Peça original ausente.")
                token = _assinar("af3:" + json.dumps([arte, origem, anterior], sort_keys=True))
                if path.endswith("/preview"):
                    return self.reply({"qa": qa, "token": token, "png": base64.b64encode(imagem).decode()})
                if qa["nota"] < 90:
                    raise ValueError("QA abaixo de 90. Revise recorte, contraste ou textos antes de salvar.")
                if d.get("token") != token:
                    raise ValueError("A foto ou os ajustes mudaram. Gere outra prévia.")
                if any(p.get("arte", {}).get("pixels") == arte["pixels"] and
                       p["arte"].get("af3") == config and p.get("derivada_de") == origem for p in estado["pecas"]):
                    raise ValueError("Esta capa já foi salva.")
                peca = dict(id=secrets.token_hex(6), titulo=config["titulo"], origem="af3",
                            formato="Capa editorial", paginas=[dict(titulo=config["titulo"], texto=config["sub"])],
                            legenda=config["cta"], arte=arte, status="rascunho", aprovado_por="",
                            ativos_vinculados=[config["foto"]], derivada_de=origem, creci_na_peca=False)
                if anterior:
                    _derivar(peca, anterior)
                bloqueios = avaliar_compliance(peca, estado["ativos"], estado.get("oficina"))["bloqueios"]
                if bloqueios:
                    raise ValueError(" ".join(bloqueios))
                estado["pecas"].append(peca)
                estado = normalizar_estado(estado)
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 400)
        elif path.startswith("/api/estrategia/"):
            try:
                if not isinstance(d, dict):
                    raise ValueError("Confira os dados enviados.")
                propostas = []
                if path == "/api/estrategia/perfil":
                    estrategia.salvar(estado, d)
                    if _PROMESSA.search(" ".join(estado["estrategia"].values())):
                        raise ValueError("Evite garantias de resultado ou aprovação.")
                elif path == "/api/estrategia/semana":
                    base = carregar_base()
                    propostas = estrategia.semana(estado, calendario_itens(estado, base),
                                                  base["biblia"], d.get("semana"))
                elif path == "/api/estrategia/fonte":
                    propostas = [estrategia.fonte(d)]
                elif path in ("/api/estrategia/preview", "/api/estrategia/refinar"):
                    original = next((p for p in estado["pecas"]
                                     if p["id"] == d.get("id") and not p["teste"]), None)
                    if not original:
                        raise ValueError("Escolha uma peça existente.")
                    proposta = estrategia.refinar(original, d)
                    _derivar(proposta, original)
                    assinatura = _assinar("preview:" + json.dumps([original, proposta], sort_keys=True))
                    if path.endswith("/preview"):
                        return self.reply({"antes": original, "depois": proposta, "token": assinatura})
                    if d.get("confirmar") is not True or d.get("token") != assinatura:
                        raise ValueError("Prévia alterada. Compare novamente antes de confirmar.")
                    propostas = [proposta]
                else:
                    return self.reply({"error": "Não encontrado."}, 404)
                for proposta in propostas:
                    chave = hashlib.sha256(json.dumps(proposta, sort_keys=True).encode()).hexdigest()
                    if any(p.get("chave_editorial") == chave for p in estado["pecas"]):
                        raise ValueError("Esse rascunho já existe.")
                    proposta.update(id=secrets.token_hex(6), origem="oficina", status="rascunho",
                                    chave_editorial=chave, data="", creci_na_peca=False, aprovado_por="")
                    erros = avaliar_compliance(proposta, estado["ativos"], estado.get("oficina"))["bloqueios"]
                    if erros:
                        raise ValueError(" ".join(erros))
                    estado["pecas"].append(proposta)
                estado = normalizar_estado(estado)
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 400)
        elif path == "/api/marca":
            try:
                if not isinstance(d, dict) or not d or set(d) - {"identidade", "publico", "assinatura", "kit", *oficina.CAMPOS_MARCA}:
                    raise ValueError("Confira os campos da marca.")
                atual = normalizar_marca(estado.get("marca"), estado.get("oficina"))
                candidato = {**atual, **d}
                for campo, limite in (("identidade", 200), ("publico", 60), ("assinatura", 120)):
                    if not isinstance(candidato.get(campo), str) or not candidato[campo].strip() or len(candidato[campo]) > limite:
                        raise ValueError(f"Confira {campo}.")
                    candidato[campo] = candidato[campo].strip()
                candidato["kit"] = carrossel.validar(candidato.get("kit") or {})
                candidato.update(oficina.diretrizes({k: candidato.get(k, "") for k in oficina.CAMPOS_MARCA}))
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 400)
            estado["marca"] = candidato
            # Compatibilidade: Oficina herda público/cores/regras, mas o campo
            # Público da geração continua editável sem reescrever a Marca.
            estado.setdefault("oficina", {}).update(
                publico=candidato["publico"], kit=candidato["kit"],
                **{k: candidato[k] for k in oficina.CAMPOS_MARCA})
            estado = normalizar_estado(estado)
        elif path == "/api/oficina/marca":
            try:
                if not isinstance(d, dict) or not d:
                    raise ValueError("Informe as diretrizes da marca.")
                anteriores = estado.get("oficina", {})
                regras = oficina.diretrizes({**{k: anteriores.get(k, "") for k in oficina.CAMPOS_MARCA}, **d})
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 400)
            estado.setdefault("oficina", {}).update(regras)
            estado = normalizar_estado(estado)
        elif path == "/api/oficina/exato":
            try:
                peca = oficina.exato(d)
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 400)
            estado.setdefault("oficina", {}).update(kit=peca["arte"]["kit"], modelo=peca["arte"]["modelo"])
            estado["pecas"].append(dict(peca, id=secrets.token_hex(6)))
            estado = normalizar_estado(estado)
        elif path == "/api/oficina/plano":
            try:
                anteriores = estado.get("oficina", {})
                if not isinstance(d, dict):
                    raise ValueError("Confira o plano.")
                marca = oficina.memoria({"kit": anteriores.get("kit", estado["marca"]["kit"]),
                                          **{k: anteriores.get(k, "") for k in oficina.CAMPOS_MARCA}, **d})
                propostas = oficina.planejar(marca)
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 400)
            if marca == estado.get("ultimo_plano", estado.get("oficina")):
                return self.reply({"error": "Plano já criado. Ajuste o tema para outra rodada."}, 409)
            if marca["modelo"] in carrossel.MODELOS:
                try:
                    for proposta in propostas:
                        oficina.conferir_paginas(proposta)
                except ValueError as erro:
                    return self.reply({"error": str(erro)}, 400)
            estado["ultimo_plano"] = marca
            estado["oficina"] = marca
            for proposta in propostas:
                estado["pecas"].append(dict(proposta, id=secrets.token_hex(6)))
            estado = normalizar_estado(estado)
        elif path == "/api/pecas/duplicar":
            pai = next((p for p in estado["pecas"] if p["id"] == d.get("id")), None)
            if not pai:
                return self.reply({"error": "Peça original ausente."}, 404)
            copia = dict(pai, id=secrets.token_hex(6), origem="duplicacao")
            _derivar(copia, pai)
            copia.pop("chave_editorial", None)
            estado["pecas"].append(copia)
        elif path == "/api/pecas":
            if isinstance(d.get("arte"), dict) and "af3" in d["arte"]:
                return self.reply({"error": "Use o editor AF para criar a capa."}, 400)
            peca = {"id": secrets.token_hex(6), "titulo": str(d.get("titulo", ""))[:200],
                    "origem": str(d.get("origem", "manual"))[:60],
                    "formato": str(d.get("formato", "Não informado"))[:40] or "Não informado",
                    "data": str(d.get("data", ""))[:10],
                    "cta": str(d.get("cta", ""))[:30].upper(),
                    "ativo": str(d.get("ativo", ""))[:200],
                    "direcao": str(d.get("direcao", ""))[:2000],
                    "legenda": str(d.get("legenda", ""))[:2000],
                    "status": "rascunho", "teste": bool(d.get("teste", False)),
                    "aprovado_por": "", "aprovado_em": "", "aprovacao_hash": "", "versao": 1, "exportavel": False,
                    "validacao": bool(d.get("validacao", False)),
                    "briefing": d.get("briefing") if isinstance(d.get("briefing"), dict) else {},
                    "estrategia": d.get("estrategia") if isinstance(d.get("estrategia"), dict) else {},
                    "referencias": d.get("referencias") if isinstance(d.get("referencias"), list) else [],
                    "roteiro": str(d.get("roteiro", ""))[:8000],
                    "paginas": d.get("paginas") if isinstance(d.get("paginas"), list) else [],
                    "ativos_vinculados": d.get("ativos_vinculados") if isinstance(d.get("ativos_vinculados"), list) else [],
                    "arte": d.get("arte") if isinstance(d.get("arte"), dict) else {"resolucao": "1080x1350", "cor_fundo": "#202722", "cor_texto": "#F4F4F1", "cor_destaque": "#E7B746"},
                    "copy": d.get("copy") if isinstance(d.get("copy"), dict) else {"legenda": str(d.get("legenda", ""))[:2000], "hashtags": [], "comentario_fixado": ""},
                    "pos_post": d.get("pos_post") if isinstance(d.get("pos_post"), dict) else {"material": "", "perguntas": [], "resposta_rapida": ""},
                    "fonte_oficial": str(d.get("fonte_oficial", ""))[:500],
                    "data_fonte": str(d.get("data_fonte", ""))[:10],
                    "premissas": str(d.get("premissas", ""))[:1000],
                    "calendario_id": str(d.get("calendario_id", ""))[:40],
                    "modo": d.get("modo") if d.get("modo") in ("presencial", "faceless") else "desconhecido",
                    "marca_dagua": "@Afernandescorretor",
                    "creci_na_peca": d.get("creci_na_peca") is True,
                    "exportado_em": "",
                    "faceless": bool(d.get("faceless", False)),
                    "voz_licenciada": bool(d.get("voz_licenciada", False)),
                    "avatar_identificado": bool(d.get("avatar_identificado", False)),
                    "historico": []}
            origem = d.get("id") or d.get("derivada_de")
            if origem:
                pai = next((p for p in estado["pecas"] if p["id"] == origem), None)
                if not pai:
                    return self.reply({"error": "Peça original ausente."}, 400)
                _derivar(peca, pai)
                peca["teste"] |= pai["teste"]
            if not peca["titulo"]:
                return self.reply({"error": "Título obrigatório."}, 400)
            if str(peca["arte"].get("modelo")) in carrossel.MODELOS:
                try:
                    oficina.conferir_paginas(peca)
                except ValueError as erro:
                    return self.reply({"error": str(erro)}, 400)
            estado["pecas"].append(peca)
        elif path == "/api/estudio/p2-001":
            if not any(x["id"] == "p2-001" for x in estado["pecas"]):
                estado["pecas"].append(peca_p2_001())
        elif path == "/api/backup/provar-isolado":
            if d.get("confirmar") is not True:
                return self.reply({"error": "Confirme a prova isolada. Ela só lê a persistência atual e restaura em banco temporário."}, 400)
            try:
                prova = provar_backup_isolado(banco())
            except Exception:
                return self.reply({"error": "Prova isolada falhou sem expor segredo nem sobrescrever produção."}, 500)
            prova["executado_por"] = email_da_sessao(self._token())
            estado["ultima_prova_backup"] = prova
            banco().set("estado", estado)
            banco().auditar("backup-prova-isolada", prova["executado_por"],
                            f"ok pecas={prova['pecas']} ativos={prova['ativos']}")
            return self.reply({"ok": True, "prova": prova, "estado": estado,
                               "regra": "Sem download, sem segredo e sem sobrescrever produção; só o status da prova foi registrado."})
        elif path == "/api/ativos":
            try:
                metadados, atualizado = sincronizar_ativo(banco(), estado, d)
            except (ValueError, TypeError) as exc:
                return self.reply({"error": str(exc)}, 400)
            banco().set("estado", estado)
            banco().auditar(path, email_da_sessao(self._token()), "miniatura privada sincronizada")
            return self.reply({"ok": True, "ativo": metadados, "atualizado": atualizado,
                               "estado": estado, "limites_ativos": banco().uso_miniaturas()})
        elif path == "/api/ativos/lote":
            itens = d.get("itens")
            if not isinstance(itens, list) or not 1 <= len(itens) <= MAX_LOTE_ATIVOS:
                return self.reply({"error": f"Envie de 1 a {MAX_LOTE_ATIVOS} arquivos por lote."}, 400)
            resultados, erros = [], []
            for indice, item in enumerate(itens):
                nome = Path(str((item or {}).get("arquivo") or (item or {}).get("nome") or f"item-{indice + 1}")).name
                try:
                    if not isinstance(item, dict):
                        raise ValueError("Item inválido.")
                    if d.get("retomada"):
                        ativo_id = _id_ativo(b"", nome[:180])
                        if any(a.get("id") == ativo_id for a in estado["ativos"]):
                            raise ValueError("Nome já sincronizado. Recarregue e confira o arquivo.")
                    metadados, atualizado = sincronizar_ativo(banco(), estado, item)
                    resultados.append({"arquivo": nome, "id": metadados["id"],
                                       "atualizado": atualizado,
                                       "miniatura_bytes": metadados["miniatura_bytes"]})
                except (ValueError, TypeError) as exc:
                    erros.append({"arquivo": nome, "erro": str(exc)})
            banco().set("estado", estado)
            banco().auditar(path, email_da_sessao(self._token()),
                            f"lote ok={len(resultados)} erros={len(erros)}")
            return self.reply({
                "ok": not erros, "processados": len(itens),
                "sincronizados": len(resultados), "atualizados": sum(1 for x in resultados if x["atualizado"]),
                "erros": erros, "resultados": resultados, "estado": estado,
                "limites_ativos": banco().uso_miniaturas(),
                "regra": "Originais descartados; só miniaturas WebP privadas no banco."},
                200 if resultados else 400)
        elif path == "/api/pecas/atualizar":
            peca = next((x for x in estado["pecas"] if x["id"] == d.get("id")), None)
            if not peca:
                return self.reply({"error": "Peça não encontrada."}, 404)
            campos = d.get("campos") if isinstance(d.get("campos"), dict) else {}
            if ("calendario_id" in campos and campos["calendario_id"] != peca["calendario_id"]
                    and (peca.get("derivada_de") or (_vinculada(peca) and not campos["calendario_id"]))):
                return self.reply({"error": "Preserve o vínculo com o calendário."}, 422)
            permitidos = {"titulo", "formato", "data", "cta", "ativo", "direcao", "legenda",
                          "briefing", "estrategia", "referencias", "roteiro", "paginas",
                          "ativos_vinculados", "arte", "copy", "pos_post", "fonte_oficial",
                          "data_fonte", "premissas", "faceless", "voz_licenciada",
                          "avatar_identificado", "calendario_id", "modo",
                          "marca_dagua", "creci_na_peca"}
            substancial = {"calendario_id", "titulo", "cta", "legenda", "roteiro", "paginas", "arte", "copy",
                           "ativos_vinculados", "marca_dagua", "creci_na_peca"}
            arte_nova = campos.get("arte", peca.get("arte"))
            if not isinstance(arte_nova, dict):
                return self.reply({"error": "Arte inválida."}, 400)
            if "af3" in arte_nova or "af3" in peca["arte"]:
                return self.reply({"error": "Edite a capa em AF Editorial para criar outra versão."}, 400)
            if any(str(a.get("modelo")) in carrossel.MODELOS for a in (peca["arte"], arte_nova)):
                try:
                    oficina.conferir_paginas({**peca, **campos})
                except ValueError as erro:
                    return self.reply({"error": str(erro)}, 400)
            mudou_substancial = any(k in campos and campos[k] != peca.get(k) for k in substancial)
            snapshot = {k: peca.get(k) for k in permitidos | {"versao", "status"}}
            peca.setdefault("historico", []).append(snapshot)
            for k, v in campos.items():
                if k in permitidos:
                    peca[k] = v
            peca["creci_na_peca"] = peca.get("creci_na_peca") is True
            if peca.get("modo") not in ("presencial", "faceless"):
                peca["modo"] = "desconhecido"
            if isinstance(peca.get("cta"), str):
                peca["cta"] = peca["cta"].strip().upper()[:30]
            peca["versao"] = int(peca.get("versao", 1)) + 1
            if mudou_substancial or _vinculada(peca) or peca.get("derivada_de"):
                peca["status"] = "rascunho"
                peca["aprovado_por"] = ""; peca["aprovado_em"] = ""; peca["aprovacao_hash"] = ""
                peca["exportavel"] = False
        elif path == "/api/pecas/restaurar-versao":
            peca = next((x for x in estado["pecas"] if x["id"] == d.get("id")), None)
            if not peca:
                return self.reply({"error": "Peça não encontrada."}, 404)
            alvo = next((h for h in peca.get("historico", [])
                         if h.get("versao") == d.get("versao")), None)
            if not alvo:
                return self.reply({"error": "Versão não encontrada no histórico."}, 404)
            snapshot = {k: peca.get(k) for k in alvo}
            snapshot["versao"] = peca.get("versao", 1)
            for k, v in alvo.items():
                if k == "calendario_id" and (_vinculada(peca) or peca.get("derivada_de")):
                    continue
                if k not in {"versao", "status"}:
                    peca[k] = v
            peca.setdefault("historico", []).append(snapshot)
            peca["versao"] = int(peca.get("versao", 1)) + 1
            peca["status"] = "rascunho"
            peca["aprovado_por"] = ""; peca["aprovado_em"] = ""; peca["aprovacao_hash"] = ""
            peca["exportavel"] = False
        elif path == "/api/pecas/status":
            peca = next((p for p in estado["pecas"] if p["id"] == d.get("id")), None)
            if not peca:
                return self.reply({"error": "Peça não encontrada."}, 404)
            novo = str(d.get("status", ""))
            if novo not in {"rascunho", "aprovada", "agendada", "publicada", "arquivada"}:
                return self.reply({"error": "Status inválido."}, 400)
            if _vinculada(peca) and novo in ("aprovada", "agendada", "publicada"):
                if not _titular(email_da_sessao(self._token())):
                    return self.reply({"error": "A peça vinculada exige decisão individual do André."}, 403)
                if peca.get("origem_invalida") or not peca.get("calendario_id"):
                    return self.reply({"error": "Vincule um item específico antes de aprovar."}, 422)
                if novo != "aprovada" and not _aprovacao_do_item(peca):
                    return self.reply({"error": "Aprovação individual ausente ou desatualizada."}, 403)
            if novo == "aprovada":
                if "af3" in peca["arte"]:
                    try:
                        af.verificar(peca, banco())
                    except ValueError as erro:
                        return self.reply({"error": str(erro)}, 422)
                avaliacao = avaliar_compliance(peca, estado.get("ativos", []), estado.get("oficina"))
                if avaliacao["bloqueios"]:
                    return self.reply({"error": "Compliance bloqueou a aprovação.",
                                       "bloqueios": avaliacao["bloqueios"]}, 422)
            if novo in {"agendada", "publicada"} and peca.get("status") != "aprovada":
                return self.reply({"error": "Agendar ou registrar publicação exige peça aprovada antes."}, 422)
            if novo == "publicada" and d.get("publicado_manual") is not True:
                return self.reply({"error": "Publicação é manual pelo Andre; confirme publicado_manual."}, 422)
            peca["status"] = novo  # publicar aqui só registra; nada sai da plataforma
            if novo == "aprovada":
                peca["aprovado_por"] = email_da_sessao(self._token())
                peca["aprovado_em"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                peca["aprovacao_hash"] = _hash_aprovacao(peca)
                if _vinculada(peca):
                    peca["exportado_em"] = ""
                peca["teste"] = False
            elif novo == "rascunho":
                peca["aprovado_por"] = ""; peca["aprovado_em"] = ""; peca["aprovacao_hash"] = ""
            peca["exportavel"] = novo == "aprovada" and bool(peca.get("aprovado_por")) and bool(peca.get("aprovacao_hash"))
        elif path == "/api/pecas/exportar":
            peca = next((p for p in estado["pecas"] if p["id"] == d.get("id")), None)
            if not peca:
                return self.reply({"error": "Peça não encontrada."}, 404)
            if _vinculada(peca) and not _aprovacao_do_item(peca):
                return self.reply({"error": "Aprovação individual ausente ou desatualizada."}, 403)
            if peca.get("derivada_de") and peca.get("aprovacao_hash") != _hash_aprovacao(peca):
                return self.reply({"error": "Revise e aprove esta versão antes de exportar."}, 403)
            if peca.get("status") != "aprovada" or not peca.get("aprovado_por") or not peca.get("aprovacao_hash"):
                return self.reply({"error": "Exportação bloqueada: só peça aprovada pelo Andre pode ser exportada."}, 403)
            avaliacao = avaliar_compliance(peca, estado.get("ativos", []), estado.get("oficina"))
            if avaliacao["bloqueios"]:
                return self.reply({"error": "Compliance bloqueou a exportação.",
                                   "bloqueios": avaliacao["bloqueios"]}, 422)
            manifesto = manifesto_exportacao(peca, estado)
            pacote = {k: peca.get(k, "") for k in ("id", "titulo", "formato", "data", "cta", "ativo", "legenda", "direcao", "status", "aprovado_por", "aprovado_em", "aprovacao_hash", "versao", "briefing", "estrategia", "referencias", "roteiro", "paginas", "ativos_vinculados", "arte", "copy", "pos_post", "calendario_id", "modo", "marca_dagua", "creci_na_peca")}
            if peca.get("derivada_de"):
                pacote.update(derivada_de=peca["derivada_de"], versao_origem=peca.get("versao_origem"))
            pacote["manifesto"] = manifesto
            try:
                pacote["arte_svg"] = [arte_pagina_svg(peca, i).decode()
                                      for i in range(len(peca.get("paginas") or [1]))]
            except ValueError as erro:
                return self.reply({"error": str(erro)}, 422)
            peca["exportado_em"] = manifesto["exportado_em"]
            banco().set("estado", estado)
            banco().auditar(path, email_da_sessao(self._token()),
                            f"pacote exportado versao={peca.get('versao', 1)}")
            return self.reply({"ok": True, "pacote": pacote,
                               "regra": "Exportar só peça aprovada pelo Andre, com manifesto. Nada foi publicado."})
        elif path in ("/api/conversas", "/api/conversas/teste"):
            if not isinstance(d, dict):
                return self.reply({"error": "Conversa inválida."}, 400)
            eh_teste = path.endswith("/teste") or bool(d.get("teste"))
            chave = d.get("chave_idempotencia")
            if "chave_idempotencia" in d and (
                    not isinstance(chave, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,80}", chave)):
                return self.reply({"error": "Chave de operação inválida."}, 400)
            try:
                conversa = criar_conversa(
                    d, email_da_sessao(self._token()), teste=eh_teste)
            except ValueError as exc:
                return self.reply({"error": str(exc)}, 400)
            existente = next((c for c in estado["conversas"] if c["teste"] == eh_teste and (
                (chave and c.get("chave_idempotencia") == chave) or
                (not chave and eh_teste and c.get("palavra_chave") == "TESTE"
                 and "Fluxo CRM" in c["nome"]))), None)
            if existente:
                if (chave and existente.get("assinatura_criacao") and
                        existente["assinatura_criacao"] != conversa["assinatura_criacao"]):
                    return self.reply({"error": "Esta operação já registrou outros dados. "
                                       "Confira a lista antes de iniciar outra conversa."}, 409)
                return self.reply({"ok": True, "estado": estado,
                                   "conversa": existente, "duplicado_evitado": True})
            estado["conversas"].append(conversa)
        elif path == "/api/conversas/atualizar":
            indice = next((i for i, c in enumerate(estado["conversas"])
                           if c["id"] == d.get("id")), None)
            if indice is None:
                return self.reply({"error": "Conversa não encontrada."}, 404)
            try:
                estado["conversas"][indice] = atualizar_conversa(
                    estado["conversas"][indice], d,
                    email_da_sessao(self._token()))
            except ValueError as exc:
                return self.reply({"error": str(exc)}, 400)
        elif path == "/api/calendario/atualizar":
            itens = {i["id"]: i for i in calendario_itens(estado)}
            item = itens.get(str(d.get("id", "")))
            if not item:
                return self.reply({"error": "Item do calendário não encontrado."}, 404)
            salvo = dict((estado["calendario"]["itens"].get(item["id"]) or {}))
            novo_status = str(d.get("status_calendario", "") or "")
            if novo_status:
                if novo_status not in STATUS_CALENDARIO:
                    return self.reply({"error": "Status do calendário inválido."}, 400)
                # Aprovado/exportado/publicado derivam da peça, nunca de clique
                # no calendário: planejamento não é aprovação.
                if novo_status in STATUS_DERIVADOS:
                    return self.reply(
                        {"error": "Aprovado, exportado e publicado derivam da "
                                  "peça aprovada pelo Andre, não do calendário."},
                        422)
                salvo["status_calendario"] = novo_status
            if d.get("data_planejada"):
                data = _data_iso(str(d["data_planejada"]))
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data):
                    return self.reply({"error": "Data planejada inválida."}, 400)
                salvo["data_planejada"] = data
            if d.get("pendencia"):
                pendencias = list(salvo.get("pendencias") or [])
                pendencias.append(str(d["pendencia"])[:200])
                salvo["pendencias"] = pendencias
            if d.get("resolver_pendencias"):
                salvo["pendencias"] = []
            salvo.setdefault("historico", []).append({
                "em": _agora(), "ator": email_da_sessao(self._token()),
                "status_calendario": salvo.get("status_calendario",
                                               item["status_calendario"]),
                "data_planejada": salvo.get("data_planejada",
                                            item["data_planejada"])})
            estado["calendario"]["itens"][item["id"]] = salvo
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
        if path in ("/api/conversas", "/api/conversas/teste"):
            return self.reply({"ok": True, "estado": estado,
                               "conversa": conversa, "duplicado_evitado": False})
        return self.reply({"ok": True, "estado": estado})


def main():
    validar_config()
    bind = "0.0.0.0" if PRODUCAO else "127.0.0.1"
    with ThreadingHTTPServer((bind, PORT), App) as servidor:
        print(f"Plataforma escutando em {bind}:{servidor.server_port} producao={PRODUCAO}", flush=True)
        iniciar_sonda()
        parar = Event()
        Thread(target=_periodica, args=(parar,), daemon=True).start()
        try:
            servidor.serve_forever()
        finally:
            parar.set()



if __name__ == "__main__":
    main()
