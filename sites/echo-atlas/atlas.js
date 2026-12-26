import delivery from './frames.json?v=96d43ce8' with { type: 'json' }

const { pack, frames } = delivery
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

// Keep the first two images independent. Other WebPs occupy exact ranges in one pack.
let wholePack
async function verify(blob, expected) {
  if (blob.size !== expected.size) throw Error('Unexpected byte count')
  const hash = await crypto.subtle.digest('SHA-256', await blob.arrayBuffer())
  if (btoa(String.fromCharCode(...new Uint8Array(hash))) !== expected.sha256) {
    throw Error('Frame verification failed')
  }
}

async function readFrame(frame, signal) {
  const { offset, size, url } = frame
  const options = { credentials: 'omit', redirect: 'error', signal }
  let image
  if (url) {
    const response = await fetch(url, options)
    if (response.status !== 200 || response.headers.get('content-type') !== 'image/webp') {
      throw Error('Invalid frame response')
    }
    image = await response.blob()
  } else {
    if (!wholePack) {
      const response = await fetch(pack.url, {
        ...options, headers: { Range: `bytes=${offset}-${offset + size - 1}` },
      })
      if (response.headers.get('content-type') !== 'application/octet-stream') {
        throw Error('Invalid pack response')
      }
      if (response.status === 206) {
        image = new Blob([await response.arrayBuffer()], { type: 'image/webp' })
      } else if (response.status === 200) {
        // Some networks ignore Range. Verify and keep that one response for later views.
        const full = await response.blob()
        await verify(full, pack)
        wholePack = full
      } else {
        throw Error('Pack unavailable')
      }
    }
    if (!image) image = wholePack.slice(offset, offset + size, 'image/webp')
  }
  await verify(image, frame)
  return image
}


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
      const blob = await readFrame(frames[path], controller.signal)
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
