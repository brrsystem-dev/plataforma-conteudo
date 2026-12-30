"use strict";
// Funções puras também exercitadas por Node, sem navegador ou rede.
function csvLocal(texto) {
  const primeira = texto.split(/\r?\n/, 1)[0];
  const sep = primeira.includes(";") ? ";" : ",";
  const linhas = [];
  let aspas = false, campo = "", linha = [];
  for (let i = 0; i <= texto.length; i++) {
    const c = texto[i] ?? "\n";
    if (c === '"') {
      if (aspas && texto[i+1] === '"') { campo += '"'; i++; }
      else aspas = !aspas;
    } else if (!aspas && (c === sep || c === "\n")) {
      linha.push(campo.trim());
      campo = "";
      if (c === "\n") {
        if (linha.some(Boolean)) linhas.push(linha);
        linha = [];
      }
    } else campo += c;
  }
  if (aspas || linhas.length < 2) throw Error("Confira o cabeçalho e as aspas do CSV.");
  const colunas = linhas.shift();
  return linhas.map(l => {
    if (l.length !== colunas.length || new Set(colunas).size !== colunas.length)
      throw Error("Confira colunas repetidas ou ausentes no CSV.");
    return Object.fromEntries(colunas.map((k,i) => [k,l[i]]));
  });
}

const metricasLocais = ["alcance","visualizacoes","curtidas","comentarios","salvos","compartilhamentos","contatos","visitas"];
const dimensoes = ["pilar","gancho","tema"];

function importarPerfil(texto, json) {
  const bruto = texto.replace(/^\uFEFF/, "");
  const linhas = json ? JSON.parse(bruto) : csvLocal(bruto);
  if (!Array.isArray(linhas) || !linhas.length || linhas.length > 5000)
    throw Error("Use de 1 a 5.000 registros em uma lista.");
  return linhas.map((obj,i) => {
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) throw Error("Registro inválido.");
    const registro = {};
    for (const [campo,valor] of Object.entries(obj)) {
      const k = campo.trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
      if (![...dimensoes,...metricasLocais].includes(k)) continue;
      if (Object.hasOwn(registro,k)) throw Error("Coluna repetida: " + k);
      if (valor == null || String(valor).trim() === "") continue;
      if (dimensoes.includes(k)) {
        if (typeof valor !== "string") throw Error("Esperado texto em " + k);
        registro[k] = valor.trim();
      } else {
        if (!["number","string"].includes(typeof valor) || !/^\d+$/.test(String(valor).trim()) ||
            !Number.isSafeInteger(Number(valor))) throw Error("Confira " + k + " no registro " + (i+1));
        registro[k] = Number(valor);
      }
    }
    if (!dimensoes.some(k => registro[k])) throw Error("Informe pilar, gancho ou tema no registro " + (i+1));
    return registro;
  });
}

function resumoPerfil(registros, campo, metrica) {
  const grupos = new Map();
  for (const r of registros) {
    if (!r[campo]) continue;
    const g = grupos.get(r[campo]) || {nome:r[campo], total:0, n:0, soma:0};
    g.total++;
    if (Number.isFinite(r[metrica])) { g.n++; g.soma += r[metrica]; }
    grupos.set(g.nome,g);
  }
  return Array.from(grupos.values(), g => ({...g, media:g.n ? g.soma/g.n : null}))
    .sort((a,b) => (b.media ?? -1) - (a.media ?? -1) || b.total-a.total);
}

function silencios(audio) {
  // RMS por janela de 20 ms. Preserva 100 ms de cada lado e ignora pausas < 600 ms.
  const passo = Math.round(audio.sampleRate * .02);
  const canais = Array.from({length:audio.numberOfChannels}, (_,i) => audio.getChannelData(i));
  const cortes = [];
  let inicio = null;
  for (let i=0; i<=audio.length; i+=passo) {
    const fim = Math.min(audio.length,i+passo);
    const baixo = i < audio.length && canais.every(c => {
      let energia = 0;
      for (let j=i; j<fim; j++) energia += c[j]*c[j];
      return energia < (fim-i)*.0001;
    });
    if (baixo && inicio === null) inicio = i;
    if ((!baixo || fim === audio.length) && inicio !== null) {
      const ate = baixo ? fim : i;
      if (ate-inicio >= .6*audio.sampleRate)
        cortes.push({a:inicio/audio.sampleRate+.1,b:ate/audio.sampleRate-.1,estado:"sugerido"});
      inicio = null;
    }
  }
  return cortes;
}

function salto(cortes, t) {
  return cortes.find(c => c.estado === "aceito" && t >= c.a && t < c.b)?.b ?? t;
}

function legendaEm(legendas,t) {
  return legendas.find(l => l.a <= t && t < l.b)?.texto || "";
}

function validarLegendas(legendas,duracao) {
  const ordem = [...legendas].sort((a,b) => a.a-b.a);
  ordem.forEach((l,i) => {
    if (!l.texto.trim() || !(0 <= l.a && l.a < l.b && l.b <= duracao) || (i && ordem[i-1].b > l.a))
      throw Error("Preencha as legendas com tempos válidos e sem sobreposição.");
  });
  return ordem;
}

function formatosLocais(suporta) {
  return ["video/webm;codecs=vp8,opus","video/webm;codecs=vp9,opus",
    "video/mp4;codecs=avc1.42E01E,mp4a.40.2","video/mp4;codecs=vp9,opus"].filter(suporta);
}

// A linha do tempo sempre referencia o original. A união dos cortes evita
// subtrair duas vezes o trecho em que uma fala cruza uma pausa aceita.
function planoVideo(cortes,duracao) {
  if (!Number.isFinite(duracao) || duracao<=0) throw Error("Duração inválida.");
  const remover = [];
  for (const {a,b} of cortes.filter(c=>c.estado==="aceito").sort((x,y)=>x.a-y.a)) {
    if (!Number.isFinite(a) || !Number.isFinite(b) || a<0 || b>duracao || b<=a)
      throw Error("Corrija os intervalos de corte.");
    const ultimo = remover.at(-1);
    if (ultimo && ultimo.b>=a) ultimo.b = Math.max(ultimo.b,b);
    else remover.push({a,b,estado:"aceito"});
  }
  const tempo = t => t-remover.reduce((s,c)=>s+Math.max(0,Math.min(c.b,t)-c.a),0);
  return {remover,tempo,total:tempo(duracao)};
}

function textoSincronizado(legendas,plano,duracao,velocidade,ext) {
  const hora = ms => {
    const partes = [Math.floor(ms/3600000),Math.floor(ms/60000)%60,Math.floor(ms/1000)%60];
    return partes.map(x=>String(x).padStart(2,"0")).join(":") +
      (ext==="srt" ? "," : ".") + String(ms%1000).padStart(3,"0");
  };
  const ms = t=>Math.round(1000*plano.tempo(t)/velocidade);
  const blocos = [];
  for (const l of validarLegendas(legendas,duracao)) {
    const a = ms(l.a), b = ms(l.b);
    if (a<b) blocos.push([blocos.length+1,hora(a)+" --> "+hora(b),l.texto].join("\n"));
  }
  if (!blocos.length) throw Error("Inclua uma fala fora dos cortes.");
  return (ext==="vtt" ? "WEBVTT\n\n" : "")+blocos.join("\n\n")+"\n";
}

function picoVideo(buf) {
  let pico = 0;
  for (let canal=0;canal<buf.numberOfChannels;canal++) {
    const amostras = buf.getChannelData(canal);
    for (let i=0;i<amostras.length;i++) pico = Math.max(pico,Math.abs(amostras[i]));
  }
  return pico;
}

async function validarSaidaVideo(blob,largura,altura,duracao) {
  const prova = document.createElement("video");
  prova.muted = true;
  prova.preload = "auto";
  const url = URL.createObjectURL(blob);
  try {
    await new Promise((resolve,reject)=>{
      const limite = setTimeout(reject,10000);
      prova.onerror = ()=>{clearTimeout(limite); reject();};
      prova.onloadeddata = ()=>{
        clearTimeout(limite);
        if (prova.videoWidth!==largura || prova.videoHeight!==altura ||
            (Number.isFinite(prova.duration) && Math.abs(prova.duration-duracao)>Math.max(.6,duracao*.08)))
          reject();
        else resolve();
      };
      prova.src = url;
    });
    return Number.isFinite(prova.duration) ? prova.duration : null;
  } finally {
    prova.removeAttribute("src");
    prova.load();
    URL.revokeObjectURL(url);
  }
}

function desenharVideo(ctx,video,op) {
  const w = 540, h = 620, y = 150;
  ctx.fillStyle = "#17231e";
  ctx.fillRect(0,0,w,960);
  const escala = Math.min(w/video.videoWidth,h/video.videoHeight)*op.zoom;
  const dw = video.videoWidth*escala, dh = video.videoHeight*escala;
  ctx.save();
  ctx.beginPath();
  ctx.rect(0,y,w,h);
  ctx.clip();
  ctx.drawImage(video,(w-dw)/2+(op.x||0)*Math.max(0,dw-w)/200,
    y+(h-dh)/2+(op.y||0)*Math.max(0,dh-h)/200,dw,dh);
  if (op.foto?.naturalWidth && op.tempo<2) {
    const f = op.foto, escala = Math.min(w/f.naturalWidth,h/f.naturalHeight);
    const largura = f.naturalWidth*escala, altura = f.naturalHeight*escala;
    ctx.globalAlpha = Math.min(1,(2-op.tempo)*2);
    ctx.fillStyle = "#17231e";
    ctx.fillRect(0,y,w,h);
    ctx.drawImage(f,(w-largura)/2,y+(h-altura)/2,largura,altura);
  }
  ctx.restore();
  ctx.textAlign = "center";
  const topo = op.posicao === "topo";
  ctx.fillStyle = "#f4f4f1";
  ctx.font = "bold 26px sans-serif";
  ctx.fillText([op.numero,op.titulo].filter(Boolean).join("  •  "),270,topo ? 832 : 84,488);
  ctx.fillStyle = op.estilo === "ouro" ? "#ffda78" : "#ffffff";
  ctx.font = op.estilo === "leve" ? "23px sans-serif" : "bold 26px sans-serif";
  const texto = legendaEm(op.legendas,video.currentTime);
  const linhas = texto.match(/.{1,33}(?:\s|$)|.{1,33}/gu) || [];
  linhas.forEach((l,i) => ctx.fillText(l,270,(topo ? 48 : 805)+i*31,490));
  ctx.fillStyle = "#f4f4f1";
  ctx.font = "bold 19px sans-serif";
  ctx.fillText("@Afernandescorretor",270,923,460);
}

if (typeof module !== "undefined") module.exports = {importarPerfil,resumoPerfil,silencios,salto,
  legendaEm,validarLegendas,formatosLocais,desenharVideo,planoVideo,textoSincronizado,picoVideo};
let bancoLocal;

async function iniciarLocal(usuario) {
  bancoLocal = (async () => {
    if (!usuario) throw Error();
    const id = await crypto.subtle.digest("SHA-256",new TextEncoder().encode(usuario));
    return abrirDados(Array.from(new Uint8Array(id)).join("-"));
  })();
  const painel = document.querySelector('[data-painel="local"]');
  painel.innerHTML = `
    <p class="eyebrow">Somente neste navegador</p>
    <h2>Montagem de vídeo</h2>
    <details class="card" id="armazenamento"><summary>Dados locais • exportar, importar ou limpar</summary>
      <p>O navegador guarda o último projeto, inclusive vídeo, e os campos reconhecidos do perfil neste dispositivo. Use apenas um aparelho pessoal e uma aba. A cópia .andre contém os dados sem criptografia. Guarde-a em local privado.</p>
      <button id="backup-local">Exportar projeto e perfil</button>
      <label>Restaurar arquivo próprio<input id="restaurar-local" type="file" accept=".andre"></label>
      <button id="limpar-local">Limpar projeto e perfil</button>
      <p>A fila tem controles separados na Oficina. Nenhuma dessas ações altera o servidor.</p>
    </details>
    <p id="salvo-local" role="status">Abrindo armazenamento local…</p>
    <div class="grade-2">
      <article class="card">
        <canvas id="quadro" width="540" height="960" aria-label="Prévia vertical do vídeo"></canvas>
        <video playsinline id="original" preload="auto" hidden></video>
        <p id="relogio">Escolha um vídeo para começar.</p>
        <input id="cursor" aria-label="Posição no original" type="range" min="0" max="1" step="0.01" value="0" disabled>
        <div class="acoes"><button id="tocar" disabled>Reproduzir</button><button id="parar" disabled>Cancelar exportação</button></div>
        <p id="aviso-local" role="status"></p>
      </article>
      <fieldset id="edicao" class="card"><legend>Original e edição</legend>
        <label>Vídeo local<input type="file" id="fonte-video" accept="video/*"></label>
        <label>Título<input id="titulo-video" maxlength="45"></label>
        <label>Número da parte<input id="parte-video" maxlength="8" inputmode="numeric"></label>
        <label>Zoom central <output id="escala">1×</output><input type="range" id="zoom" min="1" max="2" step=".05" value="1"></label>
        <h3>Linha do tempo</h3>
        <canvas id="timeline-video" width="900" height="88" aria-label="Original, cortes em vermelho e falas em dourado. Use o controle de posição para navegar."></canvas>
        <p id="duracao-video">O original permanece intacto. Os cortes em vermelho saem da montagem e as falas aparecem em dourado.</p>
        <div class="form-grade">
          <label>Início (s)<input id="corte-de" type="number" min="0" step=".01" value="0"></label>
          <label>Fim (s)<input id="corte-ate" type="number" min="0" step=".01"></label>
        </div>
        <div class="acoes"><button id="marcar-de" disabled>Marcar início</button><button id="marcar-ate" disabled>Marcar fim</button>
        <button id="cortar-video" disabled>Cortar intervalo</button></div>
        <label>Velocidade<select id="ritmo-video"><option>0.75</option><option selected>1</option><option>1.25</option><option>1.5</option></select></label>
        <label>Enquadramento horizontal<input type="range" id="eixo-x" min="-100" max="100" value="0"></label>
        <label>Enquadramento vertical<input type="range" id="eixo-y" min="-100" max="100" value="0"></label>
        <p>Confira os rostos ao ampliar. Legenda e assinatura ficam fora da imagem.</p>
        <label>Foto de abertura autorizada (JPEG ou PNG, até 8 MB)<input type="file" id="foto-video" accept="image/jpeg,image/png" disabled></label>
        <p>A foto substitui os primeiros 2 s de imagem com transição suave. Vai na cópia privada.</p>
        <button id="remover-foto" disabled>Remover foto</button>
        <h3>Áudio do original</h3>
        <label>Volume <output id="nivel-video">100%</output><input type="range" id="volume-video" min="0" max="200" value="100"></label>
        <label>Entrada e saída graduais<select id="fade-video"><option value="0">Sem fade</option><option value="0.25">0,25 s</option><option value="1">1 s</option></select></label>
        <p id="pico-video">Detecte silêncios para medir o pico do áudio.</p>
        <button id="normalizar-video" disabled>Ajustar pico até −1 dB</button>
        <h3>Pausas no áudio</h3>
        <p>Silêncios a partir de 0,6 s. Ouça antes de aceitar. Restaurar desfaz a decisão.</p>
        <button id="detectar" disabled>Detectar silêncios</button>
        <div id="pausas"></div>
        <h3>Legendas em português</h3>
        <p>Digite o texto e os tempos em segundos do original. O título e a legenda ficam fora da imagem.</p>
        <div class="form-grade">
          <label>Estilo<select id="tipo-legenda"><option value="forte">Branco forte</option><option value="ouro">Dourado</option><option value="leve">Branco leve</option></select></label>
          <label>Faixa<select id="faixa"><option value="base">Abaixo</option><option value="topo">Acima</option></select></label>
        </div>
        <label>Importar SRT ou WebVTT • até 500 falas de 66 caracteres<input id="arquivo-legendas" type="file" accept=".srt,.vtt" disabled></label>
        <button id="transcrever" disabled>Transcrever áudio local em português</button>
        <p id="fala-status" role="status">Consulte o suporte local ou importe SRT/VTT.</p>
        <div id="legendas"></div><button id="adicionar" disabled>Adicionar no tempo atual</button>
        <div class="acoes"><button id="baixar-srt" disabled>Baixar SRT editado</button><button id="baixar-vtt" disabled>Baixar VTT editado</button></div>
        <h3>Exportar cópia</h3>
        <p>Prévia 540 × 960. Mantenha a aba visível durante a gravação em tempo real. A taxa efetiva varia por aparelho.</p>
        <div class="form-grade">
          <label>Resolução<select id="largura-video"><option value="1080">Full HD · 1080 × 1920</option><option value="540" selected>Leve · 540 × 960</option></select></label>
          <label>FPS alvo<select id="fps-video"><option>30</option><option>24</option></select></label>
          <label>Taxa (Mb/s)<select id="bits-video"><option>6</option><option>3</option><option>8</option></select></label>
        </div>
        <label>Formato e codecs<select id="formato-local"></select></label>
        <p id="suporte"></p><button class="primario" id="gravar" disabled>Exportar vídeo</button>
      </fieldset>
    </div>
    <article class="card"><h2>Análise do perfil importado</h2>
      <p>Somente arquivos autorizados. CSV UTF-8 com vírgula ou ponto e vírgula, ou lista JSON. Uma linha por publicação. Inclua pilar, gancho ou tema.</p>
      <p>Contagens opcionais: ${metricasLocais.join(", ")}. Use inteiros sem separador de milhar. Em branco significa desconhecido.</p>
      <div class="form-grade"><label>CSV ou JSON<input id="perfil-arquivo" type="file" accept=".csv,.json"></label>
        <label>Comparar por<select id="metrica"></select></label></div>
      <p id="perfil-status" role="status"></p><div id="analise"></div>
    </article>`;
  const el = id => document.getElementById(id);
  const status = el("salvo-local");
  const controles = ["edicao","perfil-arquivo","backup-local","restaurar-local","limpar-local"];
  const bloquear = v => controles.forEach(id => {el(id).disabled = v;});
  bloquear(true);
  let db, gravacao = 0, cadeia = Promise.resolve(), bloqueado = false;
  async function salvar(campos) {
    if (!db) return;
    const vez = ++gravacao;
    status.textContent = "Salvando no aparelho…";
    // Não vincular edições novas ao vídeo anterior se a primeira gravação falhar.
    cadeia = cadeia.then(async () => {
      if (bloqueado && !campos.video) return;
      try {
        await db.salvar(campos);
        bloqueado = false;
        if (vez === gravacao) status.textContent = "Salvo neste navegador.";
      } catch {
        bloqueado = true;
      }
    });
    await cadeia;
    if (bloqueado) status.textContent = "Salvamento suspenso. Confira o espaço e exporte uma cópia antes de sair.";
  }
  const perfil = iniciarPerfil(el,salvar);
  const editor = iniciarVideo(el,salvar);
  try {
    db = await bancoLocal;
    const [p,v,r] = await Promise.all(["projeto","video","perfil"].map(db.ler));
    if (p) editor.abrir(p,v);
    if (r) perfil.abrir(r);
    status.textContent = p || r ? "Dados locais restaurados." : "Salvamento automático neste navegador.";
  } catch {
    status.textContent = "Armazenamento indisponível. Exporte antes de fechar.";
  }
  bloquear(false);
  el("backup-local").onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(empacotar(editor.projeto(),perfil.ler(),editor.video()));
    link.download = "projeto-privado.andre";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),60000);
  };
  async function substituir(f) {
    if (!db || el("edicao").disabled || el("fonte-video").disabled) {
      status.textContent = "Confira o armazenamento ou aguarde a operação atual.";
      return;
    }
    if (!confirm(f ? "Substituir projeto e perfil locais por esta cópia?" : "Apagar o projeto, vídeo e perfil deste navegador?")) return;
    bloquear(true);
    try {
      const novos = f ? await desempacotar(f) : {projeto:null,video:null,perfil:null};
      if (novos.video) await conferirMidia(novos.video);
      await cadeia;
      await db.salvar(novos);
      location.reload();
    } catch {
      status.textContent = "Falha na operação. Confira a cópia e o espaço disponível.";
      bloquear(false);
    }
  }
  el("limpar-local").onclick = () => substituir(null);
  el("restaurar-local").onchange = e => {
    const f = e.target.files[0];
    e.target.value = "";
    if (f) substituir(f);
  };
}

function iniciarPerfil(el,salvar) {
  let registros = [];
  const seletor = el("metrica"), alvo = el("analise");
  el("perfil-arquivo").onchange = async e => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      if (f.size > 3000000) throw Error("Limite local de 3 MB.");
      const texto = await f.text();
      if (el("perfil-arquivo").files[0] !== f) return;
      abrir(importarPerfil(texto, /\.json$/i.test(f.name)));
      salvar({perfil:registros});
    } catch (erro) { el("perfil-status").textContent = erro instanceof SyntaxError ? "JSON inválido." : erro.message; }
  };
  function abrir(itens) {
      registros = itens;
      seletor.replaceChildren();
      const disponiveis = metricasLocais.filter(k => registros.some(r => k in r));
      for (const k of disponiveis) seletor.add(new Option(k,k));
      el("perfil-status").textContent = registros.length + " registros. " +
        (disponiveis.length ? "Médias por publicação com dado explícito. Ausentes não entram no cálculo." :
          "Sem métricas reconhecidas. Apenas frequências disponíveis.");
      mostrar();
  }
  seletor.onchange = mostrar;
  function mostrar() {
    alvo.replaceChildren();
    for (const campo of dimensoes) {
      const grupos = resumoPerfil(registros,campo,seletor.value);
      const artigo = document.createElement("section");
      const titulo = document.createElement("h3");
      titulo.textContent = "Dados por " + campo;
      artigo.append(titulo);
      for (const g of grupos.slice(0,20)) {
        const linha = document.createElement("p");
        linha.textContent = g.nome + " • " + g.total + " publicação(ões)" + (g.n ?
          " • média de " + seletor.value + " " + g.media.toLocaleString("pt-BR") + " (" + g.n + " com dado)" : " • sem métrica");
        artigo.append(linha);
      }
      const leitura = document.createElement("p");
      const [a,b] = grupos;
      const interpretacao = !b?.n ? "Faltam dois grupos com métricas para comparar desempenho." :
        a.media === b.media ? "Empate nas maiores médias." :
        "Maior média observada em “" + a.nome + "”. Teste novamente em condições comparáveis. A amostra não demonstra causa nem prevê resultados.";
      leitura.textContent = !a ? "Campo ausente." : "Interpretação • " + interpretacao +
        (grupos.length > 20 ? " Exibindo 20 grupos de " + grupos.length + "." : "");
      artigo.append(leitura);
      alvo.append(artigo);
    }
  }
  return {abrir,ler:()=>registros.length ? registros : null};
}

function iniciarVideo(el,salvar) {
  const video = el("original"), tela = el("quadro"), ctx = tela.getContext("2d");
  const aviso = el("aviso-local"), cursor = el("cursor"), formato = el("formato-local");
  let arquivo = null, cortes = [], audio, origem, gravador, cancelado = false, quadro;
  const codecs = formatosLocais(t => Boolean(window.MediaRecorder?.isTypeSupported?.(t)
    && tela.captureStream && window.AudioContext));
  for (const mime of codecs) formato.add(new Option(mime.slice(6).replace(";codecs=", " · "),mime));
  el("suporte").textContent = ["webm","mp4"].map(ext => ext.toUpperCase() +
    (codecs.some(t => t.startsWith("video/"+ext)) ? " disponível para tentativa" : " indisponível")).join(" • ");
  ctx.fillStyle = "#17231e";
  ctx.fillRect(0,0,540,960);
  ctx.fillStyle = "white";
  ctx.font = "bold 22px sans-serif";
  ctx.fillText("Prévia vertical", 180,480);

  const trilha = el("timeline-video"), faixa = trilha.getContext("2d");
  trilha.style.width = "100%";
  trilha.style.height = "auto";
  let ganho, pico, foto, saida, plano, opFixas;
  const opcoes = {"volume-video":100,"fade-video":0,"ritmo-video":1,"eixo-x":0,"eixo-y":0,
    "largura-video":540,"fps-video":30,"bits-video":6};
  function sincronizar() {
    if (Number.isFinite(video.duration) && video.duration>0) plano = planoVideo(cortes,video.duration);
    video.playbackRate = Number(el("ritmo-video").value);
    const volume = Number(el("volume-video").value);
    el("nivel-video").textContent = volume+"%";
    if (pico!=null) el("pico-video").textContent = "Pico original: "+(pico*100).toFixed(1)+"%"+
      (pico*volume>=100 ? " • Risco de saturação no ajuste atual." : "");
  }
  function prepararAudio() {
    audio ??= new AudioContext();
    if (!origem) {
      origem = audio.createMediaElementSource(video);
      ganho = audio.createGain();
      origem.connect(ganho);
      ganho.connect(audio.destination);
    }
    return audio.resume();
  }
  function mostrarLinha(t,op) {
    const x = s=>s*trilha.width/video.duration;
    faixa.fillStyle = "#18362e";
    faixa.fillRect(0,0,900,88);
    faixa.fillStyle = "#87c5b4";
    faixa.fillRect(0,10,900,38);
    faixa.fillStyle = "#cc453e";
    for (const c of plano.remover) faixa.fillRect(x(c.a),10,x(c.b-c.a),38);
    faixa.fillStyle = "#e1bf77";
    for (const l of op.legendas) faixa.fillRect(x(l.a),55,x(l.b-l.a),22);
    faixa.fillStyle = "#fff";
    faixa.fillRect(x(t)-2,0,5,88);
    el("duracao-video").textContent = "Montagem: "+(plano.total/video.playbackRate).toFixed(2)+" s • Vermelho: cortes • Dourado: falas";
  }
  trilha.onclick = e=>{
    if (!cursor.disabled) video.currentTime = video.duration*e.offsetX/trilha.clientWidth;
  };
  function cortar(a,b) {
    if (!(a>=0 && b>a && b<=video.duration) || cortes.length>=500) {
      aviso.textContent = "Use um intervalo válido no original. Limite de 500 cortes.";
      return;
    }
    const item = {a,b,estado:"aceito",manual:true};
    if (planoVideo([...cortes,item],video.duration).total<.1) {
      aviso.textContent = "Preserve pelo menos 0,1 s de imagem.";
      return;
    }
    video.pause();
    cortes.push(item);
    listarCortes(); guardar(); pintar();
    aviso.textContent = "Corte aplicado. Use Restaurar para desfazer.";
  }
  for (const lado of ["de","ate"]) el("marcar-"+lado).onclick = ()=>{
    el("corte-"+lado).value = Math.floor(video.currentTime*100)/100;
  };
  el("cortar-video").onclick = ()=>cortar(el("corte-de").valueAsNumber,el("corte-ate").valueAsNumber);
  el("normalizar-video").onclick = ()=>{
    el("volume-video").value = Math.min(200,Math.floor(100*Math.pow(10,-1/20)/pico));
    sincronizar(); pintar(); guardar();
  };
  el("foto-video").onchange = async e=>{
    const f=e.target.files[0], atual=arquivo;
    e.target.value="";
    if (!f) return;
    let bitmap;
    try {
      if (!["image/jpeg","image/png"].includes(f.type) || f.size>8000000) throw Error();
      bitmap = await createImageBitmap(f);
      if (bitmap.width*bitmap.height>30000000) throw Error();
      const quadro = document.createElement("canvas");
      const escala = Math.min(1,1240/bitmap.height,1080/bitmap.width);
      quadro.width = Math.max(1,Math.round(bitmap.width*escala));
      quadro.height = Math.max(1,Math.round(bitmap.height*escala));
      quadro.getContext("2d").drawImage(bitmap,0,0,quadro.width,quadro.height);
      const imagem = new Image();
      imagem.src = quadro.toDataURL("image/jpeg",.92);
      await imagem.decode();
      if (atual!==arquivo || el("edicao").disabled) return;
      foto=imagem;
      el("remover-foto").disabled=false;
      guardar(); video.currentTime=0; pintar();
    } catch { aviso.textContent = "Use foto válida JPEG/PNG de até 8 MB e 30 MP."; }
    finally { bitmap?.close(); }
  };
  el("remover-foto").onclick = ()=>{
    foto=null; el("remover-foto").disabled=true; guardar(); pintar();
  };
  for (const ext of ["srt","vtt"]) el("baixar-"+ext).onclick = ()=>{
    try {
      const txt=textoSincronizado(dados().legendas,plano,video.duration,video.playbackRate,ext);
      const a=document.createElement("a");
      a.href=URL.createObjectURL(new Blob([txt],{type:"text/plain;charset=utf-8"}));
      a.download="montagem."+ext; a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),60000);
    } catch (erro) { aviso.textContent=erro.message; }
  };

  function dados() {
    const legendas = Array.from(el("legendas").children, bloco => ({
      a: bloco.querySelector(".de").valueAsNumber, b: bloco.querySelector(".ate").valueAsNumber,
      texto: bloco.querySelector(".fala").value
    }));
    return {legendas, x:Number(el("eixo-x").value), y:Number(el("eixo-y").value), titulo:el("titulo-video").value, numero:el("parte-video").value,
      posicao:el("faixa").value, estilo:el("tipo-legenda").value, zoom:Number(el("zoom").value)};
  }

  function projeto() {
    const ajustes = Object.fromEntries(Object.keys(opcoes).map(id=>[id,Number(el(id).value)]));
    return {...dados(),cortes,ajustes,foto:foto?.src||""};
  }
  function guardar() { salvar({projeto:projeto()}); }
  function abrir(p,v) {
    arquivo = v;
    if (v) video.src = URL.createObjectURL(v);
    for (const [id,padrao] of Object.entries(opcoes)) el(id).value = p.ajustes?.[id]??padrao;
    if (p.foto && p.foto.startsWith("data:image/jpeg;base64,")) {
      foto = new Image();
      foto.onload = pintar;
      foto.src = p.foto;
      el("remover-foto").disabled = false;
    }
    cortes = p.cortes;
    listarCortes();
    el("zoom").value = p.zoom;
    el("escala").textContent = p.zoom+"×";
    el("titulo-video").value = p.titulo;
    el("parte-video").value = p.numero;
    el("faixa").value = p.posicao;
    el("tipo-legenda").value = p.estilo;
    p.legendas.forEach(l=>adicionar(l));
  }
  function pintar() {
    if (video.readyState < 2 || !video.videoWidth) return;
    const t = video.currentTime;
    if (!plano) return;
    const op = opFixas || dados();
    const tempo = plano.tempo(t)/video.playbackRate, total = plano.total/video.playbackRate;
    const fade = Number(el("fade-video").value);
    if (ganho) ganho.gain.value = Number(el("volume-video").value)/100 *
      (fade ? Math.max(0,Math.min(1,tempo/fade,(total-tempo)/fade)) : 1);
    const quadroAtual = {...op,foto,tempo};
    desenharVideo(ctx,video,quadroAtual);
    if (saida) {
      desenharVideo(saida,video,quadroAtual);
      aviso.textContent = "Exportando… "+Math.round(tempo/total*100)+"%";
    }
    mostrarLinha(t,op);
    cursor.value = t;
    el("relogio").textContent = t.toFixed(2) + " / " + video.duration.toFixed(2) + " s do original";
  }

  function atualizar() {
    cancelAnimationFrame(quadro);
    if (!video.paused && !video.seeking) {
      const t = video.currentTime, ir = salto(plano.remover,t);
      if (ir !== t) {
        if (gravador?.state === "recording") gravador.pause();
        video.currentTime = ir;
      } else pintar();
    }
    if (!video.paused) quadro = requestAnimationFrame(atualizar);
  }
  video.onseeked = () => {
    pintar();
    if (gravador?.state === "paused" && !cancelado) gravador.resume();
  };
  video.onplay = () => { el("tocar").textContent = "Pausar"; atualizar(); };
  video.onpause = () => { el("tocar").textContent = "Reproduzir"; pintar(); };
  video.onloadeddata = pintar;
  cursor.oninput = () => { video.currentTime = Number(cursor.value); };
  el("edicao").oninput = e => {
    if (e.target.type === "file") return;
    sincronizar();
    guardar();
    el("escala").textContent = el("zoom").value + "×";
    pintar();
  };
  function habilitar(pronto) {
    for (const id of ["cursor","tocar","adicionar","detectar","arquivo-legendas","transcrever","marcar-de","marcar-ate","cortar-video","foto-video","baixar-srt","baixar-vtt"]) el(id).disabled = !pronto;
    el("gravar").disabled = !pronto || !codecs.length;
  }
  el("fonte-video").onchange = e => {
    const f = e.target.files[0];
    if (!f) return;
    video.pause();
    habilitar(false);
    if (video.src) URL.revokeObjectURL(video.src);
    cortes = []; plano = pico = foto = null;
    el("remover-foto").disabled = el("normalizar-video").disabled = true;
    el("pico-video").textContent = "Detecte silêncios para medir o pico do áudio.";
    faixa.clearRect(0,0,900,88);
    ctx.fillStyle = "#17231e";
    ctx.fillRect(0,0,540,960);
    el("relogio").textContent = "Lendo o novo vídeo…";
    el("legendas").replaceChildren();
    el("pausas").replaceChildren();
    aviso.textContent = "";
    arquivo = f;
    falaStatus.textContent = "Use transcrição local em blocos de até 4 s, SRT/VTT ou digitação.";
    video.src = URL.createObjectURL(f);
    salvar({projeto:projeto(),video:f});
  };
  video.onloadedmetadata = () => {
    if (!Number.isFinite(video.duration) || !video.videoWidth || !video.duration) {
      aviso.textContent = "Sem duração ou imagem reconhecida. Use um vídeo com duração definida.";
      return;
    }
    cursor.max = video.duration;
    el("corte-ate").value = Math.floor(video.duration*100)/100;
    try { sincronizar(); } catch (e) { aviso.textContent=e.message; return; }
    habilitar(true);
  };
  video.onerror = () => {
    habilitar(false);
    if (gravador) cancelar();
    aviso.textContent = "Não foi possível decodificar o vídeo.";
  };
  el("tocar").onclick = async () => {
    if (!video.paused) return video.pause();
    try {
      if (window.AudioContext) await prepararAudio();
      pintar();
      await video.play();
    } catch { aviso.textContent = "Reprodução indisponível."; }
  };

  function listarCortes() {
    sincronizar();
    const alvo = el("pausas");
    alvo.replaceChildren();
    for (const c of cortes) {
      const linha = document.createElement("div");
      const info = document.createElement("p");
      info.textContent = c.a.toFixed(2) + " – " + c.b.toFixed(2) + " s • " + c.estado;
      linha.append(info);
      for (const [nome,estado] of [["Aceitar","aceito"],["Recusar","recusado"],["Restaurar","sugerido"]]) {
        const b = document.createElement("button");
        b.textContent = nome;
        b.disabled = c.estado === estado;
        b.onclick = () => { c.estado = estado; listarCortes(); guardar(); pintar(); };
        linha.append(b);
      }
      alvo.append(linha);
    }
  }

  el("detectar").onclick = async () => {
    const f = arquivo;
    if (!f) return;
    if (f.size > 100000000 || video.duration > 300) {
      aviso.textContent = "Análise de áudio limitada a 5 minutos e 100 MB para proteger a memória local.";
      return;
    }
    video.pause();
    el("detectar").disabled = el("fonte-video").disabled = el("gravar").disabled = true;
    aviso.textContent = "Analisando áudio no aparelho…";
    try {
      audio ??= new AudioContext();
      const buf = await audio.decodeAudioData(await f.arrayBuffer());
      if (Math.abs(buf.duration-video.duration) > .3) throw Error();
      const anteriores = cortes;
      pico = picoVideo(buf);
      el("normalizar-video").disabled = !pico;
      const manuais = cortes.filter(c=>c.manual);
      cortes = silencios(buf).filter(c=>c.b<=video.duration).slice(0,500-manuais.length);
      for (const c of cortes) c.estado = anteriores.find(x => x.a === c.a && x.b === c.b)?.estado || "sugerido";
      cortes.push(...manuais);
      listarCortes(); pintar();
      guardar();
      aviso.textContent = cortes.length + " pausa(s) detectada(s). Apenas cortes aceitos são aplicados.";
    } catch {
      aviso.textContent = "Áudio ausente ou incompatível com a análise deste navegador.";
    } finally {
      el("fonte-video").disabled = false;
      habilitar(true);
    }
  };

  function adicionar(l) {
    const bloco = document.createElement("div");
    bloco.innerHTML = `<div class="form-grade"><label>De (s)<input class="de" type="number" min="0" step=".001"></label>
      <label>Até (s)<input class="ate" type="number" min="0" step=".001"></label></div>
      <label>Legenda PT<input class="fala" lang="pt-BR" maxlength="66"></label>
      <button>Remover legenda</button><button class="cortar-fala">Cortar esta fala do vídeo</button>`;
    bloco.querySelector(".de").value = l ? l.a ?? "" : Math.floor(video.currentTime*100)/100;
    bloco.querySelector(".ate").value = l ? l.b ?? "" : Math.floor(Math.min(video.duration,video.currentTime+3)*100)/100;
    bloco.querySelector(".fala").value = l?.texto || "";
    bloco.querySelector("button").onclick = () => { bloco.remove(); pintar(); guardar(); };
    bloco.querySelector(".cortar-fala").onclick = ()=>cortar(bloco.querySelector(".de").valueAsNumber,bloco.querySelector(".ate").valueAsNumber);
    el("legendas").append(bloco);
    if (!l) { bloco.querySelector(".fala").focus(); guardar(); }
  }
  el("adicionar").onclick = () => {
    if (el("legendas").childElementCount < 500) adicionar();
    else aviso.textContent = "Limite de 500 legendas.";
  };
  const falaStatus = el("fala-status");
  function substituirLegendas(itens) {
    if (el("legendas").childElementCount && !confirm("Substituir legendas atuais?")) return;
    el("legendas").replaceChildren();
    itens.forEach(adicionar);
    pintar();
    guardar();
    falaStatus.textContent = itens.length + " legenda(s) carregada(s). Revise os tempos e o texto.";
  }
  el("arquivo-legendas").onchange = async e => {
    const f = e.target.files[0], original = arquivo;
    e.target.value = "";
    if (!f) return;
    try {
      if (f.size > 1000000) throw Error("Limite de 1 MB para legendas.");
      const texto = await f.text();
      if (arquivo === original) substituirLegendas(lerLegendas(texto,video.duration));
    } catch (erro) { falaStatus.textContent = erro.message; }
  };
  el("transcrever").onclick = async () => {
    video.pause();
    el("edicao").disabled = true;
    falaStatus.textContent = "Verificando reconhecimento local pt-BR…";
    try {
      const R = window.SpeechRecognition || window.webkitSpeechRecognition;
      const itens = await transcreverLocal(R,arquivo,video.duration,
        t => { falaStatus.textContent = "Transcrevendo a partir de " + t + " s…"; });
      substituirLegendas(itens);
    } catch {
      falaStatus.textContent = "Transcrição local pt-BR indisponível ou sem resultado. Use SRT/VTT ou digite as legendas.";
    } finally { el("edicao").disabled = false; }
  };

  function cancelar() {
    cancelado = true;
    video.pause();
    if (gravador && gravador.state !== "inactive") gravador.stop();
  }
  el("parar").onclick = cancelar;
  new MutationObserver(() => {
    if (!el("quadro").closest("[data-painel]").classList.contains("hidden")) return;
    if (gravador) cancelar();
    else video.pause();
  }).observe(el("quadro").closest("[data-painel]"), {attributes:true, attributeFilter:["class"]});
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && gravador) cancelar();
  });
  el("gravar").onclick = async () => {
    if (gravador || !formato.value) return;
    let fluxo, destino;
    cancelado = false;
    const mimeType = formato.value;
    const ext = mimeType.split(";")[0].split("/")[1];
    try {
      validarLegendas(dados().legendas,video.duration);
      if (!plano || plano.total<.1) throw Error("Restaure ao menos 0,1 s de conteúdo.");
      if (foto && !foto.naturalWidth) throw Error("Foto indisponível. Remova ou recarregue.");
    } catch (erro) { aviso.textContent = erro.message; return; }
    video.pause();
    el("edicao").disabled = cursor.disabled = el("tocar").disabled = true;
    el("quadro").scrollIntoView({block:"center"});
    aviso.textContent = "Preparando exportação local…";
    try {
      await prepararAudio();
      opFixas = dados();
      const render = document.createElement("canvas");
      render.width = Number(el("largura-video").value);
      render.height = render.width*16/9;
      saida = render.getContext("2d", {alpha:false,willReadFrequently:true});
      saida.scale(render.width/540,render.height/960);
      destino = audio.createMediaStreamDestination();
      ganho.connect(destino);
      const inicio = salto(plano.remover,0);
      if (video.currentTime !== inicio || video.seeking) {
        await new Promise((resolve,reject) => {
          const tempo = setTimeout(reject,8000);
          video.addEventListener("seeked", () => { clearTimeout(tempo); resolve(); }, {once:true});
          video.currentTime = inicio;
        });
      }
      pintar();
      fluxo = render.captureStream(Number(el("fps-video").value));
      fluxo.addTrack(destino.stream.getAudioTracks()[0]);
      gravador = new MediaRecorder(fluxo,{mimeType,videoBitsPerSecond:Number(el("bits-video").value)*1000000});
      const partes = [];
      gravador.ondataavailable = e => { if (e.data.size) partes.push(e.data); };
      await new Promise((resolve,reject) => {
        gravador.onstop = resolve;
        gravador.onerror = reject;
        video.onended = () => { if (gravador.state !== "inactive") gravador.stop(); };
        gravador.start(1000);
        el("parar").disabled = false;
        aviso.textContent = "Exportando em tempo real…";
        video.play().catch(reject);
      });
      if (cancelado) { aviso.textContent = "Exportação cancelada. Original preservado."; return; }
      if (!partes.length || !gravador.mimeType.startsWith("video/"+ext)) throw Error();
      const blob = new Blob(partes,{type:"video/"+ext});
      const bytes = new Uint8Array(await blob.slice(0,8).arrayBuffer());
      const assinatura = ext === "mp4" ? String.fromCharCode(...bytes.slice(4)) === "ftyp" :
        bytes.slice(0,4).join(",") === "26,69,223,163";
      if (!assinatura) throw Error();
      const duracao = await validarSaidaVideo(blob,render.width,render.height,plano.total/video.playbackRate);
      if (cancelado) { aviso.textContent="Exportação cancelada."; return; }
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "montagem." + ext;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href),60000);
      aviso.textContent = "Cópia " + ext.toUpperCase() + " decodificada • "+render.width+" × "+render.height+
        (duracao ? " • "+duracao.toFixed(2)+" s" : " • duração sem índice")+". Confira som e sincronização.";
    } catch {
      aviso.textContent = "Não foi possível exportar neste formato. Verifique o suporte do navegador.";
    } finally {
      video.pause();
      video.onended = null;
      if (gravador && gravador.state !== "inactive") gravador.stop();
      gravador = null;
      saida = opFixas = null;
      if (destino) ganho.disconnect(destino);
      fluxo?.getTracks().forEach(t => t.stop());
      el("edicao").disabled = cursor.disabled = el("tocar").disabled = false;
      el("parar").disabled = true;
    }
  };
  return {abrir,projeto,video:()=>arquivo};
}
