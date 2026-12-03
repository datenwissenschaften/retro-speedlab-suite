import type { Learned } from './types'
import type { Sprite } from '@shared/types'

export interface Creature {
  name: string
  text: string
  detail: string | null
  image: string | null
}

export const spriteImage = (sprite: Sprite): string => `data:image/png;base64,${sprite.png}`

const creature = (
  sprites: Sprite[],
  name: string,
  text: string,
  signature: string | null,
  detail: string | null,
): Creature => {
  const sprite = sprites.find((candidate) => candidate.signature === signature)
  return { name, text, detail, image: sprite ? spriteImage(sprite) : null }
}

export const creatures = ({ knowledge, sprites }: Learned) => ({
  player:
    knowledge.player && creature(sprites, knowledge.player.name, knowledge.player.text, knowledge.player.sprite, null),
  enemies: knowledge.enemies.map((enemy) =>
    creature(
      sprites,
      enemy.name,
      enemy.text,
      enemy.sprite,
      enemy.levels.length ? enemy.levels.map(levelLabel).join(' · ') : null,
    ),
  ),
  powerups: knowledge.powerups.map((powerup) =>
    creature(sprites, powerup.name, powerup.text, powerup.sprite, powerup.effect),
  ),
})

export const noteCount = ({ knowledge }: Learned): number =>
  (knowledge.player === null ? 0 : 1) +
  [knowledge.mechanics, knowledge.enemies, knowledge.powerups, knowledge.levels, knowledge.ram].reduce(
    (count, items) => count + items.length,
    0,
  )

export const levelLabel = (level: string | number): string => (typeof level === 'number' ? `Level ${level + 1}` : level)

export const addressLabel = (address: string | number): string =>
  typeof address === 'number' ? `$${address.toString(16).toUpperCase().padStart(4, '0')}` : address
