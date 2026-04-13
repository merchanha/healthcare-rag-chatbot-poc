type ComposerProps = {
  input: string
  onInputChange: (value: string) => void
  onSubmit: () => void
  busy: boolean
  recording: boolean
  onMicPress: () => void
  micDisabled: boolean
}

export function Composer({
  input,
  onInputChange,
  onSubmit,
  busy,
  recording,
  onMicPress,
  micDisabled,
}: ComposerProps) {
  return (
    <form
      className="composer"
      onSubmit={(e) => {
        e.preventDefault()
        onSubmit()
      }}
    >
      <div className="composer-row">
        <input
          type="text"
          value={input}
          onChange={(e) => onInputChange(e.target.value)}
          placeholder="Ask a question…"
          disabled={busy}
          autoComplete="off"
          aria-label="Message"
        />
        <button
          type="button"
          className={`mic ${recording ? 'recording' : ''}`}
          onClick={onMicPress}
          disabled={micDisabled}
          aria-pressed={recording}
          aria-label={
            recording
              ? 'Stop recording (or pause speaking to auto-send)'
              : 'Speak your question'
          }
          title={
            recording
              ? 'Tap to stop early, or pause ~1.7s to send'
              : 'Tap to speak — pause when finished'
          }
        >
          {recording ? '●' : '🎤'}
        </button>
        <button type="submit" disabled={busy || !input.trim()}>
          {busy && !recording ? '…' : 'Send'}
        </button>
      </div>
    </form>
  )
}
