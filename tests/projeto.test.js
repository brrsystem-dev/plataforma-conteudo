"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {lerLegendas, falaDisponivel, transcreverLocal, empacotar, desempacotar, validarPreparo} = require("../static/projeto.js");
const {legendaEm} = require("../static/local.js");

test("SRT, BOM, milissegundos, quebras e edição", () => {
  const itens = lerLegendas("\ufeff1\r\n00:00:00,125 --> 00:00:01,500\r\nSão\r\nPaulo\r\n\r\n2\r\n00:00:01,500 --> 00:00:02,000\r\nVisita", 3);
  assert.equal(legendaEm(itens,.12),"");
  assert.equal(legendaEm(itens,.125),"São Paulo");
  assert.equal(legendaEm(itens,1.5),"Visita");
  itens[1].texto = "Teste";
  itens[1].a = 1.6;
  assert.equal(legendaEm(itens,1.55),"");
  assert.equal(legendaEm(itens,1.65),"Teste");
});

test("VTT com nota, identificador e configuração de posição externa ignorada", () => {
  const texto = "WEBVTT\n\nNOTE observação\n\nitem\n00:00.000 --> 00:03.125 line:50%\nOlá";
  assert.deepEqual(lerLegendas(texto,4),[{a:0,b:3.125,texto:"Olá"}]);
  for (const ruim of ["WEBVTT", "sem tempos", "00:70.000 --> 00:03.000\na", texto+"x".repeat(80),
    texto+"\n\n00:02.000 --> 00:03.000\nb"]) assert.throws(()=>lerLegendas(ruim,4));
  assert.throws(()=>lerLegendas(texto,1));
});

test("transcrição só admite pacote pt-BR presente e modo local", async () => {
  class API {
    get processLocally() {return true;}
    static async available(op) {
      assert.deepEqual(op,{langs:["pt-BR"],processLocally:true});
      return this.estado;
    }
  }
  assert.equal(await falaDisponivel(null),false);
  for (const estado of ["unavailable","downloadable","downloading"]) {
    API.estado = estado;
    assert.equal(await falaDisponivel(API),false);
    await assert.rejects(transcreverLocal(API,{},5,()=>{}));
  }
  API.estado = "available";
  assert.equal(await falaDisponivel(API),true);
});

test("cópia portátil conserva mídia e dados importados, rejeita arquivo truncado", async () => {
  const projeto = {legendas:[{a:0,b:1,texto:"Olá"}],cortes:[{a:1,b:2,estado:"aceito"}],
    titulo:"Visita",numero:"3",posicao:"base",estilo:"ouro",zoom:1.2};
  const perfil = [{tema:"Custo",salvos:0}];
  const arq = empacotar(projeto,perfil,new Blob(["amostra"],{type:"video/webm"}));
  const retorno = await desempacotar(arq);
  assert.deepEqual(retorno.projeto,projeto);
  assert.deepEqual(retorno.perfil,perfil);
  assert.equal(await retorno.video.text(),"amostra");
  await assert.rejects(desempacotar(arq.slice(0,-1)));
  await assert.rejects(desempacotar(empacotar({...projeto,zoom:10},perfil,null)));
});

test("preparo exige aprovação individual e revisão, sem efeito sobre calendário ou peça", () => {
  const p = Object.freeze({status:"aprovada",aprovado_por:"teste",aprovacao_hash:"hash"});
  const d = {legenda:"Post",capa:"1",alt:"Prédio",privacidade:"Privado",revisado:true,interno:"2030-01-01T10:00"};
  for (const k of ["legenda","alt","capa","privacidade","revisado"])
    assert.ok(validarPreparo(p,{...d,[k]:""}));
  assert.ok(validarPreparo({...p,status:"rascunho"},d));
  assert.ok(validarPreparo({...p,compliance:{bloqueios:["promessa"]}},d));
  assert.ok(validarPreparo(p,{...d,colaboradores:"com espaços"}));
  assert.equal(validarPreparo(p,d),"");
  assert.equal(validarPreparo(p,d),"");
});

test("cópia sem MIME conserva os bytes e continua recusando tipo não audiovisual", async () => {
  const projeto = {legendas:[],cortes:[],titulo:"Visita",numero:"",posicao:"base",estilo:"forte",zoom:1};
  const original = new Blob([new Uint8Array([26,69,223,163])]);
  const {video} = await desempacotar(empacotar(projeto,null,original));
  assert.equal(video.type,"");
  assert.deepEqual(await video.arrayBuffer(),await original.arrayBuffer());
  await assert.rejects(desempacotar(empacotar(projeto,null,new Blob([original],{type:"text/plain"}))));
});
