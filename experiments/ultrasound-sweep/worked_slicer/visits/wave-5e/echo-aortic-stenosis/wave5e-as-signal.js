import {makeEchoClock} from './wave5e-echo-phase.js';
import {asClockAnchors, registeredEjection} from './wave5e-as-clock.mjs';
import {aorticCorridor, colorVelocity, corridorPoint} from './wave5e-flow-corridor.mjs';

export const clock = makeEchoClock(asClockAnchors);
export const asCwKnots = Object.freeze([
  [.035,0],[.085,215],[.155,391],[.205,454],[.255,443],[.315,360],[.36,220],[.40,0],
]);
export const asPwKnots = Object.freeze([
  [.055,0],[.095,55.233],[.16,96.9],[.275,76.551],[.325,32.946],[.35,0],
]);
export const pwGate = Object.freeze({center:[14,105,-18],lengthMm:2.2,radiusMm:.7,nyquistMps:1.155});
// Envelope-weighted native projection of the exact frozen A5C gate over
// its physical PW interval, calculated from the bound 21 mm LVOT tangent.
export const pwReferenceGain = .8596887177190883;
const BLOOD = ['lvot-lumen','aorta-lumen'];
const VALVE = ['aortic-cusp-a','aortic-cusp-b','aortic-cusp-c','as-calcific-a','as-calcific-b','as-calcific-c'];
const dot = (a,b) => a.reduce((sum,v,i)=>sum+v*b[i],0);
const sub = (a,b) => a.map((v,i)=>v-b[i]);
const add = (a,b) => a.map((v,i)=>v+b[i]);
const scale = (v,s) => v.map(x=>x*s);
const unit = v => scale(v,1/Math.hypot(...v));
const cross = ([x,y,z],[a,b,c]) => [y*c-z*b,z*a-x*c,x*b-y*a];
const mean = ring => scale(ring.reduce(add),1/ring.length);

function interpolate(knots,time) {
  const phase = time/clock.beatSeconds;
  const i = knots.findIndex(([p])=>p >= phase);
  if (i < 1) return 0;
  const [a,u]=knots[i-1], [b,v]=knots[i];
  const f=(phase-a)/(b-a);
  return u+(v-u)*f*f*(3-2*f);
}

function meshRaySampler(mesh,plane) {
  const {positions,indices} = mesh;
  const count = positions.length/3;
  const across = new Float64Array(count), normal = new Float64Array(count), axial = new Float64Array(count);
  for(let i=0; i<count; i++) {
    const x=positions[i*3]-plane.origin[0],y=positions[i*3+1]-plane.origin[1],z=positions[i*3+2]-plane.origin[2];
    across[i]=x*plane.right[0]+y*plane.right[1]+z*plane.right[2];
    normal[i]=x*plane.normal[0]+y*plane.normal[1]+z*plane.normal[2];
    axial[i]=x*plane.down[0]+y*plane.down[1]+z*plane.down[2];
  }
  return (x=0,y=0) => {
    const depths=[];
    for(let i=0; i<indices.length; i+=3) {
      const a=indices[i], b=indices[i+1], c=indices[i+2];
      const x0=across[a], x1=across[b], x2=across[c], y0=normal[a], y1=normal[b], y2=normal[c];
      if (Math.min(x0,x1,x2)>x||Math.max(x0,x1,x2)<x||Math.min(y0,y1,y2)>y||Math.max(y0,y1,y2)<y) continue;
      const d=(x1-x0)*(y2-y0)-(y1-y0)*(x2-x0);
      if (Math.abs(d)<1e-10) continue;
      const u=((x-x0)*(y2-y0)-(y-y0)*(x2-x0))/d, v=((x1-x0)*(y-y0)-(y1-y0)*(x-x0))/d;
      if (u<-1e-9||v<-1e-9||u+v>1+1e-9) continue;
      depths.push(axial[a]+u*(axial[b]-axial[a])+v*(axial[c]-axial[a]));
    }
    return depths.sort((a,b)=>a-b).filter((v,i)=>i===0||v-depths[i-1]>1e-6);
  };
}

function planeSampler(mesh,plane) {
  const depths = meshRaySampler(mesh,plane)();
  return depth => depths.filter(v=>v>depth).length%2 === 1;
}

function pwPoints(plane) {
  const across = plane.right, ortho = plane.normal;
  const points=[];
  for(let i=0;i<=10;i++) {
    const center = add(pwGate.center,scale(plane.down,pwGate.lengthMm*(i/10-.5)));
    points.push(center);
    for(let k=0;k<12;k++) {
      const a=k*Math.PI/6;
      points.push(add(center,scale(add(scale(across,Math.cos(a)),scale(ortho,Math.sin(a))),pwGate.radiusMm)));
    }
  }
  return points;
}

function sectionOccupancy(mesh,points) {
  const {positions:p,indices}=mesh;
  const ys=points.map(q=>q[1]), zs=points.map(q=>q[2]);
  const ya=Math.min(...ys),yb=Math.max(...ys),za=Math.min(...zs),zb=Math.max(...zs);
  const faces=[];
  // A fixed +X parity ray from each true 3D sample point. Cull triangles
  // that cannot intersect the gate's YZ footprint before testing barycentrics.
  for(let i=0;i<indices.length;i+=3) {
    const a=3*indices[i],b=3*indices[i+1],c=3*indices[i+2];
    if (Math.min(p[a+1],p[b+1],p[c+1])>yb||Math.max(p[a+1],p[b+1],p[c+1])<ya
        ||Math.min(p[a+2],p[b+2],p[c+2])>zb||Math.max(p[a+2],p[b+2],p[c+2])<za)continue;
    const y1=p[b+1]-p[a+1],y2=p[c+1]-p[a+1],z1=p[b+2]-p[a+2],z2=p[c+2]-p[a+2];
    const determinant=y1*z2-z1*y2;
    if(Math.abs(determinant)>1e-10)faces.push({a,b,c,y1,y2,z1,z2,determinant});
  }
  return points.map(([x,y,z])=>{
    const strikes=[];
    for(const {a,b,c,y1,y2,z1,z2,determinant} of faces) {
      const y0=y-p[a+1], z0=z-p[a+2];
      const u=(y0*z2-z0*y2)/determinant, v=(y1*z0-z1*y0)/determinant;
      if (u<-1e-9||v<-1e-9||u+v>1+1e-9) continue;
      const crossing=p[a]+u*(p[b]-p[a])+v*(p[c]-p[a]);
      if(crossing>x+1e-6&&!strikes.some(t=>Math.abs(t-crossing)<1e-6))strikes.push(crossing);
    }
    return strikes.length%2 === 1;
  });
}

const corridorGeometry = (() => {
  const {orifice:origin,axis:down,radiusAt} = aorticCorridor;
  const right=unit(cross(down,[1,0,0])), normal=cross(down,right);
  const angles=Array.from({length:12},(_,i)=>i*Math.PI/6);
  const samples=[];
  for(let i=0;i<=29;i++){
    const depth=i-9;
    const center=add(origin,scale(down,depth));
    samples.push(center,...angles.map(a=>add(center,
      scale(add(scale(right,Math.cos(a)),scale(normal,Math.sin(a))),radiusAt(depth)))));
  }
  const rays=[[0,0],...angles.map(a=>[1.15*Math.cos(a),1.15*Math.sin(a)])];
  return {plane:{origin,down,right,normal},samples,rays};
})();
const checkedCorridors = new WeakMap();

function openCorridor(parts) {
  if(checkedCorridors.has(parts))return checkedCorridors.get(parts);
  const {plane,samples,rays}=corridorGeometry;
  const lvot=sectionOccupancy(parts.get('lvot-lumen'),samples);
  const aorta=sectionOccupancy(parts.get('aorta-lumen'),samples);
  const open=lvot.slice(0,13).every(Boolean)&&aorta.slice(-13).every(Boolean)
    &&lvot.every((value,i)=>value||aorta[i])&&lvot.some((value,i)=>value&&aorta[i])
    && VALVE.every(id=>{
      const depths=meshRaySampler(parts.get(id),plane);
      return rays.every(([x,y])=>!depths(x,y).some(d=>d>aorticCorridor.proximal&&d<aorticCorridor.distal));
    });
  checkedCorridors.set(parts,open);
  return open;
}

function signedPwAxis(heart,plane) {
  const rings=heart.vessels?.LVOT?.lumen?.[0];
  if(!rings || rings.length<3) return 0;
  const centers=rings.map(mean);
  const at=centers.reduce((best,p,i)=>Math.hypot(...sub(p,pwGate.center))<Math.hypot(...sub(centers[best],pwGate.center))?i:best,0);
  return -dot(plane.down,unit(sub(centers[Math.min(at+1,centers.length-1)],centers[Math.max(at-1,0)])));
}

function traceSupport(plane,pw,checkTargets) {
  const points=pw ? pwPoints(plane) : [];
  if(!pw) {
    for(let d=.05;d<plane.depth;d+=.10) {
      const point=plane.world(0,d);
      if (corridorPoint(point)) points.push(point);
    }
    const verdict = points.length && checkTargets(points,plane);
    return verdict?.available ? {points,visibility:verdict} : {reason:verdict?.reason??'beam-misses-corridor',visibility:verdict};
  }
  if(Math.abs(plane.distance(pwGate.center))>1e-5 || Math.abs(plane.section(pwGate.center)[0])>1e-5)
    return {reason:'off-axis-pw-gate'};
  const verdict=checkTargets(points,plane);
  return verdict.available ? {points,visibility:verdict} : {reason:verdict.reason,visibility:verdict};
}

function frameSample(heart,plane,points,pw,velocityMps,nyquistMps) {
  const parts=heart?.parts;
  if (!parts?.get('lvot-lumen') || !parts.has('aorta-lumen') || VALVE.some(id=>!parts.has(id)))
    return {reason:'missing-flow-geometry'};
  if (pw) {
    if (!sectionOccupancy(parts.get('lvot-lumen'),points).every(Boolean) || points.some(p=>dot(sub(p,aorticCorridor.orifice),aorticCorridor.axis)>=aorticCorridor.proximal))
      return {reason:'pw-outside-proximal-lvot'};
    const gain=signedPwAxis(heart,plane);
    if(!Number.isFinite(gain)||gain>-.05)return {reason:gain>0?'reversed-pw-beam':'perpendicular-pw-beam'};
    const value=velocityMps*gain/pwReferenceGain;
    return Math.abs(value)<nyquistMps?{value}:{reason:'aliased-pw-peak'};
  }
  if (!openCorridor(parts)) return {reason:'closed-or-interrupted-aortic-corridor'};
  const inside = BLOOD.map(id=>planeSampler(parts.get(id),plane));
  const valves = VALVE.map(id=>planeSampler(parts.get(id),plane));
  let velocity;
  for(const point of points){
    const depth=plane.section(point)[1];
    if(!inside.some(p=>p(depth))||valves.some(p=>p(depth)))continue;
    const value=colorVelocity(point,plane.origin,velocityMps,()=>true);
    if(value!==undefined&&(velocity===undefined||Math.abs(value)>Math.abs(velocity)))velocity=value;
  }
  return velocity===undefined?{reason:'closed-or-obscured-aortic-orifice'}:{value:velocity};
}

function timeGrid(knots,sourceGap) {
  const begin=knots[0][0]*clock.beatSeconds,end=knots.at(-1)[0]*clock.beatSeconds;
  const start=registeredEjection[0], finish=registeredEjection[1];
  const time=new Set([
    ...Array.from({length:141},(_,i)=>clock.secondsAt(start+(finish-start)*i/140)),
    ...knots.map(([p])=>p*clock.beatSeconds),
    ...(sourceGap??[]),
  ]);
  return [...time].filter(s=>s>=begin&&s<=end).sort((a,b)=>a-b).filter((v,i,all)=>i===0||v-all[i-1]>1e-8);
}

function integrate(samples) {
  let velocitySeconds=0,pressureSeconds=0;
  for(let i=1;i<samples.length;i++){
    const a=samples[i-1], b=samples[i], dt=b.seconds-a.seconds;
    const u=Math.abs(a.velocityMps), v=Math.abs(b.velocityMps);
    velocitySeconds+=(u+v)*dt/2;
    pressureSeconds+=2*(u*u+v*v)*dt;
  }
  const peak = samples.reduce((a,b)=>Math.abs(a.velocityMps)>Math.abs(b.velocityMps)?a:b);
  return {peakMps:peak.velocityMps,peakSeconds:peak.seconds,vtiCm:velocitySeconds*100,
    meanGradientMmHg:pressureSeconds/(samples.at(-1).seconds-samples[0].seconds)};
}

export function measureAsSignal({chapter,plane,savedPlane=plane,heartAt,checkTargets,sourceGap,nyquistMps=pwGate.nyquistMps}) {
  const pw=chapter.echo.signal==='lvot', knots=pw?asPwKnots:asCwKnots;
  if(!pw){
    const projected=-dot(savedPlane.down,aorticCorridor.axis);
    if(Math.abs(projected)<.02)return {status:'unavailable',kind:'cw',reason:'perpendicular-cw-beam'};
    const expected=chapter.echo.view==='right-parasternal' ? 1 : -1;
    if(projected*expected<0)return {status:'unavailable',kind:'cw',reason:'reversed-cw-beam'};
  }
  const support=traceSupport(savedPlane,pw,checkTargets);
  const shared={kind:pw?'pw':'cw',contact:savedPlane.origin,beam:savedPlane.down,visibility:support.visibility};
  if(support.reason)return {...shared,status:'unavailable',reason:support.reason};
  const samples=[]; let supportedCount=0,hiddenCount=0,leftShoulderCount=0,rightShoulderCount=0;
  for(const seconds of timeGrid(knots,sourceGap)){
    const phase=clock.phaseAt(seconds), input=interpolate(knots,seconds);
    if(input<1e-7){
      samples.push({seconds,phase,velocityMps:0});
      continue;
    }
    if(sourceGap&&sourceGap[0]<seconds&&seconds<sourceGap[1]){
      samples.push({seconds,phase,velocityMps:null}); hiddenCount++;
      continue;
    }
    const speed=pw?input/100:aorticCorridor.peak*input/454;
    const heart=heartAt(phase);
    if(heart?.motion && Math.abs(heart.motion.phase-phase)>1e-8)
      return {...shared,status:'unavailable',reason:'wrong-cardiac-phase',failedPhase:phase,samples,supportedCount,hiddenCount};
    const read=frameSample(heart,savedPlane,support.points,pw,speed,nyquistMps);
    if(read.reason)return {...shared,status:'unavailable',reason:read.reason,failedPhase:phase,samples,supportedCount,hiddenCount};
    samples.push({seconds,phase,velocityMps:read.value}); supportedCount++;
    if(sourceGap&&seconds<=sourceGap[0])leftShoulderCount++;
    if(sourceGap&&seconds>=sourceGap[1])rightShoulderCount++;
  }
  const series={...shared,samples,supportedCount,hiddenCount,leftShoulderCount,rightShoulderCount,
    gate:pw?pwGate:undefined};
  if(sourceGap)return {...series,status:'unavailable',reason:leftShoulderCount&&rightShoulderCount?'source-dropout':'no-visible-shoulder'};
  if(supportedCount<2)return {...series,status:'unavailable',reason:'incomplete-trace'};
  return {...series,status:'measured',...integrate(samples)};
}
