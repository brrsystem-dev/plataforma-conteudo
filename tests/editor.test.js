"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const E = require("../static/editor.js");

test("editor • preserva quatro famílias, três formatos e assinatura isolada",()=>{
  for(const height of [1080,1350,1920])for(const family of Object.keys(E.themes)){
    const d={...E.initial(),height,pages:[E.page(family,height)]};
    assert.equal(d.pages[0].family,family);
    E.check(JSON.parse(JSON.stringify(d)));
    d.pages[0].layers.at(-1).y=height-80;
    assert.throws(()=>E.check(d), /segura/);
  }
});
test("editor • recusa foto sem direitos ou fonte externa",()=>{
  const d=E.initial();
  d.pages[0].layers.push(E.layer("photo",0,0,20,20,"#000000",{asset:"a"}));
  d.assets.a={rights:false,data:"data:image/jpeg;base64,YQ=="};
  assert.throws(()=>E.check(d), /autorização/);
  d.assets.a={rights:true,data:"https://example.invalid/"};
  assert.throws(()=>E.check(d), /autorização/);
});
test("editor • texto exato inclui espaços, acentos, parágrafos e emoji",()=>{
  const text="  São Paulo   🌳\n\nRua  e bairro";
  const ctx={measureText:s=>({width:s.length})};
  assert.equal(E.lines(ctx,text,100).join("\n"),text);
  assert.deepEqual(E.lines(ctx,"visita na rua",8),["visita ","na rua"]);
});
test("visão local • luminância dos extremos e paleta determinística",()=>{
  assert.equal(E.vision([255,255,255,255]).light,100);
  assert.equal(E.vision([0,0,0,255]).light,0);
  assert.deepEqual(E.vision([255,0,0,255,255,0,0,255,5,0,244,255]).palette,["#f00000","#0000f0"]);
});
test("editor • preserva a identidade da família e impede substituição desconhecida",()=>{
  const d=E.initial();
  d.pages[0].family="Outra";
  assert.throws(()=>E.check(d), /família/);
  d.pages[0].family="Paulista";
  d.safeZones[0].height=0;
  assert.throws(()=>E.check(d), /incompatível/);
});
test("editor • as quatro direções têm posicionamento e tipografia próprios",()=>{
  const docs=Object.keys(E.themes).map(f=>E.page(f,1350));
  const rubricas=docs.map(p=>p.layers.map(l=>[l.type,l.y,l.size,l.font,l.align]));
  assert.equal(new Set(rubricas.map(x=>JSON.stringify(x))).size,4);
});

test("campanha mantém texto, origem e família sem carregar aprovação",()=>{
  const p={id:"sintetica",versao:3,motor:"local-v1",formato:"Carrossel",status:"aprovada",
    briefing:{tema:"Bairro"},roteiro:"Você já visitou a rua?\nRepita o caminho a pé."};
  for(const family of Object.keys(E.themes)){
    const doc=E.campanha(p,family);
    assert.equal(doc.pages.map(pg=>pg.layers[2].text).join("\n"),p.roteiro);
    assert.ok(doc.pages.every(pg=>pg.family===family));
    assert.deepEqual(doc.source,{id:p.id,version:3});
    assert.equal(doc.status,undefined);
  }
  assert.throws(()=>E.campanha({...p,teste:true}));
});
