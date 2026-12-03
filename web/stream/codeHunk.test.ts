import assert from 'node:assert/strict'
import { test } from 'vitest'
import { hunkLine, pythonTokens } from './codeHunk'

const kinds = (code) =>
  pythonTokens(code)
    .filter((token) => token.text.trim())
    .map((token) => [token.kind, token.text])

test('python reads as keywords, names, numbers, strings and comments', () => {
  assert.deepEqual(kinds("if x > 0.02: return 'ok'  # done"), [
    ['keyword', 'if'],
    ['name', 'x'],
    ['plain', '>'],
    ['number', '0.02'],
    ['plain', ':'],
    ['keyword', 'return'],
    ['string', "'ok'"],
    ['comment', '# done'],
  ])
})

test('a hunk line keeps its diff mark and colours the rest', () => {
  assert.equal(hunkLine('+    reward = 1').change, 'added')
  assert.equal(hunkLine('-    reward = 0').mark, '-')
  assert.equal(hunkLine('     reward = 0').change, 'context')
  assert.equal(
    pythonTokens('a = 1')
      .map((token) => token.text)
      .join(''),
    'a = 1',
  )
})
