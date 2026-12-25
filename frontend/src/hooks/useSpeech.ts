import { useCallback, useEffect, useRef, useState } from 'react'

// The reply arrives in small pieces, so wait for a pause instead of reading each one.
const PAUSE_MS = 500

/** Reads a growing reply aloud with the browser's own voice. Text shown at the start is skipped. */
export function useSpeech(text: string) {
  const [speaking, setSpeaking] = useState(false)
  const spoken = useRef(text)
  // Chrome can drop the end event of an utterance that nothing refers to.
  const current = useRef<SpeechSynthesisUtterance | null>(null)

  useEffect(() => {
    if (!text.startsWith(spoken.current)) spoken.current = ''
    const rest = text.slice(spoken.current.length)
    if (!rest.trim() || !('speechSynthesis' in window)) return
    const timer = setTimeout(() => {
      spoken.current = text
      const utterance = createUtterance(rest)
      const end = () => {
        if (current.current === utterance) setSpeaking(false)
      }
      utterance.onend = end
      utterance.onerror = end
      current.current = utterance
      setSpeaking(true)
      speechSynthesis.speak(utterance)
    }, PAUSE_MS)
    return () => clearTimeout(timer)
  }, [text])

  const stop = useCallback(() => {
    current.current = null
    setSpeaking(false)
    if ('speechSynthesis' in window) speechSynthesis.cancel()
  }, [])

  useEffect(() => stop, [stop])

  return { speaking, stop }
}

function createUtterance(text: string) {
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = 'en-US'
  // Some browser voices send the text to a server, so prefer one on this computer.
  const voices = speechSynthesis.getVoices().filter((voice) => voice.localService)
  utterance.voice = voices.find((voice) => voice.lang.startsWith('en')) ?? null
  return utterance
}
