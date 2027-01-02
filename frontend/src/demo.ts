import { useSyncExternalStore } from 'react'
import { getSession, openSession, subscribeToSession } from './api/client'
import type { Cofounders, Connection } from './api/cofounders'
import type { Profile } from './api/profile'

/** Only says that this tab has a demo. A refresh continues it, and a new tab starts another. */
const STARTED = 'rightco-demo'

export const isDemoPath = () => /^\/demo\/?$/.test(location.pathname)
export const hasStartedDemo = () => sessionStorage.getItem(STARTED) !== null
export const forgetDemo = () => sessionStorage.removeItem(STARTED)

/** A new temporary account, which every visitor gets without signing up. */
export async function startDemo() {
  // Set first, because the page changes as soon as the session arrives.
  sessionStorage.setItem(STARTED, 'yes')
  try {
    await openSession('demo')
  } catch (failure) {
    forgetDemo()
    throw failure
  }
}

export const useIsDemo = () =>
  useSyncExternalStore(subscribeToSession, () => getSession()?.user.is_demo ?? false)

export const STEPS = [
  { name: 'Interview', hint: 'Click “Use Maya’s answer”, then “Send”.' },
  { name: 'Profile', hint: 'Read what Maya really needs, then click “Confirm my profile”.' },
  { name: 'Matches', hint: 'Click “Search”, open one profile, then click “Connect”.' },
  { name: 'Questions', hint: 'Right.co asks the other person what is still unknown.' },
  { name: 'Both say yes', hint: 'Read the questions and the summary, then click “Yes, let’s talk”.' },
] as const

export interface Progress {
  /** The place in STEPS. */
  step: number
  /** Where the visitor can do this step. */
  href: string
  /** The finished task: both people said yes to the request the visitor sent. */
  done: Connection | undefined
}

export function findProgress(profile: Profile | null, people: Cofounders | null): Progress {
  const sent = people?.connections.filter((connection) => connection.sent_by_me) ?? []
  const done = sent.find(({ status }) => status === 'accepted')
  const open = sent.find(({ status }) => ['pending', 'interviewing', 'interviewed'].includes(status))
  if (done) return { step: 4, href: `#find/${done.person.id}`, done }
  if (open) {
    return { step: open.status === 'interviewed' ? 4 : 3, href: `#find/${open.person.id}`, done }
  }
  if (profile?.status !== 'completed') return { step: 0, href: '#chat', done }
  return profile.confirmed ? { step: 2, href: '#find', done } : { step: 1, href: '#profile', done }
}
