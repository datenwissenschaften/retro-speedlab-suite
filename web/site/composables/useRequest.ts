import { type MaybeRefOrGetter, ref, type Ref, toValue, watch } from 'vue'

export const useRequest = <T, K>(key: MaybeRefOrGetter<K>, load: (key: K) => Promise<T>) => {
  const data = ref<T | null>(null) as Ref<T | null>
  const loading = ref(true)
  const error = ref<string | null>(null)

  const fetch = async (currentKey: K) => {
    loading.value = true
    error.value = null
    try {
      data.value = await load(currentKey)
    } catch (err) {
      console.error(err)
      error.value = 'The lab could not be reached. Please try again later.'
    } finally {
      loading.value = false
    }
  }

  watch(() => toValue(key), fetch, { immediate: true })

  return { data, loading, error }
}
