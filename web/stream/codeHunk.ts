const KEYWORDS = new Set(
  'False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return self try while with yield'.split(
    ' ',
  ),
)
const TOKEN =
  /(#.*$)|("(?:[^"\\]|\\.)*"?|'(?:[^'\\]|\\.)*'?)|(\b\d[\d_]*(?:\.\d+)?(?:e[+-]?\d+)?\b)|([A-Za-z_]\w*)|(\s+|.)/g

type TokenKind = 'comment' | 'string' | 'number' | 'keyword' | 'name' | 'plain'

export const pythonTokens = (code: string) =>
  [...code.matchAll(TOKEN)].map(([text, comment, string, number, name]) => {
    if (comment) return { kind: 'comment' as TokenKind, text }
    if (string) return { kind: 'string' as TokenKind, text }
    if (number) return { kind: 'number' as TokenKind, text }
    if (name) return { kind: (KEYWORDS.has(name) ? 'keyword' : 'name') as TokenKind, text }
    return { kind: 'plain' as TokenKind, text }
  })

const MARKS: Record<string, 'added' | 'removed'> = { '+': 'added', '-': 'removed' }

export const hunkLine = (line: string) => ({
  change: MARKS[line[0]] ?? 'context',
  mark: line[0] in MARKS ? line[0] : ' ',
  tokens: pythonTokens(line.slice(1)),
})
