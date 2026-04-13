import { useCallback, useEffect, useRef, useState } from 'react'
import {
  getAnalyserRms,
  MAX_RECORD_MS,
  MIN_RECORD_MS,
  MIN_SPEECH_MS,
  SILENCE_MS,
  SILENCE_RMS,
  SPEECH_RMS,
} from '../voiceLevels'
import { transcribeRecording } from '../services/voiceApi'

type VadState = {
  hasHeardSpeech: boolean
  loudSegmentStart: number | null
  silenceStartedAt: number | null
}

export type UseVoiceRecorderParams = {
  apiBase: string
  busy: boolean
  speakingReply: boolean
  /** Called with transcript after STT; typically forwards to chat with `fromVoice`. */
  onTranscribed: (text: string) => Promise<void>
  setBusy: (v: boolean) => void
  setError: (msg: string | null) => void
}

/**
 * Mic capture + VAD end-of-utterance, then POST /voice/transcribe.
 * Ref keeps latest `onTranscribed` for MediaRecorder `onstop` without stale closures.
 */
export function useVoiceRecorder({
  apiBase,
  busy,
  speakingReply,
  onTranscribed,
  setBusy,
  setError,
}: UseVoiceRecorderParams) {
  const [recording, setRecording] = useState(false)

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const streamRef = useRef<MediaStream | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const rafRef = useRef<number | null>(null)
  const recordStartedAtRef = useRef(0)
  const vadRef = useRef<VadState>({
    hasHeardSpeech: false,
    loudSegmentStart: null,
    silenceStartedAt: null,
  })
  const onTranscribedRef = useRef(onTranscribed)
  useEffect(() => {
    onTranscribedRef.current = onTranscribed
  }, [onTranscribed])

  const cleanupAudioGraph = useCallback(() => {
    if (rafRef.current != null) {
      cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
    const ctx = audioContextRef.current
    if (ctx && ctx.state !== 'closed') {
      void ctx.close()
    }
    audioContextRef.current = null
    analyserRef.current = null
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
  }, [])

  const startVoiceTurn = useCallback(async () => {
    if (busy && !recording) return
    if (speakingReply) return
    setError(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream

      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : MediaRecorder.isTypeSupported('audio/webm')
          ? 'audio/webm'
          : 'audio/mp4'

      const audioContext = new AudioContext()
      audioContextRef.current = audioContext
      if (audioContext.state === 'suspended') {
        await audioContext.resume()
      }
      const source = audioContext.createMediaStreamSource(stream)
      const analyser = audioContext.createAnalyser()
      analyser.fftSize = 2048
      analyser.smoothingTimeConstant = 0.85
      source.connect(analyser)
      analyserRef.current = analyser

      const mr = new MediaRecorder(stream, { mimeType })
      chunksRef.current = []
      mr.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data)
      }
      mr.onstop = () => {
        cleanupAudioGraph()
        setRecording(false)
        void (async () => {
          const blob = new Blob(chunksRef.current, { type: mimeType })
          if (blob.size === 0) {
            setError('No audio captured.')
            return
          }
          setBusy(true)
          const filename = mimeType.includes('webm') ? 'recording.webm' : 'recording.mp4'
          try {
            const q = await transcribeRecording(apiBase, blob, filename)
            if (!q) {
              setBusy(false)
              setError('No speech detected. Try again.')
              return
            }
            setBusy(false)
            await onTranscribedRef.current(q)
          } catch (e) {
            setError(e instanceof Error ? e.message : 'Transcription failed')
            setBusy(false)
          }
        })()
      }

      mediaRecorderRef.current = mr
      vadRef.current = {
        hasHeardSpeech: false,
        loudSegmentStart: null,
        silenceStartedAt: null,
      }
      recordStartedAtRef.current = performance.now()
      mr.start()
      setRecording(true)

      const vadStep = () => {
        const analyserNode = analyserRef.current
        const rec = mediaRecorderRef.current
        if (!analyserNode || !rec || rec.state !== 'recording') return

        const now = performance.now()
        const elapsed = now - recordStartedAtRef.current
        const vad = vadRef.current
        const rms = getAnalyserRms(analyserNode)

        if (elapsed >= MAX_RECORD_MS) {
          rec.stop()
          return
        }

        if (!vad.hasHeardSpeech) {
          if (rms >= SPEECH_RMS) {
            if (vad.loudSegmentStart === null) vad.loudSegmentStart = now
            else if (now - vad.loudSegmentStart >= MIN_SPEECH_MS) vad.hasHeardSpeech = true
          } else {
            vad.loudSegmentStart = null
          }
        } else if (elapsed >= MIN_RECORD_MS) {
          if (rms < SILENCE_RMS) {
            if (vad.silenceStartedAt === null) vad.silenceStartedAt = now
            else if (now - vad.silenceStartedAt >= SILENCE_MS) {
              rec.stop()
              return
            }
          } else {
            vad.silenceStartedAt = null
          }
        }

        rafRef.current = requestAnimationFrame(vadStep)
      }
      rafRef.current = requestAnimationFrame(vadStep)
    } catch {
      setError('Microphone permission denied or unavailable.')
    }
  }, [apiBase, busy, cleanupAudioGraph, recording, setBusy, setError, speakingReply])

  const stopVoiceTurn = useCallback(() => {
    mediaRecorderRef.current?.stop()
  }, [])

  const micDisabled = (busy && !recording) || speakingReply

  return {
    recording,
    startVoiceTurn,
    stopVoiceTurn,
    micDisabled,
  }
}
