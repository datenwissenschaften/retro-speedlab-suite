import assert from 'node:assert/strict'
import { afterEach, test, vi } from 'vitest'
import { fetchLive, getJson, keepStreamKey, postLive } from './liveApi'

type Sent = [url: string, method: string, cache: RequestCache, key: string | null, body: string]

const serve = (answer: (request: Request) => Promise<Response>) => {
  const sent: Sent[] = []
  vi.stubGlobal('fetch', async (request: Request) => {
    sent.push([request.url, request.method, request.cache, request.headers.get('x-api-key'), await request.text()])
    return answer(request)
  })
  return sent
}

const openPage = (href: string) => {
  const stored = new Map<string, string>()
  const addresses: string[] = []
  globalThis.window = {
    location: { href },
    sessionStorage: {
      getItem: (name: string) => stored.get(name) ?? null,
      setItem: (name: string, value: string) => stored.set(name, value),
    },
    history: { state: null, replaceState: (_state: unknown, _title: string, url: URL) => addresses.push(`${url}`) },
  } as unknown as Window & typeof globalThis
  return {
    addresses,
    sent: serve(async () => new Response('{}')),
    reload: (next: string) => (window.location.href = next),
  }
}

afterEach(() => vi.unstubAllGlobals())

test('the page takes the stream key out of its fragment and sends it in a header', async () => {
  const { addresses, sent, reload } = openPage('https://stream.test/?scenario=mid#api_key=secret')

  keepStreamKey()
  reload('https://stream.test/?scenario=mid')
  keepStreamKey()
  await fetchLive('snapshot', 'no-store', 'json')
  await postLive('heartbeat', { live: true })

  assert.deepEqual(addresses, ['https://stream.test/?scenario=mid'])
  assert.deepEqual(sent, [
    ['https://api.retrospeedlab.com/live/snapshot', 'GET', 'no-store', 'secret', ''],
    ['https://api.retrospeedlab.com/live/heartbeat', 'POST', 'default', 'secret', '{"live":true}'],
  ])
})

test('a stream key in the query is rejected, never stored or sent', async () => {
  const { addresses, sent } = openPage('https://stream.test/?api_key=secret&scenario=mid')

  assert.throws(keepStreamKey, /no longer goes in \?api_key=\. Open the stream with #api_key=<stream key>/)

  await assert.rejects(fetchLive('snapshot', 'no-store', 'json'), /#api_key=<stream key>/)
  assert.deepEqual(addresses, [])
  assert.deepEqual(sent, [])
})

test('a page opened without a stream key asks for one instead of calling the backend', async () => {
  const { sent } = openPage('https://stream.test/')

  keepStreamKey()

  await assert.rejects(fetchLive('snapshot', 'no-store', 'json'), /#api_key=<stream key>/)
  assert.deepEqual(sent, [])
})

test('public data is read fresh from the backend without the stream key', async () => {
  const sent = serve(async () => Response.json([{ game: 'lab24-ninja' }]))

  assert.deepEqual(await getJson('/games', 1000), [{ game: 'lab24-ninja' }])
  assert.deepEqual(sent, [['https://api.retrospeedlab.com/games', 'GET', 'no-store', null, '']])
})

test('a failing answer rejects instead of passing as data', async () => {
  serve(async () => new Response('{}', { status: 503 }))
  await assert.rejects(getJson('/games', 1000), /503/)

  serve(async () => new Response('not json'))
  await assert.rejects(getJson('/games', 1000))
})

test('a backend that does not answer in time is given up on', async () => {
  serve(
    (request) =>
      new Promise((_resolve, reject) => request.signal.addEventListener('abort', () => reject(request.signal.reason))),
  )
  await assert.rejects(getJson('/games', 10), /timeout/)
})
