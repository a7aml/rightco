import { request } from './client'
import type { Person } from './cofounders'
import type { Message } from './conversations'

interface DirectMessage {
  id: number
  is_mine: boolean
  content: string
  created_at: string
}

/** One row in the list of chats. */
export interface DirectChatSummary {
  connection_id: string
  person: Person
  last_message: DirectMessage | null
  unread: number
}

export interface MessagePage {
  messages: Message[]
  has_more: boolean
}

/** The other co-founder takes the agent's side of the conversation. */
const toMessage = ({ id, is_mine, content, created_at }: DirectMessage): Message => ({
  id,
  role: is_mine ? 'user' : 'agent',
  content,
  created_at,
})

const pathOf = (connectionId: string) => `/connections/${connectionId}/messages`

export async function getDirectMessages(
  connectionId: string,
  before?: number,
): Promise<MessagePage> {
  const page = await request<{ messages: DirectMessage[]; has_more: boolean }>(
    `${pathOf(connectionId)}${before ? `?before=${before}` : ''}`,
  )
  return { ...page, messages: page.messages.map(toMessage) }
}

export const getDirectChats = () => request<DirectChatSummary[]>('/chats')

export const markRead = (connectionId: string, messageId: number) =>
  request<void>(`${pathOf(connectionId)}/read`, 'POST', { message_id: messageId })

export const sendDirectMessage = async (connectionId: string, content: string) =>
  toMessage(await request<DirectMessage>(pathOf(connectionId), 'POST', { content }))
