import {bodyPoint} from './torso/registration.js';

const LIMIT = 4096;
const NEAR = .001;
const GUARDED_PARTS = ['skin','bones','cartilage'];
const caches = new WeakMap();
const rays = new Map();
const sectors = new Map();
let loaded;
let missing = GUARDED_PARTS;

const vector = (array,index) => [array[index],array[index+1],array[index+2]];
const sub = (a,b) => a.map((value,i) => value-b[i]);
const dot = (a,b) => a.reduce((sum,value,i) => sum+value*b[i],0);
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];

function prepare(part) {
  if (caches.has(part)) return caches.get(part);
  const {positions,indices} = part;
  const faces = Array.from({length:indices.length/3},(_,id) => {
    const a = vector(positions,indices[3*id]*3);
    const b = vector(positions,indices[3*id+1]*3);
    const c = vector(positions,indices[3*id+2]*3);
    return {id,a,e1:sub(b,a),e2:sub(c,a),
      min:a.map((value,i) => Math.min(value,b[i],c[i])),
      max:a.map((value,i) => Math.max(value,b[i],c[i])),
      center:a.map((value,i) => (value+b[i]+c[i])/3)};
  });
  function node(rows) {
    const min = [Infinity,Infinity,Infinity], max = [-Infinity,-Infinity,-Infinity];
    for (const row of rows) for (let i=0;i<3;i++) {
      if (row.min[i]<min[i]) min[i]=row.min[i];
      if (row.max[i]>max[i]) max[i]=row.max[i];
    }
    if (rows.length <= 10) return {min,max,rows};
    const span = sub(max,min);
    const axis = span.indexOf(Math.max(...span));
    rows.sort((a,b) => a.center[axis]-b.center[axis]);
    const split = rows.length >> 1;
    return {min,max,left:node(rows.slice(0,split)),right:node(rows.slice(split))};
  }
  const tree = node(faces);
  caches.set(part,tree);
  return tree;
}

// Only verified packed streams may reach this boundary. Missing skin
// invalidates the seating proof even though it is not an inner obstacle.
export function installChestVisibility(parts) {
  missing = GUARDED_PARTS.filter(id => !parts[id]);
  loaded = missing.length ? undefined : ['bones','cartilage'].map(id => [id,prepare(parts[id])]);
  rays.clear();
  sectors.clear();
}

export function chestVisibilityStatus() {
  return {status:loaded ? 'ready' : 'unavailable',missing:[...missing]};
}

function hitsBox(tree, origin, direction, maximum) {
  let near = NEAR, far = maximum;
  for (let i=0;i<3;i++) {
    if (Math.abs(direction[i]) < 1e-10) {
      if (origin[i] < tree.min[i] || origin[i] > tree.max[i]) return false;
      continue;
    }
    const t1 = (tree.min[i]-origin[i])/direction[i], t2 = (tree.max[i]-origin[i])/direction[i];
    near = Math.max(near,Math.min(t1,t2));
    far = Math.min(far,Math.max(t1,t2));
    if (far < near) return false;
  }
  return true;
}

function triangle(face, origin, direction, cutoff) {
  const crossE2 = cross(direction,face.e2), det = dot(face.e1,crossE2);
  if (Math.abs(det)<1e-10) return null;
  const displacement = sub(origin,face.a);
  const u = dot(displacement,crossE2)/det;
  if (u < -1e-9 || u > 1+1e-9) return null;
  const wedge = cross(displacement,face.e1), v = dot(direction,wedge)/det;
  if (v < -1e-9 || u+v > 1+1e-9) return null;
  const t = dot(face.e2,wedge)/det;
  return t > NEAR && t < cutoff ? {face:face.id,cageMm:t} : null;
}

function firstHit(tree, origin, direction, maximum) {
  if (!hitsBox(tree,origin,direction,maximum)) return null;
  if (tree.rows) {
    let nearest;
    for (const face of tree.rows) {
      const hit = triangle(face,origin,direction,nearest?.cageMm ?? maximum);
      if (hit) nearest = hit;
    }
    return nearest;
  }
  const left = firstHit(tree.left,origin,direction,maximum);
  return firstHit(tree.right,origin,direction,left?.cageMm ?? maximum) ?? left;
}

function targetRay(origin, target) {
  const key = origin.join(',')+'/'+target.join(',');
  if (rays.has(key)) return rays.get(key);
  const start = bodyPoint(origin), end = bodyPoint(target);
  const distance = sub(end,start), targetDepthMm = Math.hypot(...distance);
  const direction = distance.map(value=>value/targetDepthMm);
  let obstruction;
  for (const [part,tree] of loaded) {
    const hit = firstHit(tree,start,direction,obstruction?.cageMm ?? targetDepthMm-.05);
    if (hit) obstruction = {part,...hit,targetDepthMm};
  }
  if (rays.size >= LIMIT) rays.delete(rays.keys().next().value);
  rays.set(key,obstruction);
  return obstruction;
}

export function checkWorldTargets(plane,world) {
  if (!loaded) return {status:'unavailable',reason:'chest-unavailable',missing:[...missing],targets:world.length};
  const vector3 = point => point?.length === 3 && point.every(Number.isFinite);
  if (!vector3(plane.origin) || !world.length || world.some(point => !vector3(point)
    || Math.hypot(...sub(point,plane.origin)) <= NEAR))
    return {status:'unavailable',reason:'no-visible-target',targets:world.length};
  const samples = [];
  for (const [index,target] of world.entries()) {
    const obstruction = targetRay(plane.origin,target);
    if (obstruction) samples.push({index,...obstruction});
  }
  return {status:samples.length ? 'blocked' : 'clear',reason:samples.length ? 'cage-obstructed' : undefined,
    targets:world.length,blocked:samples.length,samples};
}

export function checkAcousticTargets(plane,targets) {
  return checkWorldTargets(plane,targets.map(point=>plane.world(...point)));
}

// Color preview bins the fan once per physical pose. At each pixel use
// the earlier obstacle from the two bracketing beam directions.
export function colorShadow(plane,count=384) {
  if (!loaded) return () => true;
  const key = [plane.id,...plane.origin,...plane.right,...plane.down,plane.depth,plane.halfAngle,count].join('/');
  if (!sectors.has(key)) {
    const shades = new Float64Array(count+1);
    for (let i=0;i<=count;i++) {
      const angle = -plane.halfAngle + 2*plane.halfAngle*i/count;
      shades[i] = targetRay(plane.origin,plane.world(plane.depth*Math.sin(angle),plane.depth*Math.cos(angle)))?.cageMm ?? Infinity;
    }
    if (sectors.size >= 8) sectors.delete(sectors.keys().next().value);
    sectors.set(key,shades);
  }
  const shades = sectors.get(key);
  return (x,y) => {
    const bin = (Math.atan2(x,y)+plane.halfAngle)*count/(2*plane.halfAngle);
    if (bin < 0 || bin > count) return true;
    const first = Math.floor(bin), last = Math.ceil(bin);
    return Math.hypot(x,y) > Math.min(shades[first],shades[last])+.05;
  };
}
