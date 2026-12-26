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

export interface Connection {
  id: string
  person: Person
  sent_by_me: boolean
  status: 'pending' | 'accepted' | 'declined' | 'closed'
  introduction: string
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

export const answerRequest = (id: string, answer: 'accept' | 'decline') =>
  request<void>(`/connections/${id}/${answer}`, 'POST')
