// Same save server & wallet identity as WOW Nightswarm: only the gold bank is shared.
import { signedFetch } from '~system/SignedFetch'
import { API_URL } from './defs'

export type Kit = { armory: number; tool: number; rate: number; level: number; bag: number; cap: number; rank: number; rankBonus: number }
export type Miner = { total: number; trips: number; eaten: number; rank: number }
export type Home = { id: number; owner: string; level: number; hp: number; guard: number; guardKind: number; mine: boolean }
export type News = { at: number; kind: string; text: string }
export type MyHome = { plot: number; level: number; hp: number; raidDmg: number; guard: number; boots: number; raidIn: number; bank: number; news: News[] }
export type Village = { plots: Home[]; top: { n: string; level: number; plot: number }[]; feed: News[]; me: MyHome | null; now: number; total: number }
export type Full = Village & { ok?: boolean; error?: string; guest?: boolean; kit: Kit; miner: Miner; bank: number }

async function call(method: 'GET' | 'POST', path: string, body?: unknown, okOnly = true): Promise<any> {
  const res = await signedFetch({
    url: API_URL + path,
    init: { method, headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined }
  })
  let json: any = {}
  try {
    json = JSON.parse(res.body || '{}')
  } catch {}
  if (okOnly && !res.ok) throw new Error(json.error || `HTTP ${res.status}`)
  if (!json.ok && json.error && !json.kit) throw new Error(json.error)
  return json
}

export const enter = (name: string) => call('POST', '/api/cliff/enter', { name }) as Promise<Full>
export const myState = () => call('POST', '/api/cliff/state', {}) as Promise<Village>
/** actions answer with the full state even when refused (ok:false + error) */
const act = (path: string, body: any) => call('POST', path, body, false) as Promise<Full & Record<string, any>>
export const claim = (plot: number, name: string) => act('/api/cliff/claim', { plot, name })
export const upgrade = (name: string) => act('/api/cliff/upgrade', { name })
export const repair = (name: string) => act('/api/cliff/repair', { name })
export const buyGuard = (kind: number, name: string) => act('/api/cliff/guard', { kind, name })
export const buyBoots = (tier: number, name: string) => act('/api/cliff/boots', { tier, name })
export const buyTool = (tier: number, name: string) => act('/api/cliff/tool', { tier, name })
export const visit = (name: string) => act('/api/cliff/visit', { name })
export const deposit = (amount: number, camp: boolean, name: string) => act('/api/cliff/deposit', { amount: Math.floor(amount), camp, name })
export const raid = (plot: number, name: string) => act('/api/cliff/raid', { plot, name })
export async function publicState(): Promise<Village> {
  const res = await fetch(API_URL + '/api/cliff')
  return (await res.json()) as Village
}
export async function pingServer() {
  try {
    await fetch(API_URL + '/api/health')
  } catch {}
}
