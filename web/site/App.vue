<script lang="ts" setup>
import { RouterView, useRoute } from 'vue-router'
import TheNavbar from './components/TheNavbar.vue'
import TheFooter from './components/TheFooter.vue'
import LivePlayer from './components/LivePlayer.vue'

const route = useRoute()
</script>

<template>
  <div class="min-h-screen flex flex-col text-text-primary">
    <TheNavbar v-if="!route.meta.bare" />
    <main class="container mx-auto max-w-screen-xl flex-grow px-4 py-10 md:py-14">
      <RouterView />
    </main>
    <template v-if="!route.meta.bare">
      <TheFooter />
      <LivePlayer />
    </template>
  </div>
</template>
