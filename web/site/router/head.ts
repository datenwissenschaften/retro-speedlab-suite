const SITE_NAME = 'RetroSpeedLab'
const description = document.querySelector('meta[name="description"]') as HTMLMetaElement

export const SITE_DESCRIPTION = description.content

export const setHead = (title: string, text: string) => {
  document.title = `${title} | ${SITE_NAME}`
  description.content = text
}
