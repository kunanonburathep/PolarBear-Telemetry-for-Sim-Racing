'use strict';
const $=id=>document.getElementById(id);
const txt=(id,v)=>{const el=$(id);if(el)el.textContent=v;};
const number=(v,d=0)=>Number.isFinite(v)?v.toFixed(d):'—';
const percent=v=>Number.isFinite(v)?Math.max(0,Math.min(100,v*100)):null;
const percentage=v=>Number.isFinite(v)?number(v)+'%':'—';
const windowMs=15000,period=100,hasGraph=!!$('chart');
let history=[],lastMode=null;
if($('rev'))for(let i=0;i<18;i++)$('rev').append(document.createElement('i'));
function render(d,now=performance.now()){
 const s=d?.state||{},mode=d?.mode||'Offline',active=d?.driving===true,connected=d?.connected===true,f1=mode==='F1 25';
 if(mode!==lastMode){history=[];lastMode=mode;}
 document.querySelectorAll('.f1').forEach(e=>e.classList.toggle('hidden',!f1));
 txt('source',mode==='Demo'?'DEMO':connected?(f1?(d.modern?'F1 26':'F1'):'GT7')+' · LIVE':mode==='Offline'?'SERVER OFFLINE':'WAITING FOR GAME');
 $('source').className='status '+(mode==='Demo'?'demo':connected?'live':'');
 if($('gear')){
  txt('speed',active?number(s.speed):'—');txt('gear',active&&Number.isFinite(s.gear)?s.gear===-1?'R':s.gear===0?'N':s.gear:'—');
  txt('rpm',active?number(s.rpm):'—');txt('position','P '+(Number.isFinite(s.position)&&s.position>0?s.position:'—'));
  const maxRpm=mode==='Demo'?12000:s.max_rpm;
  const hasRpm=active&&Number.isFinite(s.rpm)&&Number.isFinite(maxRpm)&&maxRpm>0;
  const rev=hasRpm?s.rpm/maxRpm*18:0;
  $('rev').classList.toggle('unavailable',!hasRpm);
  [...$('rev').children].forEach((e,i)=>e.className=i<rev?(i>=15?'hot':'lit'):'');
  txt('lap',s.lap>0?s.lap+(s.total_laps>0?'/'+s.total_laps:''):'—');
  txt('fuel',Number.isFinite(s.fuel)?number(s.fuel,1)+(f1?' kg':' L'):'—');
  txt('bb',percentage(s.brake_bias));txt('diff',percentage(s.diff_setting));
  txt('ers',Number.isFinite(s.ers_energy)?number(Math.max(0,Math.min(100,s.ers_energy/40000)))+'%':'—');
  txt('aeroLabel',d?.modern?'AERO':'DRS');
  txt('aero',d?.modern?(s.active_aero==null?'—':s.active_aero?'OPEN':'CORNER')+(s.overtake_active?' +':''):s.drs==null?'—':s.drs?'OPEN':'OFF');
  const order=f1?[2,3,0,1]:[0,1,2,3];
  ['fl','fr','rl','rr'].forEach((id,i)=>{
   const index=order[i],v=s.tyres?.[index],wear=s.wear?.[index];
   txt(id,Number.isFinite(v)?number(v)+'°':'—');
   const wearId='wear'+id[0].toUpperCase()+id[1];
   txt(wearId,Number.isFinite(wear)?percentage(wear)+' wear':'');
  });
 }
 if(hasGraph){
  const t=active?percent(s.throttle):null,b=active?percent(s.brake):null;
  for(const [id,v] of [['throttle',t],['brake',b]]){txt(id,percentage(v));$(id+'Bar').style.width=(v??0)+'%';}
  history.push({time:now,t,b});history=history.filter(p=>now-p.time<=windowMs);
  txt('notice',active?'LIVE INPUT':connected?'WAITING FOR TELEMETRY':'NO LIVE DATA');
 }
}
function draw(now){
 const el=$('chart'),r=el.getBoundingClientRect();
 if(r.width&&r.height){
  const scale=Math.min(devicePixelRatio||1,2),w=r.width,h=r.height;
  if(el.width!==Math.round(w*scale)||el.height!==Math.round(h*scale)){el.width=Math.round(w*scale);el.height=Math.round(h*scale);}
  const c=el.getContext('2d');c.setTransform(scale,0,0,scale,0,0);c.clearRect(0,0,w,h);
  const l=26,rgt=4,top=7,bottom=7;
  const x=t=>l+(t-now+windowMs)/windowMs*(w-l-rgt),y=v=>top+(100-v)/100*(h-top-bottom);
  c.font='9px system-ui';c.textAlign='right';c.fillStyle='#a9b7ca';
  for(const v of [0,25,50,75,100]){c.strokeStyle='#344356';c.setLineDash([3,4]);c.beginPath();c.moveTo(l,y(v));c.lineTo(w-rgt,y(v));c.stroke();if(v%50===0)c.fillText(String(v),l-4,y(v)+3);}
  c.setLineDash([]);c.save();c.beginPath();c.rect(l,0,w-l-rgt,h);c.clip();
  for(const [key,color] of [['t','#58d8ae'],['b','#ff6572']]){
   c.strokeStyle=color;c.lineWidth=2;c.lineJoin='round';c.beginPath();let prev=null;
   for(const p of history){const v=p[key];if(v===null){prev=null;continue;}if(!prev||p.time-prev.time>500)c.moveTo(x(p.time),y(v));else c.lineTo(x(p.time),y(v));prev=p;}
   c.stroke();
  }c.restore();
 }
 requestAnimationFrame(draw);
}
async function poll(){
 const abort=new AbortController(),timeout=setTimeout(()=>abort.abort(),1500);
 try{const r=await fetch('/api/overlay',{cache:'no-store',signal:abort.signal});if(!r.ok)throw Error('offline');render(await r.json());}
 catch{render(null);}finally{clearTimeout(timeout);setTimeout(poll,period);}
}
if(hasGraph)requestAnimationFrame(draw);poll();
