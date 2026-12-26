// Weighted local plane, z = a + b*x + c*y. Centering the data eliminates
// the intercept from the normal equations. Reject a rank-deficient fit.
export function slopes(points) {
  let w = 0, x = 0, y = 0, z = 0, xx = 0, xy = 0, yy = 0, xz = 0, yz = 0
  for (const [u, v, h, weight] of points) {
    w += weight
    x += weight * u
    y += weight * v
    z += weight * h
    xx += weight * u * u
    xy += weight * u * v
    yy += weight * v * v
    xz += weight * u * h
    yz += weight * v * h
  }
  if (!w) return
  xx -= x * x / w
  xy -= x * y / w
  yy -= y * y / w
  xz -= x * z / w
  yz -= y * z / w
  const det = xx * yy - xy * xy
  if (det <= 1e-8 * (xx + yy) ** 2) return
  return [(xz * yy - yz * xy) / det, (yz * xx - xz * xy) / det]
}

// Match the linear box and curved extruded lens in scene-3d.js.
export function footprint(pose) {
  const radius = pose.lensRadiusMm
  return {
    halfWidth: radius ? radius * Math.sin(pose.sectorHalfAngleDeg * Math.PI / 180) : pose.fieldWidthMm / 2,
    halfElevation: radius ? 20 * 0.61 / 2 : 8 * 0.66 / 2,
  }
}

// Both models produce a moving least-squares surface. Its tangent steers
// the next slide. Only a fresh registered-skin hit can move the contact.
export function interactionSurface(model, pose, vector, skin) {
  const isotropic = model === 'A'
  const { halfWidth, halfElevation } = footprint(pose)
  const samples = []
  if (isotropic) {
    // Rotationally symmetric Gaussian, sigma 3 mm. Independent of the lens.
    for (const radius of [2, 4, 6]) for (let i = 0; i < 8; i++) {
      const a = i * Math.PI / 4
      samples.push([radius * Math.cos(a), radius * Math.sin(a), radius * Math.exp(-(radius ** 2) / 18)])
    }
  } else {
    // Equal ray budget, anisotropic Gaussian truncated at the face perimeter.
    for (const x of [-1, -0.5, 0, 0.5, 1]) for (const y of [-1, -0.5, 0, 0.5, 1]) {
      if (x || y) samples.push([x * halfWidth, y * halfElevation, Math.exp(-1.5 * (x*x + y*y))])
    }
  }
  return (at, n, width) => {
    const u = isotropic ? vector(Math.abs(n.x) > 0.8 ? [0, 1, 0] : [1, 0, 0]) : width.clone()
    u.addScaledVector(n, -n.dot(u))
    if (u.lengthSq() < 1e-8) return
    u.normalize()
    const v = n.clone().cross(u), ray = n.clone().negate().toArray()
    const points = [[0, 0, 0, 1]]
    for (const [x, y, weight] of samples) {
      const origin = at.clone().addScaledVector(u, x).addScaledVector(v, y)
      const depth = Math.min(8, 1 + Math.hypot(x, y) * 0.65)
      const hit = skin.hit(origin.toArray(), ray, -depth, depth)
      if (!hit || n.dot(vector(hit.normal)) < 0.65) continue
      points.push([x, y, -hit.distance, weight])
    }
    const fit = slopes(points)
    if (!fit) return
    return n.clone().addScaledVector(u, -fit[0]).addScaledVector(v, -fit[1]).normalize()
  }
}
