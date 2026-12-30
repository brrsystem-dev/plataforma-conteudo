"use strict";
const {test}=require("node:test");
const assert=require("node:assert/strict");
const {planoVideo,textoSincronizado,picoVideo}=require("../static/local.js");
const {lerLegendas,empacotar,desempacotar}=require("../static/projeto.js");
const cortes=[{a:2,b:4,estado:"aceito"},{a:1,b:3,estado:"aceito"},{a:4,b:6,estado:"sugerido"}];

test("união de cortes sem dupla contagem ou mutação",()=>{
  const plano=planoVideo(cortes,8);
  assert.deepEqual(plano.remover,[{a:1,b:4,estado:"aceito"}]);
  assert.equal(plano.tempo(2),1);
  assert.equal(plano.total,5);
  assert.equal(cortes[0].a,2);
  assert.throws(()=>planoVideo(cortes,3));
});
test("cortes e velocidade remapeiam legendas e suprimem falas removidas",()=>{
  const l=[{a:0,b:1.5,texto:"Texto exato"},{a:2,b:3,texto:"Fora"},{a:3,b:8,texto:"Fim"}];
  for(const ext of ["srt","vtt"]) {
    const arquivo=textoSincronizado(l,planoVideo(cortes,8),8,1.25,ext);
    assert.deepEqual(lerLegendas(arquivo,4),[{a:0,b:.8,texto:"Texto exato"},{a:.8,b:4,texto:"Fim"}]);
  }
  assert.throws(()=>textoSincronizado([l[1]],planoVideo(cortes,8),8,1,"srt"));
});
test("picos negativos e canais diferentes",()=>{
  assert.equal(picoVideo({numberOfChannels:2,getChannelData:c=>c?[0,-.98]:[0,.22]}),.98);
});
test("restauração de ajustes e recusa de mídia externa",async()=>{
  const p={titulo:"Teste",numero:"",zoom:1,cortes,legendas:[],posicao:"base",estilo:"forte",
    ajustes:{"volume-video":90,"fade-video":1,"ritmo-video":1,"eixo-x":0,"eixo-y":20,
      "largura-video":1080,"fps-video":30,"bits-video":6}};
  const ler=()=>desempacotar(empacotar(p,null,null));
  assert.deepEqual((await ler()).projeto,p);
  p.foto="https://example.invalid/";
  await assert.rejects(ler);
  delete p.foto;
  p.ajustes["volume-video"]=201;
  await assert.rejects(ler);
});
