"use strict";

function renderAF() {
  const raiz = $("[data-painel=af]");
  const fotos = D.estado.ativos.filter(a=>a.direitos_confirmados);
  const pecas = D.estado.pecas.filter(p=>!p.teste).reverse();
  const salvas = pecas.filter(p=>p.arte?.af3);
  const familias = D.familias_af;
  raiz.innerHTML = `<header class="af-topo"><p class="eyebrow">AF Editorial · 3.0</p>
    <h2>Capas fotográficas</h2><p>Escolha a foto, proteja o assunto e confira a composição antes de salvar.</p></header>
    <div class="af-grade"><form class="card" id="af-form">
    <label>Partir de uma peça ou editar uma capa<select name="origem">
      <option value="">Nova capa</option>${pecas.map(p=>`<option value="${esc(p.id)}">${esc(p.arte?.af3?.familia || p.formato)} · ${esc(p.titulo)} · ${esc(p.id.slice(-4))}</option>`).join("")}</select></label>
    <p class="meta">Cada edição gera um rascunho separado. A versão original permanece intacta.</p>
    <label>Foto autorizada<select name="foto" required><option value="">Escolha na galeria</option>
      ${fotos.map(a=>`<option value="${esc(a.id)}">${esc(a.arquivo || a.nome)}</option>`).join("")}</select></label>
    <button type="button" data-ir="imagens">Abrir galeria</button>
    <p class="meta">Usa a miniatura privada de até 480 px. A ampliação pode perder nitidez.</p>
    <div id="af-foco" hidden><img alt="Foto para marcar o assunto" draggable="false"><span></span></div>
    <p>Arraste sobre a foto para incluir todos os rostos e o assunto, com folga. Sem detecção automática. A área verde fica protegida.</p>
    <div class="af-controles">${["Esquerda","Topo","Largura","Altura"].map((n,i)=>`<label>${n} %<input type="number" name="a${i}" min="0" max="100" required value="${i<2?0:100}"></label>`).join("")}</div>
    <button id="af-inteira" type="button">Proteger foto inteira</button>
    <label>Zoom (%)<input type="number" min="100" max="200" name="zoom" value="100" required></label>
    <label>Família de composição<select name="familia" required><option value="">Escolha uma família</option>
      ${familias.map(n=>`<option>${esc(n)}</option>`).join("")}</select></label>
    <label>Título<textarea name="titulo" rows="2" required maxlength="120"></textarea></label>
    <label>Subtítulo<textarea name="sub" rows="2" required maxlength="160"></textarea></label>
    <p class="meta">Use Enter para escolher quebras. Textos longos demais serão recusados sem cortes.</p>
    <label>Chamada livre · deixe em branco para omitir<input name="cta" maxlength="60"></label>
    <label>Estilo da chamada<select name="estilo" required><option>Pílula</option><option>Bloco</option>
      <option>Contorno</option><option>Linha</option></select></label>
    <label>Destaque hexadecimal<input name="cor" placeholder="#1F5449" pattern="#[0-9a-fA-F]{6}" required></label>
    <label>Seletor de cor<input type="color" id="af-cor"></label>
    <button class="primario" type="submit">Gerar prévia</button>
    </form>
    <section class="card af-prova"><p class="eyebrow">Prova · 1080 × 1350</p>
    <div id="af-aviso" role="status"></div>
    <div id="af-previa"><p>Use uma foto da galeria e escolha a família, os textos e a cor.</p></div>
    <button type="button" id="af-salvar" disabled>Salvar rascunho</button>
    <p class="meta">Confira rostos, enquadramento e nitidez. A nota mede a composição. Exportação somente após aprovação individual. Nada é publicado.</p></section></div>
    <h3>Capas salvas · ${salvas.length}</h3>
    <p id="af-media">${salvas.length ? "QA médio · "+(salvas.reduce((a,p)=>a+p.arte.qa,0)/salvas.length).toFixed(1)+"/100" : "Sem capas para avaliar."}</p>
    <div class="grade">${salvas.map(p=>`<article class="card" data-af-id="${esc(p.id)}">
      <img class="af-capa" loading="lazy" src="/api/pecas/${esc(p.id)}/arte/0.svg" alt="${esc(p.titulo)} · se indisponível, revise a foto">
      <h3>${esc(p.arte.af3.familia)} · ${p.arte.qa}/100</h3>
      <p>${esc(p.titulo)} · ${esc(p.status)}</p>
      <div class="acoes"><button data-af-editar="${esc(p.id)}">Editar cópia</button>
      <button data-af-png="${esc(p.id)}" ${aprovada(p)?"":"disabled"}>Baixar PNG</button></div>
      ${acoesPeca(p)}</article>`).join("")}</div>`;
  const form = $("#af-form"), el = form.elements, salvar = $("#af-salvar");
  const aviso = $("#af-aviso"), previa = $("#af-previa");
  const foco = $("#af-foco"), imagem = $("img",foco), marca = $("span",foco);
  const campos = ["titulo","sub","foto","familia","cta","estilo","cor","zoom"];
  let prova, sequencia = 0, inicio;
  const area = () => [0,1,2,3].map(i=>Number(el["a"+i].value));
  function invalidar() {
    sequencia++;
    prova = null;
    salvar.disabled = true;
    previa.replaceChildren();
    aviso.textContent = "";
    const [x,y,w,h] = area();
    Object.assign(marca.style,{left:x+"%",top:y+"%",width:w+"%",height:h+"%"});
  }
  function proteger(v) {
    v.forEach((n,i)=>el["a"+i].value=n);
    invalidar();
  }
  function inteira() {
    el.zoom.value = 100;
    proteger([0,0,100,100]);
  }
  function foto() {
    foco.hidden = !el.foto.value;
    if (!foco.hidden) imagem.src = "/api/ativos/"+encodeURIComponent(el.foto.value)+"/miniatura.webp";
  }
  function editar(id) {
    form.reset();
    el.origem.value = id;
    const p = pecas.find(item=>item.id===id);
    const d = p?.arte?.af3;
    if (d) {
      for (const k of campos) el[k].value = d[k];
      $("#af-cor").value = d.cor;
      proteger(d.area);
    } else {
      inteira();
      el.titulo.value = p?.titulo || "";
    }
    foto();
    if (d && (!el.familia.value || !el.foto.value)) aviso.textContent="Foto ou família indisponível. Revise a seleção.";
  }
  el.origem.onchange = () => editar(el.origem.value);
  el.foto.onchange = () => { inteira(); foto(); };
  $("#af-inteira").onclick = inteira;
  form.oninput = invalidar;
  $("#af-cor").oninput = e=>el.cor.value=e.target.value;
  el.cor.oninput = () => { if (el.cor.checkValidity()) $("#af-cor").value=el.cor.value; };
  function ponto(e) {
    const r = foco.getBoundingClientRect();
    return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height].map(v=>Math.min(100,Math.max(0,Math.round(v*100))));
  }
  foco.onpointerdown = e=>{ foco.setPointerCapture(e.pointerId); inicio = ponto(e); };
  foco.onpointermove = e=>{
    if (!inicio) return;
    const [x,y] = ponto(e), [u,v] = inicio;
    proteger([Math.min(u,x),Math.min(v,y),Math.abs(x-u),Math.abs(y-v)]);
  };
  foco.onlostpointercapture = ()=>{ inicio=null; };
  protegerFormulario(form,"af-preview","Compondo…",async()=>{
    invalidar();
    const seq = sequencia;
    const capa = Object.fromEntries(campos.map(k=>[k,el[k].value]));
    capa.zoom = Number(capa.zoom);
    capa.area = area();
    const origem = el.origem.value;
    try {
      const {qa,png,token} = await api("/api/af/preview",{capa,origem});
      if (seq!==sequencia) return;
      prova = {capa,origem,token};
      previa.innerHTML = `<img class="af-capa" alt="Prévia da capa" src="data:image/png;base64,${png}">
        <h3>${esc(qa.familia)} · QA ${qa.nota}/100</h3>
        <p>Foto ${Math.round(100*qa.ocupacao)}% · contraste ${qa.contraste}:1
        ${capa.cta?" · CTA "+qa.contraste_cta+":1":""}</p>
        <p>${qa.nota<90?"Para salvar, atinja 90 pontos. Reveja recorte e extensão do texto.":""}</p>`;
      salvar.disabled = qa.nota < 90;
    } catch(e) { if (seq===sequencia) aviso.textContent=e.message; }
    if (seq===sequencia) aviso.scrollIntoView({block:"center"});
  });
  salvar.onclick = ()=>acaoCritica(salvar,"af-salvar","Salvando…",async()=>{
    if (!prova) return;
    try {
      const j = await api("/api/af/salvar",prova);
      D.estado=j.estado;
      const id = j.estado.pecas.at(-1).id;
      await recarregarEstado();
      abrirAba("af");
      $(`[data-af-id="${id}"]`).scrollIntoView({block:"center"});
    } catch(e) { aviso.textContent=e.message; }
  });
  $$("[data-af-editar]",raiz).forEach(b=>b.onclick=()=>{
    editar(b.dataset.afEditar);
    form.scrollIntoView({block:"start"});
  });
  $$("[data-af-png]",raiz).forEach(b=>b.onclick=()=>acaoCritica(b,"af-png","Exportando…",async()=>{
    try {
      const {pacote} = await api("/api/pecas/exportar",{id:b.dataset.afPng});
      const svg = new DOMParser().parseFromString(pacote.arte_svg[0],"image/svg+xml");
      const a = document.createElement("a");
      a.href = svg.querySelector("image").getAttribute("href");
      a.download = pacote.arte.af3.familia+"-"+pacote.id+".png";
      a.click();
    } catch(e) { mostrarErro(e.message); }
  }));
}
