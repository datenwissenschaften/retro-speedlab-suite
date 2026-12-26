<script lang="ts" setup>
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { EXAMPLES, MAX_QUESTION_CHARS, WARN_CHARS, askable, charactersLeft } from './ask'

const props = defineProps<{ asking: boolean; first: boolean }>()
const emit = defineEmits<{ ask: [question: string] }>()

const question = ref('')
const field = useTemplateRef<HTMLTextAreaElement>('field')
const left = computed(() => charactersLeft(question.value))
const ready = computed(() => !props.asking && askable(question.value))

function submit(): void {
  if (!ready.value) return
  emit('ask', question.value.trim())
  question.value = ''
}

function example(text: string): void {
  question.value = text
  submit()
}

onMounted(() => field.value?.focus())
</script>

<template>
  <form class="ask" @submit.prevent="submit">
    <label class="label" for="oracle-question">Your question</label>
    <div class="slot">
      <textarea
        id="oracle-question"
        ref="field"
        v-model="question"
        :maxlength="MAX_QUESTION_CHARS"
        aria-describedby="oracle-left"
        placeholder="Ask me anything. Go on, I don't bite."
        rows="2"
        @keydown.enter.exact.prevent="submit"
      ></textarea>
      <button :disabled="!ready" class="coin" type="submit">{{ asking ? '…' : 'Ask' }}</button>
    </div>
    <span v-show="left <= WARN_CHARS" id="oracle-left" class="left">{{ left }} characters left</span>
    <div v-if="first" class="examples">
      <button v-for="text in EXAMPLES" :key="text" :disabled="asking" type="button" @click="example(text)">
        {{ text }}
      </button>
    </div>
  </form>
</template>

<style scoped src="./OracleAsk.css"></style>
