// Browser-only diagnostic entry, bundled in memory by fidelity.mjs.
import { FidelityEngine } from '../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js'
import { regionalAssets } from '../../../packages/ultrasound-runtime/regional/volumetric-assets.ts'
import { installRegion, drawScan } from '../../../packages/ultrasound-runtime/regional/regional-scan.ts'

export async function compare(region, preset, crop, tuning) {
  const files = regionalAssets()
  const canvas = document.createElement('canvas')
  const engine = new FidelityEngine(canvas)
  try {
    installRegion(engine, preset.id, await files.load(region, preset.variantId))
    const tuned = { ...preset.console, ...tuning }
    const frames = {}
    for (const [arm, windowMm, controls] of [
      ['saved', preset.windowMm, preset.console],
      ['crop', crop, preset.console],
      ['sector', preset.windowMm, tuned],
      ['detail', crop, tuned],
    ]) {
      drawScan(engine, preset.id, region, { ...preset, console: controls, windowMm })
      frames[arm] = canvas.toDataURL().split(',')[1]
    }
    const timing = await engine.benchmark(() => drawScan(engine, preset.id, region, preset))
    return { frames, timing }
  } finally {
    engine.dispose()
    files.clear()
  }
}
