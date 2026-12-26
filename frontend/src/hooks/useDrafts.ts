import { useEffect, useState } from 'react'
import type { Draft } from '../components/Composer'

interface Entry {
  text: string
  /** The text it started from, so only real changes count as unsaved. */
  saved: string
}

/**
 * Text the user typed but did not send or save, by the field it belongs to. It is kept per user
 * for as long as the page is open, so changing page or logging in again never loses it.
 */
export function useDrafts(userId: string | undefined) {
  const [all, setAll] = useState<Record<string, Record<string, Entry>>>({})
  const own = (userId && all[userId]) || {}
  const isUnsaved = Object.values(own).some(({ text, saved }) => text.trim() !== saved)

  useEffect(() => {
    if (!isUnsaved) return
    // The browser asks before it closes the page and loses the text.
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    addEventListener('beforeunload', warn)
    return () => removeEventListener('beforeunload', warn)
  }, [isUnsaved])

  function change(field: string, update: (entry: Entry | undefined) => Entry | undefined) {
    if (!userId) return
    setAll((now) => {
      const { [field]: entry, ...others } = now[userId] ?? {}
      const next = update(entry)
      return { ...now, [userId]: next ? { ...others, [field]: next } : others }
    })
  }

  const write = (field: string, update: (text: string) => string) =>
    change(field, (entry) => ({ text: update(entry?.text ?? ''), saved: entry?.saved ?? '' }))

  return {
    /** Undefined when the field has no draft, as when a topic is not being edited. */
    read: (field: string): string | undefined => own[field]?.text,
    start: (field: string, saved: string) => change(field, () => ({ text: saved, saved })),
    write,
    /** For a message box, which always has a text. */
    message: (field: string): Draft => ({
      text: own[field]?.text ?? '',
      setText: (update) => write(field, update),
    }),
    remove: (field: string) => change(field, () => undefined),
  }
}

export type Drafts = ReturnType<typeof useDrafts>
