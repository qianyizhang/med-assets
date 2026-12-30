// Shared markup for the local inventory, its viewer and the review queue.

export const $ = (q) => document.querySelector(q),
  $$ = (q) => [...document.querySelectorAll(q)]
export const esc = (x) =>
  String(x ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )

export const link = (page = '', id = '', key = '') =>
  '#' + page + (id ? '/' + encodeURIComponent(id) : '') + (key ? '/' + encodeURIComponent(key) : '')
export const option = (val, text, selected) =>
  '<option value="' +
  esc(val) +
  '" ' +
  (val === selected ? 'selected' : '') +
  '>' +
  esc(text) +
  '</option>'

export const keys = (e) => e.revision + ' / ' + e.id + ' · ' + e.format.toUpperCase()

export const label = (s) => '<span class="badge ' + esc(s) + '">' + esc(s) + '</span>'

export function attachCopy(select, label, fixedKey, noun = 'ID') {
  const selectedKey = () => fixedKey ?? select.value
  const button = document.createElement('button')
  button.className = 'copy-id'
  button.type = 'button'
  button.setAttribute('aria-label', label)
  button.innerHTML =
    '<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><rect x="5" y="5" width="9" height="9" rx="1.5"/><path d="M3 11H2a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v1"/></svg><span aria-live="polite">Copy ID</span>'
  const caption = button.lastElementChild
  let timer
  function reset() {
    clearTimeout(timer)
    caption.textContent = 'Copy ' + noun
    button.title = label + ' · ' + selectedKey()
  }
  reset()
  select.addEventListener('change', reset)
  button.onclick = async () => {
    const key = selectedKey()
    try {
      await navigator.clipboard.writeText(key)
      if (!button.isConnected || key !== selectedKey()) return
      clearTimeout(timer)
      caption.textContent = 'Copied'
      timer = setTimeout(reset, 1600)
    } catch {
      if (!button.isConnected || key !== selectedKey()) return
      const dialog = document.createElement('dialog')
      dialog.className = 'manual-copy'
      dialog.innerHTML =
        '<form method="dialog"><label>Copy the selected ' +
        noun +
        ' with ⌘C or Ctrl+C<input readonly></label><button>Done</button></form>'
      const field = dialog.querySelector('input')
      field.value = key
      dialog.onclose = () => dialog.remove()
      document.body.append(dialog)
      dialog.showModal()
      field.select()
    }
  }
  select.after(button)
  return button
}
export const details = (title, html, open = false) =>
  html
    ? '<details ' +
      (open ? 'open' : '') +
      '><summary>' +
      esc(title) +
      '</summary>' +
      html +
      '</details>'
    : ''
export const path = (p) => (p ? '<code>' + esc(p) + '</code>' : '')

export const unique = (rows) => [...new Set(rows)]
export const arrow = '<span class="arrow" aria-hidden="true">↗</span>'
export const mark =
  '<svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="10" cy="10" r="8"/><path d="m6 10 3 3 5-6"/></svg>'
const lens =
  '<svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="8" cy="8" r="5.7"/><path d="m12 12 5.5 5.5"/></svg>'

export const labels = (values) => Object.fromEntries(values.map((v) => [v, v]))

export const num = (n) => n.toLocaleString('en')

export const go = (url, text) =>
  '<a class="jump" href="' + esc(url) + '">' + esc(text) + arrow + '</a>'
export const button = (url, text) =>
  '<a class="action" href="' +
  esc(url) +
  '">' +
  esc(text) +
  ' <span aria-hidden="true">→</span></a>'
export const thumb = (a, e) =>
  a && e
    ? '<span class="thumb"><img alt="" data-id="' +
      esc(a.id) +
      '" data-key="' +
      esc(e.key) +
      '" data-message="—"></span>'
    : ''
export const searchBox = (id, title, value = '') =>
  '<label class="lookup">' +
  lens +
  '<input type="search" id="' +
  id +
  '" aria-label="' +
  esc(title) +
  '" placeholder="' +
  esc(title) +
  '" value="' +
  esc(value) +
  '"></label>'

export const heading = (title, end = '') =>
  '<div class="page-title"><h1>' + esc(title) + '</h1>' + end + '</div>'

export function chooser(id, name, options, value, allName) {
  return (
    '<label class="field"><span>' +
    esc(name) +
    '</span><select id="' +
    id +
    '">' +
    option('', allName || 'All', value) +
    Object.entries(options)
      .map(([key, v]) => option(key, v, value))
      .join('') +
    '</select></label>'
  )
}

export const line = (url, name, value) =>
  '<a class="line" href="' +
  esc(url) +
  '"><span>' +
  esc(name) +
  '</span><b>' +
  esc(value) +
  arrow +
  '</b></a>'
export const table = (head, rows, cls = '') =>
  '<div class="tabular"><table class="' +
  cls +
  '"><thead><tr>' +
  head.map((h) => '<th scope="col">' + esc(h) + '</th>').join('') +
  '</tr></thead><tbody>' +
  rows.join('') +
  '</tbody></table></div>'
const compact = (title, rows) =>
  '<select class="compact-nav" data-navigate aria-label="' +
  esc(title) +
  '">' +
  rows.map(([url, name, n, on]) => option(url, name + ' · ' + num(n), on ? url : '')).join('') +
  '</select>'
export const menu = (title, rows) =>
  '<aside aria-label="' +
  esc(title) +
  '"><h3>' +
  esc(title) +
  '</h3>' +
  compact(title, rows) +
  rows
    .map(
      ([url, name, n, on]) =>
        '<a class="group ' +
        (on ? 'on' : '') +
        '" ' +
        (on ? 'aria-current="page"' : '') +
        ' href="' +
        esc(url) +
        '">' +
        esc(name) +
        '<span>' +
        num(n) +
        '</span></a>',
    )
    .join('') +
  '</aside>'
