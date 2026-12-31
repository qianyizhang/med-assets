/* Raster a fixed physical skin band inside a closed body. Test point-to-triangle
   distance only in the expanded bounding box of each face. Positions are grid
   coordinates. The mask uses Python's contiguous x,y,z array order. */
#include <math.h>
#include <stdint.h>

typedef struct {double x, y, z;} Vec;
static Vec sub(Vec a, Vec b) {return (Vec){a.x-b.x, a.y-b.y, a.z-b.z};}
static double dot(Vec a, Vec b) {return a.x*b.x + a.y*b.y + a.z*b.z;}
static double edge(Vec p, Vec e) {
    double length = dot(e,e);
    double t = length ? fmin(1., fmax(0.,dot(p,e)/length)) : 0.;
    Vec gap = sub(p,(Vec){t*e.x,t*e.y,t*e.z});
    return dot(gap,gap);
}
static double distance2(Vec p, Vec a, Vec b, Vec c) {
    Vec u = sub(b,a), v = sub(c,a), w = sub(p,a);
    double uu = dot(u,u), vv = dot(v,v), uv = dot(u,v);
    double wu = dot(w,u), wv = dot(w,v), det = uu*vv-uv*uv;
    double r = wu*vv-wv*uv, s = wv*uu-wu*uv;
    if (det>0 && r>=0 && s>=0 && r+s<=det)
        return dot(w,w)-(r*wu+s*wv)/det;
    return fmin(fmin(edge(w,u),edge(w,v)),edge(sub(p,b),sub(c,b)));
}
void band(const Vec *vertices, const uint32_t *faces, int count,
          int nx, int ny, int nz, double radius, uint8_t *mask) {
    for (int i=0; i<count; i++) {
        Vec a=vertices[faces[3*i]], b=vertices[faces[3*i+1]], c=vertices[faces[3*i+2]];
        int x0=fmax(0,ceil(fmin(a.x,fmin(b.x,c.x))-radius));
        int y0=fmax(0,ceil(fmin(a.y,fmin(b.y,c.y))-radius));
        int z0=fmax(0,ceil(fmin(a.z,fmin(b.z,c.z))-radius));
        int x1=fmin(nx-1,floor(fmax(a.x,fmax(b.x,c.x))+radius));
        int y1=fmin(ny-1,floor(fmax(a.y,fmax(b.y,c.y))+radius));
        int z1=fmin(nz-1,floor(fmax(a.z,fmax(b.z,c.z))+radius));
        for(int x=x0;x<=x1;x++) for(int y=y0;y<=y1;y++) for(int z=z0;z<=z1;z++) {
            uint8_t *cell=mask+(x*ny+y)*nz+z;
            if (*cell==1 && distance2((Vec){x,y,z},a,b,c)<radius*radius) *cell=2;
        }
    }
}
