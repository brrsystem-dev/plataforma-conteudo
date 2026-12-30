"use strict";
// Documento serializável. A faixa de assinatura independe das camadas do usuário.
const Estudio = (() => {
  const themes = {
    Paulista: ["#123e39","#fbf2dd","#efbc65"],
    Caderno: ["#fff6e5","#322f28","#91472e"],
    Noturno: ["#162442","#e6efff","#92b8ff"],
    Terra: ["#823622","#fff2dc","#fcc37a"]
  };
  const layer = (type,x,y,w,h,color,extra={}) =>
    ({type,x,y,w,h,color,opacity:100,hidden:false,locked:false,...extra});

  function page(family, height) {
    const [background, ink, accent] = themes[family];
    const text = (y,h,size,value,other={}) => layer("text",72,y,936,h,ink,
      {text:value,size,font:"Georgia",align:"left",bold:false,...other});
    const k = (height - 80) / 1270;
    const normal = [
      text(64,62,34,"GUIA DE BAIRRO   /   SÃO PAULO",{font:"Arial",color:accent,bold:true}),
      layer("shape",72,160,114,9,accent),
      text(218,320,125,"Antes de\nescolher a rua"),
      text(566,170,46,"Faça o trajeto em horários diferentes.",{font:"Arial"}),
      layer("skyline",64,750,952,365,accent),
      text(1150,88,38,"Salve para a próxima visita.",{font:"Arial",bold:true})
    ];
    if(family==="Caderno"){
      Object.assign(normal[2],{y:592,size:111,text:"Um roteiro\npara sua visita"});
      normal[3].y=938;
      normal[4].y=197;
    }
    if(family==="Noturno"){
      Object.assign(normal[2],{text:"Como é voltar\npara casa?",align:"center",size:114});
      normal[3].align="center";
      normal[4].color=ink;
    }
    if(family==="Terra"){
      Object.assign(normal[2],{font:"Arial",bold:true,text:"Visite com\ncalma.",size:126});
      normal[4]=layer("shape",72,835,936,30,accent);
      Object.assign(normal[5],{y:964,h:210,size:62,text:"Observe a rua, o comércio e a iluminação."});
    }
    for(const l of normal){
      l.y=Math.round(l.y*k); l.h=Math.round(l.h*k);
      if(l.size) l.size=Math.round(l.size*Math.min(1,k));
    }
    return {family,background,layers:normal};
  }
  const initial = () => ({version:1,width:1080,height:1350,
    safeZones:[{type:"signature",height:80}],assets:{},pages:[page("Paulista",1350)]});

  function check(doc){
    if(doc?.version!==1||doc.width!==1080||![1080,1350,1920].includes(doc.height)||
      doc.safeZones?.[0]?.type!=="signature"||doc.safeZones[0].height!==80||
      !Array.isArray(doc.pages)||!doc.pages.length||doc.pages.length>20) throw Error("Formato incompatível.");
    for(const p of doc.pages){
      if(!/^#[0-9a-f]{6}$/i.test(p.background)||!Object.hasOwn(themes,p.family)||!Array.isArray(p.layers)||p.layers.length>64)
        throw Error("Confira a família e o limite de 64 camadas.");
      for(const l of p.layers){
        if(!["skyline","text","photo","shape"].includes(l.type)||!/^#[0-9a-f]{6}$/i.test(l.color)||
           ![l.x,l.y,l.w,l.h,l.opacity].every(Number.isFinite)||
           l.x<0||l.y<0||l.w<1||l.h<1||l.x+l.w>1080||l.y+l.h>doc.height-80||
           l.opacity<0||l.opacity>100) throw Error("Camada fora da área segura.");
        if(l.type==="text"&&(!["Arial","Georgia","monospace"].includes(l.font)||
           typeof l.text!=="string"||l.text.length>900||!Number.isFinite(l.size)||l.size<12||l.size>300))
          throw Error("Texto inválido.");
        if(l.type==="photo"){
          const a=doc.assets[l.asset];
          if(a?.rights!==true||!/^data:image\/jpeg;base64,[a-zA-Z0-9+/]+=*$/.test(a.data))
            throw Error("Foto sem autorização ou indisponível.");
        }
      }
    }
  }
  function lines(ctx,text,width){
    const out=[];
    for(const paragraph of text.split("\n")){
      let current="";
      for(const part of paragraph.match(/\S+\s*|\s+/gu)||[]){
        if(current && ctx.measureText(current+part).width>width){
          out.push(current); current="";
        }
        current+=part;
      }
      out.push(current);
    }
    return out;
  }
  function vision(data){
    let lum=0, edges=0;
    const colors=new Map();
    for(let i=0;i<data.length;i+=4){
      const [r,g,b]=[data[i],data[i+1],data[i+2]];
      lum+=.2126*r+.7152*g+.0722*b;
      if(i) edges+=Math.abs(data[i-3]-g);
      const key="#"+[r,g,b].map(x=>(x&240).toString(16).padStart(2,"0")).join("");
      colors.set(key,(colors.get(key)||0)+1);
    }
    const n=data.length/4;
    return {light:Math.round(lum/n*100/255),detail:Math.round(edges/n),
      palette:[...colors].sort((a,b)=>b[1]-a[1]).slice(0,3).map(x=>x[0])};
  }
  function skyline(c,l){
    c.scale(l.w/950,l.h/360);
    c.strokeStyle=l.color;c.lineWidth=3;
    for(const [x,w,h] of [[0,121,182],[121,92,273],[213,68,146],[281,154,336],
      [435,115,225],[550,119,104],[669,110,290],[779,82,202],[861,86,127]]){
      c.strokeRect(x,356-h,w,h);
      for(let j=16;j<h-6;j+=21){
        if(w>115) c.fillRect(x+12,356-j,w-24,4);
        else for(let z=14;z<w-5;z+=18)c.fillRect(x+z,356-j,6,8);
      }
    }
  }
  function paint(canvas,d,index,images){
    check(d);
    canvas.width=d.width;canvas.height=d.height;
    const c=canvas.getContext("2d"),p=d.pages[index],issues=[];
    c.fillStyle=p.background;c.fillRect(0,0,d.width,d.height);
    const visible=p.layers.filter(l=>!l.hidden&&l.opacity);
    if(!visible.some(l=>l.type==="photo"||l.text?.trim())) issues.push("Página sem conteúdo.");
    for(const [i,l] of visible.entries()){
      c.save();c.translate(l.x,l.y);
      c.beginPath();c.rect(0,0,l.w,l.h);c.clip();
      c.fillStyle=l.color;c.globalAlpha=l.opacity/100;
      if(l.type==="shape") c.fillRect(0,0,l.w,l.h);
      if(l.type==="skyline") skyline(c,l);
      if(l.type==="text"){
        c.font=(l.bold?"bold ":"")+l.size+"px "+l.font;
        c.textAlign=l.align;c.textBaseline="middle";
        const rows=lines(c,l.text,l.w),step=l.size*1.16;
        if(rows.length*step>l.h||rows.some(t=>c.measureText(t).width>l.w))
          issues.push("O texto não cabe. Ajuste a caixa ou a fonte.");
        rows.forEach((row,j)=>c.fillText(row,l.align==="center"?l.w/2:l.align==="right"?l.w:0,(j+.5)*step));
      }
      if(l.type==="photo"){
        const img=images.get(l.asset);
        if(!img) throw Error("Foto ausente.");
        const k=Math.min(l.w/img.width,l.h/img.height);
        c.drawImage(img,(l.w-img.width*k)/2,(l.h-img.height*k)/2,img.width*k,img.height*k);
      }
      c.restore();
      for(const b of visible.slice(i+1)){
        if(l.type!=="shape" && (l.type==="photo"||l.type==="text") &&
          l.x<b.x+b.w && l.x+l.w>b.x && l.y<b.y+b.h && l.y+l.h>b.y)
          issues.push("Camada cobre texto ou foto. Separe as caixas.");
      }
    }
    const foot=d.height-80;
    c.fillStyle="#102621";c.fillRect(0,foot,d.width,80);
    c.fillStyle="#fff";c.font="bold 29px Arial";c.textBaseline="middle";
    c.fillText("@Afernandescorretor",66,foot+40);
    c.textAlign="right";c.fillText((index+1)+"  /  "+d.pages.length,1010,foot+40);
    return [...new Set(issues)];
  }
  function campanha(peca,family="Paulista"){
    if(!peca || peca.motor!=="local-v1" || peca.teste || !Object.hasOwn(themes,family))
      throw Error("Escolha uma campanha do laboratório.");
    const d=initial();
    d.source={id:peca.id,version:peca.versao};
    if(peca.formato==="Story") d.height=1920;
    const partes=peca.roteiro.split("\n");
    const frases=peca.formato==="Estático"?[partes.join("\n")]:partes;
    if(frases.some(f=>f.length>900)||frases.length>20)throw Error("Revise o roteiro antes da composição.");
    d.pages=frases.map((texto,i)=>{
      const pg=page(family,d.height);
      const [cabecalho,linha,titulo,,arte]=pg.layers;
      cabecalho.text=peca.briefing.tema;
      cabecalho.size=30;
      Object.assign(titulo,{y:230,h:d.height-800,size:texto.length>110?51:65,text:texto});
      Object.assign(arte,{y:d.height-530,h:380});
      if(family==="Terra") arte.h=30;
      pg.layers=[cabecalho,linha,titulo,arte];
      return pg;
    });
    check(d);
    return d;
  }
  return {initial,page,layer,check,paint,vision,themes,lines,campanha};
})();
if(typeof module!=="undefined") module.exports=Estudio;
if(typeof document!=="undefined") (()=>{
  const root=document.querySelector("[data-painel=editor]");
  const q=s=>root.querySelector(s), E=Estudio;
  const btn=(id,label,css="")=>`<button type="button" class="${css}" data-ed="${id}">${label}</button>`;
  const opt=(v,t,selected)=>`<option value="${esc(v)}" ${selected?"selected":""}>${esc(t)}</option>`;
  root.classList.add("studio");
  root.innerHTML=`
    <div class="heading">
      <div class="project"><label class="kicker">Estúdio gráfico · Projeto
        <input id="ed-title" maxlength="100" value="Roteiro de visita"></label></div>
      <div class="strip">${btn("undo","Desfazer")}${btn("redo","Refazer")}${btn("save","Salvar","save")}
      ${btn("approve","Aprovar")}${btn("download","Baixar","primary")}</div>
    </div>
    <p id="ed-note" role="status">Edite o texto, mova camadas ou escolha uma direção de arte.</p>
    <div class="workspace">
      <aside class="panel library">
        <div class="stack"><span class="kicker">Biblioteca</span>
          ${btn("list","Meus projetos")}${btn("new","Novo projeto")}
          ${btn("duplicate","Duplicar projeto")}
          ${btn("campaigns","Usar campanha")}
          <div id="ed-files" class="stack"></div>
          <label>Formato<select id="ed-format"><option value="1350">Retrato · 4:5</option><option value="1080">Quadrado · 1:1</option><option value="1920">Story · 9:16</option></select></label>
          <label>Fundo<input id="ed-bg" type="color"></label>
        </div>
        <div class="schemes"><span class="kicker">Nova página</span>
          ${Object.entries(E.themes).map(([name,[bg,,accent]])=>btn("theme-"+name,
            `<span class="swatch" style="background:linear-gradient(135deg,${bg} 65%,${accent} 65%)"></span>${name}`,"scheme")).join("")}
        </div>
        <div class="stack"><span class="kicker">Adicionar</span>
          ${btn("text","+ Texto")}${btn("shape","+ Forma")}${btn("skyline","+ Cidade")}
          <label class="fine"><input id="ed-rights" type="checkbox">Tenho direito de usar e salvar a foto.</label>
          <label>Foto local<input id="ed-image" type="file" accept="image/jpeg,image/png,image/webp"></label>
          <small>Ao salvar, uma cópia JPEG acompanha o projeto. Toda a foto fica protegida contra sobreposição.</small>
        </div>
      </aside>
      <section class="bench" aria-label="Prévia">
        <div class="strip"><span id="ed-status" class="ed-status"></span>
          ${btn("guides","Guias")}${btn("zoom","Zoom")}${btn("preview","Revisar")}</div>
        <div class="viewport"><div class="board">
          <canvas id="ed-canvas" tabindex="0" aria-label="Arte. Use setas para mover ou edite as coordenadas no painel."></canvas>
          <div id="ed-marker"></div>
        </div></div>
        <div id="ed-pages" aria-label="Páginas"></div>
        <div class="strip">${btn("back","← Página")}${btn("copy","Duplicar página")}${btn("next","Página →")}${btn("remove","Excluir página")}</div>
        <small id="ed-qa"></small>
      </section>
      <aside class="panel">
        <div class="kicker">Propriedades</div>
        <div id="ed-fields" class="stack"></div>
        <details open><summary>Camadas</summary><div id="ed-layers" class="stack"></div></details>
        <div class="strip">${btn("up","Subir")}${btn("down","Descer")}${btn("clone","Duplicar")}${btn("delete","Excluir")}</div>
        <div class="strip">${btn("lock","Travar")}${btn("hide","Ocultar")}</div>
        <label>Arquivo<select id="ed-codec"><option value="png">PNG</option><option value="jpeg">JPEG</option></select></label>
        <small>Baixe a página atual após aprovação desta versão. A assinatura fica em uma faixa isolada de 80 px.</small>
        ${btn("history","Histórico de versões")}<div id="ed-history" class="stack"></div>
        ${btn("recover","Recuperar edição local")}
      </aside>
    </div>`;
  let doc=E.initial(), page=0, selected=2, record=null, busy=false, zoom=false, preview=false;
  const undo=[],redo=[],images=new Map(),canvas=q("#ed-canvas"),title=q("#ed-title");
  const current=()=>doc.pages[page], active=()=>current().layers[selected];
  const action=id=>q('[data-ed="'+id+'"]');
  const note=(message,error=false)=>{
    q("#ed-note").textContent=message;
    q("#ed-note").classList.toggle("error",error);
  };
  const dirty=()=>!record||title.value!==record.title||JSON.stringify(doc)!==JSON.stringify(record.document);
  const snapshot=()=>({doc:structuredClone(doc),page,selected,title:title.value});
  function checkpoint(){
    undo.push(snapshot());
    if(undo.length>24)undo.shift();
    redo.length=0;
  }
  function restore(s){
    doc=s.doc;page=s.page;selected=s.selected;title.value=s.title;
  }
  function fit(l){
    l.w=Math.max(1,Math.min(1080,l.w)); l.h=Math.max(1,Math.min(doc.height-80,l.h));
    l.x=Math.max(0,Math.min(1080-l.w,l.x)); l.y=Math.max(0,Math.min(doc.height-80-l.h,l.y));
  }
  function draw(){
    const issues=E.paint(canvas,doc,page,images),l=active(),marker=q("#ed-marker");
    marker.hidden=!l||l.hidden||preview;
    if(l) Object.assign(marker.style,{left:l.x/10.8+"%",top:l.y/doc.height*100+"%",
      width:l.w/10.8+"%",height:l.h/doc.height*100+"%"});
    const board=q(".board");
    board.style.width=zoom?"1080px":"min(100%, "+(560*1080/doc.height)+"px)";
    board.style.maxWidth=zoom?"none":"100%";
    const state=dirty()?"Alterado":record.status==="approved"?"Aprovado":"Rascunho";
    q("#ed-status").textContent=state+(record?" · v"+record.version:"");
    q("#ed-qa").textContent=doc.width+" × "+doc.height+" · "+current().family+" · "+
      (issues.join(" ")||"Faixa segura. Confira texto, contraste e direitos.");
    action("download").disabled=dirty()||record.status!=="approved"||!!issues.length;
    action("approve").disabled=dirty()||record.status==="approved"||!!issues.length;
    action("history").disabled=!record;
    action("duplicate").disabled=dirty();
    action("undo").disabled=!undo.length;action("redo").disabled=!redo.length;
    action("remove").disabled=doc.pages.length===1;
    action("back").disabled=!page;action("next").disabled=page===doc.pages.length-1;
  }
  function render(){
    const l=active();
    q("#ed-format").value=doc.height;q("#ed-bg").value=current().background;
    q("#ed-pages").innerHTML=doc.pages.map((p,i)=>btn("page-"+i,""+(i+1))).join("");
    action("page-"+page).setAttribute("aria-pressed","true");
    q("#ed-layers").innerHTML=current().layers.map((x,i)=>btn("layer-"+i,
      esc((x.hidden?"○ ":"")+(x.locked?"• ":"")+(x.type==="text"?x.text||"Texto":
        {photo:"Foto",shape:"Forma",skyline:"Cidade"}[x.type])),"layer")).reverse().join("");
    action("layer-"+selected)?.setAttribute("aria-pressed","true");
    const input=(key,label,type="number")=>`<label>${label}<input type="${type}" data-prop="${key}" value="${esc(l[key])}"></label>`;
    const select=(key,label,items)=>`<label>${label}<select data-prop="${key}">${Object.entries(items)
      .map(([v,t])=>opt(v,t,l[key]===v)).join("")}</select></label>`;
    q("#ed-fields").innerHTML=!l?"Adicione uma camada.":`
      ${l.type==="text"?`<label>Texto exato<textarea rows="3" maxlength="900" data-prop="text">${esc(l.text)}</textarea></label>
      ${select("font","Fonte",{Arial:"Arial",Georgia:"Georgia",monospace:"Monoespaçada"})}
      ${select("align","Alinhar",{left:"Esquerda",center:"Centro",right:"Direita"})}
      <div class="pair">${input("size","Tamanho")}${btn("bold","Negrito")}</div>`:""}
      <div class="pair">${input("x","X")}${input("y","Y")}${input("w","Largura")}${input("h","Altura")}
      ${input("opacity","Opacidade %")}${l.type==="photo"?"":input("color","Cor","color")}</div>
      ${l.type==="photo"?photoReport(l):""}`;
    if(l?.type==="text")action("bold").setAttribute("aria-pressed",String(l.bold));
    for(const el of q("#ed-fields").querySelectorAll("input,select,textarea,button"))el.disabled=l.locked;
    for(const id of ["up","down","clone","delete","hide","lock"])action(id).disabled=!l||(id!=="lock"&&l.locked);
    action("lock").textContent=l?.locked?"Destravar":"Travar";
    action("hide").textContent=l?.hidden?"Mostrar":"Ocultar";
    draw();
  }
  function photoReport(l){
    const img=images.get(l.asset),c=document.createElement("canvas");
    c.width=c.height=48;
    const ctx=c.getContext("2d");ctx.drawImage(img,0,0,48,48);
    const v=E.vision(ctx.getImageData(0,0,48,48).data);
    return `<small>${img.width} × ${img.height}. Luz média ${v.light}%. Variação local ${v.detail}/255.
      ${v.palette.join(" · ")}. ${img.width<l.w&&img.height<l.h?"Atenção à ampliação.":""}
      Sem detecção facial. Confira o enquadramento completo.</small>`;
  }
  const base="/api/v1/projects";
  const localKey=()=>"af-editor-v1:"+D.usuario;
  function remember(){
    try{
      sessionStorage.setItem(localKey(),JSON.stringify({...snapshot(),id:record?.id,version:record?.version}));
      note("Edição nesta aba. Salve para criar uma versão no servidor.");
    }catch{note("Armazenamento local indisponível. Salve no servidor antes de sair.",true);}
  }
  function changed(){
    const used=new Set(doc.pages.flatMap(p=>p.layers.map(l=>l.asset)));
    for(const name of Object.keys(doc.assets))if(!used.has(name))delete doc.assets[name];
    render();remember();
  }
  async function open(project){
    E.check(project.document);
    const decoded=new Map();
    for(const p of project.document.pages)for(const l of p.layers){
      if(l.type!=="photo"||decoded.has(l.asset))continue;
      const img=new Image();
      img.src=project.document.assets[l.asset].data;
      await img.decode();
      decoded.set(l.asset,img);
    }
    record=project.id?project:null;
    doc=structuredClone(project.document);
    title.value=project.title;page=0;selected=0;undo.length=redo.length=0;
    images.clear();decoded.forEach((img,k)=>images.set(k,img));
    q("#ed-history").replaceChildren();q("#ed-files").replaceChildren();
    render();note("Projeto aberto. Confira cada página antes da aprovação.");
  }
  function proof(){
    const test=document.createElement("canvas");
    doc.pages.forEach((p,i)=>{
      const error=E.paint(test,doc,i,images);
      if(error.length)throw Error("Página "+(i+1)+". "+error.join(" "));
    });
    return test;
  }
  async function command(id){
    const path=base+(record?"/"+record.id:""),version=record?.version;
    const confirmLoss=()=>!dirty()||confirm("Substituir a edição aberta?");
    if(id==="save"){
      if(!title.value.trim()) throw Error("Dê um nome ao projeto.");
      E.check(doc);
      const data=await api(path,{version,title:title.value.trim(),project_type:"design",document:doc});
      record=data.project;title.value=record.title;render();remember();
      q("#ed-history").replaceChildren();
      note("Versão "+record.version+" salva. Revise a composição antes de aprovar.");
      return;
    }
    if(id==="duplicate"){
      const copy=await api(path+"/duplicate",{version,title:("Cópia · "+record.title).slice(0,100)});
      await open(copy.project);
      note("Cópia criada como rascunho. Revise cada página antes de aprovar.");
      return;
    }
    if(id==="campaigns"){
      const pecas=D.estado.pecas.filter(p=>p.motor==="local-v1"&&!p.teste);
      q("#ed-files").innerHTML=pecas.map(p=>btn("campaign-"+esc(p.id),esc(p.formato)+" · "+esc(p.titulo))).join("")
        ||"Crie uma campanha na aba Estratégia.";
      return;
    }
    if(id.startsWith("campaign-")){
      const p=D.estado.pecas.find(p=>p.id===id.slice(9));
      const documento=E.campanha(p,current().family);
      if(confirmLoss())await open({title:p.briefing.tema,document:documento});
      return;
    }
    if(id==="list"||id.startsWith("list-")){
      const offset=id==="list"?0:Number(id.slice(5)),limit=10;
      const {items,total}=await api(base+"?project_type=design&offset="+offset+"&limit="+limit);
      q("#ed-files").innerHTML=(offset?btn("list-"+(offset-limit),"← Projetos anteriores"):"")+
        (items.map(p=>btn("open-"+esc(p.id),esc(p.title)+" · v"+p.version)).join("")||"Crie seu primeiro projeto.")+
        (total>offset+limit?btn("list-"+(offset+limit),"Mais projetos →"):"");
      return;
    }
    if(id==="history"){
      q("#ed-history").innerHTML=(await api(path+"/versions")).items.map(v=>btn("restore-"+v.version,"Restaurar v"+v.version)).join("");
      return;
    }
    if(id.startsWith("restore-")){
      if(confirm("Restaurar como novo rascunho? Edições locais serão substituídas."))
        await open((await api(path+"/restore",{version,source_version:Number(id.slice(8))})).project);
      return;
    }
    if(id.startsWith("open-")){
      if(confirmLoss()) await open((await api(base+"/"+id.slice(5))).project);
      return;
    }
    if(id==="recover"){
      const s=JSON.parse(sessionStorage.getItem(localKey())||"null");
      if(!s)throw Error("Não há edição salva nesta aba.");
      if(!confirmLoss())return;
      const remote=s.id?(await api(base+"/"+s.id)).project:null;
      await open({title:s.title,document:s.doc});
      if(remote?.version===s.version&&remote)record=remote;
      restore(s);render();note(record?"Edição recuperada.":"Edição recuperada como cópia sem aprovação.");
      return;
    }
    if(id==="new"){
      if(confirmLoss())await open({title:"Novo projeto",document:E.initial()});
      return;
    }
    if(id==="approve"||id==="download"){
      if(dirty())throw Error("Salve as alterações antes de continuar.");
      const out=proof();
      if(id==="approve"&&!confirm("Revisei as "+doc.pages.length+" página(s), fontes, textos e direitos. Aprovar somente a versão "+version+" desta peça?"))return;
      const result=await api(path+(id==="approve"?"/approve":"/export"),{version});
      if(result.project.status!=="approved"||result.project.version!==version||
        JSON.stringify(result.project.document)!==JSON.stringify(doc))throw Error("O documento mudou. Reabra a versão salva.");
      record=result.project;draw();
      if(id==="approve"){note("Versão aprovada. Cada página pode ser baixada separadamente.");return;}
      E.paint(out,record.document,page,images);
      const a=document.createElement("a"),format=q("#ed-codec").value;
      a.href=out.toDataURL("image/"+format,.97);
      a.download="AF-v"+version+"-"+String(page+1).padStart(2,"0")+"."+format;
      a.click();note("Página "+(page+1)+" preparada. Publicação manual.");
      return;
    }
    if(id==="undo"||id==="redo"){
      const [from,to]=id==="undo"?[undo,redo]:[redo,undo];
      if(from.length){to.push(snapshot());restore(from.pop());changed();}
      return;
    }
    if(id==="zoom"){zoom=!zoom;draw();return;}
    if(id==="guides"){q(".board").classList.toggle("guides");return;}
    if(id==="preview"){
      preview=!preview;action("preview").textContent=preview?"Editar":"Revisar";draw();return;
    }
    if(id.startsWith("page-")){page=Number(id.slice(5));selected=0;render();return;}
    if(id.startsWith("layer-")){selected=Number(id.slice(6));preview=false;render();return;}
    const ls=current().layers,l=active();
    if((id==="copy"||id.startsWith("theme-"))&&doc.pages.length>=20)throw Error("Limite de 20 páginas.");
    if(["text","shape","skyline","clone"].includes(id)&&ls.length>=64)throw Error("Limite de 64 camadas.");
    if(id==="remove"&&!confirm("Excluir esta página do rascunho?"))return;
    checkpoint();
    if(id==="copy"||id.startsWith("theme-")){
      const p=id==="copy"?structuredClone(current()):E.page(id.slice(6),doc.height);
      doc.pages.splice(++page,0,p);selected=0;
    }else if(id==="remove"){
      doc.pages.splice(page,1);page=Math.max(0,page-1);selected=0;
    }else if(id==="back"||id==="next"){
      const n=page+(id==="next"?1:-1);
      [doc.pages[n],doc.pages[page]]=[doc.pages[page],doc.pages[n]];page=n;
    }else if(id==="up"||id==="down"){
      const i=selected+(id==="up"?1:-1);
      if(ls[i]&&!ls[i].locked){[ls[i],ls[selected]]=[ls[selected],ls[i]];selected=i;}
    }else if(id==="delete"){
      ls.splice(selected,1);selected=Math.max(0,selected-1);
    }else if(id==="lock")l.locked=!l.locked;
    else if(id==="hide")l.hidden=!l.hidden;
    else if(id==="bold")l.bold=!l.bold;
    else if(id==="clone"){ls.push(structuredClone(l));selected=ls.length-1;}
    else{
      const extra=id==="text"?{text:"Seu texto",size:56,font:"Arial",align:"left"}:{};
      ls.push(E.layer(id,72,400,900,160,E.themes[current().family][1],extra));selected=ls.length-1;
    }
    changed();
  }
  async function run(fn){
    if(busy)return;
    busy=true;root.inert=true;
    try{await fn();}
    catch(err){note(err.message||"Não foi possível concluir.",true);}
    finally{root.inert=false;busy=false;}
  }
  root.addEventListener("click",e=>{
    const id=e.target.closest("[data-ed]")?.dataset.ed;
    if(id)run(()=>command(id));
  });
  title.addEventListener("input",()=>{draw();remember();});
  q("#ed-bg").onchange=e=>{checkpoint();current().background=e.target.value;changed();};
  q("#ed-format").onchange=e=>{
    checkpoint();
    const h=Number(e.target.value),k=(h-80)/(doc.height-80);
    doc.height=h;
    for(const p of doc.pages)for(const l of p.layers){
      l.y=Math.round(l.y*k);l.h=Math.round(l.h*k);
      if(l.size)l.size=Math.max(12,Math.min(300,Math.round(l.size*Math.min(k,1))));
      fit(l);
    }
    changed();
  };
  q("#ed-fields").addEventListener("focusin",e=>{if(e.target.dataset.prop)checkpoint();});
  q("#ed-fields").addEventListener("input",e=>{
    const key=e.target.dataset.prop,l=active();
    if(!key||l.locked)return;
    const v=e.target.value;
    if(e.target.type==="number"){
      if(!v)return;
      l[key]=Math.round(Number(v));
      if(key==="size")l.size=Math.max(12,Math.min(l.size,300));
      if(key==="opacity")l.opacity=Math.max(0,Math.min(l.opacity,100));
      fit(l);
    }else l[key]=v;
    if(key==="text")action("layer-"+selected).textContent=(l.hidden?"○ ":"")+(l.text||"Texto");
    draw();remember();
  });
  q("#ed-fields").addEventListener("change",()=>{
    for(const f of q("#ed-fields").querySelectorAll("[data-prop]"))f.value=active()[f.dataset.prop];
  });
  q("#ed-image").onchange=e=>run(async()=>{
    const file=e.target.files[0];e.target.value="";
    if(!file)return;
    if(!q("#ed-rights").checked)throw Error("Confirme o direito de uso antes de importar.");
    if(file.size>15000000||!["image/png","image/jpeg","image/webp"].includes(file.type))
      throw Error("Use PNG, JPEG ou WebP de até 15 MB.");
    if(current().layers.length>=64)throw Error("Limite de 64 camadas.");
    const src=await createImageBitmap(file),c=document.createElement("canvas");
    const k=Math.min(1,2560/Math.max(src.width,src.height));
    c.width=Math.max(1,Math.round(src.width*k));c.height=Math.max(1,Math.round(src.height*k));
    const ctx=c.getContext("2d");ctx.fillStyle="white";ctx.fillRect(0,0,c.width,c.height);
    ctx.drawImage(src,0,0,c.width,c.height);src.close();
    const img=new Image();img.src=c.toDataURL("image/jpeg",.94);await img.decode();
    if(JSON.stringify(doc).length+img.src.length>9800000)throw Error("A cópia excederia o limite do projeto.");
    checkpoint();
    const asset=crypto.randomUUID();
    doc.assets[asset]={data:img.src,rights:true,width:c.width,height:c.height};
    images.set(asset,img);
    const ls=current().layers;
    const region=ls.findIndex(l=>l.type==="skyline"&&!l.locked);
    const slot=ls[region]||{x:64,y:280,w:952,h:500};
    selected=region<0?ls.length:region;
    ls[selected]=E.layer("photo",slot.x,slot.y,slot.w,slot.h,"#000000",{asset});
    q("#ed-rights").checked=false;changed();
  });
  let drag=null;
  function pos(e){
    const r=canvas.getBoundingClientRect();
    return [(e.clientX-r.x)*canvas.width/r.width,(e.clientY-r.y)*canvas.height/r.height];
  }
  canvas.onpointerdown=e=>{
    if(preview||drag)return;
    const [x,y]=pos(e);
    const i=current().layers.findLastIndex(l=>!l.hidden&&x>=l.x&&x<l.x+l.w&&y>=l.y&&y<l.y+l.h);
    if(i<0)return;
    selected=i;render();
    if(active().locked)return;
    drag={x:x-active().x,y:y-active().y,id:e.pointerId,moved:false};
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove=e=>{
    if(!drag||drag.id!==e.pointerId)return;
    if(!drag.moved)checkpoint();
    drag.moved=true;
    const [x,y]=pos(e),l=active();
    l.x=Math.round(x-drag.x);l.y=Math.round(y-drag.y);fit(l);draw();
  };
  canvas.onlostpointercapture=()=>{if(drag?.moved)changed();drag=null;};
  canvas.onkeydown=e=>{
    const shift={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];
    const l=active();
    if(!shift||!l||l.locked||preview)return;
    e.preventDefault();checkpoint();
    l.x+=shift[0]*(e.shiftKey?10:1);l.y+=shift[1]*(e.shiftKey?10:1);
    fit(l);changed();
  };
  render();
})();
