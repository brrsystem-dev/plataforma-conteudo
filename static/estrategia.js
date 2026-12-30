"use strict";

async function lerDocumento(file, pagina) {
  if (!file || !file.size || file.size > 5 * 1024 * 1024) throw Error("Escolha um PDF de até 5 MB.");
  const pdf = await import("/pdf.min.mjs");
  pdf.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";
  const tarefa = pdf.getDocument({data: await file.arrayBuffer(), isEvalSupported:false,
    useWorkerFetch:false, disableFontFace:true, stopAtErrors:true});
  try {
    const doc = await tarefa.promise;
    if (!Number.isInteger(pagina) || pagina < 1 || pagina > doc.numPages) throw Error();
    const folha = await doc.getPage(pagina);
    const texto = (await folha.getTextContent()).items.map(i => i.str).join(" ").trim();
    if (!texto) throw Error();
    return texto;
  } catch {
    throw Error("Confira a página. Use PDF com texto selecionável, sem senha. Não há OCR.");
  } finally { await tarefa.destroy(); }
}

// A leitura externa é opcional e só ocorre após clique. Nunca encaminhar sessão.
async function lerPaginaPublica(valor) {
  const url = new URL(valor);
  if (!["https://www.gov.br","https://www.caixa.gov.br"].includes(url.origin) ||
      url.username || url.password || /[?#]/.test(valor)) throw Error();
  const r = await fetch(url,{credentials:"omit",redirect:"error",referrerPolicy:"no-referrer",
    signal:AbortSignal.timeout(8000)});
  if (!r.ok || !/^text\/(html|plain)\b/i.test(r.headers.get("Content-Type") || "")) throw Error();
  const reader = r.body.getReader(), decoder = new TextDecoder();
  let texto = "", total = 0;
  try {
    while (true) {
      const {value,done} = await reader.read();
      if (done) break;
      total += value.length;
      if (total > 1000000) throw Error();
      texto += decoder.decode(value,{stream:true});
    }
    texto += decoder.decode();
  } finally { await reader.cancel(); }
  if (/^text\/html/i.test(r.headers.get("Content-Type"))) {
    // Fragmento inerte. Nunca inserir HTML da página no documento.
    const molde = document.createElement("template");
    molde.innerHTML = texto;
    const bloco = molde.content.querySelector("article,main") || molde.content;
    texto = [...bloco.querySelectorAll("p")].map(p=>p.textContent).join(" ");
  }
  texto = texto.replace(/\s+/g," ").trim();
  if (texto.length<20) throw Error();
  return texto;
}

function renderEstrategia() {
  const raiz = $("[data-painel=estrategia]");
  const pecas = D.estado.pecas.filter(p => !p.teste).reverse();
  const bloqueadas = pecas.filter(p => p.compliance?.bloqueios?.length);
  const pendentes = pecas.filter(p => p.status === "rascunho" && !p.compliance?.bloqueios?.length);
  const semanas = Object.entries(D.semanas || {});
  const campos = {nome:"Nome", profissao:"Profissão", foco:"Foco", territorio:"Área de atuação",
    nicho:"Nicho", publico:"Público", dor:"Necessidade ou dor", promessa:"Promessa editorial",
    pilares:"Pilares • um por linha"};
  const abas = ["Perfil e estratégia","Semana","Fonte","Refinar"];
  const insights = [
    ["Alta prioridade", bloqueadas.length ? `Revise ${bloqueadas.length} peça(s) bloqueada(s). ${bloqueadas[0].titulo} • ${bloqueadas[0].compliance.bloqueios[0]}` : "Nenhum bloqueio registrado nas peças reais."],
    ["Quick win", pendentes.length ? `Confira a legenda e o roteiro de “${pendentes[0].titulo}” antes da revisão.` : "Sem rascunho livre de bloqueios para revisar."],
    ["Oportunidade", semanas.length ? `Explore “${semanas[0][1][0].gancho}” na primeira semana disponível.` : "Sem semana com cinco pautas livres."]
  ];
  const campo = k => `<label>${campos[k]}<textarea required name="${k}" rows="${k==="pilares"?4:2}"
    maxlength="${k==="pilares"?500:k==="publico"?60:200}">${esc(D.estrategia[k])}</textarea></label>`;
  raiz.innerHTML = `<header class="r7-capa"><p class="eyebrow">Planejamento editorial</p>
    <h2>Da pauta ao roteiro</h2><p>Somente rascunhos. André revisa cada peça. Sem promessas garantidas ou registro profissional automático. Calendário sem aprovação, sem agendamento ou publicação automática.</p></header>
    <div class="r7-menu">${abas.map((t,i)=>`<button data-passo="${i}">${i+1} · ${t}</button>`).join("")}</div>
    <p id="r7-aviso" role="status"></p>
    <form id="r7-perfil" class="r7-bloco">
      <div class="card"><h3>Seu perfil</h3><div class="grade-2">${Object.keys(campos).slice(0,4).map(campo).join("")}</div></div>
      <div class="card"><h3>Estratégia visual</h3><p>Ao mudar público ou pilares, você atualiza Marca e Oficina. Cada pilar aceita até 60 caracteres.</p>
      <div class="grade-2">${Object.keys(campos).slice(4,8).map(campo).join("")}</div>${campo("pilares")}
      <div class="r7-pilares"></div>
      <div class="acoes"><button class="primario" type="submit">Salvar perfil e estratégia</button>
      <button type="reset">Voltar ao salvo</button><button type="button" id="r7-padrao">Restaurar padrões</button></div></div>
    </form>
    <form id="r7-semana" class="r7-bloco card"><h3>Cinco pautas para revisar</h3>
      <p>Usa a estratégia salva e as cinco primeiras pautas planejadas e livres da semana. Os códigos AF e CA indicam calendário e Bíblia. A data serve apenas para seleção. Confira a vigência das fontes.</p>
      <select aria-label="Semana editorial" name="semana">${semanas.map(([k,v])=>`<option value="${esc(k)}">${esc(k)} · a partir de ${esc(v[0].data_planejada)}</option>`).join("")}</select>
      <ol id="r7-pautas"></ol><button type="submit" class="primario" ${semanas.length?"":"disabled"}>Gerar 5 rascunhos</button></form>
    <form id="r7-fonte" class="r7-bloco card"><h3>Roteiro com fonte</h3>
      <label>Origem<select name="tipo"><option>Texto</option><option>URL</option><option>PDF</option></select></label>
      <div id="r7-pdf" class="hidden"><label>PDF local • até 5 MB<input type="file" accept=".pdf" id="r7-arquivo"></label>
      <label>Página<input type="number" min="1" id="r7-pagina" value="1"></label><button type="button" id="r7-ler">Ler página localmente</button></div>
      <p id="r7-ajuda"></p><label>Fonte ou endereço HTTPS<input name="referencia" maxlength="300" required></label>
      <button id="r7-url" class="hidden" type="button">Ler página pública</button>
      <label>Trecho autorizado • 20 a 1.500 caracteres<textarea required minlength="20" maxlength="1500" rows="6" name="trecho"></textarea></label>
      <p>O roteiro cita somente o trecho informado. Autoria, vigência e aplicação individual exigem conferência. Não inclua dados privados. Ao gerar, a referência e o trecho serão salvos no projeto.</p>
      <button type="submit" class="primario">Gerar roteiro citado</button></form>
    <form id="r7-refinar" class="r7-bloco card"><h3>Refinar título e roteiro</h3>
      <p>A revisão cria outro rascunho de roteiro. Arte, mídia, legenda e aprovações ficam no original.</p>
      <label>Peça<select name="id" required>${pecas.map(p=>`<option value="${esc(p.id)}">${esc(p.status)} · ${esc(p.titulo)}</option>`).join("")}</select></label>
      <label>Título<input name="titulo" required maxlength="200"></label>
      <label>Roteiro<textarea name="roteiro" rows="7" required maxlength="8000"></textarea></label>
      <button type="submit" ${pecas.length?"":"disabled"}>Comparar alterações</button><div id="r7-diff"></div></form>
    <section><h3>Insights da conta</h3><div class="r7-insights">${insights.map(([k,v])=>`<article class="card"><strong>${k}</strong><p>${esc(v)}</p></article>`).join("")}</div>
    <p class="meta">Leitura de pautas e pendências, sem testes do CRM. Esses registros são insuficientes para estimar alcance ou conversão.</p></section>`;
  laboratorioEditorial(raiz,pecas);
  const aviso = $("#r7-aviso");
  function abrir(i) {
    $$(".r7-bloco",raiz).forEach((el,j)=>el.classList.toggle("hidden",i!==j));
    $$("[data-passo]",raiz).forEach((el,j)=>el.setAttribute("aria-pressed",String(i===j)));
    aviso.textContent = "";
  }
  $$("[data-passo]",raiz).forEach((el,i)=>el.onclick=()=>abrir(i));
  abrir(0);
  const perfil = $("#r7-perfil");
  const chips = () => $(".r7-pilares",raiz).innerHTML = perfil.elements.pilares.value.split("\n")
    .filter(t=>t.trim()).map(t=>`<span class="status">${esc(t)}</span>`).join("");
  chips();
  perfil.elements.pilares.oninput = chips;
  perfil.onreset = () => setTimeout(chips);
  $("#r7-padrao").onclick = () => {
    for (const k of Object.keys(campos)) perfil.elements[k].value = D.padrao[k];
    chips();
    aviso.textContent = "Padrões restaurados no formulário. Salve para aplicar.";
  };
  const pilares = D.estrategia.pilares.split("\n").map(t=>t.trim()).filter(Boolean);
  const semana = $("#r7-semana").elements.semana;
  semana.onchange = () => $("#r7-pautas").innerHTML = (D.semanas[semana.value]||[]).map((x,i)=>
    `<li><strong>${esc(x.gancho)}</strong><br>${esc(x.id)} + ${esc(x.apoio)} · ${esc(x.formato)} · ${esc(pilares[i % pilares.length])}</li>`).join("") || "Sem cinco pautas disponíveis.";
  semana.onchange();
  const fonte = $("#r7-fonte").elements;
  let paginaLida = "";
  function limpar() {
    paginaLida = fonte.trecho.value = fonte.referencia.value = "";
  }
  fonte.tipo.onchange = () => {
    limpar();
    const pdf = fonte.tipo.value==="PDF";
    fonte.referencia.readOnly = pdf;
    $("#r7-url").classList.toggle("hidden",fonte.tipo.value!=="URL");
    $("#r7-pdf").classList.toggle("hidden",!pdf);
    $("#r7-ajuda").textContent = pdf ? "PDF com texto, sem OCR. Revise o trecho extraído da página." :
      fonte.tipo.value==="URL" ? "Use HTTPS sem parâmetros. Para www.gov.br e www.caixa.gov.br, o botão consulta a página sem login se o site permitir (até 1 MB). Para outros sites ou falha de leitura, cole o trecho." : "Identifique o documento e cole o trecho.";
  };
  fonte.tipo.onchange();
  fonte.referencia.oninput = () => {
    if (fonte.tipo.value==="URL") fonte.trecho.value="";
  };
  $("#r7-url").onclick = e => acaoCritica(e.currentTarget,"url","Consultando…",async()=>{
    const ref = fonte.referencia.value;
    try {
      const texto = await lerPaginaPublica(ref);
      if (ref !== fonte.referencia.value || fonte.tipo.value!=="URL") return;
      fonte.trecho.value = texto.slice(0,1500);
      aviso.textContent = "Revise a extração dos primeiros 1.500 caracteres antes de gerar.";
    } catch {
      aviso.textContent = "Leitura indisponível. Cole um trecho autorizado e mantenha a URL para citação.";
    }
  });
  $("#r7-arquivo").onchange = $("#r7-pagina").oninput = limpar;
  $("#r7-ler").onclick = e => acaoCritica(e.currentTarget,"pdf","Lendo…",async()=>{
    limpar();
    try {
      const file = $("#r7-arquivo").files[0], n = Number($("#r7-pagina").value);
      const texto = await lerDocumento(file,n);
      if (file!==$("#r7-arquivo").files[0] || n!==Number($("#r7-pagina").value) || fonte.tipo.value!=="PDF") return;
      paginaLida = texto;
      fonte.trecho.value = texto.slice(0,1500);
      fonte.referencia.value = file.name+" • pág. "+n;
      aviso.textContent = texto.length>1500?"Trecho limitado aos primeiros 1.500 caracteres.":"Página lida localmente.";
    } catch(err) { aviso.textContent=err.message; }
  });
  const ref = $("#r7-refinar"), diff = $("#r7-diff");
  ref.elements.id.onchange = () => {
    const p = pecas.find(x=>x.id===ref.elements.id.value);
    ref.elements.titulo.value = p?.titulo || "";
    ref.elements.roteiro.value = p?.roteiro || p?.legenda || "";
    diff.replaceChildren();
  };
  ref.elements.id.onchange();
  ref.oninput = () => diff.replaceChildren();
  async function salvar(acao,dados) {
    aviso.textContent = "";
    try {
      if (dados.tipo==="PDF" && !paginaLida.includes(dados.trecho)) throw Error("Use um trecho literal da página lida.");
      const j = await api("/api/estrategia/"+acao,dados);
      if (acao==="preview") {
        if (Object.entries(dados).some(([k,v])=>ref.elements[k].value !== v)) return;
        diff.innerHTML = `<div class="grade-2">${[j.antes,j.depois].map((p,i)=>`<article><h4>${i?"Proposta":"Original"}</h4><strong>${esc(p.titulo)}</strong><p>${esc(p.roteiro)}</p></article>`).join("")}</div>
          <button type="button" class="primario">Confirmar novo rascunho</button>`;
        $("button",diff).onclick = e=>acaoCritica(e.currentTarget,"refinar","Salvando…",()=>salvar("refinar",{...dados,token:j.token,confirmar:true}));
        return;
      }
      D.estado = j.estado;
      await recarregarEstado();
      abrirAba("estrategia");
      const itens = j.estado.pecas.slice(acao==="semana"?-5:-1);
      $("#r7-aviso").innerHTML = acao==="perfil"?"Perfil e estratégia salvos.":
        "Rascunhos para revisão"+itens.map(p=>`<details><summary>${esc(p.titulo)}</summary><p>${esc(p.roteiro)}</p><p>${esc(p.direcao)}</p><button data-detalhe="${esc(p.id)}">Ver peça</button></details>`).join("");
    } catch(err) { aviso.textContent=err.message; aviso.scrollIntoView({block:"center"}); }
  }
  for (const acao of ["perfil","semana","fonte","refinar"]) {
    const form = $("#r7-"+acao);
    protegerFormulario(form,"r7-"+acao,"Aguarde…",()=>salvar(acao==="refinar"?"preview":acao,Object.fromEntries(new FormData(form))));
  }
}

function laboratorioEditorial(raiz,pecas) {
  const lab = D.laboratorio;
  if(!lab) return;
  const box=document.createElement("details");
  box.className="card";
  const campo=(nome,rotulo,lista)=>`<label>${rotulo}<select name="${nome}">${lista.map(x=>`<option>${esc(x)}</option>`).join("")}</select></label>`;
  const gerados=pecas.filter(p=>p.motor==="local-v1");
  box.innerHTML=`<summary>Laboratório de campanhas</summary>
    <p>Regras locais e referências da Bíblia. Confira as fontes e a vigência antes de usar.</p>
    <form id="campanha-local" class="grade-2">
    ${campo("tema","Decisão de compra",lab.temas)}
    ${campo("publico","Para quem",lab.publicos)}
    ${campo("formato","Formato",lab.formatos)}
    <label>Abertura<select name="estilo"><option value="">Preferida · ${esc(lab.sugestao)}</option>
    <option value="pergunta">Pergunta</option><option value="exemplo">Exemplo</option></select></label>
    <button class="primario" type="submit">Criar rascunho</button>
    <button type="button" id="comparar-campanha">Comparar duas opções</button></form>
    <div class="grade-2" id="alternativas-campanha"></div>
    <p role="status" class="resultado-lab"></p>
    <p class="meta">Cada escolha conta uma vez na sugestão de abertura. Não aprova a peça.</p>
    ${gerados.map(p=>`<article><h4>${esc(p.titulo)} · ${esc(p.formato)}</h4>
    <p>${esc(p.roteiro).replaceAll("\n","<br>")}</p>
    <p class="meta">${p.referencias.map(esc).join(" · ")}</p>
    <button data-detalhe="${esc(p.id)}">Revisar</button>
    <button data-preferencia="${esc(p.id)}">${D.estado.preferencias_editoriais?.[p.id]?"Esquecer preferência":"Preferir esta abertura"}</button></article>`).join("")}`;
  raiz.querySelector("header").after(box);
  async function executar(rota,dados) {
    try {
      await api("/api/estrategia/"+rota,dados);
      await recarregarEstado();
      $("#campanha-local").closest("details").open=true;
      $(".resultado-lab").textContent=rota==="campanha"?"Rascunho salvo.":"Preferência atualizada.";
    } catch(e) { $(".resultado-lab",box).textContent=e.message; }
  }
  protegerFormulario($("form",box),"campanha","Criando…",e=>executar("campanha",Object.fromEntries(new FormData(e.target))));
  const comparar=$("#comparar-campanha",box), area=$("#alternativas-campanha",box);
  const form=$("#campanha-local",box);
  form.oninput=()=>area.replaceChildren();
  comparar.onclick=()=>acaoCritica(comparar,"comparar","Preparando…",async()=>{
    const dados=Object.fromEntries(new FormData(form));
    try{
      const {opcoes}=await api("/api/estrategia/comparar",dados);
      if(JSON.stringify(dados)!==JSON.stringify(Object.fromEntries(new FormData(form))))return;
      area.innerHTML=opcoes.map((p,i)=>`<article class="card"><h4>Opção ${i?"B":"A"}</h4>
        <p>${esc(p.roteiro).replaceAll("\n","<br>")}</p>
        <button type="button">Salvar esta opção como rascunho</button></article>`).join("");
      $$("button",area).forEach((b,i)=>b.onclick=()=>acaoCritica(b,"campanha","Salvando…",
        ()=>executar("campanha",{...dados,estilo:opcoes[i].estilo})));
    }catch(e){$(".resultado-lab",box).textContent=e.message;}
  });
  for(const b of $$("[data-preferencia]",box)) b.onclick=()=>{
    const p=gerados.find(x=>x.id===b.dataset.preferencia);
    return acaoCritica(b,"pref","Salvando…",()=>executar("preferencia",{id:p.id,versao:p.versao,usar:!D.estado.preferencias_editoriais?.[p.id]}));
  };
}
