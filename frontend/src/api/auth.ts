import { openSession, request, setSession } from './client'

export interface Credentials {
  email: string
  password: string
}

export const signUp = (details: Credentials & { name: string; accepts_privacy: boolean }) =>
  openSession('signup', details)

export const logIn = (credentials: Credentials) => openSession('login', credentials)

export async function logOut() {
  await request<void>('/auth/logout', 'POST')
  setSession(null)
}

export async function logOutEverywhere() {
  await request<void>('/auth/logout-all', 'POST')
  setSession(null)
}
