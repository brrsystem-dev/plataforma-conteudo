let estado = null;
function esc(s){return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function fmtData(utc){ const d = new Date(String(utc || '').replace(' ', 'T') + 'Z'); if (isNaN(d)) return String(utc || ''); return d.toLocaleString('pt-BR', {timeZone: 'America/Sao_Paulo', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit'}); }
function fmtDia(utc, plusDias){ const d = new Date(String(utc || '').replace(' ', 'T') + 'Z'); if (isNaN(d)) return String(utc || ''); d.setUTCDate(d.getUTCDate() + (plusDias || 0)); return d.toLocaleDateString('pt-BR', {timeZone: 'America/Sao_Paulo', weekday: 'short', day: '2-digit', month: '2-digit', year: 'numeric'}); }
async function api(path, body){
  const r = await fetch(path, {method: body ? 'POST' : 'GET', headers: {'Content-Type': 'application/json'}, body: body ? JSON.stringify(body) : undefined});
  const d = await r.json().catch(() => ({}));
  if(!r.ok) throw new Error(d.error || ('Erro ' + r.status));
  return d;
}
async function login(){
  const senha = document.getElementById('senha').value;
  try { await api('/login', {senha}); document.getElementById('login').hidden = true; document.getElementById('app').hidden = false; document.getElementById('login-erro').textContent = ''; await carregar(); }
  catch(e){ document.getElementById('login-erro').textContent = e.message; }
}
async function carregar(){ try { estado = await api('/state'); render(); } catch(e){ document.getElementById('msg').textContent = e.message; } }
async function gerar(count){
  const offset = parseInt(document.getElementById('offset').value || '0', 10);
  const key = 'ui-semana-' + offset + '-count' + count;
  document.getElementById('msg').textContent = 'Gerando...';
  try { await api('/generate', {key, count, semana_offset: offset}); await carregar(); document.getElementById('msg').textContent = 'Semana gerada.'; }
  catch(e){ document.getElementById('msg').textContent = e.message; }
}
function aba(nome){
  document.querySelectorAll('.aba').forEach(s => s.hidden = true);
  const el = document.getElementById('aba-' + nome); if(el) el.hidden = false;
  render();
}
function cardPeca(p){
  const checks = Object.entries(p.checks || {}).map(([k, v]) => '<span class="badge">' + (v ? '✓ ' : '✗ ') + esc(k) + '</span>').join(' ');
  const travado = estado && estado.dev;
  const acoesAprovacao = travado
    ? '<p><strong>🔒 Aprovar e Exportar travados no modo dev sem senha.</strong> Só gerar e revisar aqui; nada aprovado vale para publicação.</p>'
    : '<button onclick="aprovar(\'' + esc(p.id) + '\')">Aprovar</button>'
    + '<button onclick="exportar(\'' + esc(p.id) + '\')">Exportar</button>';
  return '<article class="card" id="peca-' + esc(p.id) + '"><h3>' + esc(p.title) + '</h3>'
    + '<p><span class="badge">' + esc(p.theme || '') + '</span> <span class="badge">' + esc(p.format || '') + '</span> <span class="badge">' + esc(p.status || '') + '</span> <span class="badge">v' + esc(p.version) + '</span> <span class="badge">' + esc(p.keyword || '') + '</span></p>'
    + '<p>' + esc(p.body) + '</p><p><strong>CTA:</strong> ' + esc(p.cta) + '</p>'
    + '<img src="/arte/' + esc(p.id) + '?formato=1080x1350" alt="Arte da peça">'
    + '<label>Título <textarea id="t-' + esc(p.id) + '">' + esc(p.title) + '</textarea></label>'
    + '<label>Legenda <textarea id="c-' + esc(p.id) + '">' + esc(p.caption) + '</textarea></label>'
    + '<div>' + checks + '</div>'
    + '<button onclick="salvar(\'' + esc(p.id) + '\')">Salvar edição</button>'
    + '<button onclick="regen(\'' + esc(p.id) + '\', \'title\')">Novo título</button>'
    + acoesAprovacao
    + '<button onclick="avancar(\'' + esc(p.id) + '\', \'\')">Novo contato</button>'
    + '<pre id="exp-' + esc(p.id) + '"></pre></article>';
}
async function salvar(id){
  const title = document.getElementById('t-' + id).value;
  const caption = document.getElementById('c-' + id).value;
  try { const r = await api('/edit', {piece: id, campos: {title, caption}}); document.getElementById('msg').textContent = 'Editado: v' + r.version + (r.compliance_ok ? ' (compliance ok)' : ' (falta: ' + (r.faltando || []).join(', ') + ')'); await carregar(); }
  catch(e){ document.getElementById('msg').textContent = e.message; }
}
async function regen(id, campo){ try { await api('/regen', {piece: id, campo}); await carregar(); } catch(e){ document.getElementById('msg').textContent = e.message; } }
async function aprovar(id){ try { const r = await api('/approve', {piece: id}); document.getElementById('msg').textContent = 'Aprovada v' + r.version + (r.aviso ? ' — ' + r.aviso : ''); await carregar(); } catch(e){ document.getElementById('msg').textContent = e.message; } }
async function exportar(id){ try { const r = await api('/export', {piece: id}); document.getElementById('exp-' + id).textContent = JSON.stringify(r, null, 2); } catch(e){ document.getElementById('msg').textContent = e.message; } }
async function avancar(piece, contact){ try { const r = await api('/advance', {piece, contact}); document.getElementById('msg').textContent = 'Contato ' + r.id; await carregar(); } catch(e){ document.getElementById('msg').textContent = e.message; } }
function lerArquivo(input){ return new Promise(res => { const f = input.files && input.files[0]; if(!f) return res(''); const r = new FileReader(); r.onload = () => res(String(r.result)); r.readAsDataURL(f); }); }
async function salvarMarca(){
  const logo = await lerArquivo(document.getElementById('logo'));
  const foto = await lerArquivo(document.getElementById('foto'));
  const telefone = document.getElementById('telefone').value;
  const bairro = document.getElementById('bairro').value;
  const publico = document.getElementById('publico').value;
  try { await api('/brand', {logo, foto, telefone, bairro, publico}); await carregar(); document.getElementById('msg').textContent = 'Marca salva.'; }
  catch(e){ document.getElementById('msg').textContent = e.message; }
}
function render(){
  if(!estado) return;
  const pecas = estado.pieces || [];
  const avisoDev = estado.dev ? '<p class="erro"><strong>Modo dev sem senha:</strong> aprovação e exportação travadas no servidor. Somente gerar e revisar. Nada aprovado aqui vale para publicação.</p>' : '';
  const hoje = pecas.filter(p => p.status === 'revisao').slice(0, 7);
  document.getElementById('aba-dia').innerHTML = '<h2>Meu dia</h2>' + avisoDev + '<p>' + pecas.length + ' peças no total, ' + pecas.filter(p => p.status === 'revisao').length + ' em revisão, ' + pecas.filter(p => p.status === 'aprovada').length + ' aprovadas.</p>' + hoje.map(cardPeca).join('');
  const jobsById = {};
  (estado.jobs || []).forEach(j => jobsById[j.id] = j);
  const porJob = {};
  pecas.forEach(p => { (porJob[p.job] = porJob[p.job] || []).push(p); });
  document.getElementById('aba-calendario').innerHTML = '<h2>Calendário</h2>' + avisoDev + pecas.map(p => {
    const lista = porJob[p.job] || [];
    const idx = lista.indexOf(p);
    const job = jobsById[p.job];
    const data = (p.scheduled && p.scheduled !== '') ? p.scheduled : (job ? fmtDia(job.created, idx) : 'Sem data');
    return '<p>' + esc(data) + ' — ' + esc(p.title) + ' (' + esc(p.status) + ')</p>';
  }).join('');
  document.getElementById('aba-pecas').innerHTML = '<h2>Peças</h2>' + avisoDev + pecas.map(cardPeca).join('');
  document.getElementById('aba-atendimento').innerHTML = '<h2>Atendimento</h2><p>Funil: ' + Object.entries(estado.funil || {}).map(([k, v]) => esc(k) + ': ' + v).join(' · ') + '</p>' + (estado.contacts || []).map(c => '<p>' + esc(c.id.slice(0, 8)) + ' — ' + esc(c.stage) + ' — peça ' + esc(c.piece.slice(0, 8)) + ' <button onclick="avancar(\'' + esc(c.piece) + '\', \'' + esc(c.id) + '\')">Avançar</button></p>').join('');
  document.getElementById('aba-historico').innerHTML = '<h2>Histórico</h2><p>Horário local (America/Sao_Paulo).</p>' + (estado.jobs || []).map(j => '<div class="card"><p><strong>' + esc(j.id.slice(0, 8)) + '</strong> — ' + esc(j.status || '') + ' — ' + esc(fmtData(j.created || '')) + '</p>' + (j.steps || []).map(s => '<p>' + esc(s.etapa) + ' · ' + esc(s.agente) + ' · ' + esc(s.detalhe || '') + '</p>').join('') + '</div>').join('') + '<h3>Auditoria</h3>' + (estado.audit || []).map(a => '<p>' + esc(a.ator) + ' — ' + esc(a.acao) + ' — ' + esc(a.detalhe || '') + ' — ' + esc(fmtData(a.created || '')) + '</p>').join('');
  const m = estado.marca || {};
  document.getElementById('marca-estado').textContent = 'Logo: ' + (m.tem_logo ? 'sim' : 'não') + ' · Foto: ' + (m.tem_foto ? 'sim' : 'não') + ' · WhatsApp: ' + (m.telefone || '—') + ' · Bairro: ' + (m.bairro || '') + ' · Público: ' + (m.publico || '');
  const contagem = {};
  (estado.jobs || []).forEach(j => (j.steps || []).forEach(s => { contagem[s.agente] = (contagem[s.agente] || 0) + 1; }));
  document.getElementById('aba-agentes').innerHTML = '<h2>Agentes</h2><p>Execuções registradas no histórico (prova de execução de cada agente).</p>' + (estado.agentes || []).map(a => '<div class="card"><p><strong>' + esc(a.nome) + '</strong> (' + esc(a.id) + ')</p><p>' + esc(a.funcao) + '</p><p>Execuções registradas: ' + (contagem[a.id] || 0) + '</p></div>').join('');
}
async function iniciar(){
  try {
    estado = await api('/state');
    document.getElementById('login').hidden = true;
    document.getElementById('app').hidden = false;
    render();
  } catch(e) { /* com senha: mantém a tela de login */ }
}
iniciar();
