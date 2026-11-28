// WOW — LAND OF THE GODS (-29,130): mine bitcoin under the eyes of a colossal god and raise the Tower of Babel.
// One tower for everyone. Your Armory weapon (from WOW Nightswarm) is your pickaxe, your Nightswarm level decides your
// bag. Bitcoin offered to the tower is also paid into your Nightswarm gold bank 1:1. Nothing levels up here.
import type { Express, Request, Response } from 'express'
import type { Sql } from './db'

/** Must match gods/src/defs.ts BABEL */
export const BABEL = {
  /** ₿ to finish all eleven towers: one Lv 100 hunter with a Flame Sword mining 2 h a day needs ~10 years; ten of them, ~1 year */
  total: 60_000_000,
  /** % of the total each tower takes (crumbling … divine) */
  tierShare: [2, 3, 4, 5, 7, 8, 10, 12, 14, 16, 19],
  floorsPerTier: 10,
  /** ₿ per second while mining, by the best Armory weapon owned (fists … Divine Ascension) */
  mineRate: [1, 1.4, 1.9, 2.6, 3.4, 4.5, 6, 8, 11],
  /** network / frame slack on the mining budget */
  slack: 1.35,
  goldPerBtc: 1,
  /** seconds without mining before the god takes you */
  idleSec: 30,
  maxLevel: 11111
}

export const TOWERS = [
  'The Crumbling Tower',
  'The Clay Tower',
  'The Bronze Tower',
  'The Silver Tower',
  'The Golden Tower',
  'The Diamond Tower',
  'The Magma Tower',
  'The Titanium Tower',
  'The Quantum Tower',
  'The Dark Energy Tower',
  'The Tower of God'
]

/** bags follow your WOW Nightswarm level (best ever). Must match gods/src/defs.ts BAGS */
export const BAGS = [
  { lv: 1, name: 'Tattered Sack' },
  { lv: 10, name: 'Burlap Sack' },
  { lv: 50, name: 'Leather Pouch' },
  { lv: 100, name: "Miner's Satchel" },
  { lv: 200, name: 'Iron-Banded Pack' },
  { lv: 400, name: 'Bronze Strongbox' },
  { lv: 700, name: 'Silver Trove' },
  { lv: 1111, name: 'Golden Hoard' },
  { lv: 2500, name: 'Dragonhide Vault' },
  { lv: 5000, name: 'Celestial Coffer' },
  { lv: 11111, name: 'Bag of the Gods' }
]
const clampLv = (lvl: number) => Math.max(1, Math.min(BABEL.maxLevel, Math.floor(n(lvl)) || 1))
export const bagCap = (lvl: number) => Math.round(30 * Math.pow(clampLv(lvl), 0.6))
export const bagTier = (lvl: number) => {
  const l = clampLv(lvl)
  let t = 0
  for (let i = 0; i < BAGS.length; i++) if (l >= BAGS[i].lv) t = i
  return t
}
export const mineRate = (armory: number) => BABEL.mineRate[Math.max(0, Math.min(BABEL.mineRate.length - 1, Math.floor(n(armory))))]

/** the tower that `total` ₿ has built */
export function towerOf(total: number) {
  const t = Math.max(0, Math.min(BABEL.total, n(total)))
  let start = 0
  for (let i = 0; i < BABEL.tierShare.length; i++) {
    const size = (BABEL.total * BABEL.tierShare[i]) / 100
    if (t < start + size || i === BABEL.tierShare.length - 1) {
      const p = Math.max(0, Math.min(1, (t - start) / size))
      const fl = Math.min(BABEL.floorsPerTier, Math.floor(p * BABEL.floorsPerTier))
      return {
        total: Math.floor(t),
        goal: BABEL.total,
        tier: i,
        name: TOWERS[i],
        tierProgress: p,
        /** floors standing (0 … 110); the floor being built is floor+1 */
        floor: i * BABEL.floorsPerTier + fl,
        floorProgress: fl >= BABEL.floorsPerTier ? 1 : p * BABEL.floorsPerTier - fl,
        tierStart: Math.floor(start),
        tierEnd: Math.floor(start + size),
        pct: t / BABEL.total,
        done: t >= BABEL.total
      }
    }
    start += size
  }
  throw new Error('unreachable')
}

export const BABEL_SCHEMA = `
CREATE TABLE IF NOT EXISTS babel_tower (
  id     INTEGER PRIMARY KEY,
  total  BIGINT NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS babel_miners (
  address   TEXT PRIMARY KEY,
  name      TEXT NOT NULL DEFAULT 'Hunter',
  total     BIGINT NOT NULL DEFAULT 0,
  trips     INTEGER NOT NULL DEFAULT 0,
  eaten     INTEGER NOT NULL DEFAULT 0,
  since     TIMESTAMPTZ,
  last_seen TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS babel_log (
  at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  address TEXT NOT NULL,
  amount  INTEGER NOT NULL
)`

const n = (v: any) => (Number.isFinite(Number(v)) ? Number(v) : 0)
const ms = (d: any) => (d ? new Date(d).getTime() : 0)

async function towerTotal(db: Sql) {
  let r = (await db.query('SELECT total FROM babel_tower WHERE id = 1')).rows[0]
  if (!r) {
    try {
      await db.query('INSERT INTO babel_tower (id, total) VALUES (1, 0)')
    } catch {}
    r = (await db.query('SELECT total FROM babel_tower WHERE id = 1')).rows[0]
  }
  return n(r?.total)
}

/** public state: the tower, the builders, how fast it rises */
export async function babelState(db: Sql, now = Date.now()) {
  const total = await towerTotal(db)
  const top = (await db.query('SELECT name, total FROM babel_miners WHERE total > 0 ORDER BY total DESC LIMIT 10')).rows
  const day = (await db.query('SELECT amount FROM babel_log WHERE at > $1', [new Date(now - 86400e3)])).rows
  const perDay = day.reduce((s: number, r: any) => s + n(r.amount), 0)
  const builders = n((await db.query('SELECT COUNT(*) AS c FROM babel_miners WHERE total > 0')).rows[0]?.c)
  const tw = towerOf(total)
  return {
    tower: tw,
    top: top.map((t: any) => ({ n: t.name, b: n(t.total) })),
    builders,
    perDay,
    /** days to the Tower of God at the last 24 h pace (0 = unknown) */
    etaDays: perDay > 0 ? Math.ceil((BABEL.total - tw.total) / perDay) : 0,
    now
  }
}

/** what this hunter brings from WOW Nightswarm */
export function kitOf(p: { armory?: number; best_level?: number } | null | undefined) {
  const armory = Math.max(0, Math.min(BABEL.mineRate.length - 1, Math.floor(n(p?.armory))))
  const level = clampLv(n(p?.best_level))
  return { armory, rate: mineRate(armory), level, bag: bagTier(level), cap: bagCap(level) }
}

async function miner(db: Sql, address: string, name: string) {
  let m = (await db.query('SELECT * FROM babel_miners WHERE address = $1', [address])).rows[0]
  if (!m) {
    try {
      await db.query('INSERT INTO babel_miners (address, name) VALUES ($1, $2)', [address, (name || 'Hunter').slice(0, 32)])
    } catch {}
    m = (await db.query('SELECT * FROM babel_miners WHERE address = $1', [address])).rows[0]
  }
  return m
}
const meOf = (m: any) => ({ total: n(m?.total), trips: n(m?.trips), eaten: n(m?.eaten) })

/** arriving (or coming back after a while): the mining budget starts now */
export async function babelEnter(db: Sql, address: string, name: string, now = Date.now()) {
  const m = await miner(db, address, name)
  const away = !m.last_seen || now - ms(m.last_seen) > 120_000
  if (away || !m.since) await db.query('UPDATE babel_miners SET since = $1 WHERE address = $2', [new Date(now), address])
  await db.query('UPDATE babel_miners SET last_seen = $1, name = $2 WHERE address = $3', [new Date(now), (name || m.name || 'Hunter').slice(0, 32), address])
  return meOf(m)
}

/** most ₿ this hunter could be carrying right now */
export function allowance(kit: { rate: number; cap: number }, sinceSec: number) {
  return Math.max(0, Math.min(kit.cap, Math.floor(kit.rate * BABEL.slack * Math.max(0, sinceSec))))
}

/** offer the bag to the tower: builds it and pays the same amount of gold into the Nightswarm bank */
export async function babelDeposit(db: Sql, address: string, name: string, claimed: number, now = Date.now()) {
  const p = (await db.query('SELECT armory, best_level, is_guest FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { accepted: 0, gold: 0, tierUp: false }
  const m = await miner(db, address, name)
  const since = m.since ? ms(m.since) : now
  const kit = kitOf(p)
  const accepted = Math.max(0, Math.min(Math.floor(n(claimed)), allowance(kit, (now - since) / 1000)))
  // the bag is emptied either way: the budget restarts now
  await db.query('UPDATE babel_miners SET since = $1, last_seen = $1, name = $2 WHERE address = $3', [new Date(now), (name || m.name).slice(0, 32), address])
  if (accepted <= 0) return { accepted: 0, gold: 0, tierUp: false }
  const before = towerOf(await towerTotal(db))
  const room = BABEL.total - before.total
  const built = Math.min(accepted, Math.max(0, room))
  if (built > 0) await db.query('UPDATE babel_tower SET total = total + $1 WHERE id = 1', [built])
  const gold = Math.floor(accepted * BABEL.goldPerBtc)
  await db.query('UPDATE players SET bank = bank + $1, total_gold = total_gold + $1, updated_at = NOW() WHERE address = $2', [gold, address])
  await db.query('UPDATE babel_miners SET total = total + $1, trips = trips + 1 WHERE address = $2', [accepted, address])
  await db.query('INSERT INTO babel_log (at, address, amount) VALUES ($1, $2, $3)', [new Date(now), address, accepted])
  if (Math.random() < 0.02) await db.query('DELETE FROM babel_log WHERE at < $1', [new Date(now - 3 * 86400e3)]).catch(() => 0)
  const after = towerOf(await towerTotal(db))
  return { accepted, gold, tierUp: after.tier > before.tier, floorUp: after.floor > before.floor }
}

/** the god took them: the bag is lost */
export async function babelEaten(db: Sql, address: string, now = Date.now()) {
  await miner(db, address, '')
  await db.query('UPDATE babel_miners SET since = $1, last_seen = $1, eaten = eaten + 1 WHERE address = $2', [new Date(now), address])
}

type Authed = (fn: (req: Request, res: Response, a: { address: string; guest: boolean; meta: any }) => Promise<unknown>) => any

export function babelRoutes(app: Express, db: Sql, authed: Authed, getOrCreate: (db: Sql, a: string, n: string, g: boolean) => Promise<any>) {
  const nm = (req: Request) => String(req.body?.name ?? '').replace(/[^\w .\-#]/g, '').slice(0, 32)
  app.get('/api/babel', async (_req, res, next) => {
    try {
      res.json({ ok: true, ...(await babelState(db)) })
    } catch (e) {
      next(e)
    }
  })
  app.post(
    '/api/babel/enter',
    authed(async (req, res, a) => {
      const p = await getOrCreate(db, a.address, nm(req), a.guest)
      const me = await babelEnter(db, a.address, nm(req) || p.name)
      res.json({ ok: true, guest: a.guest, kit: kitOf(p), me, bank: n(p.bank), ...(await babelState(db)) })
    })
  )
  app.post(
    '/api/babel/deposit',
    authed(async (req, res, a) => {
      if (a.guest) return res.status(403).json({ ok: false, error: 'connect a wallet to build the tower' })
      const p = await getOrCreate(db, a.address, nm(req), a.guest)
      const r = await babelDeposit(db, a.address, nm(req) || p.name, n(req.body?.amount))
      const m = (await db.query('SELECT * FROM babel_miners WHERE address = $1', [a.address])).rows[0]
      const bank = n((await db.query('SELECT bank FROM players WHERE address = $1', [a.address])).rows[0]?.bank)
      res.json({ ok: true, ...r, me: meOf(m), bank, ...(await babelState(db)) })
    })
  )
  app.post(
    '/api/babel/eaten',
    authed(async (_req, res, a) => {
      await babelEaten(db, a.address)
      res.json({ ok: true })
    })
  )
}
