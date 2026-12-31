"use strict";
const $=id=>document.getElementById(id);
const C={blue:'#83b7ff',lime:'#ff923c',red:'#ff5e64',muted:'#9aabc4'};
let currentPage='live', mode='Demo', chosen='Demo', configured=false, rows=[], comparison=null, status=null, benchmarkPair=null, compareToken=0, loadToken=0;
const safe=v=>v==null||!Number.isFinite(v)?'—':v;
const fmt=t=>!Number.isFinite(t)||t<=0?'—':Math.floor(t/60)+':'+(t%60).toFixed(3).padStart(6,'0');
const txt=(id,v)=>$(id).textContent=v;
const num=(v,n=0)=>Number.isFinite(v)?v.toFixed(n):'—';
const api=async(path,opts)=>{const r=await fetch(path,opts); const d=await r.json(); if(!r.ok)throw Error(d.error||'Request failed');return d;};
for(let i=0;i<20;i++)$('rev').append(document.createElement('i'));
function syncGameUI(){
 const f1=mode==='F1 25',gt=mode==='GT7',f126=f1&&status?.state?.packet_format===2026&&status?.state?.regulations_2026===true;
 document.querySelectorAll('[data-game]').forEach(el=>el.classList.toggle('hidden',!({f1,gt,f126}[el.dataset.game])));
 document.body.dataset.game=gt?'gt':f1?'f1':'demo';
 renderSetupGuides();
 txt('engFuelHeading','FUEL');txt('bestBenchmark',gt?'Fastest recorded':'Fastest valid');
 if(currentPage==='energy'&&!f1)page('live');
}
function page(p){if(p==='energy'&&mode!=='F1 25')p='live';currentPage=p;document.querySelectorAll('.page').forEach(e=>e.classList.toggle('hidden',e.id!==p));document.querySelectorAll('.nav').forEach(e=>e.classList.toggle('active',e.dataset.page===p)); if(p==='laps'||p==='analysis')loadLaps(p==='analysis'); if(p==='live'&&status)live(status);if(p==='advisor')fetchAdvisor();if((p==='engineer'||p==='energy')&&engineerData)renderEngineer(engineerData);}
document.querySelectorAll('.nav').forEach(e=>e.onclick=()=>page(e.dataset.page));
document.querySelectorAll('.choice').forEach(e=>e.onclick=()=>{configured=true;chosen=e.dataset.mode;choice();});
$('psip').oninput=()=>{configured=true;};
function choice(){document.querySelectorAll('.choice').forEach(e=>e.classList.toggle('selected',e.dataset.mode===chosen));$('psIpLabel').classList.toggle('hidden',chosen!=='GT7');}
$('connect').onclick=async()=>{try{await api('/api/mode',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:chosen,ip:$('psip').value.trim()})});clearComparison();configured=false;txt('setupStatus','Source updated. Start driving in the game.');page('live');}catch(e){txt('setupStatus',e.message);}};
function canvas(id){const el=$(id),r=el.getBoundingClientRect();if(!r.width||!r.height)return null;const d=Math.min(devicePixelRatio||1,2);el.width=Math.round(r.width*d);el.height=Math.round(r.height*d);const c=el.getContext('2d');c.scale(d,d);return [c,r.width,r.height];}
function chart(id,series,{min=0,max=100,suffix='',axis='Distance %',cursor=null,xValues=null,xLabel=null}={}){
 const cv=canvas(id);if(!cv)return; const [c,w,h]=cv;const l=37,t=12,r=10,b=24;const X=x=>l+x*(w-l-r),Y=y=>t+(max-y)/(max-min||1)*(h-t-b);
 c.font='10px -apple-system, sans-serif'; c.fillStyle=C.muted;c.textAlign='right';c.lineWidth=1;
 for(let j=0;j<=4;j++){let y=min+(max-min)*j/4;c.strokeStyle='#2a3c58';c.beginPath();c.moveTo(l,Y(y));c.lineTo(w-r,Y(y));c.stroke();c.fillText((Math.abs(y)<.0001?0:y).toFixed(max-min<10?1:0)+suffix,l-5,Y(y)+3);}
 c.textAlign='center';for(let j=0;j<=4;j++){const x=X(j/4);c.fillText(xLabel?xLabel(j/4):j*25+'%',x,h-6);}
 for(const s of series){c.strokeStyle=s.color;c.lineWidth=2;c.setLineDash(s.dash?[6,4]:[]);c.beginPath();let started=false;for(let i=0;i<s.data.length;i++){let y=s.data[i];if(!Number.isFinite(y)){started=false;continue;}let x=X(xValues?.[i]??i/Math.max(1,s.data.length-1));if(!started)c.moveTo(x,Y(y));else c.lineTo(x,Y(y));started=true;}c.stroke();}
 c.setLineDash([]);
 if(Number.isFinite(cursor)){c.strokeStyle='#dce8fb';c.lineWidth=1;c.setLineDash([3,3]);c.beginPath();c.moveTo(X(cursor),t);c.lineTo(X(cursor),h-b);c.stroke();c.setLineDash([]);}
}
function drawMap(trace,st){const cv=canvas('map');if(!cv)return;const[c,w,h]=cv;const points=trace.filter(x=>Number.isFinite(x.x)&&Number.isFinite(x.z));if(points.length<3){c.fillStyle=C.muted;c.font='13px sans-serif';c.textAlign='center';c.fillText('Drive to build track trace',w/2,h/2);return;}
 let xs=points.map(x=>x.x),zs=points.map(x=>x.z),minX=Math.min(...xs),maxX=Math.max(...xs),minZ=Math.min(...zs),maxZ=Math.max(...zs),scale=Math.min((w-32)/Math.max(1,maxX-minX),(h-32)/Math.max(1,maxZ-minZ));let X=x=>w/2+(x-(minX+maxX)/2)*scale,Y=z=>h/2+(z-(minZ+maxZ)/2)*scale;c.lineJoin='round';c.lineCap='round';c.beginPath();points.forEach((p,i)=>i?c.lineTo(X(p.x),Y(p.z)):c.moveTo(X(p.x),Y(p.z)));c.strokeStyle='#263957';c.lineWidth=12;c.stroke();c.strokeStyle='#7590b9';c.lineWidth=2;c.stroke();let last=points[points.length-1];c.beginPath();c.arc(X(last.x),Y(last.z),6,0,Math.PI*2);c.fillStyle=C.lime;c.fill();c.strokeStyle='#182b46';c.lineWidth=2;c.stroke();}
let lastAdvisorSession=null;
function live(d){const changed=mode!==d.mode;status=d;mode=d.mode;syncGameUI();
 const session=mode==='F1 25'&&d.connected?d.state.session_type:null;
 if(session!==lastAdvisorSession){lastAdvisorSession=session;const goal=session===18?'Time Trial':[15,16,17].includes(session)?'Race':[5,6,7,8,9,10,11,12,13,14].includes(session)?'Qualifying':null;
 if(goal){$('advisorGoal').value=goal;if(currentPage==='advisor')fetchAdvisor();}}
 if(changed){resetAeroObservations();engineerData=null;clearComparison();rows=[];if(currentPage==='analysis'||currentPage==='laps')loadLaps(currentPage==='analysis');if(currentPage==='advisor')fetchAdvisor();}
 const s=d.state, isDemo=mode==='Demo',ok=d.connected;observeAero(d);
 txt('source',isDemo?'DEMO SESSION · SIMULATED':(s.packet_format===2026?'F1 2026 UDP':mode.toUpperCase())+' · LIVE TELEMETRY');txt('track',s.track);txt('sessionContext',[s.team,s.weather,s.track_temp!=null?'Track '+s.track_temp+'°C':null].filter(Boolean).join('  ·  '));txt('lap',s.lap>0?String(s.lap).padStart(2,'0'):'—');txt('recording',isDemo?'DEMO':d.recording?'● REC':ok?'CONNECTED':'WAITING');txt('connection',isDemo?'Demo mode':ok?'Live connected':'Waiting for game');$('dot').classList.toggle('on',ok);txt('footerStatus',isDemo?'Demo data · No game connected':d.error|| (ok?'Receiving telemetry · Local network':'Waiting for telemetry · Check Setup'));txt('macip',d.ip);
 if(!configured){chosen=mode;choice();if(d.gt_ip)$('psip').value=d.gt_ip;}
 const active=ok;
 txt('speed',active?num(s.speed):'—');txt('gear',active?s.gear===-1?'R':s.gear===0?'N':s.gear:'—');txt('rpm',active?num(s.rpm):'—');txt('throttleVal',active?num(s.throttle*100)+'%':'—');txt('brakeVal',active?num(s.brake*100)+'%':'—');$('throttle').style.width=active?Math.max(0,Math.min(100,s.throttle*100))+'%':'0';$('brake').style.width=active?Math.max(0,Math.min(100,s.brake*100))+'%':'0';const rev=active?s.rpm/(mode==='F1 25'||isDemo?12000:9000)*20:0;[...$('rev').children].forEach((e,i)=>{e.className=i<rev?(i>=17?'hot':'lit'):'';});txt('drs',s.regulations_2026?(d.fresh.aero<2?(s.active_aero?'AERO STRAIGHT':'AERO CORNER'):'AERO —'):active&&s.drs!=null?s.drs?'DRS OPEN':'DRS OFF':'DRS —');$('drs').classList.toggle('on',active&&!!s.drs);txt('lapTime',active?fmt(s.lap_time):'—');txt('lastTime',active?fmt(s.last_lap):'—');txt('pos',active&&s.position>0?'P'+s.position:'—');txt('fuel',active&&s.fuel!=null?num(s.fuel,1)+(mode==='F1 25'?' kg':mode==='GT7'?' L':' L'):'—');const tyres=s.tyres||[];const order=mode==='F1 25'?[2,3,0,1]:[0,1,2,3];['tfl','tfr','trl','trr'].forEach((id,i)=>txt(id,active&&tyres[order[i]]!=null?num(tyres[order[i]])+'°':'—'));txt('distance',active?num(s.distance,0)+' m':'—');
 if(currentPage==='live'){drawMap(d.trace||[],s);renderLiveTraces(d);}else if(currentPage==='energy'){renderControlCues(d,engineerData?.energy);renderAeroMap(d);}
}
async function poll(){try{live(await api('/api/status'));}catch(e){txt('connection','Server offline');$('dot').classList.remove('on');txt('footerStatus','Reconnect to the Mac local server');}finally{setTimeout(poll,220);}}
function lapName(r){return 'Lap '+r.lap+' · '+fmt(r.time)+' · '+r.track+(r.valid?'':' · Invalid');}
function option(r,tag=''){let o=document.createElement('option');o.value=r.id;o.textContent=lapName(r)+(tag?' · '+tag:'');return o;}
function sameLapGroup(a,b){return a&&b&&a.group===b.group&&a.game===b.game&&a.track===b.track&&a.car===b.car&&a.id!==b.id;}
function compatibleBenchmark(a,b){
 if(!sameLapGroup(a,b)||!b.valid||b.race?.pit_or_caution||b.setup_changed)return false;
 if(a.game==='F1 25'){
  for(const key of ['packet_format','formula','weather'])if(a[key]!=null&&b[key]!=null&&a[key]!==b[key])return false;
  if(a.race?.compound!=null&&b.race?.compound!=null&&a.race.compound!==b.race.compound)return false;
 }
 return true;
}
function benchmarkCandidates(a){return rows.filter(r=>sameLapGroup(a,r)).sort((x,y)=>Number(compatibleBenchmark(a,y))-Number(compatibleBenchmark(a,x))||Number(y.valid)-Number(x.valid)||x.time-y.time);}
function clearComparison(message=''){
 compareToken++;comparison=null;benchmarkPair=null;$('analysisResults').classList.add('hidden');txt('analysisError',message);txt('analysisSetupAdvice','Compare two laps for sector-specific setup checks. Use the starting points below if you recognize a handling symptom.');
}
function fillReference(preferred){
 const a=rows.find(r=>r.id===$('selected').value),choices=benchmarkCandidates(a);
 const best=choices.find(r=>compatibleBenchmark(a,r));
 $('reference').replaceChildren(...choices.map(r=>option(r,r===best?'Fastest eligible':!compatibleBenchmark(a,r)?'Review conditions':'')));
 if(choices.some(r=>r.id===preferred))$('reference').value=preferred;
 else if(best)$('reference').value=best.id;
 else $('reference').selectedIndex=-1;
 $('bestBenchmark').disabled=!best;$('compare').disabled=!choices.length;
}
$('selected').onchange=()=>{fillReference();runCompare();};
$('reference').onchange=runCompare;
$('bestBenchmark').onclick=()=>{const a=rows.find(r=>r.id===$('selected').value),best=benchmarkCandidates(a).find(r=>compatibleBenchmark(a,r));if(best){$('reference').value=best.id;runCompare();}};
async function loadLaps(auto=false){
 const token=++loadToken,source=mode;
 try{const prev=$('selected').value,ref=$('reference').value;
 const incoming=await api('/api/laps');
 if(token!==loadToken||source!==mode)return;
 rows=incoming.filter(r=>r.game===source);
 txt('lapCount',rows.length+' LAPS · '+source);
 const tbody=$('lapRows');tbody.replaceChildren();
 for(const r of rows){let tr=document.createElement('tr');for(const label of ['#'+r.lap,r.game+' / '+r.track,fmt(r.time),source==='GT7'?'Recorded (unverified)':r.valid?'Recorded':'Invalid']){let td=document.createElement('td');td.textContent=label;tr.append(td);}let td=document.createElement('td'),a=document.createElement('a');a.href='/api/csv?id='+encodeURIComponent(r.id);a.textContent='CSV ↓';td.append(a);tr.append(td);tbody.append(tr);}
 if(!rows.length){let tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=5;td.textContent='No completed '+source+' laps yet. Finish two full laps.';tr.append(td);tbody.append(tr);}
 $('selected').replaceChildren(...rows.map(r=>option(r)));
 if(rows.some(r=>r.id===prev))$('selected').value=prev;else if(source==='Demo'&&rows.length)$('selected').value=rows[rows.length-1].id;
 fillReference(ref);if(auto)runCompare();
 }catch(e){if(token===loadToken)clearComparison(e.message);}
}
$('refresh').onclick=()=>loadLaps();
async function runCompare(){
 const a=rows.find(r=>r.id===$('selected').value),b=rows.find(r=>r.id===$('reference').value);
 if(!sameLapGroup(a,b)){clearComparison('Choose two completed laps from the same session and car. If no eligible benchmark exists, select a lap manually to review it.');return;}
 clearComparison('Comparing laps…');const token=compareToken,source=mode;
 try{const d=await api('/api/compare?a='+encodeURIComponent(a.id)+'&b='+encodeURIComponent(b.id));if(token!==compareToken||source!==mode)return;benchmarkPair=[a,b];comparison=d;renderAnalysis(d);}catch(e){if(token===compareToken)clearComparison(e.message);}
}
$('compare').onclick=runCompare;
const sign=(n,unit='',digits=1)=>Number.isFinite(n)?(n>0?'+':'')+n.toFixed(digits)+unit:'—';
function addMetricRow(root,values){
 const row=document.createElement('tr');values.forEach((v,i)=>{const td=document.createElement('td');td.textContent=v;if(i===1)td.className='a';if(i===2)td.className='b';row.append(td);});root.append(row);return row;
}
function mean(values){return values.reduce((a,b)=>a+b,0)/values.length;}
function pedalStats(points){
 // The API uses equal-distance samples; trapezoidal endpoints avoid over-weighting boundaries.
 const avg=fn=>{const v=points.map(fn);return (v.reduce((a,b)=>a+b,0)-(v[0]+v[v.length-1])/2)/(v.length-1);};
 return [avg(x=>x.throttle)*100,avg(x=>x.brake)*100,avg(x=>x.throttle>=.95?1:0)*100,avg(x=>x.brake>=.05?1:0)*100];
}
function renderBenchmark(d){
 const [a,b]=benchmarkPair;
 const best=benchmarkCandidates(a).find(r=>compatibleBenchmark(a,r));
 txt('benchmarkKind',b===best?(mode==='GT7'?'FASTEST RECORDED OTHER LAP':'FASTEST ELIGIBLE OTHER LAP'):'MANUAL BENCHMARK');
 txt('selectedTime',fmt(a.time));txt('benchTime',fmt(b.time));txt('selectedDetail',lapName(a));txt('benchDetail',lapName(b));
 const metrics=$('pedalMetrics');metrics.replaceChildren();
 const sa=pedalStats(d.a),sb=pedalStats(d.b);
 ['Average throttle','Average brake','Full throttle (≥95%) · distance share','Braking (≥5%) · distance share'].forEach((label,i)=>addMetricRow(metrics,[label,num(sa[i],1)+'%',num(sb[i],1)+'%',sign(sa[i]-sb[i],' pp')]));
 const segments=$('segmentMetrics');segments.replaceChildren();
 d.segments.forEach((seg,i)=>{
  const start=Math.round(i*(d.a.length-1)/d.segments.length),end=Math.round((i+1)*(d.a.length-1)/d.segments.length);
  const aa=pedalStats(d.a.slice(start,end+1)),bb=pedalStats(d.b.slice(start,end+1));
  const row=addMetricRow(segments,[seg.start+'–'+seg.end+'%',sign(seg.loss,'s',3),num(aa[0],1)+'% / '+num(bb[0],1)+'% ('+sign(aa[0]-bb[0],' pp')+')',num(aa[1],1)+'% / '+num(bb[1],1)+'% ('+sign(aa[1]-bb[1],' pp')+')']);
  row.children[1].className=seg.loss>0?'segment-loss':seg.loss<0?'segment-gain':'';
  row.children[2].className='';row.children[3].className='';
  const td=document.createElement('td'),btn=document.createElement('button');btn.textContent='Inspect';btn.className='outline inspect-btn';btn.onclick=()=>{$('distanceCursor').value=(seg.start+seg.end)/2;renderTracePlots(d);$('distanceCursor').scrollIntoView({block:'center',behavior:'smooth'});};td.append(btn);row.append(td);
 });
}
function renderTracePlots(d){
 const cursor=Number($('distanceCursor').value)/100,i=Math.round(cursor*(d.a.length-1)),a=d.a[i],b=d.b[i];
 txt('cursorDistance',(cursor*100).toFixed(1)+'% of lap');
 const metrics=$('cursorMetrics');metrics.replaceChildren();
 for(const [label,key,scale,unit,diffUnit,digits] of [['Speed','speed',1,' km/h',' km/h',1],['Throttle','throttle',100,'%',' pp',1],['Brake','brake',100,'%',' pp',1],['Elapsed time','lap_time',1,'s','s',3]])addMetricRow(metrics,[label,num(a[key]*scale,digits)+unit,num(b[key]*scale,digits)+unit,sign((a[key]-b[key])*scale,diffUnit,digits)]);
 const series=k=>[{data:d.a.map(x=>x[k]*(k==='speed'?1:100)),color:C.blue},{data:d.b.map(x=>x[k]*(k==='speed'?1:100)),color:C.lime,dash:true}];
 chart('speedChart',series('speed'),{max:Math.max(100,Math.ceil(Math.max(...d.a.map(x=>x.speed),...d.b.map(x=>x.speed))/50)*50),cursor});
 chart('throttleChart',series('throttle'),{cursor});chart('brakeChart',series('brake'),{cursor});
 const ds=d.a.map((x,i)=>x.lap_time-d.b[i].lap_time);chart('deltaChart',[{data:ds,color:C.blue}],{min:Math.min(-.1,...ds),max:Math.max(.1,...ds),cursor});
}
$('distanceCursor').oninput=()=>{if(comparison)renderTracePlots(comparison);};
for(const id of ['speedChart','throttleChart','brakeChart','deltaChart']){
 $(id).addEventListener('pointerdown',e=>{if(!comparison)return;const r=$(id).getBoundingClientRect(),x=Math.min(1,Math.max(0,(e.clientX-r.left-37)/(r.width-47)));$('distanceCursor').value=Math.round(x*200)/2;renderTracePlots(comparison);});
}
function renderAnalysis(d){if(!benchmarkPair)return;$('analysisResults').classList.remove('hidden');renderSetupDiff(d);
 const [selected,reference]=benchmarkPair;
 const warnings=[];
 if(!d.valid)warnings.push('An invalid lap is included.');
 if(!compatibleBenchmark(selected,reference)||selected.race?.pit_or_caution||selected.setup_changed)warnings.push('Conditions differ or the lap is not clean; use this comparison with caution.');
 if(mode==='GT7')warnings.push('GT7 lap validity is not verified by telemetry.');
 txt('analysisError',warnings.join(' '));txt('delta',(d.delta>=0?'+':'')+d.delta.toFixed(3)+'s');$('delta').style.color=d.delta>0?C.red:C.lime;txt('deltaNote',d.delta>0?'Slower than the benchmark':'As fast as or faster than the benchmark');let sorted=[...d.segments].sort((a,b)=>b.loss-a.loss);let top=sorted[0];txt('opportunity',top.loss>0?top.start+'–'+top.end+'%':'No net segment loss');txt('opportunityNote',top.loss>0?'Estimated '+top.loss.toFixed(3)+'s lost here':'Review individual differences below');
 renderBenchmark(d);renderTracePlots(d);renderAnalysisSetup(d,selected,reference);
 const coach=$('coaching');coach.replaceChildren();let observations=sorted.filter(x=>x.loss>.015).slice(0,3);if(!observations.length){coach.textContent='No clear positive time loss; compare further laps under matching conditions.';}for(const s of observations){const p=document.createElement('p'),b=document.createElement('strong');b.textContent=s.start+'–'+s.end+'% · +'+s.loss.toFixed(3)+'s';p.append(b,document.createElement('br'));let words='';if(s.speed<-2)words+='Average speed is '+Math.abs(s.speed).toFixed(1)+' km/h lower. ';if(s.brake>4)words+='More average braking; review brake release against the reference. ';if(s.throttle<-4)words+='Lower average throttle; inspect corner exit and traction. ';if(!words)words='Inspect the speed and pedal traces here for timing differences. ';p.append(words+'Test one change at a time.');coach.append(p);}
 let loss=$('losses');loss.replaceChildren();let max=Math.max(.01,...d.segments.map(x=>Math.abs(x.loss)));for(const s of d.segments){let row=document.createElement('div');row.className='lossrow';let a=document.createElement('span');a.textContent=s.start+'–'+s.end+'%';let bar=document.createElement('div');bar.className='lossbar';let i=document.createElement('i');i.style.width=Math.abs(s.loss)/max*100+'%';i.style.background=s.loss>0?C.red:C.lime;bar.append(i);let b=document.createElement('span');b.textContent=(s.loss>=0?'+':'')+s.loss.toFixed(3)+'s';row.append(a,bar,b);loss.append(row);}}
// These are hypotheses triggered by driver-reported symptoms, not diagnosed from pedals alone.
let setupGuideMode=null;
function renderSetupGuides(){
 if(setupGuideMode===mode)return;setupGuideMode=mode;
 const f1=mode==='F1 25'||mode==='Demo';
 const guide=[
 ['Understeer','Car pushes wide',f1?'Front wing +1 (fast corners); alternatively softer front anti-roll bar.':'Try more front grip or a softer front anti-roll bar, if adjustable.','Look for better mid-corner speed without making the rear unstable.'],
 ['Oversteer','Rear steps out',f1?'Rear wing +1–2 (fast corners); alternatively softer rear anti-roll bar.':'Try more rear grip or a softer rear anti-roll bar, if adjustable.','Check both entry rotation and exit stability.'],
 ['Wheelspin','Rear loses traction on exit',f1?'On-throttle differential −5 percentage points.':'Try slightly less acceleration differential locking, if adjustable.','Compare throttle application and exit speed.'],
 ['Front lockup','Front tyres lock under braking',f1?'Front brake bias −1 percentage point.':'Move brake balance one small step rearward, if adjustable.','Check for rear locking; retain the safer stable baseline.'],
 ['Kerbs','Car bounces or bottoms out',f1?'Front suspension −1 step; if bottoming, consider ride height.':'Try slightly softer suspension or more ride height, if adjustable.','Compare the same kerb at a similar speed.'],
 ['None','Losing speed on straights',f1?'Test a small wing reduction only if corner stability permits.':'Check gearing and aero; adjust one setting if available.','Compare straight-line speed and corner losses; check limiter and throttle first.']
 ];
 for(const id of ['analysisSetupGuide','advisorSetupGuide']){
  const root=$(id);root.replaceChildren();
  for(const [issue,title,target,reason] of guide){
   const card=document.createElement('div');card.className='setup-guide-item';
   const h=document.createElement('strong');h.textContent=title;
   const b=document.createElement('b');b.textContent=target;
   const p=document.createElement('p');p.textContent=reason;
   const btn=document.createElement('button');btn.className='outline';btn.textContent='Explore adjustment →';btn.onclick=()=>{$('advisorIssue').value=issue;page('advisor');};
   card.append(h,b,p,btn);root.append(card);
  }
 }
}
$('analysisToSetup').onclick=()=>page('advisor');
function renderAnalysisSetup(d,a,b){
 if(!d.valid||!compatibleBenchmark(a,b)||a.race?.pit_or_caution||d.setup_changed){txt('analysisSetupAdvice','Lap conditions or validity differ. Do not infer a setup change from this comparison; use the basic guide and repeat comparable laps.');return;}
 const top=[...d.segments].sort((a,b)=>b.loss-a.loss)[0];
 if(!top||top.loss<.08){txt('analysisSetupAdvice','No clear loss segment. Keep the baseline and repeat comparable laps before changing the car.');return;}
 const notes=[top.start+'–'+top.end+'% of lap: '+sign(top.loss,'s',3)+' vs benchmark.'];
 if(top.throttle<-4)notes.push('Lower average throttle: inspect corner exit. If you felt wheelspin, try the traction adjustment below; if the car pushed wide, review front grip.');
 if(top.brake>4)notes.push('More braking: check braking and release timing first. Only test brake bias if you experienced lockups.');
 if(top.speed<-2&&top.throttle>=-4)notes.push('Lower average speed: check whether the loss is on a straight or in a corner before testing aero or gearing.');
 if(notes.length===1)notes.push('Inspect speed and pedal traces, then choose a handling symptom if you felt one.');
 notes.push('The traces cannot identify the handling cause on their own.'+(mode==='GT7'?' GT7 lap validity and tuning values are not verified.':''));
 txt('analysisSetupAdvice',notes.join(' '));
}
const setupGroups=[
 ['Aerodynamics',[['front_wing','Front wing'],['rear_wing','Rear wing']]],
 ['Transmission',[['on_diff','On-throttle diff','%'],['off_diff','Off-throttle diff','%'],['engine_braking','Engine braking','%']]],
 ['Suspension geometry',[['front_camber','Front camber','°',2],['rear_camber','Rear camber','°',2],['front_toe','Front toe','°',2],['rear_toe','Rear toe','°',2]]],
 ['Suspension',[['front_suspension','Front suspension'],['rear_suspension','Rear suspension'],['front_arb','Front anti-roll bar'],['rear_arb','Rear anti-roll bar'],['front_height','Front ride height'],['rear_height','Rear ride height']]],
 ['Brakes',[['brake_pressure','Brake pressure','%'],['brake_bias','Front brake bias','%']]],
 ['Tyres',[['pressure_fl','FL pressure',' PSI',1],['pressure_fr','FR pressure',' PSI',1],['pressure_rl','RL pressure',' PSI',1],['pressure_rr','RR pressure',' PSI',1]]],
 ['Fuel & ballast',[['fuel_load','Fuel load',' kg',1],['ballast','Ballast']]]
];
const allSetup=setupGroups.flatMap(g=>g[1]);
function setupValue(value,suffix='',digits=0){return Number.isFinite(value)?value.toFixed(digits)+suffix:'—';}
function renderSetup(setup){const root=$('currentSetup');root.replaceChildren();if(!setup){root.textContent=mode==='GT7'?'GT7 does not expose its tuning sheet through this telemetry packet.':'Waiting for the F1 car setup packet. Enter a racing session.';return;}
 for(const [title,fields] of setupGroups){const group=document.createElement('div');group.className='setup-section';const h=document.createElement('h3');h.textContent=title;group.append(h);const pairs=document.createElement('div');pairs.className='setup-pairs';for(const [key,label,suffix,digits] of fields){const pair=document.createElement('div');pair.className='setup-value';let span=document.createElement('span'),b=document.createElement('b');span.textContent=label;b.textContent=setupValue(setup[key],suffix,digits);pair.append(span,b);pairs.append(pair);}group.append(pairs);root.append(group);}}
function renderCommunity(d,setup){
 const root=$('communityRows'), sources=$('communitySources');root.replaceChildren();sources.replaceChildren();
 if(!d||!d.available){txt('communitySummary',d?.reason||'Community reference unavailable.');return;}
 txt('communitySummary',d.track+' · Dry '+d.session+' · '+d.count+' distinct submissions ('+d.wheel_count+' wheel) · '+d.retrieved+(d.proxy?' · Time Trial proxy for qualifying.':'.')+' Per-setting median, not a tested combined setup. Ranges show observed values, not targets.');
 const table=document.createElement('table');table.className='community-table';
 const add=(parent,tag,values)=>{const tr=document.createElement('tr');for(const v of values){const cell=document.createElement(tag);cell.textContent=v;tr.append(cell);}parent.append(tr);};
 const head=document.createElement('thead');add(head,'th',['Setting','Current','Baseline','Observed range']);table.append(head);
 const body=document.createElement('tbody');
 for(const [label,fields] of setupGroups){for(const [key,name,suffix,digits] of fields){if(!Number.isFinite(d.values[key]))continue;const range=d.ranges[key];add(body,'td',[name,setupValue(setup?.[key],suffix,digits),setupValue(d.values[key],suffix,digits),range?range.map(v=>setupValue(v,suffix,digits)).join(' – '):'—']);}}
 table.append(body);root.append(table);
 const caption=document.createElement('span');caption.textContent='Source setups: ';sources.append(caption);
 for(const [i,url] of (d.sources||[]).entries()){if(!url.startsWith('https://www.f1laps.com/f1-26/setups/'))continue;const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=' #'+(i+1)+' ';sources.append(a);}
}
let advisorBusy=false,advisorQueued=false,lastAdvisor=0;
async function fetchAdvisor(){if(advisorBusy){advisorQueued=true;return;}advisorBusy=true;txt('advisorError','');try{const q=new URLSearchParams({goal:$('advisorGoal').value,issue:$('advisorIssue').value,track:$('gtTrack').value.trim()});const d=await api('/api/advisor?'+q);txt('advisorSource',mode==='Demo'?'DEMO · SILVERSTONE':status&&status.connected?'GAME CONNECTED':'WAITING FOR GAME');txt('advisorTeam',d.team);txt('advisorTrack',d.track);txt('advisorWeather',d.weather);txt('advisorTemp',d.track_temp!=null?'Track '+d.track_temp+'°C · Air '+d.air_temp+'°C':'');txt('advisorProfile',d.profile);txt('advisorFeature',d.feature);txt('advisorGoalText',d.goal.toUpperCase());txt('advisorNote',d.note);txt('advisorError','');$('gtTrackLabel').classList.toggle('hidden',mode!=='GT7');
 const root=$('recommendations');root.replaceChildren();for(const r of d.recommendations||[]){let item=document.createElement('div');item.className='recommendation';let h=document.createElement('h3');h.textContent=r.name;let line=document.createElement('div');line.className='change';if(r.current!=null){let current=document.createElement('span'),arrow=document.createElement('span');current.className='current';current.textContent=r.current;arrow.className='arrow';arrow.textContent='→';line.append(current,arrow);}let target=document.createElement('span');target.className='target';target.textContent=r.target;line.append(target);let p=document.createElement('p');p.textContent=r.reason;item.append(h,line,p);root.append(item);}renderSetup(d.setup);renderCommunity(d.community,d.setup);renderAdaptive(d);
 }catch(e){txt('advisorError','Setup advisor could not refresh: '+e.message+'. Retrying automatically.');}finally{advisorBusy=false;lastAdvisor=Date.now();if(advisorQueued){advisorQueued=false;if(currentPage==='advisor')fetchAdvisor();}}}
$('advise').onclick=fetchAdvisor;$('advisorGoal').onchange=fetchAdvisor;$('advisorIssue').onchange=fetchAdvisor;$('gtTrack').onchange=fetchAdvisor;
setInterval(()=>{if(currentPage==='advisor'&&Date.now()-lastAdvisor>2000)fetchAdvisor();},2200);
function renderSetupDiff(d){const root=$('setupDiff');root.replaceChildren();if(!d.setup_a||!d.setup_b){root.textContent='No complete setup snapshots for these laps. Record new F1 laps to compare car settings.';return;}if(d.setup_changed){let p=document.createElement('p');p.textContent='At least one setup changed during the lap. Results are not a controlled A/B test.';root.append(p);}let changed=0;for(const [key,label,suffix,digits] of allSetup){if(!Number.isFinite(d.setup_a[key])||!Number.isFinite(d.setup_b[key])||Math.abs(d.setup_a[key]-d.setup_b[key])<.001)continue;let row=document.createElement('div');row.className='diff-row';for(const v of [label,setupValue(d.setup_a[key],suffix,digits),setupValue(d.setup_b[key],suffix,digits)]){const b=document.createElement('b');b.textContent=v;row.append(b);}root.append(row);changed++;}if(!changed){let p=document.createElement('p');p.textContent='No recorded setup differences.';root.append(p);}}
window.addEventListener('resize' ,()=>{if(currentPage==='analysis'&&comparison)renderAnalysis(comparison);else if(status&&currentPage==='live')live(status);});
// Race engineer: display is independent of the live telemetry poll; voice is opt-in.
let engineerData=null, radioOn=false, radioGroup='', spoken=new Set(), seen=new Set(), radioHistory=[], lastSpoken=0;
function engNum(v,d=1,suffix=''){return Number.isFinite(v)?v.toFixed(d)+suffix:'—';}
function engDelta(v){return Number.isFinite(v)?(v>=0?'+':'')+v.toFixed(2)+'s':'—';}
function engGap(v){return Number.isFinite(v)&&v>0?v.toFixed(2)+'s':'—';}
function radioSet(on){
 if(!('speechSynthesis' in window)||!('SpeechSynthesisUtterance' in window)){radioOn=false;txt('voiceNote','Speech synthesis unavailable. Text messages work normally.');}
 else{radioOn=on;if(!on)window.speechSynthesis.cancel();}
 txt('radioToggle',radioOn?'Mute voice radio':'Enable voice radio');txt('radioLive',radioOn?'Radio on':'Radio off');txt('radioState',radioOn?'VOICE ON':'VOICE OFF');
}
function speak(message){
 if(!radioOn||!message)return;
 const u=new SpeechSynthesisUtterance(message);u.lang='en-GB';u.rate=1.02;
 const voices=window.speechSynthesis.getVoices();const v=voices.find(x=>x.lang==='en-GB'&&x.localService)||voices.find(x=>x.lang==='en-GB');if(v)u.voice=v;
 u.onerror=()=>{txt('voiceNote','Voice playback unavailable or interrupted. Text messages remain active.');};
 window.speechSynthesis.speak(u);lastSpoken=Date.now();
}
function toggleRadio(){radioSet(!radioOn);if(radioOn){speak('Apex race engineer. Radio check.');txt('voiceNote','Voice enabled. Alerts are short and spaced apart.');}}
$('radioToggle').onclick=toggleRadio;$('radioLive').onclick=toggleRadio;
$('radioTest').onclick=()=>{if(!radioOn)radioSet(true);if(radioOn){window.speechSynthesis.cancel();speak('Radio check. Apex race engineer ready.');}};
$('openEngineer').onclick=()=>page('engineer');$('openEnergy').onclick=()=>page('energy');$('engAnalysis').onclick=()=>page('analysis');
function renderAdaptive(d){
 const root=$('adaptiveEvidence');if(!root)return;root.replaceChildren();
 let h=document.createElement('div');h.className='adaptive-title';h.textContent='Learned from your laps';root.append(h);
 for(const r of d.observed_trials||[]){let box=document.createElement('div');box.className='recommendation';let title=document.createElement('h3');title.textContent=r.name;let val=document.createElement('div');val.className='change';let a=document.createElement('span');a.className='current';a.textContent=r.current;let arrow=document.createElement('span');arrow.className='arrow';arrow.textContent='→';let target=document.createElement('span');target.className='target';target.textContent=r.target;val.append(a,arrow,target);let p=document.createElement('p');p.textContent=r.reason;box.append(title,val,p);root.append(box);}
 const p=document.createElement('p');p.className='hint';p.textContent=d.driving_evidence?d.driving_evidence.title+' · '+d.driving_evidence.detail:(d.observed_trials||[]).length?'Retest each setting individually.':'No controlled comparison yet. Try one change at a time and record at least two laps on each setup.';root.append(p);
}
function renderEngineer(d){
 if(!d||d.mode!==mode)return;
 engineerData=d;
 if(currentPage==='energy'&&mode==='F1 25'&&d.mode==='F1 25'){renderEnergy(d.energy,d.mode,d.packet_format);renderControlCues(status,d.energy);renderAeroMap(status);}
 if(radioGroup!==d.group||radioHistory.length&&radioHistory[0].lap>d.lap){radioGroup=d.group;spoken.clear();seen.clear();radioHistory=[];}
 const active=d.active,notes=active?d.notes||[]:[];
 txt('engContext',d.connected?(d.mode==='Demo'?'Demo race · Simulated data':d.mode+' · '+(active?'Live telemetry':'Waiting for active lap')):'Waiting for game');
 txt('engLap',d.lap>0?'LAP '+d.lap+(d.total?' / '+d.total:''):'—');txt('engRemaining',Number.isFinite(d.remaining)?Math.ceil(d.remaining)+' laps incl. current':'Race distance unavailable');txt('engPos',Number.isFinite(d.position)&&d.position>0?'P'+d.position:'—');
 txt('engAhead',engGap(d.gap_ahead));txt('engBehind',engGap(d.gap_behind));txt('engLeader',engGap(d.gap_leader));
 const flag={1:'SAFETY CAR',2:'VSC',3:'FORMATION'}[d.safety_car];txt('engFlag',flag||(!active?'WAITING':d.safety_car===0?'NO SC':'STATUS UNKNOWN'));$('engFlag').classList.toggle('on',!!flag);
 txt('engMargin',Number.isFinite(d.fuel_margin)?(d.fuel_margin>=0?'+':'')+d.fuel_margin.toFixed(1):'—');$('engMargin').style.color=Number.isFinite(d.fuel_margin)&&d.fuel_margin<0?'#ff5e64':'#ff923c';
 txt('engFuel',engNum(d.fuel,1,d.mode==='F1 25'?' kg':' L'));txt('engRange',engNum(d.fuel_laps,1,' laps'));

 txt('engWearRate',Number.isFinite(d.wear_rate)?'Recent wear +'+d.wear_rate.toFixed(1)+' pp / lap':'Wear trend not yet available');
 const compound={16:'SOFT',17:'MEDIUM',18:'HARD',7:'INTER',8:'WET'}[d.compound]||(d.compound!=null?'CODE '+d.compound:'NOT EXPOSED');
 txt('engCompound',compound);txt('engAge',engNum(d.tyre_age,0,' laps'));txt('engStops',engNum(d.pit_stops,0));
 txt('engPit',d.pit_ideal>0&&d.pit_latest>=d.pit_ideal?'L'+d.pit_ideal+'–'+d.pit_latest:'—');txt('engRejoin',d.pit_rejoin>0?'P'+d.pit_rejoin:'—');
 const tyres=$('engTyres');tyres.replaceChildren();[['FL',2],['FR',3],['RL',0],['RR',1]].forEach(([label,i])=>{let div=document.createElement('div'),sp=document.createElement('span'),b=document.createElement('b');let v=d.wear?d.wear[i]:null;div.className='eng-tyre'+(v>=65?' hot':'');sp.textContent=label+' wear';b.textContent=engNum(v,0,'%');div.append(sp,b);tyres.append(div);});
 txt('engDelta',engDelta(d.live_delta));$('engDelta').style.color=Number.isFinite(d.live_delta)&&d.live_delta>0?'#ff5e64':'#ff923c';txt('engBest',d.best?'Best comparable lap · '+d.best:'Awaiting comparable lap');
 let summary=d.summary;txt('engSummary',summary?'L'+summary.lap+' · '+fmt(summary.time)+(Number.isFinite(summary.delta)?' · '+engDelta(summary.delta):'')+'. '+summary.tip:'Complete two clean comparable laps in this session.');txt('engTrend',d.setup_trend?d.setup_trend.title+'. '+d.setup_trend.detail:'Setup learning: record matching laps with one change at a time.');
 const msg=notes[0];txt('liveRadioTitle',msg?msg.title:active?'No active alerts':'Waiting for active telemetry');txt('liveRadioText',msg?msg.detail:active?'Continue driving; new information will appear automatically.':'Open Engineer for race information.');
 const box=$('engMessages');box.replaceChildren();
 for(const n of notes){let div=document.createElement('div');div.className='eng-message priority-'+n.priority;let cat=document.createElement('div'),h=document.createElement('b'),p=document.createElement('p');cat.className='category';cat.textContent=n.category;h.textContent=n.title;p.textContent=n.detail;div.append(cat,h,p);box.append(div);if(!seen.has(n.id)){seen.add(n.id);radioHistory.unshift({lap:d.lap,title:n.title,id:n.id});}}
 if(!notes.length){let p=document.createElement('p');p.className='hint';p.textContent=active?'No active alerts.':'No active race telemetry.';box.append(p);}
 radioHistory=radioHistory.slice(0,30);const log=$('engLog');log.replaceChildren();for(const n of radioHistory.slice(0,8)){let r=document.createElement('div');r.className='eng-log-row';let sp=document.createElement('span'),b=document.createElement('b');sp.textContent='LAP '+n.lap;b.textContent=n.title;r.append(sp,b);log.append(r);}
 if(radioOn&&active&&Date.now()-lastSpoken>14000&&!window.speechSynthesis.speaking&&!document.hidden){let n=notes.find(n=>n.radio&&!spoken.has(n.id)&&($('voiceMode').value==='all'||!['Driving coach','Lap coach','Energy coach'].includes(n.category)));if(n){spoken.add(n.id);speak(n.radio);}}
 if(!active&&radioOn&&'speechSynthesis' in window&&window.speechSynthesis.speaking)window.speechSynthesis.cancel();
}
// Live traces share an actual elapsed-lap-time axis, not a normalized sample index.
function renderLiveTraces(d){
 const s=d.state||{},trace=(d.trace||[]).filter(x=>Number.isFinite(x.lap_time)&&x.lap_time>=0);
 const end=Math.max(1,trace.at(-1)?.lap_time||0),xValues=trace.map(x=>Math.max(0,Math.min(1,x.lap_time/end)));
 const xLabel=f=>num(end*f,end<10?1:0)+'s';
 const pct=x=>Number.isFinite(x)?Math.min(100,Math.max(0,x*100)):null;
 const valid=d.connected&&(d.mode==='Demo'||(d.fresh?.telemetry??999)<2);
 txt('liveThrottleNow',valid&&Number.isFinite(s.throttle)?num(pct(s.throttle))+'%':'—');
 txt('liveBrakeNow',valid&&Number.isFinite(s.brake)?num(pct(s.brake))+'%':'—');
 txt('liveTraceStatus',d.connected?'KM/H · LAP TIME':'LAST RECEIVED TRACE');
 txt('pedalTraceNote',trace.length<2?'Start driving to build the current lap trace.':valid?'Current lap · elapsed time from start/first recorded samples.':'Last received trace · waiting for fresh telemetry.');
 chart('historyChart',[{data:trace.map(x=>x.speed),color:C.blue}],{min:0,max:Math.max(350,Math.ceil(Math.max(0,...trace.map(x=>Number.isFinite(x.speed)?x.speed:0))/50)*50),xValues,xLabel});
 chart('pedalHistoryChart',[{data:trace.map(x=>pct(x.throttle)),color:'#58d8ae'},{data:trace.map(x=>pct(x.brake)),color:C.red}],{min:0,max:100,xValues,xLabel});
}
// Observed AA availability is in browser memory; it is not inferred from ERS or saved to disk.
let aeroObservation={key:'',lap:0,group:null,zones:new Set()};
function resetAeroObservations(){aeroObservation={key:'',lap:0,group:null,zones:new Set()};}
function aeroReady(d){const s=d?.state;return !!(d?.mode==='F1 25'&&d.connected&&s?.packet_format===2026&&s.regulations_2026&&(d.fresh?.aero??999)<2);}
function driveReady(d){const s=d?.state||{};return !!(d?.connected&&(d.fresh?.lap??999)<2&&(d.fresh?.telemetry??999)<2&&!s.paused&&!s.wrong_way&&s.active!==false&&s.lap>0&&![1,2].includes(s.pit_status)&&![1,2,3].includes(s.safety_car)&&s.fia_flag!==3&&![3,4,5,6,7].includes(s.result_status));}
function observeAero(d){
 if(d.mode!=='F1 25')return;
 const s=d.state||{},key=[s.track_id,s.track,s.car,s.track_length,s.packet_format,s.session_type].join('|');
 const group=engineerData?.mode===d.mode?engineerData.group:null;
 if(key!==aeroObservation.key||(group&&aeroObservation.group&&group!==aeroObservation.group)||(s.lap>0&&s.lap<aeroObservation.lap))resetAeroObservations();
 aeroObservation.key=key;aeroObservation.lap=s.lap||0;if(group)aeroObservation.group=group;
 if(aeroReady(d)&&driveReady(d)&&(s.aero_available||s.active_aero)&&Number.isFinite(s.track_length)&&s.track_length>0&&s.distance>=0&&s.distance<=s.track_length)aeroObservation.zones.add(Math.min(19,Math.floor(20*s.distance/s.track_length)));
}
function renderAeroMap(d){
 if(!d||d.mode!=='F1 25'||d.state?.packet_format!==2026)return;
 const s=d.state,root=$('aeroStrip');root.replaceChildren();
 const known=Number.isFinite(s.track_length)&&s.track_length>0;
 const current=known&&d.connected&&(d.fresh?.lap??999)<2&&s.distance>=0&&s.distance<=s.track_length?Math.min(19,Math.floor(20*s.distance/s.track_length)):-1;
 for(let i=0;i<20;i++){const el=document.createElement('div'),seen=aeroObservation.zones.has(i);el.className='energy-zone'+(seen?' aero-observed':'')+(i===current?' now':'');el.textContent=String(i+1);el.title=(known?Math.round(i*s.track_length/20)+'–'+Math.round((i+1)*s.track_length/20)+' m · ':'')+(seen?'AA available or active observed':'Not yet observed');root.append(el);}
 txt('aeroMapNote',aeroObservation.zones.size?'Blue = AA available/active observed in this distance zone. Blank = no observation, not proof of unavailability. Resets on session/browser restart.':'Drive a lap to observe where the game permits Active Aero. No track-specific zones have been learned yet.');
}
function renderControlCues(d,e){
 if(!d||d.mode!=='F1 25')return;
 const s=d.state||{},newFormat=s.packet_format===2026,aa=aeroReady(d),driving=driveReady(d);
 txt('aeroControlLabel',newFormat?'ACTIVE AERO':'DRS');
 txt('boostControlLabel',newFormat?'ERS / BOOST / OVERTAKE':'ERS / OVERTAKE');
 let aero='WAITING',aeroDetail='Awaiting fresh game telemetry.',boost='WAITING',boostDetail='Awaiting fresh energy telemetry.';
 if(aa){if(s.active_aero){aero='STRAIGHT MODE';aeroDetail='Active Aero is engaged.';}else if(s.aero_available&&driving){aero='ACTIVATE AA';aeroDetail='The game reports availability. Activate manually when the game permits.';}else{aero='CORNER MODE';aeroDetail=driving?'Waiting for the game’s next available zone.':'No driving cue outside an active driving phase.';}}
 else if(d.connected&&(!newFormat||(d.fresh?.aero??999)<2&&s.regulations_2026===false)&&(d.fresh?.telemetry??999)<2){if(s.drs){aero='DRS OPEN';aeroDetail='DRS is engaged.';}else if(s.drs_allowed&&driving&&(d.fresh?.car_status??999)<2){aero='DRS AVAILABLE';aeroDetail='Activate manually when the game permits.';}else{aero='DRS CLOSED';aeroDetail='Follow the game’s DRS indicator.';}}
 const freshEnergy=d.connected&&(d.fresh?.car_status??999)<2&&e?.available;
 if(freshEnergy){if(!driving||e.action==='HOLD'){boost='HOLD';boostDetail='Follow game instructions.';}else if(s.ers_mode===3){boost=newFormat?'BOOST MODE':'OVERTAKE MODE';boostDetail='Deployment mode reported by game, not confirmation of actual power delivery.';}else if(e.action==='DEPLOY CANDIDATE'){boost='DEPLOY CANDIDATE';boostDetail='Reference acceleration zone; test boost if appropriate.';}else if(e.action==='RECOVER'||e.action==='CONSERVE'){boost=e.action;boostDetail='Let energy recover; avoid extra manual deployment.';}else{boost=e.action||'MANAGE';boostDetail='Manage battery; no boost cue yet.';}}
 if(aa){boostDetail+=' · Overtake: '+(s.overtake_active?'ACTIVE':s.overtake_available?'AVAILABLE':'UNAVAILABLE');}
 txt('aeroCue',aero);txt('aeroCueDetail',aeroDetail);txt('boostCue',boost);txt('boostCueDetail',boostDetail);
 $('aeroCue').className=aero==='ACTIVATE AA'||aero==='DRS AVAILABLE'?'cue-ready':aero==='STRAIGHT MODE'||aero==='DRS OPEN'?'cue-active':'';
 $('boostCue').className=boost.includes('ACTIVE')?'cue-active':boost==='DEPLOY CANDIDATE'?'cue-ready':'';
}
function renderEnergy(e,mode,format){
 if(!e)return;
 txt('energyTrack',(mode==='Demo'?'DEMO · SIMULATED · ':format===2026?'2026 UDP · ':'')+(e.track||'Unknown circuit'));
 txt('energyRef',e.reference!=null?'REFERENCE LAP '+e.reference:'LEARNING');
 txt('energyBattery',engNum(e.battery,0,'%'));$('energyBar').style.width=(Number.isFinite(e.battery)?Math.min(100,e.battery):0)+'%';txt('energyMode',e.mode||'—');
 txt('energyForecast',Number.isFinite(e.forecast)?'Estimated finish reserve '+e.forecast.toFixed(0)+'% if reference net energy repeats':'Finish reserve estimate unavailable');
 txt('energyAction',e.action);txt('energyDetail',e.detail);
 txt('energyDeploy',engNum(e.deploy,2,' MJ'));txt('energyHarvest',engNum(e.harvest,2,' MJ')+(Number.isFinite(e.harvest_limit)&&e.harvest_limit>0?' / '+e.harvest_limit.toFixed(2):''));txt('energyPower',engNum(e.power,0,' kW'));txt('energyOvertake',e.overtake||'—');txt('energyAero',e.aero||'—');
 const strip=$('energyStrip'),rows=$('energyRows');strip.replaceChildren();rows.replaceChildren();
 for(const [i,r] of e.segments.entries()){
   const color=r.action.toLowerCase(),chip=document.createElement('div');chip.className='energy-zone '+color+(i===e.current?' now':'');chip.title=r.start+'–'+r.end+' m: '+r.action;chip.textContent=String(i+1);strip.append(chip);
   const tr=document.createElement('tr');if(i===e.current)tr.className='energy-current';for(const v of [r.start+'–'+r.end+' m',r.action,r.deploy.toFixed(2)+' MJ',r.harvest.toFixed(2)+' MJ',r.battery.toFixed(0)+'%']){let td=document.createElement('td');td.textContent=v;tr.append(td);}rows.append(tr);
 }
 if(!e.segments.length){const p=document.createElement('p');p.className='hint';p.textContent='No complete energy reference yet.';strip.append(p);}
 const c=e.comparison;txt('energyCompare',c?'Lap '+c.lap+' vs reference at '+c.start+'–'+c.end+' m: '+engDelta(c.delta)+' with '+(c.deploy_delta>=0?'+':'')+c.deploy_delta.toFixed(2)+' MJ deployed. Observational only.':'Record comparable laps to compare energy strategies. Observations do not prove that more energy caused a faster lap.');
}
async function engineerPoll(){try{renderEngineer(await api('/api/engineer'));}catch(e){txt('liveRadioTitle','Engineer offline');txt('liveRadioText','Reconnect to your Mac.');txt('engContext','Local server unavailable');if(radioOn&&'speechSynthesis' in window)window.speechSynthesis.cancel();}finally{setTimeout(engineerPoll,1100);}}
syncGameUI();
poll();
engineerPoll();
