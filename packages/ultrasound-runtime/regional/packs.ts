// Portable delivery v1. The study and renderer keep their own independent identities.
type Codec = 'deflate' | 'planar' | 'mesh' | 'xor'
type Member = {
  pack: string
  offset: number
  length: number
  size: number
  sha256: string
  codec: Codec
  base?: string
}
type Bytes = Uint8Array<ArrayBuffer>
type Source = (pin: string) => Promise<Bytes>
type Index = { version: 1; packs: Record<string, number>; members: Record<string, Member> }

const hash = (value: unknown) => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value)
const count = (value: number) => Number.isSafeInteger(value) && value > 0

export async function verify(bytes: Bytes, pin: string) {
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))
  if (Array.from(digest, n => n.toString(16).padStart(2, '0')).join('') !== pin)
    throw Error('Delivery integrity check failed')
}

function validate(raw: Bytes): Index {
  const index = JSON.parse(new TextDecoder().decode(raw)) as Index
  if (index?.version !== 1 || !index.packs || !index.members || !Object.keys(index.members).length)
    throw Error('Unsupported release manifest')
  for (const [pin, size] of Object.entries(index.packs)) {
    if (!hash(pin) || !count(size) || size > 128 * 1024 ** 2) throw Error('Invalid pack')
  }
  for (const [path, m] of Object.entries(index.members)) {
    const limit = index.packs[m.pack]
    if (!path || !hash(m.pack) || !hash(m.sha256) || !limit ||
        !count(m.size) || m.size > 256 * 1024 ** 2 || !count(m.length) ||
        !Number.isSafeInteger(m.offset) || m.offset < 0 || m.offset + m.length > limit ||
        !['deflate', 'planar', 'mesh', 'xor'].includes(m.codec))
      throw Error('Invalid pack member')
    if (m.codec === 'xor') {
      const base = m.base && index.members[m.base]
      if (!base || base.codec !== 'planar' || base.size !== m.size) throw Error('Invalid delta base')
    } else if (m.base !== undefined) throw Error('Unexpected delta base')
  }
  return index
}

async function inflate(bytes: Bytes, size: number) {
  const reader = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate')).getReader()
  const raw = new Uint8Array(size)
  let cursor = 0
  try {
    for (;;) {
      const {value, done} = await reader.read()
      if (done) break
      raw.set(value, cursor)
      cursor += value.length
    }
  } finally {
    await reader.cancel()
  }
  if (cursor !== size) throw Error('Incomplete member')
  return raw
}

function interleave(src: Bytes, dst: Bytes) {
  if (src.length % 4) throw Error('Incomplete channel')
  const n = src.length / 4
  for (let i = 0; i < n; i++) {
    dst[4*i] = src[i]!
    dst[4*i+1] = src[n+i]!
    dst[4*i+2] = src[2*n+i]!
    dst[4*i+3] = src[3*n+i]!
  }
}

function mesh(raw: Bytes) {
  const out = new Uint8Array(raw.length)
  out.set(raw.subarray(0, 8))
  const view = new DataView(out.buffer)
  const vertices = view.getUint32(0, true), faces = view.getUint32(4, true)
  const start = 8 + vertices * 12
  if (!vertices || !faces || start + faces * 12 !== raw.length) throw Error('Invalid mesh')
  interleave(raw.subarray(8, start), out.subarray(8, start))
  interleave(raw.subarray(start), out.subarray(start))
  let previous = 0
  for (let i = start; i < out.length; i += 4) {
    previous = (previous + view.getUint32(i, true)) >>> 0
    if (previous >= vertices) throw Error('Invalid mesh index')
    view.setUint32(i, previous, true)
  }
  return out
}

// Share concurrent reads, without retaining previous decoded regions in memory.
function share(load: Source): Source {
  const pending = new Map<string, Promise<Bytes>>()
  return key => {
    let result = pending.get(key)
    if (!result) {
      result = load(key).finally(() => pending.delete(key))
      pending.set(key, result)
    }
    return result
  }
}

export async function openPacks(raw: Bytes, pin: string, source: Source, cache?: Cache, root?: URL) {
  await verify(raw, pin)
  const index = validate(raw)
  // Session, metadata and valve files can be requested in sequence even when
  // persistent storage is unavailable. Retain just the most recent pack.
  let recent: { key: string; bytes: Bytes } | undefined
  const pack = share(async key => {
    if (recent?.key === key) return recent.bytes
    const url = root && new URL(key + '.bin', root).href
    const check = async (bytes: Bytes) => {
      if (bytes.length !== index.packs[key]) throw Error('Wrong pack size')
      await verify(bytes, key)
      recent = {key, bytes}
      return bytes
    }
    if (cache && url) {
      try {
        const hit = await cache.match(url)
        if (hit) return await check(new Uint8Array(await hit.arrayBuffer()))
      } catch {
        await cache.delete(url).catch(() => false)
      }
    }
    const bytes = await check(await source(key))
    if (cache && url) await cache.put(url, new Response(bytes)).catch(() => {})
    return bytes
  })
  const read: Source = share(async name => {
    if (!Object.hasOwn(index.members, name)) throw Error('Missing delivery member ' + name)
    const m = index.members[name]!
    const body = await pack(m.pack)
    const data = await inflate(body.subarray(m.offset, m.offset + m.length), m.size)
    let out = data
    if (m.codec === 'planar') {
      out = new Uint8Array(data.length)
      interleave(data, out)
    } else if (m.codec === 'mesh') {
      out = mesh(data)
    } else if (m.codec === 'xor') {
      const base = await read(m.base!)
      for (let i = 0; i < data.length; i++) data[i] = data[i]! ^ base[i]!
    }
    await verify(out, m.sha256)
    return out
  })
  return {read, names: Object.keys(index.members)}
}
