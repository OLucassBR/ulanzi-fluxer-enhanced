// Substitui somente o transporte no WebView de teste, sem conexão ao host.
window.outbox=[];
window.WebSocket=class {
  constructor(){this.readyState=1;window.transport=this;}
  send(x){outbox.push(JSON.parse(x));}
  close(){this.readyState=3;this.onclose();}
};
function start(action,settings){
  window.connectElgatoStreamDeckSocket(1234,"test","registerPropertyInspector",{},JSON.stringify({
    action:"io.github.taurilanzi.fluxerenhanced."+action,context:action,payload:{settings}
  }));
  transport.onopen();
}
function deliver(msg){transport.onmessage({data:JSON.stringify(msg)});}
function field(id){return document.getElementById(id);}
function change(id,v){
  const input=field(id);
  input.value=v;
  (input.oninput||input.onchange)();
}
function snapshot(){
  return JSON.stringify({
    ready:window.piReady,states:field("state").options.length,themes:field("theme").options.length,
    title:field("action").textContent,error:field("errors").textContent,log:field("log").textContent,
    hint:field("origin").textContent,local:!field("local").hidden,
    width:field("preview").naturalWidth||0,size:field("size").value,
    icon:field("v-iconSize").value,accent:field("v-accent").value
  });
}
