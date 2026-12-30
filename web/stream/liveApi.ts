import type { AxiosRequestConfig, ResponseType } from 'axios'
import { api } from '@shared/api'
import type { LabRunSummary } from '@shared/types'

const KEY_PARAMETER = 'api_key'
const KEY_STORAGE = 'stream-api-key'

const OPEN_WITH_KEY = `Open the stream with #${KEY_PARAMETER}=<stream key>`

export const keepStreamKey = () => {
  const page = new URL(window.location.href)
  if (page.searchParams.has(KEY_PARAMETER))
    throw new Error(`The stream key no longer goes in ?${KEY_PARAMETER}=. ${OPEN_WITH_KEY}`)
  const fragment = new URLSearchParams(page.hash.slice(1))
  const key = fragment.get(KEY_PARAMETER)
  if (key === null) return
  window.sessionStorage.setItem(KEY_STORAGE, key)
  fragment.delete(KEY_PARAMETER)
  page.hash = `${fragment}`
  window.history.replaceState(window.history.state, '', page)
}

const streamKeyHeader = () => {
  const key = window.sessionStorage.getItem(KEY_STORAGE)
  if (key === null) throw new Error(OPEN_WITH_KEY)
  return { 'X-API-Key': key }
}

const liveUrl = (path: string) => `/live/${path}`

export const REQUEST_TIMEOUT_MS = 30_000

export const requestConfig = (
  cache: RequestCache,
  responseType: ResponseType,
  timeoutMs: number,
): AxiosRequestConfig => ({
  adapter: 'fetch',
  fetchOptions: { cache },
  transitional: { silentJSONParsing: false },
  responseType,
  timeout: timeoutMs,
})

export const getJson = async <Data>(url: string, timeoutMs: number): Promise<Data> =>
  (await api.get<Data>(url, requestConfig('no-store', 'json', timeoutMs))).data

export const postWithKey = async (url: string, body: object | null) => {
  await api.post(url, body, { ...requestConfig('default', 'text', REQUEST_TIMEOUT_MS), headers: streamKeyHeader() })
}

export const reportShown = (part: string) => postWithKey(`${liveUrl('clips')}?part=${encodeURIComponent(part)}`, null)

export const postLive = (path: string, body: object) => postWithKey(liveUrl(path), body)

export const fetchLive = async <Data>(path: string, cache: RequestCache, responseType: ResponseType) =>
  api.get<Data>(liveUrl(path), {
    ...requestConfig(cache, responseType, REQUEST_TIMEOUT_MS),
    headers: streamKeyHeader(),
  })

export const fetchLabRuns = () => getJson<LabRunSummary[]>('/lab-runs', REQUEST_TIMEOUT_MS)

export const fetchTwitchOfflineMinutes = async () =>
  (await fetchLive<{ offline_minutes: number | null }>('twitch', 'no-store', 'json')).data.offline_minutes
