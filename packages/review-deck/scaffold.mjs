import { mkdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { writeDeck } from './build.mjs'
import { writeTeachingReview } from './teaching.mjs'

// An executable example with no dependency on a hydrated campaign.
export function scaffold(directory, { teaching = false } = {}) {
  mkdirSync(directory)
  const save = (name, text) => writeFileSync(join(directory, name), text, { flag: 'wx' })
  const plate = (offset, stroke, background = '#0a1018') =>
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 420">
  <rect width="600" height="420" fill="${background}"/>
  <circle cx="300" cy="210" r="146" stroke="#63758a" stroke-width="2" fill="none"/>
  <path d="M300 26v368M116 210h368" stroke="#63758a" stroke-dasharray="5 6"/>
  <circle cx="${300 + offset}" cy="210" r="85" fill="none" stroke="${stroke}" stroke-width="7"/>
</svg>`
  save('before.svg', plate(-32, '#dddfe5'))
  save('after.svg', plate(0, '#dddfe5'))
  save('guide.svg', plate(0, '#80e3d0'))
  const deck = {
    id: 'alignment-demo',
    title: 'Alignment',
    views: [
      {
        id: 'alignment',
        title: 'Center alignment',
        group: 'Example',
        question: 'Does the inner ring share the center of the guide?',
        check: 'Hold Space to compare the horizontal shift against the fixed crosshair.',
        limit: 'Synthetic example for layout review only.',
        variants: [
          { id: 'aligned', label: 'Adjusted', src: 'after.svg', control: 'offset' },
          { id: 'offset', label: 'Before adjustment', src: 'before.svg' },
        ],
        references: [
          {
            id: 'before',
            label: 'Original position',
            src: 'before.svg',
            credit: 'Local example · before adjustment',
          },
        ],
        target: { id: 'guide', label: 'Centered guide', src: 'guide.svg' },
        details: [
          { title: 'Change', body: 'Only the inner ring moved. Its center shifted 32 units to the right.' },
        ],
      },
    ],
  }
  if (teaching) {
    save('offset-map.svg', plate(-32, '#80e3d0'))
    save('guide-map.svg', plate(0, '#80e3d0', '#112c30'))
    const view = deck.views[0]
    deck.revision = 'Synthetic fixture · v1'
    deck.labels = { scan: 'Image', clinical: 'Example', control: 'Paired', layer: 'Landmarks' }
    view.title = 'Ring alignment'
    view.initial = 'offset'
    view.check = 'Compare the gap on either side of the inner ring before revealing the landmarks.'
    view.limit = 'The left gap is smaller. The center crosshair still gives a useful orientation cue.'
    view.review = {
      severity: 'Limited',
      cause: 'The inner ring is drawn 32 units to the left of the guide center.',
      confidence: 'Confirmed in the fixture',
      test: 'Moving only the ring to the right equalized the two gaps.',
      recheck: 'Find equal gaps on both sides with the crosshair fixed, then check the vertical gaps.',
    }
    view.variants = [
      {
        id: 'offset',
        label: 'Current',
        src: 'before.svg',
        control: 'aligned',
        overlay: 'offset-map.svg',
        locator: [44.7, 50, 34, 48],
      },
      {
        id: 'aligned',
        label: 'Move right',
        role: 'trial',
        src: 'after.svg',
        control: 'offset',
        overlay: 'guide-map.svg',
        observation: 'The ring now sits evenly around the crosshair.',
      },
    ]
    view.references = [
      {
        id: 'centered',
        label: 'Centered ring',
        kind: 'illustration',
        src: 'guide.svg',
        credit: 'Local synthetic drawing',
        scope: 'Shape and position only',
        look: 'Find the intersection of the dashed lines. The green ring surrounds it evenly.',
        locator: [50, 50, 34, 48],
      },
    ]
    view.target = { id: 'current-map', label: 'Current landmarks', src: 'offset-map.svg' }
    view.details = [
      { title: 'Control', body: 'The two rings share the same radius and the same outer guide.' },
      { title: 'Independent reading', body: 'No blind reading in this synthetic example.' },
      { title: 'Form', body: 'Check that the entire inner ring stays round and unbroken after the move.' },
      { title: 'Orientation', body: 'Locate the center in the whole guide, inspect the ring, then return to the outer circle.' },
      { title: 'Owner review', body: 'Pending. Record what the reviewer would keep or revise before further work.' },
      { title: 'Decision', body: 'The gaps match geometrically. Recognition remains untested.' },
    ]
    save('deck.json', JSON.stringify(deck, null, 2) + '\n')
    return writeTeachingReview(deck, directory, { root: directory })
  }
  save('deck.json', JSON.stringify(deck, null, 2) + '\n')
  writeDeck(deck, join(directory, 'index.html'), { root: directory })
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2)
  const teaching = args[0] === '--teaching'
  if (teaching) args.shift()
  if (args.length !== 1 || args[0].startsWith('--'))
    throw Error('Usage: node packages/review-deck/scaffold.mjs [--teaching] NEW_DIRECTORY')
  scaffold(resolve(args[0]), { teaching })
}
