import type { RefObject } from 'react'
import type { ChatMessage } from '../types/chat'

type MessageListProps = {
  messages: ChatMessage[]
  listRef: RefObject<HTMLDivElement | null>
  showTranscript: boolean
  speakingReply: boolean
}

export function MessageList({
  messages,
  listRef,
  showTranscript,
  speakingReply,
}: MessageListProps) {
  return (
    <div
      className="messages"
      ref={listRef}
      role="log"
      aria-live="polite"
      aria-relevant="additions"
    >
      {messages.length === 0 && (
        <p className="empty">
          Use the mic to ask about dummy patients, e.g. &quot;What food allergy does John Doe
          have?&quot; Or type below if you prefer.
        </p>
      )}
      {messages.map((m) => {
        const hideAssistantText =
          m.role === 'assistant' && m.viaVoice && !showTranscript
        return (
          <article key={m.id} className={`bubble ${m.role}`}>
            <div className="role">{m.role === 'user' ? 'You' : 'Assistant'}</div>
            {hideAssistantText ? (
              <>
                <div className="content voice-placeholder" aria-hidden="true">
                  {!m.content.trim()
                    ? 'Generating reply…'
                    : speakingReply
                      ? 'Playing spoken reply…'
                      : 'Answer ready — listen.'}
                </div>
                {m.content.trim() ? (
                  <span className="sr-only">{m.content}</span>
                ) : null}
              </>
            ) : (
              <div className="content">{m.content}</div>
            )}
            {m.sources && m.sources.length > 0 && (showTranscript || !m.viaVoice) && (
              <details className="sources">
                <summary>Sources ({m.sources.length})</summary>
                <ul>
                  {m.sources.map((s, i) => (
                    <li key={i}>
                      <pre>{s.snippet}</pre>
                      <small>{JSON.stringify(s.metadata)}</small>
                    </li>
                  ))}
                </ul>
              </details>
            )}
          </article>
        )
      })}
    </div>
  )
}
