export const add = (a,b) => a.map((x,i) => x+b[i]);
export const sub = (a,b) => a.map((x,i) => x-b[i]);
export const scale = (a,s) => a.map(x => x*s);
export const dot = (a,b) => a.reduce((s,x,i) => s+x*b[i],0);
export const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export const norm = a => Math.hypot(...a);
export const unit = a => scale(a,1/norm(a));
export const lerp = (a,b,t) => a+(b-a)*t;
export const clamp = (x,lo,hi) => Math.max(lo,Math.min(hi,x));
export const angle = deg => deg*Math.PI/180;
export const rotation = (v,a,deg) => {
  const c = Math.cos(angle(deg)), s = Math.sin(angle(deg));
  return add(add(scale(v,c),scale(cross(a,v),s)),scale(a,dot(a,v)*(1-c)));
};
export function orient(pose, {tilt=0,rock=0,rotate=0} = {}) {
  const width = rotation(pose.width,pose.beam,rotate);
  const tilted = rotation(pose.beam,width,tilt);
  const normal = unit(cross(tilted,width));
  return {...pose,width:unit(rotation(width,normal,rock)),beam:unit(rotation(tilted,normal,rock))};
}
export const scanOrigin = p => add(p.contact,scale(p.beam,(p.seatingMm??0)+(p.compression??0)-(p.gelFilmMm??0)));
export function point(p,u,d,e=0) {
  const r = p.lensRadiusMm ?? 0;
  const theta = u*angle(p.sectorHalfAngleDeg ?? 0);
  const x = r ? (d+r)*Math.sin(theta) : u*p.fieldWidthMm/2;
  const y = r ? (d+r)*Math.cos(theta)-r : d;
  return add(scanOrigin(p),add(add(scale(p.width,x),scale(p.beam,y)),scale(cross(p.beam,p.width),e)));
}
export function polar(p,position) {
  const delta = sub(position,scanOrigin(p));
  const x = dot(delta,p.width), y = dot(delta,p.beam);
  const r = p.lensRadiusMm ?? 0;
  return {
    u:r ? Math.atan2(x,y+r)/angle(p.sectorHalfAngleDeg) : 2*x/p.fieldWidthMm,
    d:r ? Math.hypot(x,y+r)-r : y,
    e:dot(delta,cross(p.beam,p.width))
  };
}
export const halfElevation = (d,depth,width) => width*.5*(.8+.5*d/depth);
export const referenceLog = (frequency,alpha,dMm) => -Math.log(10)/10 * frequency * alpha * dMm/10;
export const visibility = (logT,frequency,alpha,dMm) => Math.exp(Math.min(0,logT-referenceLog(frequency,alpha,dMm)));

export function seeded(randomSeed) {
  let state = Number(randomSeed) >>> 0;
  return () => {
    state = (state + 0x6D2B79F5) | 0;
    let mixed = Math.imul(state ^ state >>> 15,1 | state);
    mixed ^= mixed + Math.imul(mixed ^ mixed >>> 7,61 | mixed);
    return ((mixed ^ mixed >>> 14) >>> 0)/4294967296;
  };
}
