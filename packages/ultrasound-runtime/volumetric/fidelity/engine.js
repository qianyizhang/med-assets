import {AcousticEngine, assertPayload, fetchBytes} from '../us-engine.js';
import {samples} from '../shaders.js';
import {interrupted, substitute} from './receiver.js';

// An indexed stream carries the exact quantized bytes from the baker. Rebuilding
// the table from floats in JS would change rounding at half-integer values.
export async function decodeDetail(detail, compressed) {
  const cells=detail.dims.reduce((a,b)=>a*b,1);
  const indexed=detail.encoding==='labels-deflate';
  if (!Number.isSafeInteger(cells) || cells<1 || cells>128*1024*1024 ||
      (!indexed && detail.encoding!=='rgba-deflate')) throw Error('Invalid acoustic detail encoding or size');
  const bytes=new Uint8Array(indexed ? cells+1024 : cells*4);
  const reader=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('deflate')).getReader();
  let cursor=0;
  try {
    for (;;) {
      const {value,done}=await reader.read();
      if (done) break;
      bytes.set(value,cursor);
      cursor+=value.length;
    }
  } finally { await reader.cancel(); }
  if (cursor!==bytes.length) throw Error('Incomplete acoustic detail');
  let data=bytes;
  if (indexed) {
    const palette=new Uint32Array(bytes.buffer,0,256);
    const words=new Uint32Array(cells);
    for (let i=0;i<cells;i++) words[i]=palette[bytes[1024+i]];
    data=new Uint8Array(words.buffer);
  }
  await assertPayload(data,detail.sha256,detail.id);
  return {meta:detail,data};
}

export async function loadDetail(detail,url,signal) {
  const bytes=await fetchBytes(url,signal);
  return decodeDetail(detail,bytes);
}

// Specialize once per number of mounted patches. Declare each sampler statically
// for WebGL 2. Opaque cells replace the underlying medium in declaration order.
// Pathology remains the last operation in medium(), including its OFF control.
export function detailShader(count) {
  if (!count) return samples;
  const keys=Array.from({length:count},(_,i)=>'d'+i);
  const declarations=keys.map(k=>`
uniform sampler3D ${k}Field;
uniform vec3 ${k}Origin, ${k}Center, ${k}Pitch, ${k}Dims, ${k}X, ${k}Y, ${k}Z;`).join('');
  const lookups=keys.map(k=>`{
    vec3 q=p-${k}Center;
    vec3 pos=(vec3(dot(q,${k}X),dot(q,${k}Y),dot(q,${k}Z))-${k}Origin)/${k}Pitch+.5;
    if(all(greaterThanEqual(pos,vec3(0))) && all(lessThan(pos,${k}Dims))) {
      int cell=int(round(texelFetch(${k}Field,ivec3(pos),0).a*255.));
      if(cell>0) {
        vec4 rawDetail=texture(${k}Field,pos/${k}Dims);
        vec3 properties=texelFetch(material,ivec2(cell,1),0).rgb;
        vec2 filtered=rawDetail.rb/max(rawDetail.g,.00001);
        m=vec3(properties.r>3.54 ? properties.r : 1.+filtered.x*2.55, properties.g, filtered.y);
        label=cell;
        localStep=${k}Pitch*.75;
      }
    }
  }`).join('\n');
  let src=substitute(samples,'vec4 medium(vec3 p) {',declarations+'\nvec4 sampleField(vec3 p,out vec3 localStep) {\n localStep=spacing*.57;');
  src=substitute(src,'  if (patchLabel != 0) {',lookups+'\n  if (patchLabel != 0) {');
  src=substitute(src,'// Interpolating independent',`
vec4 medium(vec3 p) { vec3 stepSize; return sampleField(p,stepSize); }
// Interpolating independent`);
  src=substitute(src,'vec4 m=medium(p);','vec3 h; vec4 m=sampleField(p,h);');
  return substitute(src,'vec3 h = spacing*.57;','');
}

export class FidelityEngine extends AcousticEngine {
  constructor(canvas) {
    super(canvas);
    this.interruptedReceiver=false;
  }

  installDetails(id,base,skins,pathology,details) {
    const gl=this.gl;
    if (details.length+5>gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS) ||
        details.some(d=>Math.max(...d.meta.dims)>gl.getParameter(gl.MAX_3D_TEXTURE_SIZE))) {
      throw Error('Acoustic detail exceeds GPU limits');
    }
    const tissues=[...base.meta.tissues,...details.flatMap(d=>d.meta.tissues)];
    if (new Set(tissues.map(t=>t.id)).size!==tissues.length) throw Error('Conflicting material IDs');
    const enriched={...base,meta:{...base.meta,tissues}};
    this.install(id,enriched,null,skins,pathology);
    const asset=this.assets.get(id);
    asset.detailTextures={};
    asset.detailUniforms={};
    try {
      if (details.length) {
        const program='detail'+details.length;
        asset.sampleProgram=program;
        this.programs[program]??=this.compile(detailShader(details.length));
      }
      details.forEach((volume,i)=>{
        const {center,origin,spacing,dims,axes}=volume.meta;
        const key='d'+i;
        asset.detailTextures[key+'Field']=this.volumeTexture(volume,gl.LINEAR);
        for (const [suffix,value] of Object.entries({Center:center,Origin:origin,Pitch:spacing,Dims:dims,X:axes[0],Y:axes[1],Z:axes[2]}))
          asset.detailUniforms[key+suffix]=value;
      });
      if(gl.getError()!==gl.NO_ERROR) throw Error('Acoustic texture upload failed');
    } catch(error) {
      this.uninstall(id);
      throw error;
    }
  }

  draw(id,...args) {
    this.drawing=this.assets.get(id);
    try { return super.draw(id,...args); }
    finally { this.drawing=undefined; }
  }

  run(name,target,uniforms,textures) {
    if (name==='display' && this.interruptedReceiver) {
      this.programs.interrupted??=this.compile(interrupted);
      return super.run('interrupted',target,uniforms,textures);
    }
    const a=this.drawing;
    if(name==='samples' && a?.sampleProgram)
      return super.run(a.sampleProgram,target,{...uniforms,...a.detailUniforms},{...textures,...a.detailTextures});
    return super.run(name,target,uniforms,textures);
  }

  uninstall(id) {
    for(const item of Object.values(this.assets.get(id)?.detailTextures??{})) this.gl.deleteTexture(item.tex);
    super.uninstall(id);
  }
}
