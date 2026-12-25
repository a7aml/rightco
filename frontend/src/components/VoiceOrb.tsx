import { useEffect, useRef } from 'react'

export type VoicePhase = 'ready' | 'listening' | 'thinking' | 'speaking'

interface Props {
  phase: VoicePhase
  label: string
  /** The microphone, while it is on. */
  stream: MediaStream | null
  disabled: boolean
  onClick: () => void
}

export function VoiceOrb({ phase, label, stream, disabled, onClick }: Props) {
  const orb = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!stream) return
    return followVolume(stream, (level) => orb.current?.style.setProperty('--level', `${level}`))
  }, [stream])

  return (
    <button
      ref={orb}
      type="button"
      className={`orb ${phase}`}
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
    />
  )
}

/** Reports how loud the microphone is, from 0 to 1, on every frame. */
function followVolume(stream: MediaStream, onLevel: (level: number) => void) {
  const context = new AudioContext()
  const analyser = context.createAnalyser()
  const samples = new Uint8Array(analyser.fftSize)
  context.createMediaStreamSource(stream).connect(analyser)
  let level = 0
  let frame = requestAnimationFrame(function update() {
    analyser.getByteTimeDomainData(samples)
    const loudest = Math.max(...samples.map((sample) => Math.abs(sample - 128))) / 128
    level += (loudest - level) * 0.2
    onLevel(level)
    frame = requestAnimationFrame(update)
  })
  return () => {
    cancelAnimationFrame(frame)
    void context.close()
    onLevel(0)
  }
}
