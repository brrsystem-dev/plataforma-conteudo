"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {importarPerfil,resumoPerfil,silencios,salto,legendaEm,validarLegendas,
       formatosLocais,desenharVideo} = require("../static/local.js");

test("silêncio precisa ser comum a todos os canais e restaurável", () => {
  const voz = new Float32Array(3000).fill(.5);
  const a = voz.slice(), b = voz.slice();
  a.fill(0,0,2500);
  b.fill(0,1000,2000);
  const pausas = silencios({length:a.length,sampleRate:1000,numberOfChannels:2,getChannelData:i=>[a,b][i]});
  assert.deepEqual(pausas,[{a:1.1,b:1.9,estado:"sugerido"}]);
  for (const estado of ["sugerido","recusado","aceito","sugerido"]) {
    pausas[0].estado = estado;
    assert.equal(salto(pausas,1.4),estado === "aceito" ? 1.9 : 1.4);
    assert.equal(salto(pausas,2),2);
  }
  assert.equal(a.length,3000);
  assert.equal(a[2500],.5);
});

test("ignora pausas curtas e detecta silêncio final", () => {
  const amostras = new Float32Array(2000).fill(.5,400,1200);
  const resultado = silencios({length:2000,sampleRate:1000,numberOfChannels:1,getChannelData:()=>amostras});
  assert.equal(resultado.length,1);
  assert.equal(resultado[0].a,1.3);
});

test("legendas editáveis com limites e tempos do original", () => {
  const itens = [{a:0,b:1,texto:"Visita"},{a:1,b:2,texto:"Olá"}];
  assert.equal(legendaEm(itens,1),"Olá");
  itens[1] = {a:1.25,b:2,texto:"São Paulo"};
  assert.equal(legendaEm(itens,1),"");
  assert.equal(legendaEm(validarLegendas(itens,3),1.25),"São Paulo");
  assert.equal(legendaEm(itens,2),"");
  for (const a of [-1, .8, 2, NaN]) assert.throws(()=>validarLegendas([itens[0],{...itens[1],a}],3));
  assert.throws(()=>validarLegendas(itens,1.5));
  assert.throws(()=>validarLegendas([{a:0,b:1,texto:" "}],3));
});

test("zoom fica recortado no quadro e textos nas faixas externas", () => {
  for (const posicao of ["topo","base"]) {
    const textos = [];
    let recorte, largura, limitado = false;
    const ctx = {fillRect(){},save(){},beginPath(){},rect(...r){recorte=r;},
      clip(){limitado=true;},restore(){limitado=false;},
      drawImage(v,x,y,w){assert.ok(limitado); largura=w;},
      fillText(txt,x,y){assert.ok(!limitado); textos.push({txt,y,cor:this.fillStyle});}};
    desenharVideo(ctx,{videoWidth:540,videoHeight:620,currentTime:1},
      {zoom:1.5,posicao,estilo:"ouro",legendas:[{a:0,b:2,texto:"Preço"}],numero:"7",titulo:"Planta"});
    assert.deepEqual(recorte,[0,150,540,620]);
    assert.equal(largura,810);
    assert.deepEqual(textos.map(t=>t.txt),["7  •  Planta","Preço","@Afernandescorretor"]);
    assert.ok(textos.every(t=>t.y<150 || t.y>770));
    assert.equal(textos[1].cor,"#ffda78");
    assert.equal(textos[1].y,posicao==="topo"?48:805);
    assert.equal(textos[2].y,923);
  }
});

test("somente formatos aceitos pelo navegador", () => {
  assert.deepEqual(formatosLocais(()=>false),[]);
  assert.deepEqual(formatosLocais(t=>t.includes("vp8")),["video/webm;codecs=vp8,opus"]);
  assert.ok(formatosLocais(t=>t.startsWith("video/mp4")).every(t=>!t.includes("webm")));
});

test("CSV com aspas, acentos, zero e células vazias", () => {
  const registros = importarPerfil('\uFEFFtema;gancho;visualizações\r\nA;"Oi; ""SP""";0\nA;;\nB;;10');
  assert.equal(registros[0].gancho,'Oi; "SP"');
  assert.deepEqual(resumoPerfil(registros,"tema","visualizacoes"),[
    {nome:"B",total:1,n:1,soma:10,media:10},{nome:"A",total:2,n:1,soma:0,media:0}]);
  assert.equal(resumoPerfil(registros,"pilar","visualizacoes").length,0);
});

test("JSON sem métrica não inventa desempenho", () => {
  const itens = importarPerfil('[{"pilar":"A","tema":"Rota","alcance":null},{"pilar":"A"}]',true);
  assert.equal(resumoPerfil(itens,"pilar","alcance")[0].media,null);
  assert.equal(resumoPerfil(itens,"tema","alcance")[0].total,1);
  assert.equal(resumoPerfil(itens,"gancho","alcance").length,0);
});

test("recusa esquema ambíguo ou números inválidos", () => {
  for (const csv of ["a,b\n1,2","tema,tema\na,b","tema\na,b","tema,visitas\na,-1","tema,visitas\na,1.000"])
    assert.throws(()=>importarPerfil(csv));
  for (const json of ["{}", "[]", '[{"tema":"A","salvos":false}]']) assert.throws(()=>importarPerfil(json,true));
});
