// Same save server & wallet identity as WOW Nightswarm: the gold bank is shared.
import { signedFetch } from '~system/SignedFetch'
import { API_URL } from './defs'

export type Top = { n: string; stage: number; sword: number }
export type Me = { ok?: boolean; error?: string; guest?: boolean; bank: number; sword: number; best: number; floors: number; top: Top[]; gold?: number; stage?: number }

async function call(path: string, body: unknown): Promise<any> {
  const res = await signedFetch({ url: API_URL + path, init: { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } })
  let json: any = {}
  try {
    json = JSON.parse(res.body || '{}')
  } catch {}
  if (json.bank === undefined && !res.ok) throw new Error(json.error || `HTTP ${res.status}`)
  return json
}
export const enter = (name: string) => call('/api/bb/enter', { name }) as Promise<Me>
export const start = (name: string) => call('/api/bb/start', { name }) as Promise<Me>
export const reward = (name: string, r: { floors: number; buildings: number; stage: number }) => call('/api/bb/reward', { name, ...r }) as Promise<Me>
export const buy = (name: string, sword: number) => call('/api/bb/buy', { name, sword }) as Promise<Me>
export const ko = (name: string, winner: string) => call('/api/bb/ko', { name, winner }) as Promise<Me & { lost?: number }>
export const me = (name: string) => call('/api/bb/me', { name }) as Promise<Me>
export async function pingServer() {
  try {
    await fetch(API_URL + '/api/health')
  } catch {}
}
