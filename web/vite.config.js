import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/postcss'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { liveApi } from './liveApi.js'
import { pressKitZip } from './pressKit.js'

const PORTS = { site: 8112, stream: 8113, ask: 8114 }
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

export default defineConfig(({ mode }) => {
  if (mode === TEST_MODE) return { ...base, test: { coverage: COVERAGE } }
  if (!(mode in PORTS)) throw new Error(`Unknown app "${mode}": build with --mode site, --mode stream or --mode ask`)
  return {
    ...base,
    plugins: mode === 'site' ? [...base.plugins, liveApi(), pressKitZip()] : base.plugins,
    root: directory(`./${mode}`),
    build: { outDir: directory(`./dist/${mode}`), emptyOutDir: true },
    server: { port: PORTS[mode], strictPort: true },
  }
})
