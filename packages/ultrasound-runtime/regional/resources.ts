import {openPacks} from './packs'

type Reader = Awaited<ReturnType<typeof openPacks>>['read']
let packed: Reader | undefined

async function bytes(url: URL, size?: number, received?: (bytes: number) => void) {
  const response = await fetch(url)
  if (!response.ok) throw Error('Could not load ' + url.pathname)
  if (!size || !response.body || !received) return new Uint8Array(await response.arrayBuffer())
  // Use the verified pack size even when the server omits Content-Length.
  const reader = response.body.getReader()
  const data = new Uint8Array(size)
  let offset = 0
  try {
    while (true) {
      const {done, value} = await reader.read()
      if (done) break
      if (offset + value.length > size) throw Error('Wrong pack size')
      data.set(value, offset)
      offset += value.length
      received(offset)
    }
  } finally {
    await reader.cancel()
  }
  if (offset !== size) throw Error('Wrong pack size')
  return data
}

export async function openPortable(study: string) {
  const pin = document.querySelector<HTMLMetaElement>('meta[name="guides-release"]')?.content
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)
  if (!pin || (!study && !local))
    throw Error('Private rehearsal requires a local server')
  if ((!local && location.protocol !== 'https:') || !globalThis.crypto?.subtle)
    throw Error('Use HTTPS or open the local preview on http://127.0.0.1 to verify scan files.')
  try {
    new DecompressionStream('deflate')
  } catch {
    throw Error('This browser cannot decompress scan files. Update your browser and reload.')
  }
  const root = new URL('./packs/', document.baseURI)
  const manifest = await bytes(new URL('./release.json', document.baseURI))
  const index = JSON.parse(new TextDecoder().decode(manifest))
  if (study && (index.candidate?.study !== study || index.members?.['api/volumetric']?.sha256 !== study))
    throw Error('Different Guides candidate')
  const cache = await globalThis.caches?.open('ultrasound-guides-v1').catch(() => undefined)
  const reader = await openPacks(manifest, pin,
    (key, size, received) => bytes(new URL(key + '.bin', root), size, received), cache, root)
  packed = reader.read
  return reader.watch
}

export async function resource(path: string, signal?: AbortSignal) {
  if (!packed) return fetch(path, {signal})
  signal?.throwIfAborted()
  const data = await packed(decodeURIComponent(path.slice(1)))
  signal?.throwIfAborted()
  return new Response(data)
}

export function packedReader() {
  return packed
}
