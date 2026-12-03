import { unzipSync } from 'fflate'
import { describe, expect, it } from 'vitest'
import { pressKitFiles, pressKitZip } from './pressKit.js'

const MAX_BYTES = 25 * 1024 * 1024

describe('press kit download', () => {
  it('bundles the fact sheet, the boilerplate, the logos and the art', () => {
    const names = Object.keys(pressKitFiles())
    expect(names).toEqual(
      expect.arrayContaining([
        'fact-sheet.md',
        'boilerplate.md',
        'logos/retrospeedlab24-icon.svg',
        'logos/retrospeedlab24-wordmark.png',
        'art/press-header.jpg',
        'banners/twitch-banner.jpg',
      ]),
    )
  })

  it('stays a small download that unpacks to the same files', () => {
    const emitted = []
    pressKitZip().generateBundle.call({ emitFile: (file) => emitted.push(file) })
    expect(emitted[0].fileName).toBe('press/retrospeedlab-press-kit.zip')
    expect(emitted[0].source.length).toBeLessThan(MAX_BYTES)
    expect(Object.keys(unzipSync(emitted[0].source))).toEqual(Object.keys(pressKitFiles()))
  })
})
