import {COLS,ROWS,contactGLSL} from './contact.js';
import {add,clamp,cross,point,scale,scanOrigin} from './geometry.js';

function inclusionGeometry(T,type) {
  const geometry=new T.SphereGeometry(1,48,28);
  const position=geometry.getAttribute('position');
  const edge=(x,y,z)=>{
    const radius=Math.hypot(x,y,z)-1;
    if(type===4) return Math.max(radius,Math.abs((x+y+.7*z)/Math.sqrt(2.49))-.89);
    return radius;
  };
  for(let i=0;i<position.count;i++) {
    const x=position.getX(i),y=position.getY(i),z=position.getZ(i);
    let lo=0,hi=1.35;
    for(let j=0;j<16;j++) {
      const middle=(lo+hi)/2;
      if(edge(x*middle,y*middle,z*middle)>0) hi=middle;
      else lo=middle;
    }
    position.setXYZ(i,x*lo,y*lo,z*lo);
  }
  geometry.computeVertexNormals();
  return geometry;
}

// Move the registered anatomy into the same loaded coordinates used by B-mode.
// Fade the displacement outside the footprint; retain the resting meshes for picking.
const deformGLSL=contactGLSL+`
uniform vec3 faceOrigin,faceBeam,faceWidth,faceElevation;
uniform float faceRadius,faceAngle,faceAperture;
vec3 loadedPosition(vec3 rest) {
  vec3 v=rest-faceOrigin;
  float x=dot(v,faceWidth), y=dot(v,faceBeam), e=dot(v,faceElevation);
  float theta=faceRadius>0. ? atan(x,y+faceRadius) : 0.;
  float u=faceRadius>0. ? theta/faceAngle : 2.*x/faceAperture;
  float depth=faceRadius>0. ? length(vec2(x,y+faceRadius))-faceRadius : y;
  float blend=(1.-smoothstep(1.,1.35,abs(u)))*(1.-smoothstep(6.,12.,abs(e)));
  if(blend<=0.) return rest;
  vec3 surface=skinEntry(u,e);
  if(surface.y<.01) return rest;
  float entry=surface.x/surface.y;
  blend*=smoothstep(0.,1.,surface.y)*smoothstep(-12.,-1.,depth-entry);
  vec3 dir=faceBeam*cos(theta)+faceWidth*sin(theta);
  return rest+dir*blend*(seatedDepth(depth,entry)-depth);
}`;
const colors = {
  torso:'#bba390',fat:'#c69b55',fatReference:'#cdaf83',nipple:'#e88b91',areola:'#e6a097',
  ducts:'#b5cfeb',muscle:'#976b77',wall:'#80986b',ribs:'#dfc8ad',liver:'#a86752',
  bile:'#61b79e',portal:'#75add9',aorta:'#e38779',ivc:'#719bc4',kidney:'#aa7b9a',target:'#a4f8e1'
};

function bufferGeometry(T, {positions, indices}) {
  const mesh = new T.BufferGeometry();
  mesh.setAttribute('position', new T.BufferAttribute(positions, 3));
  mesh.setIndex(new T.BufferAttribute(indices, 1));
  mesh.computeVertexNormals();
  mesh.computeBoundingSphere();
  return mesh;
}

function disposeObject(object) {
  object.traverse(child => {
    child.geometry?.dispose();
    child.material?.dispose();
  });
  object.removeFromParent();
}

export class AnatomyScene {
  constructor(T,canvas,onDrag) {
    this.T=T;
    this.listeners=new AbortController();
    this.canvas=canvas;
    this.onDrag=onDrag;
    this.scene = new T.Scene();
    this.scene.background = new T.Color('#172538');
    this.camera = new T.PerspectiveCamera(37,1,.1,1600);
    this.camera.up.set(0,0,1);
    this.renderer = new T.WebGLRenderer({canvas,antialias:true,alpha:false});
    this.renderer.setPixelRatio(Math.min(2,devicePixelRatio));
    this.scene.add(new T.HemisphereLight('#dce8ff','#705457',2.15));
    const key = new T.DirectionalLight('#fff4dd',2.2);
    key.position.set(100,900,1400);
    this.scene.add(key);
    this.target = [0,0,0];
    this.groups = new Map();
    this.contactTexture=new T.DataTexture(new Float32Array(COLS*ROWS*4),COLS,ROWS,T.RGBAFormat,T.FloatType);
    this.contactTexture.minFilter=this.contactTexture.magFilter=T.LinearFilter;
    this.contactTexture.needsUpdate=true;
    this.contactUniforms=Object.fromEntries(Object.entries({
      contactMap:this.contactTexture,gelMm:.35,loadedMm:3,faceOrigin:new T.Vector3(),
      faceWidth:new T.Vector3(),faceBeam:new T.Vector3(),faceElevation:new T.Vector3(),
      faceRadius:0,faceAngle:0,faceAperture:40
    }).map(([key,value])=>[key,{value}]));
    this.probe = new T.Group();
    this.probeMaterial = new T.MeshStandardMaterial({color:'#dce9e9',roughness:.32});
    this.lensMaterial = new T.MeshStandardMaterial({color:'#26beaa',roughness:.53});
    this.scene.add(this.probe);
    this.raycaster = new T.Raycaster();
    this.wedgeGeometry = new T.BufferGeometry();
    this.wedge = new T.Mesh(this.wedgeGeometry,new T.MeshBasicMaterial({side:T.DoubleSide,
      vertexColors:true,opacity:.47,transparent:true,depthWrite:false}));
    this.wedge.renderOrder = 4;
    this.scene.add(this.wedge);
    this.outline = new T.Line(new T.BufferGeometry(),new T.LineBasicMaterial({color:'#89e2d2', transparent:true,opacity:.8, depthWrite:false}));
    this.outline.renderOrder = 5;
    this.scene.add(this.outline);
    this.observer = new ResizeObserver(() => this.draw());
    this.observer.observe(canvas);
    this.interactions();
  }

  contactMaterial(material) {
    material.onBeforeCompile=shader=>{
      Object.assign(shader.uniforms,this.contactUniforms);
      shader.vertexShader=deformGLSL+'\n'+shader.vertexShader.replace('#include <begin_vertex>',
        'vec3 transformed=(inverse(modelMatrix)*vec4(loadedPosition((modelMatrix*vec4(position,1.)).xyz),1.)).xyz;');
    };
    return material;
  }

  loadContact(pose,profile) {
    if(this.shownProfile!==profile) {
      this.contactTexture.image.data=profile.data;
      this.contactTexture.needsUpdate=true;
      this.shownProfile=profile;
    }
    const u=this.contactUniforms;
    u.faceOrigin.value.fromArray(scanOrigin(pose)); u.faceBeam.value.fromArray(pose.beam);
    u.faceWidth.value.fromArray(pose.width); u.faceElevation.value.fromArray(cross(pose.beam,pose.width));
    u.faceRadius.value=pose.lensRadiusMm??0; u.faceAngle.value=(pose.sectorHalfAngleDeg??0)*Math.PI/180;
    u.faceAperture.value=pose.fieldWidthMm; u.gelMm.value=profile.film; u.loadedMm.value=profile.loaded;
  }
  install(id, meshes, surface, cameraCenter, cameraDistance) {
    this.uninstallRegion(id);
    const T = this.T;
    const group = new T.Group();
    const objects = [];
    for (const entry of meshes) {
      const geometry = bufferGeometry(T,entry);
      const opacity = entry.role === 'torso' ? .18 : .72;
      const material = new T.MeshStandardMaterial({
        color:entry.color ?? colors[entry.role] ?? '#b5b4ab', transparent:opacity<1,
        opacity, side:T.DoubleSide, roughness:.72, depthWrite:false
      });
      const mesh = new T.Mesh(geometry,this.contactMaterial(material));
      mesh.renderOrder = entry.role === 'torso' ? 3 : 0;
      objects.push({mesh,patchId:entry.patchId});
      group.add(mesh);
    }
    this.groups.set(id,{group,objects,surface,cameraCenter,cameraDistance});
  }

  select(id) {
    this.groups.get(this.active)?.group.removeFromParent();
    this.active=id;
    const {group,surface,cameraCenter,cameraDistance}=this.groups.get(id);
    this.scene.add(group);
    this.skin=surface;
    this.target=cameraCenter;
    this.yaw=.17;
    this.pitch=.27;
    this.distance=cameraDistance;
    this.draw();
  }

  uninstallRegion(id) {
    const region=this.groups.get(id);
    if (!region) return;
    disposeObject(region.group);
    this.groups.delete(id);
    if (this.active===id) {
      this.active=null;
      this.skin=null;
      this.analyticTarget=null;
    }
  }

  dispose() {
    this.listeners.abort();
    this.observer.disconnect();
    for (const id of this.groups.keys()) this.uninstallRegion(id);
    disposeObject(this.probe);
    disposeObject(this.wedge);
    disposeObject(this.outline);
    this.probeMaterial.dispose();
    this.lensMaterial.dispose();
    this.contactTexture.dispose();
    this.renderer.dispose();
  }

  vector(coordinates) { return new this.T.Vector3(...coordinates); }

  aim(pose,site) {
    this.target=add(scale(site,.57),scale(pose.contact,.43));
    this.draw();
  }

  skinHit(origin,direction,near=0,far=Infinity) {
    return this.skin.hit(origin,direction,near,far);
  }

  atPointer(event) {
    const T=this.T;
    const rect=this.canvas.getBoundingClientRect();
    this.raycaster.setFromCamera(new T.Vector2(2*(event.clientX-rect.left)/rect.width-1,
      1-2*(event.clientY-rect.top)/rect.height),this.camera);
    const {origin,direction}=this.raycaster.ray;
    return this.skinHit(origin.toArray(),direction.toArray());
  }

  interactions() {
    const canvas=this.canvas;
    const signal=this.listeners.signal;
    const listen=(type,callback,options={}) => canvas.addEventListener(type,callback,{...options,signal});
    listen('contextmenu',event => event.preventDefault());
    listen('pointerdown',event => {
      if(!this.active || this.drag) return;
      const action=event.button===2 || event.altKey ? 'orbit' :
        event.button===1 || event.shiftKey ? 'pan' : 'probe';
      this.drag={action,id:event.pointerId,last:[event.clientX,event.clientY]};
      canvas.setPointerCapture(event.pointerId);
      if(action==='probe') {
        const hit=this.atPointer(event);
        if(hit) this.onDrag(hit);
      }
    });
    listen('pointermove',event => {
      if(!this.drag || this.drag.id!==event.pointerId) return;
      const [x,y]=this.drag.last, dx=event.clientX-x, dy=event.clientY-y;
      this.drag.last=[event.clientX,event.clientY];
      if(this.drag.action==='orbit') {
        this.yaw-=dx*.009;
        this.pitch=clamp(this.pitch+dy*.008,-1.45,1.45);
        this.draw();
      } else if(this.drag.action==='pan') {
        const m=this.camera.matrixWorld.elements;
        const amount=this.distance/canvas.clientHeight*.65;
        this.target=add(this.target,scale(add(scale(m.slice(0,3),-dx),scale(m.slice(4,7),dy)),amount));
        this.draw();
      } else {
        const hit=this.atPointer(event);
        if(hit) this.onDrag(hit);
      }
    });
    for(const type of ['pointerup','pointercancel','lostpointercapture']) {
      listen(type,event => {
        if(this.drag?.id===event.pointerId) this.drag=null;
      });
    }
    listen('wheel',event => {
      if(!this.active) return;
      event.preventDefault();
      this.distance=clamp(this.distance*Math.exp(event.deltaY*.001),24,1000);
      this.draw();
    },{passive:false});
  }

  gelFilm(elevationWidth) {
    const T=this.T;
    // The clear outer film face follows the true lens arc. Its separation from
    // the lens is the same physical value used by the acoustic kernel.
    const geometry=new T.PlaneGeometry(2,2,48,4);
    const material=new T.ShaderMaterial({
      transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:this.contactUniforms,
      vertexShader:contactGLSL+`
        uniform float faceRadius,faceAngle,faceAperture;
        varying vec2 contactUV;
        void main(){
          float u=position.x, e=position.y*${(elevationWidth/2).toFixed(4)};
          float theta=u*faceAngle;
          vec2 q=faceRadius>0.?vec2((faceRadius+gelMm)*sin(theta),(faceRadius+gelMm)*cos(theta)-faceRadius)
                             :vec2(u*faceAperture*.5,gelMm);
          contactUV=vec2(u,e);
          gl_Position=projectionMatrix*modelViewMatrix*vec4(q,-e,1.);
        }`,
      fragmentShader:contactGLSL+`
        varying vec2 contactUV;
        void main(){
          if(skinEntry(contactUV.x,contactUV.y).y<.999) discard;
          gl_FragColor=vec4(.72,.91,.94,.30);
        }`
    });
    const mesh=new T.Mesh(geometry,material);
    mesh.frustumCulled=false;
    mesh.renderOrder=4;
    return mesh;
  }

  updateProbe(pose) {
    const T=this.T;
    const width=pose.lensRadiusMm ? 2*pose.lensRadiusMm*Math.sin(pose.sectorHalfAngleDeg*Math.PI/180) : pose.fieldWidthMm;
    const height=pose.lensRadiusMm ? 20 : 8;
    const key=[width,height,pose.lensRadiusMm].join('/');
    if(key!==this.lastProbeField) {
      this.lastProbeField=key;
      for(const child of [...this.probe.children]) {
        this.probe.remove(child);
        child.geometry.dispose();
        if(child.material.isShaderMaterial) child.material.dispose();
      }
      this.probe.add(this.gelFilm(height*(pose.lensRadiusMm ? .61 : .66)));
      const housing=new T.Mesh(new T.BoxGeometry(width,height,height*.66),this.probeMaterial);
      housing.position.y=-height*.65;
      this.probe.add(housing);
      const handle=new T.Mesh(new T.CylinderGeometry(height*.30,height*.40,height*1.3,16),this.probeMaterial);
      handle.position.y=-height*1.38;
      this.probe.add(handle);
      if(pose.lensRadiusMm) {
        const shape=new T.Shape();
        const radius=pose.lensRadiusMm;
        const half=pose.sectorHalfAngleDeg*Math.PI/180;
        shape.moveTo(-width/2,-height*.49);
        for(let i=0;i<=32;i++) {
          const theta=-half+2*half*i/32;
          shape.lineTo(radius*Math.sin(theta),radius*(Math.cos(theta)-1));
        }
        shape.lineTo(width/2,-height*.49);
        const lens=new T.Mesh(new T.ExtrudeGeometry(shape,{depth:height*.61,bevelEnabled:false}),this.lensMaterial);
        lens.position.z=-height*.305;
        this.probe.add(lens);
      } else {
        const lens=new T.Mesh(new T.BoxGeometry(width,4,height*.66),this.lensMaterial);
        lens.position.y=-2;
        this.probe.add(lens);
      }
    }
    this.probe.position.copy(this.vector(scanOrigin(pose)));
    this.probe.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(this.vector(pose.width),this.vector(pose.beam),this.vector(cross(pose.width,pose.beam))));
  }

  updateWedge(pose,visibilityAt) {
    const T=this.T;
    const width=32,depth=20,xyz=[],colors=[],indices=[];
    const dark=new T.Color('#ef9c3d'), clear=new T.Color('#4fbaad');
    for(let j=0;j<=depth;j++) {
      for(let i=0;i<=width;i++) {
        const u=2*i/width-1,d=pose.fieldDepthMm*j/depth;
        xyz.push(...point(pose,u,d));
        const c=dark.clone().lerp(clear,visibilityAt(u,d));
        colors.push(c.r,c.g,c.b);
        if(i<width && j<depth) {
          const a=j*(width+1)+i;
          indices.push(a,a+1,a+width+1,a+1,a+width+2,a+width+1);
        }
      }
    }
    this.wedgeGeometry.dispose();
    this.wedgeGeometry.setAttribute('position',new T.Float32BufferAttribute(xyz,3));
    this.wedgeGeometry.setAttribute('color',new T.Float32BufferAttribute(colors,3));
    this.wedgeGeometry.setIndex(indices);
    this.wedgeGeometry.computeBoundingSphere();
    const edge=[point(pose,-1,0),point(pose,-1,pose.fieldDepthMm)];
    for(let i=1;i<=width;i++) edge.push(point(pose,2*i/width-1,pose.fieldDepthMm));
    edge.push(point(pose,1,0));
    this.outline.geometry.setFromPoints(edge.map(point => this.vector(point)));
    this.outline.geometry.computeBoundingSphere();
  }

  update(pose,profile,lesion,visibilityAt=()=>1) {
    const T=this.T;
    this.loadContact(pose,profile);
    this.updateProbe(pose);
    const {objects,group}=this.groups.get(this.active);
    for (const {mesh,patchId} of objects) mesh.visible=!patchId || patchId===lesion.patchId;
    if (lesion.type===4 || lesion.type===6) {
      if (!this.analyticTarget || this.analyticType!==lesion.type) {
        if (this.analyticTarget) disposeObject(this.analyticTarget);
        this.analyticTarget=new T.Mesh(inclusionGeometry(T,lesion.type),
          this.contactMaterial(new T.MeshStandardMaterial({color:'#88e2cf',transparent:true,opacity:.8,depthWrite:false})));
        this.analyticType=lesion.type;
        group.add(this.analyticTarget);
      }
      this.analyticTarget.position.copy(this.vector(lesion.center));
      this.analyticTarget.scale.copy(this.vector(lesion.size));
      this.analyticTarget.visible=true;
    } else if (this.analyticTarget) this.analyticTarget.visible=false;
    this.updateWedge(pose,visibilityAt);
    this.draw();
  }

  draw() {
    const width=this.canvas.clientWidth,height=this.canvas.clientHeight;
    if(!width || !height) return;
    if(width!==this.lastWidth || height!==this.lastHeight) {
      this.lastWidth=width;
      this.lastHeight=height;
      this.renderer.setSize(width,height,false);
      this.camera.aspect=width/height;
      this.camera.updateProjectionMatrix();
    }
    const c=Math.cos(this.pitch);
    this.camera.position.copy(this.vector(add(this.target,scale([Math.sin(this.yaw)*c,Math.cos(this.yaw)*c,Math.sin(this.pitch)],this.distance))));
    this.camera.lookAt(this.vector(this.target));
    this.renderer.render(this.scene,this.camera);
  }
}
