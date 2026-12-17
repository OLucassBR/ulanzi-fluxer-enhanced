// DOM mínimo para JavaScriptCore. Nenhum teste de pixels depende deste arquivo.
var window=globalThis,piErrors=[],map={},pending=new Map(),counter=0;
var addEventListener=function(){},confirm=function(){return true;};
var setTimeout=function(f,ms){pending.set(++counter,{f,ms});return counter;};
var clearTimeout=function(id){pending.delete(id);};
function flush(){
  const jobs=Array.from(pending.values()).sort((a,b)=>a.ms-b.ms);
  pending.clear();
  jobs.forEach(job=>job.f());
}
class Element{
  constructor(){this.children=[];this.value="";this.validity={valid:true};}
  set id(v){map[v]=this;this.nameId=v;}
  get id(){return this.nameId;}
  set textContent(v){this.text=v;this.children=[];}
  get textContent(){return this.text||"";}
  get options(){return this.children;}
  set src(value){this.url=value;this.naturalHeight=196;this.naturalWidth=map.size.value==="wide"?452:196;if(this.onload)this.onload();}
  get src(){return this.url;}
  getContext(){return new Proxy({},{get:(o,k)=>()=>({addColorStop(){}})});}
  append(...args){this.children.push(...args);}
  appendChild(x){this.append(x);}
  setAttribute(k,v){this[k]=v;}
  click(){this.onclick();}
}
var Image=Element;
var document={addEventListener,getElementById:id=>map[id],createElement:()=>new Element()};
ids.forEach(id=>{new Element().id=id;});
