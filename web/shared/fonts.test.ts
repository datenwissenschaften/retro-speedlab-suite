import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

const WEB = fileURLToPath(new URL('..', import.meta.url))
const SOURCES = ['site', 'stream', 'shared', 'ask']
const SKIPPED = new Set(['node_modules', 'dist', 'public'])
const FONT_HOSTS = /fonts\.(googleapis|gstatic)\.com/

const files = (folder: string): string[] =>
  readdirSync(folder, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory()
      ? SKIPPED.has(entry.name)
        ? []
        : files(join(folder, entry.name))
      : /\.(css|html|ts|vue|js)$/.test(entry.name) && !entry.name.endsWith('.test.ts')
        ? [join(folder, entry.name)]
        : [],
  )

describe('Feature: fonts come from our own origin', () => {
  it('Given every web source, when it is read, then none of it loads a font host', () => {
    const offenders = SOURCES.flatMap((source) => files(join(WEB, source))).filter((file) =>
      FONT_HOSTS.test(readFileSync(file, 'utf8')),
    )
    expect(offenders).toEqual([])
  })
})
