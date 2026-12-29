"use strict";
let D = null, abaAtual = "hoje", detalheId = "";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g,
  c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const titulos = { hoje: "Hoje", criar: "Criar", calendario: "Calendário",
  biblioteca: "Biblioteca", imagens: "Imagens", conversas: "Conversas",
  agencia: "Agência 360", resultados: "Resultados", marca: "Marca",
  compliance: "Compliance" };

function mostrarErro(msg) {
  const e = $("#erro-global");
  e.textContent = msg;
  e.classList.toggle("hidden", !msg);
}
async function api(path, body) {
  const r = await fetch(path, { method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRF": D?.csrf || "" },
    body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((j.bloqueios || [j.error]).filter(Boolean).join(" ") ||
    "Falha na solicitação.");
  return j;
}
async function carregar() {
  try {
    const r = await fetch("/api/state");
    $("#carregando").classList.add("hidden");
    if (r.status === 401) { $("#login").classList.remove("hidden"); return; }
    if (!r.ok) throw new Error("Não foi possível carregar a plataforma.");
    D = await r.json();
    $("#login").classList.add("hidden");
    $("#app").classList.remove("hidden");
    $("#usuario").textContent = D.usuario || "";
    $("#persistencia").textContent = D.infraestrutura_pendente
      ? "Infraestrutura pendente" : "Postgres conectado";
    const aviso = $("#infra-aviso");
    aviso.textContent = D.aviso_infraestrutura || "";
    aviso.classList.toggle("hidden", !D.aviso_infraestrutura);
    renderTudo();
  } catch (err) {
    $("#carregando").classList.add("hidden");
    $("#login").classList.remove("hidden");
    $("#login-erro").textContent = err.message;
  }
}
const errosLogin = { "nao-autorizado": "Este Gmail não está autorizado.",
  login: "Não foi possível concluir o login Google. Tente novamente.",
  tentativas: "Muitas tentativas. Aguarde 10 minutos." };
const erroLogin = new URLSearchParams(location.search).get("erro");
if (erroLogin) $("#login-erro").textContent = errosLogin[erroLogin] || errosLogin.login;
$("#logout").addEventListener("click", async () => {
  await api("/api/logout", {}).catch(() => {});
  location.href = "/";
});
$("#recolher").addEventListener("click", () => {
  const recolhido = $("#app").classList.toggle("recolhido");
  $("#recolher").textContent = recolhido ? "›" : "‹";
  $("#recolher").setAttribute("aria-expanded", String(!recolhido));
  $("#recolher").setAttribute("aria-label", recolhido ? "Expandir menu" : "Recolher menu");
});
function abrirAba(aba) {
  abaAtual = aba;
  $$("#nav button").forEach(x => x.classList.toggle("ativa", x.dataset.aba === aba));
  $$("[data-painel]").forEach(p => p.classList.toggle("hidden", p.dataset.painel !== aba));
  $("#titulo-area").textContent = titulos[aba] || aba;
  const ativa = $("#nav button.ativa");
  if (ativa) ativa.scrollIntoView({ block: "nearest", inline: "nearest" });
  window.scrollTo({ top: 0, behavior: "smooth" });
}
$("#nav").addEventListener("click", e => {
  const b = e.target.closest("button[data-aba]");
  if (b) abrirAba(b.dataset.aba);
});

const rotuloStatus = p => p.teste ? "teste · rascunho" :
  (p.validacao ? "validação · " : "") + (p.status || "rascunho");
const aprovada = p => p.status === "aprovada" && p.aprovado_por && p.aprovacao_hash;
const vazio = (titulo, texto) =>
  `<div class="vazio"><h3>${esc(titulo)}</h3><p>${esc(texto)}</p></div>`;
function indiceAtivo(nome) { return D.base.galeria.findIndex(x => x.arquivo === nome); }

function previewPeca(p, grande = false) {
  if (p.paginas && p.paginas.length) {
    return `<div class="preview ${grande ? "grande" : ""}">
      <img src="/api/pecas/${esc(p.id)}/arte/0.svg" loading="lazy"
        alt="Arte da capa de ${esc(p.titulo)}, resolução ${esc((p.arte || {}).resolucao || "1080x1350")}">
      <small>${esc(p.formato || "Não informado")} · ${p.paginas.length} páginas ·
      arte 1080x1350 pronta para conferência</small></div>`;
  }
  const idx = indiceAtivo(p.ativo);
  const sincronizado = (D.estado.ativos || []).find(a => a.arquivo === p.ativo);
  const img = sincronizado
    ? `<img src="/api/ativos/${esc(sincronizado.id)}/miniatura.webp" loading="lazy"
        alt="Miniatura WebP privada de ${esc(p.ativo)}">`
    : idx >= 0
    ? `<img src="/api/imagens/${idx}/miniatura.svg" loading="lazy"
        alt="Miniatura autenticada honesta do ativo ${esc(p.ativo)}; original privado ainda não sincronizado">`
    : "";
  return `<div class="preview ${grande ? "grande" : ""}">${img}
    <small>${esc(p.formato || "Não informado")}</small>
    <strong>${esc(p.titulo)}</strong>
    ${p.cta ? `<span class="cta">${esc(p.cta)}</span>` : ""}</div>`;
}

function acoesPeca(p) {
  return `<div class="acoes">
    <button data-detalhe="${esc(p.id)}">Detalhe</button>
    ${aprovada(p) ? "" : `<button data-status="aprovada" data-id="${esc(p.id)}">Aprovar</button>`}
    ${p.status === "aprovada" ? `<button data-status="rascunho" data-id="${esc(p.id)}">Voltar a rascunho</button>` : ""}
    <button data-exportar="${esc(p.id)}" ${aprovada(p) ? "" : "disabled"}
      title="Exportar só peça aprovada pelo Andre">Exportar</button>
  </div><p class="regra">Exportar só peça aprovada pelo Andre. Rascunho fica bloqueado.</p>`;
}
function cardPeca(p) {
  return `<article class="card">${previewPeca(p)}<h3>${esc(p.titulo)}</h3>
    <div class="meta"><span class="status">${esc(rotuloStatus(p))}</span> ·
    ${esc(p.data || "sem data")} · ${esc(p.formato || "Não informado")} ·
    palavra ${esc(p.cta || "não informada")} · origem ${esc(p.origem || "manual")} ·
    versão ${esc(p.versao || 1)}</div>
    ${p.ativo ? `<div class="meta">Ativo: ${esc(p.ativo)}</div>` : ""}
    ${acoesPeca(p)}</article>`;
}
function blocoCompliance(p) {
  const c = p.compliance || { bloqueios: [], alertas: [], score_editorial: 0 };
  if (c.bloqueios && c.bloqueios.length)
    return `<div class="bloqueios"><strong>Compliance bloqueou:</strong>
      <ul>${c.bloqueios.map(b => `<li>${esc(b)}</li>`).join("")}</ul></div>`;
  return `<div class="ok-box"><strong>Compliance sem bloqueio.</strong>
    Score editorial ${esc(c.score_editorial)} (heurística, não previsão de alcance).
    ${c.alertas && c.alertas.length ? `<br>Alertas: ${c.alertas.map(esc).join(" ")}` : ""}</div>`;
}
function detalhePeca(p) {
  const copy = p.copy || {}, pos = p.pos_post || {}, briefing = p.briefing || {},
    estrategia = p.estrategia || {};
  const arte = (p.paginas || []).map((pg, i) =>
    `<figure><img src="/api/pecas/${esc(p.id)}/arte/${i}.svg" loading="lazy"
      alt="Página ${i + 1} da arte: ${esc(pg.titulo)}">
      <figcaption>Página ${i + 1}/${p.paginas.length} · ${esc((p.arte || {}).resolucao || "1080x1350")}</figcaption></figure>`).join("");
  const historico = (p.historico || []).map(h =>
    `<li>Versão ${esc(h.versao)} <button data-restaurar="${esc(p.id)}" data-versao="${esc(h.versao)}">Restaurar como nova versão</button></li>`).join("");
  return `<section class="card"><p class="eyebrow">Detalhe da peça · versão ${esc(p.versao || 1)}</p>
    ${previewPeca(p, true)}<h3>${esc(p.titulo)}</h3>
    <p><span class="status">${esc(rotuloStatus(p))}</span> · ${esc(p.data || "sem data")} ·
    ${esc(p.formato || "Não informado")} · palavra ${esc(p.cta || "não informada")}</p>
    ${blocoCompliance(p)}
    ${arte ? `<h4>Arte completa</h4><div class="arte-paginas">${arte}</div>
      <div class="ok-box"><strong>Qualidade campeã sem retrabalho</strong>
      <ul class="checklist">${((p.arte || {}).qualidade ||
        ["Capa legível em miniatura", "Um fato por página", "Contraste e margem segura",
         "CTA único no fechamento", "Sem promessa ou número sem fonte"])
        .map(q => `<li class="feito">${esc(q)}</li>`).join("")}</ul>
      <p class="regra">Detalhe mostra todas as páginas em 1080x1350. Exportação continua
      bloqueada enquanto a peça estiver em rascunho.</p></div>` : ""}
    <h4>Briefing</h4><p>${esc(briefing.objetivo || "Não preenchido")}<br>
      <span class="meta">Público: ${esc(briefing.publico || "não informado")} ·
      Dor: ${esc(briefing.dor || "não informada")}</span></p>
    <h4>Estratégia</h4><p>${esc(estrategia.serie || "Sem série")} ·
      ${esc(estrategia.pilar || "sem pilar")} · ${esc(estrategia.etapa || "sem etapa")}<br>
      <span class="meta">Métrica: ${esc(estrategia.metrica || "não definida")}</span></p>
    <h4>Referências</h4><p>${(p.referencias || []).map(esc).join("<br>") || "Nenhuma referência registrada."}</p>
    <h4>Roteiro</h4><p>${esc(p.roteiro || p.direcao || "Roteiro ainda não preenchido.").replace(/\n/g, "<br>")}</p>
    <h4>Ativos vinculados</h4><p>${(p.ativos_vinculados || []).map(esc).join(", ") || "Arte tipográfica, sem foto vinculada."}</p>
    <h4>Legenda</h4><p>${esc(copy.legenda || p.legenda || "Legenda ainda não preenchida.")}</p>
    <p class="meta">${(copy.hashtags || []).map(esc).join(" ")}</p>
    <h4>Comentário fixado</h4><p>${esc(copy.comentario_fixado || "Não preenchido.")}</p>
    <h4>Pós-post</h4><p>Material: ${esc(pos.material || "não preparado")}<br>
      Resposta rápida: ${esc(pos.resposta_rapida || "não preparada")}</p>
    <ol>${(pos.perguntas || []).map(q => `<li>${esc(q)}</li>`).join("")}</ol>
    ${historico ? `<h4>Histórico de versões</h4><ul>${historico}</ul>` : ""}
    ${acoesPeca(p)}</section>`;
}
function somaMetricas(campo) {
  const vals = Object.values(D.estado.metricas || {});
  if (!vals.length) return "—";
  const total = vals.reduce((a, m) => a + Number(m[campo] || 0), 0);
  return total || "—";
}
const numeroOuTraco = n => n ? n : "—";

function renderHoje() {
  const cal = D.base.calendario_janeiro, pecas = D.estado.pecas;
  const p2 = pecas.find(p => p.id === "p2-001");
  const conversas = D.estado.conversas;
  const etapasP2 = p2 ? [
    ["Briefing e estratégia salvos", !!(p2.briefing || {}).objetivo],
    ["Roteiro de 6 páginas editável", (p2.paginas || []).length === 6],
    ["Arte determinística 1080x1350", (p2.paginas || []).length === 6],
    ["Legenda, CTA SIMULAR e pós-post prontos", !!(p2.copy || {}).legenda],
    ["Compliance sem bloqueio", !(p2.compliance || {}).bloqueios?.length],
    ["Aprovação do Andre", aprovada(p2)],
    ["Exportação liberada", !!p2.exportavel],
  ] : [];
  $("[data-painel=hoje]").innerHTML = `
  <div class="hero">
    <section class="hero-main"><p class="eyebrow">Seu dia, André</p>
      <h1>O que precisa avançar para vender hoje?</h1>
      <p>Estúdio criativo, calendário, conversas e prova comercial em uma mesa só.
      Sem número inventado, sem publicação sem sua aprovação.</p>
      <div class="acoes"><button class="primario" data-ir="criar">Criar peça</button>
      <button data-ir="conversas">Conversas</button>
      <button data-criar-teste>Peça de teste de persistência</button></div>
    </section>
    <section class="hero-side"><p class="eyebrow">Prioridade nº 1</p>
      <h2>Primeira peça completa</h2>
      ${p2 ? `<p><strong>${esc(p2.titulo)}</strong><br>
        <span class="status">${esc(rotuloStatus(p2))}</span> Carrossel de 6 páginas,
        CTA ${esc(p2.cta)}. Exportação bloqueada até sua aprovação.</p>
        <ul class="checklist">${etapasP2.map(([t, feito]) =>
          `<li class="${feito ? "feito" : ""}">${esc(t)}</li>`).join("")}</ul>
        <div class="acoes"><button class="primario" data-detalhe="p2-001">Abrir no estúdio</button></div>`
      : `<p>Carregue a peça de validação P2-001, carrossel educativo
        “Comprar um apê começa antes da visita”, CTA SIMULAR, sem número financeiro
        e sem imóvel. Ela nasce em rascunho, com exportação bloqueada.</p>
        <div class="acoes"><button class="primario" data-p2>Carregar peça P2-001</button></div>`}
    </section>
  </div>
  <div class="kpi-grade">
    <div class="kpi"><strong>${numeroOuTraco(conversas.length)}</strong><span>Conversas registradas</span></div>
    <div class="kpi"><strong>${somaMetricas("qualificados")}</strong><span>Conversas qualificadas</span></div>
    <div class="kpi"><strong>${somaMetricas("visitas")}</strong><span>Visitas</span></div>
    <div class="kpi"><strong>${somaMetricas("vendas")}</strong><span>Vendas</span></div>
  </div>
  <p class="regra">Traço significa ainda sem medição registrada. Sem número inventado.</p>
  <div class="secao-cabeca"><div><h2>Semana de abertura</h2>
    <p>4 a 10/01/2027 · planejamento em rascunho. Planejamento não é aprovação.</p></div>
    <button data-ir="calendario">Calendário completo</button></div>
  <div class="grade">${cal.map(c => {
    const p = pecas.find(x => x.titulo === c.titulo && x.data === c.data);
    return `<article class="card"><div class="preview"><small>${esc(c.formato)}</small>
      <strong>${esc(c.titulo)}</strong><span class="cta">${esc(c.cta)}</span></div>
      <div class="meta"><span class="status">${esc(p ? rotuloStatus(p) : "planejada · rascunho")}</span>
      · ${esc(c.data)} · palavra ${esc(c.cta)}</div></article>`;
  }).join("")}</div>`;
}

function renderCriar() {
  const detalhe = D.estado.pecas.find(p => p.id === detalheId);
  $("[data-painel=criar]").innerHTML = `
  <p class="eyebrow">Estúdio criativo</p><h2>Da ideia à peça aprovada</h2>
  <p>Fluxo completo: briefing, estratégia, referências, roteiro, ativos, arte,
  copy, pós-post, compliance, versionamento, aprovação e exportação.
  Peça limpa, cor livre, um fato por página. Mudança substancial invalida aprovação.</p>
  <div class="etapas">${["1 Briefing", "2 Estratégia", "3 Referências", "4 Roteiro",
    "5 Ativos", "6 Arte", "7 Copy", "8 Pós-post", "9 Compliance", "10 Aprovação"]
    .map((e, i) => `<div class="etapa ${i === 0 ? "ativa" : ""}">${e}</div>`).join("")}</div>
  <div class="acoes"><button class="primario" data-p2>Carregar peça de validação P2-001</button></div>
  <form id="form-peca" class="card"><h3>Nova peça</h3><div class="form-grade">
    <label class="inteiro">Título<input name="titulo" required maxlength="200"
      placeholder="Entra. Eu te mostro a conta."></label>
    <label>Formato<select name="formato"><option>Reel</option><option>Carrossel</option>
      <option>Story</option><option>Estático</option></select></label>
    <label>Palavra-chave CTA<input name="cta" maxlength="30" placeholder="SIMULAR"></label>
    <label>Data planejada<input name="data" type="date"></label>
    <label class="inteiro">Briefing: objetivo<textarea name="briefing_objetivo" rows="2"></textarea></label>
    <label class="inteiro">Roteiro ou páginas<textarea name="roteiro" rows="4"></textarea></label>
    <label class="inteiro">Legenda<textarea name="legenda" rows="3"></textarea></label>
    <label class="inteiro">Material do pós-post<textarea name="pos_material" rows="2"></textarea></label>
  </div><div class="acoes"><button class="primario" type="submit">Salvar rascunho</button></div></form>
  <div class="secao-cabeca"><div><h2>Minhas peças</h2>
    <p>Status, arte, legenda, direção e ações conforme aprovação.</p></div></div>
  <div id="detalhe-criar">${detalhe ? detalhePeca(detalhe) : ""}</div>
  <div class="grade">${D.estado.pecas.map(cardPeca).join("") ||
    vazio("Nenhuma peça ainda", "Crie um rascunho ou use um item do calendário e da Bíblia.")}</div>`;
  $("#form-peca").addEventListener("submit", async e => {
    e.preventDefault();
    try {
      const f = Object.fromEntries(new FormData(e.target));
      f.briefing = { objetivo: f.briefing_objetivo || "" };
      f.copy = { legenda: f.legenda || "", hashtags: [], comentario_fixado: "" };
      f.pos_post = { material: f.pos_material || "", perguntas: [], resposta_rapida: "" };
      const j = await api("/api/pecas", f);
      D.estado = j.estado; renderTudo(); abrirAba("criar");
    } catch (err) { mostrarErro(err.message); }
  });
}

function renderCalendario() {
  const e = D.base.esteira;
  $("[data-painel=calendario]").innerHTML = `
  <p class="eyebrow">Seleção estratégica</p><h2>Calendário de 90 dias</h2>
  <p>Janeiro atração, fevereiro confiança, março conversão.
  <strong>Planejamento não é aprovação:</strong> cada item precisa virar peça,
  passar por compliance e receber sua aprovação antes de qualquer publicação.</p>
  <div class="filtros">
    <select id="f-fase" aria-label="Filtrar por fase"><option value="">Todas as fases</option>
      ${[...new Set(e.map(x => x.Fase))].map(f => `<option>${esc(f)}</option>`).join("")}</select>
    <select id="f-formato" aria-label="Filtrar por formato"><option value="">Todos os formatos</option>
      ${[...new Set(e.map(x => x.Formato))].map(f => `<option>${esc(f)}</option>`).join("")}</select>
    <input id="f-q" type="search" placeholder="Buscar no calendário" aria-label="Buscar no calendário">
  </div><p id="cal-total" class="meta"></p><div id="esteira" class="grade"></div>`;
  const desenha = () => {
    const fase = $("#f-fase").value, fmt = $("#f-formato").value,
      q = $("#f-q").value.toLowerCase();
    const itens = e.filter(x => (!fase || x.Fase === fase) && (!fmt || x.Formato === fmt) &&
      JSON.stringify(x).toLowerCase().includes(q));
    $("#cal-total").textContent = `${itens.length} item(ns) planejado(s) de 90. Nenhum aprovado por estar aqui.`;
    $("#esteira").innerHTML = itens.map(x => `<article class="card">
      <div class="meta">${esc(x.Data)} · ${esc(x.Fase)} · ${esc(x.Formato)}</div>
      <h3>${esc(x.Gancho)}</h3><p>${esc(x.Conteúdo)}</p>
      <div class="meta"><span class="status">planejada · rascunho</span> CTA ${esc(x.CTA)}</div>
      <div class="acoes"><button data-usar-cal="${esc(x.ID)}">Usar como peça</button></div>
      </article>`).join("") || vazio("Nada encontrado", "Ajuste fase, formato ou busca.");
  };
  ["f-fase", "f-formato", "f-q"].forEach(id =>
    $("#" + id).addEventListener("input", desenha));
  desenha();
}

function renderBiblioteca() {
  const b = D.base.biblia;
  const detalhe = D.estado.pecas.find(p => p.id === detalheId);
  $("[data-painel=biblioteca]").innerHTML = `
  <p class="eyebrow">Estoque criativo pesquisável</p><h2>Biblioteca</h2>
  <p>Suas peças e a Bíblia 2027 com 720 opções presenciais e faceless.
  Estoque não é calendário aprovado.</p>
  <div id="detalhe-peca">${detalhe ? detalhePeca(detalhe) : ""}</div>
  <div class="grade">${D.estado.pecas.map(cardPeca).join("") ||
    vazio("Nenhuma peça salva", "Use um item da Bíblia ou crie no estúdio.")}</div>
  <div class="filtros">
    <select id="b-fonte" aria-label="Filtrar por fonte"><option value="">Presencial e faceless</option>
      ${[...new Set(b.map(x => x._fonte))].map(f => `<option>${esc(f)}</option>`).join("")}</select>
    <select id="b-formato" aria-label="Filtrar por formato"><option value="">Todos os formatos</option>
      ${[...new Set(b.map(x => x._formato))].map(f => `<option>${esc(f)}</option>`).join("")}</select>
    <select id="b-objetivo" aria-label="Filtrar por objetivo"><option value="">Todos os objetivos</option>
      ${[...new Set(b.map(x => x.Objetivo))].map(f => `<option>${esc(f)}</option>`).join("")}</select>
    <input id="b-q" type="search" placeholder="Buscar tema, gancho ou CTA" aria-label="Buscar na Bíblia">
  </div><p id="biblia-total" class="meta"></p><div id="biblia" class="grade"></div>
  <div class="paginacao"><button id="b-ant">Anterior</button>
    <span id="b-pagina" class="meta"></span><button id="b-prox">Próxima</button></div>`;
  let pagina = 0;
  const porPagina = 60;
  const desenha = () => {
    const fonte = $("#b-fonte").value, fmt = $("#b-formato").value,
      obj = $("#b-objetivo").value, q = $("#b-q").value.toLowerCase();
    const itens = b.filter(x => (!fonte || x._fonte === fonte) &&
      (!fmt || x._formato === fmt) && (!obj || x.Objetivo === obj) &&
      JSON.stringify(x).toLowerCase().includes(q));
    const paginas = Math.max(1, Math.ceil(itens.length / porPagina));
    pagina = Math.min(pagina, paginas - 1);
    $("#biblia-total").textContent = `${itens.length} opção(ões) encontradas de 720.`;
    $("#b-pagina").textContent = `Página ${pagina + 1} de ${paginas}`;
    $("#biblia").innerHTML = itens.slice(pagina * porPagina, (pagina + 1) * porPagina)
      .map(x => `<article class="card"><div class="meta">${esc(x._fonte)} ·
        ${esc(x._formato)} · ${esc(x.Objetivo)}</div><h3>${esc(x["Gancho / capa"])}</h3>
        <p>${esc(x.Tema)}</p><div class="meta">CTA ${esc(x.CTA)} · ${esc(x["Data sugerida"])}</div>
        <div class="acoes"><button data-usar-biblia="${esc(x.ID)}">Usar como peça</button></div>
        </article>`).join("") || vazio("Nada encontrado", "Ajuste os filtros da Biblioteca.");
  };
  ["b-fonte", "b-formato", "b-objetivo", "b-q"].forEach(id =>
    $("#" + id).addEventListener("input", () => { pagina = 0; desenha(); }));
  $("#b-ant").addEventListener("click", () => { pagina = Math.max(0, pagina - 1); desenha(); });
  $("#b-prox").addEventListener("click", () => { pagina += 1; desenha(); });
  desenha();
}

function renderImagens() {
  const g = D.base.galeria, sincronizados = D.estado.ativos || [];
  const porArquivo = new Map(sincronizados.filter(a => a.arquivo).map(a => [a.arquivo, a]));
  const cats = [...new Set(g.map(x => x.categoria))];
  const limites = D.limites_ativos || {};
  const mb = n => `${(Number(n || 0) / 1000000).toFixed(2).replace(".", ",")} MB`;
  $("[data-painel=imagens]").innerHTML = `
  <p class="eyebrow">Ativos autorizados</p><h2>Imagens</h2>
  <p>94 referências catalogadas: 45 família exata, 29 posições do Andre incluindo
  1 capa, 12 Andre 3D e 8 rosto real. Miniatura real sincronizada substitui o
  placeholder do mesmo arquivo. Original nunca entra no repositório nem no banco.</p>
  <section class="card"><h3>Miniaturas reais sincronizadas (${sincronizados.length}/94)</h3>
    <p>WebP privado de até 480px, servido só com login pela rota conhecida
    <code>/api/ativos/&lt;id&gt;/miniatura.webp</code>. Anônimo recebe 401.
    Uso atual: ${mb(limites.miniaturas_bytes)} de ${mb(limites.limite_bytes || 12000000)}
    no limite seguro do Neon Free.</p>
    <progress class="progresso" max="94" value="${sincronizados.length}"
      aria-label="Progresso da galeria sincronizada"></progress>
    <div class="grade">${sincronizados.map(a => `<article class="card">
      <img class="miniatura" loading="lazy" src="/api/ativos/${esc(a.id)}/miniatura.webp"
        alt="Miniatura real de ${esc(a.nome)}">
      <h3>${esc(a.nome)}</h3><div class="meta">${esc(a.arquivo || "sem arquivo catalogado")} ·
      ${esc(a.categoria)} · ${esc(a.miniatura_largura)}x${esc(a.miniatura_altura)} ·
      direitos ${a.direitos_confirmados ? "confirmados" : "não confirmados"}</div>
      </article>`).join("") ||
      vazio("Nenhuma miniatura real ainda", "Envie o lote autorizado abaixo para sincronizar a galeria.")}</div>
    <form id="form-lote-ativos"><h3>Sincronizar lote da galeria</h3>
      <p>Selecione até 94 PNG, JPEG ou WebP de uma vez. O navegador envia em
      lotes pequenos, mostra progresso e erro por arquivo, e o servidor descarta
      cada original depois de gerar a miniatura WebP privada.</p>
      <div class="form-grade">
      <label class="inteiro">Arquivos autorizados<input name="arquivos" type="file" multiple
        accept="image/png,image/jpeg,image/webp" required></label>
      <label>Origem autorizada<input name="origem" maxlength="200"
        placeholder="Pacote autorizado do Andre"></label>
      <label>Direitos de uso<select name="direitos"><option value="sim">Confirmados</option>
        <option value="nao">Ainda não confirmados</option></select></label>
      </div>
      <progress id="lote-progresso" class="progresso hidden" max="100" value="0"
        aria-label="Progresso do envio do lote"></progress>
      <p id="lote-status" class="meta" role="status" aria-live="polite"></p>
      <ul id="lote-erros" class="lista-erros"></ul>
      <div class="acoes"><button class="primario" type="submit">Sincronizar lote autenticado</button></div>
    </form>
  </section>
  <div class="filtros">
    <select id="f-cat" aria-label="Filtrar por categoria"><option value="">Todas as categorias</option>
      ${cats.map(c => `<option>${esc(c)}</option>`).join("")}</select>
    <input id="f-busca" type="search" placeholder="Buscar arquivo" aria-label="Buscar arquivo">
  </div><div id="galeria" class="grade"></div>`;
  const desenha = () => {
    const cat = $("#f-cat").value, q = $("#f-busca").value.toLowerCase();
    const itens = g.map((x, i) => ({ ...x, _idx: i }))
      .filter(x => (!cat || x.categoria === cat) && x.arquivo.toLowerCase().includes(q));
    $("#galeria").innerHTML = itens.map(x => {
      const real = porArquivo.get(x.arquivo);
      return `<article class="card">
      <img class="miniatura" loading="lazy"
        src="${real ? `/api/ativos/${esc(real.id)}/miniatura.webp` : `/api/imagens/${x._idx}/miniatura.svg`}"
        alt="${real ? `Miniatura WebP privada de ${esc(x.arquivo)}` :
          `Miniatura autenticada honesta de ${esc(x.arquivo)}; original privado ainda não sincronizado`}">
      <h3>${esc(x.arquivo)}</h3><div class="meta">${esc(x.categoria)} ·
      ${real ? "Miniatura real WebP sincronizada" :
        "Placeholder autenticado · original privado ainda não sincronizado"}</div></article>`;
    }).join("") || vazio("Nada encontrado", "Ajuste categoria ou busca.");
  };
  $("#f-cat").addEventListener("input", desenha);
  $("#f-busca").addEventListener("input", desenha);
  desenha();
  const lerBase64 = arquivo => new Promise((resolve, reject) => {
    const leitor = new FileReader();
    leitor.onload = () => resolve(String(leitor.result).split(",")[1]);
    leitor.onerror = reject;
    leitor.readAsDataURL(arquivo);
  });
  $("#form-lote-ativos").addEventListener("submit", async e => {
    e.preventDefault();
    const f = new FormData(e.target);
    const arquivos = [...e.target.querySelector("[name=arquivos]").files].slice(0, 94);
    const barra = $("#lote-progresso"), status = $("#lote-status"), erros = $("#lote-erros");
    const catalogo = new Map(g.map(x => [x.arquivo, x]));
    let feitos = 0, sincronizadosLote = 0;
    barra.classList.remove("hidden"); erros.innerHTML = "";
    try {
      for (let i = 0; i < arquivos.length; i += 2) {
        const parte = arquivos.slice(i, i + 2);
        const itens = [];
        for (const arquivo of parte) {
          const ref = catalogo.get(arquivo.name);
          itens.push({ arquivo: arquivo.name, nome: arquivo.name,
            categoria: ref?.categoria || "autorizado", origem: f.get("origem"),
            direitos_confirmados: f.get("direitos") === "sim",
            imagem_base64: await lerBase64(arquivo) });
        }
        const j = await api("/api/ativos/lote", { itens });
        D.estado = j.estado; D.limites_ativos = j.limites_ativos;
        feitos += j.processados; sincronizadosLote += j.sincronizados;
        (j.erros || []).forEach(x => {
          const li = document.createElement("li");
          li.textContent = `${x.arquivo}: ${x.erro}`; erros.appendChild(li);
        });
        barra.value = Math.round(feitos / arquivos.length * 100);
        status.textContent = `Progresso: ${feitos}/${arquivos.length} processados · ` +
          `${sincronizadosLote} miniatura(s) sincronizada(s) · ${erros.children.length} erro(s).`;
      }
      status.textContent += " Lote concluído. Originais descartados pelo servidor.";
      setTimeout(() => { renderTudo(); abrirAba("imagens"); }, 900);
    } catch (err) {
      status.textContent = `Lote interrompido após ${feitos}/${arquivos.length}: ${err.message}`;
      mostrarErro(err.message);
    }
  });
}

function renderConversas() {
  $("[data-painel=conversas]").innerHTML = `
  <p class="eyebrow">Atendimento e vendas</p><h2>Conversas</h2>
  <p>Origem, qualificação, conta, visita, proposta, fechamento, pós-venda e
  indicação. Dados mínimos, sem documento sensível.</p>
  <form id="form-conversa" class="card"><div class="form-grade">
    <label>Nome<input name="nome" maxlength="120"></label>
    <label>Palavra-chave<input name="palavra_chave" maxlength="30"></label>
    <label>Etapa<select name="etapa"><option>recepcao</option><option>qualificacao</option>
      <option>simulacao</option><option>selecao</option><option>visita</option>
      <option>negociacao</option><option>venda</option><option>pos-venda</option></select></label>
    <label>Próximo retorno<input name="proximo_retorno" type="date"></label>
  </div><div class="acoes"><button class="primario" type="submit">Registrar conversa</button></div></form>
  <div class="grade">${D.estado.conversas.map(c => `<article class="card">
    <h3>${esc(c.nome || "Sem nome")}</h3><div class="meta">${esc(c.palavra_chave)} ·
    ${esc(c.etapa)} · retorno ${esc(c.proximo_retorno || "não marcado")}</div></article>`).join("") ||
    vazio("Nenhuma conversa registrada", "Quando o primeiro SIMULAR chegar, registre aqui a origem e o próximo retorno.")}</div>`;
  $("#form-conversa").addEventListener("submit", async e => {
    e.preventDefault();
    try {
      const j = await api("/api/conversas", Object.fromEntries(new FormData(e.target)));
      D.estado = j.estado; renderTudo(); abrirAba("conversas");
    } catch (err) { mostrarErro(err.message); }
  });
}

function renderAgencia() {
  $("[data-painel=agencia]").innerHTML = `
  <p class="eyebrow">Estratégia e aprendizado</p><h2>Agência 360</h2>
  <p>Pesquisa, estratégia, recomendação e aprendizado por conversa qualificada,
  visita, proposta, venda e indicação. Curtida isolada não decide pauta.</p>
  <div class="grade-2">
    <article class="card"><h3>Séries</h3><ul class="lista-regras">
      <li>Entra. Eu te mostro a conta</li><li>Entra. Eu te mostro o apê</li>
      <li>Cidade e rotina em São Paulo</li><li>Vamos falar a verdade</li>
      <li>Antes de assinar</li><li>Cabe no seu bolso</li></ul></article>
    <article class="card"><h3>Regras vigentes</h3>
      <ul class="lista-regras">${D.conflitos.map(c => `<li>${esc(c)}</li>`).join("")}</ul></article>
  </div>`;
}
function renderResultados() {
  const etapas = ["recepcao", "qualificacao", "simulacao", "selecao", "visita",
    "negociacao", "venda", "pos-venda"];
  $("[data-painel=resultados]").innerHTML = `
  <p class="eyebrow">Prova comercial</p><h2>Resultados</h2>
  <p>Sem número inventado. Traço significa ainda sem medição registrada.</p>
  <div class="kpi-grade">${etapas.map(e => {
    const n = D.estado.conversas.filter(c => c.etapa === e).length;
    return `<div class="kpi"><strong>${numeroOuTraco(n)}</strong><span>${esc(e)}</span></div>`;
  }).join("")}</div>`;
}
function renderMarca() {
  $("[data-painel=marca]").innerHTML = `
  <p class="eyebrow">Identidade autoral</p><h2>Marca</h2>
  <div class="grade-2">
    <article class="card"><h3>Posicionamento</h3>
      <p>André Fernandes — Inteligência Imobiliária. Corretor autônomo em São Paulo
      inteira, primeiro imóvel e Minha Casa Minha Vida sem promessa.</p>
      <p><strong>Assinatura editorial:</strong> Entra. Eu te mostro a conta.</p></article>
    <article class="card"><h3>Peça limpa, cor livre</h3>
      <p>Marca dágua @Afernandescorretor nas peças. CRECI entra em anúncio de imóvel/venda ou quando Andre mandar; peça informativa MCMV segue sem CRECI por decisão dele, risco registrado. Identificação profissional segue pendente de
      validação normativa antes de anúncio.</p></article>
  </div>`;
}
function renderCompliance() {
  const prova = D.estado.ultima_prova_backup;
  $("[data-painel=compliance]").innerHTML = `
  <p class="eyebrow">Bloqueio antes do erro</p><h2>Compliance</h2>
  <p>Compliance não é rodapé. É mecanismo de bloqueio de aprovação, exportação e publicação.</p>
  <ul class="check">
    <li><strong>Bloquear</strong> taxa, juros ou subsídio sem fonte oficial vigente, premissas e data.</li>
    <li><strong>Bloquear</strong> oferta sem imóvel autorizado e tabela vigente.</li>
    <li><strong>Bloquear</strong> promessa de aprovação, parcela, entrada ou viralização.</li>
    <li><strong>Bloquear</strong> imagem sem direitos, família como cliente e avatar sem identificação.</li>
    <li><strong>Bloquear</strong> cópia de referência de terceiro e faceless sem voz licenciada.</li>
    <li><strong>Bloquear</strong> gasto e publicação sem autorização expressa do Andre.</li>
    <li>Score editorial é heurística. Bloqueio vence score alto.</li>
  </ul>
  <section class="card"><h3>Prova isolada de backup</h3>
    <p>Exporta em memória, restaura em banco temporário isolado e confere peças,
    ativos e miniaturas. Não baixa arquivo, não expõe segredo e não sobrescreve
    produção. Só o status abaixo fica registrado.</p>
    ${prova ? `<div class="ok-box"><strong>Última prova: ${prova.ok ? "aprovada" : "falhou"}</strong><br>
      ${esc(prova.executado_em || "sem data")} · ${esc(prova.pecas)} peça(s) ·
      ${esc(prova.ativos)} ativo(s) · miniaturas ${prova.miniaturas_ok ? "conferidas" : "não conferidas"} ·
      checksum ${esc(prova.checksum_prefixo || "—")} · produção não sobrescrita.</div>`
      : `<div class="alertas">Nenhuma prova isolada registrada ainda.</div>`}
    <div class="acoes"><button class="primario" data-provar-backup>Provar backup isolado</button></div>
  </section>`;
}
function renderTudo() {
  renderHoje(); renderCriar(); renderCalendario(); renderBiblioteca();
  renderImagens(); renderConversas(); renderAgencia(); renderResultados();
  renderMarca(); renderCompliance(); abrirAba(abaAtual);
}

document.addEventListener("click", async e => {
  try {
    mostrarErro("");
    const ir = e.target.closest("[data-ir]");
    if (ir) { abrirAba(ir.dataset.ir); return; }
    if (e.target.closest("[data-p2]")) {
      const j = await api("/api/estudio/p2-001", {});
      D.estado = j.estado; detalheId = "p2-001"; renderTudo(); abrirAba("criar"); return;
    }
    if (e.target.closest("[data-criar-teste]")) {
      const j = await api("/api/pecas", { titulo: "Peça de teste de persistência",
        formato: "Estático", cta: "TESTE", origem: "teste-persistencia", teste: true,
        direcao: "Teste marcado para provar salvar, preservar e recuperar após redeploy.",
        legenda: "Peça de teste. Não publicar." });
      D.estado = j.estado; renderTudo(); abrirAba("criar"); return;
    }
    if (e.target.closest("[data-provar-backup]")) {
      const j = await api("/api/backup/provar-isolado", { confirmar: true });
      D.estado = j.estado; renderTudo(); abrirAba("compliance"); return;
    }
    const detalhe = e.target.closest("[data-detalhe]");
    if (detalhe) {
      detalheId = detalhe.dataset.detalhe; renderTudo(); abrirAba("criar"); return;
    }
    const status = e.target.closest("[data-status]");
    if (status) {
      const j = await api("/api/pecas/status",
        { id: status.dataset.id, status: status.dataset.status });
      D.estado = j.estado; renderTudo(); return;
    }
    const exportar = e.target.closest("[data-exportar]");
    if (exportar && !exportar.disabled) {
      const j = await api("/api/pecas/exportar", { id: exportar.dataset.exportar });
      const blob = new Blob([JSON.stringify(j.pacote, null, 2)],
        { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "peca-aprovada.json"; a.click();
      URL.revokeObjectURL(a.href); return;
    }
    const restaurar = e.target.closest("[data-restaurar]");
    if (restaurar) {
      const j = await api("/api/pecas/restaurar-versao",
        { id: restaurar.dataset.restaurar, versao: Number(restaurar.dataset.versao) });
      D.estado = j.estado; renderTudo(); abrirAba("criar"); return;
    }
    const usarCal = e.target.closest("[data-usar-cal]");
    if (usarCal) {
      const x = D.base.esteira.find(i => i.ID === usarCal.dataset.usarCal);
      const j = await api("/api/pecas", { titulo: x.Gancho, formato: x.Formato,
        cta: String(x.CTA || "").split(/\s/)[0], origem: "calendario-90",
        direcao: x.Conteúdo, legenda: x.Legenda || "" });
      D.estado = j.estado; renderTudo(); abrirAba("criar"); return;
    }
    const usarBiblia = e.target.closest("[data-usar-biblia]");
    if (usarBiblia) {
      const x = D.base.biblia.find(i => i.ID === usarBiblia.dataset.usarBiblia);
      const j = await api("/api/pecas", { titulo: x["Gancho / capa"],
        formato: x._formato, cta: String(x.CTA || "").split(/\s/)[0],
        origem: "biblia-720", direcao: x["Direção de arte"] || "",
        legenda: x["Legenda pronta"] || "" });
      D.estado = j.estado; renderTudo(); abrirAba("criar"); return;
    }
  } catch (err) { mostrarErro(err.message); }
});
carregar();
