// Produce probe geometry, never interpolated ultrasound pixels. Each path is
// confined to one preset's skin, lesion, receiver, phase and acoustic field.
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import {
  ContactSurface,
  orient,
  parsePackedMesh,
} from '../../packages/ultrasound-runtime/volumetric/index.js'
import {
  add,
  scale,
  sub,
  unit,
  cross,
  dot,
  clamp,
} from '../../packages/ultrasound-runtime/volumetric/geometry.js'
import paths from '../../packages/ultrasound-runtime/regional/probe-paths.json' with { type: 'json' }

const [root, output] = process.argv.slice(2)
const manifest = JSON.parse(readFileSync(join(root, 'manifest.json')))
const presets = [...manifest.presets, ...(manifest.exploratory ?? [])]

function station(pose, windowMm) {
  const { contact, width, beam, seatingMm } = pose
  return { contact, width, beam, windowMm, ...(seatingMm === undefined ? {} : { seatingMm }) }
}

function interpolate(preset, region, skin) {
  const { pose, windowMm } = preset
  const { beam, width, contact } = pose
  const normal = unit(cross(beam, width))
  const inside = (point) =>
    point.every(
      (x, i) => x >= region.origin[i] && x <= region.origin[i] + region.spacing[i] * (region.dims[i] - 1),
    )
  const curved = !!pose.lensRadiusMm
  const travel = clamp(pose.fieldDepthMm * (curved ? 0.045 : 0.14), 3, 9)
  const arc = curved ? 7 : 4
  const target = 12
  const base = skin.profile(skin.seat(pose)).apertureFraction
  const seed = skin.hit(contact, beam, -5, 5)
  // A short elevational slide follows local skin curvature. Interpolate
  // symmetric angular keyframes about the width axis in the same plane.
  for (const factor of [1, 0.5, 0]) {
    for (const strength of [1, 0.5, 0.25]) {
      const steps = []
      for (let index = 0; index <= 2 * target; index++) {
        if (index === target) {
          steps.push(station(pose, windowMm))
          continue
        }
        const t = Math.sin(((index / target - 1) * Math.PI) / 2)
        let site = contact
        if (factor) {
          if (!seed) break
          const trial = add(contact, scale(normal, t * travel * factor))
          const hit = skin.hit(trial, beam, -10, 10)
          if (!hit || dot(hit.normal, seed.normal) < 0.88) break
          site = add(trial, scale(beam, hit.distance - seed.distance))
        }
        if (!inside(site)) break
        const next = orient({ ...pose, contact: site }, { tilt: t * strength * arc })
        delete next.seatingMm
        const seated = skin.seat(next)
        const support = skin.profile(seated).apertureFraction
        if (!support || support < base - 0.12) break
        steps.push(station(seated, windowMm))
      }
      if (steps.length !== 2 * target + 1) continue
      if (steps.some((s, i) => i && Math.hypot(...sub(s.contact, steps[i - 1].contact)) > 2)) continue
      return { kind: factor ? 'slide' : 'fan', target, steps, console: preset.console }
    }
  }
  throw Error('No supported interpolated path for ' + preset.id)
}

const result = []
for (const region of manifest.regions) {
  const cache = new Map()
  for (const p of presets.filter((p) => p.regionId === region.id)) {
    const names = region.variants.find((v) => v.id === p.variantId)?.skinMeshes ?? region.skinMeshes
    const key = names.join('|')
    if (!cache.has(key))
      cache.set(key, new ContactSurface(names.map((name) => parsePackedMesh(readFileSync(join(root, name))))))
    const skin = cache.get(key)
    const saved = paths.views[p.id]
    const sweep = saved
      ? { kind: 'registered', ...saved, console: { ...p.console, ...saved.console } }
      : interpolate(p, region, skin)
    const support = sweep.steps.map(
      (step) => skin.profile(skin.seat({ ...p.pose, ...step })).apertureFraction,
    )
    console.log(
      region.id,
      p.id,
      sweep.kind,
      sweep.steps.length,
      Math.min(...support).toFixed(3),
      support[sweep.target].toFixed(3),
    )
    result.push({ id: p.id, ...sweep })
  }
}
writeFileSync(output, JSON.stringify(result))
