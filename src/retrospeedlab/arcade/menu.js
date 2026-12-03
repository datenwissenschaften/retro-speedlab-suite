;(() => {
  const LAST_PLAYED = 'lab24.menu.last'
  const AXIS_THRESHOLD = 0.5
  const STEPS = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }
  const KEYS = {
    ArrowUp: 'up',
    KeyW: 'up',
    ArrowDown: 'down',
    KeyS: 'down',
    ArrowLeft: 'left',
    KeyA: 'left',
    ArrowRight: 'right',
    KeyD: 'right',
    Enter: 'start',
    Space: 'start',
    KeyX: 'start',
  }
  const PAD_BUTTONS = { 0: 'start', 9: 'start', 12: 'up', 13: 'down', 14: 'left', 15: 'right' }

  const stage = document.querySelector('.stage')
  const grid = document.querySelector('.grid')
  const tiles = [...grid.querySelectorAll('.tile')]
  const details = [...document.querySelectorAll('.detail')]
  const columns = getComputedStyle(grid).gridTemplateColumns.split(' ').length
  const rows = Math.ceil(tiles.length / columns)
  let selected = 0
  let held = null
  let polling = false

  const stored = (key) => {
    try {
      return localStorage.getItem(key)
    } catch {
      return null
    }
  }

  const remember = (slug) => {
    try {
      localStorage.setItem(LAST_PLAYED, slug)
    } catch {
      return
    }
  }

  const select = (index) => {
    selected = index
    tiles.forEach((tile, position) => {
      tile.classList.toggle('selected', position === index)
      tile.toggleAttribute('aria-current', position === index)
    })
    details.forEach((detail, position) => {
      detail.hidden = position !== index
    })
  }

  const start = () => {
    remember(tiles[selected].dataset.slug)
    window.location.href = tiles[selected].href
  }

  const act = (input) => {
    if (input === 'start') return start()
    const [across, down] = STEPS[input]
    const column = (((selected % columns) + across) % columns + columns) % columns
    const row = (((Math.floor(selected / columns) + down) % rows) + rows) % rows
    select(Math.min(row * columns + column, tiles.length - 1))
  }

  const padInputs = () => {
    const inputs = new Set()
    for (const pad of navigator.getGamepads()) {
      if (pad === null) continue
      for (const [button, input] of Object.entries(PAD_BUTTONS)) if (pad.buttons[button]?.pressed) inputs.add(input)
      const [x, y] = pad.axes
      if (x < -AXIS_THRESHOLD) inputs.add('left')
      if (x > AXIS_THRESHOLD) inputs.add('right')
      if (y < -AXIS_THRESHOLD) inputs.add('up')
      if (y > AXIS_THRESHOLD) inputs.add('down')
    }
    return inputs
  }

  const poll = () => {
    const inputs = padInputs()
    if (held !== null) for (const input of inputs) if (!held.has(input)) act(input)
    held = inputs
    requestAnimationFrame(poll)
  }

  const fit = () => {
    const scale = Math.min(window.innerWidth / stage.offsetWidth, window.innerHeight / stage.offsetHeight)
    stage.style.setProperty('--scale', scale)
  }

  tiles.forEach((tile, index) => {
    tile.classList.toggle('won', stored(tile.dataset.unlock) === grid.dataset.unlocked)
    tile.addEventListener('pointerenter', () => select(index))
    tile.addEventListener('focus', () => select(index))
  })

  document.addEventListener('click', (event) => {
    const game = event.target.closest('a[data-slug]')
    if (game !== null) remember(game.dataset.slug)
  })

  document.addEventListener('keydown', (event) => {
    const input = KEYS[event.code]
    if (input === undefined || event.altKey || event.ctrlKey || event.metaKey) return
    if (input === 'start' && event.target.closest('a:not(.tile)') !== null) return
    event.preventDefault()
    act(input)
  })

  window.addEventListener('gamepadconnected', () => {
    if (polling) return
    polling = true
    requestAnimationFrame(poll)
  })

  window.addEventListener('resize', fit)
  fit()
  select(Math.max(0, tiles.findIndex((tile) => tile.dataset.slug === stored(LAST_PLAYED))))
})()
