const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync("plugin/inspector.html","utf8");
const ctx=vm.createContext({ids:Array.from(html.matchAll(/id="([^"]+)"/g),m=>m[1])});
for(const f of ["tests/dom.js","plugin/schema.js","plugin/fallback.js","plugin/inspector.js","tests/bridge.js"]){
  vm.runInContext(fs.readFileSync(f,"utf8"),ctx,{filename:f});
}
const run=s=>vm.runInContext(s,ctx);
const state=()=>JSON.parse(run("snapshot()"));
assert(state().ready && state().local && state().states===8);
for(const action of ["mic","deaf"]){
  run('outbox=[];start("'+action+'",{extra:7});flush()');
  assert.equal(ctx.outbox[0].event,"registerPropertyInspector");
  assert.equal(ctx.outbox[2].payload.command,"hello");
  assert.equal(ctx.outbox[3].payload.command,"preview");
  run('change("theme","Glass");flush();field("cancel").click();change("state","idle");flush()');
  assert.equal(ctx.outbox.filter(x=>x.event==="setSettings").length,0);
  run('change("size","wide");flush()');
  const saved=ctx.outbox.find(x=>x.event==="setSettings");
  assert.equal(saved.payload.extra,7);
  assert.equal(saved.payload.fluxer020.size,"wide");
  assert.equal(saved.context,action);
  run('deliver({event:"didReceiveSettings",context:"other",payload:{settings:{}}})');
  assert.equal(state().size,"wide");
  run('deliver({event:"sendToPropertyInspector",payload:{type:"preview",seq:0,image:"bad"}})');
  assert.equal(state().error,"");
  run('change("v-accent","#ff0000");flush();change("state","closed");flush()');
  assert.equal(state().accent,"#414141");
  run('field("advanced").click();change("v-iconStyle","filled");flush()');
  assert(!ctx.outbox.some(e=>e.event==="keyDown"));
}
console.log("Node · inicialização local, catálogo ausente, isolamento e gravação independente OK");
const demo=fs.readFileSync("demos/inspector.html","utf8");
const env=vm.createContext({ids:Array.from(demo.matchAll(/id="([^"]+)"/g),m=>m[1])});
vm.runInContext(fs.readFileSync("tests/dom.js","utf8"),env);
for(const m of demo.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(m[1],env);
assert(env.piReady);
assert.equal(Object.keys(env.fluxerDemo).length,704);
vm.runInContext('map.demoAction.value="deaf";map.demoAction.onchange();map.theme.value="Glass";map.theme.onchange()',env);
assert.equal(env.map.action.textContent,"Ensurdecimento");
console.log("Demonstração · 704 exemplos e alternância de ação OK");
run('outbox=[];start("mic",{fluxer:{mode:"off",size:"wide",theme:"Glass"}});flush()');
assert.equal(state().size,"wide");
assert(!ctx.outbox.some(x=>x.event==="setSettings"));
run('change("size","square");flush()');
const edit=ctx.outbox.find(x=>x.event==="setSettings").payload;
assert.equal(edit.fluxer.size,"wide");
assert.equal(edit.fluxer020.size,"square");
assert.equal(edit.fluxer020.mode,"off");
for(const action of ["timer","channel","summary"]){
  run('outbox=[];start("'+action+'",{});flush()');
  assert(state().local && !state().error);
  run('change("size","wide");flush()');
  assert.equal(ctx.outbox.find(x=>x.event==="setSettings").payload.fluxer020.size,"wide");
  assert(!state().error);
}
assert.deepEqual(Object.keys(ctx.fluxerSchema.actions),["mic","deaf","timer","channel","summary"]);
assert(!Object.keys(ctx.fluxerSchema.parts).includes("status"));
run('outbox=[];start("timer",{fluxer020:{options:{long:"settings",single:"disconnect"},visual:{common:{statusSize:23},states:{away:{}}}}});flush()');
assert(!ctx.map["v-onlyTime"].disabled);
run('map["v-onlyTime"].checked=true;map["v-onlyTime"].onchange();flush()');
const timerEdit=ctx.outbox.find(x=>x.event==="setSettings").payload.fluxer020;
assert.equal(timerEdit.options.long,"none");
assert.equal(timerEdit.options.single,"none");
assert(timerEdit.visual.states.timing.onlyTime);
assert(!("statusSize" in timerEdit.visual.common));
assert(!("away" in timerEdit.visual.states));
assert.equal(state().error,"");
