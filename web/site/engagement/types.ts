export type Surface = 'home_games' | 'home_sections'
export type Goal = 'click' | 'play'

export interface VisitVariants {
  variants: Record<string, string>
  shipped: Record<string, string>
}
