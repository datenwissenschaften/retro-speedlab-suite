import { describe, expect, it } from 'vitest'
import { recordShareUrl, shareLink } from './share'

const URL = 'https://api.retrospeedlab.com/share/comet_courier/record'

const browser = (share: Navigator['share'] | undefined, copied: string[]) =>
  ({ share, clipboard: { writeText: async (text: string) => void copied.push(text) } }) as unknown as Navigator

describe('share', () => {
  it('links a record to its share page on the API', () => {
    expect(recordShareUrl('comet_courier')).toBe(URL)
  })

  it('uses the share sheet where the browser has one and copies the link elsewhere', async () => {
    const copied: string[] = []
    expect(
      await shareLink(
        URL,
        'Record',
        browser(async () => undefined, copied),
      ),
    ).toBe('shared')
    expect(await shareLink(URL, 'Record', browser(undefined, copied))).toBe('copied')
    expect(copied).toEqual([URL])
  })

  it('treats a closed share sheet as cancelled and lets every other failure through', async () => {
    const closed = async () => Promise.reject(new DOMException('closed', 'AbortError'))
    const broken = async () => Promise.reject(new TypeError('broken'))
    expect(await shareLink(URL, 'Record', browser(closed, []))).toBe('cancelled')
    await expect(shareLink(URL, 'Record', browser(broken, []))).rejects.toThrow('broken')
  })
})
