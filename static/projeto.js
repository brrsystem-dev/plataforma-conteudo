"use strict";
const funcoesProjeto = typeof module === "undefined" ? globalThis : require("./local.js");

// SRT e WebVTT em texto simples. Os tempos pertencem ao vídeo original.
function lerLegendas(texto, duracao) {
  const blocos = texto.replace(/^\uFEFF/,"").replace(/\r\n?/g,"\n").trim().split(/\n[ \t]*\n+/);
  const vtt = /^WEBVTT(?:[ \t]|$|\n)/.test(blocos[0]);
  if (vtt) blocos.shift();
  function segundos(valor) {
    const m = /^(?:(\d{2,}):)?([0-5]\d):([0-5]\d)[.,](\d{3})$/.exec(valor);
    if (!m) throw Error("Tempo inválido. Confira o arquivo SRT ou VTT.");
    return Number(m[1] || 0)*3600 + Number(m[2])*60 + Number(m[3]) + Number(m[4])/1000;
  }
  const itens = [];
  for (const bloco of blocos) {
    if (vtt && /^(NOTE|STYLE|REGION)(?:\s|$)/.test(bloco)) continue;
    const linhas = bloco.split("\n");
    if (!linhas[0].includes("-->")) linhas.shift();
    const tempo = /^(\S+)\s+-->\s+(\S+)(?:[ \t].*)?$/.exec(linhas.shift() || "");
    if (!tempo) throw Error("Bloco sem tempos válidos.");
    const fala = linhas.join(" ").trim();
    if (!fala || fala.length > 66) throw Error("Divida os blocos em falas de 1 a 66 caracteres.");
    itens.push({a:segundos(tempo[1]),b:segundos(tempo[2]),texto:fala});
  }
  if (!itens.length || itens.length > 500) throw Error("Use entre 1 e 500 legendas.");
  return funcoesProjeto.validarLegendas(itens,duracao);
}

async function falaDisponivel(R) {
  if (!R?.available || !("processLocally" in R.prototype)) return false;
  try {
    return await R.available({langs:["pt-BR"],processLocally:true}) === "available";
  } catch { return false; }
}

// A API não garante tempos por palavra. Reconhecer blocos reais do áudio com
// tempos de origem conhecidos. Nunca chamar start() sem trilha de áudio.
async function transcreverTrecho(R, contexto, buffer, a, b) {
  const fala = new R();
  fala.lang = "pt-BR";
  fala.processLocally = true;
  if (fala.processLocally !== true) throw Error();
  fala.continuous = true;
  const destino = contexto.createMediaStreamDestination();
  const trilha = destino.stream.getAudioTracks()[0];
  const fonte = contexto.createBufferSource();
  fonte.buffer = buffer;
  fonte.connect(destino);
  let limite, terminar;
  try {
    return await new Promise((resolve,reject) => {
      const frases = [];
      let iniciou = false;
      limite = setTimeout(reject,15000);
      fala.onstart = () => {
        iniciou = true;
        fonte.start(0,a,b-a);
      };
      fonte.onended = () => { terminar = setTimeout(() => fala.stop(),300); };
      fala.onresult = e => {
        for (let i=e.resultIndex;i<e.results.length;i++)
          if (e.results[i].isFinal) frases[i] = e.results[i][0].transcript;
      };
      fala.onerror = e => { if (e.error !== "no-speech") reject(Error()); };
      fala.onend = () => iniciou ? resolve(frases.join(" ").trim()) : reject(Error());
      fala.start(trilha);
    });
  } finally {
    clearTimeout(limite);
    clearTimeout(terminar);
    fala.onstart = fonte.onended = null;
    fala.abort();
    fonte.disconnect();
    trilha.stop();
  }
}

async function transcreverLocal(R,arquivo,duracao,progresso) {
  if (!await falaDisponivel(R) || !arquivo || duracao > 300 || arquivo.size > 100000000) throw Error();
  const contexto = new AudioContext();
  try {
    await contexto.resume();
    const audio = await contexto.decodeAudioData(await arquivo.arrayBuffer());
    if (Math.abs(audio.duration-duracao) > .3) throw Error();
    const itens = [];
    for (let a=0; a<Math.min(audio.duration,duracao); a+=4) {
      const b = Math.min(a+4,audio.duration,duracao);
      progresso(a);
      const texto = await transcreverTrecho(R,contexto,audio,a,b);
      if (texto) {
        if (texto.length > 66) throw Error();
        itens.push({a,b,texto});
      }
    }
    if (!itens.length) throw Error();
    return funcoesProjeto.validarLegendas(itens,duracao);
  } finally { await contexto.close(); }
}

function abrirDados(conta) {
  return new Promise((resolve,reject) => {
    const pedido = indexedDB.open("oficina-local-"+conta,1);
    pedido.onupgradeneeded = () => pedido.result.createObjectStore("dados");
    pedido.onerror = () => reject(pedido.error);
    pedido.onsuccess = () => {
      const db = pedido.result;
      db.onversionchange = () => db.close();
      resolve({
        ler: chave => new Promise((ok,falha) => {
          const r = db.transaction("dados").objectStore("dados").get(chave);
          r.onsuccess = () => ok(r.result);
          r.onerror = () => falha(r.error);
        }),
        salvar: valores => new Promise((ok,falha) => {
          const tx = db.transaction("dados","readwrite");
          const store = tx.objectStore("dados");
          tx.oncomplete = () => ok();
          tx.onabort = () => falha(tx.error);
          try {
            for (const [k,v] of Object.entries(valores)) {
              if (v === null) store.delete(k);
              else store.put(v,k);
            }
          } catch (erro) { tx.abort(); falha(erro); }
        })
      });
    };
  });
}

function empacotar(projeto,perfil,video) {
  const dados = new TextEncoder().encode(JSON.stringify({versao:1,projeto,perfil,
    tamanho:video?.size || 0, tipo:video?.type || ""}));
  const cab = new DataView(new ArrayBuffer(4));
  cab.setUint32(0,dados.length);
  return new Blob([cab,dados,video || ""],{type:"application/octet-stream"});
}

async function desempacotar(f) {
  const n = new DataView(await f.slice(0,4).arrayBuffer()).getUint32(0);
  if (n > 12000000 || n+4 > f.size) throw Error();
  const {versao,projeto:p,perfil,tamanho,tipo} = JSON.parse(await f.slice(4,4+n).text());
  // File.type pode ser vazio. A restauração ainda exige vídeo decodificável em conferirMidia.
  if (versao !== 1 || tamanho !== f.size-4-n || typeof tipo !== "string" ||
      (tamanho && tipo !== "" && !/^video\/[a-z0-9.+-]+$/i.test(tipo))) throw Error();
  if (!p || !Array.isArray(p.legendas) || !Array.isArray(p.cortes) || p.legendas.length>500 ||
      p.cortes.length>500 || typeof p.titulo !== "string" || p.titulo.length>45 ||
      typeof p.numero !== "string" || p.numero.length>8 || !["topo","base"].includes(p.posicao) ||
      !["ouro","leve","forte"].includes(p.estilo) || !Number.isFinite(p.zoom) || p.zoom<1 || p.zoom>2) throw Error();
  if (p.foto && (typeof p.foto!=="string" || p.foto.length>4000000 || !/^data:image\/jpeg;base64,[A-Za-z0-9+/]+=*$/.test(p.foto))) throw Error();
  if (p.ajustes) {
    const opcoes = {"ritmo-video":[.75,1,1.25,1.5],"fade-video":[0,.25,1],"largura-video":[540,1080],
      "fps-video":[24,30],"bits-video":[3,6,8]};
    for (const [id,permitido] of Object.entries(opcoes)) if (!permitido.includes(p.ajustes[id])) throw Error();
    for (const id of ["volume-video","eixo-x","eixo-y"]) {
      const n = p.ajustes[id];
      if (!Number.isInteger(n) || (id==="volume-video" ? n<0 || n>200 : Math.abs(n)>100)) throw Error();
    }
  }
  for (const c of [...p.legendas,...p.cortes]) {
    if (![c.a,c.b].every(v=>v===null || Number.isFinite(v))) throw Error();
  }
  if (p.legendas.some(l=>typeof l.texto !== "string" || l.texto.length>66) ||
      p.cortes.some(c=>!["aceito","recusado","sugerido"].includes(c.estado) ||
        !Number.isFinite(c.a) || !(0<=c.a && c.a<c.b))) throw Error();
  const registros = perfil === null ? null : funcoesProjeto.importarPerfil(JSON.stringify(perfil),true);
  return {projeto:p,perfil:registros,video:tamanho ? f.slice(4+n,f.size,tipo) : null};
}

async function conferirMidia(blob) {
  const prova = document.createElement("video");
  const url = URL.createObjectURL(blob);
  let limite;
  try {
    await new Promise((ok,falha) => {
      limite = setTimeout(falha,15000);
      prova.onloadedmetadata = () => {
        if (prova.videoWidth && Number.isFinite(prova.duration) && prova.duration>0) ok();
        else falha();
      };
      prova.onerror = falha;
      prova.preload = "metadata";
      prova.src = url;
    });
  } finally {
    clearTimeout(limite);
    URL.revokeObjectURL(url);
  }
}

if (typeof module !== "undefined") module.exports = {lerLegendas,falaDisponivel,transcreverLocal,empacotar,desempacotar};

function validarPreparo(p,d) {
  if (!d.legenda.trim() || !d.alt.trim() || !d.capa.trim() || !d.privacidade)
    return "Complete legenda, capa, texto alternativo e privacidade.";
  if (d.colaboradores && !d.colaboradores.split(",").every(n=>/^@?[\w.]{1,50}$/.test(n.trim())))
    return "Separe os identificadores dos colaboradores por vírgula.";
  if (p.compliance?.bloqueios?.length) return "Resolva os bloqueios de compliance da peça.";
  if (p.status !== "aprovada" || !p.aprovado_por || !p.aprovacao_hash)
    return "Revise e aprove a peça individualmente antes de preparar.";
  if (!d.revisado) return "Confira os dados e confirme a revisão manual.";
  return "";
}

async function ligarFila(form,p,banco) {
  const aviso = form.querySelector("output"), botao = form.querySelector("button");
  const chave = "fila:"+p.id;
  const situacao = pronto => {
    const hora = campo("interno").value;
    const indicador = form.closest("details").previousElementSibling;
    if (indicador?.hasAttribute("data-horario"))
      indicador.textContent = (pronto ? "Preparada para revisão manual" : "Em preparação") +
        (hora ? " • horário interno " + hora.replace("T"," ") : "");
  };
  const revisao = p.versao + "/" + (p.aprovacao_hash || "");
  const campos = ["legenda","capa","alt","colaboradores","privacidade","interno"];
  const campo = k => form.elements.namedItem(k);
  const ler = () => ({...Object.fromEntries(campos.map(k => [k,campo(k).value])),
    revisado:campo("revisado").checked, revisao});
  let db;
  form.querySelector("fieldset").disabled = true;
  try {
    db = await banco;
    const salvo = await db.ler(chave);
    if (salvo) {
      for (const k of campos) campo(k).value = salvo[k];
      if (salvo.revisao === revisao) campo("revisado").checked = salvo.revisado;
      situacao(salvo.pronto && !validarPreparo(p,ler()));
      aviso.textContent = salvo.revisao !== revisao ? "Peça alterada. Confira os dados novamente." :
        salvo.pronto && !validarPreparo(p,ler()) ? "Preparação local concluída. Publicação manual." :
        "Dados locais recuperados. Confira antes de repetir.";
    }
    form.querySelector("fieldset").disabled = false;
  } catch {
    aviso.textContent = "Fila local indisponível neste navegador.";
    return;
  }
  let sequencia = 0;
  async function gravar(preparar) {
    const atual = ++sequencia;
    const dados = ler();
    const problema = preparar ? validarPreparo(p,dados) : "";
    const pronto = preparar && !problema;
    if (preparar) botao.disabled = true;
    try {
      await db.salvar({[chave]:{...dados,pronto}});
      if (atual !== sequencia) return;
      aviso.textContent = problema || (pronto ? "Preparação local concluída. Publicação manual." : "Rascunho salvo só neste navegador.");
      situacao(pronto);
      if (preparar) botao.textContent = problema ? "Tentar novamente" : "Validar preparação";
    } catch { aviso.textContent = "Falha ao salvar. Tente novamente."; }
    finally { botao.disabled = false; }
  }
  form.oninput = e => {
    if (e.target !== campo("revisado")) campo("revisado").checked = false;
    gravar(false);
  };
  form.onsubmit = e => { e.preventDefault(); if (!botao.disabled) gravar(true); };
  form.querySelector("[data-limpar-fila]").onclick = async () => {
    if (!confirm("Remover somente a preparação local desta peça?")) return;
    ++sequencia;
    try {
      await db.salvar({[chave]:null});
      form.reset();
      form.closest("details").previousElementSibling.textContent = "";
      botao.textContent = "Validar preparação";
      aviso.textContent = "Preparação removida. Peça preservada.";
    } catch { aviso.textContent = "Não foi possível limpar."; }
  };
}
if (typeof module !== "undefined") module.exports.validarPreparo = validarPreparo;
