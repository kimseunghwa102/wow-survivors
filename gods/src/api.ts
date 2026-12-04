// Same save server & wallet identity as WOW Nightswarm: the gold bank is shared.
import { signedFetch } from '~system/SignedFetch'
import { API_URL, Ups, Stat } from './defs'

export type Top = { n: string; wave: number; kills: number }
export type Me = { ok?: boolean; error?: string; guest?: boolean; bank: number; ups: Ups; best: number; kills: number; top: Top[]; gold?: number; level?: number }

async function call(path: string, body: unknown): Promise<any> {
  const res = await signedFetch({ url: API_URL + path, init: { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } })
  let json: any = {}
  try {
    json = JSON.parse(res.body || '{}')
  } catch {}
  if (!json.ups && !res.ok) throw new Error(json.error || `HTTP ${res.status}`)
  return json
}
export const enter = (name: string) => call('/api/sky/enter', { name }) as Promise<Me>
export const takeoff = (name: string) => call('/api/sky/takeoff', { name }) as Promise<Me>
export const reward = (name: string, r: { kills: number; boss: number; waves: number; wave: number; wingman: boolean }) => call('/api/sky/reward', { name, ...r }) as Promise<Me>
export const upgrade = (name: string, stat: Stat) => call('/api/sky/upgrade', { name, stat }) as Promise<Me>
export async function pingServer() {
  try {
    await fetch(API_URL + '/api/health')
  } catch {}
}
