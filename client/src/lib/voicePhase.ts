export type VoicePhase = 'idle' | 'listening' | 'thinking' | 'speaking'

export function deriveVoicePhase(opts: {
  recording: boolean
  speakingReply: boolean
  busy: boolean
}): VoicePhase {
  if (opts.recording) return 'listening'
  if (opts.speakingReply) return 'speaking'
  if (opts.busy) return 'thinking'
  return 'idle'
}
