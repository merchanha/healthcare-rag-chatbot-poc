/** RMS level 0–1 from analyser (time domain). */
export function getAnalyserRms(analyser: AnalyserNode): number {
  const data = new Uint8Array(analyser.fftSize)
  analyser.getByteTimeDomainData(data)
  let sum = 0
  for (let i = 0; i < data.length; i++) {
    const v = (data[i] - 128) / 128
    sum += v * v
  }
  return Math.sqrt(sum / data.length)
}

/** After loud speech, this much continuous quiet ends the turn. */
export const SILENCE_MS = 1700
/** Need this much “loud” audio before we treat pause‑silence as end‑of‑utterance. */
export const MIN_SPEECH_MS = 350
/** Don’t end a turn before this (avoids clipping very short words). */
export const MIN_RECORD_MS = 550
/** Level above this counts as speech (environment dependent). */
export const SPEECH_RMS = 0.04
/** Level below this counts as silence, after speech was detected. */
export const SILENCE_RMS = 0.028
export const MAX_RECORD_MS = 45_000
