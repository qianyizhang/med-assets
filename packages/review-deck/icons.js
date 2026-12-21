const app = document.querySelector('#app'),
  dialog = document.querySelector('dialog')
const paths = {
  back: 'm14 6-6 6 6 6',
  next: 'm10 6 6 6-6 6',
  close: 'M6 6l12 12M6 18 18 6',
  logo: 'M3 17a15 15 0 0 0 18 0L14 4h-4zM6 12a11 11 0 0 0 12 0M9 8a6 6 0 0 0 6 0',
  expand: 'M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6',
  B: 'M2 4h20v16H2zM12 4v16',
  overlay: 'm2 9 10-6 10 6-10 6zM2 14l10 6 10-6',
  flag: 'M5 21V4c5-4 9 4 15 0v10c-6 4-10-4-15 0',
  done: 'm4 12 5 5L20 6',
  revisit: 'M3 5v6h6M4 11a8 8 0 1 1 2 7',

  down: 'm6 9 6 6 6-6',
  info: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-10v5m0-9v.5',
}
const icon = (k) =>
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="' +
  paths[k] +
  '"/></svg>'
Object.assign(paths, {
  left: 'M3 4h18v16H3zM9 4v16M14 9l-3 3 3 3',
  right: 'M3 4h18v16H3zM15 4v16M10 9l3 3-3 3',
  focal: 'M2 4h20v16H2zM15 4v16m0-8h7',
  key: 'M2 5h20v14H2zM6 9h.2m3.8 0h.2m3.8 0h.2m3.8 0h.2M6 12h.2m3.8 0h.2m3.8 0h.2m3.8 0h.2M8 15h8',
  export: 'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',

  restore: 'M9 3v6H3m12-6v6h6M3 15h6v6m6 0v-6h6',
})
