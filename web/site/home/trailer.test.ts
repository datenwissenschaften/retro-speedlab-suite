import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'vitest'
import { TRAILER_EMBED, TRAILER_URL } from './trailer'

const WWW_CONF = new URL('../../../deploy/www/www.conf', import.meta.url)

test('the home page embeds the music video in YouTube privacy-enhanced mode and links the same video', () => {
  assert.equal(TRAILER_EMBED, 'https://www.youtube-nocookie.com/embed/xetX2b-OPCs?rel=0')
  assert.equal(TRAILER_URL, 'https://youtu.be/xetX2b-OPCs')
})

test('the web server lets the home page frame the music video', () => {
  const frames = /frame-src ([^;]+);/.exec(readFileSync(WWW_CONF, 'utf8'))
  assert.ok(frames)
  assert.ok(frames[1].split(' ').includes(new URL(TRAILER_EMBED).origin))
})
