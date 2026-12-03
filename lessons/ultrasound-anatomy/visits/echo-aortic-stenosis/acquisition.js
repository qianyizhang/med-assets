import {createEchoAcquisition} from './wave5e-echo-runtime.js';
import {clock,measureAsSignal} from './wave5e-as-signal.js';

const mathDot=(a,b)=>a.reduce((sum,v,i)=>sum+v*b[i],0);
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const add=(a,b)=>a.map((v,i)=>v+b[i]);
const scaled=(a,t)=>a.map(v=>v*t);
const cross=(a,b)=>a[0]*b[1]-a[1]*b[0];

function sliceTargets(mesh,plane) {
  if(!mesh)return [];
  const {positions,indices}=mesh, signed=[];
  for(let i=0;i<positions.length;i+=3)signed.push(plane.distance([positions[i],positions[i+1],positions[i+2]]));
  const targets=new Set();
  for(let i=0;i<indices.length;i+=3){
    const face=[indices[i],indices[i+1],indices[i+2]];
    for(let j=0;j<3;j++){
      const a=face[j],b=face[(j+1)%3], da=signed[a],db=signed[b];
      if((da<0)===(db<0))continue;
      const t=da/(da-db), start=a*3,end=b*3;
      const point=[0,1,2].map(axis=>positions[start+axis]+t*(positions[end+axis]-positions[start+axis]));
      targets.add(point.map(value=>value.toFixed(6)).join(','));
    }
  }
  return [...targets].map(key=>key.split(',').map(Number));
}

function valveEvidence({chapter,frame,heart,plane,checkTargets}) {
  const view=chapter.echo.view;
  if(frame!==chapter.evidenceFrame)return {status:'collecting',readout:''};
  const ids=view==='psax-av'
    ? ['aortic-cusp-a','aortic-cusp-b','aortic-cusp-c','as-calcific-a']
    : ['aortic-cusp-a','aortic-cusp-b','as-calcific-a','as-calcific-b'];
  const visibility=Object.fromEntries(ids.map(id=>{
    const targets=sliceTargets(heart.parts.get(id),plane);
    return [id, targets.length ? checkTargets(targets,plane) : {available:false,reason:'missing-valve-cut'}];
  }));
  const failure=Object.values(visibility).find(state=>!state.available);
  if(failure)return {status:'unavailable',evidence:{kind:'valve',visibility,reason:failure.reason},readout:'Valve detail unavailable at the saved plane'};
  return {status:'measured',readout:chapter.measurement,
    evidence:{kind:'valve',visibility,matchedNormalPhase:.20,modelledOpeningComparisonMm2:[277.1175,58.29]}};
}

function lineEnds(loops,position,direction) {
  const chords=[];
  for(const loop of loops){
    const hits=[];
    for(let i=0;i<loop.length;i++){
      const a=loop[i],b=loop[(i+1)%loop.length],s=sub(b,a),q=sub(a,position);
      const div=cross(direction,s);
      if(Math.abs(div)<1e-10)continue;
      const u=cross(q,direction)/div;
      if(u<0||u>=1)continue;
      hits.push(cross(q,s)/div);
    }
    hits.sort((a,b)=>a-b);
    for(let i=0;i+1<hits.length;i+=2)if(hits[i]<0&&hits[i+1]>0)chords.push([hits[i],hits[i+1]]);
  }
  const chord=chords.sort((a,b)=>(a[1]-a[0])-(b[1]-b[0]))[0];
  return chord?.map(t=>add(position,scaled(direction,t)));
}

function drawTips(ctx,canvas,plane,tips) {
  const w=canvas.width,h=canvas.height;
  const zoom=Math.min((322-18)/plane.depth,(198-19)/(Math.sin(plane.halfAngle)*plane.depth));
  const center=198,tip=(322-plane.depth*zoom)/2;
  const pixel=([x,y])=>[(center+x*zoom)*w/396,(tip+y*zoom)*h/322];
  const p=tips.map(pixel);
  ctx.save();
  ctx.beginPath();ctx.moveTo(...p[0]);ctx.lineTo(...p[1]);
  ctx.strokeStyle='#ffd58b';ctx.lineWidth=1.3;ctx.stroke();
  for(const [x,y] of p)ctx.strokeRect(x-2,y-2,4,4);
  ctx.restore();
}

function lvotCaliper({chapter,frame,plane,heart,cut,canvas,ctx,checkTargets}) {
  if(frame!==chapter.evidenceFrame)return {status:'collecting',readout:''};
  const reference=chapter.echo.referenceTips.map(p=>plane.section(p));
  const position=scaled(add(...reference),.5),delta=sub(reference[1],reference[0]);
  const direction=scaled(delta,1/Math.hypot(...delta));
  const loops=cut.chambers.LVOT?.lumen;
  const endpoints=loops?.length&&lineEnds(loops,position,direction);
  if(!heart.parts.has('lvot-lumen')||!endpoints)return {status:'unavailable',readout:'LVOT inner boundaries unavailable'};
  const errors=endpoints.map((tip,i)=>Math.hypot(...sub(tip,reference[i])));
  const world=endpoints.map(p=>plane.world(...p));
  const visibility=checkTargets(world,plane);
  const lengthMm=Math.hypot(...sub(endpoints[1],endpoints[0]));
  const evidence={kind:'lvot-caliper',visibility,endpointErrorsMm:errors,world};
  if(!visibility.available||Math.max(...errors)>.5||Math.abs(lengthMm-21)>.5)
    return {status:'unavailable',readout:'LVOT diameter unavailable',evidence};
  drawTips(ctx,canvas,plane,endpoints);
  return {status:'measured',readout:`LVOT diameter ${lengthMm.toFixed(1)} mm`,evidence,
    calipers:{'lvot-diameter':{status:'measured',endpointsMm:endpoints,lengthMm}}};
}

export function drawAsTrace(ctx,canvas,reading,seconds) {
  const left=canvas.width/2, width=canvas.width-left, height=canvas.height;
  ctx.save();
  ctx.fillStyle='#122027';
  ctx.fillRect(left,0,width,height);
  const inner=left+33,end=left+width-9, top=35,bottom=height-35;
  const range=reading?.kind==='pw'?1.2:5;
  const scaleY=value=>top+(range-value)*(bottom-top)/(2*range);
  const scaleX=t=>inner+Math.max(0,Math.min(1,t/(2*clock.beatSeconds)))*(end-inner);
  ctx.font='11px system-ui';ctx.textAlign='left';ctx.fillStyle='#d3e5e1';
  ctx.fillText((reading?.kind==='pw'?'PW':'CW')+' · m/s',left+9,19);
  for(const val of [range,0,-range]){
    const y=scaleY(val);
    ctx.strokeStyle=val===0?'#829994':'#344850';ctx.lineWidth=1;
    ctx.beginPath();ctx.moveTo(inner,y);ctx.lineTo(end,y);ctx.stroke();
    ctx.fillText(String(val),left+5,y+4);
  }
  ctx.fillText('0',inner,bottom+22);
  ctx.fillText('1.96 s',Math.max(inner,end-38),bottom+22);
  if(seconds < clock.beatSeconds){
    ctx.fillText('Align the beam',inner,top+17);
  } else if(reading?.samples){
    ctx.strokeStyle='#a7ead8';ctx.lineWidth=2;
    ctx.beginPath();
    let open=false;
    for(const sample of reading.samples){
      const t=clock.beatSeconds+sample.seconds;
      if(t>seconds)break;
      if(sample.velocityMps===null){open=false;continue;}
      const x=scaleX(t),y=scaleY(sample.velocityMps);
      if(open)ctx.lineTo(x,y);else ctx.moveTo(x,y);
      open=true;
    }
    ctx.stroke();
  }
  const cursor=scaleX(seconds);
  ctx.strokeStyle='#ead897';ctx.lineWidth=1;
  ctx.beginPath();ctx.moveTo(cursor,top);ctx.lineTo(cursor,bottom);ctx.stroke();
  ctx.restore();
}

export function deriveAsImpression({diameterMm,pw,apical,parasternal}) {
  if(![pw,apical,parasternal].every(row=>row?.status==='measured')||!(diameterMm>0)
    ||pw.kind!=='pw'||apical.kind!=='cw'||parasternal.kind!=='cw'
    ||Math.hypot(...sub(apical.contact,parasternal.contact))<15||mathDot(apical.beam,parasternal.beam)>.98
    ||!(apical.peakMps<0&&parasternal.peakMps>0)||Math.abs(apical.peakMps)>=parasternal.peakMps)return null;
  const ratio=pw.vtiCm/parasternal.vtiCm;
  return {ratio,effectiveAreaCm2:Math.PI*(diameterMm/20)**2*ratio,
    bestPeakMps:parasternal.peakMps,meanGradientMmHg:parasternal.meanGradientMmHg,lvotVtiCm:pw.vtiCm,aorticVtiCm:parasternal.vtiCm};
}

export function reportIsQualified(measurements) {
  const diameter = measurements.get('plax-diameter');
  const pw = measurements.get('a5c-doppler-lvot');
  const apical = measurements.get('a5c-doppler-aortic');
  const parasternal = measurements.get('right-parasternal-doppler-aortic');
  if(![diameter,pw,apical,parasternal].every(item=>item?.status==='measured'))return false;
  const mark=diameter.calipers?.['lvot-diameter'];
  if(mark?.status!=='measured'||Math.abs(mark.lengthMm-21)>.10)return false;
  const impression=deriveAsImpression({diameterMm:mark.lengthMm,pw:pw.evidence,apical:apical.evidence,parasternal:parasternal.evidence});
  return Boolean(impression
    &&Math.abs(impression.bestPeakMps-4.54)<.005&&Math.abs(impression.meanGradientMmHg-45)<.5
    &&Math.abs(impression.lvotVtiCm-18.8)<.05&&Math.abs(impression.aorticVtiCm-109.4)<.05
    &&Math.abs(impression.ratio-.17)<.005&&Math.abs(impression.effectiveAreaCm2-.59)<.005);
}

export function createAcquisition(record) {
  const traces=new Map();
  // Cache only complete proofs from this acquisition instance. A retry
  // constructs a fresh instance and must reacquire its measured inputs.
  function decorateEcho(input) {
    const {chapter,frame,canvas,ctx,timeSeconds}=input;
    if(chapter.echo.mode==='section')return valveEvidence(input);
    if(chapter.echo.mode==='diameter')return lvotCaliper(input);
    const elapsed=timeSeconds??2*clock.beatSeconds*frame/(chapter.frames-1);
    const saved=input.savedPlane??input.plane;
    const cacheKey=[chapter.id,input.heart?.geometryRevision??0,...saved.origin,...saved.right,...saved.down].join('/');
    let trace=traces.get(cacheKey);
    if(!trace&&elapsed>=clock.beatSeconds){
      trace=measureAsSignal(input);
      if(trace.status==='measured')traces.set(cacheKey,trace);
    }
    drawAsTrace(ctx,canvas,trace??{kind:chapter.echo.signal==='lvot'?'pw':'cw'},elapsed);
    if(elapsed<clock.beatSeconds || frame<chapter.evidenceFrame)
      return {status:'collecting',readout:'',evidence:{kind:'doppler',elapsed}};
    if(trace?.status!=='measured')return {status:'unavailable',readout:'Complete Doppler envelope unavailable',evidence:trace};
    const evidence={...trace,samples:undefined,settledBeatSeconds:[clock.beatSeconds,2*clock.beatSeconds],elapsed};
    const expected=chapter.echo.signal==='lvot'?Math.abs(trace.vtiCm-18.8)<.05
      : chapter.echo.view==='right-parasternal'?Math.abs(trace.peakMps-4.54)<.005
        &&Math.abs(trace.vtiCm-109.4)<.05&&Math.round(trace.meanGradientMmHg)===45
        : Math.abs(trace.peakMps+3.59)<.005;
    if(!expected)return {status:'unavailable',readout:'Modeled envelope differs from the registered reference',evidence};
    const readout=chapter.echo.signal==='lvot'?`LVOT VTI ${trace.vtiCm.toFixed(1)} cm`
      : chapter.echo.view==='right-parasternal'?`Peak +${trace.peakMps.toFixed(2)} m/s · mean gradient ${trace.meanGradientMmHg.toFixed(0)} mmHg · valve VTI ${trace.vtiCm.toFixed(1)} cm`
        : `Peak −${Math.abs(trace.peakMps).toFixed(2)} m/s`;
    return {status:'measured',readout,evidence};
  }
  return createEchoAcquisition(record,decorateEcho,reportIsQualified);
}
