import {heartFrame, heartGeometryAvailability, heartSection, probePlane} from './heart-geometry.js';
import {CARDIAC_VIEWS, directedPlane} from './heart-poses.js';
import {checkAcousticTargets} from './chest-visibility.js';

const dot = (a,b) => a.reduce((sum,v,i) => sum+v*b[i],0);
const add = (a,b) => a.map((v,i) => v+b[i]);
const minus = (a,b) => a.map((v,i) => v-b[i]);
const scale = (a,v) => a.map(x => x*v);
const length = a => Math.hypot(...a);
const normalized = a => length(a) > 1e-9 ? scale(a,1/length(a)) : null;
const cross2 = (a,b) => a[0]*b[1]-a[1]*b[0];
const mean = ring => scale(ring.reduce(add),1/ring.length);

export function inSector(point, plane) {
  return point[1] > 5 && length(point) < plane.depth
    && Math.abs(Math.atan2(point[0],point[1])) < plane.halfAngle;
}

export function containsPoint(loops, point) {
  for (const poly of loops) {
    let inside = false;
    for (const [i,a] of poly.entries()) {
      const b = poly[(i+1)%poly.length];
      if ((a[1] > point[1]) !== (b[1] > point[1])
        && point[0] < (b[0]-a[0])*(point[1]-a[1])/(b[1]-a[1])+a[0]) inside = !inside;
    }
    if (inside) return true;
  }
  return false;
}

export function transverseSection(loops, plane, anchor, direction) {
  const axis = normalized(direction);
  if (!axis || !containsPoint(loops,anchor)) return null;
  const hits = [];
  for (const polygon of loops) {
    for (const [index,a] of polygon.entries()) {
      const b = polygon[(index+1)%polygon.length], edge = minus(b,a);
      const denominator = cross2(axis,edge);
      if (Math.abs(denominator) < 1e-8) continue;
      const offset = minus(a,anchor);
      const u = cross2(offset,axis)/denominator;
      if (u < 0 || u >= 1) continue;
      hits.push(cross2(offset,edge)/denominator);
    }
  }
  const before = Math.max(...hits.filter(hit => hit < 0));
  const after = Math.min(...hits.filter(hit => hit > 0));
  const tips = [before,after].map(v => add(anchor,scale(axis,v)));
  if (!Number.isFinite(after-before) || !tips.every(point => inSector(point,plane))) return null;
  return {anchor,direction:axis,tips,widthMm:after-before};
}

function distanceToEdge(loops, point) {
  let nearest = Infinity;
  for (const ring of loops) {
    for (const [index, a] of ring.entries()) {
      const edge = minus(ring[(index+1)%ring.length], a);
      const span = dot(edge,edge);
      if (span < 1e-12) continue;
      const fraction = Math.min(1,Math.max(0,dot(minus(point,a),edge)/span));
      nearest = Math.min(nearest, length(minus(point,add(a,scale(edge,fraction)))));
    }
  }
  return nearest;
}

export function caliperStructure(id, evidence) {
  const name = id === 'lvot' ? 'LVOT' : 'LV';
  const cut = evidence?.cut?.chambers[name];
  if (!cut?.lumen?.some(loop => loop.some(point => inSector(point,evidence.plane)))) return null;
  if (!['ivs','pw'].includes(id)) return {cut,name};
  return cut.wall.length ? {cut,name} : null;
}

export function caliperTarget(id, evidence) {
  if (id !== 'lvot' || !caliperStructure(id,evidence)) return null;
  const {plane,frame,cut} = evidence;
  const rings = frame.vessels.LVOT?.lumen?.[0];
  if (!rings?.length) return null;
  const i = Math.min(rings.length-2,Math.floor(rings.length*.78));
  const center = plane.section(mean(rings[i]));
  const longAxis = minus(plane.section(mean(rings[i+1])),plane.section(mean(rings[i-1])));
  return transverseSection(cut.chambers.LVOT.lumen,plane,center,[-longAxis[1],longAxis[0]]);
}

export function validateCaliper(id, evidence, tips, limitMm = .5) {
  const structure = caliperStructure(id,evidence);
  if (!structure || tips.length !== 2 || !tips.every(point => inSector(point,evidence.plane))) return null;
  const {cut,name} = structure;
  const inner = tips.map(point => distanceToEdge(cut.lumen,point));
  const middle = scale(add(...tips),.5);
  let errors = inner;
  if (id === 'ivs' || id === 'pw') {
    const outer = tips.map(point => distanceToEdge(cut.wall,point));
    errors = inner[0]+outer[1] <= inner[1]+outer[0] ? [inner[0],outer[1]] : [outer[0],inner[1]];
    if (!containsPoint(cut.wall,middle) || containsPoint(cut.lumen,middle)) return null;
    const side = middle[0] - mean(cut.lumen[0])[0];
    if ((id === 'ivs' && side < 0) || (id === 'pw' && side > 0)) return null;
  } else if (!containsPoint(cut.lumen,middle)) return null;
  if (Math.max(...errors) > limitMm || length(minus(...tips)) < 1) return null;
  const visibility = checkAcousticTargets(evidence.plane,tips);
  return {status:visibility.status === 'clear' ? 'qualified' : 'unavailable',name,tips,endpointErrorsMm:errors,
    widthMm:length(minus(...tips)),visibility,reason:visibility.reason};
}

export function ivcOptions({respiratorySeconds = 0, ivcMinimumMm = 7}) {
  return {ivcProfile:'standalone',respiratorySeconds,ivcMinimumMm};
}

export function registeredIvcPlane(tilt) {
  return directedPlane(tilt, 'subcostal-ivc', {...CARDIAC_VIEWS['subcostal-ivc'],
    target:[-45.171875,87.1171875,12.9609375]});
}

export function paintWidth(ink, tips) {
  ink.save();
  ink.strokeStyle = '#ffd28b';
  ink.lineWidth = 1.6;
  ink.beginPath();
  ink.moveTo(...tips[0]);
  ink.lineTo(...tips[1]);
  ink.stroke();
  for (const [x,y] of tips) ink.strokeRect(x-2,y-2,4,4);
  ink.restore();
}

function venousStation(rings, plane) {
  if (!rings || rings.length < 12) return null;
  const at = Math.floor(rings.length * .5);
  const center = mean(rings[at]);
  const forward = normalized(minus(mean(rings[at+1]),mean(rings[at-1])));
  if (!forward || Math.abs(plane.distance(center)) > 1.8) return null;
  return {center,forward};
}

export function registeredIvc(state, evidence) {
  const plane = evidence?.plane ?? registeredIvcPlane(state.tilt);
  const frame = evidence?.frame ?? heartFrame(state.phase, ivcOptions(state));
  const cut = evidence?.cut ?? heartSection(frame,plane);
  const station = venousStation(frame.vessels.IVC?.lumen?.[0],plane);
  const loops = cut.chambers.IVC?.lumen;
  if (!station || !loops?.length) return null;
  const anchor = plane.section(station.center);
  const along = [dot(station.forward,plane.right),dot(station.forward,plane.down)];
  const section = transverseSection(loops,plane,anchor,[-along[1],along[0]]);
  if (!section) return null;
  return {...section,visibility:checkAcousticTargets(plane,section.tips),
    mLine:venousMLine(loops,plane,station.forward,anchor)};
}

export function venousMLine(loops, plane, forward, aim) {
  const ray = normalized(plane.world(aim[0],aim[1]).map((v,i) => v-plane.origin[i]));
  if (!ray) return {status:'unavailable', reason:'no-ray'};
  const angle = Math.acos(Math.min(1,Math.abs(dot(ray,forward))))*180/Math.PI;
  const crossing = transverseSection(loops,plane,aim,aim);
  if (angle < 65 || !crossing) return {status:'unavailable',reason:angle < 65 ? 'oblique-ray' : 'missing-rims',angle};
  const visibility = checkAcousticTargets(plane,crossing.tips);
  if (visibility.status !== 'clear') return {status:'unavailable',reason:visibility.reason,visibility,angle};
  return {...crossing,status:'qualified',angle};
}

const spectralSites = {
  mitral:['LV','MV',-.3], tricuspid:['RV','TV',-.3],
  lateral:['LV','MV',1], septal:['LV','MV',-1], rvS:['RV','TV',-1],
  lvot:['LVOT',null,.65], aortic:['Ao','AV',.23], rvot:['RVOT',null,.65], pulmonary:['PA','PV',.16],
  arch:['Arch',null,.47],
};

export const referenceOnlySignals = new Set(['tr','mr','ar','pr','pulmonaryVein','hepatic']);

export function physicalSignal(id, spec, state, angle, gateOffset) {
  if (referenceOnlySignals.has(id)) return {status:'reference-only',reason:'independent-prescribed-example'};
  const support = spectralSites[id];
  if (!support) return {status:'unavailable',reason:'no-registered-site'};
  const gain = Math.cos(angle * Math.PI / 180);
  if (Math.abs(gain) < 1e-6) return {status:'unavailable',reason:'perpendicular-beam'};
  if (spec.mode !== 'CW' && Math.abs(gateOffset) > (spec.mode === 'TDI' ? 4 : 6))
    return {status:'unavailable',reason:'gate-misses-target'};
  if (heartGeometryAvailability(state.viewId).status !== 'ready')
    return {status:'unavailable',reason:'registered-mesh-unavailable'};
  const [tissue, leaflet, location] = support;
  const phase = spec.knots.reduce((best,next) => Math.abs(next[1])>Math.abs(best[1]) ? next : best)[0];
  const frame = heartFrame(phase,state.viewId==='subcostal-ivc' ? ivcOptions(state) : {});
  const plane = probePlane(state.tilt,state.viewId);
  const cut = heartSection(frame,plane);
  const pool = cut.chambers[tissue];
  const rings = frame.vessels[tissue]?.lumen?.[0] ?? frame.chambers[tissue]?.lumen;
  if (!pool || !rings?.length) return {status:'unavailable',reason:'missing-material'};
  let site, flowDirection;
  if (frame.chambers[tissue]) {
    const station = Math.max(1,rings.length - (spec.mode === 'TDI' ? 1 : 3));
    const ring = rings[station];
    if (spec.mode === 'TDI') {
      const visible = ring.map((p,index) => [Math.abs(plane.distance(p)),plane.section(p),index])
        .sort((a,b)=>a[0]-b[0]).slice(0,5);
      if (visible[0][0] > 2 || !cut.valveCuts.some(part => part.name===leaflet))
        return {status:'unavailable',reason:'annular-interface-missing'};
      const selected = visible.sort((a,b) => location*(b[1][0]-a[1][0]))[0];
      site = selected[1];
      const ed = heartFrame(0).chambers[tissue]?.lumen.at(-1)?.[selected[2]];
      const es = heartFrame(.35).chambers[tissue]?.lumen.at(-1)?.[selected[2]];
      if (ed && es) flowDirection = normalized(minus(es,ed));
    } else {
      site = plane.section(mean(ring));
      flowDirection = normalized(minus(mean(rings[station-1]),mean(rings[station+1])));
    }
  } else {
    const station = Math.round((rings.length-1)*location);
    const radius = Math.min(3, location > .5 ? 3 : 2);
    const local = rings.map(mean);
    const nearest = local.slice(Math.max(0,station-radius),station+radius+1)
      .reduce((a,b) => Math.abs(plane.distance(a)) < Math.abs(plane.distance(b)) ? a : b);
    const at = local.indexOf(nearest);
    site = plane.section(nearest);
    flowDirection = normalized(minus(local[Math.min(at+1,local.length-1)],local[Math.max(0,at-1)]));
  }
  const gate = add(site,[gateOffset,0]);
  const beam = normalized(gate);
  if (!beam || !inSector(gate,plane)) return {status:'unavailable',reason:'gate-outside-sector'};
  const offsets = spec.mode === 'CW' ? [0] : [-.65,0,.65];
  const tips = offsets.map(offset => add(gate,scale(beam,offset)));
  if (spec.mode !== 'TDI' && !tips.every(tip => containsPoint(pool.lumen,tip) && inSector(tip,plane)))
    return {status:'unavailable',reason:'sample-not-in-visible-lumen',gate};
  // Published practice waveforms retain their authored time and speeds.
  // A finite registered site admits the exercise and the probe sets its sign.
  const corridor = spec.mode === 'CW' ? transverseSection(pool.lumen,plane,gate,beam) : null;
  if (spec.mode === 'CW' && !corridor) return {status:'unavailable',reason:'no-visible-beam-path',gate};
  const visibility = checkAcousticTargets(plane,corridor?.tips ?? tips);
  const measured = {phase,gate,tips,tissue,leaflet,visibility,beamEnds:corridor?.tips,beamLengthMm:corridor?.widthMm};
  if (visibility.status !== 'clear') return {...measured,status:'unavailable',reason:visibility.reason};
  const ray = normalized(minus(plane.world(...gate),plane.origin));
  const projectedGain = ray && flowDirection ? -dot(ray,flowDirection) : 0;
  if (Math.abs(projectedGain) < 1e-3) return {...measured,status:'unavailable',reason:'perpendicular-native-beam'};
  const sourcePolarity = spec.mode === 'TDI' ? 1 : Math.sign(spec.knots.find(([time])=>time===phase)[1]);
  return {...measured,status:'qualified',ray,flowDirection,projectedGain,sourcePolarity,
    sign:Math.sign(gain),practiceProjection:gain};
}
