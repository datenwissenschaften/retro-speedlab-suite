import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { crc32, deflateSync } from 'node:zlib'
import { createServer } from 'vite'

const PORT = Number(process.env.STREAM_MOCK_PORT || 5173)
const API = '/mock-api'
const API_BASE_URL = 'https://api.retrospeedlab.com'
const FRAME_RATE = 60
const MOVIE_SECONDS = [36, 33]
const FOUND_SECONDS = 60
const COMPARE_SECONDS = 90
const COMPARE_LEAD_SECONDS = 60
const SNAPSHOT_SECONDS = 1.5
const FIRST_SEGMENTS = 5
const MOVIE_STATES = ['Menu', 'Play', 'Forest', 'Tower', 'Gate', 'Level2', 'Cave2', 'Bridge2', 'Tower2', 'Step2']
const COMPARE_FRAMES = [600, 480]
const MEMORY_EVERY = 6
const ROUND_SECONDS = 120
const EVENT_EVERY = 20
const LINE_EVERY = 12
const LAB_PHASE_SECONDS = 40
const CODE_SECONDS = 45
const MOSAICS = 10
const MOSAIC_TILES = 9
const WORKERS = 10
const SCREEN = '512x480'
const TILE = '128:120'
const SEEDS = Array.from({ length: WORKERS }, (_, index) => 1834567 + index * 7919)
const movieFile = (seconds) => join(tmpdir(), `retro-speedlab-movie-${SCREEN}-${seconds}.mp4`)
const mosaicFrame = (index) =>
  join(tmpdir(), `retro-speedlab-mosaic-${SCREEN}-${String(index + 1).padStart(2, '0')}.jpg`)
const compareFile = join(tmpdir(), `retro-speedlab-compare-${SCREEN}.mp4`)
const started = Date.now()
const snapshots = new Map()

const pageSeconds = (request) => (snapshots.get(request.headers.referer ?? '') ?? 0) * SNAPSHOT_SECONDS
const countSnapshot = (request) =>
  snapshots.set(request.headers.referer ?? '', (snapshots.get(request.headers.referer ?? '') ?? 0) + 1)
const iso = (secondsAgo) => new Date(Date.now() - secondsAgo * 1000).toISOString()

const ffmpeg = (args) => spawnSync('ffmpeg', ['-loglevel', 'error', '-y', ...args]).status === 0

const renderMovie = (seconds) =>
  existsSync(movieFile(seconds)) ||
  ffmpeg([
    '-f',
    'lavfi',
    '-i',
    `testsrc2=s=${SCREEN}:r=60:d=${seconds}`,
    '-pix_fmt',
    'yuv420p',
    '-c:v',
    'libx264',
    '-movflags',
    '+faststart',
    movieFile(seconds),
  ])

const renderCompare = () =>
  existsSync(compareFile) ||
  ffmpeg([
    '-f',
    'lavfi',
    '-i',
    `testsrc2=s=${SCREEN}:r=60:d=${COMPARE_FRAMES[0] / FRAME_RATE}`,
    '-f',
    'lavfi',
    '-i',
    `testsrc2=s=${SCREEN}:r=60:d=${COMPARE_FRAMES[1] / FRAME_RATE},hue=h=120,tpad=stop_mode=clone:stop=${COMPARE_FRAMES[0] - COMPARE_FRAMES[1]}`,
    '-filter_complex',
    'hstack=inputs=2',
    '-pix_fmt',
    'yuv420p',
    '-c:v',
    'libx264',
    '-movflags',
    '+faststart',
    compareFile,
  ])

const renderMosaics = () =>
  existsSync(mosaicFrame(MOSAICS - 1)) ||
  ffmpeg([
    '-i',
    movieFile(MOVIE_SECONDS[0]),
    '-vf',
    `fps=3,scale=${TILE},hue=h=200,tile=3x3`,
    '-frames:v',
    String(MOSAICS),
    mosaicFrame(0).replace('01', '%02d'),
  ])

const makeMedia = () => MOVIE_SECONDS.every(renderMovie) && renderCompare() && renderMosaics()

const hashOf = (body) => createHash('sha256').update(body).digest('hex').slice(0, 10)
const versioned = (hash, count) => `${hash}${String(count).padStart(2, '0')}`

const movieAt = (bodies, seconds) => {
  const found = Math.floor(seconds / FOUND_SECONDS)
  const body = bodies[found % bodies.length]
  const length = MOVIE_SECONDS[found % bodies.length]
  const frames = length * FRAME_RATE
  const count = FIRST_SEGMENTS + (found % (MOVIE_STATES.length - FIRST_SEGMENTS))
  const each = Math.floor(frames / count)
  return {
    body,
    field: {
      version: versioned(hashOf(body), found),
      frames,
      seconds: length,
      frame_rate: FRAME_RATE,
      part: 'Level 1',
      segments: MOVIE_STATES.slice(0, count).map((state, index) => ({
        state,
        reached: MOVIE_STATES[index + 1],
        start_frame: index * each,
        frames: index === count - 1 ? frames - index * each : each,
      })),
    },
  }
}

const movieMemory = (field) => ({
  version: field.version,
  every: MEMORY_EVERY,
  keys: ['lives', 'timer', 'score', 'weight', 'area', 'x', 'y', 'height'],
  samples: Array.from({ length: Math.ceil(field.frames / MEMORY_EVERY) }, (_, index) => {
    const seconds = (index * MEMORY_EVERY) / FRAME_RATE
    const playing = seconds > 4
    return [
      3 - Math.floor(seconds / 30),
      99 - (Math.floor(seconds) % 99),
      12400 + Math.floor(seconds / 3) * 100,
      18 + (Math.floor(seconds / 7) % 4),
      ...(playing
        ? [2, 1012 + Math.round(Math.sin(seconds) * 40), 999 + Math.round(seconds * 3), 84]
        : [null, null, null, null]),
    ]
  }),
})

const compareAt = (body, seconds) => {
  const count = Math.floor((seconds + COMPARE_LEAD_SECONDS) / COMPARE_SECONDS)
  return {
    body,
    field: {
      version: versioned(hashOf(body), count),
      state: 'Forest',
      before_frames: COMPARE_FRAMES[0],
      after_frames: COMPARE_FRAMES[1],
      at: new Date(started + count * COMPARE_SECONDS * 1000).toISOString(),
    },
  }
}

const LEVELS = [
  { name: 'Level 1', states: ['Play', 'Forest', 'Tower', 'Gate'] },
  { name: 'Level 2', states: ['Level2', 'Cave2', 'Bridge2', 'Tower2', 'Step2', 'Key2', 'Gate2'] },
  ...Array.from({ length: 9 }, (_, index) => ({ name: `Level ${index + 3}`, states: [`Level${index + 3}`] })),
]
const FINISHED = {
  won: true,
  seconds: 610.2,
  timing: { power_on_seconds: 610.2, start_seconds: 607.5, start_frame: 161 },
  splits: LEVELS.map((level, index) => ({
    level: level.name,
    seconds: 55.47 * (index + 1),
    level_seconds: 55.47,
    first_seconds: 58 + (index % 3),
  })),
}
const GOALS = {
  Tower2: 'Collect four keys on the ledge',
  Step2: 'Jump onto the first step',
  Key2: 'Open the gate at the top of the tower',
}
const TICKER = [
  { kind: 'found', state: 'Cave2', frames: 412 },
  { kind: 'improved', state: 'Forest', frames: 599 },
  { kind: 'found', state: 'Bridge2', frames: 288 },
  { kind: 'improved', state: 'Tower', frames: 702 },
  { kind: 'found', state: 'Tower2', frames: 393 },
]
const LINES = [
  { kind: 'segment', text: 'Bridge 2 reached in 288 frames. Next: the tower ledge.' },
  { kind: 'faster', text: 'Forest now takes 599 frames. Level 1 is 6.5 seconds faster than my first find.' },
  { kind: 'segment', text: 'Tower 2 reached in 393 frames. Four keys to collect on the ledge.' },
]
const MILESTONES = [
  { kind: 'level', text: 'Level 1 beaten in 1:11.2' },
  { kind: 'best', text: 'New best: Level 1 in 1:04.7' },
  { kind: 'level', text: 'Level 2 reached the tower' },
]
const HUNKS = [
  {
    file: 'src/states/play.py',
    commit: 'Tower2 pays for staying on the ledge',
    lines: [
      ' def tower_reward(ram: GameRam) -> float:',
      '     # the ledge is above the pit',
      '-    approach_reward = 0.0',
      '+    approach_reward = 0.02',
      '+    if ram.height > LEDGE_HEIGHT and not ram.in_pit:',
      '+        return approach_reward * ram.keys_collected',
      '     return 0.0',
    ],
  },
  {
    file: 'src/ram/addresses.py',
    commit: 'Step 2 reads the hero height from RAM',
    lines: [
      ' class Addresses:',
      '-    height = 0x00A4',
      '+    height = 0x00A6',
      "+    gate_open = 0x0312  # 'open' once all keys are collected",
      '     lives = 0x0410',
    ],
  },
]
const STUCK_LINES = [
  { kind: 'stuck', text: 'No way out of Step 2 after 4 searches. Searching the way into it again.' },
  { kind: 'lab_started', text: 'Stuck at Step 2. Claude starts a lab run on the Level 2 tower.' },
]

const PIXEL_ART = {
  pilgrim: ['..rr..', '.rwwr.', '.rrrr.', 'rr..rr', 'r....r', 'rr..rr'],
  golem: ['.bbbb.', 'bwbbwb', 'bbbbbb', '.bbbb.', 'bb..bb', 'bb..bb'],
  key: ['..yy..', '.yyyy.', 'yywwyy', 'yyyyyy', '.yyyy.', '..yy..'],
  clock: ['.gggg.', 'gwwwwg', 'gwgwwg', 'gwwgwg', 'gwwwwg', '.gggg.'],
  blob: ['......', '.pppp.', 'pppppp', 'pwppwp', 'pppppp', 'p.pp.p'],
  shark: ['...c..', '..cc..', '.cccc.', 'cccccc', 'cwcccc', '.cccc.'],
}
const PIXEL_COLORS = {
  r: '#e0423a',
  w: '#fff8e8',
  b: '#7a5a3a',
  y: '#ffcf4d',
  g: '#61e7cf',
  p: '#b35cd6',
  c: '#5c8fd6',
}
const PNG_SIGNATURE = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])
const TRANSPARENT = [0, 0, 0, 0]
const OPAQUE = 255
const pngChunk = (type, data) => {
  const body = Buffer.concat([Buffer.from(type), data])
  const length = Buffer.alloc(4)
  length.writeUInt32BE(data.length)
  const checksum = Buffer.alloc(4)
  checksum.writeUInt32BE(crc32(body))
  return Buffer.concat([length, body, checksum])
}
const pixelSprite = (rows) => {
  const header = Buffer.from([0, 0, 0, rows[0].length, 0, 0, 0, rows.length, 8, 6, 0, 0, 0])
  const scanlines = rows.map((row) =>
    Buffer.from([
      0,
      ...[...row].flatMap((cell) =>
        cell === '.' ? TRANSPARENT : [...Buffer.from(PIXEL_COLORS[cell].slice(1), 'hex'), OPAQUE],
      ),
    ]),
  )
  return Buffer.concat([
    PNG_SIGNATURE,
    pngChunk('IHDR', header),
    pngChunk('IDAT', deflateSync(Buffer.concat(scanlines))),
    pngChunk('IEND', Buffer.alloc(0)),
  ]).toString('base64')
}
const SPRITES = [
  ['pilgrim', 'Pilgrim'],
  ['golem', 'Golem'],
  ['key', 'Key'],
  ['clock', 'Clock'],
  ['blob', 'Blob'],
  ['shark', 'Shark'],
].map(([art, name]) => ({ signature: name, name, png: pixelSprite(PIXEL_ART[art]) }))
const KNOWLEDGE = {
  mechanics: [
    { title: 'Keys', text: 'Every key collected on a level opens part of the gate at the top of the tower.' },
    { title: 'Jumping', text: 'Holding A longer jumps higher; a dash in mid-air crosses wide gaps.' },
    { title: 'Pits', text: 'Falling into a pit costs a life and restarts the level section.' },
  ],
  player: {
    name: 'Pilgrim',
    text: 'The hero. It runs, jumps and dashes; every key it holds opens the gate further.',
    sprite: 'Pilgrim',
  },
  enemies: [
    {
      name: 'Golem',
      text: 'A stone giant that stomps down where the hero stands.',
      sprite: 'Golem',
      levels: ['Level 1', 'Level 2'],
    },
    { name: 'Bat', text: 'Swoops out of the cave near the bridge.', sprite: null, levels: ['Level 2'] },
  ],
  powerups: [
    { name: 'Key', text: 'A golden key floating above the ledges.', sprite: 'Key', effect: 'Opens the gate' },
    {
      name: 'Clock',
      text: 'A clock that pops out of a chest.',
      sprite: 'Clock',
      effect: 'Extra time on the level timer',
    },
  ],
  levels: [
    {
      name: 'Level 1',
      goal: 'Collect the keys and open the gate',
      route: 'Collect the keys on the way up the stairs, then dash to the gate.',
      hazards: ['Golem', 'Falling'],
    },
    {
      name: 'Level 2',
      goal: 'Cross the bridge and climb the tower',
      route: 'Run through the cave, jump the bridge gap and climb the steps to the tower.',
      hazards: ['Pits', 'Bat'],
    },
  ],
  ram: [
    { address: '$00AA', name: 'level', meaning: 'The level number', verified: true },
    { address: '$0410', name: 'lives', meaning: 'Lives left', verified: true },
    { address: '$00A6', name: 'height', meaning: 'How high the hero stands', verified: true },
    { address: '$0312', name: 'gate_open', meaning: 'Opens once every key is collected', verified: false },
  ],
}
let seed = 7
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const recent = (items, every, seconds) => {
  const count = Math.min(items.length, 2 + Math.floor(seconds / every))
  return items
    .slice(0, count)
    .map((item, index) => ({ at: new Date(started + (index - 2) * every * 1000).toISOString(), ...item }))
}

const speedrun = (stuck, seconds) => {
  const round = seconds % ROUND_SECONDS
  const state = stuck ? 'Step2' : 'Tower2'
  const stuckEvents = [
    { kind: 'stuck', state: 'Step2', frames: null },
    { kind: 'lab', state: 'Step2', frames: null },
  ]
  return {
    game: {
      id: 'pixel_pilgrim',
      title: 'Pixel Pilgrim',
      version: GAME_VERSION,
      collection: 'RetroSpeedLab24',
      category: 'Any%',
    },
    frames: 4934,
    seconds: 82.23 - Math.min(3, Math.floor(seconds / EVENT_EVERY) * 0.37),
    frame_rate: FRAME_RATE,
    segments: [],
    splits: [
      { level: 'Menu', seconds: 2.68, level_seconds: 2.68, first_seconds: 2.9 },
      { level: 'Level 1', seconds: 64.69, level_seconds: 62.01, first_seconds: 71.2 },
    ],
    levels: LEVELS,
    opening: 'Menu',
    timing: { power_on_seconds: 82.23, start_seconds: 79.55, start_frame: 161 },
    reached: state,
    won: false,
    searching: state,
    stuck: stuck ? { state, since: iso(1500), searches: 4 } : null,
    updated_at: iso(0),
    goals: GOALS,
    search: {
      state,
      round: stuck ? 2 : 1,
      rounds: 2,
      beat: null,
      started_at: iso(round),
      ends_at: iso(round - ROUND_SECONDS),
      workers: Array.from({ length: WORKERS }, (_, index) => ({
        seed: SEEDS[index],
        cells: Math.floor((300 + round * 4) * (1 + Math.sin(index * 1.7 + seconds / 9) * 0.4)),
        frames: Math.floor(round * 4200),
        best_frames: !stuck && index % 3 === 1 && round > 10 ? 393 + index : null,
      })),
      cells: 3000 + Math.floor(round * 37),
      frames: Math.floor(round * 42000),
      frames_per_second: 4100 + Math.round(random() * 200),
      best_frames: stuck || round <= 10 ? null : 394,
    },
    events: recent(stuck ? [...TICKER, ...stuckEvents] : TICKER, EVENT_EVERY, seconds),
    history: [{ at: iso(3000), seconds: 38.1 }],
    objectives: [
      { level: 'game', text: 'Reach the ending' },
      { level: 'level', text: 'Beat Level 2' },
      { level: 'state', text: GOALS[state] },
    ],
    milestones: MILESTONES.map((milestone, index) => ({
      at: new Date(started - (MILESTONES.length - index) * 7200000).toISOString(),
      ...milestone,
    })),
  }
}

const TEAM = [
  ['lead', 'Plans the run and decides what ships', 'Editing src/states/play.py'],
  ['scout', 'Measures RAM in the emulator', 'Reading 0x059F during the fall'],
  ['researcher', 'Checks the game design and RAM maps', 'Reading the RAM map'],
  ['engineer', 'Writes the smallest change and its test', 'Editing src/states/step.py'],
  ['verifier', 'Runs the tests and the power-on replay', 'Running the tests'],
]
const HANDOFF_TASKS = ['Measure the fall', 'Check the route map', 'Add the step reward', 'Run the replay']
const TEAM_STEP_SECONDS = 15
const QUESTION_EVERY = 40
const QUESTIONS = [
  [
    'chipfan',
    'Why does it wait at the start of Level 2?',
    'Waiting lines the hero up with the ledge; jumping early costs 14 frames.',
  ],
  ['pixelpusher', 'Is the game beaten yet?', 'Not yet. The run is still in Level 2.'],
  [
    'frame_perfect',
    'What is Claude changing?',
    'The reward for the step in Level 2, so the search climbs instead of falling.',
  ],
]
const ORACLE_EVERY = 75
const ORACLE_ANSWERS = [
  [
    "What is the AI's record in Pip Express?",
    "The AI's record in **Pip Express** is 5:01.5, set on 2 December; the best human time on version 2 is 5:50.0.",
  ],
  [
    'How does the speedrun search work?',
    'It starts from save states, tries millions of inputs, keeps the fastest way through each part of a level and proves the whole run by replaying it from power-on ([Search](https://docs.retrospeedlab.com/code/search.html)).',
  ],
]
const CRITIC = {
  runs: 5,
  lessons: [
    "Probe the stuck state's RAM before changing rewards",
    'Name every RAM address after what the emulator shows',
    'Keep one goal per state; split states instead of stacking rewards',
    'Check the power-on replay before the second commit',
  ],
}

const team = (seconds) => {
  const progress = Math.floor(seconds / TEAM_STEP_SECONDS) % (TEAM.length + 1)
  return TEAM.map(([name, role, step], index) => {
    const state = index === 0 || index === progress ? 'working' : index < progress ? 'done' : 'waiting'
    return { name, role, state, step: state === 'working' ? step : null, since: iso(index * 30) }
  })
}

const handoffs = (seconds) =>
  HANDOFF_TASKS.slice(0, 1 + (Math.floor(seconds / TEAM_STEP_SECONDS) % HANDOFF_TASKS.length)).map((task, index) => ({
    at: new Date(started + index * TEAM_STEP_SECONDS * 1000).toISOString(),
    from: 'lead',
    to: TEAM[index + 1][0],
    task,
  }))

const questions = (seconds) =>
  QUESTIONS.slice(0, 1 + Math.floor(seconds / QUESTION_EVERY)).map(([viewer, question, answer], index) => ({
    at: new Date(started + index * QUESTION_EVERY * 1000).toISOString(),
    viewer,
    question,
    answer,
  }))

const oracleAnswers = (seconds) =>
  ORACLE_ANSWERS.slice(0, Math.floor(seconds / ORACLE_EVERY)).map(([question, answer], index) => ({
    at: new Date(started + (index + 1) * ORACLE_EVERY * 1000).toISOString(),
    question,
    answer,
  }))

const labRun = (seconds) => {
  const phase = ['working', 'judging', 'decided'][Math.floor(seconds / LAB_PHASE_SECONDS) % 3]
  const actions = [
    { kind: 'reading', file: 'pixel_pilgrim/ram.py' },
    { kind: 'editing', file: 'pixel_pilgrim/states.py' },
    { kind: 'running', file: null },
  ]
  return {
    active: true,
    until: iso(-420),
    phase,
    agents: {
      claude: {
        code: seconds < CODE_SECONDS / 3 ? null : HUNKS[Math.floor(seconds / CODE_SECONDS) % HUNKS.length],
        actions: actions.slice(0, 1 + (Math.floor(seconds / 8) % 3)),
        changes: {
          commits: 2,
          subjects: ['feat(states): Step 2 splits into the climb and the jump, with the RAM height'],
          files: 3,
          added: 48,
          removed: 6,
        },
      },
    },
    duel: phase === 'decided' ? { winner: 'claude', confidence: 1, scores: [] } : null,
    team: team(seconds),
    handoffs: handoffs(seconds),
  }
}

const CHANNEL = {
  follower: 'pixelpusher',
  subscriber: 'frame_perfect',
  raid: { name: 'tasbot', amount: 42 },
  cheer: { name: 'chipfan', amount: 500 },
  followers: 1234,
  subscribers: 56,
}

const STUCK_SCENARIOS = ['lab', 'stuck']
const OFF_STREAM_SCENARIOS = ['down', 'bestruns', 'paused']
const RESTART_SECONDS = [30, 90]
const restarting = (name, seconds) =>
  name === 'restart' && seconds >= RESTART_SECONDS[0] && seconds < RESTART_SECONDS[1]

const scenario = (name, seconds, movie, compare) => {
  const server = { release: '1', twitch: true }
  if (name === 'null') return { snapshot: { server, metadata: {} }, commentary: null, channel: null, questions: null }
  if (OFF_STREAM_SCENARIOS.includes(name))
    return { snapshot: { server, metadata: {} }, commentary: null, channel: CHANNEL, questions: null }
  const stuck = STUCK_SCENARIOS.includes(name)
  const lab = name === 'lab'
  const metadata = {
    speedrun: {
      ...(name === 'won' ? { ...speedrun(false, seconds), ...FINISHED } : speedrun(stuck, seconds)),
      movie: name === 'search' ? null : (movie?.field ?? null),
      compare: compare?.field ?? null,
      ...(name === 'search' ? {} : { knowledge: KNOWLEDGE, sprites: SPRITES }),
    },
    lab_run: lab ? labRun(seconds) : { active: false, until: null },
    critic: { at: new Date(started - 3600000).toISOString(), ...CRITIC },
  }
  if (restarting(name, seconds)) metadata.speedrun.updated_at = new Date(started).toISOString()
  const lines = recent(stuck ? [...LINES, ...STUCK_LINES] : LINES, LINE_EVERY, seconds)
  return {
    snapshot: { server, metadata },
    commentary: { lines },
    channel: CHANNEL,
    questions: { items: questions(seconds) },
  }
}

const pageParameter = (request, name) => {
  const page = request.headers.referer
  return page ? new URL(page).searchParams.get(name) : null
}
const RAIN_EVERY_SECONDS = 30
const RAIN_EMOTES = ['/images/roles/role-scout.webp', '/images/roles/role-polisher.webp']
const perks = (name) => {
  if (name !== 'perks') return { workers: [], pick: null, rains: [] }
  const rain = Math.floor((Date.now() - started) / 1000 / RAIN_EVERY_SECONDS)
  return {
    workers: ['Ada', 'Bob'].map((worker) => ({ name: worker, viewer: 'mock_viewer', until: iso(-3600) })),
    pick: null,
    rains: [
      {
        id: `rain-${rain}`,
        at: new Date(started + rain * RAIN_EVERY_SECONDS * 1000).toISOString(),
        viewer: 'mock_viewer',
        emotes: RAIN_EMOTES,
      },
    ],
  }
}

const THANKS_EVERY_SECONDS = 90
const THANKS_TEXTS = [
  'Jo bought the lab a coffee: Keep cutting those frames, the last level was wild to watch!',
  'Someone became a monthly supporter',
]
const thanks = (name) => {
  if (name !== 'perks') return []
  const latest = Math.floor((Date.now() - started) / 1000 / THANKS_EVERY_SECONDS)
  return Array.from({ length: latest + 1 }, (_, index) => latest - index).map((index) => ({
    id: `thanks-${index}`,
    at: new Date(started + index * THANKS_EVERY_SECONDS * 1000).toISOString(),
    text: THANKS_TEXTS[index % THANKS_TEXTS.length],
  }))
}

const scenarioName = (request) => pageParameter(request, 'scenario') || 'mid'
const streamVariants = (request) => {
  const emphasis = pageParameter(request, 'emphasis')
  return { variants: emphasis ? { overlay_emphasis: emphasis } : {}, until: iso(-1800) }
}
const fixedRanking = (surface) => ({ surface, mode: 'fixed', reason: 'switched off', items: [] })

const respond = (response, status, headers, body) => {
  response.writeHead(status, { 'Cache-Control': 'no-store', ...headers })
  response.end(body)
}
const json = (response, body) =>
  body === null
    ? respond(response, 404, { 'Content-Type': 'application/json' }, '{"detail":"Not found"}')
    : respond(response, 200, { 'Content-Type': 'application/json' }, JSON.stringify(body))
const sendVersioned = (response, type, version, body) =>
  respond(response, 200, { 'Content-Type': type, 'Cache-Control': 'no-cache', ETag: `"${version}"` }, body)
const sendMosaic = (response, seconds) =>
  respond(
    response,
    200,
    { 'Content-Type': 'image/jpeg', 'X-Seeds': SEEDS.slice(0, MOSAIC_TILES).join(',') },
    readFileSync(mosaicFrame(Math.floor(seconds) % MOSAICS)),
  )

const AI_ENTRY = { name: 'RetroSpeedLab AI', ai: true, frames: 4934, seconds: 82.23 }
const HUMANS = [
  { name: 'pixelfox', ai: false, frames: 4811, seconds: 80.18 },
  { name: 'Mara the Swift', ai: false, frames: 5102, seconds: 85.03 },
  { name: 'lowframes', ai: false, frames: 5690, seconds: 94.83 },
]
const board = (name) => {
  const entries = (name === 'won' ? [HUMANS[0], AI_ENTRY, ...HUMANS.slice(1)] : [AI_ENTRY]).map((entry, index) => ({
    place: index + 1,
    ...entry,
  }))
  const humans = entries.filter((entry) => !entry.ai).length
  return {
    game: 'pixel_pilgrim',
    title: 'Pixel Pilgrim',
    version: '1.0.0',
    frame_rate: FRAME_RATE,
    humans,
    entries,
    ai_splits: [],
  }
}

const CHALLENGE_WINNER_AFTER_MS = 30_000
const challenge = (name) => ({
  week: '2026-W49',
  starts: iso(3 * 86400),
  ends: iso(-4 * 86400),
  board: board(name),
  previous:
    Date.now() - started < CHALLENGE_WINNER_AFTER_MS
      ? null
      : { week: '2026-W48', game: 'comet_courier', title: 'Pip Express', name: 'Speedy', seconds: 55, ai_seconds: 60 },
})

const raceHour = (name) => ({
  day: '2026-12-25',
  starts: '2026-12-25T19:00:00Z',
  ends: '2026-12-25T20:00:00Z',
  live: false,
  board: board(name),
  previous: {
    week: '2026-12-24',
    game: 'comet_courier',
    title: 'Pip Express',
    name: 'Ada',
    seconds: 52,
    ai_seconds: 60,
  },
})

const STORED_AT = iso(600)
const GAME_VERSION = '1.0.0'
const GAMES = [
  {
    slug: 'pixel_pilgrim',
    title: 'Pixel Pilgrim',
    seconds: FINISHED.seconds,
    pitch: 'A pilgrim walks the pixel road to the gate, one tile at a time, while the road behind her folds away.',
  },
  {
    slug: 'comet_courier',
    title: 'Comet Courier',
    seconds: 449.2,
    pitch:
      'Pip runs parcels over the rooftops with no brakes; run hot enough and her comet tail smashes through rock, bots and the furnace boss.',
  },
  {
    slug: 'drumfort',
    title: 'Drumfort',
    seconds: 175.13,
    pitch:
      'The guns never move. The keep does. Crank the drum and swing a whole garrison onto the lane the rust is chewing through.',
  },
  {
    slug: 'sumspire',
    title: 'Sumspire',
    seconds: 447.73,
    pitch:
      'Glub swallows anything with a smaller number than hers and gets heavier for it. Eat just enough to climb, not enough to sink.',
  },
  {
    slug: 'caromfist',
    title: 'Caromfist',
    seconds: 293.66,
    pitch: 'Punch a dock crewman hard enough and he becomes the weapon, bouncing off crates, walls and his own mates.',
  },
  {
    slug: 'tiltknight',
    title: 'Tiltknight',
    seconds: 98.48,
    pitch: 'Sir Tatu curls into the pinball and climbs a seven-table tower to crack the Bell Tyrant.',
  },
  {
    slug: 'goose_joust',
    title: 'Goose Joust',
    seconds: 150.15,
    pitch: 'Tap to flap and come down on top. Knock a rider off and they drop an egg; grab it before it hatches.',
  },
]
const CLIP_RANKING = {
  surface: 'stream_clips',
  mode: 'adaptive',
  reason: 'learned order',
  items: GAMES.map((game) => ({ item: game.slug, share: 1 / GAMES.length })),
}
const TURN_MS = 2 * 60 * 60 * 1000
const turnAt = (index) => new Date((Math.floor(Date.now() / TURN_MS) + index) * TURN_MS).toISOString()
const lineup = (first) => [0, 1, 2].map((offset) => GAMES[(first + offset) % GAMES.length])
const show = (index, bestRuns) => ({
  starts_at: turnAt(index),
  ends_at: turnAt(index + 1),
  best_runs: bestRuns,
  featured: bestRuns ? null : lineup(index)[0],
  games: lineup(index),
})
const rotation = (name) => ({
  published_at: turnAt(0),
  paused: name === 'paused',
  shows:
    name === 'paused'
      ? []
      : [show(0, name === 'bestruns'), show(1, name !== 'bestruns'), show(2, false), show(3, false)],
})
const games = (name) =>
  GAMES.map(({ seconds, ...game }) => ({
    ...game,
    version: GAME_VERSION,
    live: game.slug === GAMES[0].slug && !OFF_STREAM_SCENARIOS.includes(name),
    searching: false,
    run: { won: true, seconds, levels_cleared: LEVELS.length, levels: LEVELS.length, updated_at: STORED_AT },
  }))
const storedRun = (media, slug) => ({
  ...speedrun(false, 0),
  ...FINISHED,
  seconds: GAMES.find((game) => game.slug === slug).seconds,
  game: { ...speedrun(false, 0).game, id: slug, title: GAMES.find((game) => game.slug === slug).title },
  search: undefined,
  events: undefined,
  objectives: undefined,
  milestones: undefined,
  updated_at: STORED_AT,
  movie: null,
  reel: [],
  run_video: media ? hashOf(media.movies[0]) : null,
  movie_video: null,
  story_video: null,
})

const storedVideo = (response, media) =>
  media ? respond(response, 200, { 'Content-Type': 'video/mp4' }, media.movies[0]) : json(response, null)

const RELEASE_AFTER_MS = 20_000
const mockStarted = Date.now()
const releases = () =>
  Date.now() - mockStarted < RELEASE_AFTER_MS
    ? []
    : [
        {
          slug: 'hushbeat',
          title: 'Hushbeat',
          version: '2.0.0',
          pitch: 'A cat burglar who steps one tile per beat.',
          notes: ['A skilled run now takes about five minutes. Every heist gains a fourth room, 24 rooms in all.'],
          new_game: false,
          at: new Date(mockStarted + RELEASE_AFTER_MS).toISOString(),
        },
      ]
const STORED_GAME = /^\/games\/([a-z0-9_]+)\/(speedrun|run\.mp4)$/

const handle = (request, response, media) => {
  const path = new URL(request.url, 'http://mock').pathname
  const name = scenarioName(request)
  if (path === '/live/snapshot') countSnapshot(request)
  const seconds = pageSeconds(request)
  const movie = media && movieAt(media.movies, seconds)
  const compare = media && name === 'mid' ? compareAt(media.compare, seconds) : null
  const live = scenario(name, seconds, movie, compare)
  const showing = live.snapshot.metadata.speedrun
  const routes = {
    '/live/snapshot': () => json(response, live.snapshot),
    '/live/commentary': () => json(response, live.commentary),
    '/live/questions': () => json(response, live.questions),
    '/live/oracle': () => json(response, { items: oracleAnswers(seconds) }),
    '/live/perks': () => json(response, perks(name)),
    '/kofi/thanks': () => json(response, thanks(name)),
    '/challenge': () => json(response, challenge(name)),
    '/race-hour': () => json(response, raceHour(name)),
    '/live/stream-events': () => json(response, live.channel),
    '/live/movie.mp4': () =>
      showing?.movie ? sendVersioned(response, 'video/mp4', movie.field.version, movie.body) : json(response, null),
    '/live/movie-ram.json': () =>
      showing?.movie
        ? sendVersioned(response, 'application/json', movie.field.version, JSON.stringify(movieMemory(movie.field)))
        : json(response, null),
    '/live/compare.mp4': () =>
      compare ? sendVersioned(response, 'video/mp4', compare.field.version, compare.body) : json(response, null),
    '/live/attempts.jpg': () => (media && showing?.search ? sendMosaic(response, seconds) : json(response, null)),
    '/games': () => json(response, games(name)),
    '/games/releases': () => json(response, releases()),
    '/engagement/variants/stream': () => json(response, streamVariants(request)),
    '/engagement/rankings/stream_scenes': () => json(response, fixedRanking('stream_scenes')),
    '/engagement/rankings/stream_clips': () => json(response, CLIP_RANKING),
    '/engagement/exposures': () => json(response, { kept: false }),
    '/live/heartbeat': () => respond(response, 204, {}, ''),
    '/rotation': () => json(response, rotation(name)),
  }
  const stored = path.match(STORED_GAME)
  if (path in routes) routes[path]()
  else if (stored && stored[2] === 'speedrun') json(response, storedRun(media, stored[1]))
  else if (stored && stored[2] === 'run.mp4') storedVideo(response, media)
  else if (path.startsWith('/highscores/')) json(response, board(name))
  else json(response, null)
}

const media = makeMedia()
  ? { movies: MOVIE_SECONDS.map((seconds) => readFileSync(movieFile(seconds))), compare: readFileSync(compareFile) }
  : null
const server = await createServer({
  mode: 'stream',
  server: { port: PORT, strictPort: true },
  plugins: [
    {
      name: 'stream-mock',
      transform: (code, id) => (id.endsWith('/shared/api.ts') ? code.replace(API_BASE_URL, API) : null),
      configureServer(vite) {
        vite.middlewares.use(API, (request, response) => handle(request, response, media))
      },
    },
  ],
})
await server.listen()
server.printUrls()
console.log(
  `Stream: http://localhost:${PORT}/?scenario=mid|search|lab|stuck|won|null|down|restart|bestruns|paused#api_key=x${media ? '' : ' (no ffmpeg: no movie, comparison or mosaic)'}`,
)
