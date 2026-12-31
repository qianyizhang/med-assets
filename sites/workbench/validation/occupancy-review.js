// Standalone local inspection of generated measurements. No external resources.
const $ = (id) => document.getElementById(id)
const report = JSON.parse($('data').textContent)
const images = JSON.parse($('captures').textContent)
const regions = report.regions
const display = {
  'echo-thorax': {
    title: 'Heart',
    pair: 'Aorta and pulmonary artery',
    tag: 'Review first',
    names: ['Aortic lumen', 'Pulmonary artery lumen'],
    fact: '24% of the aortic lumen occupies the same space.',
    why: 'Six normal echo presets sample the shared space. In the base volume, 3,835 of the 3,863 shared cells carry the common blood material. The two vessels can lose their identities even when each is individually connected.',
    next: 'Trace the two outflows independently in the authored lofts before altering a valve or tuning contrast. In a separate sampling issue, none of the three distinct mitral hinge meshes occupies a native cell center. That does not prove the entire valve is missing.',
  },
  'abdomen-s1233': {
    title: 'Abdomen',
    pair: 'Aneurysm channel and vena cava',
    tag: 'Review first',
    names: ['Aneurysm lumen', 'Inferior vena cava'],
    fact: '137 shared cells. The saved center misses the overlap.',
    why: 'The shared region is in the positive aneurysm case. All 137 common cells carry the vessel-lumen material. The transverse sac sweep reaches them at 12 positions, while its opening position and both other positive sweeps miss them.',
    next: 'Review the aneurysm, vena cava and pancreas together. Inspect thrombus and outer-wall contacts too. Separately, the normal aorta ends 3.31 mm from the right iliac display segment. The original iliac package limits that segment to orientation.',
  },
  'carotid-neck': {
    title: 'Carotid · #17',
    pair: 'External carotid and jugular vein',
    tag: 'Review first',
    names: ['External carotid', 'Jugular vein'],
    fact: 'The overlap reaches five of six carotid sweeps.',
    why: 'All 986 shared cells have the same blood material. The normal bulb center misses the vein, but the side rays reach it. At the center, 96% of the internal artery area also lies inside the external branch near the shared bulb.',
    next: 'Keep the shared arterial origin. Check both branches against the vein, including the additional internal carotid contact higher up. Protect the plaque-bearing branch. Both transverse sweeps hit the main overlap throughout.',
  },
  'pregnancy-first': {
    title: 'First trimester · #04',
    pair: 'Right forearm and cord',
    tag: 'Review first',
    names: ['Right arm', 'Umbilical cord'],
    fact: 'The cord enters the fetal exterior twice.',
    why: 'The cord meets the fetal exterior in two distinct groups. Ten cells mark the abdominal insertion. The other 25 also belong to the arm and receive the arm material. Both the arm and the cord pass an individual connectivity test.',
    next: 'Keep the insertion and placenta fixed when reviewing the free loop. Only the Limb sweep samples the collision. Seven other views sample the cord itself. The saved central cut misses the elbow and cuts the arm in two.',
  },
  'pregnancy-mid': {
    title: 'Mid pregnancy · #08',
    pair: 'Cord and sac membrane',
    tag: 'Sampling',
    names: ['Altered cord', 'Membrane'],
    fact: 'The source junction has no shared grid cell.',
    why: 'In the abdominal-wall variant the source surfaces intersect on all 25 saved sections. The native grid samples the membrane in ten groups with diagonal neighbors included. No grid center belongs to both cord and membrane.',
    next: 'Inspect local sampling and attachment continuity before changing the source. The normal cord has one fetal attachment and no overlap with the spinal centers. The alternate valve filling state is listed separately.',
  },
  'pregnancy-late': {
    title: 'Late pregnancy',
    pair: 'Cavum and falx',
    tag: 'Check boundary',
    names: ['Cavum', 'Falx'],
    fact: 'The shared volume covers a third of the cavum.',
    why: 'The thin midline partition and fluid-space envelope overlap in 55 native cells. Every shared cell takes the cavum material. The head sweep reaches this region at 16 positions.',
    next: 'Check where the partition should stop relative to the fluid space. An envelope intersection alone does not establish an incorrect scan. The cord attachment is one solid region but splits into three groups under strict face adjacency.',
  },
  'breast-left-hra': {
    title: 'Breast',
    pair: 'Ducts and cyst',
    tag: 'Check boundary',
    names: ['Milk ducts', 'Cyst'],
    fact: 'Duct and cyst surfaces cross in both cyst views.',
    why: 'The two source solids share 47 native cells. At the centers of those cells the registered patch assigns 45 to the cyst and two to ducts. Both cyst sweeps encounter the crossing throughout.',
    next: 'Check whether the case intends duct displacement or replacement. The normal and abnormal axillary hila remain inside their own node envelopes. The open areola surface is excluded from solid tests.',
  },
  'thyroid-neck': {
    title: 'Thyroid',
    pair: 'Jugular vein and thyroid',
    tag: 'Small boundary',
    names: ['Right jugular', 'Thyroid'],
    fact: '17 common cells along a narrow strip.',
    why: 'The 17 shared centers keep the vessel material. The right-lobe and node sweeps sample the strip. The latter reaches it only through side rays. The right carotid also shares seven cells with the thyroid.',
    next: 'Inspect the gland boundary in those views before treating this as a teaching defect. The nodule remains inside the thyroid on the sampled grid. The node and vein are distinct solids.',
  },
  'pregnancy-early': {
    title: 'Early pregnancy',
    pair: 'Gestational rim and sac',
    tag: 'Small boundary',
    names: ['Gestational rim', 'Sac'],
    fact: 'Two shared cell centers at this boundary.',
    why: 'The continuous surfaces have a thin distributed seam. The center sections intersect throughout the sweep, yet only two native cell centers lie in both structures. The embryo is contained within the sac on the grid.',
    next: 'Check how the rim and the sac share a boundary before treating the seam as a defect. The amnion is a thin shell with one filled component in the source and three groups of sampled cells.',
  },
}
const keys = Object.keys(display)
const esc = (v) =>
  String(v)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
const fmt = (n, digits = 2) =>
  n > 0 && n < 0.01 ? n.toPrecision(2) : n.toLocaleString('en-US', { maximumFractionDigits: digits })
const total = (array) => array.reduce((a, b) => a + b, 0)
const hits = (v) => v.center.length + v.sidesOnly.length
const coverage = (row, all = false) =>
  total(
    Object.entries(row.uses)
      .filter(([k]) => all || k !== 'filling')
      .flatMap(([, v]) => Object.values(v.exposure).map(hits)),
  )
const tbody = (labels, rows) =>
  `<table><thead><tr>${labels.map((t) => `<th scope="col">${esc(t)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table>`
const tableRow = (items) => '<tr>' + items.map((x) => '<td>' + x + '</td>').join('') + '</tr>'
const opt = (key, value) => `<option value="${esc(key)}">${esc(value)}</option>`
const numeric = (a) => a.map((v) => fmt(v)).join(' × ')
const nameTag = (meta) =>
  `<span class="tag ${meta.tag === 'Review first' ? 'first' : meta.tag === 'Sampling' ? 'sampling' : ''}">${esc(meta.tag)}</span>`
const tidy = (a) => a.replaceAll('-', ' ')
const focus = (r) =>
  r.contacts.findIndex((q) => q.roles.join('~') === r.example.roles.join('~') && q.uses[r.example.state])
const uses = (r, id) =>
  Object.entries(r.cases).flatMap(([key, state]) => {
    const found = Object.values(state.parts).find((part) => part.key === id)
    return found ? [[key, found]] : []
  })
function ranges(a) {
  if (!a.length) return '—'
  const groups = []
  for (const k of a) {
    const g = groups.at(-1)
    if (g && g[1] === k - 1) g[1] = k
    else groups.push([k, k])
  }
  return groups.map(([a, b]) => (a === b ? a : a + '–' + b)).join(', ')
}
function pattern(id) {
  return `<pattern id="h${id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-32)"><rect width="6" height="6" fill="#e15568"/><path d="M0 0V6" stroke="#ffc5c5" stroke-width="2"/></pattern>`
}
function draw(slice, grid = false, mini = false, id = 'detail') {
  const [x, y, w, h] = slice.box,
    [nx, ny] = slice.dims
  const scale = mini ? 218 : 230,
    W = mini ? 242 : 328,
    H = mini ? 242 : 264
  const k = scale / Math.max(w, h),
    ox = (W - w * k) / 2,
    oy = (H - h * k) / 2
  const X = (u) => +(ox + (u - x) * k).toFixed(2),
    Y = (v) => +(H - oy - (v - y) * k).toFixed(2)
  const color = ['#5fe2ea', '#ffc068', `url(#h${id})`],
    outline = ['#56e0ea', '#ffc476', '#ff8694']
  const code = (poly) =>
    poly.map((points) => 'M' + points.map(([i, j]) => X(i) + ',' + Y(j)).join('L') + 'Z').join('')
  let content = ''
  if (grid) {
    const [a, b, c, d] = slice.inGrid
    const dx = (w * k) / nx,
      dy = (h * k) / ny
    if (!slice.outsideGrid)
      content += `<rect x="${ox + a * dx}" y="${oy + (ny - d) * dy}" width="${(c - a) * dx}" height="${(d - b) * dy}" fill="#142d40"/>`
    const marks = ['', '', '']
    for (const [i, j, n, f] of slice.runs) {
      marks[f - 1] +=
        `M${(ox + j * dx).toFixed(3)} ${(oy + (ny - 1 - i) * dy).toFixed(3)}h${n * dx}v${dy}h${-n * dx}z`
    }
    marks.forEach((path, i) => {
      if (path) content += `<path d="${path}" fill="${color[i]}" opacity="${i === 2 ? 1 : 0.73}"/>`
    })
    if (Math.min(dx, dy) >= 2.5) {
      let lines = ''
      for (let i = 1; i < nx; i++) lines += `M${ox + i * dx} ${oy}v${h * k}`
      for (let j = 1; j < ny; j++) lines += `M${ox} ${oy + j * dy}h${w * k}`
      content += `<path d="${lines}" stroke="#0e2233" stroke-opacity=".67" stroke-width=".65"/>`
    }
  } else {
    slice.source.forEach((paths, j) => {
      const path = code(paths)
      if (path)
        content += `<path d="${path}" stroke="${outline[j]}" stroke-width="${mini ? 2.4 : 1.7}" fill-rule="evenodd" fill="${color[j]}" fill-opacity=".3"/>`
    })
    if (slice.shared.length)
      content += `<path d="${code(slice.shared)}" fill-rule="evenodd" fill="${color[2]}" stroke="${outline[2]}" stroke-width="${mini ? 2.5 : 1.25}"/>`
  }
  let scaleBar = ''
  if (!mini) {
    const unit = [100, 50, 20, 10, 5, 2, 1, 0.5, 0.25, 0.1, 0.05, 0.01].find((u) => u * k <= 80) ?? 0.01
    const xx = 15,
      yy = H - 13
    scaleBar = `<g transform="translate(${xx} ${yy})"><rect x="-6" y="-10" rx="3" width="${unit * k + 74}" height="20" fill="#091722" opacity=".9"/><path d="M0 -4V4M0 0H${unit * k}m0 -4v8" stroke="#c4d5e0" stroke-width="1.6"/><text x="${unit * k + 8}" y="4" fill="#dbe9f1" font-size="13">${unit} mm</text></g>`
  }
  return `<svg role="img" aria-label="${grid ? 'Native cell membership' : 'Section through the registered surfaces'}" viewBox="0 0 ${W} ${H}"><defs>${pattern(id)}<clipPath id="b${id}"><rect x="${ox}" y="${oy}" width="${w * k}" height="${h * k}"/></clipPath></defs><g clip-path="url(#b${id})">${content}</g>${scaleBar}</svg>`
}
function overview() {
  let counts = []
  $('tiles').innerHTML = keys
    .map((key, j) => {
      const r = regions[key],
        meta = display[key],
        q = r.contacts[focus(r)]
      const cases = Object.entries(r.cases).filter(([name]) => name !== 'filling')
      const stats = [
        total(cases.map(([, s]) => s.presets.length)),
        total(cases.flatMap(([, s]) => Object.values(s.scans))),
        Object.values(r.parts).filter((p) => p.solid).length,
        r.checkedPairs,
        r.contacts.length,
        r.contacts.filter((t) => t.native.cells > 0).length,
        r.contacts.filter((t) => coverage(t) > 0).length,
      ]
      counts.push(stats)
      return `<a class="tile" href="#${key}"><div class="mini">${draw(q.section, false, true, 'tile' + j)}</div><div class="text"><b>${esc(meta.title)} ↗</b><span class="tileNames"><span>${esc(meta.names[0])}</span> / <span>${esc(meta.names[1])}</span></span><span class="fact">${esc(meta.fact)}</span>${nameTag(meta)}</div></a>`
    })
    .join('')
  const sums = counts[0].map((_, i) => total(counts.map((s) => s[i])))
  const [presets, steps, parts, pairs, overlaps, cells, exposed] = sums
  $('lede').innerHTML =
    `Of <b>${fmt(pairs)} pairs</b> checked together, <b>${fmt(overlaps)}</b> share volume. Of those, ${fmt(overlaps - cells)} have no shared grid cell. Some contacts are intentional.`
  const rows = counts.map((group, j) =>
    tableRow([`<a href="#${keys[j]}">${esc(display[keys[j]].title)}</a>`, ...group.map((v) => fmt(v))]),
  )
  rows.push(tableRow(['<strong>Total</strong>', ...sums.map((v) => '<strong>' + fmt(v) + '</strong>')]))
  $('stats').innerHTML = tbody(
    ['Region', 'Presets', 'Positions', 'Solids', 'Pairs tested', 'Overlap', 'Shared cells¹', 'Beam hit¹'],
    rows,
  )
  $('limits').textContent =
    '¹ Counts of pairs with shared cell centers, then pairs reached by at least one saved beam. The filling control contributes geometry to the pair inventory. The position and beam columns count standard acquisitions only. Three open surfaces have no solid measurement.'
  $('choose').innerHTML = keys.map((k) => opt(k, display[k].title)).join('')
}

let key,
  r,
  page = 0,
  mode = 'pairs',
  choice,
  kind
const pagesize = 12
const score = (v, label) => `<div><b>${esc(v)}</b><span>${esc(label)}</span></div>`
function section(p, lead, meta, names) {
  const s = p.section
  if (!s) return '<p>No closed solid section available for this surface.</p>'
  const example = r.example
  const fig = (title, note, image, caption) =>
    `<figure><header>${esc(title)}<small>${esc(note)}</small></header><div class="image">${image}</div><figcaption>${caption}</figcaption></figure>`
  let cells = total(s.runs.filter((item) => item[3] === (names.length === 2 ? 3 : 1)).map((item) => item[2]))
  const term = names.length === 2 ? 'shared' : 'occupied'
  const pic = lead
    ? fig(
        'Saved opening',
        'Position ' + example.position,
        `<img src="data:image/png;base64,${images[key]}" alt="Original grayscale simulator capture for ${esc(example.view)}">`,
        `<strong>${esc(viewTitle(example.view))}</strong> · A different plane. See the sweep below.`,
      )
    : ''
  return `<div class="stage">
 <div class="legend"><span><i class="chip a"></i>${esc(names[0])}</span>
 ${names.length === 2 ? `<span><i class="chip b"></i>${esc(names[1])}</span><span><i class="chip both"></i>Shared interior</span>` : ''}
 <small>Local XY cut · Model dimensions</small></div>
 <div class="figures ${lead ? '' : 'twice'}">
 ${fig('Original surfaces', 'Z ' + fmt(s.planeMm, 3) + ' mm', draw(s, false, false, 'source'), `<strong>${fmt(s.areaMm2)} mm²</strong> ${term} on this cut.`)}
 ${fig('Native grid', 'Z ' + fmt(s.sampleMm, 3) + ' mm', draw(s, true, false, 'grid'), s.outsideGrid ? 'Outside the sampling grid.' : `<strong>${fmt(cells)} ${term} cell${cells === 1 ? '' : 's'}</strong> in this crop.`)}
 ${pic}
 </div><div class="gridlegend">The first two panels use the same field. ${s.sampleMm === s.planeMm ? 'Both use a grid-aligned cut.' : 'The nearest grid plane is ' + fmt(Math.abs(s.sampleMm - s.planeMm), 3) + ' mm from the source cut.'} Cell spacing is ${numeric(r.grid.spacing)} mm. ${names.length === 2 ? 'Colors show source membership before material assignment.' : ''}</div></div>`
}
function viewTitle(id) {
  const row = report.stops.find((t) => t.scan === id)
  return row ? row.guide + ' · ' + row.label : id
}
function sweep(q) {
  const ex = r.example
  const exposure = q.uses[ex.state].exposure[ex.view] ?? { center: [], sidesOnly: [] }
  const trace = ex.cuts.map((t, i) => (t.shared > 0 ? i + 1 : 0)).filter((n) => n)
  const timeline = (name, main, other = []) => {
    const bars = ex.cuts
      .map((t, i) => {
        const hit = main.includes(i + 1),
          seen = other.includes(i + 1)
        const title = `Position ${i + 1} · ${hit ? 'hit' : seen ? 'side only' : 'no hit'} · ${fmt(t.shared)} mm² mesh overlap`
        return `<span title="${esc(title)}" class="${hit ? 'on' : seen ? 'side' : ''} ${i + 1 === ex.position ? 'at' : ''}"></span>`
      })
      .join('')
    return `<div class="meter"><b>${esc(name)}</b><div class="ticklines" style="grid-template-columns:repeat(${ex.cuts.length},1fr)" aria-label="${esc(name)} · ${ranges(main)}, side only ${ranges(other)}">${bars}</div><b>${main.length + other.length} / ${ex.cuts.length} positions</b></div>`
  }
  const exact = ex.cuts[ex.position - 1].shared
  $('sweep').innerHTML = `<h3>${esc(viewTitle(ex.view))} · What the saved sweep crosses</h3>
 ${timeline('Mesh center plane', trace)}
 ${timeline('Native beam', exposure.center, exposure.sidesOnly)}
 <p>Teal marks a center hit. Amber stripes mark a hit through the side samples alone. The outlined opening has ${fmt(exact)} mm² shared on its exact center plane.</p>
 <details><summary>Position numbers</summary><p>Source planes &nbsp; ${ranges(trace)}<br>Center samples &nbsp; ${ranges(exposure.center)}<br>Side samples alone &nbsp; ${ranges(exposure.sidesOnly)}</p></details>`
}
function sectionSummary(q, one, lead) {
  const v = q.solid,
    n = q.native
  if (!v)
    return (
      '<p class="callout">This role is excluded from all solid-volume and pair counts. ' +
      esc(q.unavailable) +
      '.</p>'
    )
  if (!one) {
    const volumes = q.parts.map((p) => r.parts[p].solid.mm3)
    const pct = volumes.map((m) => fmt((100 * v.mm3) / m, 1) + '%')
    let text = `Shared volume accounts for <b>${pct[0]}</b> of the first solid and <b>${pct[1]}</b> of the second. `
    if (!n.cells)
      text +=
        'No native center falls inside both. This may be a small seam, subcell structure or out-of-grid geometry. '
    if (q.parts.some((p) => r.parts[p].crossesGrid))
      text +=
        'At least one source extends beyond the regional grid. Grid counts describe the in-bounds portion only. '
    if (lead) text += esc(display[key].next)
    return `<p class="callout">${text}</p>`
  }
  const role = n.cells
    ? 'The sampled mask contains ' + fmt(n.cells) + ' cells.'
    : 'No native center lands in the source solid. Check thin surfaces and any detail overlays before inferring a missing feature.'
  return `<p class="callout">${role} ${q.crossesGrid ? 'This mesh extends outside the grid. ' : ''}Shell and cell counts are clues. A single authored part can contain several intentional components.</p>`
}
function detailRow(row, one) {
  const native = row.native
  const values = (arr) =>
    arr.length
      ? arr
          .slice(0, 10)
          .map((v) => fmt(v))
          .join(' · ') + (arr.length > 10 ? ' …' : '')
      : 'none'
  return `<p><b>${one ? 'Part' : 'Intersection'}</b> · ${fmt(row.solid.mm3, 6)} mm³ net. ${row.solid.pieces.length} positive shell(s) and ${row.solid.cavities} enclosed void(s).</p><p>Face-connected groups · ${native.faces.length}. Largest sizes in cells &nbsp; ${values(native.faces)}<br>With diagonal neighbors · ${native.corners.length}. Largest sizes &nbsp; ${values(native.corners)}</p>`
}
function information(p, one, lead) {
  const states = one ? uses(r, choice) : Object.entries(p.uses)
  let views = [],
    materials = [],
    sources = []
  for (const [label, use] of states) {
    const c = r.cases[label]
    for (const [id, len] of Object.entries(c.scans)) {
      const x = use.exposure?.[id] ?? { center: [], sidesOnly: [] }
      views.push({ name: label, id, len, x, hits: hits(x) })
    }
    const cells = Object.entries(use.materials ?? {}).sort((a, b) => b[1] - a[1])
    materials.push(
      tableRow([esc(label), esc(cells.map(([k, n]) => '#' + k + ' × ' + fmt(n)).join(' · ') || '—')]),
    )
  }
  for (const id of one ? [choice] : p.parts) {
    const role = r.parts[id]
    const names = [...new Set(uses(r, id).flatMap(([, v]) => v.names))]
    sources.push(
      `<p><b>${esc(names.join(' / '))}</b> · ${esc(role.ref ?? 'No exact display export matched in the AssetKit index')}<br><code>${esc(id)}</code><br><code>${esc(role.sha256)}</code></p>`,
    )
  }
  const content = views
    .sort((a, b) => b.hits - a.hits || a.id.localeCompare(b.id))
    .map((v) =>
      tableRow([
        esc(viewTitle(v.id)) + '<small>' + esc(v.id) + '</small>',
        esc(v.name),
        v.hits + ' / ' + v.len,
        ranges(v.x.center),
        ranges(v.x.sidesOnly),
      ]),
    )
  const probes = [],
    seams = []
  for (const [label, c] of Object.entries(r.cases)) {
    for (const x of c.probes) {
      probes.push(tableRow([esc(label), esc(x.parts.join(' → ')), esc(x.relation), esc(x.native)]))
    }
    for (const x of c.interfaces) {
      seams.push(
        tableRow([
          esc(label),
          esc(x.parts.join(' → ')),
          (x.capped ? '≥ ' : '') + fmt(x.gapMm, 3) + ' mm',
          fmt(x.interface.cells),
        ]),
      )
    }
  }
  const checks =
    lead && r.example.verification
      ? `<p>Independent local raster estimates · ${r.example.verification.map((x) => fmt(x.mm3, 5) + ' mm³ at ' + x.pitch + ' mm pitch').join(' and ')}. The second grid changes the sampling axis.</p>`
      : ''
  const hitCount = views.filter((v) => v.hits && v.name !== 'filling').length
  const title =
    hitCount +
    ' of ' +
    views.filter((v) => v.name !== 'filling').length +
    ' standard acquisitions sample ' +
    (one ? 'this part' : 'this contact')
  return (
    (p.solid
      ? `<details ${hitCount ? 'open' : ''}><summary>${title}</summary>
 <p>Rows list positions in the saved window. A dash means no sampled hit. Keep the other views as controls for any future edit. Filling uses the same paths with a separate valve state.</p>
 <div class="hscroll">${tbody(['Preset or plane', 'Configuration', 'Hits', 'Center positions', 'Side only'], content)}</div></details>
 <details><summary>Connectivity and material labels</summary>${detailRow(p, one)}${checks}
 <p>The numbers below are material IDs sampled at the same centers after layer assignment. Different anatomical roles can have one material. The material count does not prove identity.</p>
 <div class="hscroll">${tbody(['Configuration', 'Material ID × cell count'], materials)}</div></details>`
      : '') +
    `<details><summary>Relationship checks in this region</summary>
 <p>Advisory queries only. Separate means no shared samples. Inside tests the first role within the second. Single-join expects one shared group. Sensitive means diagonal connectivity changes the answer. Intersect checks for shared cells. A grid mismatch calls for a look at the source.</p>
 <div class="hscroll">${tbody(['Case', 'Roles in order', 'Question', 'Grid result'], probes)}</div>
 ${seams.length ? `<p>For a possible join, the interface includes shared cells and face neighbors. Zero distance alone cannot distinguish touching from penetrating. The search stops at 50 mm.</p><div class="hscroll">${tbody(['Case', 'From → to', 'Source gap', 'Interface cells'], seams)}</div>` : ''}</details>
 <details><summary>Registered sources</summary>${sources.join('')}<p>Study <code>${esc(report.study)}</code></p></details>`
  )
}

function showArticle() {
  const one = kind === 'part',
    lead = !one && choice === focus(r)
  const row = one ? r.parts[choice] : r.contacts[choice]
  const meta = display[key],
    names = lead ? meta.names : one ? [tidy(row.role)] : row.roles.map(tidy)
  const title = lead ? meta.pair : names.join(' and ')
  const desc = lead
    ? meta.why
    : one
      ? 'Measure the registered part before its material is combined with other tissues.'
      : 'These two source masks occupy the same registered volume. Check the intended anatomical relationship before judging the overlap.'
  $('head').innerHTML =
    `<div class="sectiontop"><h1 id="caseTitle">${esc(title)}</h1>${lead ? nameTag(meta) : '<span class="tag">Measurement</span>'}</div><p id="excerpt">${esc(desc)}</p>`
  $('diagram').innerHTML = section(row, lead, meta, names)
  let scores = ''
  if (row.solid) {
    const n = row.native
    scores =
      score(fmt(row.solid.mm3) + ' mm³', one ? 'Net part volume' : 'Shared volume') +
      score(fmt(n.cells), one ? 'Native cells' : 'Shared native cells')
    if (one)
      scores +=
        score(row.solid.pieces.length, 'Positive boundary shells') +
        score(n.corners.length, 'Sampled groups · 26 neighbors')
    else {
      const pos = coverage(row)
      const available = total(
        Object.keys(row.uses)
          .filter((k) => k !== 'filling')
          .flatMap((k) => Object.values(r.cases[k].scans)),
      )
      scores += score(n.corners.length, 'Shared groups · 26 neighbors')
      scores += available
        ? score(fmt(pos) + ' / ' + fmt(available), 'Saved positions with beam hits')
        : score(fmt(coverage(row, true)), 'Filling positions only')
    }
  }
  $('scores').innerHTML = scores
  $('sweep').hidden = !lead
  if (lead) sweep(row)
  $('finding').innerHTML = sectionSummary(row, one, lead)
  $('use').innerHTML = information(row, one, lead)
  document.title = meta.title + ' · AssetKit occupancy'
}
function listing() {
  const pair = mode === 'pairs',
    filter = $('filter').value.toLowerCase().trim().split(/\s+/),
    state = $('state').value
  let records = pair ? r.contacts.map((q, i) => [i, q]) : Object.entries(r.parts)
  const allUses = (v, id) => (pair ? Object.keys(v.uses) : uses(r, id).map(([k]) => k))
  const names = (q) => (pair ? q.roles.join(' + ') : q.role)
  const positions = (q) => coverage(q, true)
  const sorter = $('sort').value
  const amount = (q) =>
    sorter === 'hits'
      ? positions(q)
      : sorter === 'volume'
        ? q.solid?.mm3
        : sorter === 'fragments'
          ? q.native?.corners.length
          : q.native?.cells
  records = records.filter(([id, q]) => {
    const cases = allUses(q, id)
    const labels = (
      names(q) +
      ' ' +
      cases.join(' ') +
      ' ' +
      (pair ? q.parts : [id]).flatMap((p) => uses(r, p).flatMap(([, v]) => v.names)).join(' ')
    )
      .toLowerCase()
      .replaceAll('-', ' ')
    return (
      (!state || cases.includes(state)) && filter.every((word) => labels.includes(word.replaceAll('-', ' ')))
    )
  })
  records.sort((a, b) =>
    sorter === 'name' ? names(a[1]).localeCompare(names(b[1])) : (amount(b[1]) ?? -1) - (amount(a[1]) ?? -1),
  )
  page = Math.max(0, Math.min(page, Math.ceil(records.length / pagesize) - 1))
  const list = records.slice(page * pagesize, (page + 1) * pagesize)
  const lines = list.map(([id, q]) => {
    const cases = allUses(q, id)
    const ref = pair ? 'contact/' + id : 'part/' + encodeURIComponent(id)
    const label = esc(tidy(names(q)))
    return `<tr class="${id === choice ? 'active' : ''}"><td><b>${label}</b><small>${esc(cases.join(' · '))}</small></td>
  <td>${q.solid ? fmt(q.solid.mm3) : 'Open'}</td><td>${q.native ? fmt(q.native.cells) : '—'}</td>
  <td>${q.native ? fmt(q.native.corners.length) : '—'}</td>
  <td>${pair ? fmt(positions(q)) : q.solid ? fmt(q.solid.pieces.length) : '—'}</td>
  <td><a class="button" aria-label="Inspect ${label}" href="#${key}/${ref}">Inspect</a></td></tr>`
  })
  $('list').innerHTML = records.length
    ? tbody(
        [
          pair ? 'Pair' : 'Part',
          'Volume (mm³)',
          'Cells',
          'Groups (26)',
          pair ? 'Hits incl. filling' : 'Solid shells',
          '',
        ],
        lines,
      )
    : '<p>No matches. Change the configuration or search term.</p>'
  $('count').textContent = records.length
    ? page * pagesize + 1 + '–' + (page * pagesize + list.length) + ' of ' + records.length
    : '0 matches'
  $('prevPage').disabled = page === 0
  $('nextPage').disabled = (page + 1) * pagesize >= records.length
}
function setMode(value) {
  mode = value
  page = 0
  const pairs = mode === 'pairs'
  $('pairs').setAttribute('aria-pressed', pairs)
  $('parts').setAttribute('aria-pressed', !pairs)
  $('sort').innerHTML =
    opt('volume', 'Volume · largest first') +
    opt('cells', 'Cells · most first') +
    opt('fragments', 'Sampled groups · most first') +
    (pairs ? opt('hits', 'Beam hits · most first') : '') +
    opt('name', 'Name')
  listing()
}
function openRegion() {
  const split = location.hash.slice(1).split('/')
  let id = split[0]
  if (!keys.includes(id)) {
    $('home').hidden = false
    $('inspector').hidden = true
    document.title = 'Occupancy & connectivity · AssetKit'
    if (id === 'coverage' || id === 'methods') $(id).scrollIntoView()
    else window.scrollTo(0, 0)
    return
  }
  const changed = key !== id
  key = id
  r = regions[key]
  $('home').hidden = true
  $('inspector').hidden = false
  $('choose').value = key
  kind = split[1] === 'part' ? 'part' : 'contact'
  if (kind === 'part') {
    try {
      choice = decodeURIComponent(split[2])
    } catch {
      choice = ''
    }
    if (!Object.hasOwn(r.parts, choice)) {
      choice = focus(r)
      kind = 'contact'
    }
  } else {
    const j = Number(split[2])
    choice = Number.isInteger(j) && j >= 0 && j < r.contacts.length ? j : focus(r)
  }
  if (changed || !split[1]) {
    $('filter').value = ''
    $('state').innerHTML =
      opt('', 'All configurations') +
      Object.keys(r.cases)
        .map((k) => opt(k, k))
        .join('')
    setMode(kind === 'part' ? 'parts' : 'pairs')
  } else if ((kind === 'part') !== (mode === 'parts')) setMode(kind === 'part' ? 'parts' : 'pairs')
  else listing()
  showArticle()
  window.scrollTo(0, 0)
  if (split[1]) $('article').focus({ preventScroll: true })
}
$('filter').oninput =
  $('state').onchange =
  $('sort').onchange =
    () => {
      page = 0
      listing()
    }
$('prevPage').onclick = () => {
  page--
  listing()
}
$('nextPage').onclick = () => {
  page++
  listing()
}
$('parts').onclick = () => setMode('parts')
$('pairs').onclick = () => setMode('pairs')
$('choose').onchange = () => {
  location.hash = $('choose').value
}
$('lead').onclick = () => {
  if (location.hash === '#' + key) openRegion()
  else location.hash = key
}
$('next').onclick = () => {
  location.hash = keys[(keys.indexOf(key) + 1) % keys.length]
}
$('browse').onclick = (e) => {
  e.preventDefault()
  $('inventory').focus()
  $('inventory').scrollIntoView()
}
$('list').onclick = (e) => {
  const link = e.target.closest('a')
  if (link && link.hash === location.hash) {
    e.preventDefault()
    openRegion()
  }
}
window.addEventListener('hashchange', openRegion)
overview()
openRegion()
