"""Composição SVG tipográfica. Nenhum ativo fotográfico entra na faixa de assinatura."""
import re
from html import escape

MODELOS = {
    "capa": "Capa forte", "lista": "Lista de verificação", "mito": "Mito e realidade",
    "passos": "Passo a passo", "comparar": "Comparativo", "prova": "Prova documental",
    "bastidores": "Bastidores", "convite": "Convite à ação",
}
PADRAO = dict(fundo="#202722", texto="#F4F4F1", destaque="#E7B746",
              tamanho="60", alinhamento="start", espaco="125", contraste="livre", posicao="left")
OPCOES = dict(tamanho=("48", "60", "72"), alinhamento=("start", "middle", "end"),
              espaco=("110", "125", "140"), contraste=("livre", "alto"), posicao=("left", "right"))


def validar(kit):
    if not isinstance(kit, dict) or kit.keys() - PADRAO.keys():
        raise ValueError("Kit inválido.")
    for k, v in kit.items():
        if not isinstance(v, str) or not (v in OPCOES[k] if k in OPCOES else re.fullmatch("#[0-9a-fA-F]{6}", v)):
            raise ValueError(f"Confira o ajuste de {k}.")
    return {**PADRAO, **kit}


def contraste(hexadecimal):
    canais = [int(hexadecimal[i:i+2], 16)/255 for i in (1, 3, 5)]
    luz = sum(p * (c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4)
              for p, c in zip((.2126, .7152, .0722), canais))
    return "#000000" if luz > .179 else "#FFFFFF"


def linhas(texto, largura):
    for linha in texto.split("\n"):
        while len(linha) > largura:
            corte = linha.rfind(" ", 0, largura) + 1 or largura
            yield linha[:corte]
            linha = linha[corte:]
        yield linha


def blocos(pg, kit):
    """Reduz a fonte em passos fixos antes de recusar excesso. Não trunca."""
    if not isinstance(pg, dict):
        raise ValueError("Página inválida.")
    valores = [pg.get("titulo", ""), pg.get("texto", "")]
    if any(not isinstance(t, str) or len(t) > 400 or
           re.search(r"[\x00-\x08\x0b-\x1f\ud800-\udfff\ufffe\uffff]", t) for t in valores):
        raise ValueError("Confira os caracteres e o limite de 400 por campo.")
    if not any(t.strip() for t in valores):
        raise ValueError("Preencha cada página.")
    for fonte in range(int(kit["tamanho"]), 27, -2):
        y, saida = 300, []
        for i, texto in enumerate(valores):
            if not texto:
                continue
            tamanho = fonte if not i or not valores[0] else max(26, fonte*2//3)
            for linha in linhas(texto, 1300//tamanho):
                saida.append((y, tamanho, linha, i))
                y += tamanho * int(kit["espaco"]) // 100
            y += 45
        if saida[-1][0] <= 1080:
            return saida
    raise ValueError("O texto não cabe. Divida em mais páginas.")


def svg(peca, indice):
    arte = peca["arte"]
    k = validar(arte["kit"])
    modelo = arte["modelo"]
    fundo, cor, acento = k["fundo"], k["texto"], k["destaque"]
    if k["contraste"] == "alto":
        cor = contraste(fundo)
    ancora = k["alinhamento"]
    x = {"start": 100, "middle": 540, "end": 980}[ancora]
    formas = {
        "capa": '<circle cx="970" cy="0" r="190"/><path d="M100 160H580V180H100Z"/>',
        "lista": ''.join(f'<rect x="{100+i*75}" y="107" width="48" height="48" rx="8"/>' for i in range(3)),
        "mito": '<path d="M100 90L180 170M180 90L100 170M240 130L280 170L370 80" fill="none" stroke-width="14"/>',
        "passos": '<path d="M100 180V150H210V115H320V80H430V180Z"/>',
        "comparar": '<path d="M100 90H480V160H100ZM520 90H760V160H520Z"/>',
        "prova": '<rect x="55" y="55" width="970" height="1080" fill="none" stroke-width="4"/><path d="M100 125H420V146H100Z"/>',
        "bastidores": '<path d="M60 210V60H210M870 60H1020V210M60 990V1140H210M870 1140H1020V990" fill="none" stroke-width="10"/>',
        "convite": '<path d="M100 130H460M410 80L460 130L410 180" fill="none" stroke-width="18"/>',
    }
    assinatura = 72 if k["posicao"] == "left" else 588
    pg = peca["paginas"][indice]
    descricao = "\n".join(t for t in (pg.get("titulo", ""), pg.get("texto", "")) if t)
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350">',
              f'<desc xml:space="preserve">{escape(descricao)}</desc>',
              f'<rect width="1080" height="1350" fill="{fundo}"/>',
              f'<g fill="{acento}" stroke="{acento}">{formas[modelo]}</g>',
              f'<g fill="{cor}" text-anchor="{ancora}" font-family="monospace" xml:space="preserve" style="white-space:pre">']
    for y, tam, linha, i in blocos(peca["paginas"][indice], k):
        largura = min(880, max(1, round(len(linha)*tam*.61)))
        partes.append(f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{700 if not i else 400}" '
                      f'textLength="{largura}" lengthAdjust="spacingAndGlyphs">{escape(linha)}</text>')
    partes += ['</g>', f'<rect x="{assinatura}" y="1180" width="420" height="68" rx="34" fill="#17201B"/>',
               f'<text x="{assinatura+24}" y="1225" font-size="30" font-family="sans-serif" fill="white">@Afernandescorretor</text>']
    if peca.get("creci_na_peca") is True:
        partes.append(f'<text x="{assinatura}" y="1290" font-size="26" fill="{cor}">CRECI-SP 265764-F</text>')
    return "".join(partes + ["</svg>"]).encode()
