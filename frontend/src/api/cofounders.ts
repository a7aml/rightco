import { request } from './client'
import type { TopicName } from './profile'

export interface Person {
  id: string
  /** A letter such as "Person A". The real name never leaves the backend. */
  name: string
  is_mock: boolean
  /** Where a Sample person worked, and whether this is a first project. */
  experience: string | null
}

export interface Suggestion {
  person: Person
  reason: string
  /** The most important thing that is still unknown. */
  concern: string
  introduction: string
}

/** What one of the two people reads after the interview. */
export interface InterviewSummary {
  alignment: 'aligned' | 'partly' | 'not_aligned'
  summary: string
}

export interface Connection {
  id: string
  person: Person
  sent_by_me: boolean
  status:
    | 'pending'
    | 'interviewing'
    | 'interviewed'
    | 'accepted'
    | 'declined'
    | 'rejected'
    | 'closed'
    | 'ended'
  introduction: string
  /** Short phrases for both sides, or null for older connections. */
  user_brings: string | null
  person_brings: string | null
  /** From the last confirmed profile, or null when nothing is shared yet. */
  project: string | null
  /** The profile has changed since it was last confirmed. */
  is_updating: boolean
  /** Only set for the person who is interviewed. */
  interview_id: string | null
  result: InterviewSummary | null
  /** The chat opens when both people said yes. */
  i_said_yes: boolean
  /** A Sample person, for whom the app answers. */
  answers_itself: boolean
}

export interface Cofounders {
  suggestions: Suggestion[]
  connections: Connection[]
}

export interface Overview {
  person: Person
  is_updating: boolean
  summaries: Partial<Record<TopicName, string>>
}

export const getCofounders = () => request<Cofounders>('/cofounders')

export const searchCofounders = () => request<Cofounders>('/cofounders/search', 'POST')

export const getOverview = (personId: string) => request<Overview>(`/cofounders/${personId}`)

export const connect = (personId: string) =>
  request<void>('/connections', 'POST', { person_id: personId })

/**
 * The receiver accepts or declines. After the interview both confirm or reject, and both can end
 * it at any time.
 */
export type RequestAction = 'accept' | 'decline' | 'confirm' | 'reject' | 'end'

export const actOnRequest = (id: string, action: RequestAction) =>
  request<void>(`/connections/${id}/${action}`, 'POST')

/** One question from the agent and what the Sample person answered. */
export interface SampleTurn {
  question: string
  answer: string
}

export const getSampleInterview = (id: string) =>
  request<SampleTurn[]>(`/connections/${id}/sample-interview`)

/** Agrees, answers and says yes for a Sample person. */
export const answerForSample = (id: string) =>
  request<void>(`/connections/${id}/sample-answer`, 'POST')
