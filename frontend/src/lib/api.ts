import { auth } from './firebase.ts'

const API_URL = import.meta.env.VITE_API_URL

/**
 * Calls the backend as the signed-in user; the backend checks the Firebase ID token.
 *
 * @param path the endpoint, such as "/me"
 * @param init fetch options, such as { method: 'POST', body: JSON.stringify(data) }
 * @returns the JSON reply, as type T
 * @throws Error naming the method, path and status when the backend refuses
 */
export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = await auth.currentUser?.getIdToken()
  const headers = new Headers(init.headers)
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`${API_URL}${path}`, { ...init, headers })
  if (!response.ok) {
    throw new Error(`${init.method ?? 'GET'} ${path} failed: ${response.status}`)
  }
  return response.json()
}
