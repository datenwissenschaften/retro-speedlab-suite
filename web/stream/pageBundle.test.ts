import assert from 'node:assert/strict'
import { test } from 'vitest'
import { bundleOf, isNewBundle } from './pageBundle'

test('the bundle of a deploy is the module script its page loads', () => {
  const page = `<script>window.umami = true</script>
    <script type="module" crossorigin src="/assets/index-Bw3pDXhF.js"></script>`
  assert.equal(bundleOf(page), '/assets/index-Bw3pDXhF.js')
  assert.equal(bundleOf('<p>Bad gateway</p>'), null)
})

test('a served bundle other than the loaded one is a new deploy', () => {
  assert.equal(isNewBundle('/assets/index-Bw3pDXhF.js', '/assets/index-C_bGAzM-.js'), true)
  assert.equal(isNewBundle('/assets/index-Bw3pDXhF.js', '/assets/index-Bw3pDXhF.js'), false)
})

test('an unreadable page is no new deploy', () => {
  assert.equal(isNewBundle('/assets/index-Bw3pDXhF.js', null), false)
  assert.equal(isNewBundle(null, '/assets/index-C_bGAzM-.js'), false)
})
