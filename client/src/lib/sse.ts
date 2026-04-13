/** Parse SSE `data: {...}` lines from a chunk (one or more lines). */
export function parseSseDataLines(
  chunk: string,
  onData: (obj: Record<string, unknown>) => void,
): void {
  const lines = chunk.split('\n')
  for (const line of lines) {
    const trimmed = line.trim()
    if (!trimmed.startsWith('data:')) continue
    const jsonStr = trimmed.slice(5).trim()
    if (!jsonStr) continue
    try {
      onData(JSON.parse(jsonStr) as Record<string, unknown>)
    } catch {
      /* ignore malformed chunks */
    }
  }
}
