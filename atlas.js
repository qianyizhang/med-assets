import frames from './frames.json' with { type: 'json' }

const base = 'https://med-assets-model-survey.landy123007.chatgpt.site/ultrasound-player/'
const studies = [
  {
    title: 'Fetal heart', icon: 'heart', region: '20 weeks', path: 'sweeps/pregnancy-mid-heart/',
    views: [
      [8, 'Four chambers', 'Four-chamber view'],
      [22, 'Left outflow', 'Left ventricular outflow'],
      [35, 'Right outflow', 'Right ventricular outflow'],
      [42, 'Three vessels', 'Three-vessel view'],
      [48, 'Vessels + trachea', 'Three vessels and trachea'],
    ],
  },
  {
    title: 'Fetal brain & face', icon: 'brain', region: '20 weeks', path: 'sweeps/pregnancy-mid-brain/',
    views: [
      [12, 'Ventricles', 'Transventricular head'],
      [20, 'Thalami', 'Transthalamic head'],
      [28, 'Posterior fossa'],
      [38, 'Nose & lip', 'Coronal nose and upper lip'],
      [48, 'Profile', 'Midsagittal profile'],
    ],
  },
  {
    title: 'Right kidney', icon: 'kidney', region: 'Right flank', path: 'sweeps/kidney-right/',
    views: [[12, 'Long axis'], [48, 'Short axis']],
  },
  {
    title: 'Gallbladder', icon: 'gallbladder', region: 'Abdomen', path: '',
    views: [[12, 'Long axis'], [48, 'Short axis']],
  },
]

const el = id => document.getElementById(id)
const cache = new Map()
let study, view, request
let mode = 'section'
let detail = false

// Only request the selected variant. Cache verified images for this page's lifetime.
async function load(path, alt) {
  request?.abort()
  const controller = new AbortController()
  request = controller
  const image = el('image')
  image.hidden = true
  el('retry').hidden = true
  el('message').hidden = false
  el('message').firstElementChild.textContent = 'Loading view…'
  el('status').textContent = 'Requesting frame…'
  const timer = setTimeout(() => controller.abort(), 15000)
  const cached = cache.has(path)
  try {
    if (!cached) {
      if (!Object.hasOwn(frames, path)) throw Error('Unknown frame')
      const response = await fetch(base + path, {
        credentials: 'omit', redirect: 'error', signal: controller.signal,
        integrity: 'sha256-' + frames[path],
      })
      if (!response.ok || response.headers.get('content-type') !== 'image/webp') throw Error('Invalid image')
      const blob = await response.blob()
      if (request !== controller) return
      cache.set(path, { url: URL.createObjectURL(blob), size: blob.size })
    }
    const { url, size } = cache.get(path)
    image.src = url
    image.alt = alt
    await image.decode()
    if (request !== controller) return
    el('message').hidden = true
    image.hidden = false
    el('status').textContent = (size / 1024).toFixed(1) + ' KiB · ' + (cached ? 'Cached' : 'Verified')
  } catch {
    if (request !== controller) return
    if (cache.has(path)) URL.revokeObjectURL(cache.get(path).url)
    cache.delete(path)
    el('message').firstElementChild.textContent = 'Couldn’t load this view.'
    el('status').textContent = 'Frame unavailable'
    el('retry').hidden = false
  } finally {
    clearTimeout(timer)
  }
}

function select(parent, index) {
  Array.from(el(parent).children).forEach((button, i) => {
    button.setAttribute('aria-pressed', i === index)
  })
}

function render() {
  const [number, short, title = short] = study.views[view]
  const frame = String(number).padStart(2, '0')
  const path = study.path + 'media/'
  const file = mode + '-' + frame + '.webp'
  el('title').textContent = title
  el('frame').textContent = 'Frame ' + frame
  el('detail').hidden = !frames[path + 'detail-' + file]
  el('detail').lastElementChild.textContent = detail ? 'Zoom out' : 'Zoom in'
  el('plus').style.display = detail ? 'none' : ''
  el('hint').textContent = mode === 'scan' ? 'Grayscale echoes from the model.' : 'Colors show the tissues in this slice.'
  select('views', view)
  for (const id of ['scan', 'section']) el(id).setAttribute('aria-pressed', id === mode)
  load(path + (detail ? 'detail-' : '') + file,
    study.title + ' · ' + title + (mode === 'scan' ? ', simulated B-mode' : ', tissue overlay'))
}

function choose(index) {
  study = studies[index]
  view = 0
  detail = false
  select('studies', index)
  el('study').textContent = study.title + '  /  ' + study.region
  el('views').replaceChildren(...study.views.map(([, label], i) => {
    const button = document.createElement('button')
    button.textContent = label
    button.onclick = () => { view = i; render() }
    return button
  }))
  render()
}

studies.forEach(({ title, icon, region, views }, i) => {
  const button = document.createElement('button')
  button.innerHTML = `<img src="organs.svg#${icon}" alt=""><span>${title}<small>${region} · ${views.length} views</small></span>`
  button.onclick = () => choose(i)
  el('studies').append(button)
})

function step(offset) {
  view = (view + offset + study.views.length) % study.views.length
  render()
}
el('prev').onclick = () => step(-1)
el('next').onclick = () => step(1)
document.addEventListener('keydown', event => {
  if (el('info').parentElement.open || event.altKey || event.metaKey || event.ctrlKey) return
  if (event.key === 'ArrowLeft') step(-1)
  if (event.key === 'ArrowRight') step(1)
})
el('about').onclick = () => document.querySelector('dialog').showModal()
el('detail').onclick = () => { detail = !detail; render() }
el('retry').onclick = render
for (const id of ['scan', 'section']) el(id).onclick = () => { mode = id; render() }
choose(0)
