import { describe, expect, it } from 'vitest'
import { spoken } from './spoken'

describe('What the Oracle says aloud', () => {
  it('names a cited page by its title; the page itself is a card below the answer', () => {
    expect(spoken('It replays every run ([Search](https://docs.retrospeedlab.com/code/search.html)).')).toBe(
      'It replays every run (Search).',
    )
  })

  it('drops Markdown emphasis, code marks and headings but keeps the lines', () => {
    expect(spoken('## Records\n**Pip Express**: `301.5` s\n- __fast__')).toBe('Records\nPip Express: 301.5 s\n- fast')
  })
})
