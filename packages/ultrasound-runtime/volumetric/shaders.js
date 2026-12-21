import {contactGLSL} from './contact.js';
export const vertex = `#version 300 es
void main() {
  vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  gl_Position = vec4(p*2.0-1.0,0,1);
}`;
const header = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler3D;
`;
const field = `
// A discontinuity is absorbing for the direct ray over the entire supported field.
const float airLoss=-1e8;
uniform vec2 grid;
uniform float depth, aperture, radius, halfAngle;
uniform vec3 scatterPerMHz, lateralShape;
uniform vec2 shadowSpread, clutterProfile;
uniform float specularWeight, axialWidthMHz, coherentMix, displayGamma, referenceAlpha;
`;
export const samples = header + field + contactGLSL + `
uniform sampler3D body, lesionPatch, scatter;
uniform sampler2D material;
uniform vec3 origin, spacing, dims, patchOrigin, patchSpacing, patchDims;
uniform vec3 contact, beam, width, elevation, lesionCenter, lesionSize, seedOffset;
uniform float frequency, thickness;
uniform int overlay, patchLabel;
uniform bool transformed;
uniform vec3 patchAxisX, patchAxisY, patchAxisZ, patchScale;
uniform bool gland, coupled;
layout(location=0) out vec4 increments;
layout(location=1) out vec4 echo0;
layout(location=2) out vec4 echo1;
layout(location=3) out vec4 registered;

vec4 analytic(vec3 p) {
  vec3 q = (p-lesionCenter)/lesionSize;
  float edge = length(q)-1.;
  if (overlay == 4) edge = max(edge,abs(dot(q,normalize(vec3(1,1,.7))))-.89);
  float alpha = 1.-smoothstep(-.12,.10,edge);
  int label = overlay == 4 ? 16 : 15;
  return vec4(texelFetch(material,ivec2(label,1),0).rgb,alpha);
}

vec4 medium(vec3 p) {
  vec3 uv = (p-origin)/spacing + .5;
  if (any(lessThan(uv,vec3(0))) || any(greaterThanEqual(uv,dims))) return vec4(.0004,12.,0.,0.);
  vec4 raw = texelFetch(body,ivec3(uv),0);
  int label = int(round(raw.a*255.));
  vec3 m = vec3(
    texelFetch(material,ivec2(int(round(raw.r*255.)),0),0).r,
    texelFetch(material,ivec2(int(round(raw.g*255.)),0),0).g,texture(body,uv/dims).b);
  // A material property remap supports disabling an unqualified trial layer.
  vec4 remap = texelFetch(material,ivec2(label,2),0);
  float useRemap = float(!gland)*remap.a;
  m = mix(m,remap.rgb,useRemap);
  label = int(mix(float(label),2.,useRemap));
  if (patchLabel != 0) {
    vec3 q = p-lesionCenter;
    vec3 local = transformed
      ? vec3(dot(q,patchAxisX),dot(q,patchAxisY),dot(q,patchAxisZ))/patchScale
      : p;
    vec3 puv = (local-patchOrigin)/patchSpacing + .5;
    if (all(greaterThanEqual(puv,vec3(0))) && all(lessThan(puv,patchDims))) {
      int targetLabel = int(round(texelFetch(lesionPatch,ivec3(puv),0).a*255.));
      if (patchLabel > 0) {
        float alpha = clamp(texture(lesionPatch,puv/patchDims).a*255./float(patchLabel),0.,1.);
        m = mix(m,texelFetch(material,ivec2(patchLabel,1),0).rgb,alpha);
        if (targetLabel > 0) label = targetLabel;
      } else if (targetLabel > 0) {
        vec4 rawPatch = texelFetch(lesionPatch,ivec3(puv),0);
        m = vec3(texelFetch(material,ivec2(int(round(rawPatch.r*255.)),0),0).r,
          texelFetch(material,ivec2(int(round(rawPatch.g*255.)),0),0).g,rawPatch.b);
        label = targetLabel;
      }
    }
  } else if (overlay == 4 || overlay == 6) {
    vec4 inclusion = analytic(p);
    m = mix(m,inclusion.rgb,inclusion.a);
    if (inclusion.a>.5) label = overlay == 4 ? 16 : 15;
  }
  return vec4(m,float(label));
}

// Interpolating independent complex scatterers varies their variance within a
// texel. Normalize the interpolation weights to keep homogeneous tissue even.
vec2 scatterIQ(vec3 uv) {
  vec3 f = fract(64.*uv-.5);
  vec3 variance = f*f + (1.-f)*(1.-f);
  return texture(scatter,uv).rg*inversesqrt(variance.x*variance.y*variance.z);
}

void samplePlane(vec3 rayFace, vec3 direction, float u, float e, float depthMm, float ds, out float loss, out vec2 iq,
                 out float spec, out float label, out float tissue, out vec2 look) {
  vec3 surface=skinEntry(u,e);
  loss=airLoss; iq=vec2(0.); look=vec2(0.); spec=0.; label=0.; tissue=0.;
  if(surface.y<.999) return; // no continuous coupling path on this element
  float stepMm=10.*ds;
  float filmPath=clamp(gelMm-(depthMm-.5*stepMm),0.,stepMm);
  float gelLoss=-.02302585093*frequency*.02*filmPath;
  if(filmPath>=stepMm-1e-6) { loss=gelLoss; label=20.; return; }
  float tissueSample=max(depthMm,gelMm+(stepMm-filmPath)*.5);
  float rest=restDepth(tissueSample,surface.x);
  vec3 p=rayFace+direction*rest+e*elevation;
  vec4 m=medium(p);
  // Resolve mesh/voxel disagreement only at the subvoxel outer skin boundary.
  // At grazing incidence a subvoxel normal error spans several axial bins.
  float normalDepth=(rest-surface.x)*max(.12,surface.z);
  if(m.r<.8 && normalDepth<.8*length(spacing)) {
    m=vec4(texelFetch(material,ivec2(19,1),0).rgb,19.);
  }
  if(m.r<.8) return;
  tissue=1.;
  vec3 h = spacing*.57;
  vec3 ahead = vec3(medium(p+vec3(h.x,0,0)).r, medium(p+vec3(0,h.y,0)).r, medium(p+vec3(0,0,h.z)).r);
  vec3 behind = vec3(medium(p-vec3(h.x,0,0)).r, medium(p-vec3(0,h.y,0)).r, medium(p-vec3(0,0,h.z)).r);
  // Model coupling at the external surface. Avoid treating gel as an air reflector.
  float gelZ = rest-surface.x<2.*length(h) ? 1.49 : .0004;
  ahead = mix(vec3(gelZ),ahead,step(vec3(.8),ahead));
  behind = mix(vec3(gelZ),behind,step(vec3(.8),behind));
  vec3 gradient = (ahead-behind)/(2.*h);
  float magnitude = length(gradient);
  float incidence = abs(dot(gradient,direction))/max(magnitude,1e-5);
  spec = min(.75,pow(magnitude*max(max(h.x,h.y),h.z)/max(m.r,.8),2.)*pow(incidence,2.5))*tissue;
  // The sampled gel/skin interface contributes once even when the film is subpixel.
  float entrance=1.-smoothstep(.5*stepMm,stepMm+.25,depthMm-gelMm);
  float interfaceR=pow((m.r-1.49)/(m.r+1.49),2.);
  spec=max(spec,entrance*interfaceR);
  loss=gelLoss-.02302585093*frequency*m.g*(stepMm-filmPath)+log(1.-spec);
  vec3 scatterScale = scatterPerMHz*frequency;
  vec3 location = p*scatterScale/64.+seedOffset;
  vec2 gaussian = scatterIQ(location);
  vec2 otherLook = scatterIQ(location+vec3(.317,.173,.269));
  float reflected = min(sqrt(spec)*specularWeight,1.5);
  vec2 interfaceEcho = vec2(reflected,0.);
  float diffuse = .32*m.b;
  iq = tissue*(gaussian*diffuse + interfaceEcho);
  look = tissue*(otherLook*diffuse + interfaceEcho);
  label = depthMm<gelMm ? 20. : m.a;
}

void main() {
  if (!coupled) {
    increments=vec4(vec3(airLoss),0.);
    echo0=vec4(0.);
    echo1=vec4(0.);
    registered=vec4(0.);
    return;
  }
  float u = 2.*gl_FragCoord.x/grid.x-1.;
  float relative = gl_FragCoord.y/grid.y;
  float d = relative*depth;
  float theta = u*halfAngle;
  vec3 dir = radius > 0. ? beam*cos(theta)+width*sin(theta) : beam;
  vec3 entry = radius > 0. ? contact+(dir-beam)*radius : contact+width*u*aperture*.5;
  float offset=thickness*.5*(.8+.5*relative);
  vec3 loss, reflected, labels, tissue;
  vec2 a,b,c,look,other;
  float ds=.1*depth/grid.y;
  samplePlane(entry,dir,u,-offset,d,ds,loss.x,a,reflected.x,labels.x,tissue.x,other);
  samplePlane(entry,dir,u,0.,d,ds,loss.y,b,reflected.y,labels.y,tissue.y,look);
  samplePlane(entry,dir,u,offset,d,ds,loss.z,c,reflected.z,labels.z,tissue.z,other);
  float tissuePath=clamp(d+.5*ds*10.-gelMm,0.,ds*10.);
  increments=vec4(loss,tissue.y*tissuePath);
  echo0 = vec4(a,b);
  echo1 = vec4(c,look);
  vec3 centralSurface=skinEntry(u,0.);
  registered = vec4(reflected.y,labels.y,restDepth(d,centralSurface.x),step(.999,centralSurface.y));
}`;
export const prefix = header + `
uniform sampler2D source;
uniform int stride;
out vec4 value;
void main() {
  ivec2 pixel = ivec2(gl_FragCoord.xy);
  value = vec4(0.);
  for (int i=0;i<8;i++) {
    int y = pixel.y-i*stride;
    if (y>=0) value += texelFetch(source,ivec2(pixel.x,y),0);
  }
}`;
export const receivePath = header + field + `
uniform sampler2D path;
uniform float frequency, tgc;
out vec4 result;
vec3 transmission(vec4 ray) {
  float typical=.02302585*frequency*referenceAlpha*ray.w;
  return exp(min(vec3(0.),ray.xyz+typical));
}
void main() {
  vec2 coord=gl_FragCoord.xy/grid;
  float d=depth*coord.y;
  float pitch=radius>0. ? 2.*halfAngle*(radius+d)/grid.x : aperture/grid.x;
  float spread=(shadowSpread.x+shadowSpread.y*d)/pitch;
  vec4 central=texture(path,coord);
  vec3 direct=transmission(central);
  vec3 blended=direct;
  float weightSum=1.;
  for(int i=1;i<=5;i++) {
    float dx=.50*float(i);
    float weight=exp(-.5*dx*dx);
    vec2 offset=vec2(dx*spread/grid.x,0.);
    blended+=weight*(transmission(texture(path,coord+offset))+transmission(texture(path,coord-offset)));
    weightSum+=2.*weight;
  }
  blended/=weightSum;
  // Apply compensation to each source beam before mixing I/Q across the aperture.
  // A fluid path may enhance the distal echo by up to 9 dB at the receiver.
  float typical=.02302585*frequency*referenceAlpha*central.w;
  float gainLog=.011512925*tgc*central.w;
  vec3 enhancement=max(central.xyz+typical,vec3(0.));
  vec3 received=exp(clamp(enhancement+gainLog-typical,vec3(-80.),vec3(1.03616)))*blended;
  // A tissue ray may receive lateral energy behind bone. An interrupted
  // direct path cannot seed a new echo after the ray re-enters the volume.
  received*=step(vec3(.5*airLoss),central.xyz);
  result=vec4(received,1.-smoothstep(.15,.8,blended.y));
}`;
export const axial = header + field + `
uniform sampler2D echo0, echo1, path;
uniform float frequency;
out vec4 result;
vec4 weighted(ivec2 p) {
  vec4 ab = texelFetch(echo0,p,0);
  vec4 cd = texelFetch(echo1,p,0);
  // The prefix stores log of the two-way amplitude transmission (dB / 20).
  vec4 received = texelFetch(path,p,0);
  vec3 t = received.xyz;
  vec2 left=ab.xy*t.x, center=ab.zw*t.y, right=cd.xy*t.z, other=cd.zw*t.y;
  vec2 focusedIQ=.14*left+.72*center+.14*right;
  float power=.045*dot(left,left)+.455*dot(center,center)+.045*dot(right,right)+.455*dot(other,other);
  return vec4(focusedIQ,power,received.w);
}
void main() {
  ivec2 p=ivec2(gl_FragCoord.xy);
  int last=textureSize(path,0).y-1;
  float axialMm=axialWidthMHz/frequency;
  float sigma=clamp(axialMm*grid.y/depth,.40,1.45);
  vec4 total=vec4(0.);
  float sumWeight=0.;
  for(int i=-3;i<=3;i++) {
    float weight=exp(-.5*pow(float(i)/sigma,2.));
    total+=weight*weighted(ivec2(p.x,clamp(p.y+i,0,last)));
    sumWeight+=weight;
  }
  result=total/sumWeight;
}`;
export const lateral = header + field + `
uniform sampler2D source;
uniform float frequency, speckleMix;
out vec4 result;
void main() {
  ivec2 p=ivec2(gl_FragCoord.xy);
  float fraction=gl_FragCoord.y/grid.y;
  float d=depth*fraction;
  float focus=min(22.,.45*depth);
  float widthMm=lateralShape.x+lateralShape.y*d+lateralShape.z*pow(d-focus,2.);
  float beamPitch = radius>0. ? 2.*halfAngle*(radius+d)/grid.x : aperture/grid.x;
  float lateralMm = widthMm/frequency;
  float sigma=clamp(lateralMm/beamPitch,.48,5.0);
  vec4 total=vec4(0.);
  float count=0.;
  for(int i=-7;i<=7;i++) {
    float weight=exp(-.5*pow(float(i)/sigma,2.));
    total+=weight*texelFetch(source,ivec2(clamp(p.x+i,0,int(grid.x)-1),p.y),0);
    count+=weight;
  }
  total/=count;
  // The coherent image retains interference. Detected power from the receive
  // looks fills isolated cancellation nulls without lifting anechoic material.
  float rms=sqrt(max(0.,total.z));
  float amplitude=mix(rms,length(total.xy),speckleMix*coherentMix);
  result=vec4(amplitude,total.w,0,1);
}`;
export const display = header + field + `
uniform sampler2D envelope, path, registered, material;
uniform sampler3D scatter;
uniform vec3 contact, beam, width, seedOffset;
uniform vec2 outputSize;
uniform vec4 cart; // width, top, height, left
uniform float gain, dynamicRange, frequency;
uniform int mode;
out vec4 color;
void main() {
  vec2 windowPoint = gl_FragCoord.xy/outputSize;
  vec2 screen = vec2(cart.w+windowPoint.x*cart.x,cart.y+(1.-windowPoint.y)*cart.z);
  float d=screen.y, u=screen.x*2./aperture;
  if (radius>0.) {
    vec2 polar=screen+vec2(0,radius);
    d=length(polar)-radius;
    u=atan(polar.x,polar.y)/halfAngle;
  }
  if (abs(u)>1. || d<0. || d>=depth) { color=vec4(.027,.043,.063,1); return; }
  vec2 coord=vec2((u+1.)*.5,d/depth);
  ivec2 id=clamp(ivec2(coord*grid),ivec2(0),ivec2(grid)-1);
  vec4 reg=texelFetch(registered,id,0);
  int label=int(round(reg.y));
  vec4 tissueStyle=texelFetch(material,ivec2(label,3),0);
  vec3 hue=tissueStyle.rgb;
  vec2 received=texture(envelope,coord).xy;
  float amplitude=received.x;
  vec4 logs=texture(path,coord);

  // Receiver clutter in an attenuated, coupled path. Sample a separate seeded
  // field, so a fully blocked beam cannot resolve a hidden tissue boundary.
  vec3 samplePoint=contact+width*screen.x+beam*screen.y;
  vec3 grainCoord=samplePoint*clutterProfile.x/64.+seedOffset+vec3(.43,.13,.21);
  float residual=clutterProfile.y*(.68+.35*length(texture(scatter,grainCoord).rg));
  residual*=received.y*max(0.,tissueStyle.a);
  float db=10.*log(max(amplitude*amplitude+residual*residual,1e-30))/log(10.)+gain;
  float gray=clamp(1.+db/dynamicRange,0.,1.);
  gray=pow(gray,displayGamma);
  // Reject disconnected elements at the aperture. Inside a supported beam,
  // retain the finite receive response even on a single empty boundary voxel.
  if (reg.w<.5 || tissueStyle.a<0.) gray=0.;
  if(mode==1) color=vec4(mix(vec3(gray),hue,.37),1.);
  else if(mode==2) {
    float v=exp(min(0.,logs.y+.02302585093*frequency*referenceAlpha*logs.w));
    color=vec4(mix(vec3(.74,.38,.09),vec3(.06,.7,.66),v)*(tissueStyle.a<=0. ? .0 : .85),1.);
  } else if(mode==3) color=vec4(hue*(.85+.15*reg.x),1.);
  else color=vec4(vec3(gray),1.);
}`;
