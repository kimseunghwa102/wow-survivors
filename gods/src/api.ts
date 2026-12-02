// Same save server & wallet identity as WOW Nightswarm: level, armory and gold are shared.
import { signedFetch } from '~system/SignedFetch'
import { API_URL, Tower } from './defs'

export type Kit = { armory: number; tool: number; rate: number; level: number; bag: number; cap: number; rank: number; rankBonus: number }
export type Me = { total: number; trips: number; eaten: number; rank: number }
export type BabelState = {
  tower: Tower; era: number; eraMult: number; judgment: number; top: { n: string; b: number }[]; builders: number; perHour: number; etaMin: number
  mine: { era: number; tier: number }; lastEra: { era: number; top: string | null } | null; now: number
}
export type Enter = BabelState & { guest: boolean; kit: Kit; me: Me; bank: number }
export type Deposit = BabelState & { accepted: number; built: number; hands: number; handsMult: number; gold: number; tierUp: boolean; floorUp: boolean; bonus: number; smite: boolean; me: Me; kit: Kit; bank: number }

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
export const buyTool = (tier: number) => call('POST', '/api/babel/tool/buy', { tier }) as Promise<{ ok: boolean; error?: string; kit: Kit; bank: number }>
export const eaten = () => call('POST', '/api/babel/eaten', {})
export const myState = () => call('POST', '/api/babel/state', {}) as Promise<BabelState>
export const treasure = (name: string) => call('POST', '/api/babel/treasure', { name }) as Promise<{ ok: boolean; gold: number; left: number; bank: number }>
export async function publicState(): Promise<BabelState> {
  const res = await fetch(API_URL + '/api/babel')
  return (await res.json()) as BabelState
}
export async function pingServer() {
  try {
    await fetch(API_URL + '/api/health')
  } catch {}
}
