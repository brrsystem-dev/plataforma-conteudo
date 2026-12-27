"""Travas anti-alucinação — validação independente do gerador.

Roda sobre a peça pronta (local ou Groq) e bloqueia: identidade da família
divergente, número sem fonte/exemplo, invenção de imóvel/preço/bairro/taxa/
subsídio/aprovação/logo/depoimento e checklist visual incompleto.
Não importa compliance nem editorial: é a segunda opinião.
"""
import re
import unicodedata

import fonte_unica

FAMILIA = tuple(fonte_unica.FONTE_UNICA["familia"]["membros"])

# Atributos que contradizem as fichas oficiais travadas.
CONTRADICOES_FAMILIA = [
    r"carlos[^.]{0,40}\b(de oculos|com oculos|oculos)\b",
    r"sandra[^.]{0,40}\b(cabelo solto|cabelo curto|loira|ruiva)\b",
    r"duda[^.]{0,40}\b(cabelo cacheado|cabelo curto|adolescente|adulta|bebe)\b",
    r"bob[^.]{0,40}\b(coleira (vermelha|preta|verde|rosa)|cachorro grande|porte grande|gato)\b",
]

# Bairros/regiões específicos: só entram se autorizados no perfil/fonte.
BAIRROS = ["moema", "pinheiros", "itaim", "tatuape", "santana", "lapa",
           "jabaquara", "capao redondo", "itaquera", "sao mateus",
           "guaianases", "brasilandia", "freguesia do o", "mooca",
           "vila prudente", "santo amaro", "campo limpo", "butanta",
           "perdizes", "barra funda", "republica", "consolacao",
           "vila mariana", "ipiranga", "aclimacao", "bras",
           "belem", "cangaiba", "ermelino", "sao miguel", "itaim paulista",
           "guarulhos", "osasco", "santo andre", "sao bernardo", "maua",
           "diadema", "taboao", "cotia", "itapevi", "barueri"]

INVENTADO = [
    (r"\br\$\s*\d", "preço/valor em reais"),
    (r"\b\d+\s*(m²|m2|metros quadrados)\b", "metragem de imóvel"),
    (r"\b(residencial|condominio|edificio|empreendimento)\s+[a-z]{3,}",
     "nome de empreendimento"),
    (r"\b(taxa|juros)\s+(de\s+)?\d", "taxa numérica"),
    (r"\bsubsidio\s+(de\s+)?(r\$|\d)", "valor de subsídio"),
    (r"\b(logo|logotipo|brasao)\s+(oficial|do governo|da caixa|do mcmv|do programa)\b",
     "logo oficial"),
    (r"\b(depoimento|cliente (disse|contou|relatou)|historia real d[aeo] cliente)\b",
     "depoimento"),
    (r"“[^”]{10,}”\s*[-—]\s*[a-z]+", "citação atribuída"),
    (r"\b(aprovacao|credito|financiamento)\s+(garantid|certo|assegurad)",
     "aprovação garantida"),
]

NUMERO_FORTE = re.compile(
    r"(r\$\s*\d|\d+\s*%|\b\d{2,}\b|\b(mil|milhao|milhoes|reais|por cento)\b)")


def _norm(text):
    text = unicodedata.normalize("NFD", (text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _texto(p):
    return _norm(" ".join(str(p.get(k, "") or "") for k in
                           ("title", "body", "script", "caption", "visual_text", "cta")))


def _sem_permitidos(t):
    """Remove o que não é número de conteúdo: CRECI, tempos do roteiro, datas."""
    t = t.replace("265764-f", " ")
    t = re.sub(r"\[\d+-\d+s[^\]]*\]", " ", t)
    t = re.sub(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", " ", t)
    return t


def checklist_visual(p):
    """Checklist visual registrado na peça (não é opinião do gerador)."""
    visual = _norm(p.get("visual_text", ""))
    caption = _norm(p.get("caption", ""))
    titulo = p.get("title", "") or ""
    familia = any(re.search(rf"\b{n}\b", _texto(p)) for n in FAMILIA)
    return {
        "fundo_cheio_template": True,  # studio.render: fundo cheio 1080
        "titulo_legivel": 6 <= len(titulo) <= 90,
        "uma_ideia": len(titulo.split()) <= 14,
        "cta_no_visual": bool(p.get("cta")) and p["cta"] in (p.get("visual_text") or ""),
        "creci_na_legenda_e_rodape": all(
            s in caption for s in ("andre fernandes", "corretor de imoveis", "265764-f")),
        "ficticio_identificado": (not familia) or (
            "personagens ficticios" in caption and "personagens ficticios" in visual),
        "sem_placeholder_no_texto": not re.search(
            r"placeholder|lorem|logo/foto oficiais pendentes", visual),
        "formato_valido": (p.get("format") in
                           ("Reels", "Carrossel", "Stories", "Post")),
        "marca_oficial_pendente": not fonte_unica.FONTE_UNICA["marca"]["logo_oficial"],
    }


def validar_peca(p):
    """Retorna dict gate->bool das travas (independente dos 9 gates)."""
    t = _texto(p)
    corpo = _sem_permitidos(t)
    exemplo_ok = ("exemplo ilustrativo" in t and "premissas" in t
                  and "nao e promessa" in t)
    fonte = p.get("fonte_oficial") or ""
    fonte_ok = bool(re.search(r"https?://", fonte)) and bool(
        re.search(r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}", fonte))
    tem_numero = bool(NUMERO_FORTE.search(corpo))

    familia_citada = [n for n in FAMILIA if re.search(rf"\b{n}\b", t)]
    identidade_ok = not any(re.search(pat, t) for pat in CONTRADICOES_FAMILIA)
    if familia_citada:
        identidade_ok = identidade_ok and (
            "personagens ficticios" in _norm(p.get("caption", ""))
            and "personagens ficticios" in _norm(
                (p.get("visual_text") or "") + " " + (p.get("body") or "")))
    if p.get("theme") == "FAMILIA":
        identidade_ok = identidade_ok and len(familia_citada) == len(FAMILIA)

    autorizadas = set(fonte_unica.FONTE_UNICA["regioes_autorizadas"])
    autorizadas.add(_norm(p.get("regiao_autorizada", "")))
    bairro_inventado = any(
        re.search(rf"\b{re.escape(b)}\b", t) and b not in autorizadas
        and not any(b in a for a in autorizadas if a)
        for b in BAIRROS)
    inventados = [nome for pat, nome in INVENTADO if re.search(pat, t)]
    # Valor em exemplo rotulado não é invenção; fora dele, é.
    if exemplo_ok:
        inventados = [i for i in inventados if i != "preço/valor em reais"]

    visual = checklist_visual(p)
    visual_ok = all(v for k, v in visual.items() if k != "marca_oficial_pendente")

    return {
        "T1. Fonte única versionada registrada":
            p.get("fonte_unica_versao") == fonte_unica.VERSAO,
        "T2. Identidade da família travada": identidade_ok,
        "T3. Número só com fonte datada ou exemplo rotulado":
            (not tem_numero) or exemplo_ok or fonte_ok,
        "T4. Sem inventar imóvel/preço/bairro/taxa/subsídio/aprovação/logo/depoimento":
            not inventados and not bairro_inventado,
        "T5. Checklist visual completo": visual_ok,
    }


def detalhes(p):
    """Motivos legíveis do bloqueio, para histórico e correção."""
    t = _texto(p)
    motivos = [nome for pat, nome in INVENTADO if re.search(pat, t)]
    autorizadas = _norm(p.get("regiao_autorizada", ""))
    motivos += [f"bairro não autorizado: {b}" for b in BAIRROS
                if re.search(rf"\b{re.escape(b)}\b", t) and b not in autorizadas]
    motivos += ["contradição com ficha da família"
                for pat in CONTRADICOES_FAMILIA if re.search(pat, t)]
    return motivos
