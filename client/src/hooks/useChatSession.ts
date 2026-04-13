import { useCallback, useRef, useState } from 'react'
import { VOICE_FALLBACK_NOTICE } from '../constants/voice'
import { getApiBase } from '../config/api'
import { streamChatAnswer } from '../services/chatApi'
import { playVoiceReply } from '../services/voiceApi'
import type { ChatMessage } from '../types/chat'

export type SendMessageOptions = {
  fromVoice?: boolean
}

export function useChatSession(apiBase: string = getApiBase()) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [speakingReply, setSpeakingReply] = useState(false)
  const [showTranscript, setShowTranscript] = useState(false)
  const [voiceFallbackNotice, setVoiceFallbackNotice] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const listRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = useCallback(() => {
    requestAnimationFrame(() => {
      listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
    })
  }, [])

  const sendMessage = useCallback(
    async (rawText: string, opts?: SendMessageOptions) => {
      const text = rawText.trim()
      if (!text) return
      // Voice: useVoiceRecorder calls setBusy(false) then send immediately; React has not
      // re-rendered yet, so `busy` is often still true here — do not block the chat stream.
      if (busy && !opts?.fromVoice) return
      setError(null)
      setVoiceFallbackNotice(null)
      setBusy(true)

      const userMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'user',
        content: text,
      }
      setMessages((m) => [...m, userMsg])
      setInput('')

      const assistantId = crypto.randomUUID()
      const viaVoice = Boolean(opts?.fromVoice)
      setMessages((m) => [
        ...m,
        { id: assistantId, role: 'assistant', content: '', sources: undefined, viaVoice },
      ])

      let accumulated = ''
      try {
        await streamChatAnswer(apiBase, text, {
          onDelta: (delta) => {
            accumulated += delta
            setMessages((m) =>
              m.map((msg) =>
                msg.id === assistantId ? { ...msg, content: msg.content + delta } : msg,
              ),
            )
            scrollToBottom()
          },
          onSources: (sources) => {
            setMessages((m) =>
              m.map((msg) => (msg.id === assistantId ? { ...msg, sources } : msg)),
            )
          },
        })

        if (opts?.fromVoice && accumulated.trim()) {
          try {
            setSpeakingReply(true)
            const mode = await playVoiceReply(apiBase, accumulated.trim())
            if (mode === 'browser') {
              setVoiceFallbackNotice(VOICE_FALLBACK_NOTICE)
            }
          } catch (e) {
            setError(
              e instanceof Error
                ? `Voice reply: ${e.message}`
                : 'Could not play voice reply (check ElevenLabs config).',
            )
          } finally {
            setSpeakingReply(false)
          }
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Request failed')
        setMessages((m) => m.filter((msg) => msg.id !== assistantId))
      } finally {
        setBusy(false)
      }
    },
    [apiBase, busy, scrollToBottom],
  )

  const sendVoiceMessage = useCallback(
    (text: string) => sendMessage(text, { fromVoice: true }),
    [sendMessage],
  )

  return {
    messages,
    input,
    setInput,
    busy,
    setBusy,
    speakingReply,
    showTranscript,
    setShowTranscript,
    voiceFallbackNotice,
    error,
    setError,
    listRef,
    sendMessage,
    sendVoiceMessage,
  }
}
