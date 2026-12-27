"""Engine SQLite: tentativa registrada antes de gerar, histórico por etapa,
idempotência, versionamento com bloqueio após alteração, aprovação exclusiva,
kit de marca persistente e funil conversa→lead→visita. Nada publica."""
import hashlib
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from uuid import uuid4

import compliance
import editorial

STAGES = ("Conversa", "Qualificada", "Lead", "Agendada", "Realizada")
LEASE_SECONDS = 60
SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY, key TEXT UNIQUE NOT NULL, count INTEGER NOT NULL,
 semana_offset INTEGER NOT NULL DEFAULT 0, created TEXT DEFAULT CURRENT_TIMESTAMP,
 status TEXT, error TEXT DEFAULT '', modelo TEXT DEFAULT '', registro TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS attempts(
 id INTEGER PRIMARY KEY, job TEXT REFERENCES jobs(id),
 created TEXT DEFAULT CURRENT_TIMESTAMP, status TEXT, error TEXT DEFAULT '', deadline REAL);
CREATE TABLE IF NOT EXISTS steps(
 id INTEGER PRIMARY KEY, job TEXT REFERENCES jobs(id), etapa TEXT, agente TEXT,
 detalhe TEXT DEFAULT '', created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS pieces(
 id TEXT PRIMARY KEY, job TEXT REFERENCES jobs(id), payload TEXT NOT NULL,
 version INTEGER NOT NULL DEFAULT 1, approved_version INTEGER,
 status TEXT NOT NULL DEFAULT 'revisao', scheduled TEXT DEFAULT '');
CREATE UNIQUE INDEX IF NOT EXISTS keyword_unique ON pieces(json_extract(payload,'$.keyword'));
CREATE TABLE IF NOT EXISTS piece_versions(
 id INTEGER PRIMARY KEY, piece TEXT REFERENCES pieces(id), version INTEGER,
 payload TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(piece,version));
CREATE TABLE IF NOT EXISTS contacts(
 id TEXT PRIMARY KEY, piece TEXT REFERENCES pieces(id), stage TEXT NOT NULL,
 origem TEXT DEFAULT 'manual', created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS events(
 contact TEXT REFERENCES contacts(id), stage TEXT,
 created TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(contact,stage));
CREATE TABLE IF NOT EXISTS brand(
 id INTEGER PRIMARY KEY CHECK(id=1), logo TEXT DEFAULT '', foto TEXT DEFAULT '',
 telefone TEXT DEFAULT '', bairro TEXT DEFAULT 'São Paulo/SP',
 publico TEXT DEFAULT 'quem paga aluguel e tem FGTS');
CREATE TABLE IF NOT EXISTS audit(
 id INTEGER PRIMARY KEY, ator TEXT, acao TEXT, detalhe TEXT DEFAULT '',
 created TEXT DEFAULT CURRENT_TIMESTAMP);
INSERT OR IGNORE INTO brand(id) VALUES(1);
"""


def db_path():
    return os.getenv("DB", os.path.join(os.path.dirname(__file__), "data", "plataforma.sqlite3"))


@contextmanager
def transaction():
    path = db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SCHEMA)
        with db:
            db.execute("BEGIN IMMEDIATE")
            for row in db.execute(
                    "SELECT id,job FROM attempts WHERE status='Gerando' AND deadline<=?",
                    (time.time(),)).fetchall():
                _finish(db, row["job"], row["id"], "Tempo esgotado. Tente novamente.")
            yield db
    finally:
        db.close()


def _finish(db, job, attempt, error=""):
    status = "Falhou" if error else "Concluída"
    upd = db.execute("UPDATE attempts SET status=?,error=? WHERE id=? AND status='Gerando'",
                     (status, error, attempt))
    if upd.rowcount:
        db.execute("UPDATE jobs SET status=?,error=? WHERE id=?", (status, error, job))
    return bool(upd.rowcount)


def _step(db, job, etapa, agente, detalhe=""):
    db.execute("INSERT INTO steps(job,etapa,agente,detalhe) VALUES(?,?,?,?)",
               (job, etapa, agente, detalhe))


def _audit(db, ator, acao, detalhe=""):
    db.execute("INSERT INTO audit(ator,acao,detalhe) VALUES(?,?,?)", (ator, acao, detalhe))


def perfil(db):
    r = db.execute("SELECT bairro,publico,telefone FROM brand WHERE id=1").fetchone()
    return dict(r)


def generate(key, count=7, semana_offset=0):
    if not isinstance(key, str) or not (8 <= len(key) <= 160):
        raise ValueError("Chave inválida")
    if count not in (1, 7):
        raise ValueError("Escolha uma peça ou sete")
    with transaction() as db:
        row = db.execute("SELECT * FROM jobs WHERE key=?", (key,)).fetchone()
        if row:
            job = row["id"]
            if row["status"] != "Falhou":
                return job  # idempotente: mesma chave, mesmo job, sem duplicar
            db.execute("UPDATE jobs SET status='Gerando',error='' WHERE id=?", (job,))
        else:
            job = uuid4().hex
            db.execute("INSERT INTO jobs(id,key,count,semana_offset,status) VALUES(?,?,?,?, 'Gerando')",
                       (job, key, count, semana_offset))
        attempt = db.execute(
            "INSERT INTO attempts(job,status,deadline) VALUES(?,'Gerando',?)",
            (job, time.time() + LEASE_SECONDS)).lastrowid
        _step(db, job, "tentativa-registrada", "qa", f"attempt={attempt} count={count}")
        prof = perfil(db)
    try:
        pecas, registro = editorial.gerar_semana(job, prof, semana_offset, count)
        with transaction() as db:
            _step(db, job, "estrategia", "estrategista",
                  json.dumps(registro["estrategia"], ensure_ascii=False))
            _step(db, job, "geracao", "roteirista",
                  f"modelo={registro['modelo']} tokens_in={registro.get('tokens_in',0)} "
                  f"tokens_out={registro.get('tokens_out',0)} custo_usd={registro.get('custo_usd',0):.6f} "
                  f"semana={registro.get('semana', semana_offset+1)} "
                  f"fonte={registro.get('fonte_unica_versao','')} "
                  f"travas={registro.get('travas_versao','')} {registro['nota_modelo']}")
            for p in pecas:
                ok, faltando, gates = compliance.aprovavel(p)
                p["checks"], p["compliance_ok"], p["compliance_faltando"] = gates, ok, faltando
                if not ok:
                    raise ValueError(f"Compliance bloqueou {p['keyword']}: {faltando}")
            for p in pecas:
                p["registro_geracao"] = dict(
                    modelo=registro["modelo"], tokens_in=registro.get("tokens_in", 0),
                    tokens_out=registro.get("tokens_out", 0),
                    custo_usd=registro.get("custo_usd", 0.0),
                    fonte_unica_versao=registro.get("fonte_unica_versao", ""),
                    travas_versao=registro.get("travas_versao", ""))
            _step(db, job, "compliance-9-gates", "compliance",
                  "9/9 + travas T1-T5 em todas as peças")
            if _finish(db, job, attempt):
                for p in pecas:
                    payload = json.dumps(dict(p, job=job), ensure_ascii=False)
                    db.execute("INSERT INTO pieces(id,job,payload,version,status) VALUES(?,?,?,1,'revisao')",
                               (p["id"], job, payload))
                    db.execute("INSERT INTO piece_versions(piece,version,payload) VALUES(?,1,?)",
                               (p["id"], payload))
                db.execute("UPDATE jobs SET modelo=?,registro=? WHERE id=?",
                           (registro["modelo"], json.dumps(registro, ensure_ascii=False), job))
                _step(db, job, "persistido", "qa", f"{len(pecas)} peças gravadas atomicamente")
    except Exception as exc:
        with transaction() as db:
            _step(db, job, "falha", "qa", f"{type(exc).__name__}: {exc}")
            _finish(db, job, attempt, f"Falha registrada ({type(exc).__name__}). Tente novamente.")
    return job


def _piece_row(db, piece_id):
    row = db.execute("SELECT * FROM pieces WHERE id=?", (piece_id,)).fetchone()
    if not row:
        raise ValueError("Peça não encontrada")
    return row


def edit_piece(piece_id, campos, ator="andre"):
    """Edição individual: nova versão, aprovação anterior deixa de valer."""
    permitidos = {"title", "body", "script", "caption", "visual_text", "scheduled"}
    with transaction() as db:
        row = _piece_row(db, piece_id)
        p = json.loads(row["payload"])
        for k, v in campos.items():
            if k in permitidos and isinstance(v, str):
                p[k] = v
        ok, faltando, gates = compliance.aprovavel(p)
        p["checks"], p["compliance_ok"], p["compliance_faltando"] = gates, ok, faltando
        nova = row["version"] + 1
        p["version"] = nova
        p["approved_version"] = None
        payload = json.dumps(p, ensure_ascii=False)
        db.execute("UPDATE pieces SET payload=?,version=?,approved_version=NULL,"
                   "status='revisao',scheduled=? WHERE id=?",
                   (payload, nova, campos.get("scheduled", row["scheduled"]), piece_id))
        db.execute("INSERT INTO piece_versions(piece,version,payload) VALUES(?,?,?)",
                   (piece_id, nova, payload))
        _audit(db, ator, "editar-peca", f"{piece_id} v{nova} compliance_ok={ok}")
        return dict(version=nova, compliance_ok=ok, faltando=faltando)


def regenerate_field(piece_id, campo, ator="andre"):
    """Regeneração parcial de um campo a partir do tema, sem tocar no resto."""
    if campo not in ("title", "body", "caption", "script"):
        raise ValueError("Campo não regenerável")
    with transaction() as db:
        row = _piece_row(db, piece_id)
        p = json.loads(row["payload"])
    tema = next(t for t in editorial.TEMAS if t[0] == p["theme"])
    opcoes = [o for o in tema[3] if o[0] != p["title"]] or tema[3]
    nova = editorial._montar_peca(p["job"], 0, tema, opcoes[0],
                                  {"bairro": "São Paulo/SP"}, p["keyword"])
    return edit_piece(piece_id, {campo: nova[campo]}, ator)


def approve(piece_id, ator):
    """Aprovação exclusiva do André, por versão, com compliance 9/9 e marca."""
    if ator != "andre":
        raise PermissionError("Aprovação exclusiva do André")
    with transaction() as db:
        row = _piece_row(db, piece_id)
        p = json.loads(row["payload"])
        ok, faltando, _ = compliance.aprovavel(p)
        if not ok:
            raise ValueError(f"Compliance bloqueia aprovação: {faltando}")
        marca = db.execute("SELECT logo,foto FROM brand WHERE id=1").fetchone()
        gate_marca = bool(marca["logo"] and marca["foto"])
        db.execute("UPDATE pieces SET approved_version=?,status='aprovada' WHERE id=?",
                   (row["version"], piece_id))
        _audit(db, ator, "aprovar", f"{piece_id} v{row['version']} marca_completa={gate_marca}")
        return dict(version=row["version"], marca_completa=gate_marca,
                    aviso="" if gate_marca else "Logo/foto oficiais pendentes: exportação final travada.")


def export_package(piece_id):
    """Pacote de publicação manual. Trava sem aprovação da versão e sem marca."""
    with transaction() as db:
        row = _piece_row(db, piece_id)
        p = json.loads(row["payload"])
        marca = db.execute("SELECT * FROM brand WHERE id=1").fetchone()
    if row["approved_version"] != row["version"]:
        raise ValueError("Versão atual não aprovada pelo André")
    if not (marca["logo"] and marca["foto"]):
        raise ValueError("Logo/foto oficiais pendentes: exportação final travada")
    telefone = re.sub(r"\D", "", marca["telefone"] or "")
    link = f"https://wa.me/{telefone}?text={p['keyword']}" if telefone else ""
    return dict(titulo=p["title"], legenda=p["caption"], roteiro=p["script"],
                texto_visual=p["visual_text"], palavra_chave=p["keyword"],
                link_whatsapp=link, versao=row["version"],
                hash=hashlib.sha256(row["payload"].encode()).hexdigest()[:16])


import re  # noqa: E402


def set_brand(logo="", foto="", telefone=None, bairro=None, publico=None, ator="andre"):
    with transaction() as db:
        atual = db.execute("SELECT * FROM brand WHERE id=1").fetchone()
        db.execute("UPDATE brand SET logo=?,foto=?,telefone=?,bairro=?,publico=? WHERE id=1",
                   (logo or atual["logo"], foto or atual["foto"],
                    atual["telefone"] if telefone is None else telefone,
                    atual["bairro"] if bairro is None else bairro,
                    atual["publico"] if publico is None else publico))
        _audit(db, ator, "kit-marca", "logo/foto/telefone atualizados")
    return brand_state()


def brand_state():
    with transaction() as db:
        r = db.execute("SELECT * FROM brand WHERE id=1").fetchone()
    return dict(tem_logo=bool(r["logo"]), tem_foto=bool(r["foto"]),
                telefone=r["telefone"], bairro=r["bairro"], publico=r["publico"],
                logo=r["logo"], foto=r["foto"])


def advance(piece, contact, origem="manual"):
    with transaction() as db:
        if not contact:
            _piece_row(db, piece)
            contact = uuid4().hex
            stage = STAGES[0]
            db.execute("INSERT INTO contacts(id,piece,stage,origem) VALUES(?,?,?,?)",
                       (contact, piece, stage, origem))
        else:
            row = db.execute("SELECT stage FROM contacts WHERE id=? AND piece=?",
                             (contact, piece)).fetchone()
            if not row or row[0] == STAGES[-1]:
                raise ValueError("Avanço inválido")
            stage = STAGES[STAGES.index(row[0]) + 1]
            db.execute("UPDATE contacts SET stage=? WHERE id=?", (stage, contact))
        db.execute("INSERT INTO events(contact,stage) VALUES(?,?)", (contact, stage))
    return contact


def state():
    with transaction() as db:
        jobs = [dict(r, attempts=[], steps=[]) for r in
                db.execute("SELECT * FROM jobs ORDER BY rowid DESC")]
        idx = {j["id"]: j for j in jobs}
        for r in db.execute("SELECT job,created,status,error FROM attempts ORDER BY id"):
            if r["job"] in idx:
                idx[r["job"]]["attempts"].append(dict(r))
        for r in db.execute("SELECT job,etapa,agente,detalhe,created FROM steps ORDER BY id"):
            if r["job"] in idx:
                idx[r["job"]]["steps"].append(dict(r))
        pieces = []
        for r in db.execute("SELECT p.* FROM pieces p JOIN jobs j ON j.id=p.job "
                            "ORDER BY j.rowid DESC,p.rowid"):
            p = json.loads(r["payload"])
            p.update(version=r["version"], approved_version=r["approved_version"],
                     status=r["status"], scheduled=r["scheduled"])
            pieces.append(p)
        contacts = [dict(r) for r in db.execute("SELECT * FROM contacts ORDER BY rowid DESC")]
        funil = {s: 0 for s in STAGES}
        for c in contacts:
            funil[c["stage"]] += 1
        audit = [dict(r) for r in db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 50")]
    marca = brand_state()
    marca.pop("logo"); marca.pop("foto")
    return dict(jobs=jobs, pieces=pieces, contacts=contacts, funil=funil,
                marca=marca, agentes=[dict(id=a[0], nome=a[1], funcao=a[2])
                                      for a in editorial.AGENTES], audit=audit)
