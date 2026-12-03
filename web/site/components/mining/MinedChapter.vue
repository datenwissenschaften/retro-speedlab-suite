<script lang="ts" setup>
import { computed } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import LevelFramesChart from '@/components/mining/LevelFramesChart.vue'
import LevelShrinkChart from '@/components/mining/LevelShrinkChart.vue'
import PositionHeatmap from '@/components/mining/PositionHeatmap.vue'
import RamHeatmap from '@/components/mining/RamHeatmap.vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import { useRequest } from '@/composables/useRequest'
import { countLabel, percentLabel } from '@shared/naming'
import type { LabGame } from '@/games/types'
import { frameSeconds, levelRows, levelsOf } from '@/mining/mining'
import { speedlabApi } from '@/services/speedlab'
import { stopwatch } from '@shared/runtime'
import { localTime } from '@shared/time'

const props = defineProps<{ game: LabGame; opened: boolean }>()

const { data: mining, loading, error } = useRequest(() => props.game.slug, speedlabApi.getGameMining)

const record = computed(() => (mining.value === null ? null : mining.value.record))
const levels = computed(() =>
  mining.value === null
    ? []
    : levelRows(mining.value.segments)
        .map((row) => row.level)
        .filter((level) => mining.value !== null && mining.value.positions.some((cell) => cell.level === level)),
)
const ramLevels = computed(() =>
  mining.value === null
    ? []
    : levelsOf(
        mining.value.ram,
        levelRows(mining.value.segments).map((row) => row.level),
      ),
)
const summary = computed(() => {
  const known = record.value
  if (known === null) return 'Not mined yet'
  return `${known.costliest_level} costs ${percentLabel(known.costliest_share)} of the run`
})
</script>

<template>
  <StoryChapter :game="game.slug" :number="4" :opened="opened" chapter="mined" title="Where the time goes">
    <template #summary>
      <span class="display-type mt-1 block text-xl leading-tight text-text-primary md:text-2xl">{{ summary }}</span>
      <span class="mt-1 block text-sm text-text-secondary">
        Every frame of the verified record, replayed automatically each night.
      </span>
    </template>
    <BasePageState v-if="loading" :message="`Loading the mined record of ${game.title}...`" />
    <BasePageState v-else-if="error" :message="error" />
    <section v-else-if="!mining || !record" class="space-y-2">
      <p class="display-type text-xl text-text-primary">No mined record yet</p>
      <p class="text-sm text-text-secondary">
        No record of this game has been analysed yet. Each night every new record is replayed frame by frame.
      </p>
    </section>
    <div v-else class="space-y-8">
      <dl class="grid gap-3 sm:grid-cols-3">
        <div class="border border-primary/30 p-4">
          <dt class="text-xs uppercase tracking-widest text-text-secondary">Replayed</dt>
          <dd class="display-type mt-1 text-lg text-text-primary">
            {{ record.identical_pieces }} of {{ record.pieces }} pieces byte for byte
          </dd>
          <dd class="mt-1 text-xs text-text-secondary">
            {{ countLabel(record.frames) }} frames on v{{ record.cartridge_version }} ·
            {{ localTime(new Date(record.mined_at)) }}
          </dd>
        </div>
        <div class="border border-primary/30 p-4">
          <dt class="text-xs uppercase tracking-widest text-text-secondary">Costliest level</dt>
          <dd class="display-type mt-1 text-lg text-text-primary">{{ record.costliest_level }}</dd>
          <dd class="mt-1 text-xs text-text-secondary">
            {{ stopwatch(frameSeconds(record.costliest_frames)) }} · {{ percentLabel(record.costliest_share) }} of the
            run
          </dd>
        </div>
        <div class="border border-primary/30 p-4">
          <dt class="text-xs uppercase tracking-widest text-text-secondary">Costliest piece</dt>
          <dd class="display-type mt-1 text-lg text-text-primary">
            Piece {{ record.costliest_piece_segment }} · {{ record.costliest_piece_level }}
          </dd>
          <dd class="mt-1 text-xs text-text-secondary">{{ countLabel(record.costliest_piece_frames) }} frames</dd>
        </div>
      </dl>
      <p v-if="!record.replays_identically" class="text-sm font-bold text-text-primary">
        Only {{ record.identical_pieces }} of {{ record.pieces }} pieces replay to the record's own RAM on version
        {{ record.cartridge_version }}; the charts below count only those.
      </p>
      <LevelFramesChart :costliest="record.costliest_level" :segments="mining.segments" />
      <LevelShrinkChart v-if="mining.history.length" :history="mining.history" />
      <p v-else class="text-sm text-text-secondary">
        No won run has been recorded yet, so there is no level history to draw.
      </p>
      <PositionHeatmap v-if="levels.length" :cells="mining.positions" :levels="levels" />
      <RamHeatmap v-if="ramLevels.length" :cells="mining.ram" :labels="record.labels" :levels="ramLevels" />
    </div>
  </StoryChapter>
</template>
