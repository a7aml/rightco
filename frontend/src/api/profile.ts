import { request } from './client'
import type { Status } from './conversations'

export type TopicName =
  | 'story'
  | 'skills_and_experience'
  | 'project_and_stage'
  | 'stated_need'
  | 'real_need'
  | 'long_term_goals'
  | 'time_commitment'
  | 'money_and_equity'
  | 'working_style'

export interface ProfileTopic {
  topic: TopicName
  understanding: 'none' | 'partial' | 'enough'
  summary: string
}

export interface Profile {
  status: Status
  confirmed: boolean
  topics: ProfileTopic[]
}

/** The eight topics the user sees, in order. The stated need appears only on the profile page. */
export const TOPIC_LABELS: [TopicName, string][] = [
  ['story', 'Your story'],
  ['skills_and_experience', 'Skills'],
  ['project_and_stage', 'Project'],
  ['real_need', 'Real need'],
  ['long_term_goals', 'Goals'],
  ['time_commitment', 'Commitment'],
  ['money_and_equity', 'Money'],
  ['working_style', 'Working style'],
]

export const labelOf = (name: TopicName) =>
  TOPIC_LABELS.find(([topic]) => topic === name)?.[1] ?? 'What you said you need'

export const findTopic = (profile: Profile, name: TopicName) =>
  profile.topics.find((topic) => topic.topic === name)

/** All nine texts, with the stated need. */
export const countFilled = (profile: Profile) =>
  profile.topics.filter((topic) => topic.summary).length

export const countUnderstood = (profile: Profile) =>
  TOPIC_LABELS.filter(([name]) => findTopic(profile, name)?.understanding === 'enough').length

/** The real need is Rightco AI's own conclusion, so it is not something the user can add. */
export function describeMissing(profile: Profile) {
  const missing = TOPIC_LABELS.filter(
    ([name]) => name !== 'real_need' && findTopic(profile, name)?.understanding !== 'enough',
  ).map(([, label]) => label.toLowerCase())
  if (missing.length === 0) return 'Your chat is almost done. Answer the last question first.'
  return `Rightco AI still has to learn more about: ${new Intl.ListFormat('en').format(missing)}.`
}

export const getProfile = (id: string) => request<Profile>(`/conversations/${id}/profile`)

/** The user's profile as other people read it. Money is only for a co-founder. */
export interface SharedProfile {
  summaries: Partial<Record<TopicName, string>>
  money_summary: string
}

export const getSharedProfile = () => request<SharedProfile | null>('/shared-profile')

export const saveSummary = (id: string, topic: TopicName, summary: string) =>
  request<void>(`/conversations/${id}/profile/${topic}`, 'PATCH', { summary })

export const undoChange = (id: string, changeId: number) =>
  request<void>(`/conversations/${id}/profile/changes/${changeId}/undo`, 'POST')

export const confirmProfile = (id: string) => request<void>(`/conversations/${id}/profile/confirm`, 'POST')
