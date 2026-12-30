"""Contratos, histórico e indicadores de conversas da plataforma pessoal."""
import hashlib
import json
import re
import secrets
import time

ETAPAS_CRM = ["recepcao", "qualificacao", "simulacao", "selecao",
              "visita_agendada", "visita_realizada", "proposta", "negociacao",
              "venda", "pos_venda", "indicacao", "perdido"]
_ETAPA_LEGADO = {"visita": "visita_agendada", "pos-venda": "pos_venda"}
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
    if atribuicao not in ("comprovada", "declarada", "provavel", "desconhecida"):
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
            "versao": origem.get("versao") if type(origem.get("versao")) is int else None,
            "campanha": _txt(origem.get("campanha"), 100),
            "evidencia": _txt(origem.get("evidencia"), 100),
            "publicacao_titulo": _txt(origem.get("publicacao_titulo"), 200),
            "palavra_chave": palavra,
            "canal": _txt(origem.get("canal") or c.get("canal"), 40),
            "atribuicao": atribuicao,
        },
        "palavra_chave": palavra,
        "qualificacao": qualificacao,
        "qualificado": _esta_qualificado(qualificacao),
        "etapa": etapa,
        "interesse": _txt(c.get("interesse"), 100),
        "observacoes": _txt(c.get("observacoes"), 300),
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
    if "motivo_perda" in dados:
        mesclado["perda"] = {"motivo": _txt(dados["motivo_perda"])}
    if conversa["origem"].get("versao"):
        mesclado["origem"] = conversa["origem"]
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


def indicadores(estado):
    """P5: só registro existente conta; ausência de registro não é zero."""
    conversas = [normalizar_conversa(c) for c in estado.get("conversas", [])]
    testes = [c for c in conversas if c["teste"]]
    unicas, duplicidades, vistos = [], 0, set()
    for c in conversas:
        if c["teste"]:
            continue
        # Com intenção persistente, nome igual não prova duplicidade.
        chave = (c["historico"][0].get("ator", "") if c["historico"] else "",
                 c["chave_idempotencia"], "intencao") if c["chave_idempotencia"] else (
            c["nome"].strip().lower(), c["palavra_chave"])
        if c["duplicado_de"] or ((chave[0] or c["chave_idempotencia"]) and chave in vistos):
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
        chave = (c["origem"]["publicacao_id"], c["origem"]["versao"])
        item = por_publicacao.setdefault(chave, {
            "publicacao_id": chave[0], "versao": chave[1],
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
    datas = [c["criado_em"][:10] for c in unicas if c["criado_em"]]
    return {
        "periodo": {"inicio": min(datas, default=None), "fim": max(datas, default=None),
                    "sem_data": len(unicas) - len(datas)},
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
        "atribuicao": {**{tipo: conta(lambda c: c["origem"]["atribuicao"] == tipo)
                          for tipo in ("comprovada", "declarada", "provavel", "desconhecida")},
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
