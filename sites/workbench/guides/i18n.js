import { messages } from './messages.js'

const STORAGE_KEY = 'lang'

const META = {
  en: {
    htmlLang: 'en',
    title: 'Ultrasound Anatomy',
    desc: 'Practice ultrasound anatomy, landmarks, and probe angles across nine 3D regions.',
    toggle: '中文',
    toggleAria: '切换为中文',
  },
  zh: {
    htmlLang: 'zh-Hans',
    title: '超声解剖',
    desc: '在九大三维解剖区域中练习超声切面、解剖标志与探头角度。',
    toggle: 'EN',
    toggleAria: 'Switch language to English',
  },
}

const REGION_ZH = {
  Pregnancy: '妊娠',
  Abdomen: '腹部',
  Heart: '心脏',
  'Breast & axilla': '乳腺与腋窝',
  Carotid: '颈动脉',
  Thyroid: '甲状腺',
}

const SUBTITLE_ZH = {
  Early: '孕囊定位',
  'First trimester': '早孕期',
  '20 weeks': '孕 20 周',
  Late: '孕晚期',
  Adult: '成人',
}

function normalize(value) {
  if (!value) return null
  const lower = value.trim().toLowerCase()
  if (lower === 'zh' || lower.startsWith('zh-')) return 'zh'
  if (lower === 'en' || lower.startsWith('en-')) return 'en'
  return null
}

let current = normalize(globalThis.document?.documentElement.lang) || 'en'

export const isZh = () => current === 'zh'
export const localizeRegionName = (name) => (isZh() ? REGION_ZH[name] || name : name)
export const localizeRegionSubtitle = (sub) => (isZh() ? SUBTITLE_ZH[sub] || sub : sub)

export function t(key, params = {}) {
  const entry = messages[key]
  if (!entry) throw Error('Unknown Guides message: ' + key)
  return (entry[current] ?? entry.en).replace(/\{(\w+)\}/g, (_, name) => {
    if (!Object.hasOwn(params, name)) throw Error('Missing parameter ' + name + ' for ' + key)
    return String(params[name])
  })
}

export function initI18n(onChange) {
  const btn = document.getElementById('lang-toggle')
  const desc = document.querySelector('meta[name="description"]')
  // The welcome screen also works before the module has downloaded.
  const welcome = [...document.querySelectorAll('#loading [data-zh]')].map(el => ({
    el, en: el.dataset.en ?? el.textContent, zh: el.dataset.zh,
  }))
  const bindings = []
  for (const attr of ['textContent', 'title', 'placeholder', 'aria-label']) {
    const marker = attr === 'textContent' ? 'data-i18n' : 'data-i18n-' + attr
    for (const el of document.querySelectorAll('[' + marker + ']')) {
      const key = el.getAttribute(marker)
      bindings.push(() => {
        if (attr === 'textContent') el.textContent = t(key)
        else el.setAttribute(attr, t(key))
      })
    }
  }

  const apply = (nextLang, notify = false) => {
    current = nextLang === 'zh' ? 'zh' : 'en'
    const meta = META[current]
    document.documentElement.lang = meta.htmlLang
    document.title = meta.title
    if (desc) desc.content = meta.desc
    for (const item of welcome) item.el.textContent = item[current]
    for (const render of bindings) render()
    if (btn) {
      btn.textContent = meta.toggle
      btn.setAttribute('aria-label', meta.toggleAria)
    }
    if (notify) onChange?.(current)
  }

  apply(current, false)

  btn?.addEventListener('click', () => {
    const next = current === 'en' ? 'zh' : 'en'
    try {
      localStorage.setItem(STORAGE_KEY, next)
    } catch {
      /* ignore blocked storage */
    }
    try {
      const url = new URL(location.href)
      if (url.searchParams.has('lang')) {
        url.searchParams.set('lang', next)
        history.replaceState(history.state, '', url.href)
      }
    } catch {
      /* ignore history restrictions */
    }
    apply(next, true)
  })

  window.addEventListener('storage', (event) => {
    if (event.key !== STORAGE_KEY || normalize(new URLSearchParams(location.search).get('lang'))) return
    const next = normalize(event.newValue)
    if (next && next !== current) apply(next, true)
  })
}
