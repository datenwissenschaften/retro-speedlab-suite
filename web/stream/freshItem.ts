import { computed, onScopeDispose, ref, watch, type ComputedRef, type Ref } from 'vue'

interface Items<Item> {
  items: Item[]
}

// Only what arrives while the overlay runs goes on air: the first answered poll marks what was there before,
// and a failed poll (null) changes nothing, so an outage never replays the last item.
export const useFreshItem = <Item>(
  polled: Ref<Items<Item> | null>,
  keyOf: (item: Item) => string,
  showMs: number,
): ComputedRef<Item | null> => {
  const shownKey = ref<string | null>(null)
  let seen: string | null | undefined
  let timer: ReturnType<typeof setTimeout> | undefined
  const latest = computed(() => (polled.value === null ? null : (polled.value.items.at(-1) ?? null)))

  watch(polled, (answered) => {
    if (answered === null) return
    const key = latest.value === null ? null : keyOf(latest.value)
    if (seen !== undefined && key !== null && key !== seen) {
      clearTimeout(timer)
      shownKey.value = key
      timer = setTimeout(() => {
        shownKey.value = null
      }, showMs)
    }
    seen = key
  })
  onScopeDispose(() => clearTimeout(timer))

  return computed(() => (latest.value !== null && keyOf(latest.value) === shownKey.value ? latest.value : null))
}
