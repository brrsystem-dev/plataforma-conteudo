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
    for caminho in (FONTES[0] if bold else FONTES[1], FONTES[1]):
        try:
            return ImageFont.truetype(caminho, size)
        except OSError:
            continue
    return ImageFont.load_default()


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
    d.rectangle([0, 0, w, 14], fill=DOURADO_ESCURO)
    d.rectangle([64, 90, 184, 96], fill=DOURADO)
    y = 140
    d.text((64, y), piece.get("format", "").upper(), font=_font(34), fill=DOURADO_ESCURO)
    y += 80
    for linha in _wrap(d, piece["title"], _font(84), w - 128):
        d.text((64, y), linha, font=_font(84), fill=DOURADO)
        y += 100
    y += 30
    corpo = piece.get("visual_text", piece.get("body", ""))
    for trecho in (piece["title"], piece.get("cta", "")):
        corpo = corpo.replace(trecho, "").strip("\n ")
    for linha in _wrap(d, corpo, _font(44, bold=False), w - 128)[:10]:
        d.text((64, y), linha, font=_font(44, bold=False), fill=BRANCO)
        y += 60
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
    tw = d.textlength(FOOTER, font=_font(34))
    d.text(((w - tw) / 2, h - 95), FOOTER, font=_font(34), fill=DOURADO)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()
