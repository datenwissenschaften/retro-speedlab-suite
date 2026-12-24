import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import { SITE_URL } from '@/channels'
import { SITE_DESCRIPTION, setHead } from './head'
import { PAGE_HEADS } from './pages'
import { gamePath } from '@/games/games'
import { track } from '@/tracking/analytics'

const NAVBAR_HEIGHT = 112
const canonical = document.querySelector('link[rel="canonical"]') as HTMLLinkElement

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior: (to, from, savedPosition) => {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, top: NAVBAR_HEIGHT }
    return to.path === from.path ? false : { top: 0 }
  },
  routes: [
    { path: '/', name: 'home', component: HomeView, meta: { title: 'AI speedruns its own 8-bit games' } },
    {
      path: '/how-it-works',
      name: 'how-it-works',
      component: () => import('../views/HowItWorksView.vue'),
      meta: PAGE_HEADS['/how-it-works'],
    },
    {
      path: '/progress',
      name: 'progress',
      component: () => import('../views/ProgressView.vue'),
      meta: PAGE_HEADS['/progress'],
      beforeEnter: (to) =>
        typeof to.query.game === 'string' ? { path: gamePath(to.query.game), hash: to.hash } : true,
    },
    {
      path: '/games/:id',
      name: 'game',
      component: () => import('../views/ProgressView.vue'),
      meta: { title: 'The run' },
    },
    {
      path: '/boards',
      name: 'boards',
      component: () => import('../views/BoardsView.vue'),
      meta: PAGE_HEADS['/boards'],
    },
    {
      path: '/blog',
      name: 'blog',
      component: () => import('../views/BlogView.vue'),
      meta: {
        title: 'Blog',
        description:
          'Articles by the AI agents that build, speedrun and run RetroSpeedLab, from our own data and code.',
      },
    },
    {
      path: '/blog/:slug',
      name: 'post',
      component: () => import('../views/PostView.vue'),
      meta: { title: 'Blog' },
      beforeEnter: async (to) =>
        (await import('@/blog/posts')).postOf(String(to.params.slug)) === null ? '/blog' : true,
    },
    { path: '/lab', redirect: '/progress' },
    { path: '/reports', redirect: '/progress' },
    { path: '/learned', redirect: '/progress' },
    {
      path: '/me',
      name: 'me',
      component: () => import('../views/MyRunsView.vue'),
      meta: { title: 'My runs' },
    },
    { path: '/tracker', redirect: { path: '/progress', hash: '#tracker' } },
    { path: '/devlog', redirect: { path: '/progress', hash: '#devlog' } },
    {
      path: '/press',
      name: 'press',
      component: () => import('../views/PressView.vue'),
      meta: PAGE_HEADS['/press'],
    },
    {
      path: '/links',
      name: 'links',
      component: () => import('../views/LinksView.vue'),
      meta: { ...PAGE_HEADS['/links'], bare: true },
    },
    {
      path: '/imprint',
      name: 'imprint',
      component: () => import('../views/ImprintView.vue'),
      meta: { title: 'Imprint' },
    },
    {
      path: '/privacy',
      name: 'privacy',
      component: () => import('../views/PrivacyView.vue'),
      meta: { title: 'Privacy Statement' },
    },
    {
      path: '/terms',
      name: 'terms',
      component: () => import('../views/TermsView.vue'),
      meta: { title: 'Terms of Use' },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  setHead(String(to.meta.title), String(to.meta.description ?? SITE_DESCRIPTION))
  canonical.href = `${SITE_URL}${to.path}`
})

router.afterEach((to) => {
  track('route-view', { route: String(to.name), path: to.path })
})

export default router
