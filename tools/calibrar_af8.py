"""Gera matriz 4 × 3 com o motor de produção. Sem rede."""
import base64
import io
import json
import sys
from itertools import combinations
from pathlib import Path

from PIL import Image

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import af_editorial as af

AMOSTRAS = json.loads((BASE/"tests/fixtures/af8-sinteticas.json").read_text())
TEMAS = [
    ("Primeiro imóvel","Meu primeiro apê","O que conferir antes de visitar","Ver o roteiro"),
    ("Mobilidade","Bairro e rotina","Faça o trajeto em horário de pico","Comparar rotas"),
    ("Planta","Cabe na sala?","Leve as medidas dos seus móveis","Conferir planta"),
    ("Orçamento","Além da parcela","Inclua o condomínio na conta","Rever a conta"),
]
MATRIZ = [
    ("Horizonte","Portal","Panorama"), ("Coluna","Janela","Vértice"),
    ("Caderno","Margem","Rodapé"), ("Alvorada","Janela","Horizonte")
]
CORES = ["#ffa777","#e76944","#8cded5","#f5c355","#324f45","#ffd07a",
         "#226454","#a13721","#94d7a9","#175b62","#f6cd9d","#673955"]


def casos():
    for i,grupo in enumerate(MATRIZ):
        for j,familia in enumerate(grupo):
            n = i*3+((0,2,1)[j] if i==3 else j)
            tema,titulo,sub,cta = TEMAS[i]
            amostra = AMOSTRAS[i]
            d = dict(familia=familia,foto=f"sintetica-{i}",titulo=titulo,sub=sub,cta=cta,
                     estilo=["Pílula","Bloco","Contorno","Linha"][n%4],cor=CORES[n],
                     zoom=105 if n in (0,4,7,10) else 100,area=amostra["area"])
            yield tema,("A","B","C")[j],d,base64.b64decode(amostra["webp"])


def diversidade(relatorios):
    # Distância geométrica sem usar nomes, texto, fonte ou cor.
    def centro(rs):
        return (sum(x+w/2 for x,y,w,h in rs)/len(rs),sum(y+h/2 for x,y,w,h in rs)/len(rs))
    def distinto(a,b):
        from math import dist
        f,g = a["foto"],b["foto"]
        comum = af.inter(f,g)
        iou = comum/(f[2]*f[3]+g[2]*g[3]-comum)
        mudancas = [iou < .75]
        for k in ("titulo","sub","marca","cta"):
            mudancas.append(dist(centro(a["linhas"][k]),centro(b["linhas"][k])) >= 120)
        return sum(mudancas) >= 2
    pares = list(combinations(relatorios,2))
    return round(100*sum(distinto(a,b) for a,b in pares)/len(pares),1)


def calibrar(destino):
    destino.mkdir(exist_ok=True,parents=True)
    capas,notas = [],[]
    for tema,direcao,d,bruto in casos():
        tela,rel = af.render(d,Image.open(io.BytesIO(bruto)))
        print(tema,direcao,d["familia"],rel["nota"],rel["tamanhos"],rel["ocupacao"])
        notas.append(dict(tema=tema,direcao=direcao,config=d,**rel))
        capas.append(tela)
    media = round(sum(r["nota"] for r in notas)/len(notas),1)
    variedade = diversidade(notas)
    print("Média",media,"Diversidade",variedade)
    (destino/"qa-af8.json").write_text(json.dumps(dict(media=media,diversidade=variedade,capas=notas),
                                                 ensure_ascii=False,indent=2)+"\n")
    capas[0].save(destino/"capas-af8.pdf",save_all=True,append_images=capas[1:],quality=94,resolution=144)
    grade = Image.new("RGB",(1020,1680),"#d9d9d9")
    for i,tela in enumerate(capas):
        grade.paste(tela.resize((320,400),Image.Resampling.LANCZOS),(10+i%3*340,10+i//3*420))
    grade.save(destino/"matriz-af8.pdf",resolution=100,quality=95)


if __name__ == "__main__":
    calibrar(Path(sys.argv[1]) if len(sys.argv)>1 else BASE/"evidencias")
