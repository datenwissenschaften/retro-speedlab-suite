import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { liveApi, localBase, localPath } from './liveApi.js'

describe('live API in local previews', () => {
  it('points the shared client at the local proxy', () => {
    const shared = readFileSync(new URL('./shared/api.ts', import.meta.url), 'utf8')
    expect(localBase(shared)).toContain("API_BASE_URL = '/live-api'")
  })

  it('also points the client at the proxy after Vite turned it into JavaScript', () => {
    const compiled = 'export const API_BASE_URL = "https://api.retrospeedlab.com";'
    expect(localBase(compiled)).toBe('export const API_BASE_URL = "/live-api";')
  })

  it('forwards the local prefix to the real API path', () => {
    expect(localPath('/live-api/lakehouse/engagement')).toBe('/lakehouse/engagement')
  })

  it('runs only in the dev server', () => {
    expect(liveApi().apply).toBe('serve')
  })
})
