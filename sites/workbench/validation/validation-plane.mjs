// Resolve the same seated central rays as the viewer. No renderer or study writes.
// One little-endian float32 image [depth, lateral, xyz + in-window + normal depth] per cut.
import {readFileSync} from 'node:fs'
import {endianness} from 'node:os'
import {COLS, ROWS, ContactSurface, entryAt, nativeDepth} from '../../../packages/ultrasound-runtime/volumetric/contact.js'
import {angle, orient, scanOrigin} from '../../../packages/ultrasound-runtime/volumetric/geometry.js'
import {parsePackedMesh} from '../../../packages/ultrasound-runtime/volumetric/mesh.js'
import {breastGrid, grid} from '../../../packages/ultrasound-runtime/volumetric/us-engine.js'
import {station} from '../../../packages/ultrasound-runtime/regional/regional-sweep.ts'

const {skins, preset, sweep, fine, positions} = JSON.parse(readFileSync(0, 'utf8'))
const skin = new ContactSurface(skins.map(b => parsePackedMesh(Buffer.from(b, 'base64'))))
for (const index of positions) {
  const scan = station(preset, sweep, sweep.steps[index])
  const [ww, top, hh, left] = sweep.kind === 'registered' ? scan.windowMm : preset.displayZoomWindowMm ?? scan.windowMm
  const pose = skin.seat(orient(scan.pose)), profile = skin.profile(pose)
  const {beam, width, fieldDepthMm: depth, fieldWidthMm: aperture, lensRadiusMm: r=0, sectorHalfAngleDeg: half=0} = pose
  const c = scanOrigin(pose), [nx,ny] = fine && !r ? breastGrid : grid
  const data = new Float32Array(nx*ny*5), h = depth/ny
  data.fill(NaN)
  for (let i=0; i<nx; i++) {
    const u = 2*(i+.5)/nx-1, entry = entryAt(profile,u,0)
    if (!Number.isFinite(entry)) continue
    const sin = Math.sin(angle(half)*u), cos = Math.cos(angle(half)*u)
    const col = (u+1)*(COLS-1)/2, k = Math.floor(col), t = col-k
    const a = 4*(k+COLS*(ROWS-1)/2)+2
    const incidence = Math.max(.12,(1-t)*profile.data[a]+t*profile.data[a+4])
    for (let j=0; j<ny; j++) {
      const d=(j+.5)*h
      if (d+h/2<=profile.film+1e-6) continue
      const sample=Math.max(d,profile.film+Math.min(h,d+h/2-profile.film)/2)
      const rest=nativeDepth(sample,entry,profile.film,profile.loaded)
      const x=r?(rest+r)*sin:u*aperture/2, y=r?(rest+r)*cos-r:rest
      const px=r?(d+r)*sin:x, py=r?(d+r)*cos-r:d
      const offset=5*(j*nx+i)
      for (let n=0;n<3;n++) data[offset+n]=c[n]+x*width[n]+y*beam[n]
      data[offset+3]=Number(px>=left && px<left+ww && py>=top && py<top+hh)
      data[offset+4]=(rest-entry)*incidence
    }
  }
  process.stdout.write(JSON.stringify({nx,ny,index,cols:COLS,supported:Math.round(profile.apertureFraction*COLS),window:[ww,top,hh,left]})+'\n')
  const bytes = Buffer.from(data.buffer)
  process.stdout.write(endianness()==='LE'?bytes:bytes.swap32())
}
