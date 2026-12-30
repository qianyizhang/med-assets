// Report potential exposure of registered source cells. No echo, gain, shadows or GPU draw.
// Stdin is a UTF-8 JSON line followed by a little-endian u16 membership grid, X fastest.
// The adapter has verified the study. Only the contact meshes and acquisition data are needed.
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { endianness } from 'node:os'
import {
  ContactSurface,
  entryAt,
  nativeDepth,
} from '../../../packages/ultrasound-runtime/volumetric/contact.js'
import { angle, cross, orient, scanOrigin } from '../../../packages/ultrasound-runtime/volumetric/geometry.js'
import { parsePackedMesh } from '../../../packages/ultrasound-runtime/volumetric/mesh.js'
import { breastGrid, grid } from '../../../packages/ultrasound-runtime/volumetric/us-engine.js'
import { bindGuides, regions, target } from '../../../sites/workbench/guides/guides.js'

const input = readFileSync(0)
if (process.argv[2] === '--catalog') {
  const manifest = JSON.parse(input)
  const catalog = createHash('sha256').update(JSON.stringify(regions)).digest('hex')
  bindGuides(manifest)
  const presets = new Map(manifest.presets.map((p) => [p.id, p]))
  const stops = [],
    extra = []
  for (const [key, region] of Object.entries(regions)) {
    region.guides.forEach((guide, g) =>
      guide.steps.forEach((step, s) => {
        const route = '#' + [key, g, s].join('/')
        const item = { route, preset: step.id, label: step.label, guide: guide.title }
        if (step.plane) {
          const frame = target(guide, step.index, presets)
          extra.push({
            id: route,
            preset: step.id,
            pose: frame.pose,
            window: frame.windowMm,
            elevation: frame.console.elevation,
            steps: [{}],
          })
        }
        stops.push({
          ...item,
          scan: step.plane ? route : step.id,
          position: guide.registered ? step.index + 1 : step.plane ? 1 : step.path.target + 1,
        })
      }),
    )
  }
  process.stdout.write(JSON.stringify({ catalog, stops, extra }))
} else {
  screen(input)
}

function screen(input) {
  const split = input.indexOf(10)
  const { skins, scans, origin, spacing, dims, fine, classes } = JSON.parse(input.toString('utf8', 0, split))
  const bytes = input.subarray(split + 1)
  const [nx, ny, nz] = dims
  if (bytes.length !== 2 * nx * ny * nz) throw Error('Mismatched occupancy grid')
  if (endianness() === 'BE') bytes.swap16()
  const tags = new Uint16Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length))
  const [ox, oy, oz] = origin,
    [sx, sy, sz] = spacing
  const skin = new ContactSurface(skins.map((b) => parsePackedMesh(Buffer.from(b, 'base64'))))

  function sample(scan, step) {
    const { windowMm, ...move } = step
    const pose = skin.seat(orient({ ...scan.pose, ...move }))
    const [ww, top, hh, left] = scan.window ?? windowMm
    const profile = skin.profile(pose),
      c = scanOrigin(pose)
    const {
      beam: b,
      width: w,
      fieldDepthMm: depth,
      fieldWidthMm: aperture,
      lensRadiusMm: r = 0,
      sectorHalfAngleDeg: half = 0,
    } = pose
    const normal = cross(b, w)
    const [width, height] = fine && !r ? breastGrid : grid
    const h = depth / height
    const counts = [new Uint32Array(classes), new Uint32Array(classes)]
    for (let i = 0; i < width; i++) {
      const u = (2 * (i + 0.5)) / width - 1
      const sin = Math.sin(u * angle(half)),
        cos = Math.cos(u * angle(half)),
        lat = (u * aperture) / 2
      const center = entryAt(profile, u, 0)
      for (let j = 0; j < height; j++) {
        const rel = (j + 0.5) / height,
          d = rel * depth
        const px = r ? (d + r) * sin : lat,
          py = r ? (d + r) * cos - r : d
        if (px < left || px >= left + ww || py < top || py >= top + hh || d + h / 2 <= profile.film + 1e-6)
          continue
        // Keep the three sampling planes and loaded skin mapping in step with samplePlane().
        const tissue = Math.max(d, profile.film + Math.min(h, d + h / 2 - profile.film) / 2)
        const offset = scan.elevation * 0.5 * (0.8 + 0.5 * rel)
        for (let side = -1; side <= 1; side++) {
          const e = side * offset,
            entry = side ? entryAt(profile, u, e) : center
          if (!Number.isFinite(entry) || (side && !offset)) continue
          const rest = nativeDepth(tissue, entry, profile.film, profile.loaded)
          const x = r ? (rest + r) * sin : lat,
            y = r ? (rest + r) * cos - r : rest
          const ix = Math.round((c[0] + x * w[0] + y * b[0] + e * normal[0] - ox) / sx)
          const iy = Math.round((c[1] + x * w[1] + y * b[1] + e * normal[1] - oy) / sy)
          const iz = Math.round((c[2] + x * w[2] + y * b[2] + e * normal[2] - oz) / sz)
          if (ix < 0 || ix >= nx || iy < 0 || iy >= ny || iz < 0 || iz >= nz) continue
          const id = tags[ix + nx * (iy + ny * iz)]
          if (id >= classes) throw Error('Unknown occupancy membership')
          if (id) counts[side ? 1 : 0][id]++
        }
      }
    }
    return { origin: c, counts: counts.map((a) => Array.from(a)) }
  }

  process.stdout.write(JSON.stringify(scans.map((scan) => scan.steps.map((step) => sample(scan, step)))))
}
