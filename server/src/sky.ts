// WOW SKY ACES (-29,130): fly, shoot down AI fighters wave after wave, upgrade the plane. Gold is the WOW Nightswarm
// gold bank (shared). The server checks every claim against the time flown: kills, waves and gold are capped.
import type { Express, Request, Response } from 'express'
import type { Sql } from './db'

/** Must match gods/src/defs.ts SKY */
export const SKY = {
  stats: ['engine', 'guns', 'missile', 'armor', 'lock'] as const,
  maxLevel: 20,
  costBase: 200,
  costGrowth: 1.45,
  /** gold per kill: base + per wave */
  droneGold: [10, 2] as [number, number],
  bossGold: [200, 20] as [number, number],
  waveGold: 15,
  /** at most one kill per this many seconds of flight, one wave per this many seconds */
  minKillSec: 1.2,
  minWaveSec: 12,
  /** flying next to another pilot */
  wingmanMult: 1.25
}
export type Stat = (typeof SKY.stats)[number]
export const upCost = (lv: number) => Math.round(SKY.costBase * Math.pow(SKY.costGrowth, lv))

export const SKY_SCHEMA = `
ALTER TABLE players ADD COLUMN IF NOT EXISTS sky_up TEXT NOT NULL DEFAULT '';
ALTER TABLE players ADD COLUMN IF NOT EXISTS sky_best INTEGER NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS sky_kills INTEGER NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS sky_since TIMESTAMPTZ
`

const n = (v: any) => (Number.isFinite(Number(v)) ? Number(v) : 0)
const ms = (d: any) => (d ? new Date(d).getTime() : 0)
export function upsOf(raw: any): Record<Stat, number> {
  let o: any = {}
  try {
    o = raw ? JSON.parse(String(raw)) : {}
  } catch {}
  const r: any = {}
  for (const s of SKY.stats) r[s] = Math.max(0, Math.min(SKY.maxLevel, Math.floor(n(o[s]))))
  return r
}
async function addGold(db: Sql, address: string, gold: number) {
  if (gold > 0) await db.query('UPDATE players SET bank = bank + $1, total_gold = total_gold + $1, updated_at = NOW() WHERE address = $2', [Math.floor(gold), address])
}

export async function skyTop(db: Sql) {
  const rows = (await db.query('SELECT name, sky_best, sky_kills FROM players WHERE sky_kills > 0 ORDER BY sky_best DESC, sky_kills DESC LIMIT 8')).rows
  return rows.map((r: any) => ({ n: String(r.name || 'Pilot').slice(0, 20), wave: n(r.sky_best), kills: n(r.sky_kills) }))
}

async function me(db: Sql, address: string) {
  const p = (await db.query('SELECT bank, sky_up, sky_best, sky_kills FROM players WHERE address = $1', [address])).rows[0]
  return { bank: n(p?.bank), ups: upsOf(p?.sky_up), best: n(p?.sky_best), kills: n(p?.sky_kills) }
}

/** take off: the flight clock starts */
export async function takeoff(db: Sql, address: string, now = Date.now()) {
  await db.query('UPDATE players SET sky_since = $1 WHERE address = $2', [new Date(now), address])
  return { ok: true }
}

/** bank what was earned since the last claim (kills / boss kills / waves cleared), capped by the time flown */
export async function reward(db: Sql, address: string, body: any, now = Date.now()) {
  const p = (await db.query('SELECT sky_since, sky_best FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile', gold: 0 }
  const since = ms(p.sky_since)
  if (!since) return { ok: false, error: 'not flying', gold: 0 }
  const sec = Math.max(0, Math.min(600, (now - since) / 1000))
  const maxKills = Math.floor(sec / SKY.minKillSec) + 1
  const kills = Math.max(0, Math.min(maxKills, Math.floor(n(body?.kills))))
  const boss = Math.max(0, Math.min(Math.floor(sec / 20) + 1, Math.floor(n(body?.boss)), kills))
  const waves = Math.max(0, Math.min(Math.floor(sec / SKY.minWaveSec) + 1, Math.floor(n(body?.waves))))
  const wave = Math.max(1, Math.min(200, Math.floor(n(body?.wave))))
  const mult = body?.wingman ? SKY.wingmanMult : 1
  const drones = kills - boss
  const gold = Math.floor(
    (drones * (SKY.droneGold[0] + SKY.droneGold[1] * wave) + boss * (SKY.bossGold[0] + SKY.bossGold[1] * wave) + waves * SKY.waveGold * wave) * mult
  )
  await addGold(db, address, gold)
  await db.query('UPDATE players SET sky_since = $1, sky_kills = sky_kills + $2 WHERE address = $3', [new Date(now), kills, address])
  if (wave > n(p.sky_best)) await db.query('UPDATE players SET sky_best = $1 WHERE address = $2', [wave, address])
  return { ok: true, gold, kills }
}

export async function upgrade(db: Sql, address: string, stat: string) {
  if (!(SKY.stats as readonly string[]).includes(stat)) return { ok: false, error: 'unknown upgrade' }
  const p = (await db.query('SELECT bank, sky_up FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile' }
  const ups = upsOf(p.sky_up)
  const lv = ups[stat as Stat]
  if (lv >= SKY.maxLevel) return { ok: false, error: 'maxed' }
  const cost = upCost(lv)
  const bank = n(p.bank)
  if (bank < cost) return { ok: false, error: `not enough gold (${cost.toLocaleString('en-US')})` }
  ups[stat as Stat] = lv + 1
  const up = await db.query('UPDATE players SET bank = $1, sky_up = $2, updated_at = NOW() WHERE address = $3 AND bank = $4', [bank - cost, JSON.stringify(ups), address, p.bank])
  if (!up.rowCount) return { ok: false, error: 'try again' }
  return { ok: true, stat, level: lv + 1 }
}

type Authed = (fn: (req: Request, res: Response, a: { address: string; guest: boolean; meta: any }) => Promise<unknown>) => any
export function skyRoutes(app: Express, db: Sql, authed: Authed, getOrCreate: (db: Sql, a: string, n: string, g: boolean) => Promise<any>) {
  const nm = (req: Request) => String(req.body?.name ?? '').replace(/[^\w .\-#]/g, '').slice(0, 32)
  const full = async (a: string, extra: any = {}) => ({ ...extra, ...(await me(db, a)), top: await skyTop(db) })
  app.get('/api/sky', async (_req, res, next) => {
    try {
      res.json({ ok: true, top: await skyTop(db) })
    } catch (e) {
      next(e)
    }
  })
  app.post(
    '/api/sky/enter',
    authed(async (req, res, a) => {
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json({ ok: true, guest: a.guest, ...(await full(a.address)) })
    })
  )
  app.post(
    '/api/sky/takeoff',
    authed(async (req, res, a) => {
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json(await full(a.address, await takeoff(db, a.address)))
    })
  )
  app.post(
    '/api/sky/reward',
    authed(async (req, res, a) => {
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json(await full(a.address, await reward(db, a.address, req.body)))
    })
  )
  app.post(
    '/api/sky/upgrade',
    authed(async (req, res, a) => {
      if (a.guest) return res.status(403).json({ ok: false, error: 'connect a wallet to upgrade' })
      await getOrCreate(db, a.address, nm(req), a.guest)
      const r = await upgrade(db, a.address, String(req.body?.stat ?? ''))
      res.status(r.ok ? 200 : 400).json(await full(a.address, r))
    })
  )
}
