import { X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'

interface Props {
  label: string
  isOpen: boolean
  onClose: () => void
  children: ReactNode
}

/** A panel over the page: from below on small screens, and at the side on wide ones. */
export function Sheet({ label, isOpen, onClose, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const element = dialog.current!
    if (isOpen && !element.open) element.showModal()
    if (!isOpen && element.open) element.close()
  }, [isOpen])

  return (
    // A click beside the sheet closes it. The keyboard has Escape and the button.
    <dialog
      ref={dialog}
      className="sheet on-pale"
      aria-label={label}
      onClose={onClose}
      onClick={(event) => event.target === dialog.current && onClose()}
    >
      <div className="sheet-body">
        <button className="icon-button" aria-label="Close" onClick={onClose}>
          <X />
        </button>
        {children}
      </div>
    </dialog>
  )
}
