<script lang="ts" setup>
import { MessageSquare, Pause } from 'lucide-vue-next'
import { CEO_DESK } from '@/company/company'
</script>

<template>
  <section aria-labelledby="ceo-title" class="panel grid gap-6 p-6 md:grid-cols-2 md:p-8">
    <div>
      <p class="eyebrow">The control room</p>
      <h2 id="ceo-title" class="display-type mt-2 text-2xl tracking-wide text-text-primary md:text-3xl">
        One interface: the console
      </h2>
      <p class="mt-3 leading-relaxed text-text-secondary">
        The owner oversees the studio from one web console on the phone. Everything runs and publishes by itself; one
        Pause button holds it all, and no laptop is needed for daily operations.
      </p>
      <dl class="mt-5 space-y-3">
        <div v-for="item in CEO_DESK" :key="item.title" class="flex gap-3">
          <dt class="eyebrow w-24 shrink-0 pt-0.5 text-primary">{{ item.title }}</dt>
          <dd class="text-sm text-text-secondary">{{ item.text }}</dd>
        </div>
      </dl>
    </div>
    <div aria-hidden="true" class="ceo-card self-center">
      <p class="text-xs font-bold text-secondary">RetroSpeedLab · console</p>
      <p class="mt-2 font-bold text-text-primary">Autonomous publishing is on.</p>
      <p class="mt-1 text-sm text-text-secondary">
        Shorts, posts, articles and A/B winners go out once they pass the checks and the critic.
      </p>
      <div class="mt-4 flex gap-2">
        <span class="ceo-button ceo-primary"><Pause class="h-4 w-4" /> Pause</span>
      </div>
      <p class="ceo-thread mt-4 flex items-center gap-2 text-xs text-text-secondary">
        <MessageSquare class="h-4 w-4 text-primary" /> A/B test play_button: race wins
      </p>
    </div>
  </section>
</template>

<style scoped>
.ceo-card {
  padding: 1.25rem;
  border-left: 4px solid var(--mint);
  background: rgba(18, 15, 18, 0.92);
  box-shadow: 4px 4px 0 var(--copper-dark);
  animation: ceo-arrive 6s ease-in-out infinite;
}

.ceo-button {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.4rem 0.8rem;
  border: 1px solid rgba(230, 184, 92, 0.45);
  font-size: 0.85rem;
  font-weight: 700;
}

.ceo-primary {
  border-color: var(--mint);
  color: var(--mint);
  animation: ceo-press 6s ease-in-out infinite;
}

.ceo-thread {
  animation: ceo-thread 6s ease-in-out infinite;
}

@keyframes ceo-arrive {
  0% {
    opacity: 0;
    transform: translateY(12px);
  }
  10%,
  100% {
    opacity: 1;
    transform: none;
  }
}

@keyframes ceo-press {
  0%,
  45%,
  60%,
  100% {
    background: transparent;
  }
  50% {
    background: rgba(97, 231, 207, 0.25);
  }
}

@keyframes ceo-thread {
  0%,
  55% {
    opacity: 0;
  }
  65%,
  100% {
    opacity: 1;
  }
}
</style>
