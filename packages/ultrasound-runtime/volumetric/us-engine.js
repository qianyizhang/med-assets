import {ContactSurface,COLS,ROWS} from './contact.js';
import * as source from './shaders.js';
import {angle,cross,scanOrigin,seeded} from './geometry.js';

export const grid = [320,384];
export const breastGrid = [320,448];
// Beam dimensions are in mm, with frequency-scaled coefficients in mm MHz.
const linearReceiver = {
  scatterPerMHz:[4.9/12,8.4/12,4.9/12], lateralShape:[.42*12,0,.00018*12],
  shadowSpread:[.25,.054], clutterProfile:[2.1,.014], specularWeight:1.65,
  axialWidthMHz:.085*12, coherentMix:.81, displayGamma:1.13, referenceAlpha:.48
};
const sectorReceiver = {
  scatterPerMHz:[1.8/4,2.6/4,1.8/4], lateralShape:[.42*4,.0029*4,0],
  shadowSpread:[.40,.032], clutterProfile:[.55,.040], specularWeight:3.4,
  axialWidthMHz:.31*4, coherentMix:.50, displayGamma:1., referenceAlpha:.50
};
export const scanSize = [500,350];
export function receivePreset(breast, realistic=false) {
  if (realistic) return {gain:breast ? 1 : -14, dynamicRange:46, speckleMix:.98};
  return {gain:breast ? -.5 : -15, dynamicRange:47, speckleMix:breast ? .86 : .92};
}
export const defaultConsole = (frequency,breast=false) => ({
  frequency, ...receivePreset(breast), tgc:2*frequency*.48, elevation:6.4, mode:0
});
export function cartesian(pose) {
  const r = pose.lensRadiusMm ?? 0;
  const half = angle(pose.sectorHalfAngleDeg ?? 0);
  const width = r ? 2*(r+pose.fieldDepthMm)*Math.sin(half) : pose.fieldWidthMm;
  const top = r*(Math.cos(half)-1);
  const height = pose.fieldDepthMm-top;
  const scale = Math.max(width/scanSize[0],height/scanSize[1]);
  const w = scale*scanSize[0], h = scale*scanSize[1];
  return [w,top,h,-w/2];
}
export const fetchJson = async (url, signal) => {
  const response = await fetch(url, {signal});
  if (!response.ok) throw new Error(`Missing ${url} (${response.status})`);
  return response.json();
};
export const fetchBytes = async (url, signal) => {
  const response = await fetch(url, {signal});
  if (!response.ok) throw new Error(`Missing ${url} (${response.status})`);
  return new Uint8Array(await response.arrayBuffer());
};
export async function loadVolume(stem, signal) {
  const [meta,data] = await Promise.all([fetchJson(stem+'.json',signal),fetchBytes(stem+'.bin',signal)]);
  if (data.length !== 4*meta.dims.reduce((n,d) => n*d,1)) throw new Error(`Invalid volume size for ${stem}`);
  return {meta,data};
}

export async function assertPayload(bytes, expected, url) {
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const actual = Array.from(hash, n => n.toString(16).padStart(2, '0')).join('');
  if (actual !== expected) throw new Error(`Unexpected payload identity for ${url}`);
}

export async function loadGovernedPatch(entry) {
  const patch = await loadVolume(entry.stem);
  const meta = patch.meta;
  if (meta.id !== entry.id || meta.sourceSha256 !== entry.sha256 ||
      meta.label !== entry.label || meta.dims.join(',') !== '48,48,48') {
    throw new Error(`Unexpected lesion patch metadata for ${entry.id}`);
  }
  await assertPayload(patch.data, meta.sha256, entry.stem);
  return patch;
}

export function lesionScale(size, reference) {
  return size.map((value, axis) => value/reference[axis]);
}

export class AcousticEngine {
  constructor(canvas) {
    [canvas.width,canvas.height] = scanSize;
    this.canvas = canvas;
    const gl = this.gl = canvas.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
    if (!gl) throw new Error('This playground requires WebGL 2.');
    if (!gl.getExtension('EXT_color_buffer_float') || !gl.getExtension('OES_texture_float_linear')) {
      throw new Error('This device requires floating-point WebGL render targets and filtering.');
    }
    this.timer = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    this.renderer = gl.getExtension('WEBGL_debug_renderer_info');
    this.vao = gl.createVertexArray();
    gl.bindVertexArray(this.vao);
    this.programs = Object.fromEntries(['samples','prefix','receivePath','axial','lateral','display'].map(name =>
      [name,this.compile(source[name])]));
    this.targets = new Map();
    this.assets = new Map();
    this.drawCount = 0;
  }

  useGrid(caseId, fine) {
    this.grid = fine ? breastGrid : grid;
    if (this.targets.has(caseId) && this.targets.get(caseId).fine !== fine) this.releaseTargets(caseId);
    if(!this.targets.has(caseId)) {
      // Local contributions and three radix-eight prefix steps are followed
      // by axial and lateral processing.
      this.targets.set(caseId,{fine,local:this.framebuffer(4),
        prefix:[this.framebuffer(1,true),this.framebuffer(1,true)],receive:this.framebuffer(),
        axial:this.framebuffer(),envelope:this.framebuffer(1,true)});
    }
    return this.targets.get(caseId);
  }

  compile(fragment) {
    const gl = this.gl;
    const program = gl.createProgram();
    for (const [type,code] of [[gl.VERTEX_SHADER,source.vertex],[gl.FRAGMENT_SHADER,fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader,code);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program,shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
    return {program,locations:new Map()};
  }

  texture(target,dims,format,type,data,filter,wrap) {
    const gl = this.gl;
    const tex = gl.createTexture();
    gl.bindTexture(target,tex);
    gl.texParameteri(target,gl.TEXTURE_MIN_FILTER,filter);
    gl.texParameteri(target,gl.TEXTURE_MAG_FILTER,filter);
    gl.texParameteri(target,gl.TEXTURE_WRAP_S,wrap);
    gl.texParameteri(target,gl.TEXTURE_WRAP_T,wrap);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
    if (target === gl.TEXTURE_3D) {
      gl.texParameteri(target,gl.TEXTURE_WRAP_R,wrap);
      gl.texImage3D(target,0,format,...dims,0,format === gl.RG16F ? gl.RG : gl.RGBA,type,data);
    } else gl.texImage2D(target,0,format,...dims,0,gl.RGBA,type,data);
    return {tex,target};
  }

  framebuffer(count=1, interpolate=false) {
    const gl = this.gl;
    const buffer = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER,buffer);
    const textures = Array.from({length:count},(_,i) => {
      const t = this.texture(gl.TEXTURE_2D,this.grid,gl.RGBA32F,gl.FLOAT,null,
        interpolate ? gl.LINEAR : gl.NEAREST,gl.CLAMP_TO_EDGE);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0+i,gl.TEXTURE_2D,t.tex,0);
      return t;
    });
    gl.drawBuffers(textures.map((_,i) => gl.COLOR_ATTACHMENT0+i));
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
      throw new Error('WebGL could not initialize the ultrasound render targets.');
    }
    return {buffer,textures};
  }

  volumeTexture(volume,filter) {
    const gl = this.gl;
    return this.texture(gl.TEXTURE_3D,volume.meta.dims,gl.RGBA8,gl.UNSIGNED_BYTE,volume.data,filter,gl.CLAMP_TO_EDGE);
  }

  install(caseId, base, patch, skinMeshes, governedPatches={}, placement=null) {
    this.uninstall(caseId);
    const gl = this.gl;
    const materials = new Float32Array(256*4*4);
    for (let i=0;i<256;i++) {
      materials[4*i] = base.meta.impedanceLut[i];
      materials[4*i+1] = base.meta.attenuationLut[i];
    }
    for (const t of base.meta.tissues) {
      materials.set([t.impedance,t.attenuation,t.scatter,1],4*(256+t.id));
      const rgba = t.color.slice(1).match(/../g).map(x => parseInt(x,16)/255);
      // Diffuse receiver clutter follows the material’s scattering strength.
      const susceptibility=Math.min(1,(t.scatter/.22)**2);
      materials.set([...rgba,susceptibility],4*(768+t.id));
    }
    const fat = base.meta.tissues.find(t => t.id === 2);
    if (fat && base.meta.glandRemap) materials.set([fat.impedance,fat.attenuation,fat.scatter,1],4*(512+7));
    materials.set([.26,.61,.77,-1],4*(768+20));
    const surface=new ContactSurface(skinMeshes);
    const contactTex=this.texture(gl.TEXTURE_2D,[COLS,ROWS],gl.RGBA32F,gl.FLOAT,null,gl.LINEAR,gl.CLAMP_TO_EDGE);
    const lesions = Object.fromEntries(Object.entries(governedPatches).map(([type, volume]) =>
      [type, {volume, tex:this.volumeTexture(volume,gl.LINEAR)}]));
    this.assets.set(caseId,{surface,contactTex,base,patch,lesions,placement,bodyTex:this.volumeTexture(base,gl.LINEAR),
      patchTex:patch ? this.volumeTexture(patch,gl.LINEAR) : null,
      material:this.texture(gl.TEXTURE_2D,[256,4],gl.RGBA32F,gl.FLOAT,materials,gl.NEAREST,gl.CLAMP_TO_EDGE)});
  }

  releaseTargets(caseId) {
    const targets = this.targets.get(caseId);
    if (!targets) return;
    const {local, prefix, receive, axial, envelope} = targets;
    for (const frame of [local, ...prefix, receive, axial, envelope]) {
      this.gl.deleteFramebuffer(frame.buffer);
      for (const texture of frame.textures) this.gl.deleteTexture(texture.tex);
    }
    this.targets.delete(caseId);
  }

  uninstall(caseId) {
    this.releaseTargets(caseId);
    const asset = this.assets.get(caseId);
    if (!asset) return;
    for (const texture of [asset.bodyTex, asset.patchTex, asset.contactTex, asset.material,
      ...Object.values(asset.lesions).map(lesion => lesion.tex)]) {
      if (texture) this.gl.deleteTexture(texture.tex);
    }
    this.assets.delete(caseId);
    this.presentation = this.pathTarget = this.local = this.profile = undefined;
  }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    const gl = this.gl;
    gl.useProgram(null);
    gl.bindVertexArray(null);
    for (const id of this.assets.keys()) this.uninstall(id);
    for (const {program} of Object.values(this.programs)) gl.deleteProgram(program);
    gl.deleteVertexArray(this.vao);
    if (this.scatter) gl.deleteTexture(this.scatter.tex);
  }

  resources() {
    return {regions: this.assets.size, targetSets: this.targets.size, disposed: !!this.disposed};
  }

  setSeed(seed) {
    const gl = this.gl;
    if (this.seed === seed) return;
    this.seed = seed;
    const random = seeded(seed);
    const data = new Float32Array(2*64**3);
    for (let i=0;i<data.length;i+=2) {
      const amplitude = Math.sqrt(-2*Math.log(Math.max(1e-12,random())));
      const phase = random()*2*Math.PI;
      data[i] = amplitude*Math.cos(phase);
      data[i+1] = amplitude*Math.sin(phase);
    }
    if (this.scatter) gl.deleteTexture(this.scatter.tex);
    this.scatter = this.texture(gl.TEXTURE_3D,[64,64,64],gl.RG16F,gl.FLOAT,data,gl.LINEAR,gl.REPEAT);
    this.seedOffset = [random(),random(),random()];
  }

  run(name,target,uniforms,textures={}) {
    const gl = this.gl, {program,locations} = this.programs[name];
    gl.useProgram(program);
    gl.bindFramebuffer(gl.FRAMEBUFFER,target?.buffer ?? null);
    gl.viewport(0,0,...(target ? this.grid : scanSize));
    const location = key => {
      if (!locations.has(key)) locations.set(key,gl.getUniformLocation(program,key));
      return locations.get(key);
    };
    for (const [i,[key,{target,tex}]] of Object.entries(Object.entries(textures))) {
      gl.activeTexture(gl.TEXTURE0 + Number(i));
      gl.bindTexture(target,tex);
      gl.uniform1i(location(key),Number(i));
    }
    for (const [key,value] of Object.entries(uniforms)) {
      const loc = location(key);
      if (Array.isArray(value)) gl[`uniform${value.length}fv`](loc,value);
      else if (['overlay','mode','gland','stride','coupled','patchLabel','transformed'].includes(key)) gl.uniform1i(loc,Number(value));
      else gl.uniform1f(loc,value);
    }
    gl.drawArrays(gl.TRIANGLES,0,3);
  }

  draw(caseId,pose,consoleSettings,lesion={type:0,center:[0,0,0],size:[1,1,1]},{gland=false,fine=false,windowMm,bodyOverride=null}={}) {
    const asset=this.assets.get(caseId);
    const {base,patch,bodyTex,patchTex,material,contactTex}=asset;
    this.setSeed(this.seed ?? 8);
    const governed = asset.lesions[lesion.patchId ?? lesion.type];
    const patchMeta = governed?.volume.meta ?? patch?.meta;
    const axes = asset.placement?.axes ?? [[1,0,0],[0,1,0],[0,0,1]];
    const transformed = Boolean(governed && asset.placement);
    const patchScale = transformed ? lesionScale(lesion.size,asset.placement.referenceSize) : [1,1,1];
    const patchLabel = lesion.type === 5 || governed ? (patchMeta?.label ?? 0) : 0;
    pose=asset.surface.seat(pose);
    const profile=this.profile=asset.surface.profile(pose);
    if(asset.uploadedProfile!==profile) {
      const gl=this.gl;
      gl.bindTexture(gl.TEXTURE_2D,contactTex.tex);
      gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,COLS,ROWS,gl.RGBA,gl.FLOAT,profile.data);
      asset.uploadedProfile=profile;
    }
    const {frequency,elevation,mode,speckleMix,gain,dynamicRange,tgc} = consoleSettings;
    const {local,prefix,receive,axial,envelope}=this.useGrid(caseId,fine && !pose.lensRadiusMm);
    this.local=local;
    const field = {grid:this.grid,depth:pose.fieldDepthMm,aperture:pose.fieldWidthMm,radius:pose.lensRadiusMm??0,
      halfAngle:angle(pose.sectorHalfAngleDeg??0),...(pose.lensRadiusMm>0 ? sectorReceiver : linearReceiver)};
    this.run('samples',local,{...field,origin:base.meta.origin,spacing:base.meta.spacing,dims:base.meta.dims,
      patchOrigin:patchMeta?.origin ?? [0,0,0],patchSpacing:patchMeta?.spacing ?? [1,1,1],patchDims:patchMeta?.dims ?? [1,1,1],
      patchAxisX:axes[0],patchAxisY:axes[1],patchAxisZ:axes[2],patchScale,patchLabel,transformed,
      contact:scanOrigin(pose),beam:pose.beam,width:pose.width,elevation:cross(pose.beam,pose.width),frequency,
      thickness:elevation,gelMm:profile.film,loadedMm:profile.loaded,coupled:profile.apertureFraction>0,overlay:lesion.type,lesionCenter:lesion.center,
      lesionSize:lesion.size,seedOffset:this.seedOffset,gland},{contactMap:contactTex,body:bodyOverride??bodyTex,lesionPatch:governed?.tex??patchTex??bodyTex,scatter:this.scatter,material});
    let path = local.textures[0];
    for(let stride=1,i=0;stride<this.grid[1];stride*=8,i++) {
      const target = prefix[i%2];
      this.run('prefix',target,{stride},{source:path});
      path = target.textures[0];
      this.pathTarget = target;
    }
    this.run('receivePath',receive,{...field,frequency,tgc},{path});
    this.run('axial',axial,{...field,frequency},{echo0:local.textures[1],echo1:local.textures[2],path:receive.textures[0]});
    this.run('lateral',envelope,{...field,frequency,speckleMix},{source:axial.textures[0]});
    this.presentation={uniforms:{...field,outputSize:scanSize,cart:windowMm ?? cartesian(pose),gain,dynamicRange,tgc,frequency,
      contact:scanOrigin(pose),beam:pose.beam,width:pose.width,seedOffset:this.seedOffset,
      referenceAlpha:field.referenceAlpha},textures:{envelope:envelope.textures[0],path,scatter:this.scatter,
      registered:this.local.textures[3],material}};
    this.present(mode);
    this.drawCount++;
    return pose;
  }

  present(mode) {
    this.run('display',null,{...this.presentation.uniforms,mode},this.presentation.textures);
  }

  floatRead(target,index) {
    const gl = this.gl;
    const data = new Float32Array(this.grid[0]*this.grid[1]*4);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER,target.buffer);
    gl.readBuffer(gl.COLOR_ATTACHMENT0+index);
    gl.readPixels(0,0,...this.grid,gl.RGBA,gl.FLOAT,data);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER,null);
    return data;
  }

  readPaths() { return this.floatRead(this.pathTarget,0); }
  readRegistration() { return this.floatRead(this.local,3); }

  readImage() {
    const gl = this.gl;
    const data = new Uint8Array(scanSize[0]*scanSize[1]*4);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER,null);
    gl.readPixels(0,0,...scanSize,gl.RGBA,gl.UNSIGNED_BYTE,data);
    return data;
  }

  async benchmark(draw,frames=40) {
    const gl = this.gl, ext = this.timer;
    const renderer = gl.getParameter(this.renderer?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER);
    const context = {renderer,viewport:[innerWidth,innerHeight],devicePixelRatio,grid:this.grid,scanSize,elevationSamples:3};
    if (!ext || /swiftshader|llvmpipe|software/i.test(renderer)) return {...context, status:'unverified',reason:'Hardware timer unavailable'};
    for (let i=0;i<12;i++) draw();
    gl.finish();
    const queries = [];
    try {
    for (let i=0;i<frames && !this.disposed;i++) {
      const q = gl.createQuery();
      queries.push(q);
      gl.beginQuery(ext.TIME_ELAPSED_EXT,q);
      try { draw(); } finally { gl.endQuery(ext.TIME_ELAPSED_EXT); }
      await new Promise(requestAnimationFrame);
    }
    const deadline = performance.now()+4000;
    while (queries.some(q => !gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)) && performance.now()<deadline) {
      await new Promise(requestAnimationFrame);
    }
    const disjoint = gl.getParameter(ext.GPU_DISJOINT_EXT);
    const times = queries.filter(q => !disjoint && gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE))
      .map(q => gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6).sort((a,b) => a-b);
    const p50=times[Math.ceil(times.length*.5)-1],p95=times[Math.ceil(times.length*.95)-1];
    return {...context, samples:times.length, disjoint,p50,p95,times,
      status:times.length<frames ? 'unverified' : p95<4 ? 'passed' : 'failed'};
    } finally {
      for (const query of queries) gl.deleteQuery(query);
    }
  }
}
