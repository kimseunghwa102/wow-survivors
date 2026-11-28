// Same save server & wallet identity as WOW Nightswarm: level, armory and gold are shared.
import { signedFetch } from '~system/SignedFetch'
import { API_URL, Tower } from './defs'

export type Kit = { armory: number; rate: number; level: number; bag: number; cap: number }
export type Me = { total: number; trips: number; eaten: number }
export type BabelState = { tower: Tower; top: { n: string; b: number }[]; builders: number; perDay: number; etaDays: number; now: number }
export type Enter = BabelState & { guest: boolean; kit: Kit; me: Me; bank: number }
export type Deposit = BabelState & { accepted: number; gold: number; tierUp: boolean; floorUp?: boolean; me: Me; bank: number }

async function call(method: 'GET' | 'POST', path: string, body?: unknown): Promise<any> {
  const res = await signedFetch({
    url: API_URL + path,
    init: { method, headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined }
  })
  let json: any = {}
  try {
    json = JSON.parse(res.body || '{}')
  } catch {}
  if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`)
  return json
}

export const enter = (name: string) => call('POST', '/api/babel/enter', { name }) as Promise<Enter>
export const deposit = (amount: number, name: string) => call('POST', '/api/babel/deposit', { amount: Math.floor(amount), name }) as Promise<Deposit>
export const eaten = () => call('POST', '/api/babel/eaten', {})
export async function publicState(): Promise<BabelState> {
  const res = await fetch(API_URL + '/api/babel')
  return (await res.json()) as BabelState
}
export async function pingServer() {
  try {
    await fetch(API_URL + '/api/health')
  } catch {}
}
