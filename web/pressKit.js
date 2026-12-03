import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { strToU8, zipSync } from 'fflate'
import { boilerplateSheet, factSheet, PRESS_KIT_PATH } from './site/press/press.ts'

const FOLDERS = {
  logos: 'branding/retrospeedlab24',
  banners: 'branding/brand-kit',
  github: 'branding/github',
}
const ART = {
  'art/press-header.jpg': 'site/public/images/brand-kit/press-kit-header.jpg',
  'art/social-card.jpg': 'site/public/images/social/og-image.jpg',
  'art/learning-machine.webp': 'site/public/images/backgrounds/learning-machine.webp',
}
const IMAGE = /\.(png|jpg|svg|webp)$/

const read = (path) => readFileSync(new URL(path, import.meta.url))

const folderFiles = (name, folder) =>
  existsSync(new URL(folder, import.meta.url))
    ? readdirSync(new URL(folder, import.meta.url))
        .filter((file) => IMAGE.test(file))
        .map((file) => [`${name}/${file}`, read(`${folder}/${file}`)])
    : []

export const pressKitFiles = () => ({
  'fact-sheet.md': strToU8(factSheet()),
  'boilerplate.md': strToU8(boilerplateSheet()),
  ...Object.fromEntries(Object.entries(ART).map(([name, path]) => [name, read(path)])),
  ...Object.fromEntries(Object.entries(FOLDERS).flatMap(([name, folder]) => folderFiles(name, folder))),
})

const pressKit = () => zipSync(pressKitFiles())

// one ZIP built from the repository's brand files, so the download never drifts from them
export const pressKitZip = () => ({
  name: 'press-kit',
  configureServer(server) {
    server.middlewares.use(PRESS_KIT_PATH, (request, response) => {
      response.setHeader('Content-Type', 'application/zip')
      response.end(pressKit())
    })
  },
  generateBundle() {
    this.emitFile({ type: 'asset', fileName: PRESS_KIT_PATH.slice(1), source: pressKit() })
  },
})
