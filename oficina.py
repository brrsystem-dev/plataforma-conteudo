"""Planejamento determinístico compartilhado entre HTTP e MCP. Sem E/S."""
import re
import unicodedata

import carrossel

CAMPOS_MARCA = {"pilares": 500, "proibicoes": 1000, "bons": 1000, "maus": 1000}
LIMITES = {**CAMPOS_MARCA, "tema": 64, "publico": 60, "tom": 20, "modelo": 20,
           "referencias": 2000, "bio": 320, "quantidade": 2}


def linhas(valor):
    return [x.strip() for x in valor.splitlines() if x.strip()]


def normalizar(texto):
    simples = unicodedata.normalize("NFKD", texto.casefold())
    return " ".join(re.findall("[a-z0-9]+", "".join(c for c in simples if not unicodedata.combining(c))))


def viola(m, texto):
    alvo = f" {normalizar(texto)} "
    # Também reconhecer "medidas dos seus móveis" para o veto "medidas dos móveis".
    sem_possessivo = re.sub(r"\b(?:seus?|suas?) ", "", alvo)
    for campo in ("proibicoes", "maus"):
        for frase in linhas(m.get(campo, "")):
            termo = normalizar(frase)
            if campo == "proibicoes":
                termo = re.sub(r"^(?:nunca|nao) (?:(?:dizer|usar|fazer|mencionar) )?", "", termo)
            if termo and (f" {termo} " in alvo or f" {termo} " in sem_possessivo):
                return True
    return False


def diretrizes(d):
    if not isinstance(d, dict) or d.keys() - CAMPOS_MARCA.keys():
        raise ValueError("Confira os campos da memória.")
    marca = {}
    for k, limite in CAMPOS_MARCA.items():
        v = d.get(k, "")
        if not isinstance(v, str) or len(v) > limite:
            raise ValueError(f"Confira {k} (máximo de {limite} caracteres).")
        marca[k] = v.strip()
    for pilar in linhas(marca["pilares"]):
        if len(pilar) > 60 or "creci" in normalizar(pilar).replace(" ", "") or viola(marca, pilar):
            raise ValueError("Use pilares de até 60 caracteres, sem registro ou expressão vetada.")
    return marca


def memoria(d):
    if not isinstance(d, dict) or d.keys() - LIMITES.keys() - {"kit"}:
        raise ValueError("Confira os campos da oficina.")
    m = {"kit": carrossel.validar(d.get("kit", {}))}
    for campo, limite in LIMITES.items():
        valor = d.get(campo, "")
        if not isinstance(valor, str) or len(valor) > limite:
            raise ValueError(f"Confira {campo} (máximo de {limite} caracteres).")
        m[campo] = valor.strip()
    m["quantidade"] = m["quantidade"] or "1"
    if m["quantidade"] not in ("1", "3"):
        raise ValueError("Escolha gerar 1 ou 3 rascunhos.")
    if m["tom"] not in ("direto", "acolhedor") or m["modelo"] not in ("guia", "pergunta", *carrossel.MODELOS):
        raise ValueError("Escolha tom e modelo.")
    for chave in ("tema", "publico"):
        texto = unicodedata.normalize("NFKC", m[chave])
        if not texto or "creci" in re.sub(r"[\W_]", "", texto.casefold()):
            raise ValueError("Use tema e público sem registro profissional.")
    diretrizes({k: m[k] for k in CAMPOS_MARCA})
    return m


def planejar(m):
    tema = m["tema"]
    abertura = "Vamos por partes." if m["tom"] == "acolhedor" else "Direto ao ponto."
    referencias = [r.strip() for r in m["referencias"].splitlines() if r.strip()]
    angulos = [
        ("O que cabe no bolso?", "Some condomínio, deslocamento e despesas do imóvel.",
         "Separe custos mensais dos gastos de entrada.", "CONTA"),
        ("Qual endereço funciona?", "Compare o trajeto de dois imóveis no horário de trabalho.",
         "Anote o tempo de porta a porta e as baldeações.", "ROTA"),
        ("Antes da visita", "Peça a planta e confira as medidas dos ambientes.",
         "Leve as medidas dos seus móveis e confira as passagens.", "VISITA"),
    ]
    pecas = []
    pilares = linhas(m.get("pilares", ""))
    bons = linhas(m.get("bons", ""))
    quantidade = int(m.get("quantidade") or 1)
    for etapa, (gancho, passo, exemplo, palavra) in zip(("topo", "meio", "fundo"), angulos[:quantidade]):
        i = len(pecas)
        pilar = pilares[i % len(pilares)] if pilares else ""
        if pilar:
            gancho = f"{pilar} • {gancho}"
        if bons:
            # Emprestar a forma, nunca reproduzir alegações dos exemplos.
            modelo = bons[i % len(bons)]
            if "?" in modelo:
                pergunta = ("O que cabe no orçamento?", "Como comparar os trajetos?", "O que conferir na visita?")[i]
                gancho = f"{pilar or tema} • {pergunta}"
                abertura = "Vamos conferir?"
            elif len(modelo.split()) <= 8:
                abertura = "Confira."
            else:
                abertura = "Vamos analisar um critério de cada vez."
        convite = f"Envie {palavra} e me conte sua dúvida sobre {tema}."
        telas = [(gancho, tema), ("Na prática", passo), ("Confira", exemplo)]
        if m["modelo"] == "pergunta":
            telas = [(tema, gancho), ("Como decidir?", passo + " " + exemplo)]
        telas.append(("Vamos conversar?", convite))
        extra = {}
        if m["modelo"] in carrossel.MODELOS:
            telas = sequencia(m["modelo"], tema, gancho, passo, exemplo, convite)
            extra["arte"] = dict(kit=m["kit"], modelo=m["modelo"], resolucao="1080x1350")
        pecas.append(dict(**extra, estrategia={"funil": etapa, "pilar": pilar}, titulo=f"{tema} • {gancho}", origem="oficina", formato="Carrossel",
                          cta=palavra, legenda=convite, referencias=referencias,
                          briefing={"publico": m["publico"]},
                          direcao=f"Falar com {m['publico']} em tom {m['tom']}.",
                          roteiro="\n".join([gancho, f"{abertura} Hoje, {tema}.", passo, exemplo, convite]),
                          paginas=[dict(titulo=t, texto=x) for t, x in telas],
                          status="rascunho", aprovado_por="", creci_na_peca=False))
        texto = " ".join([gancho, tema, pecas[-1]["roteiro"], pecas[-1]["direcao"],
                          *(t for par in telas for t in par)])
        if viola(m, texto):
            raise ValueError("Plano contém uma expressão proibida ou exemplo ruim. Revise tema e diretrizes.")
    return pecas


def revisar(bio):
    sugestoes = []
    for padrao, acao in [(r"são paulo|sao paulo|\bsp\b", "Indique São Paulo como área de atuação."),
                         ("primeiro|mcmv|minha casa", "Especifique quem você ajuda a comprar."),
                         ("whats|envie|fale|chame", "Inclua uma chamada clara para conversar.")]:
        if not re.search(padrao, bio, re.I):
            sugestoes.append(acao)
    if len(bio) > 150:
        sugestoes.append("Encurte a bio e mantenha a chamada nas primeiras linhas.")
    if re.search(r"garantid|100%|sem análise", bio, re.I):
        sugestoes.append("Remova promessas e confira as condições com a instituição.")
    return sugestoes or ["Teste uma palavra de contato e acompanhe a origem no CRM."]


def sequencia(modelo, tema, gancho, passo, exemplo, convite):
    inicio = (gancho, tema)
    fim = ("Vamos conversar?", convite)
    return {
        "capa": [inicio, ("Um critério que muda a escolha", passo), ("Teste hoje", exemplo), fim],
        "lista": [(tema, "Checklist para decidir"), ("01 • Antes", passo), ("02 • Na hora", exemplo), fim],
        "mito": [("Mito", "O preço anunciado resolve toda a comparação."),
                 ("Realidade", gancho), ("Veja no seu caso", passo), ("Teste", exemplo), fim],
        "passos": [("01 • Defina a dúvida", gancho), ("02 • Investigue", passo), ("03 • Confira", exemplo), fim],
        "comparar": [(tema, "Compare com o mesmo critério"), ("Opção A", passo),
                     ("Opção B", "Repita a análise no segundo endereço."), ("Desempate", exemplo), fim],
        "prova": [(tema, "Como conferir antes de decidir"), ("Pergunta", gancho),
                  ("Evidência a buscar", passo), ("Registre a fonte e a data", exemplo), fim],
        "bastidores": [("Meu caderno de visita", tema), ("O que eu pergunto", gancho),
                       ("O que observar", passo), ("O que levar de volta", exemplo), fim],
        "convite": [(gancho, convite), ("Antes da conversa", passo), ("Traga uma dúvida", exemplo)],
    }[modelo]


def analisar(texto):
    if not isinstance(texto, str) or not texto.strip() or len(texto) > 2000:
        raise ValueError("Use uma referência de até 2.000 caracteres.")
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    lista = bool(re.search(r"^(?:[-•]|\d+[.)])", texto, re.M))
    pergunta = "?" in linhas[0]
    visual = "blocos curtos" if max(map(len, linhas)) < 65 else "blocos densos"
    if re.search("foto|imagem|retrato", texto, re.I):
        visual += " com menção a fotografia"
    if re.search("contraste|escuro|claro", texto, re.I):
        visual += " e indicação de contraste"
    proposta = ("Quanto do seu dia fica no trajeto até o metrô?" if pergunta else
                "Antes de escolher o apê, compare o caminho até o trabalho.")
    proposta += (" 1. Cronometre a ida. 2. Confira a volta." if lista else
                 " Faça o percurso no horário em que você realmente sai de casa.")
    proposta += " Envie ROTA para comparar bairros de São Paulo."
    if re.search("entrada|parcela|financiamento|orçamento", texto, re.I):
        proposta = ("A prestação ocupa qual parte do seu orçamento?" if pergunta else
                    "Separe o custo de morar do valor anunciado.")
        proposta += (" 1. Anote o condomínio. 2. Some o transporte." if lista else
                     " Reserve uma linha para condomínio e outra para transporte.")
        proposta += " Envie CONTA para organizar os gastos do primeiro imóvel."
    elif re.search("visita|planta|metragem", texto, re.I):
        proposta = ("O sofá passa pela porta do apartamento?" if pergunta else
                    "Leve uma fita métrica à próxima visita.")
        proposta += (" 1. Meça o elevador. 2. Confira o corredor." if lista else
                     " Simule o caminho dos móveis desde o elevador até a sala.")
        proposta += " Envie VISITA para preparar a conferência."
    if proposta.casefold() in texto.casefold():
        raise ValueError("Referência coincide com a sugestão. Escolha outro exemplo.")
    return dict(gancho="pergunta" if pergunta else "afirmação",
                estrutura=f"{len(linhas)} blocos • " + ("lista" if lista else "narrativa"),
                visual=visual, modelo="lista" if lista else "capa", proposta=proposta)


def conferir_paginas(peca):
    arte = peca.get("arte")
    if not isinstance(arte, dict) or not isinstance(arte.get("modelo"), str) or arte["modelo"] not in carrossel.MODELOS:
        raise ValueError("Escolha um dos oito modelos.")
    kit = carrossel.validar(arte.get("kit"))
    paginas = peca.get("paginas")
    if not isinstance(paginas, list) or not 1 <= len(paginas) <= 10:
        raise ValueError("Use de uma a dez páginas.")
    for pg in paginas:
        carrossel.blocos(pg, kit)
        texto = pg.get("titulo", "") + pg.get("texto", "")
        if "creci" in re.sub(r"[\W_]", "", texto.casefold()) and peca.get("creci_na_peca") is not True:
            raise ValueError("Registro profissional exige comando explícito.")


def exato(d):
    if not isinstance(d, dict) or set(d) != {"modelo", "kit", "textos"}:
        raise ValueError("Confira os campos.")
    textos = d["textos"]
    if not isinstance(textos, list) or not 1 <= len(textos) <= 10:
        raise ValueError("Use de uma a dez páginas.")
    peca = dict(titulo="Texto exato", origem="texto-exato", formato="Carrossel",
                arte=dict(kit=carrossel.validar(d["kit"]), modelo=d["modelo"], resolucao="1080x1350"),
                paginas=[dict(titulo="", texto=t) for t in textos],
                status="rascunho", aprovado_por="", creci_na_peca=False)
    conferir_paginas(peca)
    peca["titulo"] = textos[0].strip().splitlines()[0][:80]
    return peca
