let S=null;
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(path,body){const r=await fetch(path,{method:body?"POST":"GET",
 headers:body?{"Content-Type":"application/json"}:{},body:body?JSON.stringify(body):undefined});
 const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error||r.status);return d}
async function login(){try{await api("/login",{senha:$("senha").value});
 $("login").hidden=true;$("app").hidden=false;await carregar()}
 catch(e){$("login-erro").textContent=e.message}}
async function carregar(){S=await api("/state");render()}
function aba(n){document.querySelectorAll(".aba").forEach(s=>s.hidden=true);$("aba-"+n).hidden=false}
async function gerar(count){const key="ui-"+Date.now()+"-"+Math.random().toString(16).slice(2);
 $("msg").textContent="Gerando… tentativa registrada antes da geração.";
 try{await api("/generate",{key,count,semana_offset:+$("offset").value||0});
 $("msg").textContent="Semana gerada e registrada no histórico.";await carregar()}
 catch(e){$("msg").textContent=e.message}}
function gates(p){return Object.entries(p.checks||{}).map(([k,v])=>
 `<span class="badge">${v?"✓":"✗"} ${esc(k)}</span>`).join("")}
function cardPeca(p,completo){return `<article class="card">
 <span class="badge">${esc(p.format)}</span><span class="badge">${esc(p.keyword)}</span>
 <span class="badge">v${p.version}</span><span class="badge">${esc(p.status)}</span>
 ${p.approved_version===p.version?'<span class="badge ok">aprovada nesta versão</span>':""}
 <h3>${esc(p.title)}</h3><p><strong>Objetivo:</strong> ${esc(p.objective||"")}</p>
 <p>${esc(p.justification||"")}</p>
 <img src="/arte/${p.id}?formato=${p.format==="Carrossel"?"1080x1350":"1080x1920"}" alt="Arte preto e dourado">
 <p>${gates(p)}</p><details open><summary>Roteiro visível</summary><pre>${esc(p.script||"")}</pre></details>
 ${completo?`<label>Título <input id="t-${p.id}" value="${esc(p.title)}"></label>
 <label>Legenda <textarea id="c-${p.id}" rows="6">${esc(p.caption)}</textarea></label>
 <label>Roteiro <textarea id="s-${p.id}" rows="6">${esc(p.script)}</textarea></label>
 <label>Agendar para <input id="d-${p.id}" type="date" value="${esc(p.scheduled||"")}"></label>
 <button onclick="salvar('${p.id}')">Salvar nova versão</button>
 <button onclick="regen('${p.id}','title')">Regenerar título</button>
 <button onclick="aprovar('${p.id}')">Aprovar (André)</button>
 <button onclick="exportar('${p.id}')">Exportar pacote</button>
 <a href="/arte/${p.id}?formato=1080x1350" download><button>Baixar PNG 1080×1350</button></a>
 <a href="/arte/${p.id}?formato=1080x1920" download><button>Baixar PNG 1080×1920</button></a>
 <pre id="out-${p.id}"></pre>`:""}
</article>`}
async function salvar(id){try{const r=await api("/edit",{piece:id,campos:{
 title:$("t-"+id).value,caption:$("c-"+id).value,script:$("s-"+id).value,
 scheduled:$("d-"+id).value}});$("msg").textContent=
 `Versão ${r.version} salva. Compliance: ${r.compliance_ok?"9/9":"bloqueado "+r.faltando.join(", ")}. Aprovação anterior não vale para esta versão.`;
 await carregar()}catch(e){$("msg").textContent=e.message}}
async function regen(id,campo){try{await api("/regen",{piece:id,campo});await carregar()}
 catch(e){$("msg").textContent=e.message}}
async function aprovar(id){try{const r=await api("/approve",{piece:id});
 $("msg").textContent=`Aprovada v${r.version}. ${r.aviso}`;await carregar()}
 catch(e){$("msg").textContent=e.message}}
async function exportar(id){try{const r=await api("/export",{piece:id});
 $("out-"+id).textContent=JSON.stringify(r,null,2)}
 catch(e){$("out-"+id).textContent=e.message}}
async function avancar(piece,contact){try{await api("/advance",{piece,contact:contact||""});
 await carregar()}catch(e){$("msg").textContent=e.message}}
function arquivo(id){return new Promise(res=>{const f=$(id).files[0];if(!f)return res("");
 const r=new FileReader();r.onload=()=>res(r.result);r.readAsDataURL(f)})}
async function salvarMarca(){try{await api("/brand",{logo:await arquivo("logo"),
 foto:await arquivo("foto"),telefone:$("telefone").value,bairro:$("bairro").value,
 publico:$("publico").value});$("msg").textContent="Marca salva e persistente.";await carregar()}
 catch(e){$("msg").textContent=e.message}}
function render(){
 const hoje=S.pieces.slice(0,7);
 $("aba-dia").innerHTML=`<h2>Meu dia</h2>
 <p>Funil: ${Object.entries(S.funil).map(([k,v])=>`${k}: ${v}`).join(" · ")}</p>
 <p>Marca: logo ${S.marca.tem_logo?"✓":"pendente"} · foto ${S.marca.tem_foto?"✓":"pendente"}</p>
 ${hoje.length?hoje.map(p=>cardPeca(p,false)).join(""):"<p>Nenhuma peça ainda. Gere a semana em um toque.</p>"}`;
 $("aba-calendario").innerHTML="<h2>Calendário</h2>"+(S.pieces.map(p=>
  `<div class="card">${esc(p.scheduled||"sem data")} · ${esc(p.format)} · ${esc(p.title)} (${esc(p.keyword)}) · ${esc(p.status)}</div>`).join("")||"<p>Vazio.</p>");
 $("aba-pecas").innerHTML="<h2>Peças</h2>"+S.pieces.map(p=>cardPeca(p,true)).join("");
 $("aba-atendimento").innerHTML=`<h2>Atendimento — conversa, lead, visita</h2>
 <p>Origem confirmada pela palavra-chave. Nenhuma mensagem é enviada pela plataforma.</p>`+
 S.pieces.map(p=>`<div class="card"><strong>${esc(p.keyword)}</strong> ${esc(p.title)}
 <button onclick="avancar('${p.id}','')">Registrar conversa</button></div>`).join("")+
 S.contacts.map(c=>`<div class="card">Contato ${esc(c.id.slice(0,8))} · ${esc(c.stage)} · origem ${esc(c.origem)}
 <button onclick="avancar('${c.piece}','${c.id}')">Avançar etapa</button></div>`).join("");
 $("aba-historico").innerHTML="<h2>Histórico de gerações</h2>"+S.jobs.map(j=>
  `<div class="card"><strong>${esc(j.status)}</strong> · ${esc(j.created)} · modelo ${esc(j.modelo||"-")} · tokens ${esc((JSON.parse(j.registro||"{}").tokens_in||0))}/${esc((JSON.parse(j.registro||"{}").tokens_out||0))} · custo US$ ${esc((JSON.parse(j.registro||"{}").custo_usd||0))}
   ${j.steps.map(s=>`<div>${esc(s.created)} · ${esc(s.etapa)} · agente ${esc(s.agente)} · ${esc(s.detalhe)}</div>`).join("")}
   ${j.error?`<div class="erro">${esc(j.error)}</div>`:""}</div>`).join("");
 $("marca-estado").textContent=`Logo ${S.marca.tem_logo?"salva":"pendente"} · Foto ${S.marca.tem_foto?"salva":"pendente"}`;
 $("telefone").value=S.marca.telefone||"";$("bairro").value=S.marca.bairro||"";
 $("publico").value=S.marca.publico||"";
 $("aba-agentes").innerHTML="<h2>10 agentes com gates</h2>"+S.agentes.map(a=>
  `<div class="card"><strong>${esc(a.nome)}</strong> — ${esc(a.funcao)}</div>`).join("")+
  "<p>IA propõe, André decide. Nenhum agente aprova, agenda sozinho, publica ou promete financiamento.</p>";
}
carregar().then(()=>{$("login").hidden=true;$("app").hidden=false}).catch(()=>{});
