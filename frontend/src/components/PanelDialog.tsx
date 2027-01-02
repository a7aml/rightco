import { NotebookText } from 'lucide-react'
import { useState } from 'react'
import { TOPIC_LABELS, countUnderstood } from '../api/profile'
import { TABLET, useMedia } from '../hooks/useMedia'
import type { ProfileState } from '../hooks/useProfile'
import { Sheet } from './Sheet'
import { UnderstandingPanel } from './UnderstandingPanel'

/** The side panel on smaller screens, opened from a button. */
export function PanelDialog(props: ProfileState) {
  const isTablet = useMedia(TABLET)
  const [isOpen, setIsOpen] = useState(false)
  const understood = props.profile ? countUnderstood(props.profile) : 0
  const progress =
    props.profile?.status === 'completed'
      ? 'Enough to start'
      : `${understood} of ${TOPIC_LABELS.length}`

  return (
    <>
      <button className="tool" onClick={() => setIsOpen(true)}>
        <NotebookText />
        {isTablet ? `What I understand: ${progress}` : 'Notes'}
      </button>
      <Sheet
        label="What I understand about you"
        isOpen={isOpen}
        onClose={() => setIsOpen(false)}
      >
        <UnderstandingPanel {...props} />
      </Sheet>
    </>
  )
}
