// Patient-space contact model. Distances are mm along each linear or curved ray.
import {add,angle,clamp,cross,dot,scale,scanOrigin,sub,unit} from './geometry.js';

export const GEL_MM=.35;   // Direct-contact teaching preset, not a clinical thickness standard.
export const GEL_ID=20;
export const COLS=81, ROWS=9, HALF_ELEVATION=8;
export const gelThickness=pressure=>GEL_MM-.10*clamp(pressure/9,0,1);
export const loadedLayer=pressure=>3*(.98-.24*clamp(pressure/9,0,1));
// Spread the indentation over the loaded tissue column. A short relaxation
// interval concentrates the displacement at cyst depth and flattens the lumen.
const relaxationMm=36;
const settle=(entry,film,loaded)=>Math.max(entry+3,film+loaded)+relaxationMm+1.3*Math.abs(entry-film);
export function imageDepth(native,entry,film,loaded) {
  const anchorDepth=settle(entry,film,loaded);
  if(native>=anchorDepth) return native;
  if(native<=entry+3) return film+(native-entry)*loaded/3;
  return film+loaded+(native-entry-3)*(anchorDepth-film-loaded)/(anchorDepth-entry-3);
}
export function nativeDepth(depth,entry,film,loaded) {
  const anchorDepth=settle(entry,film,loaded);
  if(depth>=anchorDepth) return depth;
  if(depth<=film+loaded) return entry+(depth-film)*3/loaded;
  return entry+3+(depth-film-loaded)*(anchorDepth-entry-3)/(anchorDepth-film-loaded);
}

function intersectsBox(min, max, origin, direction, near, far) {
  for (let axis = 0; axis < 3; axis++) {
    if (Math.abs(direction[axis]) < 1e-12) {
      if (origin[axis] < min[axis] || origin[axis] > max[axis]) return false;
    } else {
      const a = (min[axis] - origin[axis]) / direction[axis];
      const b = (max[axis] - origin[axis]) / direction[axis];
      near = Math.max(near, Math.min(a, b));
      far = Math.min(far, Math.max(a, b));
      if (near > far) return false;
    }
  }
  return true;
}

function skinIndex(geometry) {
  const positions = geometry.positions ?? geometry.attributes.position.array;
  const indices = geometry.indices ?? geometry.index.array;
  const point = index => [positions[3 * index], positions[3 * index + 1], positions[3 * index + 2]];
  const triangles = [];
  for (let i = 0; i < indices.length; i += 3) {
    const a = point(indices[i]), b = point(indices[i + 1]), c = point(indices[i + 2]);
    const ab = sub(b, a), ac = sub(c, a);
    const normal = unit(cross(ab, ac));
    if (!normal.every(Number.isFinite)) continue;
    triangles.push({
      a, ab, ac, normal,
      min: a.map((v, axis) => Math.min(v, b[axis], c[axis])),
      max: a.map((v, axis) => Math.max(v, b[axis], c[axis])),
    });
  }
  function build(items) {
    const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
    for (const triangle of items) {
      for (let axis = 0; axis < 3; axis++) {
        min[axis] = Math.min(min[axis], triangle.min[axis]);
        max[axis] = Math.max(max[axis], triangle.max[axis]);
      }
    }
    if (items.length <= 12) return {min, max, items};
    const span = sub(max, min), axis = span.indexOf(Math.max(...span));
    items.sort((a, b) => a.min[axis] + a.max[axis] - b.min[axis] - b.max[axis]);
    const middle = items.length >> 1;
    return {min, max, left: build(items.slice(0, middle)), right: build(items.slice(middle))};
  }
  const tree = build(triangles);
  return (origin, direction, near, result) => {
    function visit(node) {
      if (!intersectsBox(node.min, node.max, origin, direction, near, result.distance)) return;
      if (!node.items) {
        visit(node.left);
        visit(node.right);
        return;
      }
      for (const {a, ab, ac, normal} of node.items) {
        const perpendicular = cross(direction, ac);
        const determinant = dot(ab, perpendicular);
        if (Math.abs(determinant) < 1e-12) continue;
        const delta = sub(origin, a);
        const u = dot(delta, perpendicular) / determinant;
        if (u < 0 || u > 1) continue;
        const tangent = cross(delta, ab);
        const v = dot(direction, tangent) / determinant;
        if (v < 0 || u + v > 1) continue;
        const distance = dot(ac, tangent) / determinant;
        if (distance < near || distance >= result.distance) continue;
        const incidence = dot(normal, direction);
        result.distance = distance;
        result.cosine = Math.abs(incidence);
        result.normal = incidence > 0 ? scale(normal, -1) : normal;
      }
    }
    if (triangles.length) visit(tree);
  };
}

export class ContactSurface {
  constructor(meshes) {
    this.intersections = meshes.map(skinIndex);
  }

  nearest(origin, direction, near, far) {
    const result = {distance: far, cosine: 0, normal: null};
    for (const first of this.intersections) first(origin, direction, near, result);
    return result;
  }

  hit(origin, direction, near = 0, far = Infinity) {
    const ray = unit(direction);
    const {distance, normal} = this.nearest(origin, ray, near, far);
    return normal ? {contact: add(origin, scale(ray, distance)), normal, distance} : null;
  }

  // Advance the rigid face to load the footprint. Never pull a separated
  // resting surface forward to manufacture contact. Very oblique edges may lift.
  seat(pose) {
    if(Number.isFinite(pose.seatingMm)) return pose;
    const unloaded={...pose,compression:0,gelFilmMm:GEL_MM,seatingMm:0};
    if(!pose.valid || pose.free) return {...pose,seatingMm:0};
    const key=[...pose.contact,...pose.beam,...pose.width,pose.fieldWidthMm,pose.lensRadiusMm,pose.sectorHalfAngleDeg].join('/');
    if(key!==this.fitKey) {
      const r=pose.lensRadiusMm??0, half=angle(pose.sectorHalfAngleDeg??0);
      const {beam,width}=pose, elev=cross(beam,width);
      const anchor=scanOrigin(unloaded);
      // This is a bounded teaching-model travel, not a prescribed clinical pressure.
      const maxTravel=16;
      let travel=0;
      for(let pass=0;pass<(r?3:1);pass++) {
        let need=0;
        for(let i=0;i<=32;i++) {
          const u=i/16-1,theta=u*half;
          const direction=add(scale(beam,Math.cos(theta)),scale(width,Math.sin(theta)));
          const edge=r ? scale(sub(direction,beam),r) : scale(width,u*pose.fieldWidthMm*.5);
          const face=add(add(anchor,scale(beam,travel)),edge);
          // Seat the imaging line of the linear array. The independently
          // sampled elevation planes may have partial coupling at light load.
          for(const e of (r ? [-2.5,0,2.5] : [0])) {
            const origin=add(face,scale(elev,e));
            const result=this.nearest(origin,direction,-40,40);
            if(result.normal) need=Math.max(need,(result.distance-GEL_MM)*Math.cos(theta));
          }
        }
        if(need<.05 || travel>=maxTravel) break;
        travel=Math.min(maxTravel,travel+need+.15);
      }
      this.fitKey=key;this.fitTravel=travel;
    }
    return {...pose,seatingMm:this.fitTravel};
  }

  profile(pose) {
    const face=scanOrigin(pose), r=pose.lensRadiusMm??0, half=angle(pose.sectorHalfAngleDeg??0);
    const film=gelThickness(pose.compression??0), loaded=loadedLayer(pose.compression??0);
    const key=[...face,...pose.beam,...pose.width,r,half,pose.fieldWidthMm,loaded,pose.valid,!!pose.free,pose.facesBody].join('/');
    if(key===this.lastKey) return this.last;
    const data=new Float32Array(COLS*ROWS*4);
    const {beam,width}=pose;
    const elev=cross(beam,width);
    // Stop before the curved array's virtual apex. Bound the local tissue
    // displacement; unsupported elements transmit no signal to deeper tissue.
    const behind=48, ahead=35;
    for(let i=0;(pose.valid || (pose.free && pose.facesBody)) && i<COLS;i++) {
      const u=2*i/(COLS-1)-1, theta=u*half;
      const direction=add(scale(beam,Math.cos(theta)),scale(width,Math.sin(theta)));
      const edge=r ? scale(sub(direction,beam),r) : scale(width,u*pose.fieldWidthMm*.5);
      const base=add(face,edge);
      for(let j=0;j<ROWS;j++) {
        const e=HALF_ELEVATION*(2*j/(ROWS-1)-1);
        const result=this.nearest(add(base,scale(elev,e)),direction,-behind,ahead);
        const entry=result.distance;
        if(!result.normal || entry>film+.10 || entry< -40) continue;
        const idx=4*(i+j*COLS);
        data[idx]=entry;
        data[idx+1]=1;
        data[idx+2]=result.cosine;
      }
    }
    let contacts=0;
    for(let i=0;i<COLS;i++) contacts+=data[4*(i+((ROWS-1)/2)*COLS)+1];
    this.lastKey=key;
    return this.last={data,film,loaded,apertureFraction:contacts/COLS};
  }
}

export function entryAt(profile,u,e) {
  const x=clamp((u+1)*.5*(COLS-1),0,COLS-1), y=clamp((e/HALF_ELEVATION+1)*.5*(ROWS-1),0,ROWS-1);
  const x0=Math.floor(x),y0=Math.floor(y),x1=Math.min(x0+1,COLS-1),y1=Math.min(y0+1,ROWS-1);
  let entry=0,valid=0;
  for(const [row,wy] of [[y0,1-y+y0],[y1,y-y0]]) for(const [col,wx] of [[x0,1-x+x0],[x1,x-x0]]) {
    const i=4*(row*COLS+col); entry+=wx*wy*profile.data[i]; valid+=wx*wy*profile.data[i+1];
  }
  return valid>.999 ? entry : NaN;
}

export const contactGLSL=`
uniform sampler2D contactMap;
uniform float gelMm, loadedMm;
vec3 skinEntry(float u,float e) {
  vec2 f=clamp(vec2(u,e/${HALF_ELEVATION.toFixed(1)})*.5+.5,0.,1.);
  vec2 n=vec2(textureSize(contactMap,0));
  return texture(contactMap,(.5+f*(n-1.))/n).rgb;
}
float fixedRange(float s) {return max(s+3.,gelMm+loadedMm)+${relaxationMm.toFixed(1)}+1.3*abs(s-gelMm);}
float restDepth(float d,float s) {
  float anchorDepth=fixedRange(s);
  if(d>=anchorDepth) return d;
  if(d<=gelMm+loadedMm) return s+(d-gelMm)*3./loadedMm;
  return s+3.+(d-gelMm-loadedMm)*(anchorDepth-s-3.)/(anchorDepth-gelMm-loadedMm);
}
float seatedDepth(float d,float s) {
  float anchorDepth=fixedRange(s);
  if(d>=anchorDepth) return d;
  if(d<=s+3.) return gelMm+(d-s)*loadedMm/3.;
  return gelMm+loadedMm+(d-s-3.)*(anchorDepth-gelMm-loadedMm)/(anchorDepth-s-3.);
}
`;
