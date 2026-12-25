import { useRef } from 'react'
import { TOPIC_LABELS, countUnderstood } from '../api/profile'
import type { ProfileState } from '../hooks/useProfile'
import { UnderstandingPanel } from './UnderstandingPanel'

/** The side panel on phones, opened from a button. */
export function PanelDialog(props: ProfileState) {
  const dialog = useRef<HTMLDialogElement>(null)
  const { profile } = props
  const understood = profile ? countUnderstood(profile) : 0

  return (
    <>
      <button className="link" onClick={() => dialog.current?.showModal()}>
        What I understand ({understood} of {TOPIC_LABELS.length})
      </button>
      <dialog ref={dialog} className="on-pale" aria-label="What I understand about you">
        <button className="link" onClick={() => dialog.current?.close()}>
          Close
        </button>
        <UnderstandingPanel {...props} />
      </dialog>
    </>
  )
}
