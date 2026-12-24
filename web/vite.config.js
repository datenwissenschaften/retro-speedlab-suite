import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/postcss'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { blogPages } from './blogPages.js'
import { gamePages } from './gamePages.js'
import { liveApi } from './liveApi.js'
import { pressKitZip } from './pressKit.js'
import { sitePages } from './sitePages.js'

const PORTS = { site: 8112, stream: 8113 }
const ASK_MODE = 'ask'
const ALTCHA = 'altcha-widget'
const TEST_MODE = 'test'
const COVERAGE = {
  provider: 'v8',
  include: ['site/**', 'stream/**', 'ask/**', 'shared/**'],
  reporter: ['text-summary', 'html', 'lcovonly', 'json-summary'],
}

const directory = (name) => fileURLToPath(new URL(name, import.meta.url))

const now = new Date()
const appVersion = `${now.getUTCFullYear()}.${now.getUTCMonth() + 1}.${now.getUTCDate()}`

const base = {
  define: { 'import.meta.env.APP_VERSION': JSON.stringify(appVersion) },
  plugins: [vue()],
  css: { postcss: { plugins: [tailwindcss()] } },
  resolve: { alias: { '@': directory('./site'), '@shared': directory('./shared') } },
}

// The Oracle is one custom element, <rsl-oracle>, that the ask app serves as /oracle.js to the website and
// the docs. Its components keep their styles in its shadow root; the cabinet and ALTCHA load on opening.
const oracle = {
  ...base,
  plugins: [vue({ customElement: true, template: { compilerOptions: { isCustomElement: (tag) => tag === ALTCHA } } })],
  define: { ...base.define, 'process.env.NODE_ENV': JSON.stringify('production') },
  publicDir: directory('./ask/public'),
  // Relative, so the lazy chunks load from the ask app wherever the element runs.
  base: './',
  build: {
    outDir: directory('./dist/ask'),
    emptyOutDir: true,
    rollupOptions: {
      input: directory('./ask/oracle.ts'),
      output: { entryFileNames: 'oracle.js', chunkFileNames: 'oracle/[name]-[hash].js' },
    },
  },
}

export default defineConfig(({ mode }) => {
  if (mode === TEST_MODE) return { ...base, test: { coverage: COVERAGE } }
  if (mode === ASK_MODE) return oracle
  if (!(mode in PORTS)) throw new Error(`Unknown app "${mode}": build with --mode site, --mode stream or --mode ask`)
  return {
    ...base,
    plugins:
      mode === 'site'
        ? [...base.plugins, liveApi(), pressKitZip(), gamePages(), blogPages(), sitePages()]
        : base.plugins,
    root: directory(`./${mode}`),
    build: { outDir: directory(`./dist/${mode}`), emptyOutDir: true },
    server: { port: PORTS[mode], strictPort: true },
  }
})
