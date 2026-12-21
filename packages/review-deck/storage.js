const $ = (id) => document.getElementById(id)
const deck = JSON.parse($('deck').textContent)
const { views, scopes, labels, snapshot } = deck
const outcomes = ['Reviewed', 'Flagged', 'Revisit']
const prefix = 'med-assets:' + deck.id + ':'
const pending = new Map()
const noteKey = (i) => prefix + views[i].id
const markKey = (i) => prefix + 'mark:' + views[i].id
let storageUnavailable = false
function readLocal(key) {
  if (pending.has(key)) return pending.get(key)
  try {
    return localStorage.getItem(key) || ''
  } catch {
    storageUnavailable = true
    return ''
  }
}
const notes = views.map((_, i) => ({
  text: readLocal(noteKey(i)),
  mark: outcomes.indexOf(readLocal(markKey(i))),
}))
function save(key, value) {
  try {
    localStorage.setItem(key, value)
    pending.delete(key)
  } catch {
    pending.set(key, value)
  }
  storageStatus('Saved locally')
}
function storageStatus(message = '') {
  $('status').textContent = pending.size
    ? 'In memory only · Export before leaving'
    : storageUnavailable
      ? 'Browser storage unavailable'
      : message
}
window.addEventListener('beforeunload', (e) => {
  if (pending.size) {
    e.preventDefault()
    e.returnValue = true
  }
})
// Preserve the original view → note export. Marks are a separate, local aid.
function exportRecords(marks) {
  storageUnavailable = false
  const entries = []
  views.forEach((v, i) => {
    const value = readLocal(marks ? markKey(i) : noteKey(i))
    if (value) entries.push([v.id, value])
  })
  const kind = marks ? 'marks' : 'notes'
  if (storageUnavailable && !entries.length) {
    notify('Stored ' + kind + ' unavailable. Nothing exported.')
    return
  }
  try {
    const a = document.createElement('a')
    a.download = deck.id + '-' + kind + '.json'
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(Object.fromEntries(entries), null, 2)], { type: 'application/json' }),
    )
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1500)
    notify(
      storageUnavailable
        ? 'Exported available ' + kind + '. Browser storage could not be read.'
        : 'Exported ' + kind,
    )
  } catch {
    notify('Export unavailable. Copy unsaved ' + kind + ' before leaving.')
  }
}
