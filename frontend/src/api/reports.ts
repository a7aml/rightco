import { request } from './client'

export const CATEGORIES = {
  person: 'A person on Right.co',
  safety: 'My safety, or someone else’s',
  ai: 'Something Right.co AI said or did',
  privacy: 'My data and privacy',
  other: 'Something else',
}

export const STATUSES = { received: 'Received', in_review: 'In review', solved: 'Solved' }

export type Category = keyof typeof CATEGORIES
export type ReportStatus = keyof typeof STATUSES

export interface Report {
  id: number
  category: Category
  details: string
  /** Null when it is not about a person, or that account is gone. */
  person_name: string | null
  status: ReportStatus
  answer: string
  created_at: string
}

/** What the reviewer sees. */
export interface ReviewReport extends Report {
  reporter_name: string
  /** The end of the chat, if the reporter agreed to include it. */
  messages: { is_reporter: boolean; content: string; created_at: string }[]
}

export interface NewReport {
  category: Category
  details: string
  person_id: string | null
  include_messages: boolean
}

export const sendReport = (report: NewReport) => request<void>('/reports', 'POST', report)

export const getReports = () => request<Report[]>('/reports')

export const getReportsToReview = (solved: boolean, before?: number) =>
  request<{ reports: ReviewReport[]; has_more: boolean }>(
    `/admin/reports?solved=${solved}${before ? `&before=${before}` : ''}`,
  )

export const reviewReport = (id: number, status: ReportStatus, answer: string) =>
  request<void>(`/admin/reports/${id}`, 'PATCH', { status, answer })
