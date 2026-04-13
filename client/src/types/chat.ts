export type ChatRole = 'user' | 'assistant'

export type SourceItem = {
  snippet: string
  metadata: Record<string, string>
}

export type ChatMessage = {
  id: string
  role: ChatRole
  content: string
  sources?: SourceItem[]
  /** Assistant reply to a voice turn — text can be hidden for speech-first UX. */
  viaVoice?: boolean
}
