function isElevenLabsFreeTierTtsBlock(status: number, body: string): boolean {
  if (status === 402) return true
  return /paid_plan_required|library voices via the API|payment_required/i.test(body)
}

/** Browser speech when ElevenLabs TTS is unavailable (e.g. free plan + library voice). */
export function playBrowserTts(text: string): Promise<void> {
  const synth = typeof window !== 'undefined' ? window.speechSynthesis : undefined
  if (!synth) {
    return Promise.reject(new Error('This browser does not support speech synthesis'))
  }
  return new Promise((resolve, reject) => {
    synth.cancel()
    const u = new SpeechSynthesisUtterance(text)
    u.onend = () => resolve()
    u.onerror = () => reject(new Error('Speech synthesis failed'))
    synth.speak(u)
  })
}

/**
 * POST /voice/speak — play MP3 from ElevenLabs, or fall back to browser speech on 402-style errors.
 */
export async function playVoiceReply(
  apiBase: string,
  text: string,
): Promise<'elevenlabs' | 'browser'> {
  const res = await fetch(`${apiBase}/voice/speak`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
  if (res.ok) {
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    try {
      const audio = new Audio(url)
      await new Promise<void>((resolve, reject) => {
        audio.onended = () => resolve()
        audio.onerror = () => reject(new Error('Audio playback failed'))
        void audio.play().catch(reject)
      })
    } finally {
      URL.revokeObjectURL(url)
    }
    return 'elevenlabs'
  }
  const errBody = await res.text()
  if (isElevenLabsFreeTierTtsBlock(res.status, errBody)) {
    await playBrowserTts(text)
    return 'browser'
  }
  throw new Error(errBody || res.statusText)
}

/** POST /voice/transcribe — returns trimmed transcript text. */
export async function transcribeRecording(
  apiBase: string,
  blob: Blob,
  filename: string,
): Promise<string> {
  const fd = new FormData()
  fd.append('file', blob, filename)
  const res = await fetch(`${apiBase}/voice/transcribe`, {
    method: 'POST',
    body: fd,
  })
  if (!res.ok) {
    const t = await res.text()
    throw new Error(t || res.statusText)
  }
  const data = (await res.json()) as { text: string }
  return (data.text || '').trim()
}
