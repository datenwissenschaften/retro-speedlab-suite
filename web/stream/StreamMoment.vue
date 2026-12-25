<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { fetchChallenge, shoutOutText } from './challenge'
import { JINGLE, createJingle } from './jingle'
import { fetchLabRuns } from './liveApi'
import { fetchBoards, newPlayerRecords } from './playerRecord'
import { counted } from '@shared/naming'
import { beatenText } from './speedrun'
import { fetchThanks, unseenThanks } from './support'
import type { LabRunSummary } from '@shared/types'
import type { Milestone, Speedrun } from '@shared/types'

interface Moment {
  key: string
  image: string
  layout: string
  title: string
  text: string
  jingle: boolean
}

const SHOW_MS = 8000
const POLL_MS = 60000
const IMAGES: Record<string, string> = {
  level: '/images/moments/moment-level.webp',
  best: '/images/moments/moment-record.webp',
  ship: '/images/moments/moment-ship.webp',
  closer: '/images/moments/moment-record.webp',
  won: '/images/moments/moment-record.webp',
  thanks: '/images/moments/moment-level.webp',
}
const LAYOUTS: Record<string, string> = {
  level: 'center',
  best: 'split',
  ship: 'right',
  closer: 'split',
  won: 'split',
  thanks: 'thanks',
}
const TITLES: Record<string, string> = { level: 'Level beaten', best: 'New best time', closer: 'Closer to the goal' }
const UNIT_AFTER_NUMBER = /(\d) s\b/g
const UNIT_KEPT_WITH_NUMBER = '$1 s'
const PLATE_WIDTH_PX = 190
const DISPLAY_EM_PER_CHARACTER = 0.62
const LARGEST_SPLIT_TITLE_PX = 24
const splitTitleSize = (title: string) =>
  `${Math.min(LARGEST_SPLIT_TITLE_PX, PLATE_WIDTH_PX / (title.length * DISPLAY_EM_PER_CHARACTER))}px`

const props = defineProps<{ milestones: Milestone[]; run: Speedrun | null }>()
const emit = defineEmits<{ showing: [boolean] }>()
const playJingle = createJingle(new Audio(JINGLE), console.error)

const queue = ref<Moment[]>([])
const shown = ref<Moment | null>(null)
let seenMilestone: string | null = null
let seenRun: string | null = null
let showTimer: number | undefined
let pollTimer: number | undefined
const seenThanks = new Set<string>()
let thanksLoaded = false
let seenWinner: string | null = null
let challengeLoaded = false
const seenRecords = new Map<string, number>()
let recordsLoaded = false

const next = () => {
  shown.value = queue.value.shift() ?? null
  if (!shown.value) return
  if (shown.value.jingle) playJingle()
  showTimer = window.setTimeout(next, SHOW_MS)
}

watch(shown, (moment) => emit('showing', moment !== null))

const add = (moment: Moment) => {
  queue.value.push(moment)
  if (!shown.value) next()
}

watch(
  () => props.milestones.at(-1)?.at ?? null,
  (latest) => {
    if (latest === null) return
    if (seenMilestone !== null) {
      props.milestones
        .filter((milestone) => milestone.at > (seenMilestone ?? '') && milestone.kind in TITLES)
        .forEach((milestone) =>
          add({
            key: milestone.at,
            image: IMAGES[milestone.kind],
            layout: LAYOUTS[milestone.kind],
            title: TITLES[milestone.kind],
            text: milestone.text,
            jingle: milestone.kind === 'best',
          }),
        )
    }
    seenMilestone = latest
  },
  { immediate: true },
)

watch(
  () => props.run,
  (run, previous) => {
    const text = beatenText(previous ?? null, run)
    if (run && text)
      add({
        key: `won-${run.updated_at}`,
        image: IMAGES.won,
        layout: LAYOUTS.won,
        title: 'Game beaten',
        text,
        jingle: true,
      })
  },
)

const shipped = (run: LabRunSummary) => ({
  key: run.stamp,
  image: IMAGES.ship,
  layout: LAYOUTS.ship,
  title: 'The lab shipped code',
  text: `${counted(run.subagents, 'subagent task')} in ${counted(Math.round(run.minutes), 'minute')}, now in the search`,
  jingle: false,
})

const checkLab = async () => {
  try {
    const [newest] = await fetchLabRuns()
    if (!newest) return
    if (seenRun !== null && newest.stamp !== seenRun && newest.outcome === 'deployed') add(shipped(newest))
    seenRun = newest.stamp
  } catch (error) {
    console.error(error)
  }
}

const checkThanks = async () => {
  try {
    const thanks = await fetchThanks()
    if (thanksLoaded)
      unseenThanks(thanks, seenThanks).forEach((said) =>
        add({
          key: said.id,
          image: IMAGES.thanks,
          layout: LAYOUTS.thanks,
          title: 'Thank you!',
          text: said.text,
          jingle: false,
        }),
      )
    thanks.forEach((said) => seenThanks.add(said.id))
    thanksLoaded = true
  } catch (error) {
    console.error(error)
  }
}

const checkChallenge = async () => {
  try {
    const { previous } = await fetchChallenge()
    if (challengeLoaded && previous && previous.week !== seenWinner)
      add({
        key: `challenge-${previous.week}`,
        image: IMAGES.won,
        layout: LAYOUTS.won,
        title: 'Challenge winner',
        text: shoutOutText(previous),
        jingle: false,
      })
    seenWinner = previous ? previous.week : null
    challengeLoaded = true
  } catch (error) {
    console.error(error)
  }
}

const checkPlayers = async () => {
  try {
    newPlayerRecords(await fetchBoards(), seenRecords, recordsLoaded).forEach(({ key, text }) =>
      add({ key, image: IMAGES.won, layout: LAYOUTS.won, title: 'New human record', text, jingle: true }),
    )
    recordsLoaded = true
  } catch (error) {
    console.error(error)
  }
}

const poll = () => {
  checkLab()
  checkThanks()
  checkChallenge()
  checkPlayers()
}

onMounted(() => {
  poll()
  pollTimer = window.setInterval(poll, POLL_MS)
})
onBeforeUnmount(() => {
  window.clearInterval(pollTimer)
  window.clearTimeout(showTimer)
})
</script>

<template>
  <Transition name="moment">
    <div v-if="shown" :key="shown.key" class="stream-moment" role="status">
      <img :src="shown.image" alt="" class="stream-moment-art" />
      <div :class="['stream-moment-face', `stream-moment-face-${shown.layout}`]">
        <strong :style="shown.layout === 'split' ? { fontSize: splitTitleSize(shown.title) } : undefined">{{
          shown.title
        }}</strong>
        <span>{{ shown.text.replace(UNIT_AFTER_NUMBER, UNIT_KEPT_WITH_NUMBER) }}</span>
      </div>
    </div>
  </Transition>
</template>
