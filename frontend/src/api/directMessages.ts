import { request } from './client'
import type { Message } from './conversations'

interface DirectMessage {
  id: number
  is_mine: boolean
  content: string
}

export interface MessagePage {
  messages: Message[]
  has_more: boolean
}

/** The other co-founder takes the agent's side of the conversation. */
const toMessage = ({ id, is_mine, content }: DirectMessage): Message => ({
  id,
  role: is_mine ? 'user' : 'agent',
  content,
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

export const sendDirectMessage = async (connectionId: string, content: string) =>
  toMessage(await request<DirectMessage>(pathOf(connectionId), 'POST', { content }))
