import { open, request, setSession } from './client'

/** Everything Right.co stores about the user, as a file. */
export const exportAccount = async () => (await open('/account/export', 'GET')).blob()

export async function deleteAccount(password: string) {
  await request<void>('/account/delete', 'POST', { password })
  setSession(null)
}
