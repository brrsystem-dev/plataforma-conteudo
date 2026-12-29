"""AF Editorial 3.0. Todas as medidas em pixels da saída 1080 × 1350."""
import base64
import hashlib
import io
import math
import re
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFont

MARCA = "@Afernandescorretor"
FONTES = Path(__file__).parent / "fonts"


class Composicao(NamedTuple):
    foto: tuple
    titulo: tuple
    sub: tuple
    acao: tuple
    assinatura: tuple
    fundo: str
    fonte: str
    alinhar: str
    tamanho: int
    linha: tuple


# Retângulos x, y, largura, altura. A assinatura ocupa uma faixa fora da mídia.
FAMILIAS = {
    "Horizonte": Composicao((0,0,1080,766),(66,820,948,194),(66,1034,948,90),
        (66,1170,474,104),(576,1170,444,104),"#142c29","Sans","left",103,(66,792,144,9)),
    "Alvorada": Composicao((0,546,1080,804),(60,54,960,202),(60,275,960,90),
        (556,394,464,96),(60,394,450,96),"#fff7e8","Serif","center",108,(440,508,200,8)),
    "Coluna": Composicao((507,0,573,1350),(48,246,415,482),(48,766,415,210),
        (48,1030,415,106),(48,1180,415,104),"#172337","Sans","left",88,(48,126,82,70)),
    "Margem": Composicao((0,0,568,1350),(612,520,420,468),(612,1020,420,234),
        (612,230,420,108),(612,62,420,96),"#faf5ea","Serif","right",94,(692,418,340,12)),
    "Janela": Composicao((54,154,972,704),(62,894,956,176),(62,1090,956,90),
        (294,1200,492,98),(318,34,444,84),"#f2ede2","Serif","center",96,(54,66,185,18)),
    "Panorama": Composicao((0,298,1080,748),(60,48,960,211),(60,1082,960,86),
        (558,1190,462,108),(60,1190,446,108),"#191919","Sans","right",110,(60,278,960,8)),
    "Portal": Composicao((66,56,948,780),(54,860,972,190),(54,1068,972,94),
        (556,1190,470,98),(54,1190,446,98),"#392438","Serif","center",106,(426,844,228,6)),
    "Vértice": Composicao((0,0,1080,820),(60,846,960,190),(60,1050,960,92),
        (554,1170,466,106),(60,1170,448,106),"#111e37","Sans","right",102,(877,816,143,12)),
    "Caderno": Composicao((72,460,1008,890),(66,54,948,185),(66,251,948,88),
        (66,350,470,90),(574,350,440,90),"#efebdf","Sans","left",97,(0,460,72,890)),
    "Rodapé": Composicao((0,391,1080,770),(54,44,972,202),(54,268,972,88),
        (54,1194,466,104),(564,1194,462,104),"#152c34","Serif","left",112,(0,1161,1080,10)),
}


def validar(d):
    if not isinstance(d, dict) or set(d) != {"familia","foto","titulo","sub","cta","estilo","cor","zoom","area"}:
        raise ValueError("Preencha todos os ajustes da capa.")
    for k, n in (("familia",30),("foto",100),("titulo",120),("sub",160),("cta",60),("estilo",24),("cor",7)):
        if not isinstance(d[k], str) or len(d[k]) > n or (k != "cta" and not d[k].strip()):
            raise ValueError(f"Confira {k} (até {n} caracteres).")
    if d["familia"] not in FAMILIAS or d["estilo"] not in ("Pílula","Bloco","Contorno","Linha"):
        raise ValueError("Escolha uma família e um estilo existentes.")
    if not re.fullmatch("#[0-9a-fA-F]{6}", d["cor"]):
        raise ValueError("Informe uma cor hexadecimal #RRGGBB.")
    if not isinstance(d["area"], list) or len(d["area"]) != 4 or any(
            type(v) is not int or not 0 <= v <= 100 for v in d["area"]):
        raise ValueError("Marque a área que deve permanecer na foto.")
    x,y,w,h = d["area"]
    if not w or not h or x+w > 100 or y+h > 100:
        raise ValueError("Área protegida fora da foto.")
    if type(d["zoom"]) is not int or not 100 <= d["zoom"] <= 200:
        raise ValueError("Use zoom de 100 a 200%.")
    return d


def luminancia(cor):
    rgb = bytes.fromhex(cor[1:])
    def linear(x):
        x /= 255
        return x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4
    return sum(linear(c)*w for c,w in zip(rgb,(.2126,.7152,.0722)))


def tinta(fundo):
    l = luminancia(fundo)
    return max([("#000000",(l+.05)/.05),("#ffffff",1.05/(l+.05))], key=lambda x:x[1])


def inter(a,b):
    x,y,w,h = a
    u,v,s,t = b
    return max(0,min(x+w,u+s)-max(x,u))*max(0,min(y+h,v+t)-max(y,v))


def recorte(img, caixa, area, zoom):
    x,y,w,h = caixa
    u,v,s,t = area
    iw,ih = img.size
    # Enquadramento centrado no assunto, limitado pela área protegida.
    limite = min(w/(iw*s/100), h/(ih*t/100))
    escala = min(max(w/iw,h/ih),limite)*zoom/100
    if escala > limite+1e-8:
        raise ValueError("Zoom cortaria a área protegida. Reduza o zoom.")
    a,b = max(1,round(iw*escala)),max(1,round(ih*escala))
    def eixo(tam, janela, inicio, largura):
        if tam <= janela:
            return (janela-tam)//2
        return max(janela-tam,min(0,round(janela/2-tam*(inicio+largura/2)/100)))
    dx,dy = eixo(a,w,u,s),eixo(b,h,v,t)
    # Região de origem limitada mesmo com imagens panorâmicas.
    visivel = (x+max(dx,0), y+max(dy,0), min(a,w), min(b,h))
    px,py = max(-dx,0),max(-dy,0)
    vw,vh = visivel[2:]
    foto = img.resize((vw,vh), Image.Resampling.LANCZOS,
                      box=(px*iw/a,py*ih/b,(px+vw)*iw/a,(py+vh)*ih/b))
    protegido = (x+dx+round(a*u/100),y+dy+round(b*v/100),max(1,round(a*s/100)),max(1,round(b*t/100)))
    return foto,visivel,protegido


def compor_texto(draw, valor, caixa, fonte, peso, inicio, minimo, alinhamento, cor, entrelinha):
    x,y,w,h = caixa
    for tamanho in range(inicio,minimo-1,-1):
        f = ImageFont.truetype(str(FONTES/f"Liberation{fonte}-{peso}.ttf"),tamanho)
        linhas = []
        for paragrafo in valor.splitlines():
            atual = ""
            for palavra in paragrafo.split():
                tentativa = (atual+" "+palavra).strip()
                if atual and f.getlength(tentativa) > w-4:
                    linhas.append(atual)
                    atual = palavra
                else:
                    atual = tentativa
            if atual:
                linhas.append(atual)
        if not linhas:
            raise ValueError("Confira se o campo contém texto.")
        salto = math.ceil(tamanho*entrelinha)
        limites = [f.getbbox(l) for l in linhas]
        topo = min(b[1] for b in limites)
        altura = max(b[3]+i*salto for i,b in enumerate(limites))-topo
        if altura > h or max(b[2]-b[0] for b in limites) > w:
            continue
        retangulos = []
        for i,(linha,b) in enumerate(zip(linhas,limites)):
            largura = b[2]-b[0]
            inicio_x = x+round((w-largura)*{"left":0,"center":.5,"right":1}[alinhamento])
            base = y+(h-altura)//2-topo+i*salto
            draw.text((inicio_x-b[0],base),linha,font=f,fill=cor)
            retangulos.append((inicio_x,base+b[1],largura,b[3]-b[1]))
        return tamanho,retangulos
    raise ValueError("Texto não cabe com leitura segura. Encurte ou ajuste as quebras: "+valor[:32])


def zona_segura(f, protegido, com_cta):
    # Candidatos na faixa editorial. Quando não há botão, preferir o centro livre.
    x,y,w,h = f.assinatura
    centro = ((1080-w)//2,y,w,h)
    obstaculos = [f.foto,protegido,f.titulo,f.sub,f.linha]
    if com_cta:
        obstaculos.append(f.acao)
    for zona in ([f.assinatura,centro] if com_cta else [centro,f.assinatura]):
        if all(not inter(zona,ret) for ret in obstaculos):
            return zona
    raise ValueError("Sem área livre para a marca.")


def render(d, foto):
    validar(d)
    nome = d["familia"]
    f = FAMILIAS[nome]
    cor = d["cor"]
    texto, contraste = tinta(f.fundo)
    tela = Image.new("RGB",(1080,1350),f.fundo)
    draw = ImageDraw.Draw(tela)
    origem = foto.size
    foto,visivel,rosto = recorte(foto.convert("RGB"), f.foto,d["area"],d["zoom"])
    mask = Image.new("L",foto.size,255)
    forma = ImageDraw.Draw(mask)
    w,h = foto.size
    if nome == "Portal":
        forma.rectangle((0,0,w,h),fill=0)
        forma.rounded_rectangle((0,0,w,h+w//2),radius=min(w//2,h//2),fill=255)
    if nome == "Vértice":
        forma.polygon([(0,h),(w,h),(w,round(h*.80))],fill=0)
    x,y,r,s = rosto
    a,b = visivel[:2]
    regiao = mask.crop((x-a,y-b,x-a+r,y-b+s))
    if regiao.getextrema()[0] != 255:
        raise ValueError("A moldura cortaria o assunto. Ajuste o enquadramento ou escolha outra família.")
    tela.paste(foto,(a,b),mask)
    def ret(caixa, **kw):
        x,y,w,h = caixa
        draw.rounded_rectangle((x,y,x+w-1,y+h-1),**kw)
    ret(f.linha,fill=cor,radius=0)
    if nome=="Janela":
        ret((841,66,185,18),fill=cor,radius=0)
    if nome=="Vértice":
        draw.line((a,b+h-1,a+w-1,b+round(h*.80)),fill=cor,width=7)
    tamanhos,linhas = {},{}
    def rotulo(k,*args):
        tamanhos[k],linhas[k] = compor_texto(draw,*args)
    rotulo("titulo",d["titulo"],f.titulo,f.fonte,"Bold",f.tamanho,60,f.alinhar,texto,1.02)
    rotulo("sub",d["sub"],f.sub,"Sans","Regular",44,36,f.alinhar,texto,1.15)
    marca = zona_segura(f,rosto,bool(d["cta"]))
    rotulo("marca",MARCA,marca,"Sans","Bold",36,31,"center",texto,1.12)
    cta_contraste = contraste
    if d["cta"]:
        estilo = d["estilo"]
        caixa = f.acao
        fundo = f.fundo
        if estilo in ("Pílula","Bloco"):
            fundo = cor
            ret(caixa,fill=cor,radius=caixa[3]//2 if estilo=="Pílula" else 0)
        elif estilo=="Contorno":
            ret(caixa,outline=cor,width=6,radius=12)
        else:
            x,y,w,h = caixa
            ret((x,y+h-9,w,9),fill=cor,radius=0)
        tinta_cta,cta_contraste = tinta(fundo)
        x,y,w,h = caixa
        rotulo("cta",d["cta"],(x+24,y+11,w-48,h-22),"Sans","Bold",42,36,"center",tinta_cta,1.08)
    todas = [r for grupo in linhas.values() for r in grupo]
    ocupacao = mask.histogram()[255]/(1080*1350)
    margem = min(min(x,y,1080-x-w,1350-y-h) for x,y,w,h in todas)
    livre = not any(inter(a,b) for a,b in combinations(todas,2))
    livre = livre and not any(inter(f.foto,r) for r in todas)
    if d["cta"]:
        livre = livre and all(not inter(f.acao,r) for k in ("titulo","sub","marca") for r in linhas[k])
    if not livre or margem < 36 or inter(marca,f.foto) or (d["cta"] and inter(marca,f.acao)) or inter(marca,f.titulo):
        raise ValueError("Colisão ou margem insegura. Ajuste a composição.")
    # Provas no raster final, além das caixas calculadas.
    def pixel(x,y):
        return "#%02x%02x%02x" % tela.getpixel((x,y))
    lx,ly,lw,lh = f.linha
    destaque = pixel(lx+lw//2, ly+lh//2) == cor.lower()
    if d["cta"]:
        x,y,w,h = f.acao
        amostra = {"Linha": (x+w//2,y+h-5), "Contorno": (x+2,y+h//2)}.get(d["estilo"],(x+10,y+h//2))
        destaque = destaque and pixel(*amostra) == cor.lower()
    if not destaque:
        raise ValueError("Destaque não preservado no arquivo.")
    for k,grupo in linhas.items():
        for x,y,w,h in grupo:
            extremos = tela.crop((x,y,x+w,y+h)).convert("L").getextrema()
            if extremos[1]-extremos[0] < 64:
                raise ValueError("Texto sem contraste mensurável. Revise o conteúdo.")
    amostragem = min(1,origem[0]/visivel[2],origem[1]/visivel[3])
    notas = {
        "foto":round(15*min(1,ocupacao/.60)+5*amostragem,1),
        "tipo":round(15*min(1,tamanhos["titulo"]/(2*tamanhos["sub"])),1),
        "respiro":round(10*min(1,margem/60),1),
        "contraste":round(15*min(1,min(contraste,cta_contraste)/7),1),
        "marca":15 if not inter(marca,visivel) else 0,
        "cta_cor":10 if destaque and bool(d["cta"]) == ("cta" in linhas) else 0,
        "mobile":round(10*min(1,min(tamanhos.values())/39),1),
        "colisoes":5 if livre else 0,
    }
    rel = dict(familia=nome, nota=round(sum(notas.values()),1), notas=notas, contraste=round(contraste,2),
               contraste_cta=round(cta_contraste,2), ocupacao=round(ocupacao,4), amostragem=round(amostragem,4), margem=margem,
               tamanhos=tamanhos, linhas=linhas, foto=visivel, protegido=rosto, marca=marca,
               botao=f.acao if d["cta"] else None, cor=cor, cta=d["cta"])
    return tela,rel


def png(imagem):
    buf = io.BytesIO()
    imagem.save(buf,"PNG")
    return buf.getvalue()


def verificar(peca, banco):
    d = peca["arte"]["af3"]
    foto = obter(banco,d["foto"],peca["arte"]["sha256"])
    tela,_ = render(d,foto)
    if hashlib.sha256(tela.tobytes()).hexdigest() != peca["arte"]["pixels"]:
        raise ValueError("A composição mudou. Confira a prévia e salve nova versão.")
    return tela


def svg(peca, banco):
    d = peca["arte"]["af3"]
    dados = base64.b64encode(png(verificar(peca,banco))).decode()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" data-familia="{d["familia"]}">'
            f'<image width="1080" height="1350" href="data:image/png;base64,{dados}"/></svg>').encode()


def obter(banco, foto, sha):
    item = banco.obter_ativo(foto)
    if not item or not item[0].get("direitos_confirmados") or hashlib.sha256(item[1]).hexdigest()!=sha:
        raise ValueError("Foto alterada ou sem autorização. Revise e gere nova capa.")
    return Image.open(io.BytesIO(item[1]))
