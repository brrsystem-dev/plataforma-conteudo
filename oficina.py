"""Planejamento determinístico compartilhado entre HTTP e MCP. Sem E/S."""
import re
import unicodedata

LIMITES = {"tema": 64, "publico": 60, "tom": 20, "modelo": 20,
           "referencias": 2000, "bio": 320}


def memoria(d):
    if not isinstance(d, dict) or d.keys() - LIMITES.keys():
        raise ValueError("Confira os campos da oficina.")
    m = {}
    for campo, limite in LIMITES.items():
        valor = d.get(campo, "")
        if not isinstance(valor, str) or len(valor) > limite:
            raise ValueError(f"Confira {campo} (máximo de {limite} caracteres).")
        m[campo] = valor.strip()
    if m["tom"] not in ("direto", "acolhedor") or m["modelo"] not in ("guia", "pergunta"):
        raise ValueError("Escolha tom e modelo.")
    for chave in ("tema", "publico"):
        texto = unicodedata.normalize("NFKC", m[chave])
        if not texto or "creci" in re.sub(r"[\W_]", "", texto.casefold()):
            raise ValueError("Use tema e público sem registro profissional.")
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
    for gancho, passo, exemplo, palavra in angulos:
        convite = f"Envie {palavra} e me conte sua dúvida sobre {tema}."
        telas = [(gancho, tema), ("Na prática", passo), ("Confira", exemplo)]
        if m["modelo"] == "pergunta":
            telas = [(tema, gancho), ("Como decidir?", passo + " " + exemplo)]
        telas.append(("Vamos conversar?", convite))
        pecas.append(dict(titulo=f"{tema} • {gancho}", origem="oficina", formato="Carrossel",
                          cta=palavra, legenda=convite, referencias=referencias,
                          direcao=f"Falar com {m['publico']} em tom {m['tom']}.",
                          roteiro="\n".join([gancho, f"{abertura} Hoje, {tema}.", passo, exemplo, convite]),
                          paginas=[dict(titulo=t, texto=x) for t, x in telas],
                          status="rascunho", aprovado_por="", creci_na_peca=False))
    return pecas


def revisar(bio):
    sugestoes = []
    for padrao, acao in [(r"são paulo|sao paulo|\bsp\b", "Indique São Paulo como área de atuação."),
                         ("primeiro|mcmv|minha casa", "Especifique quem você ajuda a comprar."),
                         ("whats|envie|fale|chame", "Inclua uma chamada clara para conversar.")]:
        if not re.search(padrao, bio, re.I):
            sugestoes.append(acao)
    return sugestoes or ["Teste uma palavra de contato e acompanhe a origem no CRM."]
