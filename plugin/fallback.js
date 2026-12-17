// Renderização local. Não interpreta arquivos SVG nem busca recursos externos.
(function(){
"use strict";
const spec=window.fluxerSchema;
const cache={};
let generation=0;
function image(uri,done){
  if(!uri)return;
  const id=generation;
  if(cache[uri])return done(cache[uri]);
  const img=new Image();
  img.onload=function(){if(Object.keys(cache).length>=16)delete cache[Object.keys(cache)[0]];cache[uri]=img;if(id===generation)done(img);};
  img.src=uri;
}
function rectangle(c,w,h,r){
  c.beginPath();
  c.moveTo(r,0);
  c.arcTo(w,0,w,h,r);c.arcTo(w,h,0,h,r);
  c.arcTo(0,h,0,0,r);c.arcTo(0,0,w,0,r);c.closePath();
}
window.localFrame=function(canvas,action,state,size,s,exact,o){
  generation++;
  const wide=size==="wide",w=canvas.width=wide?452:196,h=canvas.height=196;
  const c=canvas.getContext("2d");
  if(exact){
    image(exact,img=>c.drawImage(img,0,0));return;
  }
  const dynamic=["timing","voice","overview"].includes(state);
  if(dynamic){
    s=Object.assign({},s,{showTag:false,showText:false});
    if(action==="summary"){
      s.showIcon=wide&&s.showIcon&&s.logoVisible;
      s.iconSize=s.logoSize||54;s.x+=s.logoX-181;s.y+=s.logoY;s.accent=s.logoColor;
    }else if(action==="timer"){
      if(s.onlyTime){s.showIcon=false;s.showDot=false;s.showHalo=false;}
      if(s.showIcon){s.iconSize*=.33;s.y-=47;}
    }else{
      s.iconSize*=wide ? .58 : .33;s.x+=wide?-165:0;s.y+=wide?0:-44;
    }
  }
  const captions=s.showText||s.showTag;
  const x=(wide&&captions?96:w/2)+s.x,y=(!wide&&captions?94:98)+s.y;
  rectangle(c,w,h,s.radius);c.clip();
  if(s.showBack && s.background!=="transparent"){
    c.fillStyle=s.bg;
    if(s.background==="gradient"){
      const angle=s.angle*Math.PI/180,a=Math.cos(angle),b=Math.sin(angle);
      const l=(w*Math.abs(a)+h*Math.abs(b))/2;
      const g=c.createLinearGradient(w/2-l*a,h/2-l*b,w/2+l*a,h/2+l*b);
      g.addColorStop(0,s.bg);g.addColorStop(1,s.end);c.fillStyle=g;
    }
    c.fillRect(0,0,w,h);
  }
  if(s.showHalo){
    const g=c.createRadialGradient(x,y,2,x,y,s.iconSize*1.38);
    g.addColorStop(0,s.accent);g.addColorStop(1,"transparent");
    c.globalAlpha=s.glow/100;c.fillStyle=g;c.fillRect(0,0,w,h);
    c.globalAlpha=.35;c.strokeStyle=s.accent;c.beginPath();c.arc(x,y,s.iconSize*.68,0,Math.PI*2);c.stroke();c.globalAlpha=1;
  }
  function text(value,xx,yy,width,px,weight,color,font,align,spacing){
    c.font=weight+" "+px+"px \""+font.replace(/"/g,"")+'",sans-serif';
    c.textAlign=align;c.textBaseline="middle";c.fillStyle=color;
    c.letterSpacing=spacing+"px";
    if(/^\d+(?::\d\d)*$/.test(value)&&c.measureText){
      const widths=Array.from("0123456789",d=>c.measureText(d).width);
      const cell=Math.max(...widths);
      const colon=c.measureText(":").width;
      const total=Array.from(value,d=>d===":"?colon:cell).reduce((a,b)=>a+b,0);
      if(total>0){
        const factor=Math.min(1,width/total);
        c.save();
        c.translate(xx+(align==="left"?0:align==="right"?width-total*factor:(width-total*factor)/2),yy);
        c.scale(factor,factor);c.textAlign="center";
        let pos=0;
        for(const d of value){
          const step=d===":"?colon:cell;
          c.fillText(d,pos+step/2,0);pos+=step;
        }
        c.restore();return;
      }
    }
    c.fillText(value,xx+(align==="center"?width/2:align==="right"?width:0),yy,width);
  }
  if(dynamic){
    const clock=(o.hours?"00:":"")+"02"+(o.seconds?":43":"");
    let name="Sala de voz";
    if(name.length>o.limit)name=name.slice(0,o.limit-1)+"…";
    const side=action==="channel"&&wide&&s.showIcon;
    const tx=side?275:w/2,tw=side?320:w-20;
    const label=(v,y,sz,ink)=>text(v,tx-tw/2,y,tw,sz,s.weight,ink||s.color,s.font,s.align,s.spacing);
    if(action==="summary"){
      Object.keys(spec.parts).forEach((key,i)=>{
        if(!s[key+"Visible"]||key==="logo"||!wide&&["connection"].includes(key))return;
        const [px,py,scale]=spec.layout[size][i];
        const xx=w*px/100+s[key+"X"],yy=h*py/100+s[key+"Y"],sz=s[key+"Size"]||scale;
        const value={name,time:clock,microphone:"Mic",sound:"Áudio",connection:"Conectado"}[key];
        const width=["microphone","sound"].includes(key)?54:wide?182:176;
        text(value,xx-width/2,yy,width,width===54?sz/2:sz,s[key+"Weight"],s[key+"Color"],s[key+"Font"],"center",s.spacing);
      });
    }else if(action==="timer"){
      const cap=s.showIcon||(!s.onlyTime&&(o.bottom||o.channelName))?74:154;
      text(clock,10+s.tx,(s.showIcon?113:98)+s.ty,w-20,Math.min(cap,s.fontSize*(wide?2.8:2)),s.weight,s.color,s.font,s.align,s.spacing);
      if(!s.onlyTime){
        label(o.top,17,15,s.accent);if(o.channelName)label(name,151,17);label(o.bottom,173,15,s.accent);
      }
    }else{
        text(name,tx-tw/2+s.tx,(wide||!s.showIcon?90:108)+s.ty,tw,
          s.fontSize*(wide?1.65:1.25),s.weight,s.color,s.font,s.align,s.spacing);
        if(o.connection)label("Conectado",16,14,s.accent);
        label([o.mic?"Mic ativo":"",o.audio?"Ouvindo":""].filter(Boolean).join(" · "),144,16);
        if(o.duration)label(clock,171,17,s.color);
    }
  }
  if(s.showTag)text(action==="deaf"?"ÁUDIO":spec.actions[action].toUpperCase(),wide?180:18,wide?59:22,wide?230:160,wide?15:12,700,s.accent,"Inter","center",1.6);
  if(s.showText)text(s.label,(wide?169:12)+s.tx,(wide?109:168)+s.ty,wide?257:172,s.fontSize*(wide?1.5:1),s.weight,s.color,s.font,s.align,s.spacing);
  if(s.showDot){
    c.fillStyle=s.accent;c.beginPath();c.arc(wide?414:173,wide?32:22,s.dotSize/2,0,Math.PI*2);c.fill();
  }
  if(s.showBorder&&s.border){
    c.save();c.translate(s.border/2,s.border/2);c.lineWidth=s.border;
    rectangle(c,w-s.border,h-s.border,Math.max(0,s.radius-s.border/2));c.strokeStyle=s.borderColor;c.stroke();c.restore();
  }
  let icon=s.icon;
  if(icon==="action")icon=spec.symbol[action];
  if(icon==="auto")icon=spec.base[state].icon;
  if(s.showIcon)image(spec.icons[icon+s.iconStyle],img=>{
    const layer=document.createElement("canvas");layer.width=layer.height=200;
    const d=layer.getContext("2d");
    d.drawImage(img,0,0);d.globalCompositeOperation="source-in";
    d.fillStyle=s.accent;d.fillRect(0,0,200,200);
    c.save();c.translate(x,y);c.rotate(s.rotation*Math.PI/180);c.globalAlpha=s.opacity/100;
    if(s.showShadow){
      c.shadowColor=s.accent+Math.round(s.shadow*2.55).toString(16).padStart(2,"0");
      c.shadowBlur=s.blur*2;c.shadowOffsetY=3;
    }
    c.drawImage(layer,-s.iconSize/2,-s.iconSize/2,s.iconSize,s.iconSize);c.restore();
  });
};
})();
