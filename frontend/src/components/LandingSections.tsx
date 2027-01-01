import type { ReactNode } from 'react'
import { TOPIC_LABELS } from '../api/profile'
import type { TopicName } from '../api/profile'
import { MessageBubble } from './MessageList'

const TOPIC_DETAILS: Partial<Record<TopicName, string>> = {
  story: 'Who you are, and what led you here.',
  skills_and_experience: 'What you are truly good at, and where you need help.',
  project_and_stage: 'What you are building, for whom, and what exists today.',
  real_need: 'The person you need, judged from everything you said.',
  long_term_goals: 'What you want this to become, and what you want for yourself.',
  time_commitment: 'The time you have, and how long you can keep it up.',
  money_and_equity: 'Savings, salary, and how you would split the company.',
  working_style: 'How you decide, talk things through, and handle pressure.',
}

const CONTROLS = [
  { title: 'Stop any time', text: 'Your conversation is saved. Come back and continue later.' },
  { title: 'Change any line', text: 'If Right.co got something wrong, rewrite it in your own words.' },
  { title: 'You decide when it is right', text: 'Your profile is not final until you confirm it.' },
]

const STEPS = [
  {
    title: 'Talk',
    text: 'Answer one question at a time, in your own words. Right.co follows what you say, and tells you when something does not add up.',
    preview: (
      <>
        <MessageBubble role="agent">
          <p>How did you get twelve bakeries to try it?</p>
        </MessageBubble>
        <MessageBubble role="user">
          <p>I walked in and asked. I hated every minute.</p>
        </MessageBubble>
      </>
    ),
  },
  {
    title: 'See your real need',
    text: 'While you talk, you see what Right.co has understood. At the end, it shows who you actually need.',
    preview: (
      <dl className="preview-list">
        <dt>Skills</dt>
        <dd>
          You build apps on your own, start to finish.
        </dd>
        <dt>Real need</dt>
        <dd>
          <mark>Someone who can sell to bakeries, so you can keep building.</mark>
        </dd>
      </dl>
    ),
  },
  {
    title: 'Confirm your profile',
    text: 'Read it, correct it, and confirm it when it sounds like you.',
    preview: (
      <dl className="preview-list">
        <dt>Commitment</dt>
        <dd>You work on it full-time and can do so for a year.</dd>
        <dt>Money</dt>
        <dd>You have a year of savings and want an equal split.</dd>
      </dl>
    ),
  },
]

/** Explains what Right.co does, below the top of the main page. `action` is the main button. */
export function LandingSections({ action }: { action: ReactNode }) {
  return (
    <>
      <section className="band">
        <div className="split">
          <h2>What you ask for is often not what you need.</h2>
          <p>
            It is easy to search for a job title. Right.co asks about you and your work first, then
            tells you who is really missing.
          </p>
        </div>
        <dl className="contrast">
          <div>
            <dt>What a Sample founder asked for</dt>
            <dd>
              A technical <span className="nowrap">co-founder</span>
            </dd>
          </div>
          <div>
            <dt>What this founder really needs</dt>
            <dd>
              <mark>Someone who can sell</mark>
            </dd>
          </div>
        </dl>
      </section>

      <section className="band on-pale">
        <h2>How it works</h2>
        <ol className="steps">
          {STEPS.map(({ title, text, preview }) => (
            <li key={title} className="split">
              <div>
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
              <div>{preview}</div>
            </li>
          ))}
        </ol>
      </section>

      <section className="band split">
        <h2>Eight things it learns about you</h2>
        <dl className="topic-list">
          {TOPIC_LABELS.map(([name, label]) => (
            <div key={name}>
              <dt>{label}</dt>
              <dd>{TOPIC_DETAILS[name]}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="band controls">
        <h2>You stay in control</h2>
        <ul>
          {CONTROLS.map(({ title, text }) => (
            <li key={title}>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="band on-navy last-call">
        <h2>It starts with one question.</h2>
        {action}
        <a className="link" href="#privacy">
          How Right.co uses your data
        </a>
      </section>
    </>
  )
}
