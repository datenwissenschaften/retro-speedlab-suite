import type { InjectionKey } from 'vue'
import type { useVariant } from '@/engagement/useVariant'
import type { VariantOf } from '@/engagement/variants'

export type AnswerStyle = VariantOf<'answer_style'>
// The cabinet asks in the visit's answer style; the game cards under its answers count the test's plays.
export const ANSWER_STYLE: InjectionKey<ReturnType<typeof useVariant<'answer_style'>>> = Symbol('answer_style')
