const LINK = /\[([^\]]+)\]\([^)]+\)/g
const EMPHASIS = /\*\*|__|`/g
const HEADING = /^#{1,6}\s+/gm

// The analyst answers in Markdown; the Oracle's screen shows plain text and lists the cited pages as cards.
export function spoken(markdown: string): string {
  return markdown.replace(LINK, '$1').replace(EMPHASIS, '').replace(HEADING, '')
}
