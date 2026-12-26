import { request } from './client'
import type { TopicName } from './profile'

export interface Person {
  id: string
  name: string
  is_mock: boolean
}

export interface Suggestion {
  person: Person
  reason: string
  concern: string
  introduction: string
}

/** What both people read after the interview. */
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
  introduction: string
  /** What they are building, or null while they are changing their profile. */
  project: string | null
  /** Only set for the person who is interviewed. */
  interview_id: string | null
  result: InterviewSummary | null
}

export interface Cofounders {
  suggestions: Suggestion[]
  connections: Connection[]
}

export interface Overview {
  person: Person
  summaries: Partial<Record<TopicName, string>>
}

export const getCofounders = () => request<Cofounders>('/cofounders')

export const searchCofounders = () => request<Cofounders>('/cofounders/search', 'POST')

export const getOverview = (personId: string) => request<Overview>(`/cofounders/${personId}`)

export const connect = (personId: string) =>
  request<void>('/connections', 'POST', { person_id: personId })

/** The receiver accepts or declines, and after the interview the sender confirms or rejects. */
export type RequestAction = 'accept' | 'decline' | 'confirm' | 'reject'

export const actOnRequest = (id: string, action: RequestAction) =>
  request<void>(`/connections/${id}/${action}`, 'POST')
