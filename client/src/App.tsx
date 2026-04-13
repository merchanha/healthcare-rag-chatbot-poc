import './App.css'
import { Composer, MessageList } from './components'
import { getApiBase } from './config/api'
import { deriveVoicePhase, type VoicePhase } from './lib/voicePhase'
import { useChatSession, useVoiceRecorder } from './hooks'

function voicePhaseLabel(phase: VoicePhase): string {
  switch (phase) {
    case 'idle':
      return 'Tap the microphone to speak.'
    case 'listening':
      return 'Listening…'
    case 'thinking':
      return 'Working on your answer…'
    case 'speaking':
      return 'Playing the assistant reply…'
  }
}

export default function App() {
  const apiBase = getApiBase()

  const {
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
  } = useChatSession(apiBase)

  const { recording, startVoiceTurn, stopVoiceTurn, micDisabled } = useVoiceRecorder({
    apiBase,
    busy,
    speakingReply,
    onTranscribed: sendVoiceMessage,
    setBusy,
    setError,
  })

  const onMicPress = () => {
    if (recording) stopVoiceTurn()
    else void startVoiceTurn()
  }

  const voicePhase = deriveVoicePhase({ recording, speakingReply, busy })

  return (
    <div className="app">
      <header className="header">
        <h1>Healthcare RAG demo</h1>
        <p className="sub">
          Speech-first: tap the mic, speak, then <strong>pause</strong> — your question sends and
          the assistant <strong>replies by voice</strong>. Synthetic data only.
        </p>
        <div className="header-tools">
          <label className="transcript-toggle">
            <input
              type="checkbox"
              checked={showTranscript}
              onChange={(e) => setShowTranscript(e.target.checked)}
            />
            Show transcript
          </label>
        </div>
      </header>

      <div className="voice-phase" role="status" aria-live="polite">
        {voicePhaseLabel(voicePhase)}
      </div>

      <MessageList
        messages={messages}
        listRef={listRef}
        showTranscript={showTranscript}
        speakingReply={speakingReply}
      />

      {error && <div className="error">{error}</div>}
      {voiceFallbackNotice && <div className="voice-notice">{voiceFallbackNotice}</div>}

      <Composer
        input={input}
        onInputChange={setInput}
        onSubmit={() => void sendMessage(input)}
        busy={busy}
        recording={recording}
        onMicPress={onMicPress}
        micDisabled={micDisabled}
      />
    </div>
  )
}
