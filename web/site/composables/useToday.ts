import { computed, effectScope } from 'vue'
import { useRequest } from '@/composables/useRequest'
import { todayItems } from '@/home/today'
import { speedlabApi } from '@/services/speedlab'
import { VIEWER_ZONE } from '@shared/time'

const loadToday = () => Promise.all([speedlabApi.getDaily(), speedlabApi.getChallenge(), speedlabApi.getRaceHour()])

const createToday = () => {
  const { data, error } = useRequest(null, loadToday)
  const items = computed(() =>
    data.value === null ? [] : todayItems(data.value[0], data.value[1], data.value[2], VIEWER_ZONE),
  )
  const daily = computed(() => (data.value === null ? null : data.value[0]))
  return { items, daily, error }
}

// one request per visit, shared by the HUD bar, the title screen and the homepage strip
const today = effectScope(true).run(createToday)

export const useToday = () => {
  if (today === undefined) throw new Error('The today scope did not run')
  return today
}
