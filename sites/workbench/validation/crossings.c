#include <math.h>
#include <stdint.h>
#include <stdlib.h>
/* Directed triangle crossings along depth on a grid of lateral/elevation rays.
   Surface min/max are used only for the declared body exterior. Coordinates are grid units. */
void crossings(const float *verts,const uint32_t *faces,int nf,int nx,int ny,int nz,
               int16_t *steps,float *front,float *back){
 for(int f=0;f<nf;f++){
  const float *a=verts+3*faces[3*f],*b=verts+3*faces[3*f+1],*c=verts+3*faces[3*f+2];
  float ux=b[0]-a[0],uz=b[2]-a[2],vx=c[0]-a[0],vz=c[2]-a[2],det=ux*vz-vx*uz;
  if(fabsf(det)<1e-8f)continue;
  int x0=fmaxf(0,ceilf(fminf(a[0],fminf(b[0],c[0]))-.00007f)),x1=fminf(nx-1,floorf(fmaxf(a[0],fmaxf(b[0],c[0]))));
  int z0=fmaxf(0,ceilf(fminf(a[2],fminf(b[2],c[2]))-.00003f)),z1=fminf(nz-1,floorf(fmaxf(a[2],fmaxf(b[2],c[2]))));
  for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++){
   float dx=x+.00007f-a[0],dz=z+.00003f-a[2],u=(dx*vz-dz*vx)/det,v=(ux*dz-uz*dx)/det;
   if(u<0||v<0||u+v>1)continue;
   float y=a[1]+u*(b[1]-a[1])+v*(c[1]-a[1]);
   int pixel=z*nx+x;front[pixel]=fminf(front[pixel],y);back[pixel]=fmaxf(back[pixel],y);
   int j=(int)ceilf(y);if(j<0)j=0;if(j<ny)steps[(z*ny+j)*nx+x]+=(det>0?1:-1);
  }
 }
}
