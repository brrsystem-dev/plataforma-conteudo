"""Estúdio visual preto e dourado: PNG 1080x1350 e 1080x1920 por peça."""
import io
import textwrap

from PIL import Image, ImageDraw, ImageFont

PRETO = (0, 0, 0)
DOURADO = (231, 212, 158)
DOURADO_ESCURO = (201, 162, 39)
BRANCO = (245, 242, 235)
CINZA = (170, 165, 150)
FOOTER = "André Fernandes | Corretor de Imóveis | CRECI 265764-F"
FONTES = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def _font(size, bold=True):
    return ImageFont.truetype(FONTES[0] if bold else FONTES[1], size)


def _wrap(draw, text, font, max_w):
    linhas = []
    for paragrafo in text.split("\n"):
        palavras, atual = paragrafo.split(), ""
        for palavra in palavras:
            teste = f"{atual} {palavra}".strip()
            if draw.textlength(teste, font=font) <= max_w:
                atual = teste
            else:
                if atual:
                    linhas.append(atual)
                atual = palavra
        linhas.append(atual)
    return linhas


def render(piece, formato="1080x1350", tem_marca=False):
    w, h = (1080, 1920) if formato == "1080x1920" else (1080, 1350)
    img = Image.new("RGB", (w, h), PRETO)
    d = ImageDraw.Draw(img)
    # Fundo "foto cheia" simulado por gradiente + silhuetas de prédios (sem foto falsa):
    # quando houver foto oficial, ela substitui esta camada no mesmo enquadramento.
    for yy in range(h):
        t = yy / max(h - 1, 1)
        d.line([(0, yy), (w, yy)], fill=(int(18 + 42*t), int(16 + 30*t), int(10 + 12*t)))
    for x, bw, bh in [(0,180,520),(150,140,760),(880,200,640),(730,120,430)]:
        d.rectangle([x, h-bh, x+bw, h], fill=(8,8,8))
        for wy in range(h-bh+40, h-60, 72):
            for wx in range(x+22, x+bw-24, 44):
                d.rectangle([wx, wy, wx+18, wy+26], fill=(120,96,38))
    d.rectangle([0, 0, w, int(h*0.62)], fill=None)
    d.rectangle([0, 0, w, 14], fill=DOURADO_ESCURO)
    d.rectangle([64, 90, 184, 96], fill=DOURADO)
    y = 140
    d.text((64, y), piece.get("format", "").upper(), font=_font(34), fill=DOURADO_ESCURO)
    y += 80
    titulo = piece["title"].upper()
    tamanho = 104
    while tamanho > 56 and len(_wrap(d, titulo, _font(tamanho), w - 128)) > 4:
        tamanho -= 8
    linhas_titulo = _wrap(d, titulo, _font(tamanho), w - 128)
    for li, linha in enumerate(linhas_titulo):
        # Palavra dourada: última linha em dourado forte, demais em branco.
        cor = DOURADO_ESCURO if li == len(linhas_titulo) - 1 else BRANCO
        d.text((64, y), linha, font=_font(tamanho), fill=cor, stroke_width=2, stroke_fill=PRETO)
        y += int(tamanho * 1.12)
    y += 30
    corpo = piece.get("visual_text", piece.get("body", ""))
    # Remove título e CTA repetidos do corpo visual
    for trecho in (piece["title"], piece.get("cta", "")):
        corpo = corpo.replace(trecho, "").strip("\n ")
    for linha in _wrap(d, corpo, _font(44, bold=False), w - 128)[:10]:
        d.text((64, y), linha, font=_font(44, bold=False), fill=BRANCO)
        y += 60
    # CTA
    cta_y = h - 340
    d.rounded_rectangle([64, cta_y, w - 64, cta_y + 150], radius=28, fill=DOURADO)
    cta = piece.get("cta", "")
    linhas = _wrap(d, cta, _font(40), w - 220)
    ty = cta_y + (150 - len(linhas) * 50) // 2
    for linha in linhas:
        tw = d.textlength(linha, font=_font(40))
        d.text(((w - tw) / 2, ty), linha, font=_font(40), fill=PRETO)
        ty += 50
    if not tem_marca:
        d.text((64, h - 165), "LOGO/FOTO OFICIAIS PENDENTES", font=_font(28), fill=CINZA)
    d.rectangle([64, h - 120, w - 64, h - 118], fill=DOURADO_ESCURO)
    tamanho_footer = 34
    while tamanho_footer > 20 and d.textlength(FOOTER, font=_font(tamanho_footer)) > w - 128:
        tamanho_footer -= 2
    tw = d.textlength(FOOTER, font=_font(tamanho_footer))
    d.text(((w - tw) / 2, h - 95), FOOTER, font=_font(tamanho_footer), fill=DOURADO)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()
