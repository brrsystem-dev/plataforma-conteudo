"""Projeção SQL do CRM. O agregado v2 continua reversível e entra no backup."""
import json

from .crm import ETAPAS_CRM, normalizar_conversa


def migrar(c, ph):
    c.execute("""CREATE TABLE IF NOT EXISTS crm_conversations (
        id TEXT PRIMARY KEY, ator TEXT NOT NULL, teste INTEGER NOT NULL,
        intencao TEXT, assinatura TEXT NOT NULL, etapa TEXT NOT NULL,
        ordem INTEGER NOT NULL, documento TEXT NOT NULL,
        UNIQUE(ator, teste, intencao))""")
    c.execute("CREATE INDEX IF NOT EXISTS crm_ordem ON crm_conversations(teste, ordem)")
    if not c.execute("SELECT 1 FROM schema_migrations WHERE versao=4").fetchone():
        row = c.execute(f"SELECT valor FROM estado WHERE chave={ph}", ("estado",)).fetchone()
        if row:
            sincronizar(c, ph, json.loads(row[0]).get("conversas", []))


def autor(item):
    eventos = item.get("historico") or [{}]
    return str(eventos[0].get("ator") or "").strip().lower()


def sincronizar(c, ph, lista):
    """Atualiza apenas linhas alteradas na transação do agregado e da auditoria."""
    itens = {}
    chaves = set()
    for i, original in enumerate(lista):
        item = normalizar_conversa(original)
        if not original.get("id"):
            item["id"] = f"legado-{i}"
        if item["id"] in itens:
            raise ValueError("IDs repetidos no CRM. Revise a origem antes de migrar.")
        ator, teste = autor(item), int(item["teste"])
        chave = item["chave_idempotencia"] or None
        # Preserva duplicatas históricas no documento. Apenas a primeira responde ao replay.
        identidade = (ator, teste, chave)
        if identidade in chaves:
            chave = None
        chaves.add(identidade)
        itens[item["id"]] = (ator, teste, chave, item["assinatura_criacao"], item["etapa"], i,
                              json.dumps(item, ensure_ascii=False, sort_keys=True))

    cur = c.execute("SELECT id, ordem, documento FROM crm_conversations")
    anteriores = {}
    while (row := cur.fetchone()) is not None:
        anteriores[row[0]] = (row[1], row[2])
    for ident, versao in anteriores.items():
        if ident not in itens or itens[ident][-2:] != versao:
            c.execute(f"DELETE FROM crm_conversations WHERE id={ph}", (ident,))
        else:
            del itens[ident]
    valores = ", ".join([ph] * 8)
    for ident, item in itens.items():
        c.execute(f"""INSERT INTO crm_conversations
            (id, ator, teste, intencao, assinatura, etapa, ordem, documento)
            VALUES ({valores})""", (ident, *item))


def reservar(db, conversa, ordem):
    """Restringe novas intenções no banco antes da escrita do agregado."""
    params = ", ".join([db.ph] * 8)
    with db._sessao() as c:
        cur = c.execute(f"""INSERT INTO crm_conversations
            (id, ator, teste, intencao, assinatura, etapa, ordem, documento)
            VALUES ({params}) ON CONFLICT(ator, teste, intencao) DO NOTHING""",
            (conversa["id"], autor(conversa), int(conversa["teste"]),
             conversa["chave_idempotencia"], conversa["assinatura_criacao"],
             conversa["etapa"], ordem, json.dumps(conversa, ensure_ascii=False, sort_keys=True)))
        return cur.rowcount == 1


def procurar(db, ator, teste, chave):
    ph = db.ph
    with db._sessao() as c:
        r = c.execute(f"""SELECT documento FROM crm_conversations
            WHERE ator IN ({ph}, '') AND teste={ph} AND intencao={ph}
            ORDER BY ator DESC LIMIT 1""", (ator.lower(), int(teste), chave)).fetchone()
    return json.loads(r[0]) if r else None


def pagina(db, params):
    def campo(nome, padrao):
        return params.get(nome, [padrao])[0]

    limite, inicio = int(campo("limit", "20")), int(campo("offset", "0"))
    etapa, ordem = campo("etapa", ""), campo("order", "desc")
    teste = campo("incluir_teste", "0")
    if (not 1 <= limite <= 100 or not 0 <= inicio <= 1000000 or teste not in ("0", "1")
            or ordem not in ("asc", "desc") or (etapa and etapa not in ETAPAS_CRM)):
        raise ValueError("Paginação ou filtro inválido.")
    where = ["1=1" if teste == "1" else "teste=0"]
    args = []
    if etapa:
        where.append("etapa=" + db.ph)
        args.append(etapa)
    base = " FROM crm_conversations WHERE " + " AND ".join(where)
    sql = f"SELECT documento {base} ORDER BY ordem {ordem} LIMIT {db.ph} OFFSET {db.ph}"
    with db._sessao() as c:
        total = c.execute("SELECT count(*)" + base, args).fetchone()[0]
        rows = c.execute(sql, (*args, limite, inicio)).fetchall()
    return dict(ok=True, items=[json.loads(r[0]) for r in rows],
                total=total, limit=limite, offset=inicio)


def vincular(estado, conversa):
    """Fixa a versão selecionada, sem inferir que a peça causou o contato."""
    origem = conversa["origem"]
    ident = origem["publicacao_id"]
    if not ident:
        origem.update(atribuicao="desconhecida", versao=None, publicacao_titulo="")
        return
    peca = next((p for p in estado["pecas"] if p["id"] == ident), None)
    if not peca or (peca.get("teste") and not conversa["teste"]):
        raise ValueError("Origem inexistente ou incompatível com o atendimento.")
    if origem["versao"] != peca["versao"]:
        raise ValueError("Versão da peça mudou. Atualize e confira a origem.")
    origem["publicacao_titulo"] = peca["titulo"]
    if origem["atribuicao"] == "comprovada" and not origem["evidencia"]:
        raise ValueError("Informe uma referência de prova sem dados pessoais ou use declarada.")
