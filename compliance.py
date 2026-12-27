"""Compliance MCMV/CRECI — 9 gates nomeados, travando aprovação/publicação.

Corrige o furo da base anterior: promessa indireta ("Seu financiamento já
está certo.") passava na triagem por padrões simples. Aqui a triagem cobre
promessa direta e indireta, certeza de resultado, números sem fonte oficial
vigente e exemplo sem rótulo/premissas.
"""
import re
import unicodedata

import travas

IDENTIFICACAO = "André Fernandes | Corretor de Imóveis | CRECI 265764-F"
FAMILIA = ("carlos", "sandra", "duda", "bob")

# Promessa de resultado: direta e indireta.
PROMESSA_RESULTADO = [
    r"\baprovad[oa]s?\b", r"\baprovacao garantida\b", r"\bgarant\w*\b",
    r"\bja esta certo\b", r"\besta certo\b", r"\bcerto que\b",
    r"\bcom certeza\b", r"\bcerteza de\b", r"\bsem analise\b",
    r"\bcredito certo\b", r"\bfinanciamento certo\b",
    r"\bvoce consegue\b.*\bfinanciamento\b", r"\bsai do aluguel garantido\b",
    r"\bchave na mao garantida\b", r"\bnao tem erro\b", r"\bpode confiar que sai\b",
    r"\bvalor liberado garantido\b", r"\bliberacao garantida\b", r"\bcredito facil\b",
    r"\bja esta liberado\b", r"\bliberado para voce\b",
    r"\bentrada zero\b", r"\bsem entrada\b", r"\bsem burocracia\b", r"\bvai sair\b", r"\bsai sim\b", r"\bconsegue sim\b", r"\baprovacao certa\b", r"\bcredito garantido\b", r"\bnao precisa de analise\b", r"\bsem comprovacao\b", r"\bqualquer renda\b", r"\btodo mundo consegue\b",
]
PROMESSA_TAXA = [r"\btaxa (de|baixa|especial|garantida)\b", r"\bjuros baixos\b",
                 r"\bmenor taxa\b", r"\btaxa travada\b"]
PROMESSA_SUBSIDIO = [r"\bsubsidio garantido\b", r"\bganhe o subsidio\b",
                     r"\bdesconto garantido\b", r"\bbeneficio garantido\b"]
VIRAL = [r"\bviral\w*\b", r"\bmilhoes de visualiz\w*\b", r"\bbombar\b"]
NUMERO = r"(\d|%|r\$|\b(dois|duas|tres|mil|milhao|reais|por cento)\b)"
CTA_CONCORRENTE = r"\b(clique|compartilhe|comente|curta o|curta a|curte|salve|siga|ligue|chame no direct|manda direct|link na bio)\b"


def _norm(text):
    text = unicodedata.normalize("NFD", (text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _any(patterns, text):
    return any(re.search(p, text) for p in patterns)


def avaliar_texto(texto, *, exige_identificacao=False, palavra_chave=None):
    """Avalia um texto isolado. Retorna dict gate -> bool."""
    t = _norm(texto)
    gates = {
        "Sem promessa de aprovação ou resultado": not _any(PROMESSA_RESULTADO, t),
        "Sem promessa de taxa": not _any(PROMESSA_TAXA, t),
        "Sem promessa de subsídio": not _any(PROMESSA_SUBSIDIO, t),
        "Sem promessa de viralização": not _any(VIRAL, t),
    }
    if exige_identificacao:
        gates["Identificação profissional completa"] = (
            "andre fernandes" in t and "corretor de imoveis" in t and "265764-f" in t)
    if palavra_chave:
        gates["CTA único de WhatsApp"] = (
            t.count(_norm(palavra_chave)) >= 1 and "whatsapp" in t
            and not re.search(CTA_CONCORRENTE, t))
    return gates


def avaliar_peca(p):
    """Os 9 gates oficiais sobre uma peça completa."""
    campos = {k: p.get(k, "") or "" for k in
              ("title", "body", "script", "caption", "visual_text", "cta")}
    bruto = " ".join(campos.values())
    t = _norm(bruto)
    keyword = p.get("keyword", "")
    cta_esperado = p.get("cta", "")

    visual_sem_cta = campos["visual_text"].replace(campos["cta"], "")
    tem_numero = bool(re.search(NUMERO, _norm(
        campos["title"] + " " + campos["body"] + " " + visual_sem_cta)))
    exemplo_ok = ("exemplo ilustrativo" in t and "premissas" in t
                  and "nao e promessa" in t)
    fonte_ok = "fonte oficial" in t and bool(p.get("fonte_oficial"))

    familia_citada = any(re.search(rf"\b{n}\b", t) for n in FAMILIA)
    familia_ok = (not familia_citada) or (
        "personagens ficticios" in _norm(campos["caption"])
        and "personagens ficticios" in _norm(campos["visual_text"] + campos["body"]))

    cta_ok = bool(keyword) and bool(cta_esperado) and all(
        cta_esperado in campos[c] for c in ("caption", "script", "visual_text")
    ) and not re.search(CTA_CONCORRENTE, t) and t.count("whatsapp") >= 1

    gates = {
        "1. Sem promessa de aprovação ou resultado": not _any(PROMESSA_RESULTADO, t),
        "2. Sem promessa de taxa": not _any(PROMESSA_TAXA, t),
        "3. Sem promessa de subsídio ou valor liberado": not _any(PROMESSA_SUBSIDIO, t),
        "4. Sem promessa de viralização": not _any(VIRAL, t),
        "5. Número só com fonte oficial vigente ou exemplo rotulado":
            (not tem_numero) or exemplo_ok or fonte_ok,
        "6. Exemplo ilustrativo com premissas e ressalva":
            ("exemplo" not in t) or exemplo_ok,
        "7. Identificação profissional completa na legenda":
            all(s in _norm(campos["caption"]) for s in
                ("andre fernandes", "corretor de imoveis", "265764-f")),
        "8. Personagens fictícios identificados": familia_ok,
        "9. CTA único de WhatsApp, idêntico em arte, legenda e roteiro": cta_ok,
    }
    gates.update(travas.validar_peca(p))  # segunda opinião anti-alucinação
    return gates


def aprovavel(p):
    gates = avaliar_peca(p)
    faltando = [k for k, v in gates.items() if not v]
    return (not faltando), faltando, gates
