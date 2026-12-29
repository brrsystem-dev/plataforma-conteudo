"use strict";
let D = null;
const $ = (s, r=document) => r.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

async function api(path, body) {
  const r = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json","X-CSRF":D?.csrf||""}, body:JSON.stringify(body)});
  const j = await r.json().catch(()=>({}));
  if (!r.ok) throw new Error(j.error || "Falha na solicitação.");
  return j;
}

async function carregar() {
  const r = await fetch("/api/state");
  if (r.status === 401) { $("#login").classList.remove("hidden"); return; }
  D = await r.json();
  $("#login").classList.add("hidden");
  $("#app").classList.remove("hidden");
  $("#usuario").textContent = D.usuario || ""; $("#persistencia").textContent = D.persistencia === "postgres" ? "Postgres" : "SQLite local";
  $("#conflitos").innerHTML = "<strong>Regras vigentes e conflitos sinalizados</strong><ul>" +
    D.conflitos.map(c=>`<li>${esc(c)}</li>`).join("") + "</ul>";
  renderTudo();
}

const errosLogin = {"nao-autorizado":"Este Gmail não está autorizado.", login:"Não foi possível concluir o login Google. Tente novamente.", tentativas:"Muitas tentativas. Aguarde 10 minutos."};
const erroLogin = new URLSearchParams(location.search).get("erro");
if (erroLogin) $("#login-erro").textContent = errosLogin[erroLogin] || errosLogin.login;

$("#logout").addEventListener("click", async () => {
  await api("/api/logout", {}).catch(()=>{});
  location.href = "/";
});

$("#nav").addEventListener("click", e => {
  const b = e.target.closest("button[data-aba]"); if (!b) return;
  document.querySelectorAll("#nav button").forEach(x=>x.classList.toggle("ativa", x===b));
  document.querySelectorAll("[data-painel]").forEach(p=>p.classList.toggle("hidden", p.dataset.painel!==b.dataset.aba));
});

function cardPeca(p) {
  return `<article class="card"><h3>${esc(p.titulo)}</h3>
    <div class="meta">${esc(p.data)} · ${esc(p.formato)} · ${esc(p.status)} · origem ${esc(p.origem)}</div>
    ${p.ativo?`<div class="meta">Ativo: ${esc(p.ativo)}</div>`:""}
    ${p.cta?`<span class="cta">${esc(p.cta)}</span>`:""}
    <div style="margin-top:10px"><button data-status="${esc(p.id)}">Aprovar</button></div></article>`;
}

function renderHoje() {
  const cal = D.base.calendario_janeiro, pecas = D.estado.pecas;
  $("[data-painel=hoje]").innerHTML = `<h2>Hoje</h2>
    <p>Semana de abertura 4 a 10/01/2027. Publicar só com aprovação e material do CTA pronto.</p>
    <div class="grade">${cal.map(c=>`<article class="card"><h3>${esc(c.titulo)}</h3>
      <div class="meta">${esc(c.data)} · ${esc(c.formato)}</div><span class="cta">${esc(c.cta)}</span>
      <div style="margin-top:10px"><button data-usar='${esc(JSON.stringify(c))}'>Usar na peça</button></div></article>`).join("")}</div>
    <h2>Placar</h2><p>${pecas.length} peça(s) · ${pecas.filter(p=>p.status==="aprovada").length} aprovada(s) ·
    ${D.estado.conversas.length} conversa(s). Métrica que importa: conversa qualificada, visita, proposta e venda.</p>
    <h2>Imóvel da semana</h2><p>${D.estado.imovel_semana ? esc(JSON.stringify(D.estado.imovel_semana)) :
      "Vazio. Preencher só com imóvel autorizado e tabela vigente; sem isso, peça educativa."}</p>`;
}

function renderCriar() {
  $("[data-painel=criar]").innerHTML = `<h2>Criar</h2>
    <p>Miniesteira 0 a 7: atração, apresentação, conexão, compromisso, produto ou prova, conta e CTA único, indicação, pós-post. Peça limpa, cor livre, um fato por slide.</p>
    <form id="form-peca"><label>Título<input name="titulo" required maxlength="200"></label>
    <label>Formato<select name="formato"><option>Reel</option><option>Carrossel</option><option>Story</option><option>Estático</option></select></label>
    <label>Palavra-chave CTA<input name="cta" maxlength="30" placeholder="CONTA"></label>
    <label>Data<input name="data" type="date"></label>
    <label>Ativo da galeria<input name="ativo" maxlength="200"></label>
    <label>Legenda<textarea name="legenda" rows="5" maxlength="2000"></textarea></label>
    <button>Salvar rascunho</button> <span id="criar-msg"></span></form>
    <h2>Minhas peças</h2><div class="grade">${D.estado.pecas.map(cardPeca).join("") || "<p>Nenhuma peça ainda.</p>"}</div>`;
  $("#form-peca").addEventListener("submit", async e => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    const j = await api("/api/pecas", f); D.estado = j.estado; renderTudo();
  });
}

function renderConversas() {
  $("[data-painel=conversas]").innerHTML = `<h2>Conversas</h2>
    <p>Recepção, qualificação, simulação, seleção, visita, negociação, venda e pós-venda. Sem documento sensível em comentário.</p>
    <form id="form-conversa"><label>Nome<input name="nome" maxlength="120"></label>
    <label>Palavra-chave<input name="palavra_chave" maxlength="30"></label>
    <label>Etapa<select name="etapa"><option>recepcao</option><option>qualificacao</option><option>simulacao</option>
    <option>selecao</option><option>visita</option><option>negociacao</option><option>venda</option><option>pos-venda</option></select></label>
    <label>Próximo retorno<input name="proximo_retorno" type="date"></label>
    <button>Registrar</button></form>
    <table><tr><th>Nome</th><th>Palavra</th><th>Etapa</th><th>Retorno</th></tr>
    ${D.estado.conversas.map(c=>`<tr><td>${esc(c.nome)}</td><td>${esc(c.palavra_chave)}</td><td>${esc(c.etapa)}</td><td>${esc(c.proximo_retorno)}</td></tr>`).join("")}</table>`;
  $("#form-conversa").addEventListener("submit", async e => {
    e.preventDefault();
    const j = await api("/api/conversas", Object.fromEntries(new FormData(e.target)));
    D.estado = j.estado; renderTudo();
  });
}

function renderBiblioteca() {
  $("[data-painel=biblioteca]").innerHTML = `<h2>Biblioteca</h2>
    <p>Séries: Entra. Eu te mostro a conta · Entra. Eu te mostro o apê · cidade e rotina · Vamos falar a verdade · Antes de assinar · Cabe no seu bolso.</p>
    <div class="grade">${D.estado.pecas.map(cardPeca).join("") || "<p>Peças salvas aparecem aqui.</p>"}</div>`;
}

function renderImagens() {
  const g = D.base.galeria, cats = [...new Set(g.map(x=>x.categoria))];
  $("[data-painel=imagens]").innerHTML = `<h2>Imagens (${g.length} referências)</h2>
    <p>Referência aos ativos existentes, sem copiar imagem privada de terceiro. Família exata sem selo e nunca caso real; avatar identificado.</p>
    <div class="filtros"><select id="f-cat"><option value="">Todas as categorias</option>
    ${cats.map(c=>`<option>${esc(c)}</option>`).join("")}</select>
    <input id="f-busca" placeholder="Buscar arquivo"></div><div class="grade" id="galeria"></div>`;
  const desenha = () => {
    const cat = $("#f-cat").value, q = $("#f-busca").value.toLowerCase();
    $("#galeria").innerHTML = g.filter(x=>(!cat||x.categoria===cat) && x.arquivo.toLowerCase().includes(q))
      .slice(0,120).map(x=>`<article class="card"><h3>${esc(x.arquivo)}</h3>
      <div class="meta">${esc(x.categoria)}<br>${esc(x.referencia)}</div>
      <div style="margin-top:10px"><button data-ativo="${esc(x.arquivo)}">Usar na peça</button></div></article>`).join("");
  };
  $("#f-cat").addEventListener("change", desenha);
  $("#f-busca").addEventListener("input", desenha);
  desenha();
}

function renderAgencia() {
  const e = D.base.esteira, b = D.base.biblia;
  $("[data-painel=agencia]").innerHTML = `<h2>Agência 360</h2>
    <p>Esteira de 90 dias: janeiro atração, fevereiro confiança, março conversão. Bíblia é banco de opções, não obrigação. Adaptar cada item à miniesteira e às regras vigentes.</p>
    <h3>Esteira (${e.length})</h3>
    <div class="filtros"><select id="f-fase"><option value="">Todas as fases</option><option>Atração</option><option>Confiança</option><option>Conversão</option></select>
    <select id="f-formato"><option value="">Todos os formatos</option><option>Reels</option><option>Carrosséis</option><option>Estáticos</option></select>
    <input id="f-q" placeholder="Buscar gancho, CTA, objetivo"></div>
    <div class="grade" id="esteira"></div>
    <h3>Bíblia 2027 (${b.length} opções)</h3>
    <div class="filtros"><select id="b-fonte"><option value="">Presencial e faceless</option><option>presencial</option><option>faceless</option></select>
    <select id="b-formato"><option value="">Todos</option><option>Carrosseis</option><option>Estaticos</option><option>Reels</option><option>Stories</option></select>
    <input id="b-q" placeholder="Buscar tema ou gancho"></div>
    <div class="grade" id="biblia"></div>`;
  const desenhaEsteira = () => {
    const fase=$("#f-fase").value, fmt=$("#f-formato").value, q=$("#f-q").value.toLowerCase();
    $("#esteira").innerHTML = e.filter(x=>(!fase||x.Fase===fase)&&(!fmt||x.Formato===fmt)&&
      JSON.stringify(x).toLowerCase().includes(q)).slice(0,90).map(x=>`<article class="card">
      <h3>${esc(x.Gancho||x["Conteúdo"]||x.ID)}</h3><div class="meta">${esc(x.Data)} · ${esc(x.Formato)} · ${esc(x.Fase)} · ${esc(x.Objetivo)}</div>
      <p>${esc((x["Conteúdo"]||"").slice(0,220))}</p><span class="cta">${esc(x.CTA||"")}</span>
      <div style="margin-top:10px"><button data-usar='${esc(JSON.stringify({titulo:x.Gancho||"",formato:x.Formato||"",cta:"",data:"",origem:"esteira-90"}))}'>Usar na peça</button></div></article>`).join("");
  };
  const desenhaBiblia = () => {
    const fonte=$("#b-fonte").value, fmt=$("#b-formato").value, q=$("#b-q").value.toLowerCase();
    $("#biblia").innerHTML = b.filter(x=>(!fonte||x._fonte===fonte)&&(!fmt||x._formato===fmt)&&
      JSON.stringify(x).toLowerCase().includes(q)).slice(0,60).map(x=>`<article class="card">
      <h3>${esc(x["Gancho / capa"]||x.Tema||x.ID)}</h3>
      <div class="meta">${esc(x._fonte)} · ${esc(x._formato)} · ${esc(x.Tema||"")} · ${esc(x.Objetivo||"")}</div>
      <p>${esc((x["Legenda pronta"]||"").slice(0,220))}</p>
      <div style="margin-top:10px"><button data-usar='${esc(JSON.stringify({titulo:x["Gancho / capa"]||x.Tema||"",formato:x._formato,cta:x.CTA||"",origem:"biblia-"+x._fonte}))}'>Usar na peça</button></div></article>`).join("");
  };
  ["f-fase","f-formato"].forEach(id=>$("#"+id).addEventListener("change",desenhaEsteira));
  $("#f-q").addEventListener("input",desenhaEsteira);
  ["b-fonte","b-formato"].forEach(id=>$("#"+id).addEventListener("change",desenhaBiblia));
  $("#b-q").addEventListener("input",desenhaBiblia);
  desenhaEsteira(); desenhaBiblia();
}

function renderTudo(){ renderHoje(); renderCriar(); renderConversas(); renderBiblioteca(); renderImagens(); renderAgencia(); }

document.addEventListener("click", async e => {
  const usar = e.target.closest("[data-usar]");
  if (usar) {
    const dados = JSON.parse(usar.dataset.usar);
    const j = await api("/api/pecas", {titulo:dados.titulo, formato:dados.formato, cta:dados.cta||"",
      data:dados.data||"", origem:dados.origem||"calendario-janeiro"});
    D.estado = j.estado; renderTudo(); alert("Rascunho criado em Criar/Biblioteca.");
  }
  const aprovar = e.target.closest("[data-status]");
  if (aprovar) {
    const j = await api("/api/pecas/status", {id:aprovar.dataset.status, status:"aprovada"});
    D.estado = j.estado; renderTudo();
  }
  const ativo = e.target.closest("[data-ativo]");
  if (ativo) alert("Ativo selecionado: " + ativo.dataset.ativo + ". Cole o nome no campo Ativo em Criar.");
});

carregar();
