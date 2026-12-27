import { useState } from 'react'
import { TOPIC_LABELS, getSharedProfile, labelOf } from '../api/profile'
import type { SharedProfile, TopicName } from '../api/profile'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'
import { Sheet } from './Sheet'
import { ThinkingLine } from './ThinkingLine'

const TOPICS: TopicName[] = ['stated_need', ...TOPIC_LABELS.map(([name]) => name)]

/** Shows the user the copy of the profile that other people read. */
export function SharedPreview() {
  const [isOpen, setIsOpen] = useState(false)
  const [shared, setShared] = useState<SharedProfile | null>(null)
  const [error, setError] = useState<string | null>(null)

  function load() {
    setError(null)
    getSharedProfile().then(setShared, (failure: unknown) => setError(messageOf(failure)))
  }

  function open() {
    setIsOpen(true)
    load()
  }

  return (
    <>
      <button className="link" onClick={open}>
        See what others see
      </button>
      <Sheet label="What others see" isOpen={isOpen} onClose={() => setIsOpen(false)}>
        <h2>What others see</h2>
        {!shared && !error && <ThinkingLine label="Loading what others see" />}
        {error && <ErrorNotice message={error} onRetry={load} />}
        {shared && (
          <ul className="topics">
            {TOPICS.filter((name) => shared.summaries[name]).map((name) => (
              <li key={name}>
                <h3>{name === 'real_need' ? 'What you really need' : labelOf(name)}</h3>
                <p>{shared.summaries[name]}</p>
              </li>
            ))}
            {shared.money_summary && (
              <li>
                <h3>Money</h3>
                <span className="status">only your co-founder</span>
                <p>{shared.money_summary}</p>
              </li>
            )}
          </ul>
        )}
      </Sheet>
    </>
  )
}
