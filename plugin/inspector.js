(function(){
"use strict";
const el=id=>document.getElementById(id);
window.piErrors=window.piErrors||[];
const spec=window.fluxerSchema;
const blank=()=>({common:{},states:{}});
const defaults=()=>({size:"square",theme:"",mode:behavior(),options:clone(spec.options),revision:2,visual:blank()});
const clone=v=>JSON.parse(JSON.stringify(v));
const has=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const build=(tag,value)=>{const x=document.createElement(tag);x.textContent=value||"";return x;};
const controls={},groups={},events=[];
let socket,action={},saved={},cfg=null,trial=null,real="offline",values={};
let seq=0,timer,lastSent=null,validation=null,active="micOn",version=0,loaded=false;
let catalog={names:Object.keys(spec.fixed),globalName:"Clean",builtin:Object.keys(spec.fixed),clean:"Clean"};
const kind=()=>String(action.action||"demo.mic").split(".").pop();
const states=()=>spec.available[kind()];
const behavior=()=>Object.keys(spec.modes[kind()])[0]||"none";
const prefs={},partNodes={};
function pref(group,k,title,choices){
  const row=build("label",title);
  const x=build(choices?"select":"input");
  x.id="opt-"+k;
  const val=spec.options[k];
  if(choices)options(x,choices,val);
  else if(typeof val==="boolean")x.type="checkbox";
  else if(typeof val==="number"){
    x.type="number";x.min=spec.limits[k][0];x.max=spec.limits[k][1];x.step=1;
  }else{x.type="text";x.maxLength=64;}
  const changed=()=>{
    if(trial!==null)return;
    if(typeof val==="number"&&(!x.value||!x.validity.valid))return;
    cfg.options[k]=typeof val==="boolean"?x.checked:typeof val==="number"?Number(x.value):x.value;
    store();
  };
  if(choices||typeof val==="boolean")x.onchange=changed;
  else x.oninput=changed;
  x.onblur=()=>syncOptions();
  row.append(x);el(group).append(row);prefs[k]={x,row};
}
function setupOptions(){
  for(const [k,title] of Object.entries({hours:"Incluir horas",
    seconds:"Mostrar segundos",restart:"Reiniciar ao trocar canal",channelName:"Nome do canal",top:"Texto superior",
    bottom:"Texto inferior",mic:"Microfone",audio:"Ensurdecimento",duration:"Duração",connection:"Conexão",
    limit:"Limite de caracteres",scroll:"Rolagem do canal"}))pref("actionOptions",k,title);
  pref("gestures","gestures","Ativar gestos locais");
  pref("gestures","single","Simples",Object.assign({native:"Comportamento da tecla"},spec.bindings));
  pref("gestures","double","Duplo",spec.bindings);
  pref("gestures","long","Longo",spec.bindings);
  pref("gestures","gap","Intervalo do duplo · ms");
  pref("gestures","hold","Duração do longo · ms");
  for(const [part,title] of Object.entries(spec.parts)){
    const box=build("fieldset");
    box.id="part-"+part;
    box.append(build("legend",title));
    el("elements").append(box);
    partNodes[part]=box;
    const props={Visible:"Exibir",Color:"Cor",Size:"Tamanho · 0 automático",X:"Deslocamento X",Y:"Deslocamento Y"};
    if(!["logo","microphone","sound"].includes(part))Object.assign(props,{Font:"Fonte",Weight:"Peso"});
    for(const [key,label] of Object.entries(props))
      field(box.id,part+key,label,({Visible:"checkbox",Color:"color",Font:"text"})[key]||"number");
    const reset=build("button","Restaurar elemento");
    reset.onclick=()=>{
      if(!editing())return;
      const p=target();groups[box.id].forEach(k=>delete p[k]);store();
    };
    box.append(reset);
  }
}
function syncOptions(){
  const a=kind(),o=cfg.options;
  const visible=["gestures"];
  if(a==="timer")visible.push("channelName","top","bottom");
  if(a==="channel")visible.push("mic","audio","duration","connection");
  if(a==="summary"||a==="timer"||a==="channel"&&o.duration)visible.push("hours","seconds","restart");
  if(a==="summary"||a==="channel"||a==="timer"&&o.channelName)visible.push("limit","scroll");
  if(o.gestures)visible.push("single","double","long","gap","hold");
  for(const [k,{row,x}] of Object.entries(prefs)){
    row.hidden=!visible.includes(k);
    x.disabled=trial!==null;
    if(typeof o[k]==="boolean")x.checked=o[k];
    else if(document.activeElement!==x||x.type!=="text")x.value=o[k];
  }
  el("elements").hidden=a!=="summary";
  for(const [k,box] of Object.entries(partNodes))
    box.hidden=cfg.size!=="wide"&&["logo","connection"].includes(k);
}
function options(x,dict,key){
  x.textContent="";
  for(const k of Object.keys(dict)){
    const opt=build("option",dict[k]);opt.value=k;x.appendChild(opt);
  }
  x.value=key;
}
function log(line){
  events.push(new Date().toLocaleTimeString()+"  "+line);
  if(events.length>36)events.shift();
  el("log").textContent=events.join("\n");
}
function notify(text,error=false){
  el(error?"errors":"status").textContent=text;
  log(text);
}
function canonical(obj){
  return JSON.stringify(obj,(_,v)=>{
    if(!v||typeof v!=="object"||Array.isArray(v))return v;
    const o=Object.create(null);
    Object.keys(v).sort().forEach(k=>o[k]=v[k]);
    return o;
  });
}
function send(event,payload){
  if(!socket||socket.readyState!==1)return false;
  socket.send(JSON.stringify({event,action:action.action,context:action.context,payload}));
  log("↑ "+event+" "+(payload.command||"")+" "+(payload.seq||""));
  return true;
}
function request(command,params={}){
  if(!send("sendToPlugin",Object.assign({command},params)))
    notify("Esta operação requer o plugin conectado ao Taurilanzi.",true);
}
function target(visual=cfg.visual){
  const key=el("scope").value;
  if(!key||key==="common")return visual.common;
  if(!visual.states[key])visual.states[key]={};
  return visual.states[key];
}
function store(){
  version++;
  validation=null;
  el("errors").textContent="";
  trial=null;
  general();
  preview();
  if(!loaded||!socket||socket.readyState!==1){
    notify("Edição local · sem gravação no Taurilanzi");return;
  }
  const stamp=canonical(cfg);
  if((lastSent||canonical(saved.fluxer020||saved.fluxer))===stamp)return;
  const packet=Object.assign({},saved,{fluxer020:clone(cfg)});
  if(send("setSettings",packet)){
    lastSent=stamp;
    // Uma única releitura confirma a gravação nos hosts que não enviam eco.
    const session=socket;
    setTimeout(()=>{if(session===socket && lastSent===stamp)send("getSettings",{});},240);
    notify("Configurações enviadas");
  }
}
function editing(){
  if(trial!==null){
    notify("Aplique ou cancele a prévia do tema antes de editar.",true);preview();return false;
  }
  return true;
}
function adjust(k,v){
  if(!editing())return;
  if(typeof v==="string" && (k==="font"||k.endsWith("Font")||k==="label") && /[\\/\x00-\x1f\x7f]/.test(v)){
    notify("Use texto sem barras ou caracteres de controle.",true);return;
  }
  const p=target();
  if(v===undefined)delete p[k];else p[k]=v;
  store();
}
function groupKey(group,k){
  if(!groups[group])groups[group]=[];
  groups[group].push(k);
}
function field(group,k,title,type){
  const row=build("div");row.className="row";
  const label=build("label",title);
  let x;
  if(typeof type==="object"){
    x=build("select");options(x,type,"");
  }else{
    x=build("input");x.type=type;
    if(type==="number"){
      [x.min,x.max]=spec.ranges[k];x.step=1;
      x.title=x.min+" a "+x.max;
    }
    if(type==="text")x.maxLength=64;
  }
  x.id="v-"+k;
  x.oninput=()=>{
    if(type==="number"&&(!x.validity.valid||!x.value))return;
    adjust(k,type==="checkbox"?x.checked:type==="number"?Number(x.value):x.value);
  };
  if(typeof type==="object"||type==="checkbox"){x.onchange=x.oninput;x.oninput=null;}
  if(type==="number"||type==="text")x.onblur=()=>{x.value=values[k];};
  const undo=build("button","↶");undo.className="undo";undo.title="Herdar "+title;
  undo.onclick=()=>adjust(k,undefined);
  label.append(x);row.append(label,undo);el(group).append(row);
  groupKey(group,k);
  controls[k]={x,undo,type,row,label};
}
function asset(group,key,title){
  groupKey(group,key);
  const inp=build("input");inp.type="file";inp.accept=".png,.svg";inp.hidden=true;
  const add=build("button",title);
  const clear=build("button","Remover");
  const buttons=build("div");buttons.className="buttons";buttons.append(add,clear,inp);
  add.onclick=()=>inp.click();
  clear.onclick=()=>{
    if(!editing())return;
    const p=target();
    delete p[key];delete p[key==="image"?"icon":"background"];store();
  };
  inp.onchange=async()=>{
    const f=inp.files[0];inp.value="";
    if(!f)return;
    const isSvg=/\.svg$/i.test(f.name);
    if((!isSvg&&!/\.png$/i.test(f.name))||f.size>(isSvg?49152:131072)){
      notify("Use PNG até 128 KiB ou SVG simples até 48 KiB.",true);return;
    }
    if(!editing())return;
    const current=version,scope=el("scope").value;
    try{
      const bytes=new Uint8Array(await f.arrayBuffer());
      let s="";for(const b of bytes)s+=String.fromCharCode(b);
      if(version!==current||scope!==el("scope").value||trial!==null)return;
      const config=clone(cfg),p=target(config.visual);
      p[key]="data:image/"+(isSvg?"svg+xml":"png")+";base64,"+btoa(s);
      p[key==="image"?"icon":"background"]=key==="image"?"custom":"image";
      validation={config,seq:++version};
      request("validate",validation);
    }catch{notify("Não foi possível ler a imagem.",true);}
  };
  el(group).append(buttons,build("small","PNG até 128 KiB ou SVG geométrico até 48 KiB, sem referências externas."));
}
function createForm(){
  field("appearance","bg","Cor do fundo","color");
  field("appearance","accent","Cor do ícone","color");
  field("appearance","iconSize","Tamanho do ícone · px","number");
  field("appearance","onlyTime","Somente tempo","checkbox");
  field("appearance","showText","Exibir texto","checkbox");
  field("appearance","label","Texto personalizado","text");
  field("appearance","color","Cor do texto","color");
  field("appearance","fontSize","Tamanho do texto · px","number");
  field("appearance","showDot","Indicador de estado","checkbox");
  field("icons","showIcon","Exibir ícone","checkbox");
  field("position","dotSize","Indicador · px","number");
  field("texts","showTag","Título da ação","checkbox");
  field("edges","showHalo","Círculos e brilho","checkbox");
  field("edges","glow","Brilho · %","number");
  field("icons","icon","Símbolo",{action:"Símbolo da ação",auto:"Conforme o estado",mic:"Microfone",micOff:"Microfone cortado",phones:"Fones",
    phonesOff:"Fones cortados",wave:"Onda sonora",call:"Telefone",power:"Energia",offline:"Desconectado",
    summary:"Resumo",channel:"Canal de voz",clock:"Relógio",alert:"Alerta",custom:"Importado"});
  field("icons","iconStyle","Estilo",{outline:"Outline",filled:"Filled",rounded:"Rounded"});
  asset("icons","image","Importar ícone");
  field("icons","tint","Recolorir importado","checkbox");
  for(const [k,v] of Object.entries({opacity:"Opacidade · %",x:"Deslocamento X",y:"Deslocamento Y",rotation:"Rotação · °"}))field("position",k,v,"number");

  field("texts","font","Família da fonte","text");
  field("texts","align","Alinhamento",{left:"Esquerda",center:"Centro",right:"Direita"});
  for(const [k,v] of Object.entries({weight:"Peso",spacing:"Entre letras · px",tx:"Deslocamento X",ty:"Deslocamento Y"}))field("texts",k,v,"number");
  field("backgrounds","showBack","Mostrar fundo","checkbox");
  field("backgrounds","background","Tipo",{solid:"Sólido",transparent:"Transparente",gradient:"Gradiente linear",image:"Imagem"});

  field("backgrounds","end","Cor final","color");
  field("backgrounds","angle","Ângulo · °","number");
  asset("backgrounds","photo","Importar fundo");
  field("edges","showBorder","Mostrar borda","checkbox");
  field("edges","borderColor","Cor da borda","color");
  field("edges","border","Espessura · px","number");
  field("edges","radius","Arredondamento · px","number");
  field("edges","showShadow","Sombra do ícone","checkbox");
  field("edges","shadow","Intensidade · %","number");
  field("edges","blur","Desfoque · px","number");

  for(const group of Object.keys(groups)){
    const reset=build("button",group==="icons"?"Restaurar ícone original":"Restaurar seção");
    reset.onclick=()=>{
      if(!editing())return;
      const p=target();
      groups[group].forEach(k=>delete p[k]);store();
    };
    el(group).appendChild(reset);
  }
  log("Fluxer Enhanced "+spec.version+" · "+Object.keys(controls).length+" controles visuais carregados");
}
function initStates(){
  const list={};
  states().forEach(k=>list[k]=spec.states[k]);
  active=states()[0];
  options(el("state"),Object.assign({live:"Ao vivo"},list),active);
  options(el("scope"),Object.assign({common:"Todos os estados"},list),active);
}
function general(){
  el("action").textContent=spec.actions[kind()];
  el("size").value=cfg.size;
  el("modeRow").hidden=!Object.keys(spec.modes[kind()]).length;
  options(el("mode"),spec.modes[kind()],cfg.mode);
  syncOptions();
  const names=Object.create(null);
  catalog.names.forEach(n=>names[n]=n);
  options(el("global"),names,catalog.globalName);
  const inherited=cfg.revision===1&&catalog.legacyOriginal!==false?"Fluxer Original":catalog.globalName;
  const choices=Object.assign(Object.create(null),{"":"Global · "+inherited},names);
  if(!has(choices,cfg.theme))choices[cfg.theme]=cfg.theme;
  options(el("theme"),choices,trial===null?cfg.theme:trial);
  el("paste").disabled=!catalog.copied||trial!==null;
  for(const id of ["clear","clearState","reset","resetMode","mode","size","applyGlobal","save","duplicate","copy","import","export"])
    el(id).disabled=trial!==null;
  el("apply").disabled=trial===null;
  el("cancel").hidden=trial===null;
  el("hint").textContent=trial===null?"Selecione um tema para testar antes de aplicar.":"Prévia do tema · a tecla ainda não mudou.";
}
function populate(s){
  el("elements").hidden=kind()!=="summary"||active!=="overview";
  values=s;
  const timer=kind()==="timer"&&active==="timing";
  controls.onlyTime.row.hidden=!timer;
  if(controls.color.label.firstChild){
    controls.color.label.firstChild.nodeValue=timer?"Cor do tempo":"Cor do texto";
    controls.fontSize.label.firstChild.nodeValue=timer?"Fonte do tempo · base":"Tamanho do texto · px";
  }
  const visual=cfg.visual,scope=el("scope").value;
  const patch=scope==="common"?visual.common:(visual.states[scope]||{});
  for(const k of Object.keys(controls)){
    const {x,undo,type}=controls[k];
    if(!has(s,k))continue;
    x.disabled=trial!==null;
    if(document.activeElement!==x || x.disabled || type!=="text"&&type!=="number"){
      if(type==="checkbox")x.checked=s[k];else x.value=s[k];
    }
    undo.disabled=trial!==null||!has(patch,k);
  }
}
function example(){
  if(trial===null)return cfg;
  return Object.assign({},cfg,{visual:blank(),theme:trial,revision:2});
}
function local(){
  const config=example(),size=config.size,visual=config.visual;
  const state=el("state").value==="live"?"offline":el("state").value;
  const name=config.theme||(config.revision===1&&catalog.legacyOriginal!==false?"Fluxer Original":catalog.globalName);
  const key=name===catalog.clean?"Clean":name;
  const theme=has(spec.fixed,key)?spec.fixed[key]:blank();
  const s=Object.assign({},spec.base[state],theme.common,theme.states[state],visual.common,visual.states[state]);
  active=state;
  populate(s);
  el("local").hidden=false;
  el("preview").hidden=true;
  const untouched=!Object.keys(visual.common).length&&!Object.keys(visual.states[state]||{}).length;
  const exact=untouched && canonical(cfg.options)===canonical(spec.options) && (key==="Clean"||!!window.fluxerDemo);
  const frameKey=kind()+state+size;
  const png=window.fluxerDemo?window.fluxerDemo[key+frameKey]:spec.frames[frameKey];
  el("origin").textContent=(exact?"Prévia local":"Prévia local aproximada")+" · "+spec.states[state];
  if(window.localFrame){
    try{window.localFrame(el("local"),kind(),state,size,s,exact?png:null,config.options);}
    catch(e){notify("Prévia local — "+e.message,true);}
  }
}
function preview(){
  const current=++seq;
  clearTimeout(timer);
  local();
  if(!socket||socket.readyState!==1)return;
  timer=setTimeout(()=>{
    if(current!==seq)return;
    request("preview",{seq:current,state:el("state").value,config:example()});
    setTimeout(()=>{
      if(current===seq && !el("local").hidden)log("Prévia "+current+" · sem PNG após 2 s");
    },2000);
  },40);
}
let probing=false;
el("probe").onclick=()=>request("diagnose",{enabled:!probing});
function probeState(active){
  probing=active;
  el("probe").textContent=active?"Encerrar teste":"Testar gestos sem comandos";
  el("probeInfo").textContent=active?"Teste ativo · comandos desta tecla suspensos.":"Aguarde a confirmação antes de pressionar a tecla de teste.";
  el("log").hidden=false;
}
function receive(p){
  if(p.type==="diagnostic"){probeState(p.active);return;}
  if(p.type==="gesture"){log(p.ms+" ms · "+p.event);return;}
  log("↓ "+p.type+" "+(p.seq||""));
  if(p.type==="catalog"){
    catalog=p;
    general();preview();
  }else if(p.type==="preview" && p.seq===seq){
    if(typeof p.image!=="string"||!p.image.startsWith("data:image/png;base64,")||!has(spec.states,p.state)){
      notify("O renderizador não retornou um PNG e um estado válidos.",true);return;
    }
    real=p.real;active=p.state;
    el("diag").textContent="Fluxer · "+spec.states[real]+" · "+p.detail;
    populate(p.values);
    const img=el("preview");
    img.onload=()=>{
      if(seq!==p.seq)return;
      img.hidden=false;el("local").hidden=true;
      el("origin").textContent=(el("state").value==="live"?"Ao vivo":"Exemplo")+" · "+spec.states[active]+" · PNG da tecla";
      log("PNG carregado · "+img.naturalWidth+" × "+img.naturalHeight);
    };
    img.onerror=()=>{if(seq===p.seq){local();notify("Falha ao carregar o PNG do plugin.",true);}};
    img.src=p.image;
  }else if(p.type==="validated" && validation && validation.seq===p.seq){
    cfg=validation.config;store();
  }else if(p.type==="error"){
    if(p.operation==="preview"&&p.seq!==seq)return;
    if(p.operation==="validate")validation=null;
    notify(p.message,true);
  }else if(p.type==="export"){
    const a=build("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(p.doc,null,2)],{type:"application/json"}));
    a.download="Fluxer-Enhanced-tema.json";document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  }else if(p.type==="paste"){
    cfg.theme="Fluxer Original";cfg.visual=p.visual;store();
  }else if(p.type==="done"){
    if(["save","import"].includes(p.operation)){
      cfg.theme=p.name;cfg.visual=blank();store();
    }
    notify(({copy:"Visual copiado nesta sessão",global:"Tema global aplicado",save:"Tema salvo",import:"Tema importado"})[p.operation]);
  }
}
function apply(name){
  const v=cfg.visual;
  if((Object.keys(v.common).length||Object.values(v.states).some(s=>Object.keys(s).length))&&
    !confirm("Substituir os ajustes visuais desta tecla? O formato e o comportamento serão mantidos."))return;
  cfg.revision=2;cfg.theme=name;cfg.visual=blank();store();
}
function tab(advanced){
  el("fine").hidden=!advanced;el("simple").hidden=advanced;el("appearance").hidden=advanced;
  el("advanced").setAttribute("aria-pressed",String(advanced));
  el("basic").setAttribute("aria-pressed",String(!advanced));
}
el("basic").onclick=()=>tab(false);
el("advanced").onclick=()=>tab(true);
el("trace").onclick=()=>{el("log").hidden=!el("log").hidden;};
el("theme").onchange=()=>{trial=el("theme").value;general();preview();};
el("cancel").onclick=()=>{trial=null;general();preview();};
el("apply").onclick=()=>apply(trial);
el("clean").onclick=()=>apply(catalog.clean);
el("resetMode").onclick=()=>{cfg.size="square";cfg.mode=behavior();cfg.options=clone(spec.options);store();};
for(const k of ["size","mode"])el(k).onchange=()=>{
  if(trial!==null){general();notify("Aplique ou cancele a prévia antes de alterar a tecla.",true);return;}
  cfg[k]=el(k).value;
  store();
};
el("state").onchange=()=>{
  el("scope").value=el("state").value==="live"?"common":el("state").value;
  preview();
};
el("scope").onchange=()=>{
  if(el("scope").value!=="common")el("state").value=el("scope").value;
  preview();
};
el("clearState").onclick=()=>{delete cfg.visual.states[active];store();};
el("clear").onclick=()=>{cfg.visual=blank();store();};
el("reset").onclick=()=>{if(confirm("Restaurar esta tecla?")){cfg=defaults();store();}};
function nameInput(){return el("name").value.trim();}
function save(duplicate){
  const name=nameInput();
  if(!name||catalog.builtin.includes(name)){notify("Informe um nome próprio para o tema.",true);return;}
  const replace=catalog.names.includes(name);
  if(duplicate&&replace){notify("Escolha um nome novo para duplicar.",true);return;}
  if(replace&&!confirm("Atualizar o tema em todas as teclas vinculadas?"))return;
  request("save",{name,config:cfg,replace});
}
el("save").onclick=()=>save(false);
el("duplicate").onclick=()=>save(true);
el("applyGlobal").onclick=()=>request("global",{name:el("global").value});
el("copy").onclick=()=>request("copy",{config:cfg});
el("paste").onclick=()=>request("paste");
el("export").onclick=()=>request("export",{config:cfg});
el("refresh").onclick=()=>{el("errors").textContent="";request("hello");preview();};
el("import").onclick=()=>el("json").click();
el("json").onchange=async()=>{
  const file=el("json").files[0];el("json").value="";
  if(!file)return;
  const name=nameInput();
  if(!name||catalog.names.includes(name)){notify("Escolha um nome novo para importar.",true);return;}
  try{
    if(file.size>440000)throw Error();
    request("import",{name,doc:JSON.parse(await file.text())});
  }catch{notify("JSON inválido ou muito grande.",true);}
};
function load(data){
  saved=clone(data||{});
  const raw=saved.fluxer020||saved.fluxer||{};
  cfg=Object.assign(defaults(),clone(raw));
  cfg.options=clone(spec.options);
  for(const key of Object.keys(cfg.options)){
    if(raw.options&&has(raw.options,key))cfg.options[key]=raw.options[key];
  }
  for(const key of ["single","double","long"]){
    if(key==="single"&&cfg.options[key]==="native")continue;
    if(!has(spec.bindings,cfg.options[key]))cfg.options[key]="none";
  }
  if(!has(spec.modes[kind()],cfg.mode))cfg.mode=behavior();
  if(raw.visual&&!raw.revision)cfg.revision=1;
  if(!cfg.visual||typeof cfg.visual!=="object"||Array.isArray(cfg.visual))cfg.visual=blank();
  for(const key of ["common","states"]){
    const item=cfg.visual[key];
    if(!item||Array.isArray(item)||typeof item!=="object")cfg.visual[key]={};
  }
  for(const key of Object.keys(cfg.visual.states)){
    if(!has(spec.states,key))delete cfg.visual.states[key];
  }
  for(const layer of [cfg.visual.common,...Object.values(cfg.visual.states)]){
    for(const key of Object.keys(layer)){
      if(key.startsWith("status"))delete layer[key];
    }
    if(layer.icon && !["auto","action","custom"].includes(layer.icon)&&!spec.icons[layer.icon+"outline"])delete layer.icon;
  }
  general();preview();
}
function packet(data){
  const message=JSON.parse(data);
  if(message.context && message.context!==action.context || message.action && message.action!==action.action)return;
  const p=message.payload||{};
  log("↓ "+message.event);
  if(message.event==="didReceiveSettings"&&p.settings){
    if(lastSent){
      if(canonical(p.settings.fluxer020)!==lastSent){log("Eco diferente da última edição · ignorado");return;}
      lastSent=null;saved=clone(p.settings);notify("Configurações salvas nesta tecla");return;
    }
    if(canonical(saved)!==canonical(p.settings))load(p.settings);
    notify("Configurações carregadas");
  }
  if(message.event==="sendToPropertyInspector")receive(p);
}
window.connectElgatoStreamDeckSocket=function(port,uuid,register,info,actionInfo){
  const old=socket;socket=null;
  if(old)old.close();
  el("errors").textContent=window.piErrors.join(" · ");
  lastSent=null;loaded=false;trial=null;validation=null;version++;real="offline";
  action=typeof actionInfo==="string"?JSON.parse(actionInfo):actionInfo;
  probeState(false);el("log").hidden=true;
  initStates();load((action.payload||{}).settings);
  const ws=socket=new WebSocket("ws://127.0.0.1:"+Number(port)+"/");
  ws.onopen=()=>{
    if(socket!==ws)return;
    ws.send(JSON.stringify({event:register,uuid}));log("↑ "+register);
    loaded=true;
    send("getSettings",{});
    request("hello");preview();
    notify("Configurações carregadas");
  };
  ws.onmessage=e=>{
    if(socket!==ws)return;
    try{packet(e.data);}catch(error){notify("Mensagem do Taurilanzi — "+error.message,true);}
  };
  ws.onerror=()=>{if(socket===ws)notify("Falha na conexão WebSocket local.",true);};
  ws.onclose=()=>{if(socket===ws){loaded=false;clearTimeout(timer);local();notify("Conexão encerrada. Reabra o painel.",true);}};
};
window.addEventListener("pagehide",()=>{clearTimeout(timer);send("sendToPlugin",{command:"close"});});
if(window.fluxerDemo){
  el("demoAction").onchange=()=>{
    action={action:"demo."+el("demoAction").value};
    trial=null;initStates();load({});
  };
}
initStates();
createForm();
setupOptions();
load({});
notify(window.fluxerDemo?"Demonstração local · alterações temporárias":"Configurações locais carregadas");
if(window.piErrors.length)el("errors").textContent=window.piErrors.join(" · ");
window.piReady=true;
})();
