"use strict";
let D = null, abaAtual = "hoje", detalheId = "";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g,
  c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const titulos = { editor: "Estúdio gráfico", af: "AF Editorial", estrategia: "Estratégia", local: "Vídeo e perfil", oficina: "Oficina", hoje: "Hoje", criar: "Criar", calendario: "Calendário",
  biblioteca: "Biblioteca", imagens: "Imagens", conversas: "Conversas",
  agencia: "Agência 360", resultados: "Resultados", marca: "Marca",
  compliance: "Compliance" };

function mostrarErro(msg) {
  const e = $("#erro-global");
  e.textContent = msg;
  e.classList.toggle("hidden", !msg);
}
async function api(path, body) {
  const r = await fetch(path, { method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json", "X-CSRF": D?.csrf || "" },
    body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  // Um par inteiro inválido também retorna o diagnóstico por arquivo.
  if (path === "/api/ativos/lote" && r.status === 400 && j.estado && j.erros?.length) return j;
  if (!r.ok) throw new Error((j.bloqueios || [j.error]).filter(Boolean).join(" ") ||
    "Falha na solicitação.");
  return j;
}

const emAndamento = new Set();
async function acaoCritica(botao, chave, rotulo, fn) {
  if (!botao || botao.disabled || emAndamento.has(chave)) return;
  emAndamento.add(chave);
  const textoOriginal = botao.textContent;
  botao.disabled = true;
  botao.dataset.ocupado = "1";
  botao.setAttribute("aria-busy", "true");
  botao.classList.add("ocupado");
  botao.textContent = rotulo;
  try { return await fn(); }
  finally {
    emAndamento.delete(chave);
    if (botao.isConnected) {
      botao.disabled = false;
      delete botao.dataset.ocupado;
      botao.removeAttribute("aria-busy");
      botao.classList.remove("ocupado");
      botao.textContent = textoOriginal;
    }
  }
}
function protegerFormulario(form, chave, rotulo, fn) {
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const botao = e.submitter || form.querySelector("[type=submit]");
    await acaoCritica(botao, chave, rotulo, () => fn(e));
  });
}

async function carregar() {
  try {
    const r = await fetch("/api/v1/dashboard");
    $("#carregando").classList.add("hidden");
    if (r.status === 401) { $("#login").classList.remove("hidden"); return; }
    if (!r.ok) throw new Error("Não foi possível carregar a plataforma.");
    D = await r.json();
    $("#login").classList.add("hidden");
    $("#app").classList.remove("hidden");
    $("#usuario").textContent = D.usuario || "";
    const banco = D.persistencia === "postgres" ? "Postgres conectado"
      : D.persistencia === "sqlite-dev" ? "SQLite local" : "Banco não identificado";
    $("#persistencia").textContent = D.infraestrutura_pendente ? "Infraestrutura pendente" : banco;
    const aviso = $("#infra-aviso");
    aviso.textContent = D.aviso_infraestrutura || "";
    aviso.classList.toggle("hidden", !D.aviso_infraestrutura);
    iniciarLocal(D.usuario);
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
$("#logout").addEventListener("click", e =>
  acaoCritica(e.currentTarget, "logout", "Saindo…", async () => {
    await api("/api/logout", {}).catch(() => {});
    location.href = "/";
  }));
$("#recolher").addEventListener("click", () => {
  const recolhido = $("#app").classList.toggle("recolhido");
  $("#recolher").textContent = recolhido ? "›" : "‹";
  $("#recolher").setAttribute("aria-expanded", String(!recolhido));
  $("#recolher").setAttribute("aria-label", recolhido ? "Expandir menu" : "Recolher menu");
});
let bibliaEmCurso;
function abrirAba(aba) {
  if (aba === "biblioteca" && D && !D.base.biblia.length && !bibliaEmCurso) {
    bibliaEmCurso = api("/api/v1/knowledge").then(({items}) => {
      D.base.biblia = items;
      renderBiblioteca();
    }).catch(e => mostrarErro(e.message)).finally(() => { bibliaEmCurso = null; });
  }
  abaAtual = aba;
  $$("#nav button").forEach(x => x.classList.toggle("ativa", x.dataset.aba === aba));
  $$("[data-painel]").forEach(p => p.classList.toggle("hidden", p.dataset.painel !== aba));
  $("#titulo-area").textContent = titulos[aba] || aba;
  for (const b of $$("#nav button")) {
    if (b.dataset.aba === aba) b.setAttribute("aria-current","page");
    else b.removeAttribute("aria-current");
  }
  const ativa = $("#nav button.ativa");
  if (ativa) ativa.scrollIntoView({ block: "nearest", inline: "nearest" });
  window.scrollTo({ top: 0, behavior: "smooth" });
}
$("#nav").addEventListener("click", e => {
  const b = e.target.closest("button[data-aba]");
  if (b) abrirAba(b.dataset.aba);
});

const ETAPAS_CRM = ["recepcao", "qualificacao", "simulacao", "selecao",
  "visita_agendada", "visita_realizada", "proposta", "negociacao", "venda",
  "pos_venda", "indicacao", "perdido"];
const rotuloEtapa = e => e.replaceAll("_", " ");
const STATUS_CAL = ["planejado", "rascunho", "producao", "revisao", "bloqueado",
  "aguardando_aprovacao", "aprovado", "exportado", "publicado"];
const traco = n => n === null || n === undefined ? "—" : n;
const pct = n => n === null || n === undefined ? "—" :
  `${Math.round(n * 100)}%`;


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
    ${p.paginas?.length > 1 ? `<button data-exportar="${esc(p.id)}" data-lote-png
      ${aprovada(p) ? "" : "disabled"}>Baixar PNGs e legenda (.zip)</button>` : ""}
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


function cenaPaulista() {
  return `<svg class="paulista-cena" viewBox="0 0 900 360" aria-hidden="true" focusable="false" preserveAspectRatio="xMidYMax slice">
<defs><pattern id="janelas-paulista" width="26" height="30" patternUnits="userSpaceOnUse"><rect x="5" y="6" width="12" height="15" fill="#E7B746" opacity=".55"/></pattern></defs>
<g fill="#26332B"><rect x="0" y="70" width="86" height="220"/><rect x="96" y="28" width="64" height="262"/><rect x="640" y="52" width="78" height="238"/><rect x="728" y="92" width="58" height="198"/><rect x="820" y="40" width="80" height="250"/></g>
<g fill="url(#janelas-paulista)"><rect x="0" y="70" width="86" height="220"/><rect x="96" y="28" width="64" height="262"/><rect x="640" y="52" width="78" height="238"/><rect x="728" y="92" width="58" height="198"/><rect x="820" y="40" width="80" height="250"/></g>
<g stroke="#E7B746" stroke-width="5" fill="none" opacity=".9"><path d="M560 290 L596 42 L632 290 M574 205 H618 M584 140 H608 M596 42 V14"/><path d="M574 205 L608 140 M618 205 L584 140"/></g>
<circle cx="596" cy="12" r="7" fill="#E7B746"/>
<g><rect x="205" y="118" width="330" height="74" fill="#F4F4F1"/><rect x="205" y="118" width="330" height="16" fill="#C1272D"/><rect x="232" y="192" width="26" height="98" fill="#C1272D"/><rect x="482" y="192" width="26" height="98" fill="#C1272D"/><rect x="205" y="184" width="330" height="12" fill="#C1272D"/><text x="370" y="164" text-anchor="middle" font-family="Arial" font-size="34" font-weight="800" letter-spacing="8" fill="#202722">MASP</text></g>
<polygon points="0,360 250,290 650,290 900,360" fill="#17212B"/>
<g stroke="#F4F4F1" stroke-width="7" stroke-dasharray="42 30" opacity=".85"><path d="M120 360 L390 292 M780 360 L515 292"/></g>
<g fill="#F4F4F1" opacity=".8"><polygon points="330,344 405,344 392,330 342,330"/><polygon points="430,344 505,344 493,330 442,330"/><polygon points="530,344 590,344 580,330 540,330"/></g>
<g><rect x="690" y="258" width="118" height="38" rx="8" fill="#E7B746"/><rect x="702" y="266" width="82" height="14" fill="#202722" opacity=".75"/><circle cx="716" cy="298" r="9" fill="#111"/><circle cx="782" cy="298" r="9" fill="#111"/></g>
<text x="24" y="338" font-family="Arial" font-size="19" font-weight="800" letter-spacing="4" fill="#F4F4F1">AV. PAULISTA</text>
</svg>`;
}

function renderHoje() {
  const cal = D.base.calendario_janeiro, pecas = D.estado.pecas;
  const p2 = pecas.find(p => p.id === "p2-001");
  const conversas = D.estado.conversas.filter(c => !c.teste);
  const res = D.resultados || {};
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
    <section class="hero-main">${cenaPaulista()}<p class="eyebrow">Seu dia, André</p>
      <h1>O que precisa avançar para vender hoje?</h1>
      <p>Estúdio criativo, calendário, conversas e prova comercial em uma mesa só.
      Sem número inventado, sem publicação sem sua aprovação.</p>
      <div class="acoes"><button class="primario" data-ir="criar">Criar peça</button>
      <button data-ir="editor">Estúdio gráfico</button>
      <button data-ir="estrategia">Planejar campanha</button>
      <button data-ir="local">Editar vídeo</button>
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
    <div class="kpi"><strong>${traco(res.qualificadas)}</strong><span>Conversas qualificadas</span></div>
    <div class="kpi"><strong>${traco(res.visitas_realizadas)}</strong><span>Visitas realizadas</span></div>
    <div class="kpi"><strong>${traco(res.vendas)}</strong><span>Vendas</span></div>
  </div>
  <p class="regra">Traço significa ainda sem medição registrada: ausência de registro, não zero. Teste fora do indicador. Sem número inventado.</p>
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
    <label>Modo<select name="modo"><option value="presencial">Presencial</option>
      <option value="faceless">Faceless</option></select></label>
    <label>CRECI na peça<select name="creci_explicito">
      <option value="nao">Não incluir (padrão)</option>
      <option value="sim">Incluir, eu mando</option></select></label>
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
  protegerFormulario($("#form-peca"), "form-peca", "Salvando rascunho…", async e => {
    try {
      const f = Object.fromEntries(new FormData(e.target));
      f.creci_na_peca = f.creci_explicito === "sim";
      f.briefing = { objetivo: f.briefing_objetivo || "" };
      f.copy = { legenda: f.legenda || "", hashtags: [], comentario_fixado: "" };
      f.pos_post = { material: f.pos_material || "", perguntas: [], resposta_rapida: "" };
      const j = await api("/api/pecas", f);
      D.estado = j.estado; renderTudo(); abrirAba("criar");
    } catch (err) { mostrarErro(err.message); }
  });
}

function renderCalendario() {
  const cal = D.calendario || { aprovado: false, itens: [], conflitos: [] };
  const itens = cal.itens;
  $("[data-painel=calendario]").innerHTML = `
  <p class="eyebrow">Seleção estratégica</p><h2>Calendário de 90 dias</h2>
  <p>Janeiro atração, fevereiro confiança, março conversão.
  <strong>Planejamento não é aprovação:</strong> estoque da Bíblia, planejamento,
  aprovação e publicação são coisas distintas. O calendário real segue
  <strong>não aprovado</strong>; cada peça precisa passar por compliance e
  receber sua aprovação antes de exportar ou publicar.</p>
  ${cal.conflitos.length ? `<div class="alertas"><strong>Conflitos para resolver</strong>
    <ul>${cal.conflitos.map(c => `<li>${esc(c.detalhe)}</li>`).join("")}</ul></div>`
    : `<div class="ok-box">Sem conflito de data ou janela nos 90 dias.</div>`}
  <div class="filtros">
    <select id="f-fase" aria-label="Filtrar por fase"><option value="">Todas as fases</option>
      ${[...new Set(itens.map(x => x.fase))].map(f => `<option>${esc(f)}</option>`).join("")}</select>
    <select id="f-formato" aria-label="Filtrar por formato"><option value="">Todos os formatos</option>
      ${[...new Set(itens.map(x => x.formato))].map(f => `<option>${esc(f)}</option>`).join("")}</select>
    <select id="f-status" aria-label="Filtrar por status"><option value="">Todos os status</option>
      ${STATUS_CAL.map(f => `<option value="${f}">${esc(rotuloEtapa(f))}</option>`).join("")}</select>
    <input id="f-q" type="search" placeholder="Buscar no calendário" aria-label="Buscar no calendário">
  </div><p id="cal-total" class="meta"></p><div id="esteira" class="grade"></div>`;
  const desenha = () => {
    const fase = $("#f-fase").value, fmt = $("#f-formato").value,
      status = $("#f-status").value, q = $("#f-q").value.toLowerCase();
    const lista = itens.filter(x => (!fase || x.fase === fase) &&
      (!fmt || x.formato === fmt) && (!status || x.status_calendario === status) &&
      JSON.stringify(x).toLowerCase().includes(q));
    const pendencias = lista.reduce((a, x) => a + x.pendencias.length, 0);
    $("#cal-total").textContent = `${lista.length} item(ns) de 90 · ` +
      `${pendencias} pendência(s) aberta(s) · nenhum aprovado por estar aqui.`;
    $("#esteira").innerHTML = lista.map(x => `<article class="card">
      <div class="meta">${esc(x.data_planejada)} · ${esc(x.fase)} · ${esc(x.formato)}
      ${x.data_planejada !== x.data_original ?
        `· reprogramado de ${esc(x.data_original)}` : ""}</div>
      <h3>${esc(x.gancho)}</h3><p>${esc(x.conteudo)}</p>
      <div class="meta"><span class="status">${esc(rotuloEtapa(x.status_calendario))}</span>
      CTA ${esc(x.cta)}${x.peca_id ? " · peça vinculada" : ""}</div>
      ${x.pendencias.length ? `<div class="alertas"><strong>Pendências</strong>
        <ul>${x.pendencias.map(p => `<li>${esc(p)}</li>`).join("")}</ul></div>` : ""}
      <form class="form-cal" data-cal="${esc(x.id)}"><div class="form-grade">
        <label>Status<select name="status_calendario">
          ${STATUS_CAL.map(f => `<option value="${f}" ${f === x.status_calendario ?
            "selected" : ""}>${esc(rotuloEtapa(f))}</option>`).join("")}</select></label>
        <label>Reprogramar para<input name="data_planejada" type="date"
          value="${esc(x.data_planejada)}"></label>
        <label class="inteiro">Nova pendência<input name="pendencia" maxlength="200"
          placeholder="Ex.: falta tabela autorizada"></label>
      </div><div class="acoes"><button type="submit">Salvar planejamento</button>
      <button type="button" data-usar-cal="${esc(x.id)}">Usar como peça</button></div>
      <p class="regra">Aprovado, exportado e publicado derivam da peça aprovada
      por você, nunca deste clique.</p></form>
      </article>`).join("") || vazio("Nada encontrado", "Ajuste fase, formato, status ou busca.");
    $$(".form-cal").forEach(form => protegerFormulario(form,
      `form-cal-${form.dataset.cal}`, "Salvando planejamento…", async e => {
      try {
        const dados = Object.fromEntries(new FormData(form));
        // Estados derivados são somente leitura, inclusive ao reprogramar.
        if (["aprovado","exportado","publicado"].includes(dados.status_calendario) &&
            dados.status_calendario === itens.find(x => x.id === form.dataset.cal)?.status_calendario) {
          delete dados.status_calendario;
        }
        const j = await api("/api/calendario/atualizar", { id: form.dataset.cal, ...dados });
        D.estado = j.estado; await recarregarEstado(); abrirAba("calendario");
      } catch (err) { mostrarErro(err.message); }
    }));
  };
  ["f-fase", "f-formato", "f-status", "f-q"].forEach(id =>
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
  const capacidade = Number(limites.limite_ativos) || 95;
  const catalogados = g.filter(x => porArquivo.has(x.arquivo)).length;
  const extras = Math.max(0, sincronizados.length - catalogados);
  const mb = n => `${(Number(n || 0) / 1000000).toFixed(2).replace(".", ",")} MB`;
  $("[data-painel=imagens]").innerHTML = `
  <p class="eyebrow">Ativos autorizados</p><h2>Imagens</h2>
  <p>94 referências catalogadas: 45 família exata, 29 posições do Andre incluindo
  1 capa, 12 Andre 3D e 8 rosto real. Miniatura real sincronizada substitui o
  placeholder do mesmo arquivo. Original nunca entra no repositório nem no banco.</p>
  <section class="card"><h3>Miniaturas reais sincronizadas (${sincronizados.length}/${capacidade})</h3>
    <p><strong>${catalogados}/94 catalogadas</strong> + ${extras} avatar/extra = ${sincronizados.length}/${capacidade} vagas.</p>
    <p>WebP privado de até 480px, servido só com login pela rota conhecida
    <code>/api/ativos/&lt;id&gt;/miniatura.webp</code>. Anônimo recebe 401.
    Uso atual: ${mb(limites.miniaturas_bytes)} de ${mb(limites.limite_bytes || 12000000)}
    no limite seguro do Neon Free.</p>
    <progress class="progresso" max="${capacidade}" value="${sincronizados.length}"
      aria-label="Progresso da galeria sincronizada"></progress>
    <div id="sincronizadas" class="grade"></div>
    <div class="paginacao"><button type="button" id="sync-ant">Anterior</button>
      <span id="sync-pagina" class="meta"></span><button type="button" id="sync-prox">Próxima</button></div>
    <form id="form-lote-ativos"><h3>Sincronizar lote da galeria</h3>
      <p>Selecione até 95 PNG, JPEG ou WebP de uma vez. Envio em lotes pequenos
      com progresso, erro por arquivo e retomada: se interromper, selecione os
      mesmos arquivos e continue só dos pendentes. O checkpoint guarda apenas
      nome, tamanho e status no navegador, nunca o original. O servidor descarta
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
      <div id="lote-resumo" class="lote-resumo" role="status" aria-live="polite"></div>
      <p id="lote-status" class="meta" role="status" aria-live="polite"></p>
      <ul id="lote-erros" class="lista-erros"></ul>
      <div class="acoes"><button class="primario" id="lote-enviar" type="submit">Sincronizar lote autenticado</button>
      <button type="button" id="lote-limpar">Limpar checkpoint</button></div>
    </form>
  </section>
  <div class="filtros">
    <select id="f-cat" aria-label="Filtrar por categoria"><option value="">Todas as categorias</option>
      ${cats.map(c => `<option>${esc(c)}</option>`).join("")}</select>
    <input id="f-busca" type="search" placeholder="Buscar arquivo" aria-label="Buscar arquivo">
  </div><div id="galeria" class="grade"></div>
  <div class="paginacao"><button type="button" id="gal-ant">Anterior</button>
    <span id="gal-pagina" class="meta"></span><button type="button" id="gal-prox">Próxima</button></div>`;
  const porPagina = 24;
  let paginaSync = 0, paginaGal = 0;
  const ligarRetry = raiz => $$("img.miniatura", raiz).forEach(img => {
    img.decoding = "async";
    img.onerror = () => {
      const tentativas = Number(img.dataset.tentativas || 0);
      if (tentativas >= 3) {
        img.onerror = null;
        img.alt += " · miniatura indisponível no momento; recarregue a página para tentar de novo";
        img.classList.add("miniatura-falha");
        return;
      }
      img.dataset.tentativas = tentativas + 1;
      const base = img.dataset.src || img.src.split("?")[0];
      img.dataset.src = base;
      setTimeout(() => { img.src = `${base}?retry=${tentativas + 1}`; }, 400 * (tentativas + 1));
    };
  });
  const desenhaSync = () => {
    const paginas = Math.max(1, Math.ceil(sincronizados.length / porPagina));
    paginaSync = Math.min(Math.max(0, paginaSync), paginas - 1);
    const itens = sincronizados.slice(paginaSync * porPagina, (paginaSync + 1) * porPagina);
    $("#sincronizadas").innerHTML = itens.map(a => `<article class="card">
      <img class="miniatura" loading="lazy" decoding="async" src="/api/ativos/${esc(a.id)}/miniatura.webp"
        alt="Miniatura real de ${esc(a.nome)}">
      <h3>${esc(a.nome)}</h3><div class="meta">${esc(a.arquivo || "sem arquivo catalogado")} ·
      ${esc(a.categoria)} · ${esc(a.miniatura_largura)}x${esc(a.miniatura_altura)} ·
      direitos ${a.direitos_confirmados ? "confirmados" : "não confirmados"}</div>
      </article>`).join("") ||
      vazio("Nenhuma miniatura real ainda", "Envie o lote autorizado abaixo para sincronizar a galeria.");
    $("#sync-pagina").textContent = `Página ${paginaSync + 1} de ${paginas} · ${itens.length} de ${sincronizados.length} miniaturas`;
    $("#sync-ant").disabled = paginaSync === 0;
    $("#sync-prox").disabled = paginaSync >= paginas - 1;
    ligarRetry($("#sincronizadas"));
  };
  $("#sync-ant").addEventListener("click", () => { paginaSync -= 1; desenhaSync(); });
  $("#sync-prox").addEventListener("click", () => { paginaSync += 1; desenhaSync(); });
  desenhaSync();
  const desenha = () => {
    const cat = $("#f-cat").value, q = $("#f-busca").value.toLowerCase();
    const itens = g.map((x, i) => ({ ...x, _idx: i }))
      .filter(x => (!cat || x.categoria === cat) && x.arquivo.toLowerCase().includes(q));
    const paginas = Math.max(1, Math.ceil(itens.length / porPagina));
    paginaGal = Math.min(Math.max(0, paginaGal), paginas - 1);
    const paginaItens = itens.slice(paginaGal * porPagina, (paginaGal + 1) * porPagina);
    $("#galeria").innerHTML = paginaItens.map(x => {
      const real = porArquivo.get(x.arquivo);
      return `<article class="card">
      <img class="miniatura" loading="lazy" decoding="async"
        src="${real ? `/api/ativos/${esc(real.id)}/miniatura.webp` : `/api/imagens/${x._idx}/miniatura.svg`}"
        alt="${real ? `Miniatura WebP privada de ${esc(x.arquivo)}` :
          `Miniatura autenticada honesta de ${esc(x.arquivo)}; original privado ainda não sincronizado`}">
      <h3>${esc(x.arquivo)}</h3><div class="meta">${esc(x.categoria)} ·
      ${real ? "Miniatura real WebP sincronizada" :
        "Placeholder autenticado · original privado ainda não sincronizado"}</div></article>`;
    }).join("") || vazio("Nada encontrado", "Ajuste categoria ou busca.");
    $("#gal-pagina").textContent = `Página ${paginaGal + 1} de ${paginas} · ${paginaItens.length} de ${itens.length} referências`;
    $("#gal-ant").disabled = paginaGal === 0;
    $("#gal-prox").disabled = paginaGal >= paginas - 1;
    ligarRetry($("#galeria"));
  };
  $("#gal-ant").addEventListener("click", () => { paginaGal -= 1; desenha(); });
  $("#gal-prox").addEventListener("click", () => { paginaGal += 1; desenha(); });
  $("#f-cat").addEventListener("input", () => { paginaGal = 0; desenha(); });
  $("#f-busca").addEventListener("input", () => { paginaGal = 0; desenha(); });
  desenha();
  const lerBase64 = arquivo => new Promise((resolve, reject) => {
    const leitor = new FileReader();
    leitor.onload = () => resolve(String(leitor.result).split(",")[1]);
    leitor.onerror = reject;
    leitor.readAsDataURL(arquivo);
  });
  const CHAVE_LOTE = "galeria-lote-v1";
  const lerCheckpoint = () => {
    try { return JSON.parse(localStorage.getItem(CHAVE_LOTE) || "null"); }
    catch { return null; }
  };
  const salvarCheckpoint = cp => {
    try { localStorage.setItem(CHAVE_LOTE, JSON.stringify(cp)); } catch {}
  };
  const barra = $("#lote-progresso"), status = $("#lote-status"),
    errosEl = $("#lote-erros"), resumo = $("#lote-resumo"),
    botaoLote = $("#lote-enviar"), inputArquivos = $("[name=arquivos]");
  const mostrarCheckpoint = () => {
    const cp = lerCheckpoint();
    if (!cp || !cp.total) { resumo.innerHTML = ""; return; }
    const feitos = Object.values(cp.itens || {}).filter(x => x.status === "ok").length;
    const comErro = Object.entries(cp.itens || {}).filter(([, x]) => x.status === "erro");
    const pendentes = cp.total - feitos - comErro.length;
    barra.classList.remove("hidden");
    barra.value = cp.total ? Math.round((feitos + comErro.length) / cp.total * 100) : 0;
    resumo.innerHTML = `<strong>Checkpoint do lote:</strong> ${feitos} sincronizado(s) · ` +
      `${comErro.length} com erro · ${pendentes} pendente(s) de ${cp.total}. ` +
      (pendentes || comErro.length
        ? "Selecione os mesmos arquivos e toque em Retomar para continuar só do que falta."
        : "Lote concluído. Originais nunca foram guardados no navegador.");
    botaoLote.textContent = pendentes || comErro.length
      ? "Retomar lote pendente" : "Sincronizar lote autenticado";
    errosEl.innerHTML = comErro.map(([nome, x]) =>
      `<li>${esc(nome)}: ${esc(x.erro || "erro no envio")}</li>`).join("");
  };
  mostrarCheckpoint();
  $("#lote-limpar").addEventListener("click", () => {
    localStorage.removeItem(CHAVE_LOTE);
    barra.classList.add("hidden"); resumo.innerHTML = "";
    errosEl.innerHTML = ""; status.textContent = "Checkpoint limpo.";
    botaoLote.textContent = "Sincronizar lote autenticado";
  });
  inputArquivos.addEventListener("change", () => {
    const total = inputArquivos.files.length;
    const jaNoServidor = [...inputArquivos.files]
      .filter(a => porArquivo.has(a.name)).length;
    status.textContent = total
      ? `${Math.min(total, 95)} arquivo(s) selecionado(s)` +
        (total > 95 ? ` (limite 95; ${total - 95} fora do lote)` : "") +
        ` · ${jaNoServidor} nome(s) conhecido(s). Só arquivos idênticos já sincronizados serão pulados na retomada.`
      : "";
  });
  protegerFormulario($("#form-lote-ativos"), "form-lote-ativos",
    "Sincronizando lote…", async e => {
    const f = new FormData(e.target);
    const selecionados = [...inputArquivos.files];
    const arquivos = selecionados.slice(0, 95);
    const catalogo = new Map(g.map(x => [x.arquivo, x]));
    const chaveNome = nome => nome.trim().toLowerCase();
    if (arquivos.some(a => [...a.name].length > 180) ||
        new Set(arquivos.map(a => chaveNome(a.name))).size !== arquivos.length) {
      status.textContent = "Use nomes distintos de até 180 caracteres, inclusive sem diferenciar maiúsculas.";
      return;
    }
    // O servidor prevalece sobre checkpoints antigos ou de outra sessão.
    const cp = { total: arquivos.length, itens: Object.create(null), atualizado_em: new Date().toISOString() };
    arquivos.forEach(a => { cp.itens[a.name] =
      { tamanho: a.size, modificado: a.lastModified, status: "pendente" }; });
    const pendentes = [];
    let processadosAgora = 0;
    barra.classList.remove("hidden");
    const atualizar = () => {
      salvarCheckpoint(cp); mostrarCheckpoint();
      const feitos = Object.values(cp.itens).filter(x => x.status === "ok").length;
      const comErro = Object.values(cp.itens).filter(x => x.status === "erro").length;
      status.textContent = `Progresso: ${feitos + comErro}/${arquivos.length} processados · ` +
        `${feitos} sincronizado(s) · ${comErro} erro(s) · ` +
        `${arquivos.length - feitos - comErro} pendente(s).`;
    };
    try {
      const resposta = await fetch("/api/v1/dashboard", { cache: "no-store" });
      if (!resposta.ok) throw new Error("Não foi possível conferir a galeria.");
      const atual = await resposta.json();
      if (atual.infraestrutura_pendente) throw new Error("Banco indisponível.");
      D.estado = atual.estado;
      const existentes = new Map(atual.estado.ativos.map(a => [chaveNome(a.arquivo || ""), a]));
      for (const a of arquivos) {
        const salvo = existentes.get(chaveNome(a.name));
        if (!salvo) { pendentes.push(a); continue; }
        const digest = await crypto.subtle.digest("SHA-256", await a.arrayBuffer());
        const hash = Array.from(new Uint8Array(digest), x => x.toString(16).padStart(2, "0")).join("");
        if (hash === salvo.original_sha256) cp.itens[a.name].status = "ok";
        else Object.assign(cp.itens[a.name], { status: "erro",
          erro: "Conflito de nome. Renomeie o arquivo diferente antes de retomar." });
      }
      atualizar();
      for (let i = 0; i < pendentes.length; i += 2) {
        const parte = pendentes.slice(i, i + 2);
        const itens = [], invalidos = [];
        for (const arquivo of parte) {
          if (!["image/png", "image/jpeg", "image/webp"].includes(arquivo.type) &&
              !/\.(png|jpe?g|webp)$/i.test(arquivo.name)) {
            invalidos.push(arquivo); continue;
          }
          const ref = catalogo.get(arquivo.name);
          itens.push({ arquivo: arquivo.name, nome: arquivo.name,
            categoria: ref?.categoria || "autorizado", origem: f.get("origem"),
            direitos_confirmados: f.get("direitos") === "sim",
            imagem_base64: await lerBase64(arquivo) });
        }
        invalidos.forEach(a => { cp.itens[a.name] =
          { ...cp.itens[a.name], status: "erro", erro: "Formato aceito: PNG, JPEG ou WebP." }; });
        if (itens.length) {
          const j = await api("/api/ativos/lote", { itens, retomada: true });
          D.estado = j.estado; D.limites_ativos = j.limites_ativos;
          const comErro = new Map((j.erros || []).map(x => [x.arquivo, x.erro]));
          itens.forEach(it => {
            cp.itens[it.arquivo] = { ...cp.itens[it.arquivo],
              status: comErro.has(it.arquivo) ? "erro" : "ok",
              erro: comErro.get(it.arquivo) || "" };
          });
        }
        processadosAgora += parte.length;
        cp.atualizado_em = new Date().toISOString();
        atualizar();
      }
      const comErro = Object.values(cp.itens).filter(x => x.status === "erro").length;
      status.textContent = comErro
        ? `Lote pausado com ${comErro} erro(s). Corrija e toque em Retomar: só os erros e pendentes reenviam.`
        : "Lote concluído. Originais descartados pelo servidor e nunca guardados no navegador.";
      if (!comErro) setTimeout(() => { renderTudo(); abrirAba("imagens"); }, 900);
    } catch (err) {
      salvarCheckpoint(cp); mostrarCheckpoint();
      status.textContent = `Lote interrompido após ${processadosAgora} arquivo(s) nesta ` +
        `tentativa: ${err.message} Selecione os mesmos arquivos e toque em Retomar.`;
      mostrarErro(err.message);
    }
  });
}

function cardConversa(c) {
  const q = c.qualificacao || {}, o = c.origem || {};
  const historico = (c.historico || []).map(h =>
    `<li>${esc((h.em || "").slice(0, 10))} · ${esc(h.evento)}` +
    `${h.detalhe ? ` · ${esc(h.detalhe)}` : ""}</li>`).join("");
  return `<article class="card">
    <h3>${esc(c.nome || "Sem nome")} ${c.teste ?
      '<span class="status">teste fictício · fora dos indicadores</span>' : ""}</h3>
    <div class="meta"><span class="status">${esc(rotuloEtapa(c.etapa))}</span> ·
    palavra ${esc(c.palavra_chave || "não informada")} ·
    origem ${esc(o.atribuicao)} ${esc(o.publicacao_titulo || "")}
    ${o.versao ? "v" + esc(o.versao) : ""} · ${esc(o.campanha || "sem campanha")} · canal ${esc(o.canal || "não informado")} ·
    modo ${esc(c.modo)}</div>
    <p><strong>Qualificação ${c.qualificado ? "completa" : "incompleta"}:</strong>
    renda ${esc(q.renda_faixa || "não informada")} · FGTS ${esc(q.fgts)} ·
    região ${esc(q.regiao || "não informada")} · prazo ${esc(q.prazo || "não informado")} ·
    documentos ${esc(q.documentos_status)}</p>
    <p>Interesse · ${esc(c.interesse || "—")}<br>Observações · ${esc(c.observacoes || "—")}</p>
    <p><strong>Próxima ação:</strong> ${esc(c.proxima_acao || "não definida")} ·
    retorno ${esc(c.proximo_retorno || "não marcado")}<br>
    Visita: ${esc(c.visita.data || "não agendada")}${c.visita.realizada ? " · realizada" : ""} ·
    Proposta: ${esc(c.proposta.status)}${c.perda.motivo ?
      `<br>Perda: ${esc(c.perda.motivo)}` : ""}${c.indicacao.recebida ?
      "<br>Indicação recebida." : ""}</p>
    <form class="form-conv" data-revisao="${c.historico.length}" data-conv="${esc(c.id)}"><div class="form-grade">
      <label>Etapa<select name="etapa">${ETAPAS_CRM.map(e =>
        `<option value="${e}" ${e === c.etapa ? "selected" : ""}>${esc(rotuloEtapa(e))}</option>`).join("")}</select></label>
      <label>Próxima ação<input name="proxima_acao" maxlength="200"
        value="${esc(c.proxima_acao)}"></label>
      <label>Próximo retorno<input name="proximo_retorno" type="date"
        value="${esc(c.proximo_retorno)}"></label>
      <label>Data da visita<input name="visita_data" type="date"
        value="${esc(c.visita.data)}"></label>
      <label>Visita realizada<select name="visita_realizada">
        <option value="nao" ${!c.visita.realizada ? "selected" : ""}>Não</option>
        <option value="sim" ${c.visita.realizada ? "selected" : ""}>Sim</option></select></label>
      <label>Proposta<select name="proposta_status">
        ${["nenhuma", "enviada", "aceita", "recusada"].map(s =>
          `<option ${s === c.proposta.status ? "selected" : ""}>${s}</option>`).join("")}</select></label>
      <label class="inteiro">Motivo da perda<input name="motivo_perda" maxlength="200"
        value="${esc(c.perda.motivo)}"></label>
    </div><div class="acoes"><button type="submit">Atualizar conversa</button></div></form>
    ${historico ? `<details><summary>Histórico</summary><ul>${historico}</ul></details>` : ""}
  </article>`;
}

// Uma intenção pendente por aba. Nunca gravar os campos do CRM no navegador.
const CHAVE_CONVERSA = "crm-intencao-v1";
const CRM_API = "/api/v1/crm/conversations";
function integrarConversa(j) {
  const lista = D.estado.conversas;
  const i = lista.findIndex(c => c.id === j.conversa.id);
  if (i < 0) lista.push(j.conversa);
  else lista[i] = j.conversa;
  D.resultados = j.resultados;
  renderHoje();
  renderResultados();
  renderConversas();
  abrirAba("conversas");
}
function renderConversas() {
  const pecas = D.estado.pecas.filter(p => !p.teste);
  $("[data-painel=conversas]").innerHTML = `
  <p class="eyebrow">CRM privado · atendimento e vendas</p><h2>Conversas</h2>
  <p>Origem, qualificação, próxima ação, visita, proposta, perda e indicação.
  Dados mínimos: faixa de renda e status, nunca documento completo, CPF ou
  comprovante. Sem WhatsApp automático e sem cliente real em teste.</p>
  <details class="card"><summary>Testes fictícios do CRM (fora da vista principal)</summary>
    <p class="regra">O teste nasce marcado, isolado e fora dos indicadores.</p>
    <div class="acoes"><button data-conversa-teste>Criar conversa de teste fictícia</button></div>
  </details>
  <form id="form-conversa" class="card"><h3>Registrar conversa</h3><div class="form-grade">
    <label>Nome ou apelido<input name="nome" maxlength="120" required></label>
    <label>Palavra-chave<input name="palavra_chave" maxlength="30" placeholder="SIMULAR"></label>
    <label>Publicação de origem<select name="publicacao_id">
      <option value="">Desconhecida, sem atribuição</option>
      ${pecas.map(p => `<option value="${esc(p.id)}">${esc(p.titulo)}</option>`).join("")}
      </select></label>
    <label>Atribuição<select name="atribuicao">
      <option value="declarada">Declarada pelo cliente</option>
      <option value="provavel">Provável, sem comprovação</option>
      <option value="comprovada">Comprovada com referência</option>
      <option value="desconhecida">Desconhecida</option></select></label>
    <label>Referência da prova<input name="evidencia" maxlength="100" placeholder="Sem dados pessoais"></label>
    <label>Campanha<input name="campanha" maxlength="100"></label>
    <label>Interesse<input name="interesse" maxlength="100"></label>
    <label>Observações mínimas<input name="observacoes" maxlength="300"></label>
    <label>Canal<input name="canal" maxlength="40" placeholder="Instagram, WhatsApp, indicação"></label>
    <label>Modo do conteúdo<select name="modo"><option value="desconhecido">Desconhecido</option>
      <option value="presencial">Presencial</option><option value="faceless">Faceless</option></select></label>
    <label>Faixa de renda<input name="renda_faixa" maxlength="60" placeholder="Ex.: até 3 salários"></label>
    <label>FGTS<select name="fgts"><option value="nao_informado">Não informado</option>
      <option value="sim">Tem</option><option value="nao">Não tem</option></select></label>
    <label>Região pretendida<input name="regiao" maxlength="80"></label>
    <label>Prazo<input name="prazo" maxlength="60" placeholder="Ex.: 3 meses"></label>
    <label>Documentos<select name="documentos_status">
      <option value="nao_informado">Não informado</option><option value="pronto">Prontos</option>
      <option value="parcial">Parciais</option></select></label>
    <label>Etapa<select name="etapa">${ETAPAS_CRM.map(e =>
      `<option value="${e}">${esc(rotuloEtapa(e))}</option>`).join("")}</select></label>
    <label>Próxima ação<input name="proxima_acao" maxlength="200"></label>
    <label>Próximo retorno<input name="proximo_retorno" type="date"></label>
  </div><div class="acoes"><button class="primario" type="submit">Registrar conversa</button></div>
  <div id="conv-pendente" hidden>
    <p role="status">Há um envio sem confirmação nesta aba. Reenvie os mesmos dados
    para recuperar o registro ou confira a lista antes de iniciar outra interação.</p>
    <button type="button" id="conv-nova">Iniciar outra interação</button>
  </div></form>
  <div class="filtros">
    <input id="c-q" type="search" placeholder="Buscar nome, palavra, região" aria-label="Buscar conversa">
    <select id="c-etapa" aria-label="Filtrar por etapa"><option value="">Todas as etapas</option>
      ${ETAPAS_CRM.map(e => `<option value="${e}">${esc(rotuloEtapa(e))}</option>`).join("")}</select>
    <select id="c-origem" aria-label="Filtrar por origem"><option value="">Toda origem</option>
      <option value="comprovada">Atribuição comprovada</option>
      <option value="declarada">Declarada</option><option value="provavel">Provável</option>
      <option value="desconhecida">Origem desconhecida</option></select>
    <select id="c-teste" aria-label="Filtrar testes"><option value="0" selected>Sem testes (vista principal)</option>
      <option value="1">Mostrar testes marcados</option></select>
  </div><p id="conv-total" class="meta"></p><div id="lista-conversas" class="grade"></div>`;
  const desenha = () => {
    const q = $("#c-q").value.toLowerCase(), etapa = $("#c-etapa").value,
      origem = $("#c-origem").value, comTeste = $("#c-teste").value === "1";
    const lista = D.estado.conversas.filter(c =>
      (comTeste || !c.teste) && (!etapa || c.etapa === etapa) &&
      (!origem || c.origem.atribuicao === origem) &&
      JSON.stringify(c).toLowerCase().includes(q));
    $("#conv-total").textContent = `${lista.length} conversa(s) na lista · ` +
      `${lista.filter(c => c.teste).length} de teste, fora dos indicadores.`;
    $("#lista-conversas").innerHTML = lista.map(cardConversa).join("") ||
      vazio("Nenhuma conversa registrada",
        "Quando o primeiro SIMULAR chegar, registre aqui a origem e o próximo retorno.");
    $$(".form-conv").forEach(form => protegerFormulario(form,
      `form-conv-${form.dataset.conv}`, "Atualizando conversa…", async e => {
      try {
        const f = Object.fromEntries(new FormData(form));
        const j = await api(CRM_API + "/atualizar", {
          revisao: Number(form.dataset.revisao),
          id: form.dataset.conv, etapa: f.etapa, proxima_acao: f.proxima_acao,
          proximo_retorno: f.proximo_retorno, motivo_perda: f.motivo_perda,
          visita: { data: f.visita_data, realizada: f.visita_realizada === "sim" },
          proposta: { status: f.proposta_status } });
        integrarConversa(j);
      } catch (err) { mostrarErro(err.message); }
    }));
  };
  ["c-q", "c-etapa", "c-origem", "c-teste"].forEach(id =>
    $("#" + id).addEventListener("input", desenha));
  desenha();
  const aviso = $("#conv-pendente");
  try {
    aviso.hidden = !sessionStorage.getItem(CHAVE_CONVERSA);
  } catch {
    // A indisponibilidade do armazenamento não deve impedir a leitura do CRM.
  }
  $("#conv-nova").onclick = () => {
    if (emAndamento.has("form-conversa")) return;
    try {
      sessionStorage.removeItem(CHAVE_CONVERSA);
    } catch {
      return mostrarErro("Libere o armazenamento desta aba para iniciar outra interação.");
    }
    aviso.hidden = true;
    mostrarErro("");
  };
  protegerFormulario($("#form-conversa"), "form-conversa",
    "Registrando conversa…", async e => {
    try {
      const f = Object.fromEntries(new FormData(e.target));
      const peca = pecas.find(p => p.id === f.publicacao_id);
      f.origem = { publicacao_id: f.publicacao_id || "",
        publicacao_titulo: peca ? peca.titulo : "",
        palavra_chave: f.palavra_chave, canal: f.canal,
        versao: peca?.versao || null, evidencia: f.evidencia, campanha: f.campanha,
        atribuicao: f.publicacao_id ? f.atribuicao : "desconhecida" };
      if (peca && f.modo === "desconhecido" && peca.modo) f.modo = peca.modo;
      try {
        f.chave_idempotencia = sessionStorage.getItem(CHAVE_CONVERSA) || crypto.randomUUID();
        sessionStorage.setItem(CHAVE_CONVERSA, f.chave_idempotencia);
      } catch {
        return mostrarErro("Envio não iniciado. Use uma conexão segura e libere o armazenamento desta aba.");
      }
      const j = await api(CRM_API, f);
      if (!j.ok || !j.resultados || j.conversa?.chave_idempotencia !== f.chave_idempotencia)
        throw new Error("O servidor não confirmou esta operação.");
      integrarConversa(j);
      sessionStorage.removeItem(CHAVE_CONVERSA);
      $("#conv-pendente").hidden = true;
      mostrarErro("");
      abrirAba("conversas");
    } catch (err) {
      aviso.hidden = false;
      mostrarErro(err.message);
    }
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
  const r = D.resultados || {};
  const rec = r.recomendacao || {};
  const modo = m => {
    const x = (r.por_modo || {})[m] || {};
    return `<article class="card"><h3>${esc(m)}</h3>
      <p><strong>${traco(x.conversas)}</strong> conversa(s) ·
      <strong>${traco(x.qualificadas)}</strong> qualificada(s) ·
      taxa de qualificação <strong>${pct(x.taxa_qualificacao)}</strong></p>
      <p class="meta">${esc(x.leitura || "sem registro")}</p></article>`;
  };
  $("[data-painel=resultados]").innerHTML = `
  <p class="eyebrow">Prova comercial</p><h2>Resultados</h2>
  <p>${esc(r.regra || "Só registros existentes.")} Testes excluídos:
  ${esc((r.excluidos || {}).testes ?? 0)} · duplicidades excluídas:
  ${esc((r.excluidos || {}).duplicidades ?? 0)}.</p>
  ${r.tem_registro ? "" : `<div class="alertas"><strong>Sem registro real ainda.</strong>
    Traço significa ausência de registro, não zero e não resultado ruim.</div>`}
  <div class="kpi-grade">
    <div class="kpi"><strong>${traco(r.conversas)}</strong><span>Conversas reais</span></div>
    <div class="kpi"><strong>${traco(r.qualificadas)}</strong><span>Qualificadas · taxa ${pct((r.taxas || {}).qualificacao)}</span></div>
    <div class="kpi"><strong>${traco(r.visitas_realizadas)}</strong><span>Visitas realizadas de ${traco(r.visitas_agendadas)} agendada(s)</span></div>
    <div class="kpi"><strong>${traco(r.propostas)}</strong><span>Propostas</span></div>
    <div class="kpi"><strong>${traco(r.vendas)}</strong><span>Vendas · taxa ${pct((r.taxas || {}).venda)}</span></div>
    <div class="kpi"><strong>${traco(r.perdas)}</strong><span>Perdas registradas</span></div>
    <div class="kpi"><strong>${traco(r.indicacoes)}</strong><span>Indicações recebidas</span></div>
    <div class="kpi"><strong>${traco((r.atribuicao || {}).comprovada)}</strong>
      <span>Atribuição comprovada · ${traco((r.atribuicao || {}).desconhecida)} desconhecida, sem atribuição</span></div>
  </div>
  <p>Período de cadastro · ${esc(r.periodo?.inicio || "—")} a ${esc(r.periodo?.fim || "—")}
    · ${esc(r.periodo?.sem_data ?? 0)} sem data · Base das taxas · ${traco(r.conversas)} conversas.</p>
  <p>Declaradas · ${traco(r.atribuicao?.declarada)} · Prováveis · ${traco(r.atribuicao?.provavel)}.
    Somente origens comprovadas recebem crédito.</p>
  <p class="regra">Taxas só aparecem com amostra mínima de ${esc(r.amostra_minima ?? 10)}
  conversas reais. Abaixo disso, traço e nenhuma conclusão.</p>
  <div class="secao-cabeca"><div><h2>Funil por etapa</h2></div></div>
  <div class="kpi-grade">${ETAPAS_CRM.map(e =>
    `<div class="kpi"><strong>${traco((r.por_etapa || {})[e])}</strong>
     <span>${esc(rotuloEtapa(e))}</span></div>`).join("")}</div>
  <div class="secao-cabeca"><div><h2>Presencial x faceless</h2>
    <p>Comparação só conclui com amostra suficiente dos dois lados.</p></div></div>
  <div class="grade-2">${modo("presencial")}${modo("faceless")}</div>
  <div class="grade-2">
    <article class="card"><h3>Atribuição por publicação</h3>
      ${((r.atribuicao || {}).por_publicacao || []).map(x =>
        `<p><strong>${esc(x.publicacao_titulo || x.publicacao_id)} ${x.versao ? "v" + esc(x.versao) : ""}</strong> ·
        palavra ${esc(x.palavra_chave || "—")} · ${esc(x.conversas)} conversa(s) ·
        ${esc(x.qualificadas)} qualificada(s)</p>`).join("") ||
        "<p>Nenhuma atribuição comprovada ainda. Origem desconhecida não recebe crédito.</p>"}
    </article>
    <article class="card"><h3>Motivos de perda</h3>
      ${Object.entries(r.perda_motivos || {}).map(([m, n]) =>
        `<p>${esc(m)}: <strong>${esc(n)}</strong></p>`).join("") ||
        "<p>Nenhuma perda registrada.</p>"}
    </article>
  </div>
  <section class="card"><h3>Recomendação com evidência</h3>
    <p><strong>${esc(rec.texto || "Sem recomendação ainda.")}</strong></p>
    <p>Evidência: ${esc(rec.evidencia || "sem registro")}</p>
    <p class="meta">Limite: ${esc(rec.limite || "não altera calendário nem gasto.")}</p>
  </section>`;
}

function renderMarca() {
  const m = D.estado.marca || {};
  const kit = m.kit || D.kit_padrao;
  $("[data-painel=marca]").innerHTML = `
  <p class="eyebrow">Identidade autoral</p><h2>Marca</h2>
  <form id="form-marca" class="card"><h3>Editar marca</h3>
    <div class="form-grade">
      <label>Identidade<input name="identidade" maxlength="200" required value="${esc(m.identidade || "André Fernandes — Inteligência Imobiliária")}"></label>
      <label>Público da marca<input name="publico" maxlength="60" required value="${esc(m.publico || "Primeiro imóvel em São Paulo")}"></label>
      <label>Assinatura editorial<input name="assinatura" maxlength="120" required value="${esc(m.assinatura || "Entra. Eu te mostro a conta.")}"></label>
    </div>
    <fieldset id="marca-kit"><legend>Cores da marca</legend>
      ${[["fundo","Fundo"],["texto","Texto"],["destaque","Destaque"]].map(([k,n]) =>
        `<label>${n}<input type="color" data-marca-kit="${k}" value="${esc(kit[k])}"></label>`).join("")}
      ${[["tamanho","Tamanho máximo (px)",[48,60,72]],["espaco","Entrelinha (%)",[110,125,140]],
        ["alinhamento","Alinhamento",["start","middle","end"],["Esquerda","Centro","Direita"]],
        ["contraste","Contraste",["livre","alto"],["Cor escolhida","Alto · preto ou branco"]],
        ["posicao","Marca no rodapé",["left","right"],["Esquerda","Direita"]]].map(([k,n,op,labels]) =>
        `<label>${n}<select data-marca-kit="${k}">${op.map((v,i) =>
          `<option value="${v}" ${String(v)===String(kit[k])?"selected":""}>${labels?.[i] || v}</option>`).join("")}</select></label>`).join("")}
    </fieldset>
    ${[["pilares","Pilares · um por linha"],["proibicoes","Expressões e ações proibidas"],["bons","Bons exemplos"],["maus","Exemplos ruins"]].map(([k,n]) =>
      `<label>${n}<textarea name="${k}" rows="3" maxlength="${k === "pilares" ? 500 : 1000}">${esc(m[k] || D.estado.oficina?.[k] || "")}</textarea></label>`).join("")}
    <div class="acoes"><button class="primario" type="submit">Salvar marca</button></div>
    <p id="marca-status" role="status"></p>
  </form>
  <div class="grade-2">
    <article class="card"><h3>Posicionamento</h3>
      <p>${esc(m.identidade || "André Fernandes — Inteligência Imobiliária")}. Corretor autônomo em São Paulo
      inteira, primeiro imóvel e Minha Casa Minha Vida sem promessa.</p>
      <p><strong>Público:</strong> ${esc(m.publico || "Primeiro imóvel em São Paulo")}</p>
      <p><strong>Assinatura editorial:</strong> ${esc(m.assinatura || "Entra. Eu te mostro a conta.")}</p></article>
    <article class="card"><h3>Peça limpa, cor livre</h3>
      <p>Marca dágua @Afernandescorretor em zona segura, nunca em frente ao rosto. CRECI só quando Andre quiser/comandar explicitamente, nunca automaticamente; risco registrado.</p></article>
  </div>`;
  protegerFormulario($("#form-marca"), "form-marca", "Salvando marca…", async e => {
    try {
      const dados = Object.fromEntries(new FormData(e.target));
      dados.kit = Object.fromEntries($$("[data-marca-kit]").map(el => [el.dataset.marcaKit, el.value]));
      const j = await api("/api/marca", dados);
      D.estado = j.estado;
      await recarregarEstado();
      abrirAba("marca");
      const status = $("#marca-status");
      if (status) status.textContent = "Marca salva.";
    } catch (erro) { $("#marca-status").textContent = erro.message; }
  });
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
async function recarregarEstado() {
  const r = await fetch("/api/v1/dashboard");
  if (r.ok) { const j = await r.json(); D = { ...D, ...j, base: {...j.base, biblia: D.base.biblia} }; }
  renderTudo();
}
function renderTudo() {
  renderHoje(); renderCriar(); renderCalendario(); renderBiblioteca();
  renderImagens(); renderConversas(); renderAgencia(); renderResultados();
  renderMarca(); renderOficina(); renderEstrategia(); renderAF(); renderCompliance(); abrirAba(abaAtual);
}

document.addEventListener("click", async e => {
  const critico = e.target.closest("[data-p2],[data-criar-teste]," +
    "[data-provar-backup],[data-conversa-teste],[data-status]," +
    "[data-exportar],[data-restaurar],[data-usar-cal],[data-usar-biblia]");
  if (critico) {
    if (critico.disabled || critico.dataset.ocupado) return;
    const chave = "clique-" + (critico.dataset.conversaTeste !== undefined
      ? "conversa-teste" : critico.dataset.p2 !== undefined ? "p2-001"
      : critico.dataset.criarTeste !== undefined ? "peca-teste"
      : critico.dataset.provarBackup !== undefined ? "backup"
      : critico.dataset.status ? `status-${critico.dataset.id}-${critico.dataset.status}`
      : critico.dataset.exportar ? `exportar-${critico.dataset.exportar}`
      : critico.dataset.restaurar ? `restaurar-${critico.dataset.restaurar}`
      : critico.dataset.usarCal ? `usar-cal-${critico.dataset.usarCal}`
      : `usar-biblia-${critico.dataset.usarBiblia}`);
    const rotulo = critico.dataset.conversaTeste !== undefined
      ? "Criando teste CRM…" : critico.dataset.provarBackup !== undefined
      ? "Provando backup…" : critico.dataset.exportar ? "Exportando…"
      : critico.dataset.status === "aprovada" ? "Aprovando…"
      : "Aguarde, processando…";
    await acaoCritica(critico, chave, rotulo, () => tratarClique(e));
    return;
  }
  await tratarClique(e);
});
async function tratarClique(e) {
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
    if (e.target.closest("[data-conversa-teste]")) {
      const j = await api(CRM_API + "/teste", { nome: "Fluxo CRM",
        chave_idempotencia: "crm-teste-fluxo-v1",
        palavra_chave: "TESTE", canal: "teste isolado", etapa: "recepcao",
        proxima_acao: "Conferir o fluxo e apagar da leitura comercial" });
      integrarConversa(j); return;
    }
    const detalhe = e.target.closest("[data-detalhe]");
    if (detalhe) {
      detalheId = detalhe.dataset.detalhe; renderTudo(); abrirAba("criar"); return;
    }
    const versaoAtual = id => D.estado.pecas.find(p => p.id === id)?.versao;
    const status = e.target.closest("[data-status]");
    if (status) {
      const j = await api("/api/pecas/status",
        { id: status.dataset.id, versao_esperada: versaoAtual(status.dataset.id), status: status.dataset.status });
      D.estado = j.estado; renderTudo(); return;
    }
    const exportar = e.target.closest("[data-exportar]");
    if (exportar) {
      const j = await api("/api/pecas/exportar", { id: exportar.dataset.exportar, versao_esperada: versaoAtual(exportar.dataset.exportar) });
      const lote = exportar.hasAttribute("data-lote-png");
      const blob = lote ? await carrosselZip(j.pacote) :
        new Blob([JSON.stringify(j.pacote, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `pacote-${j.pacote.id}-v${j.pacote.versao}.${lote ? "zip" : "json"}`; a.click();
      URL.revokeObjectURL(a.href); return;
    }
    const restaurar = e.target.closest("[data-restaurar]");
    if (restaurar) {
      const j = await api("/api/pecas/restaurar-versao",
        { id: restaurar.dataset.restaurar, versao_esperada: versaoAtual(restaurar.dataset.restaurar), versao: Number(restaurar.dataset.versao) });
      D.estado = j.estado; renderTudo(); abrirAba("criar"); return;
    }
    const usarCal = e.target.closest("[data-usar-cal]");
    if (usarCal) {
      const item = (D.calendario?.itens || []).find(i => i.id === usarCal.dataset.usarCal);
      const x = D.base.esteira.find(i => i.ID === usarCal.dataset.usarCal);
      const j = await api("/api/pecas", { titulo: x.Gancho, formato: x.Formato,
        data: item?.data_planejada || "", calendario_id: x.ID,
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
}
function renderOficina() {
  const painel = $("[data-painel=oficina]");
  const m = D.estado.oficina || {};
  const kit = m.kit || D.kit_padrao;
  const prioridade = p => p.compliance?.bloqueios?.length ? 0 : aprovada(p) ? 2 : 1;
  const fila = D.estado.pecas.filter(p => !p.teste &&
    ["rascunho", "aprovada"].includes(p.status)).reverse().sort((a, b) => prioridade(a) - prioridade(b));
  const anterior = $("video", painel);
  if (anterior?.src) URL.revokeObjectURL(anterior.src);
  painel.innerHTML = `
    <p class="eyebrow">Plano da semana · meta de 30 minutos</p>
    <h2>Da dúvida à conversa</h2>
    <p>5 min para a marca · 5 para referências · 10 para roteiros · 10 para revisar</p>
    <div class="grade-2">
    <form id="plano" class="card">
      <h3>Memória de marca</h3>
      <details><summary>Pilares, limites e exemplos</summary>
        <p>Um item por linha. Os pilares alternam entre os roteiros. Os bons exemplos orientam o estilo. Expressões proibidas e exemplos ruins bloqueiam correspondências literais, sem distinguir acentos.</p>
        ${[["pilares","Pilares • até 60 caracteres por linha"],["proibicoes","Expressões e ações proibidas"],["bons","Bons exemplos"],["maus","Exemplos ruins"]].map(([k,n]) =>
          `<label>${n}<textarea rows="3" data-regra name="${k}" maxlength="${k === "pilares" ? 500 : 1000}">${esc(m[k])}</textarea></label>`).join("")}
        <button id="salvar-regras" type="button">Salvar diretrizes sem gerar</button>
        <p role="status" id="regras-status"></p>
      </details>
      <label>Público desta geração (independente da Marca)<input required name="publico" maxlength="60" value="${esc(m.publico || D.estado.marca?.publico || "Primeiro imóvel em São Paulo")}"></label>
      <p class="meta">Editar aqui não altera o público salvo na aba Marca.</p>
      <label>Quantidade de rascunhos<select name="quantidade">
        <option value="1" selected>1 rascunho (padrão)</option>
        <option value="3">3 rascunhos · topo, meio e fundo</option></select></label>
      <label>Tom<select name="tom"><option value="direto">Direto</option><option value="acolhedor">Acolhedor</option></select></label>
      <label>Bio pública para análise<textarea name="bio" maxlength="320">${esc(m.bio)}</textarea></label>
      <label>Tema da semana<input name="tema" required maxlength="64" value="${esc(m.tema)}" placeholder="Primeiro apartamento em São Paulo"></label>
      <label>Modelo<select name="modelo">${Object.entries(D.modelos).map(([id, nome]) =>
        `<option value="${esc(id)}">${esc(nome)}</option>`).join("")}<option value="guia">Guia · 4 páginas</option><option value="pergunta">Pergunta · 3 páginas</option></select></label>
      <fieldset id="kit"><legend>Kit de marca · oito modelos novos</legend>
        <p>Guia e Pergunta preservam o estilo anterior.</p>
        ${[["fundo","Fundo"],["texto","Texto"],["destaque","Destaque"]].map(([k,n]) =>
          `<label>${n}<input type="color" data-kit="${k}" value="${esc(kit[k])}"></label>`).join("")}
        ${[["tamanho","Tamanho máximo (px)",[48,60,72]],["espaco","Entrelinha (%)",[110,125,140]],
          ["alinhamento","Alinhamento",["start","middle","end"],["Esquerda","Centro","Direita"]],
          ["contraste","Contraste",["livre","alto"],["Cor escolhida","Alto · preto ou branco"]],
          ["posicao","Marca no rodapé",["left","right"],["Esquerda","Direita"]]].map(([k,n,op,labels]) =>
          `<label>${n}<select data-kit="${k}">${op.map((v,i) =>
            `<option value="${v}" ${String(v)===kit[k]?"selected":""}>${labels?.[i] || v}</option>`).join("")}</select></label>`).join("")}
      </fieldset>
      <label>Referências · uma por linha, sem dados pessoais<textarea name="referencias" maxlength="2000">${esc(m.referencias)}</textarea></label>
      <label>Importar notas .txt (substitui o campo)<input id="notas" type="file" accept=".txt"></label>
      <label>Referência visual local · PNG ou JPEG até 4 MB<input id="amostra" type="file" accept="image/png,image/jpeg"></label>
      <p id="visual" role="status"></p>
      <button class="primario">Criar rascunho(s)</button>
      <button type="button" id="analisar">Analisar referência</button>
      <p id="leitura" style="white-space:pre-line" role="status"></p>
      <details id="literal"><summary>Texto exato · arte independente</summary>
        <p>Use um dos oito modelos novos. Uma caixa por página, sem sugestões na arte. A fonte diminui para caber.</p>
        <div id="folhas"></div>
        <button type="button" id="mais">Adicionar página</button>
        <button type="button" id="exato">Criar arte exata</button>
      </details>
      <p role="status" id="retorno"></p>
    </form>
    <div>
      <article class="card"><h3>Revisão da última bio salva</h3>
        ${(D.revisao_bio || []).map(x => `<p>${esc(x)}</p>`).join("")}
        <p>${esc(D.resultados?.recomendacao?.texto)}</p></article>
      <article class="card"><h3>Corte assistido · prévia local</h3>
        <p>Teste o gancho nos primeiros 15 segundos. Ajuste até incluir o convite. Sem envio ou renderização.</p>
        <input aria-label="Vídeo local" id="clipe" type="file" accept="video/*">
        <video style="width:100%;max-height:300px" controls playsinline></video>
        <label>Início em segundos<input type="number" id="inicio" min="0" step="any" value="0"></label>
        <label>Fim em segundos<input type="number" id="fim" min="0" step="any"></label>
        <button id="marcar-a">Início aqui</button>
        <button id="marcar-b">Fim aqui</button>
        <button id="trecho" disabled>Reproduzir trecho</button>
        <p role="status" id="aviso-video"></p>
      </article>
    </div></div>
    <h2>Fila manual · ${fila.length}</h2>
    <p>Abra o detalhe para revisar. A aprovação e a exportação são individuais.</p>
    ${fila.map(p => {
      const ajustes = [...(p.compliance?.bloqueios || []), ...(p.compliance?.alertas || [])];
      if (!p.cta) ajustes.push("Defina uma palavra para rastrear a conversa.");
      return `<article class="card"><p class="eyebrow">${["1 · Corrigir bloqueios", "2 · Revisar", "3 · Aprovada para exportação"][prioridade(p)]}
        ${esc(p.estrategia?.funil || "")}</p><h3>${esc(p.titulo)}</h3>
        <p>${esc(ajustes.join(" ") || "Confira se o gancho leva à chamada final.")}</p>
        ${["oficina","texto-exato"].includes(p.origem) && !aprovada(p) ? `<details><summary>Editar roteiro e páginas</summary>
          <form data-edicao="${esc(p.id)}">
            ${p.origem === "oficina" ? `<label>Roteiro<textarea required rows="6" name="roteiro" maxlength="8000">${esc(p.roteiro)}</textarea></label>` : ""}
            ${p.paginas.map((pg, i) => `<label>Página ${i+1}${p.origem === "oficina" ? `<input required name="titulo${i}" maxlength="90" value="${esc(pg.titulo)}">` : ""}
              <textarea name="texto${i}" required maxlength="400"></textarea></label>`).join("")}
            ${p.arte?.kit ? '<label><input name="aplicar" type="checkbox"> Aplicar ajustes atuais do kit</label>' : ""}
            <button>Salvar nova versão</button>
          </form></details>` : ""}
        <p data-horario class="meta"></p>
        <details><summary>Preparar publicação manual</summary>
          <form data-preparo="${esc(p.id)}"><fieldset disabled>
            <legend>Organização neste navegador</legend>
            <label>Legenda do post<textarea name="legenda" maxlength="2200" rows="4">${esc(p.legenda || p.copy?.legenda || "")}</textarea></label>
            <label>Capa ${p.paginas?.length ? `<select name="capa">${p.paginas.map((pg,i)=>
              `<option value="${i+1}">Página ${i+1} • ${esc(pg.titulo || pg.texto?.slice(0,40))}</option>`).join("")}</select>`
              : '<input name="capa" placeholder="Nome do arquivo de capa autorizado" maxlength="180">'}</label>
            <label>Texto alternativo<textarea name="alt" maxlength="1000"></textarea></label>
            <label>Colaboradores opcionais<input name="colaboradores" maxlength="300" placeholder="@perfil, @perfil2"></label>
            <label>Privacidade<select name="privacidade"><option value="">Escolha</option><option>Privado</option><option>Restrito</option><option>Público</option></select></label>
            <label>Data e hora internas opcionais<input type="datetime-local" name="interno"></label>
            <p>Somente organização. Não dispara ações, convites ou lembretes.</p>
            <label><input type="checkbox" name="revisado"> Conferi texto, capa, permissões e privacidade. Esta preparação não altera a aprovação da peça.</label>
            <button type="submit">Validar preparação</button>
            <button type="button" data-limpar-fila>Limpar preparação</button>
          </fieldset><output role="status"></output></form>
        </details>
        <button data-detalhe="${esc(p.id)}">Revisar peça</button></article>`;
    }).join("") || "<p>Crie seu primeiro plano acima.</p>"}`;
  for (const form of $$("[data-preparo]", painel))
    ligarFila(form, fila.find(p=>p.id === form.dataset.preparo), bancoLocal);
  for (const editor of $$("[data-edicao]", painel)) {
    const p = fila.find(item => item.id === editor.dataset.edicao);
    p.paginas.forEach((pg, i) => { editor.elements["texto" + i].value = pg.texto; });
    protegerFormulario(editor, "oficina-editar-" + editor.dataset.edicao,
      "Salvando…", async e => {
      const f = new FormData(editor);
      const paginas = p.paginas.map((pg, i) => ({ ...pg,
        titulo: f.get("titulo" + i) ?? "", texto: f.get("texto" + i) }));
      const campos = { paginas };
      if (p.origem === "oficina") campos.roteiro = f.get("roteiro");
      else campos.titulo = paginas[0].texto.trim().split("\n")[0].slice(0, 80);
      if (f.has("aplicar")) campos.arte = { ...p.arte, kit: lerKit() };
      try {
        await api("/api/pecas/atualizar", { id: p.id, versao_esperada: p.versao, campos });
        await recarregarEstado();
      } catch (erro) { mostrarErro(erro.message); }
    });
  }
  const form = $("#plano");
  $("#salvar-regras").onclick = e => acaoCritica(e.currentTarget, "marca", "Salvando…", async () => {
    const dados = Object.fromEntries($$("[data-regra]", form).map(el => [el.name, el.value]));
    try {
      D.estado = (await api("/api/oficina/marca", dados)).estado;
      $("#regras-status").textContent = "Diretrizes salvas.";
    } catch (erro) { $("#regras-status").textContent = erro.message; }
  });
  form.elements.tom.value = m.tom || "direto";
  form.elements.modelo.value = m.modelo || "capa";
  const lerKit = () => Object.fromEntries($$("[data-kit]", form).map(el => [el.dataset.kit, el.value]));
  const folha = () => {
    if ($$("#folhas textarea").length >= 10) return;
    const label = document.createElement("label");
    label.innerHTML = `Página <textarea maxlength="400" rows="4"></textarea><button type="button">Remover</button>`;
    $("button", label).onclick = () => label.remove();
    $("#folhas").append(label);
  };
  folha();
  $("#mais").onclick = folha;
  $("#exato").onclick = e => acaoCritica(e.currentTarget, "oficina-exato",
    "Criando arte…", async () => {
    try {
      const textos = $$("#folhas textarea").map(t => t.value);
      const j = await api("/api/oficina/exato", { textos, kit: lerKit(), modelo: form.elements.modelo.value });
      detalheId = j.estado.pecas.at(-1).id;
      await recarregarEstado();
      abrirAba("criar");
    } catch (erro) { $("#retorno").textContent = erro.message; }
  });
  const analisar = async () => {
    const leitura = $("#leitura");
    try {
      const j = await api("/api/oficina/analisar", { referencia: form.elements.referencias.value });
      leitura.textContent = [j.gancho, j.estrutura, "Visual inferido do texto • " + j.visual,
        "Fonte • " + (j.fonte.join(" ") || "sem bloqueio detectado"),
        "Sugestão independente • " + j.proposta,
        "Adaptação • " + (j.adaptacao.join(" ") || "revisar antes de usar")].join("\n");
    } catch (erro) { leitura.textContent = erro.message; }
  };
  $("#analisar").onclick = e => acaoCritica(e.currentTarget, "oficina-analisar",
    "Analisando…", analisar);
  $("#amostra").onchange = async e => {
    const arquivo = e.target.files[0], saida = $("#visual");
    if (!arquivo) return;
    try { saida.textContent = await lerAmostra(arquivo); }
    catch { saida.textContent = "Escolha uma imagem PNG ou JPEG válida de até 4 MB."; }
  };
  $("#notas").onchange = async e => {
    const f = e.target.files[0];
    if (!f) return;
    const notas = f.size <= 8000 ? await f.text() : null;
    if (notas === null || notas.length > 2000) {
      $("#retorno").textContent = "Use até 2.000 caracteres.";
      return;
    }
    form.elements.referencias.value = notas;
    await analisar();
  };
  protegerFormulario(form, "oficina-plano", "Criando rascunho(s)…", async () => {
    try {
      const dados = { ...Object.fromEntries(new FormData(form)), kit: lerKit() };
      await api("/api/oficina/plano", dados);
      await recarregarEstado();
      $("#retorno").textContent = dados.quantidade === "3"
        ? "Três rascunhos na fila manual." : "Um rascunho na fila manual.";
    } catch (erro) { $("#retorno").textContent = erro.message; }
  });
  configurarTrecho($("video", painel));
}

async function lerAmostra(arquivo) {
  if (!["image/png","image/jpeg"].includes(arquivo.type) || arquivo.size > 4000000) {
    throw new Error("Imagem incompatível");
  }
  const imagem = await createImageBitmap(arquivo, { resizeWidth: 48, resizeHeight: 48 });
  const tela = document.createElement("canvas");
  tela.width = tela.height = 48;
  const ctx = tela.getContext("2d");
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, 48, 48);
  ctx.drawImage(imagem, 0, 0);
  imagem.close();
  const rgba = ctx.getImageData(0, 0, 48, 48).data;
  let soma = 0, quadrados = 0;
  for (let i = 0; i < rgba.length; i += 4) {
    const luz = (299 * rgba[i] + 587 * rgba[i+1] + 114 * rgba[i+2]) / 1000;
    soma += luz;
    quadrados += luz * luz;
  }
  const media = soma / (48 * 48);
  const variacao = quadrados / (48 * 48) - media * media;
  return (media < 128 ? "Imagem escura. " : "Imagem clara. ") +
    (variacao < 1600 ? "Pouca variação de luz. Experimente alto contraste no kit." :
      "Variação forte de luz. Prefira um fundo sólido com uma ideia por página.");
}

function configurarTrecho(video) {
  let limite = Infinity;
  const aviso = $("#aviso-video"), botao = $("#trecho");
  $("#clipe").onchange = e => {
    const f = e.target.files[0];
    if (!f) return;
    if (video.src) URL.revokeObjectURL(video.src);
    limite = Infinity;
    botao.disabled = true;
    aviso.textContent = "";
    video.src = URL.createObjectURL(f);
  };
  $("#marcar-a").onclick = () => { $("#inicio").value = video.currentTime; };
  $("#marcar-b").onclick = () => { $("#fim").value = video.currentTime; };
  video.onerror = () => { aviso.textContent = "Formato indisponível neste navegador."; };
  video.onloadedmetadata = () => {
    $("#inicio").value = 0;
    $("#fim").value = Math.min(15, video.duration);
    botao.disabled = !Number.isFinite(video.duration);
  };
  botao.onclick = async () => {
    const a = $("#inicio").valueAsNumber, b = $("#fim").valueAsNumber;
    if (!(0 <= a && a < b && b <= video.duration)) {
      aviso.textContent = "Confira o início e o fim dentro da duração do vídeo.";
      return;
    }
    limite = b;
    video.currentTime = a;
    aviso.textContent = "Prévia de " + (b - a).toFixed(1) + " s";
    try { await video.play(); }
    catch { aviso.textContent = "Não foi possível reproduzir."; }
  };
  video.ontimeupdate = () => {
    if (video.currentTime >= limite) {
      video.pause();
      limite = Infinity;
    }
  };
}

document.addEventListener("DOMContentLoaded", carregar);

// ZIP sem recompressão. Os PNGs já são comprimidos pelo navegador.
function zipSimples(arquivos) {
  const local = [], central = [], encoder = new TextEncoder();
  const u16 = n => [n & 255, (n >>> 8) & 255];
  const u32 = n => [...u16(n), ...u16(n >>> 16)];
  let deslocamento = 0;
  for (const [nome, dados] of arquivos) {
    let crc = -1;
    for (const byte of dados) {
      crc ^= byte;
      for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
    }
    const nomeBytes = encoder.encode(nome);
    const campos = [...u16(20), ...u16(2048), ...u16(0), ...u16(0), ...u16(33),
      ...u32(~crc), ...u32(dados.length), ...u32(dados.length), ...u16(nomeBytes.length), ...u16(0)];
    const cab = Uint8Array.of(...u32(0x04034b50), ...campos, ...nomeBytes);
    local.push(cab, dados);
    central.push(Uint8Array.of(...u32(0x02014b50), ...u16(20), ...campos,
      ...u16(0), ...u16(0), ...u16(0), ...u32(0), ...u32(deslocamento), ...nomeBytes));
    deslocamento += cab.length + dados.length;
  }
  const fim = Uint8Array.of(...u32(0x06054b50), ...u32(0), ...u16(central.length),
    ...u16(central.length), ...u32(central.reduce((n, c) => n + c.length, 0)), ...u32(deslocamento), ...u16(0));
  return new Blob([...local, ...central, fim], {type: "application/zip"});
}

async function carrosselZip({arte_svg, paginas, legenda}) {
  if (!legenda?.trim()) throw new Error("Preencha a legenda e aprove a nova versão.");
  if (!paginas?.length || paginas.length !== arte_svg?.length) throw new Error("Lote incompleto.");
  const arquivos = [], canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  for (const [i, svg] of arte_svg.entries()) {
    const img = new Image();
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    await img.decode();
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    ctx.drawImage(img, 0, 0);
    const png = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
    if (!png) throw new Error("Falha na página " + (i + 1));
    arquivos.push([String(i + 1).padStart(Math.max(2, String(paginas.length).length), "0") + ".png",
      new Uint8Array(await png.arrayBuffer())]);
  }
  arquivos.push(["legenda.txt", new TextEncoder().encode(legenda)]);
  return zipSimples(arquivos);
}
