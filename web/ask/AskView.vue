<script lang="ts" setup>
import { computed, ref } from 'vue'
import QueryTable from './QueryTable.vue'
import { SITE_URL } from '@/channels'
import { EXAMPLES, MAX_QUESTION_CHARS, ask, askApi, askable, charactersLeft, type Reply } from './ask'

const question = ref('')
const asking = ref(false)
const reply = ref<Reply | null>(null)
const left = computed(() => charactersLeft(question.value))

async function submit(): Promise<void> {
  if (!askable(question.value) || asking.value) return
  asking.value = true
  reply.value = await ask(askApi, question.value)
  asking.value = false
}

function example(text: string): void {
  question.value = text
  void submit()
}
</script>

<template>
  <main class="page">
    <header class="masthead">
      <a :href="SITE_URL" class="brand">
        <img alt="" height="56" src="/images/branding/logo-192.png" width="56" />
        <span class="pixel">RetroSpeedLab</span>
      </a>
      <h1>Ask me anything</h1>
      <p class="lead">
        Ask about the AI's runs and records, the games, human highscores and the stream. An AI analyst writes the SQL, a
        second one checks it, and you see both.
      </p>
    </header>

    <form class="panel" @submit.prevent="submit">
      <label class="pixel" for="question">Your question</label>
      <textarea
        id="question"
        v-model="question"
        :maxlength="MAX_QUESTION_CHARS"
        placeholder="What is the AI's record in Pip Express?"
        rows="3"
        @keydown.enter.exact.prevent="submit"
      />
      <div class="actions">
        <span class="muted">{{ left }} characters left</span>
        <button :disabled="asking || !askable(question)" class="pixel" type="submit">
          {{ asking ? 'Thinking…' : 'Ask' }}
        </button>
      </div>
    </form>

    <div class="examples">
      <button v-for="text in EXAMPLES" :key="text" :disabled="asking" type="button" @click="example(text)">
        {{ text }}
      </button>
    </div>

    <section v-if="reply" aria-live="polite" class="panel answer">
      <p :class="{ muted: reply.outcome !== 'answered' && reply.outcome !== 'cached' }">{{ reply.text }}</p>
      <QueryTable v-for="query in reply.queries" :key="query.sql" :query="query" />
    </section>

    <footer class="muted">
      Answers come from a nightly snapshot of RetroSpeedLab's public data. A few questions per hour each.
    </footer>
  </main>
</template>
