#!/usr/bin/env python3
"""Gera evidências visuais preto/dourado da plataforma do André (PIL + ffmpeg).
Sem promessas de aprovação/taxa/subsídio/valor/viralização. Sem valores monetários.
Logo/foto oficiais ausentes -> selo discreto, nenhum logo inventado.
"""
import json, subprocess, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = Path.home() / "workspace/side-chats/48136d4c-3379-4e14-b8b9-034aa7c2cade/.home/workspace/plataforma-final"
EV = BASE / "evidencias"
FAMILY_SRC = Path.home() / "workspace/familia-carlos-sandra-duda/media-generation-regenerar-com-uma-identidade-s-0-3f39a7df-2f6f-4dd9-933f-54f1358c11e8.webp"

BLACK=(0,0,0); GOLD=(231,212,158); GOLD2=(201,162,39); WHITE=(245,242,235)
MUTED=(205,200,188); DARK=(18,16,10); PANEL=(22,20,14)
FOOTER="André Fernandes | Corretor de Imóveis | CRECI 265764-F"
SELO="LOGO/FOTO OFICIAIS PENDENTES"
FD="/usr/share/fonts/truetype/noto/"
def font(name,size): return ImageFont.truetype(FD+name,size)
def serif(s): return font("NotoSerif-Bold.ttf",s)
def bold(s): return font("NotoSans-Bold.ttf",s)
def reg(s): return font("NotoSans-Regular.ttf",s)

def wrap(draw,text,f,maxw):
    words=text.split(); lines=[]; cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if draw.textlength(t,font=f)<=maxw or not cur: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines

def draw_lines(draw,lines,x,y,f,fill,leading,align="left",maxw=None):
    for ln in lines:
        xx=x
        if align=="center" and maxw: xx=x+(maxw-draw.textlength(ln,font=f))/2
        draw.text((xx,y),ln,font=f,fill=fill)
        y+=leading
    return y

def bg(w,h):
    img=Image.new("RGB",(w,h),BLACK)
    glow=Image.new("RGB",(w,h),(0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse([w*0.45,-h*0.28,w*1.35,h*0.30],fill=(52,42,14))
    gd.ellipse([-w*0.55,h*0.72,w*0.35,h*1.25],fill=(34,27,9))
    glow=glow.filter(ImageFilter.GaussianBlur(140))
    img=Image.blend(img,glow,0.85)
    d=ImageDraw.Draw(img,"RGBA")
    # moldura dourada fina + cantos
    d.rounded_rectangle([34,34,w-34,h-34],radius=28,outline=(201,162,39,170),width=2)
    for cx,cy,dx,dy in [(34,34,1,1),(w-34,34,-1,1),(34,h-34,1,-1),(w-34,h-34,-1,-1)]:
        d.line([cx,cy+dy*74,cx,cy,cx+dx*74,cy],fill=GOLD2,width=6)
    # selo discreto (topo, centralizado sob a moldura)
    f=bold(21); tw=d.textlength(SELO,font=f)
    x=(w-tw)/2
    d.rounded_rectangle([x-20,58,x+tw+20,102],radius=22,outline=(201,162,39,150),width=1,fill=(0,0,0,140))
    d.text((x,68),SELO,font=f,fill=(190,170,110))
    return img

def footer(d,w,h):
    f=bold(31); tw=d.textlength(FOOTER,font=f)
    assert tw<w-120, tw
    d.line([90,h-118,w-90,h-118],fill=(201,162,39,160),width=2)
    d.text(((w-tw)/2,h-96),FOOTER,font=f,fill=GOLD)

def cta_text(kw): return f"Chama no WhatsApp e manda: {kw}"

def draw_cta(d,w,y,kw):
    t=cta_text(kw); f=bold(37)
    while d.textlength(t,font=f)>w-220 and f.size>26: f=bold(f.size-2)
    tw=d.textlength(t,font=f); x=(w-tw)/2
    d.rounded_rectangle([x-42,y,x+tw+42,y+88],radius=44,fill=GOLD2)
    d.text((x,y+22),t,font=f,fill=(0,0,0))
    return y+88

def kicker(d,w,y,text):
    f=bold(30); t=text.upper(); tw=d.textlength(t,font=f); x=(w-tw)/2
    d.line([x-64,y+18,x-18,y+18],fill=GOLD2,width=3)
    d.line([x+tw+18,y+18,x+tw+64,y+18],fill=GOLD2,width=3)
    d.text((x,y),t,font=f,fill=GOLD2)
    return y+62

def title_block(d,w,y,text,maxw=880,maxsize=92,minsize=54,align="center"):
    size=maxsize
    while size>minsize:
        f=serif(size); lines=wrap(d,text,f,maxw)
        if len(lines)<=4: break
        size-=6
    f=serif(size); lines=wrap(d,text,f,maxw); lead=int(size*1.14)
    x=(w-maxw)/2 if align=="center" else 100
    return draw_lines(d,lines,x,y,f,WHITE,lead,align,maxw)

def body_block(d,w,y,text,maxw=820,size=40,align="center",fill=MUTED):
    f=reg(size); lines=wrap(d,text,f,maxw); lead=int(size*1.32)
    x=(w-maxw)/2 if align=="center" else 100
    return draw_lines(d,lines,x,y,f,fill,lead,align,maxw)

def bullets(d,w,y,items,maxw=820,size=39):
    x=(w-maxw)/2
    for it in items:
        f=reg(size); lines=wrap(d,it,f,maxw-74)
        cy=y+10
        d.ellipse([x,cy,x+34,cy+34],outline=GOLD2,width=3)
        d.line([x+8,cy+18,x+15,cy+25,x+27,cy+9],fill=GOLD,width=4)
        y=draw_lines(d,lines,x+74,y,f,MUTED,int(size*1.28))
        y+=42
    return y

def dots(d,w,y,idx,total):
    r=9; gap=34; totalw=(total-1)*gap; x=w/2-totalw/2
    for i in range(total):
        fill=GOLD2 if i==idx else (90,80,55)
        d.ellipse([x+i*gap-r,y-r,x+i*gap+r,y+r],fill=fill)
    f=bold(26); t=f"{idx+1}/{total}"
    d.text((w-150,y-16),t,font=f,fill=(170,155,105))

def card(path,kick,title,body=None,items=None,kw=None,idx=None,total=None,note=None,w=1080,h=1350):
    img=bg(w,h); d=ImageDraw.Draw(img,"RGBA")
    tall = h>1500
    for r in (150,205,260):
        d.ellipse([w/2-r,h-560-r,w/2+r,h-560+r],outline=(201,162,39,42),width=2)
    y=400 if tall else 228
    y=kicker(d,w,y,kick); y+=26
    y=title_block(d,w,y,title,maxsize=96 if tall else 88)
    d.line([w/2-70,y+26,w/2+70,y+26],fill=GOLD2,width=5); y+=78
    if body: y=body_block(d,w,y,body,size=44 if tall else 41); y+=34
    if items: y=bullets(d,w,y,items,size=42 if tall else 39)
    if note:
        y+=6; f=reg(30); lines=wrap(d,note,f,800)
        boxh=len(lines)*42+44
        d.rounded_rectangle([140,y,w-140,y+boxh],radius=24,outline=(201,162,39,150),width=2,fill=(20,17,9,200))
        draw_lines(d,lines,140,y+22,f,GOLD,42,"center",800); y+=boxh+20
    if kw:
        cy=h-300 if tall else h-268
        draw_cta(d,w,cy,kw)
        sub="Um único próximo passo, sem compromisso de contratação."
        f=reg(28); d.text(((w-d.textlength(sub,font=f))/2,cy+106),sub,font=f,fill=(175,168,150))
    if idx is not None: dots(d,w,(h-330 if tall else h-322) if kw else h-168,idx,total)
    footer(d,w,h)
    path.parent.mkdir(parents=True,exist_ok=True); img.save(path)
    return path

# ---------- conteúdo ----------
C1=[
 ("Sair do aluguel","Sair do aluguel começa com um plano","Não é sorte nem atalho: é organizar os primeiros passos, um de cada vez.",None),
 ("Passo 1","Organize sua renda",None,["Liste o que entra todo mês","Some gastos fixos e dívidas","Veja quanto sobra de verdade"]),
 ("Passo 2","Conheça o seu momento",None,["Separe seus documentos pessoais","Entenda como está seu nome e histórico","Tire dúvidas antes de escolher o imóvel"]),
 ("Passo 3","Defina uma meta para a entrada",None,["Guarde com constância, mesmo que pouco","Acompanhe sua evolução mês a mês","Evite novas dívidas no caminho"]),
 ("Próximo passo","Dê o primeiro passo com orientação","Eu te ajudo a montar esse plano e entender as etapas, com transparência em cada fase.",None),
]
C2=[
 ("FGTS na entrada","FGTS pode ajudar na entrada?","Entenda o que conferir antes de contar com esse recurso.",None),
 ("Confira","Veja o seu saldo do FGTS",None,["Consulte pelo aplicativo oficial do FGTS","Confira os extratos das contas","Anote dúvidas para a conversa"]),
 ("Regras","Verifique as regras vigentes",None,["Tempo de trabalho e uso anterior contam","O imóvel precisa se enquadrar nas regras","As condições são definidas pelas normas e pela instituição financeira"]),
 ("Documentos","Junte a documentação",None,["Documento de identidade e CPF","Comprovantes de residência e de renda","Documentos do trabalho, quando pedidos"]),
 ("Seu caso","Analise o seu caso, sem achismo","Saldo e condições variam por pessoa. A análise é feita caso a caso, pelas regras vigentes.",None),
]

def make_carousel(folder,data,kw):
    paths=[]
    for i,(kick,title,body,items) in enumerate(data):
        note=None
        if folder=="carrossel-2" and i==4:
            note="Sem valores nesta peça: nenhum saldo ou condição é prometido aqui."
        paths.append(card(EV/folder/f"card-{i+1}.png",kick,title,body,items,
                          kw=kw if i==len(data)-1 else None,idx=i,total=len(data),note=note))
    return paths

def make_stories(folder,data,kw):
    paths=[]
    for i,(kick,title,body,items) in enumerate(data):
        paths.append(card(EV/folder/f"tela-{i+1}.png",kick,title,body,items,
                          kw=kw if i==len(data)-1 else None,idx=i,total=len(data),w=1080,h=1920))
    return paths

def autoridade():
    w,h=1080,1350; img=bg(w,h); d=ImageDraw.Draw(img,"RGBA")
    y=kicker(d,w,158,"Quem te acompanha"); y+=18
    # quadro de foto pendente (sem foto inventada)
    d.rounded_rectangle([405,y,675,y+250],radius=28,outline=(201,162,39,200),width=3)
    for yy in range(y+14,y+240,26):  # hachura discreta
        d.line([419,yy,661,yy-40],fill=(60,50,22,90),width=2)
    t1="FOTO OFICIAL"; t2="PENDENTE"
    for j,t in enumerate([t1,t2]):
        f=bold(34); d.text(((w-d.textlength(t,font=f))/2,y+88+j*48),t,font=f,fill=GOLD)
    y+=292
    y=title_block(d,w,y,"Orientação clara, sem promessa vazia",maxsize=66)
    y+=24
    y=bullets(d,w,y,["Escuta do seu momento antes de indicar imóvel",
                     "Explicação das etapas, documentos e prazos",
                     "Transparência: análise e condições dependem das regras vigentes"],size=35)
    draw_cta(d,w,h-268,"CONFIANÇA"); footer(d,w,h)
    p=EV/"autoridade.png"; img.save(p); return p

def familia():
    w,h=1080,1350; img=bg(w,h)
    photo=Image.open(FAMILY_SRC).convert("RGB")
    # cover-crop para 952x620
    tw,th=952,585; scale=max(tw/photo.width,th/photo.height)
    photo=photo.resize((int(photo.width*scale+1),int(photo.height*scale+1)),Image.LANCZOS)
    x=(photo.width-tw)//2; y0=int((photo.height-th)*0.18)
    photo=photo.crop((x,y0,x+tw,y0+th))
    mask=Image.new("L",(tw,th),0); ImageDraw.Draw(mask).rounded_rectangle([0,0,tw,th],radius=28,fill=255)
    img.paste(photo,(64,130),mask)
    d=ImageDraw.Draw(img,"RGBA")
    d.rounded_rectangle([64,130,64+tw,130+th],radius=28,outline=GOLD2,width=3)
    # aviso personagens fictícios (sobre a foto, legível)
    aviso="Personagens fictícios: Carlos, Sandra, Duda e Bob"
    f=bold(33); tw2=d.textlength(aviso,font=f)
    d.rounded_rectangle([(w-tw2)/2-30,130+th+16,(w+tw2)/2+30,130+th+82],radius=33,fill=(0,0,0,215),outline=GOLD2,width=2)
    d.text(((w-tw2)/2,130+th+32),aviso,font=f,fill=GOLD)
    y=130+th+112
    y=title_block(d,w,y,"Uma família, um novo começo",maxsize=54)
    y+=12
    body_block(d,w,y,"História ilustrativa de quem se organizou para sair do aluguel, passo a passo.",size=34)
    draw_cta(d,w,h-268,"FAMÍLIA"); footer(d,w,h)
    p=EV/"familia.png"; img.save(p); return p

# ---------- vídeo ----------
SCENES=[
 (0,2,"Sair do aluguel","começa com um plano",None),
 (2,4,"Passo 1","Organize sua renda","Entradas, gastos fixos e dívidas na ponta do lápis."),
 (4,6,"Passo 2","Conheça o seu momento","Documentos separados e dúvidas esclarecidas."),
 (6,8,"Passo 3","Defina uma meta para a entrada","Constância mês a mês, sem novas dívidas."),
 (8,10,"Transparência","Sem promessa vazia","Cada caso passa por análise, pelas regras vigentes."),
 (10,12,"Próximo passo","Vamos montar seu plano?",None),
]
def video_frames():
    folder=EV/"video"/"frames"; folder.mkdir(parents=True,exist_ok=True); paths=[]
    for i,(a,b,kick,title,body) in enumerate(SCENES):
        p=folder/f"cena-{i+1}.png"
        card(p,kick,title,body,None,kw="PASSO" if i==len(SCENES)-1 else None,w=1080,h=1920)
        # barra de progresso
        img=Image.open(p); d=ImageDraw.Draw(img,"RGBA")
        d.rounded_rectangle([90,150,990,162],radius=6,fill=(70,60,35))
        d.rounded_rectangle([90,150,90+900*(i+1)/len(SCENES),162],radius=6,fill=GOLD2)
        img.save(p); paths.append(p)
    return paths

def make_video(frames):
    out=EV/"video"/"reels-exemplo.mp4"; lst=EV/"video"/"frames"/"lista.txt"
    lines=[]
    for p in frames: lines += [f"file '{p.name}'","duration 2"]
    lines.append(f"file '{frames[-1].name}'")
    lst.write_text("\n".join(lines)+"\n",encoding="utf-8")
    cmd=["ffmpeg","-y","-f","concat","-safe","0","-i",str(lst),
         "-f","lavfi","-i","anullsrc=channel_layout=stereo:sample_rate=44100",
         "-vf","fps=30,format=yuv420p","-c:v","libx264","-preset","medium","-crf","20",
         "-c:a","aac","-b:a","128k","-t","12","-movflags","+faststart",str(out)]
    subprocess.run(cmd,check=True,capture_output=True,text=True)
    return out

def srt_ts(s): return f"00:00:{s:02d},000"
def write_video_docs():
    v=EV/"video"; v.mkdir(parents=True,exist_ok=True)
    subs=[(0,2,"Sair do aluguel começa com um plano."),
          (2,4,"Passo 1: organize sua renda."),
          (4,6,"Passo 2: conheça o seu momento e separe os documentos."),
          (6,8,"Passo 3: defina uma meta para a entrada."),
          (8,10,"Sem promessa vazia: cada caso passa por análise."),
          (10,12,f"{cta_text('PASSO')}")]
    (v/"legendas.srt").write_text("\n\n".join(
        f"{i+1}\n{srt_ts(a)} --> {srt_ts(b)}\n{t}" for i,(a,b,t) in enumerate(subs))+"\n",encoding="utf-8")
    (v/"teleprompter.txt").write_text(
"""TELEPROMPTER — Reels exemplo (12s, palavra-chave: PASSO)

[0-2s] Sair do aluguel começa com um plano.
[2-4s] Passo um: organize sua renda — entradas, gastos fixos e dívidas na ponta do lápis.
[4-6s] Passo dois: conheça o seu momento e separe os documentos.
[6-8s] Passo três: defina uma meta para a entrada, com constância mês a mês.
[8-10s] Sem promessa vazia: cada caso passa por análise, pelas regras vigentes.
[10-12s] Chama no WhatsApp e manda: PASSO

Rodapé em tela: André Fernandes | Corretor de Imóveis | CRECI 265764-F
""",encoding="utf-8")
    (v/"roteiro-cenas.md").write_text(
"""# Roteiro de cenas — reels-exemplo.mp4 (1080x1920, ~12s)

| Tempo | Cena (texto na tela) | Fala / legenda |
|---|---|---|
| 0–2s | Sair do aluguel / começa com um plano | Sair do aluguel começa com um plano. |
| 2–4s | Passo 1 — Organize sua renda | Passo 1: organize sua renda. |
| 4–6s | Passo 2 — Conheça o seu momento | Passo 2: conheça o seu momento e separe os documentos. |
| 6–8s | Passo 3 — Defina uma meta para a entrada | Passo 3: defina uma meta para a entrada. |
| 8–10s | Transparência — Sem promessa vazia | Sem promessa vazia: cada caso passa por análise. |
| 10–12s | CTA único de WhatsApp | Chama no WhatsApp e manda: PASSO |

- Identidade preto (#000000) e dourado (#E7D49E / #C9A227) em todas as cenas.
- Rodapé em todas as cenas: André Fernandes | Corretor de Imóveis | CRECI 265764-F
- Selo discreto: LOGO/FOTO OFICIAIS PENDENTES (nenhum logo/foto inventado).
- Áudio do arquivo de exemplo: silencioso (trilha/voz entram na gravação real).
- Nenhuma promessa de aprovação, taxa, subsídio, valor liberado ou viralização.
""",encoding="utf-8")
    (v/"checklist-gravacao.md").write_text(
"""# Checklist de gravação — Reels (palavra-chave: PASSO)

## Antes
- [ ] Celular na vertical (9:16), lente limpa, modo avião ligado
- [ ] Luz de frente (janela ou ring light), fundo limpo e organizado
- [ ] Teleprompter aberto (teleprompter.txt) e roteiro revisado
- [ ] Logo/foto oficiais ainda pendentes: não usar logo improvisado

## Durante
- [ ] Falar olhando para a câmera, frases curtas, pausas entre cenas
- [ ] Não prometer aprovação, taxa, subsídio, valor liberado ou viralização
- [ ] Conferir se nenhum dado pessoal de cliente aparece na tela/fundo
- [ ] Gravar uma tomada extra de segurança

## Depois
- [ ] Legendas conferidas (legendas.srt) e sincronizadas
- [ ] Rodapé legível: André Fernandes | Corretor de Imóveis | CRECI 265764-F
- [ ] CTA único idêntico na arte e na legenda: Chama no WhatsApp e manda: PASSO
- [ ] Revisar o vídeo inteiro antes de publicar (publicação manual, decisão do André)
""",encoding="utf-8")

# ---------- legendas ----------
def caption(title,body,kw,tags=True,extra=None):
    parts=[title,"",body]
    if extra: parts+=["",extra]
    parts+=["",cta_text(kw),"",
            "André Fernandes | Corretor de Imóveis | CRECI 265764-F",
            "Conteúdo informativo. Condições e análise dependem das regras vigentes e de cada caso."]
    if tags: parts+=["","#MinhaCasaMinhaVida #PrimeiroImóvel #SairDoAluguel #CorretorDeImóveis"]
    return "\n".join(parts)

def write_legendas():
    blocks=[
     ("CARROSSEL 1 — Sair do aluguel, primeiros passos (palavra-chave: COMEÇO)",
      caption("Sair do aluguel começa com um plano 🏠",
              "Organize a renda, conheça o seu momento e defina uma meta para a entrada. Sem atalho milagroso: primeiros passos, um de cada vez. Arrasta para o lado e salva para rever.",
              "COMEÇO")),
     ("CARROSSEL 2 — FGTS na entrada (palavra-chave: FGTS)",
      caption("FGTS pode ajudar na entrada? Entenda antes de contar com ele",
              "Confira o saldo no aplicativo oficial, verifique as regras vigentes e junte a documentação. Sem valores nesta peça: saldo e condições variam por pessoa e passam por análise caso a caso.",
              "FGTS")),
     ("REELS 1 — Capa (palavra-chave: ALUGUEL)",
      caption("3 passos para sair do aluguel, sem atalho milagroso",
              "Plano, organização e orientação em cada etapa. Assiste até o fim e salva.",
              "ALUGUEL")),
     ("REELS 2 — Capa (palavra-chave: ENTRADA)",
      caption("FGTS na entrada: o que conferir primeiro",
              "Saldo, regras vigentes e documentação — antes de qualquer decisão. Cada caso passa por análise.",
              "ENTRADA")),
     ("STORIES 1 — 3 telas, sem hashtags (palavra-chave: MAPA)",
      caption("Cansado de pagar aluguel todo mês?",
              "Organizar a renda, conhecer o seu momento e definir uma meta: esse é o mapa dos primeiros passos.",
              "MAPA",tags=False)),
     ("STORIES 2 — 3 telas, sem hashtags (palavra-chave: SALDO)",
      caption("Você sabe qual é o seu saldo de FGTS?",
              "Confira no aplicativo oficial e verifique as regras vigentes antes de contar com esse recurso na entrada.",
              "SALDO",tags=False)),
     ("AUTORIDADE (palavra-chave: CONFIANÇA)",
      caption("Orientação clara, sem promessa vazia",
              "Escuta do seu momento, explicação das etapas e transparência: análise e condições dependem das regras vigentes. Foto oficial pendente — nenhuma imagem improvisada aqui.",
              "CONFIANÇA")),
     ("FAMÍLIA (palavra-chave: FAMÍLIA)",
      caption("Uma família, um novo começo",
              "História ilustrativa de quem se organizou para sair do aluguel, passo a passo.",
              "FAMÍLIA",extra="Personagens fictícios: Carlos, Sandra, Duda e Bob.")),
     ("VÍDEO — reels-exemplo.mp4 (palavra-chave: PASSO)",
      caption("Sair do aluguel começa com um plano",
              "Três passos para começar: organizar a renda, conhecer o seu momento e definir uma meta para a entrada. Sem promessa vazia — cada caso passa por análise.",
              "PASSO")),
    ]
    txt="\n\n"+"="*72+"\n\n".join(f"{h}\n{'-'*72}\n{b}" for h,b in blocks)+"\n"
    (EV/"legendas.txt").write_text(txt,encoding="utf-8")

# ---------- folha de contato / manifesto ----------
def contact_sheet(paths_labels):
    cols=5; cellw,cellh=430,600; head=150
    rows=(len(paths_labels)+cols-1)//cols
    img=Image.new("RGB",(cols*cellw,head+rows*cellh+110),BLACK)
    d=ImageDraw.Draw(img,"RGBA")
    t="QA — Folha de contato (todas as artes)"; f=serif(52)
    d.text(((img.width-d.textlength(t,font=f))/2,44),t,font=f,fill=WHITE)
    for i,(p,label) in enumerate(paths_labels):
        cx,cy=(i%cols)*cellw,head+(i//cols)*cellh
        th=Image.open(p).convert("RGB"); th.thumbnail((cellw-36,cellh-76),Image.LANCZOS)
        x=cx+(cellw-th.width)//2; y=cy+8
        img.paste(th,(x,y)); d.rectangle([x,y,x+th.width,y+th.height],outline=(201,162,39),width=2)
        lf=bold(24); d.text((cx+(cellw-d.textlength(label,font=lf))/2,cy+cellh-58),label,font=lf,fill=GOLD)
    footer(d,img.width,img.height)
    out=EV/"QA-folha-de-contato.png"; img.save(out); return out

def probe(mp4):
    r=subprocess.run(["ffprobe","-v","quiet","-print_format","json","-show_format","-show_streams",str(mp4)],
                     capture_output=True,text=True,check=True)
    return json.loads(r.stdout)

def main():
    EV.mkdir(parents=True,exist_ok=True)
    arts=[]  # (path,label,keyword)
    for p in make_carousel("carrossel-1",C1,"COMEÇO"): arts.append((p,p.parent.name+"/"+p.name,"COMEÇO"))
    for p in make_carousel("carrossel-2",C2,"FGTS"): arts.append((p,p.parent.name+"/"+p.name,"FGTS"))
    r1=card(EV/"reels-1-capa.png","Reels","3 passos para sair do aluguel","Sem atalho milagroso: plano, organização e orientação.",kw="ALUGUEL",w=1080,h=1920)
    r2=card(EV/"reels-2-capa.png","Reels","FGTS na entrada: o que conferir","Saldo, regras vigentes e documentação — antes de decidir.",kw="ENTRADA",w=1080,h=1920)
    arts+=[(r1,"reels-1-capa.png","ALUGUEL"),(r2,"reels-2-capa.png","ENTRADA")]
    s1=[("Pergunta","Cansado de pagar aluguel todo mês?","Todo mês o boleto chega — e o plano de sair dele pode começar agora.",None),
        ("O mapa","3 passos para começar",None,["Organize sua renda","Conheça o seu momento","Defina uma meta para a entrada"]),
        ("Próximo passo","Quer esse mapa explicado?","Eu te mostro os primeiros passos com calma e transparência.",None)]
    s2=[("Pergunta","Você sabe o seu saldo de FGTS?","Muita gente só descobre na hora de usar. Confira antes.",None),
        ("Confira","Antes de contar com o FGTS",None,["Saldo no aplicativo oficial","Regras vigentes de uso","Documentação separada"]),
        ("Próximo passo","Quer ajuda para conferir?","A gente olha o seu caso, sem achismo e sem promessa.",None)]
    for p in make_stories("stories-1",s1,"MAPA"): arts.append((p,p.parent.name+"/"+p.name,"MAPA"))
    for p in make_stories("stories-2",s2,"SALDO"): arts.append((p,p.parent.name+"/"+p.name,"SALDO"))
    a=autoridade(); arts.append((a,"autoridade.png","CONFIANÇA"))
    fam=familia(); arts.append((fam,"familia.png","FAMÍLIA"))
    frames=video_frames(); mp4=make_video(frames); write_video_docs(); write_legendas()
    qa=contact_sheet([(p,l) for p,l,_ in arts])
    # verificação
    rows=[]
    for p,label,kw in arts:
        with Image.open(p) as im: rows.append((label,f"{im.width}x{im.height}",kw))
    with Image.open(qa) as im: qa_dim=f"{im.width}x{im.height}"
    info=probe(mp4); fmt=info["format"]; streams=info["streams"]
    v=[s for s in streams if s["codec_type"]=="video"][0]
    au=[s for s in streams if s["codec_type"]=="audio"]
    dur=float(fmt["duration"])
    lines=["# Manifesto visual — evidências da plataforma do André","",
      "Identidade: preto `#000000` e dourado `#E7D49E` / `#C9A227`.",
      f"Rodapé em toda arte: `{FOOTER}`",
      f"Selo discreto em toda arte: `{SELO}` (nenhum logo/foto inventado).",
      "Sem promessa de aprovação, taxa, subsídio, valor liberado ou viralização.",
      "Sem valores monetários: o carrossel de FGTS é explicativo e rotula a ausência de valores.",
      "CTA único de WhatsApp por peça (no card/tela final dos carrosséis e stories), idêntico na arte e em `legendas.txt`.",
      "Família Carlos/Sandra/Duda/Bob apenas em `familia.png`, com aviso “Personagens fictícios” na arte.",
      "Stories sem hashtags (arte e legenda).","",
      "| Arquivo | Dimensões verificadas (PIL) | Palavra-chave |","|---|---|---|"]
    for label,dim,kw in rows: lines.append(f"| `{label}` | {dim} | {kw} |")
    lines+=[f"| `QA-folha-de-contato.png` | {qa_dim} | — |",
      f"| `video/reels-exemplo.mp4` | {v['width']}x{v['height']} | PASSO |","",
      "## Vídeo (ffprobe)",
      f"- Arquivo: `video/reels-exemplo.mp4`",
      f"- Duração: {dur:.2f}s",
      f"- Vídeo: {v['codec_name']} {v['width']}x{v['height']}, {v.get('avg_frame_rate','?')} fps, pix_fmt {v.get('pix_fmt','?')}",
      f"- Áudio: {au[0]['codec_name'] if au else 'nenhum'} (silencioso, placeholder para gravação real)",
      f"- Tamanho: {int(fmt['size'])} bytes","",
      "## Arquivos de apoio",
      "- `legendas.txt` — legenda completa de cada peça (identificação profissional + CTA único idêntico ao da arte)",
      "- `video/legendas.srt`, `video/teleprompter.txt`, `video/roteiro-cenas.md`, `video/checklist-gravacao.md`",
      "- `video/frames/cena-1.png` … `cena-6.png` — frames PIL do vídeo (1080x1920)",
      "- Script gerador: `../tools/gerar_evidencias_visuais.py` (Python + PIL + ffmpeg)","",
      "## Limites",
      "- Logo e foto oficiais pendentes: selo aplicado, quadro de foto vazio em `autoridade.png`.",
      "- Vídeo é exemplo com frames de texto e áudio silencioso; voz/trilha entram na gravação real do André.",
      "- Nada aprovado nem publicado; publicação continua manual, decisão do André.",
      f"- Foto da família: `{FAMILY_SRC.name}` (aprovada), com aviso de personagens fictícios logo abaixo da foto.",""]
    (EV/"MANIFESTO-VISUAL.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"artes":rows,"qa":qa_dim,"video_dur":dur,
                      "video_codec":v["codec_name"],"video_dim":f"{v['width']}x{v['height']}"},ensure_ascii=False,indent=1))

if __name__=="__main__":
    main()
