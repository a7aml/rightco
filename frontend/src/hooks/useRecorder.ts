import { useCallback, useEffect, useRef, useState } from 'react'

const MAX_MS = 120_000
// Clear enough for speech, and keeps two minutes far below the backend's size limit.
const BITS_PER_SECOND = 32_000
const TYPES = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus']

const NO_MICROPHONE = 'We could not use your microphone. Allow it in your browser, then try again.'

const release = (stream: MediaStream) => stream.getTracks().forEach((track) => track.stop())

/** Records one answer at a time, and turns the microphone off as soon as it ends. */
export function useRecorder(onRecorded: (audio: Blob) => void) {
  const [stream, setStream] = useState<MediaStream | null>(null)
  const [error, setError] = useState<string | null>(null)
  const recorder = useRef<MediaRecorder | null>(null)
  const attempt = useRef(0)
  const latestOnRecorded = useRef(onRecorded)

  useEffect(() => {
    latestOnRecorded.current = onRecorded
  })

  const start = useCallback(async () => {
    const current = ++attempt.current
    setError(null)
    try {
      const opened = await navigator.mediaDevices.getUserMedia({ audio: true })
      // The user may have closed the screen while the browser asked for permission.
      if (current !== attempt.current) return release(opened)
      try {
        recorder.current = record(opened, (audio) => {
          release(opened)
          if (current !== attempt.current) return
          setStream(null)
          latestOnRecorded.current(audio)
        })
      } catch (failure) {
        release(opened)
        throw failure
      }
      setStream(opened)
    } catch {
      if (current === attempt.current) setError(NO_MICROPHONE)
    }
  }, [])

  const finish = useCallback(() => {
    if (recorder.current?.state === 'recording') recorder.current.stop()
  }, [])

  /** Stop without using what was recorded. */
  const cancel = useCallback(() => {
    attempt.current++
    finish()
    setStream(null)
  }, [finish])

  return { stream, error, start, finish, cancel }
}

function record(stream: MediaStream, onDone: (audio: Blob) => void): MediaRecorder {
  const mimeType = TYPES.find((type) => MediaRecorder.isTypeSupported(type))
  const recorder = new MediaRecorder(stream, { mimeType, audioBitsPerSecond: BITS_PER_SECOND })
  const pieces: Blob[] = []
  const timer = setTimeout(() => recorder.stop(), MAX_MS)
  recorder.ondataavailable = ({ data }) => pieces.push(data)
  recorder.onstop = () => {
    clearTimeout(timer)
    onDone(new Blob(pieces, { type: recorder.mimeType }))
  }
  recorder.start()
  return recorder
}
