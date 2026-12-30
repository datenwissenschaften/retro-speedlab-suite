<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AiVoice from './AiVoice.vue'
import CompareScene from './CompareScene.vue'
import EmoteRain from './EmoteRain.vue'
import InsightPanel from './InsightPanel.vue'
import IntermissionPanel from './IntermissionPanel.vue'
import IntermissionScreen from './IntermissionScreen.vue'
import LabScene from './LabScene.vue'
import NextOnStream from './NextOnStream.vue'
import ReplayQueue from './ReplayQueue.vue'
import MemoryPanel from './MemoryPanel.vue'
import ObjectivesPanel from './ObjectivesPanel.vue'
import SearchCam from './SearchCam.vue'
import SearchPanel from './SearchPanel.vue'
import HighscorePanel from './HighscorePanel.vue'
import ChallengePanel from './ChallengePanel.vue'
import RacePanel from './RacePanel.vue'
import SplitsPanel from './SplitsPanel.vue'
import StreamEventsPanel from './StreamEventsPanel.vue'
import StreamMoment from './StreamMoment.vue'
import ReleaseBanner from './ReleaseBanner.vue'
import OracleOnStream from './OracleOnStream.vue'
import { moodOf } from './mood'
import { useFreshItem } from './freshItem'
import { useAttempts, wantsAttempts } from './attempts'
import { direct, firstDirection, sceneLabel, searchCamDuration } from './director'
import { useExposures } from './exposure'
import { onAirVideo, useHeartbeat } from './heartbeat'
import { useLivePoll } from './livePoll'
import { fetchLive, fetchTwitchOfflineMinutes, postLive, reportShown } from './liveApi'
import { counted, words } from '@shared/naming'
import { createObsControl } from './obsControl'
import { useDeployReload } from './pageBundle'
import { downloadVideo, fetchVersion, following, playlist, stateAt, upcoming } from './movie'
import { memoryAt } from './movieMemory'
import { createMoviePlayer } from './moviePlayer'
import { stopwatch } from '@shared/runtime'
import { waitingCard } from '@shared/gameStory'
import { storyVideo, useIntermission } from './intermission'
import { useRanking } from './ranking'
import { racingGame, useRaceHour } from './raceHour'
import { upNext } from './replayQueue'
import { newGames } from './release'
import { beatenLine, useGames } from './collection'
import { currentShow, useSchedule } from './schedule'
import { levelsBeaten } from '@shared/speedrun'
import { statusLine } from './speedrun'
import { emphasizesHighscore, showsStory, useStreamVariants } from './streamVariants'
import { SUPPORT_NOTE, supportNoteShown } from './support'
import { useWatchdog } from './watchdog'
import { currentLiveRun } from './liveRun'
import type { Commentary, CompareClip, MovieMemory, Perks, Questions, Snapshot } from './types'
import type { Movie } from '@shared/types'
import './stream.css'

const STAGE_WIDTH = 1280
const STAGE_HEIGHT = 720
const SNAPSHOT_INTERVAL_MS = 1500
const DIRECT_MS = 1000
const CLOCK_INTERVAL_MS = 1000
const COMMENTARY_MS = 5000
const QUESTIONS_MS = 5000
const QUESTION_SHOW_MS = 20000
const PERKS_MS = 2000
const SPLIT_ROWS = 10
const NEW_ROUTE_MS = 5000
const CLIP_DELAY_MS = 3000

const screen = ref<HTMLVideoElement | null>(null)
const playing = ref<Movie | null>(null)
const playhead = ref<number | null>(null)
const newRoute = ref(false)
const momentShown = ref(false)
const momentEndedAt = ref<number | null>(null)
const movieReady = ref(false)
const memories = ref<Record<string, MovieMemory>>({})
const compareClip = ref<CompareClip | null>(null)
const direction = ref(firstDirection(Date.now()))
const scene = computed(() => direction.value.scene)
const snapshot = ref<Snapshot>({})
const scale = ref(1)
const now = ref(new Date())
let snapshotTimer: number | undefined
let clockTimer: number | undefined
let directTimer: number | undefined
let newRouteTimer: number | undefined
let reportedVersion: string | null = null

useDeployReload(
  () => snapshot.value.server?.release ?? null,
  () => !momentShown.value && !newRoute.value && scene.value !== 'compare',
)
const announceNewRoute = () => {
  newRoute.value = true
  window.clearTimeout(newRouteTimer)
  newRouteTimer = window.setTimeout(() => {
    newRoute.value = false
  }, NEW_ROUTE_MS)
}
const loadMemory = async (movie: Movie) => {
  const loaded = (await fetchVersion<MovieMemory>('movie-ram.json', movie.version, 'json')).data
  const shown = playing.value?.version
  const kept = shown && memories.value[shown] ? { [shown]: memories.value[shown] } : {}
  memories.value = { ...kept, [movie.version]: loaded }
}

const labRun = computed(() => {
  const lab = snapshot.value.metadata?.lab_run
  return lab?.active ? lab : null
})
const games = useGames()
const speedrun = computed(() => currentLiveRun(snapshot.value.metadata?.speedrun ?? null, games.value))
const game = computed(() => speedrun.value?.game?.id ?? '')
const workers = computed(() => speedrun.value?.search?.workers ?? [])
const pick = computed(() => snapshot.value.metadata?.pick ?? null)
const status = computed(() => (speedrun.value ? statusLine(speedrun.value, labRun.value !== null, now.value) : null))
const reel = computed(() => playlist(speedrun.value))
const sceneRanking = useRanking('stream_scenes')
const clipRanking = useRanking('stream_clips')
const { tested: testedVariants, shown: variants } = useStreamVariants()
const { shows, paused: searchPaused } = useSchedule()
const freshGames = computed(() => newGames(games.value, now.value))
const beaten = computed(() => (speedrun.value?.game ? beatenLine(speedrun.value.game.collection, games.value) : null))
const onNow = computed(() => currentShow(shows.value, now.value))
const bestRuns = computed(() => onNow.value !== null && onNow.value.best_runs)
const raceHour = useRaceHour()
const racing = computed(() => racingGame(raceHour.value))
const {
  active: searchSilent,
  searchSilent: searchQuiet,
  replay,
  video: replayVideo,
  reel: replayReel,
  loop: replayLoop,
  advance: nextReplay,
} = useIntermission(
  () => speedrun.value,
  () => now.value,
  () => clipRanking.value,
  () => bestRuns.value,
  () => racing.value,
)
const attempts = useAttempts(() => wantsAttempts(speedrun.value?.search ?? null, searchQuiet.value))
const inIntermission = computed(() => scene.value === 'intermission')
const shownRun = computed(() => (inIntermission.value ? (replay.value?.run ?? null) : speedrun.value))
const shownGame = computed(() => (inIntermission.value ? (replay.value?.game ?? '') : game.value))
const replayedGame = computed(() => games.value.find((entry) => entry.slug === shownGame.value) ?? null)
const replayStory = computed(() =>
  replay.value !== null && showsStory(variants.value) ? storyVideo(replay.value) : null,
)
const nextReplays = computed(() =>
  replay.value === null ? [] : upNext(replayReel.value, replay.value.game, games.value),
)

const step = (ended: boolean) => {
  direction.value = direct(direction.value, {
    now: Date.now(),
    movie: movieReady.value && speedrun.value !== null,
    attempts: attempts.value !== null,
    lab: labRun.value !== null,
    compare: compareClip.value?.compare.version ?? null,
    ended,
    intermission: searchSilent.value,
    searchCamMs: searchCamDuration(sceneRanking.value),
  })
}

const player = createMoviePlayer({
  video: () => screen.value as HTMLVideoElement,
  onMovie: (movie, faster) => {
    playing.value = movie
    playhead.value = 0
    if (faster) announceNewRoute()
    player.show(following(reel.value, movie))
  },
  onLoaded: (movie) => {
    movieReady.value = true
    loadMemory(movie).catch(() => undefined)
  },
  onTime: (seconds) => {
    playhead.value = seconds
  },
  onEnded: () => {
    const ended = scene.value
    const movie = playing.value
    if (ended === 'run' && movie && movie.version !== reportedVersion) {
      reportedVersion = movie.version
      window.setTimeout(() => reportShown(movie.part).catch((error) => console.error(error)), CLIP_DELAY_MS)
    }
    if (ended !== 'lab') step(true)
    if (scene.value === ended) player.replay()
  },
})
const obsStudio = window.obsstudio
const obsControl =
  obsStudio === undefined
    ? null
    : createObsControl(
        obsStudio,
        (report) => postLive('obs', report).catch((error) => console.error(error)),
        fetchTwitchOfflineMinutes,
      )
const loadSnapshot = async () => {
  try {
    snapshot.value = (await fetchLive<Snapshot>('snapshot', 'no-store', 'json')).data
    watchdog.markData()
  } catch (error) {
    console.error('The snapshot is unavailable', error)
  }
}
const fit = () => {
  scale.value = Math.min(window.innerWidth / STAGE_WIDTH, window.innerHeight / STAGE_HEIGHT)
}
const stageStyle = computed(() => ({
  transform: `translate(${(window.innerWidth - STAGE_WIDTH * scale.value) / 2}px, ${(window.innerHeight - STAGE_HEIGHT * scale.value) / 2}px) scale(${scale.value})`,
}))

const twitch = computed(() => snapshot.value.server?.twitch === true)
const moving = computed(() => {
  if (!twitch.value) return false
  if (scene.value === 'search') return attempts.value !== null
  if (scene.value === 'intermission') return replayVideo.value !== null
  return scene.value !== 'lab' || movieReady.value
})
const intermissionScreen = ref<InstanceType<typeof IntermissionScreen> | null>(null)
const recover = () => {
  loadSnapshot()
  step(true)
  if (scene.value === 'run' || scene.value === 'lab') player.recover()
  if (scene.value === 'intermission' && intermissionScreen.value) intermissionScreen.value.recover()
}
const watchdog = useWatchdog(() => moving.value, recover)
useHeartbeat(
  watchdog.state,
  () => scene.value,
  () =>
    onAirVideo(
      scene.value,
      intermissionScreen.value === null ? null : intermissionScreen.value.screen,
      screen.value as HTMLVideoElement,
    ),
)
watch(attempts, (shown) => {
  if (shown && scene.value === 'search') watchdog.markPicture()
})
const gameOnScreen = () => (shownGame.value === '' ? null : shownGame.value)
useExposures(
  'stream_scenes',
  () => (twitch.value ? scene.value : null),
  gameOnScreen,
  () => ({ arm: sceneRanking.value.mode, variants: testedVariants.value }),
)
useExposures(
  'stream_clips',
  () =>
    twitch.value && inIntermission.value && replay.value !== null && replayVideo.value !== null
      ? replay.value.game
      : null,
  gameOnScreen,
  () => ({ arm: clipRanking.value.mode, variants: testedVariants.value }),
)
let streaming = false
watch(twitch, (enabled) => {
  if (!enabled || streaming) return
  streaming = true
  player.start()
  player.show(reel.value[0] ?? null)
  if (obsControl !== null) obsControl.start()
})
watch(scene, (current, previous) => {
  if (current === 'run' || (current === 'lab' && previous !== 'run')) player.replay()
  else if (current !== 'lab') player.pause()
})

onMounted(() => {
  fit()
  loadSnapshot()
  window.addEventListener('resize', fit)
  snapshotTimer = window.setInterval(loadSnapshot, SNAPSHOT_INTERVAL_MS)
  clockTimer = window.setInterval(() => {
    now.value = new Date()
  }, CLOCK_INTERVAL_MS)
  directTimer = window.setInterval(() => step(false), DIRECT_MS)
})
onBeforeUnmount(() => {
  player.stop()
  if (obsControl !== null) obsControl.stop()
  window.removeEventListener('resize', fit)
  window.clearInterval(snapshotTimer)
  window.clearInterval(clockTimer)
  window.clearInterval(directTimer)
  window.clearTimeout(newRouteTimer)
})

const moviePlayhead = computed(() =>
  playing.value && playhead.value !== null
    ? { seconds: playhead.value, state: stateAt(playing.value, playhead.value), part: playing.value.part }
    : null,
)
const memoryValues = computed(() => {
  const memory = playing.value && memories.value[playing.value.version]
  return memory && playing.value && playhead.value !== null
    ? memoryAt(memory, playing.value.frame_rate, playhead.value)
    : null
})
const camTitle = computed(() => {
  const search = speedrun.value?.search
  if (!search) return 'Between rounds'
  if (search.beat !== null) return `Shortening ${words(search.state)} · under ${counted(search.beat, 'frame')}`
  return `Searching ${words(search.state)} · round ${search.round} of ${search.rounds}`
})
const waiting = computed(() => waitingCard(speedrun.value, camTitle.value))
const compareVersion = computed(() => (speedrun.value ? (speedrun.value.compare?.version ?? null) : undefined))
watch(
  () => reel.value.map((movie) => movie.version).join(),
  () => {
    if (streaming) player.show(upcoming(reel.value, playing.value))
  },
)
watch(compareVersion, async (version, previous) => {
  const compare = speedrun.value?.compare
  if (previous === undefined || !version || !compare) return
  const source = await downloadVideo('compare.mp4', version).catch(() => null)
  if (!source) return
  if (compareClip.value) URL.revokeObjectURL(compareClip.value.source)
  compareClip.value = { compare, source }
})
const commentary = useLivePoll<Commentary>('commentary', COMMENTARY_MS)
const questions = useLivePoll<Questions>('questions', QUESTIONS_MS)
const perks = useLivePoll<Perks>('perks', PERKS_MS)
const workerNames = computed(() => perks.value?.workers.map((worker) => worker.name) ?? [])
const question = useFreshItem(questions, (item) => `${item.at}:${item.viewer}`, QUESTION_SHOW_MS)
const critic = computed(() => snapshot.value.metadata?.critic ?? null)
const milestones = computed(() => speedrun.value?.milestones ?? [])
watch(momentShown, (shown, was) => {
  if (was && !shown) momentEndedAt.value = Date.now()
})
const supportShown = computed(() => supportNoteShown(now.value.getTime(), momentEndedAt.value))
const mood = computed(() =>
  moodOf(Boolean(speedrun.value?.stuck), milestones.value.at(-1)?.at ?? null, now.value.getTime()),
)
</script>

<template>
  <div class="stream-view">
    <div class="stream-stage" :style="stageStyle">
      <div class="stream-left" :class="{ 'emphasis-highscore': emphasizesHighscore(variants) }">
        <SplitsPanel
          :speedrun="shownRun"
          :game="shownGame"
          :playhead="inIntermission ? null : moviePlayhead"
          :searching="!inIntermission"
          :count="SPLIT_ROWS"
          :fresh="freshGames.has(shownGame)"
          :beaten="beaten"
        />
        <HighscorePanel :game="shownGame" />
        <RacePanel v-if="raceHour" :race="raceHour" />
        <ChallengePanel v-if="racing === null" />
        <Transition name="fade" mode="out-in">
          <p v-if="status && !inIntermission" :key="status.tone" :class="`status-line status-${status.tone}`">
            {{ status.text }}
          </p>
        </Transition>
      </div>

      <div class="stream-screen">
        <div class="run-layer" :class="{ shown: scene === 'run' || scene === 'lab', pip: scene === 'lab' }">
          <video
            ref="screen"
            class="stream-video crt-picture"
            aria-label="The best verified attempt"
            muted
            playsinline
          ></video>
        </div>
        <Transition name="scene">
          <div v-if="scene === 'search'" class="scene-layer">
            <SearchCam v-if="attempts" :attempts="attempts" :workers="workers" :names="workerNames" :title="camTitle" />
            <div v-else class="stream-waiting">
              <span class="stream-waiting-kicker">{{ waiting.kicker }}</span>
              <strong class="stream-waiting-title"
                >{{ waiting.title
                }}<span v-if="waiting.running" class="stream-waiting-dots"><i>.</i><i>.</i><i>.</i></span></strong
              >
              <span class="stream-waiting-copy">{{ waiting.copy }}</span>
              <dl v-if="speedrun" class="stream-waiting-stats">
                <div>
                  <dt>Run time</dt>
                  <dd>{{ stopwatch(speedrun.seconds) }}</dd>
                </div>
                <div>
                  <dt>Furthest</dt>
                  <dd>{{ words(speedrun.reached) }}</dd>
                </div>
                <div>
                  <dt>Levels cleared</dt>
                  <dd>{{ levelsBeaten(speedrun) }}</dd>
                </div>
              </dl>
            </div>
          </div>
        </Transition>
        <Transition name="scene">
          <div v-if="scene === 'compare' && compareClip" class="scene-layer">
            <CompareScene :key="compareClip.compare.version" :clip="compareClip" @done="step(true)" />
          </div>
        </Transition>
        <Transition name="scene">
          <div v-if="scene === 'lab' && labRun" class="scene-layer lab-layer">
            <LabScene :lab="labRun" :now="now" />
          </div>
        </Transition>
        <Transition name="scene">
          <IntermissionScreen
            v-if="inIntermission"
            ref="intermissionScreen"
            :title="replay?.run.game?.title ?? null"
            :video="replayVideo"
            :story="replayStory"
            :loop="replayLoop"
            :best-runs="bestRuns"
            :paused="searchPaused"
            @ended="nextReplay"
          />
        </Transition>
        <div class="crt-glass" aria-hidden="true"></div>
        <div v-if="!inIntermission" class="screen-hud">
          <span class="hud-group">
            <Transition name="fade" mode="out-in">
              <span v-if="speedrun" :key="scene" class="hud-chip scene-chip">{{
                sceneLabel(scene, playing?.part ?? null)
              }}</span>
            </Transition>
            <span v-if="scene === 'run' && moviePlayhead" class="hud-chip"
              ><i class="live-dot"></i>{{ words(moviePlayhead.state) }}</span
            >
            <span v-if="pick" class="hud-chip">Picked by {{ pick.viewer }}</span>
            <Transition name="fade">
              <span v-if="supportShown" class="hud-chip">{{ SUPPORT_NOTE }}</span>
            </Transition>
          </span>
          <span v-if="scene === 'run' && moviePlayhead" class="hud-chip tabular">{{
            stopwatch(moviePlayhead.seconds)
          }}</span>
        </div>
        <Transition name="fade">
          <div v-if="scene === 'run' && newRoute && playing" class="new-route">
            <span class="new-route-kicker">New route</span>
            <strong class="tabular">{{ stopwatch(playing.seconds) }}</strong>
          </div>
        </Transition>
        <Transition name="fade">
          <div v-if="snapshot.server && !twitch" class="stream-waiting">
            <span class="stream-waiting-kicker">Stream off</span>
            <strong class="stream-waiting-title">Twitch is disabled</strong>
            <span class="stream-waiting-copy">Set twitch.enabled to true in config.yaml to stream the run.</span>
          </div>
        </Transition>
      </div>

      <div v-if="inIntermission" class="stream-right">
        <IntermissionPanel
          :run="replay?.run ?? null"
          :game="replayedGame"
          :live-at="bestRuns && onNow ? onNow.ends_at : null"
          :paused="searchPaused"
        />
        <ReplayQueue :replays="nextReplays" />
        <NextOnStream :shows="shows" :now="now" />
      </div>
      <div v-else class="stream-right">
        <ObjectivesPanel :speedrun="speedrun" />
        <SearchPanel :speedrun="speedrun" :now="now" />
        <div class="insight-slot">
          <Transition name="scene">
            <MemoryPanel v-if="scene === 'run'" :values="memoryValues" :seconds="moviePlayhead?.seconds ?? null" />
            <InsightPanel
              v-else
              :speedrun="speedrun"
              :lab="labRun"
              :commentary="commentary"
              :critic="critic"
              :questions="questions"
              :now="now"
            />
          </Transition>
        </div>
        <NextOnStream :shows="shows" :now="now" />
      </div>

      <StreamMoment :milestones="milestones" :run="speedrun" @showing="momentShown = $event" />
      <ReleaseBanner />
      <OracleOnStream />
      <EmoteRain :rains="perks?.rains ?? []" />

      <div class="stream-bottom">
        <section class="panel tuna-card" aria-label="Now playing">
          <span class="panel-title">Now playing</span>
        </section>
        <AiVoice
          :commentary="inIntermission ? null : commentary"
          :question="inIntermission ? null : question"
          :mood="inIntermission ? 'focused' : mood"
        />
        <StreamEventsPanel />
      </div>
    </div>
  </div>
</template>
