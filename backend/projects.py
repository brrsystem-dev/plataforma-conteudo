"""Projetos com versões imutáveis e autoria isolada por conta."""
import json
import math
import base64
import io
import re
import secrets
from datetime import datetime, timezone


def init(c):
    c.execute("""CREATE TABLE IF NOT EXISTS projects (
        id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, project_type TEXT NOT NULL,
        title TEXT NOT NULL, version INTEGER NOT NULL, status TEXT NOT NULL,
        parent_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
    c.execute("CREATE INDEX IF NOT EXISTS owner_projects ON projects(owner_id, updated_at, id)")
    c.execute("""CREATE TABLE IF NOT EXISTS project_versions (
        project_id TEXT NOT NULL REFERENCES projects(id), version INTEGER NOT NULL,
        title TEXT NOT NULL, document TEXT NOT NULL, created_at TEXT NOT NULL,
        PRIMARY KEY(project_id,version))""")
    c.execute("""CREATE TABLE IF NOT EXISTS approval_records (
        project_id TEXT NOT NULL, version INTEGER NOT NULL, actor TEXT NOT NULL,
        approved_at TEXT NOT NULL, PRIMARY KEY(project_id,version),
        FOREIGN KEY(project_id,version) REFERENCES project_versions(project_id,version))""")


TABLES = {"projects": "id,owner_id,project_type,title,version,status,parent_id,created_at,updated_at",
          "project_versions": "project_id,version,title,document,created_at",
          "approval_records": "project_id,version,actor,approved_at"}


def backup(db, state):
    with db._sessao() as c:
        if db.url:
            c.execute("LOCK TABLE projects, project_versions, approval_records IN SHARE MODE")
        rows = {name: [list(row) for row in c.execute(
            f"SELECT {fields} FROM {name} ORDER BY 1,2").fetchall()] for name,fields in TABLES.items()}
        if rows["projects"]:
            state["studio_v1"] = rows


def restore(db, state):
    rows = state.pop("studio_v1", None)
    if rows is None:
        return
    with db._sessao() as c:
        if c.execute("SELECT 1 FROM projects LIMIT 1").fetchone():
            raise ValueError("Restaure os projetos em um destino vazio.")
        for name, fields in TABLES.items():
            params = ",".join([db.ph]*len(fields.split(",")))
            for row in rows[name]:
                c.execute(f"INSERT INTO {name} ({fields}) VALUES ({params})",row)
        if c.execute("""SELECT 1 FROM projects p LEFT JOIN project_versions v
            ON v.project_id=p.id AND v.version=p.version WHERE v.project_id IS NULL""").fetchone():
            raise ValueError("Versão do projeto ausente.")


class Fault(ValueError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def validate_document(doc):
    if not isinstance(doc, dict) or len(json.dumps(doc, allow_nan=False).encode()) > 10_000_000:
        raise Fault(400, "Documento inválido ou maior que 10 MB.")


def check_design(doc, compliance):
    pages, assets = doc.get("pages"), doc.get("assets", {})
    if not isinstance(pages, list) or not 1 <= len(pages) <= 20 or not isinstance(assets, dict):
        raise Fault(422, "Confira as páginas e imagens.")
    if (doc.get("version") != 1 or doc.get("width") != 1080 or doc.get("height") not in (1080,1350,1920)
            or {"type":"signature","height":80} not in doc.get("safeZones", [])):
        raise Fault(422, "Preserve a faixa de assinatura.")
    texts = []
    for page in pages:
        if (not isinstance(page,dict) or not isinstance(page.get("layers"),list) or not 1 <= len(page["layers"]) <= 64
                or page.get("family") not in ("Paulista","Caderno","Noturno","Terra")):
            raise Fault(422, "Página incompleta.")
        for layer in page["layers"]:
            if not isinstance(layer,dict) or layer.get("type") not in {"photo","text","shape","skyline"}:
                raise Fault(422, "Camada inválida.")
            def number(key):
                n = layer.get(key)
                if type(n) not in (int,float) or not math.isfinite(n):
                    raise Fault(422, "Valor de camada inválido.")
                return n
            x,y,w,h = map(number,("x","y","w","h"))
            if (min(x,y)<0 or min(w,h)<1 or x+w>1080 or y+h>doc["height"]-80
                    or not 0 <= number("opacity") <= 100):
                raise Fault(422, "Camada fora da área segura.")
            if layer["type"] == "text":
                if (not isinstance(layer.get("text"),str) or len(layer["text"])>900
                        or layer.get("font") not in ("Arial","Georgia","monospace")
                        or not 12 <= number("size") <= 300):
                    raise Fault(422,"Confira o texto e a tipografia.")
                texts.append(layer["text"])
            if layer["type"] == "photo" and layer.get("asset") not in assets:
                raise Fault(422, "Imagem ausente.")
    for asset in assets.values():
        if not isinstance(asset,dict) or asset.get("rights") is not True:
            raise Fault(422, "Confirme os direitos das imagens.")
        from PIL import Image
        data = asset.get("data")
        prefix = "data:image/jpeg;base64,"
        if not isinstance(data,str) or not data.startswith(prefix):
            raise Fault(422,"Imagem inválida.")
        try:
            with Image.open(io.BytesIO(base64.b64decode(data[len(prefix):], validate=True))) as img:
                if img.format != "JPEG" or img.width*img.height > 25_000_000 or img.getexif():
                    raise ValueError
                img.verify()
        except (OSError,ValueError,Image.DecompressionBombError) as exc:
            raise Fault(422,"Use uma imagem JPEG sem metadados pessoais.") from exc
    errors = compliance("\n".join(texts))
    if errors:
        raise Fault(422, " ".join(errors))


def handle(db, owner, path, query, body, titular, compliance):
    match = re.fullmatch(r"/api/v1/projects(?:/([a-f0-9]{24})(?:/(versions|duplicate|restore|archive|approve|export))?)?",path)
    if not match:
        raise Fault(404,"Rota de projeto inexistente.")
    pid, action = match.groups()
    now = datetime.now(timezone.utc).isoformat()
    with db._sessao() as c:
        def sql(q,*args):
            return c.execute(q.replace("?",db.ph),args)
        if not pid and body is None:
            limit = int(query.get("limit",["25"])[0])
            offset = int(query.get("offset",["0"])[0])
            if not 1 <= limit <= 100 or offset < 0:
                raise Fault(400,"Paginação inválida.")
            kind = query.get("project_type",[""])[0]
            where = "owner_id=?" + (" AND project_type=?" if kind else "")
            params = (owner,kind) if kind else (owner,)
            keys = "id,title,status,version,project_type,updated_at,parent_id"
            rows = sql(f"SELECT {keys} FROM projects WHERE {where} ORDER BY updated_at DESC,id LIMIT ? OFFSET ?",*params,limit,offset)
            return dict(items=[dict(zip(keys.split(","),row)) for row in rows.fetchall()],
                        total=sql(f"SELECT COUNT(*) FROM projects WHERE {where}",*params).fetchone()[0])
        if pid:
            row = sql("""SELECT p.title,p.version,p.project_type,p.status,v.document,p.parent_id
                FROM projects p JOIN project_versions v ON p.id=v.project_id AND p.version=v.version
                WHERE p.id=? AND p.owner_id=?""",pid,owner).fetchone()
            if not row:
                raise Fault(404,"Projeto ausente.")
            title,version,kind,status,raw,parent = row
            doc = json.loads(raw)
            if action == "versions" and body is None:
                rows = sql("SELECT version,title,created_at FROM project_versions WHERE project_id=? ORDER BY version DESC",pid)
                return {"items":[dict(zip(("version","title","created_at"),r)) for r in rows.fetchall()]}
            if body is None and action or body is not None and action == "versions":
                raise Fault(405,"Método inválido.")
            if body is not None and (type(body.get("version")) is not int or body["version"] != version):
                raise Fault(409,"Versão desatualizada. Recarregue o projeto.")
        else:
            version, parent, title, doc = 0, None, "", None
            kind = body.get("project_type","design")
            if kind not in ("design","storyboard","video","campaign"):
                raise Fault(400,"Tipo de projeto inválido.")
        if body is not None:
            if action in ("approve","export"):
                if kind != "design":
                    raise Fault(422,"Aprovação disponível apenas no editor gráfico.")
                if not titular:
                    raise Fault(403,"Decisão exclusiva do titular.")
                check_design(doc,compliance)
            if action == "export":
                if status != "approved" or not sql("SELECT 1 FROM approval_records WHERE project_id=? AND version=? AND actor=?",pid,version,owner).fetchone():
                    raise Fault(403,"Aprove esta versão primeiro.")
            elif action in ("approve","archive"):
                target = "approved" if action=="approve" else "archived"
                if status=="archived":
                    raise Fault(409,"Restaure uma versão antes de continuar.")
                if status != target:
                    if sql("UPDATE projects SET status=?,updated_at=? WHERE id=? AND version=? AND status=?",target,now,pid,version,status).rowcount!=1:
                        raise Fault(409,"Projeto alterado.")
                    if action=="approve":
                        sql("INSERT INTO approval_records VALUES (?,?,?,?)",pid,version,owner,now)
                    status=target
            else:
                if action=="duplicate":
                    parent,pid,version=pid,None,0
                elif action=="restore":
                    source=body.get("source_version")
                    if type(source) is not int:
                        raise Fault(400,"Versão de origem inválida.")
                    old=sql("SELECT title,document FROM project_versions WHERE project_id=? AND version=?",pid,source).fetchone()
                    if not old:
                        raise Fault(404,"Versão ausente.")
                    title,doc=old[0],json.loads(old[1])
                else:
                    doc=body.get("document",doc)
                title=body.get("title",title)
                if not isinstance(title,str) or not 1<=len(title.strip())<=200:
                    raise Fault(400,"Informe um título de até 200 caracteres.")
                validate_document(doc)
                if kind=="design":
                    check_design(doc, lambda text: [])
                if not pid:
                    pid=secrets.token_hex(12)
                    sql("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?)",pid,owner,kind,title,1,"draft",parent,now,now)
                elif sql("UPDATE projects SET title=?,version=version+1,status='draft',updated_at=? WHERE id=? AND version=? AND status=?",
                         title,now,pid,version,status).rowcount!=1:
                    raise Fault(409,"Projeto alterado em outra sessão.")
                version+=1
                status="draft"
                sql("INSERT INTO project_versions VALUES (?,?,?,?,?)",pid,version,title,json.dumps(doc,ensure_ascii=False),now)
        return {"project":dict(id=pid,title=title,version=version,document=doc,project_type=kind,status=status,parent_id=parent)}
