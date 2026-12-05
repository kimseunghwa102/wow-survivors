// WOW BUILDING BREAKER (-29,130): buildings fall, players smash them floor by floor. Gold (the shared WOW Nightswarm
// bank) scales with the stage; it buys 24 weapons from 100,000 to 100,000,000 gold. Every claim is checked against
// the time played and the stage reached in this run.
import type { Express, Request, Response } from 'express'
import type { Sql } from './db'

/** Must match gods/src/defs.ts BB */
export const BB = {
  swords: 25,                 // 0 = the starter bokken (free), 1..24 for sale
  minFloorSec: 0.1,           // at most one floor per this many seconds
  minBuildingSec: 5,          // at most one building per this many seconds
  maxStage: 300
}
const sig = (v: number) => {
  const p = Math.pow(10, Math.max(0, Math.floor(Math.log10(v)) - 2))
  return Math.round(v / p) * p
}
/** 100,000 → 100,000,000 in 20 steps (×1.438 each), rounded to 3 significant figures */
export const swordPrice = (k: number) => (k <= 0 ? 0 : k >= 24 ? 100_000_000 : sig(100_000 * Math.pow(1000, (k - 1) / 23)))
export const floorGold = (stage: number) => Math.round(250 * Math.pow(1.17, Math.max(0, stage - 1)))
export const buildingGold = (stage: number) => floorGold(stage) * 8

export const BB_SCHEMA = `
ALTER TABLE players ADD COLUMN IF NOT EXISTS bb_sword INTEGER NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS bb_best INTEGER NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS bb_floors BIGINT NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS bb_stage INTEGER NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS bb_since TIMESTAMPTZ;
ALTER TABLE players ADD COLUMN IF NOT EXISTS bb_ko_at TIMESTAMPTZ
`

const n = (v: any) => (Number.isFinite(Number(v)) ? Number(v) : 0)
const ms = (d: any) => (d ? new Date(d).getTime() : 0)

export async function bbTop(db: Sql) {
  const rows = (await db.query('SELECT name, bb_best, bb_sword FROM players WHERE bb_best > 0 ORDER BY bb_best DESC, bb_floors DESC LIMIT 8')).rows
  return rows.map((r: any) => ({ n: String(r.name || 'Player').slice(0, 20), stage: n(r.bb_best), sword: n(r.bb_sword) }))
}
async function me(db: Sql, address: string) {
  const p = (await db.query('SELECT bank, bb_sword, bb_best, bb_floors FROM players WHERE address = $1', [address])).rows[0]
  return { bank: n(p?.bank), sword: n(p?.bb_sword), best: n(p?.bb_best), floors: n(p?.bb_floors) }
}

/** a new run: the clock starts at stage 1 */
export async function start(db: Sql, address: string, now = Date.now()) {
  await db.query('UPDATE players SET bb_since = $1, bb_stage = 1 WHERE address = $2', [new Date(now), address])
  return { ok: true }
}

/** bank the floors / buildings smashed since the last claim; the stage may only climb one per building */
export async function reward(db: Sql, address: string, body: any, now = Date.now()) {
  const p = (await db.query('SELECT bb_since, bb_stage, bb_best FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile', gold: 0 }
  const since = ms(p.bb_since)
  if (!since) return { ok: false, error: 'not playing', gold: 0 }
  const sec = Math.max(0, Math.min(600, (now - since) / 1000))
  const floors = Math.max(0, Math.min(Math.floor(sec / BB.minFloorSec) + 1, Math.floor(n(body?.floors))))
  const buildings = Math.max(0, Math.min(Math.floor(sec / BB.minBuildingSec) + 1, Math.floor(n(body?.buildings)), floors))
  const cur = Math.max(1, n(p.bb_stage))
  const stage = Math.max(1, Math.min(BB.maxStage, cur + buildings, Math.floor(n(body?.stage)) || cur))
  // floors and buildings are paid at the stage they were smashed in (between the old and the new stage)
  const gold = floors * floorGold(cur) + buildings * buildingGold(Math.max(cur, stage - 1))
  if (gold > 0) await db.query('UPDATE players SET bank = bank + $1, total_gold = total_gold + $1, updated_at = NOW() WHERE address = $2', [gold, address])
  await db.query('UPDATE players SET bb_since = $1, bb_stage = $2, bb_floors = bb_floors + $3, bb_best = GREATEST(bb_best, $2) WHERE address = $4', [new Date(now), stage, floors, address])
  return { ok: true, gold, floors, buildings, stage }
}

/** buy the next sword (they come in order) */
export async function buy(db: Sql, address: string, k: number) {
  const p = (await db.query('SELECT bank, bb_sword FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile' }
  const owned = n(p.bb_sword)
  if (!(k >= 1 && k < BB.swords)) return { ok: false, error: 'unknown sword' }
  if (k <= owned) return { ok: false, error: 'already owned' }
  if (k !== owned + 1) return { ok: false, error: 'buy the swords in order' }
  const cost = swordPrice(k)
  const bank = n(p.bank)
  if (bank < cost) return { ok: false, error: `not enough gold (${cost.toLocaleString('en-US')})` }
  const up = await db.query('UPDATE players SET bank = $1, bb_sword = $2, updated_at = NOW() WHERE address = $3 AND bank = $4', [bank - cost, k, address, p.bank])
  if (!up.rowCount) return { ok: false, error: 'try again' }
  return { ok: true, sword: k, cost }
}

/** ninja duels: the loser's own client reports the knock-out; 5 % of the loser's gold (max 2,000,000) goes to the winner.
 *  A player can be knocked out at most once per 20 s; a duel with yourself pays nothing. */
export const PVP = { share: 0.05, cap: 2_000_000, cooldownSec: 20 }
export async function knockout(db: Sql, loser: string, winner: string, now = Date.now()) {
  winner = String(winner || '').toLowerCase()
  if (!/^0x[0-9a-f]{40}$/.test(winner) || winner === loser) return { ok: false, error: 'bad winner', lost: 0 }
  const p = (await db.query('SELECT bank, bb_ko_at FROM players WHERE address = $1', [loser])).rows[0]
  const w = (await db.query('SELECT address FROM players WHERE address = $1', [winner])).rows[0]
  if (!p || !w) return { ok: false, error: 'no profile', lost: 0 }
  if (now - ms(p.bb_ko_at) < PVP.cooldownSec * 1000) return { ok: true, lost: 0 }
  const bank = n(p.bank)
  const lost = Math.max(0, Math.min(PVP.cap, Math.floor(bank * PVP.share)))
  if (lost > 0) {
    const up = await db.query('UPDATE players SET bank = bank - $1, bb_ko_at = $2, updated_at = NOW() WHERE address = $3 AND bank >= $1', [lost, new Date(now), loser])
    if (!up.rowCount) return { ok: false, error: 'try again', lost: 0 }
    await db.query('UPDATE players SET bank = bank + $1, total_gold = total_gold + $1, updated_at = NOW() WHERE address = $2', [lost, winner])
  } else await db.query('UPDATE players SET bb_ko_at = $1 WHERE address = $2', [new Date(now), loser])
  return { ok: true, lost }
}

type Authed = (fn: (req: Request, res: Response, a: { address: string; guest: boolean; meta: any }) => Promise<unknown>) => any
export function bbRoutes(app: Express, db: Sql, authed: Authed, getOrCreate: (db: Sql, a: string, n: string, g: boolean) => Promise<any>) {
  const nm = (req: Request) => String(req.body?.name ?? '').replace(/[^\w .\-#]/g, '').slice(0, 32)
  const full = async (a: string, extra: any = {}) => ({ ...extra, ...(await me(db, a)), top: await bbTop(db) })
  app.get('/api/bb', async (_req, res, next) => {
    try {
      res.json({ ok: true, top: await bbTop(db) })
    } catch (e) {
      next(e)
    }
  })
  app.post(
    '/api/bb/enter',
    authed(async (req, res, a) => {
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json({ ok: true, guest: a.guest, ...(await full(a.address)) })
    })
  )
  app.post(
    '/api/bb/start',
    authed(async (req, res, a) => {
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json(await full(a.address, await start(db, a.address)))
    })
  )
  app.post(
    '/api/bb/reward',
    authed(async (req, res, a) => {
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json(await full(a.address, await reward(db, a.address, req.body)))
    })
  )
  app.post(
    '/api/bb/ko',
    authed(async (req, res, a) => {
      if (a.guest) return res.json({ ok: true, lost: 0 })
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json(await full(a.address, await knockout(db, a.address, String(req.body?.winner ?? ''))))
    })
  )
  app.post(
    '/api/bb/me',
    authed(async (req, res, a) => {
      await getOrCreate(db, a.address, nm(req), a.guest)
      res.json({ ok: true, ...(await full(a.address)) })
    })
  )
  app.post(
    '/api/bb/buy',
    authed(async (req, res, a) => {
      if (a.guest) return res.status(403).json({ ok: false, error: 'connect a wallet to buy swords' })
      await getOrCreate(db, a.address, nm(req), a.guest)
      const r = await buy(db, a.address, Math.floor(n(req.body?.sword)))
      res.status(r.ok ? 200 : 400).json(await full(a.address, r))
    })
  )
}
