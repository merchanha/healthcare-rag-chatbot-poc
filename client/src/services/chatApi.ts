import { parseSseDataLines } from '../lib/sse'
import type { SourceItem } from '../types/chat'

export type StreamChatHandlers = {
  onDelta: (text: string) => void
  onSources: (sources: SourceItem[]) => void
}

/**
 * POST /chat/stream — consumes SSE JSON events until the stream ends.
 * Pure fetch + parsing; no React. Easy to mock in tests.
 */
export async function streamChatAnswer(
  apiBase: string,
  message: string,
  handlers: StreamChatHandlers,
): Promise<void> {
  const res = await fetch(`${apiBase}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || res.statusText)
  }
  const reader = res.body?.getReader()
  if (!reader) throw new Error('No response body')

  const decoder = new TextDecoder()
  let carry = ''

  const flushBlock = (block: string) => {
    parseSseDataLines(block, (obj) => {
      if (obj.type === 'delta' && typeof obj.delta === 'string') {
        handlers.onDelta(obj.delta)
      }
      if (obj.type === 'sources' && Array.isArray(obj.sources)) {
        handlers.onSources(obj.sources as SourceItem[])
      }
    })
  }

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    carry += decoder.decode(value, { stream: true })
    const parts = carry.split('\n')
    carry = parts.pop() ?? ''
    for (const block of parts) {
      flushBlock(block)
    }
  }
  if (carry.trim()) {
    flushBlock(carry)
  }
}
