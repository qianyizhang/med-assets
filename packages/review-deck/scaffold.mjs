import { mkdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { writeDeck } from './build.mjs'

// An executable example with no dependency on a hydrated campaign.
export function scaffold(directory) {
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
  save('deck.json', JSON.stringify(deck, null, 2) + '\n')
  writeDeck(deck, join(directory, 'index.html'), { root: directory })
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (!process.argv[2]) throw Error('Usage: node packages/review-deck/scaffold.mjs NEW_DIRECTORY')
  scaffold(resolve(process.argv[2]))
}
