import { ref } from 'vue'

const anchor = ref<HTMLElement | null>(null)
const playing = ref(false)
const dismissed = ref(false)

export const useLivePlayer = () => ({ anchor, playing, dismissed })
