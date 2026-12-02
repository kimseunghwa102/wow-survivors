// WOW — LAND OF THE GODS (-29,130): mine bitcoin under the eyes of a colossal god and raise the Tower of Babel.
// One tower for everyone, built in ERAS. Each of its 11 stages takes one Lv 100 hunter about an hour on their own;
// every stage that completes pays its builders a bonus. When the Tower of God reaches heaven the god smites it:
// THE JUDGMENT OF BABEL (3 min) — everyone who built it is paid, treasure rains on the valley, and a new, bigger
// era starts from the rubble. Your Armory weapon is your pickaxe, your Nightswarm level decides your bag, and your
// lifetime offerings raise your MASON RANK (a small mining bonus). Offered bitcoin is paid into the gold bank 1:1.
import type { Express, Request, Response } from 'express'
import type { Sql } from './db'

/** Must match gods/src/defs.ts BABEL */
export const BABEL = {
  /** ₿ for stage 1 in era 1: ~1 h for one builder with a Pickaxe carrying sacks up the tower */
  tierBase: 4_000,
  tierGrowth: 1.15,
  eraGrowth: 1.5,
  tiers: 11,
  floorsPerTier: 10,
  /** ₿ per second while mining (before combo / nuggets / rank), by the best Armory weapon owned */
  mineRate: [1, 1.4, 1.9, 2.6, 3.4, 4.5, 6, 8, 11],
  /** golden nuggets (×10 on 4 % of hits) + slack */
  multCap: 1.8,
  /** MANY HANDS: every other builder who delivered in the last 45 s adds +25 % to your stones (up to ×2) */
  handsWindowSec: 45,
  handsStep: 0.25,
  handsMax: 4,
  goldPerBtc: 1,
  /** a finished stage pays its builders this share of what they put into it, in gold */
  tierBonus: 0.1,
  /** the Judgment pays everyone this share of their whole-era offerings */
  eraBonus: 0.25,
  judgmentSec: 180,
  /** treasure chests a hunter may open during one Judgment; gold per chest = rand(lo..hi) × era multiplier */
  chests: 10,
  chestGold: [300, 1500] as [number, number],
  idleSec: 30,
  maxLevel: 11111
}

export const TOWERS = [
  'The Crumbling Tower', 'The Clay Tower', 'The Bronze Tower', 'The Silver Tower', 'The Golden Tower', 'The Diamond Tower',
  'The Magma Tower', 'The Titanium Tower', 'The Quantum Tower', 'The Dark Energy Tower', 'The Tower of God'
]

/** bags follow your WOW Nightswarm level (best ever). Must match gods/src/defs.ts BAGS */
export const BAGS = [
  { lv: 1, name: 'Tattered Sack' }, { lv: 10, name: 'Burlap Sack' }, { lv: 50, name: 'Leather Pouch' }, { lv: 100, name: "Miner's Satchel" },
  { lv: 200, name: 'Iron-Banded Pack' }, { lv: 400, name: 'Bronze Strongbox' }, { lv: 700, name: 'Silver Trove' }, { lv: 1111, name: 'Golden Hoard' },
  { lv: 2500, name: 'Dragonhide Vault' }, { lv: 5000, name: 'Celestial Coffer' }, { lv: 11111, name: 'Bag of the Gods' }
]
/** THE MINER'S SHOP: mining machines bought with Nightswarm gold, kept forever (×mining speed). Must match gods/src/defs.ts TOOLS */
export const TOOLS = [
  { name: 'Bare Hands', cost: 0, mult: 1 },
  { name: 'Pickaxe', cost: 100_000, mult: 1.5 },
  { name: 'Electric Drill', cost: 500_000, mult: 2.5 },
  { name: 'Dynamite', cost: 1_000_000, mult: 4 },
  { name: 'Excavator', cost: 10_000_000, mult: 8 }
]
const toolOf = (t: any) => Math.max(0, Math.min(TOOLS.length - 1, Math.floor(n(t))))
/** MASON RANK by lifetime ₿ offered: +mining speed. Must match gods/src/defs.ts RANKS */
export const RANKS = [
  { at: 0, name: 'Apprentice', bonus: 0 },
  { at: 2_000, name: 'Hod Carrier', bonus: 0.03 },
  { at: 10_000, name: 'Bricklayer', bonus: 0.06 },
  { at: 30_000, name: 'Stonecutter', bonus: 0.09 },
  { at: 80_000, name: 'Mason', bonus: 0.12 },
  { at: 200_000, name: 'Master Mason', bonus: 0.16 },
  { at: 500_000, name: 'Builder of Babel', bonus: 0.2 },
  { at: 1_500_000, name: 'Architect of Heaven', bonus: 0.25 }
]
/** your sack grows with your mason rank (lifetime BTC delivered) */
export const SACK = [40, 60, 90, 130, 180, 250, 340, 450]
export const rankOf = (total: number) => {
  let r = 0
  for (let i = 0; i < RANKS.length; i++) if (total >= RANKS[i].at) r = i
  return r
}

const n = (v: any) => (Number.isFinite(Number(v)) ? Number(v) : 0)
const ms = (d: any) => (d ? new Date(d).getTime() : 0)
const clampLv = (lvl: number) => Math.max(1, Math.min(BABEL.maxLevel, Math.floor(n(lvl)) || 1))
export const bagCap = (lvl: number) => Math.round(30 * Math.pow(clampLv(lvl), 0.6))
export const bagTier = (lvl: number) => {
  const l = clampLv(lvl)
  let t = 0
  for (let i = 0; i < BAGS.length; i++) if (l >= BAGS[i].lv) t = i
  return t
}
export const mineRate = (armory: number) => BABEL.mineRate[Math.max(0, Math.min(BABEL.mineRate.length - 1, Math.floor(n(armory))))]
export const eraMult = (era: number) => Math.pow(BABEL.eraGrowth, Math.max(0, Math.floor(n(era)) - 1))
/** ₿ needed for stage `tier` of `era` */
export const tierSize = (era: number, tier: number) => Math.round(BABEL.tierBase * Math.pow(BABEL.tierGrowth, tier) * eraMult(era))
export const eraGoal = (era: number) => {
  let s = 0
  for (let i = 0; i < BABEL.tiers; i++) s += tierSize(era, i)
  return s
}

/** the tower that `total` ₿ has built in `era` */
export function towerOf(total: number, era = 1) {
  const goal = eraGoal(era)
  const t = Math.max(0, Math.min(goal, n(total)))
  let start = 0
  for (let i = 0; i < BABEL.tiers; i++) {
    const size = tierSize(era, i)
    if (t < start + size || i === BABEL.tiers - 1) {
      const p = Math.max(0, Math.min(1, (t - start) / size))
      const fl = Math.min(BABEL.floorsPerTier, Math.floor(p * BABEL.floorsPerTier))
      const floorSize = size / BABEL.floorsPerTier
      return {
        era,
        total: Math.floor(t),
        goal,
        tier: i,
        name: TOWERS[i],
        tierProgress: p,
        floor: i * BABEL.floorsPerTier + fl,
        floorProgress: fl >= BABEL.floorsPerTier ? 1 : p * BABEL.floorsPerTier - fl,
        /** ₿ still needed for the next floor / to finish this stage */
        toFloor: fl >= BABEL.floorsPerTier ? 0 : Math.ceil(start + (fl + 1) * floorSize - t),
        floorSize: Math.round(floorSize),
        tierStart: Math.floor(start),
        tierEnd: Math.floor(start + size),
        pct: t / goal,
        done: t >= goal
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
ALTER TABLE babel_tower ADD COLUMN IF NOT EXISTS era INTEGER NOT NULL DEFAULT 1;
ALTER TABLE players ADD COLUMN IF NOT EXISTS babel_tool INTEGER NOT NULL DEFAULT 0;
ALTER TABLE babel_tower ADD COLUMN IF NOT EXISTS judgment_until TIMESTAMPTZ;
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
);
CREATE TABLE IF NOT EXISTS babel_contrib (
  era     INTEGER NOT NULL,
  tier    INTEGER NOT NULL,
  address TEXT NOT NULL,
  name    TEXT NOT NULL DEFAULT 'Hunter',
  amount  BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (era, tier, address)
);
CREATE TABLE IF NOT EXISTS babel_treasure (
  era     INTEGER NOT NULL,
  address TEXT NOT NULL,
  opened  INTEGER NOT NULL DEFAULT 0,
  gold    INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (era, address)
);
CREATE TABLE IF NOT EXISTS babel_eras (
  era       INTEGER PRIMARY KEY,
  done_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  top_name  TEXT,
  builders  INTEGER NOT NULL DEFAULT 0
)`

/** the tower row; rolls the era over once a Judgment has run its course */
async function tower(db: Sql, now = Date.now()) {
  let r = (await db.query('SELECT * FROM babel_tower WHERE id = 1')).rows[0]
  if (!r) {
    try {
      await db.query('INSERT INTO babel_tower (id, total, era) VALUES (1, 0, 1)')
    } catch {}
    r = (await db.query('SELECT * FROM babel_tower WHERE id = 1')).rows[0]
  }
  if (!r.judgment_until && towerOf(n(r.total), Math.max(1, n(r.era))).done) {
    // finished but never judged (e.g. the stage sizes were retuned): the god strikes now
    await judgment(db, Math.max(1, n(r.era)), now)
    r = (await db.query('SELECT * FROM babel_tower WHERE id = 1')).rows[0]
  }
  if (r.judgment_until && ms(r.judgment_until) <= now) {
    // the rubble settles: a new era (only one request can win the WHERE)
    const up = await db.query('UPDATE babel_tower SET era = era + 1, total = 0, judgment_until = NULL WHERE id = 1 AND era = $1 AND judgment_until IS NOT NULL', [n(r.era)])
    void up
    r = (await db.query('SELECT * FROM babel_tower WHERE id = 1')).rows[0]
  }
  return { era: Math.max(1, n(r.era)), total: n(r.total), judgmentUntil: r.judgment_until ? ms(r.judgment_until) : 0 }
}

/** public state: the tower, the builders, how fast it rises */
export async function babelState(db: Sql, now = Date.now(), address?: string) {
  const tw = await tower(db, now)
  const t = towerOf(tw.total, tw.era)
  const top = (await db.query('SELECT name, SUM(amount) AS b FROM babel_contrib WHERE era = $1 GROUP BY name ORDER BY b DESC LIMIT 10', [tw.era])).rows
  const day = (await db.query('SELECT amount FROM babel_log WHERE at > $1', [new Date(now - 3600e3)])).rows
  const perHour = day.reduce((s: number, r: any) => s + n(r.amount), 0)
  const builders = n((await db.query('SELECT COUNT(DISTINCT address) AS c FROM babel_contrib WHERE era = $1', [tw.era])).rows[0]?.c)
  let mine: { era: number; tier: number } = { era: 0, tier: 0 }
  if (address) {
    const a = (await db.query('SELECT tier, amount FROM babel_contrib WHERE era = $1 AND address = $2', [tw.era, address])).rows
    mine = { era: a.reduce((s: number, r: any) => s + n(r.amount), 0), tier: n(a.find((r: any) => n(r.tier) === t.tier)?.amount) }
  }
  const last = (await db.query('SELECT era, top_name FROM babel_eras ORDER BY era DESC LIMIT 1')).rows[0]
  return {
    tower: t,
    era: tw.era,
    eraMult: eraMult(tw.era),
    judgment: tw.judgmentUntil > now ? Math.ceil((tw.judgmentUntil - now) / 1000) : 0,
    top: top.map((r: any) => ({ n: r.name, b: n(r.b) })),
    builders,
    perHour,
    /** minutes to finish this stage at the last hour's pace (0 = unknown) */
    etaMin: perHour > 0 ? Math.ceil(((t.tierEnd - t.total) / perHour) * 60) : 0,
    mine,
    lastEra: last ? { era: n(last.era), top: last.top_name ?? null } : null,
    now
  }
}

/** what this hunter brings from WOW Nightswarm (+ their mason rank) */
export function kitOf(p: { armory?: number; best_level?: number; babel_tool?: number } | null | undefined, lifetime = 0) {
  const armory = Math.max(0, Math.min(BABEL.mineRate.length - 1, Math.floor(n(p?.armory))))
  const level = clampLv(n(p?.best_level))
  const rank = rankOf(lifetime)
  const tool = toolOf(p?.babel_tool)
  // independent from WOW Nightswarm (only gold is shared): 1 BTC/s by hand × your machine; the sack grows with your rank
  void armory
  return { armory: 0, tool, rate: TOOLS[tool].mult, level, bag: rank, cap: SACK[rank], rank, rankBonus: RANKS[rank].bonus }
}

/** buy a mining machine from the Miner's Shop (any machine above the one you own) */
export async function buyTool(db: Sql, address: string, tier: number) {
  const t = Math.floor(n(tier))
  if (t < 1 || t >= TOOLS.length) return { ok: false, error: 'unknown machine' }
  const cost = TOOLS[t].cost
  const p = (await db.query('SELECT bank, babel_tool FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile' }
  if (n(p.babel_tool) >= t) return { ok: false, error: 'you already own this (or better)' }
  if (n(p.bank) < cost) return { ok: false, error: `not enough gold — ${TOOLS[t].name} costs ${cost.toLocaleString('en-US')}` }
  // optimistic: only if nothing changed the bank in between
  const up = await db.query('UPDATE players SET bank = $1, babel_tool = $2, updated_at = NOW() WHERE address = $3 AND bank = $4 AND babel_tool = $5', [n(p.bank) - cost, t, address, n(p.bank), n(p.babel_tool)])
  if (!up.rowCount) return { ok: false, error: 'busy — try again' }
  return { ok: true }
}

export async function miner(db: Sql, address: string, name: string) {
  let m = (await db.query('SELECT * FROM babel_miners WHERE address = $1', [address])).rows[0]
  if (!m) {
    try {
      await db.query('INSERT INTO babel_miners (address, name) VALUES ($1, $2)', [address, (name || 'Hunter').slice(0, 32)])
    } catch {}
    m = (await db.query('SELECT * FROM babel_miners WHERE address = $1', [address])).rows[0]
  }
  return m
}
export const meOf = (m: any) => ({ total: n(m?.total), trips: n(m?.trips), eaten: n(m?.eaten), rank: rankOf(n(m?.total)) })

/** arriving (or coming back after a while): the mining budget starts now */
export async function babelEnter(db: Sql, address: string, name: string, now = Date.now()) {
  const m = await miner(db, address, name)
  const away = !m.last_seen || now - ms(m.last_seen) > 120_000
  if (away || !m.since) await db.query('UPDATE babel_miners SET since = $1 WHERE address = $2', [new Date(now), address])
  await db.query('UPDATE babel_miners SET last_seen = $1, name = $2 WHERE address = $3', [new Date(now), (name || m.name || 'Hunter').slice(0, 32), address])
  return meOf(m)
}

/** most ₿ this hunter could be carrying right now */
export function allowance(kit: { rate: number; cap: number; rankBonus?: number }, sinceSec: number) {
  return Math.max(0, Math.min(kit.cap, Math.floor(kit.rate * (1 + (kit.rankBonus ?? 0)) * BABEL.multCap * Math.max(0, sinceSec))))
}

export async function addGold(db: Sql, address: string, gold: number) {
  if (gold > 0) await db.query('UPDATE players SET bank = bank + $1, total_gold = total_gold + $1, updated_at = NOW() WHERE address = $2', [Math.floor(gold), address])
}

/** a stage is finished: pay everyone who built it */
async function payTier(db: Sql, era: number, tier: number) {
  const rows = (await db.query('SELECT address, amount FROM babel_contrib WHERE era = $1 AND tier = $2', [era, tier])).rows
  for (const r of rows) await addGold(db, r.address, n(r.amount) * BABEL.tierBonus)
  return rows.length
}

/** the Tower of God is complete: the Judgment begins and the whole era is paid out */
async function judgment(db: Sql, era: number, now: number) {
  await db.query('UPDATE babel_tower SET judgment_until = $1 WHERE id = 1 AND judgment_until IS NULL', [new Date(now + BABEL.judgmentSec * 1000)])
  const rows = (await db.query('SELECT address, name, SUM(amount) AS b FROM babel_contrib WHERE era = $1 GROUP BY address, name ORDER BY b DESC', [era])).rows
  for (const r of rows) await addGold(db, r.address, n(r.b) * BABEL.eraBonus)
  try {
    await db.query('INSERT INTO babel_eras (era, top_name, builders) VALUES ($1, $2, $3)', [era, rows[0]?.name ?? null, rows.length])
  } catch {}
}

/** offer the bag to the tower: builds it and pays the same amount of gold into the Nightswarm bank */
export async function babelDeposit(db: Sql, address: string, name: string, claimed: number, now = Date.now()) {
  const none = { accepted: 0, built: 0, hands: 0, handsMult: 1, gold: 0, tierUp: false, floorUp: false, bonus: 0, smite: false }
  const p = (await db.query('SELECT armory, best_level, is_guest, babel_tool FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return none
  const m = await miner(db, address, name)
  const since = m.since ? ms(m.since) : now
  const kit = kitOf(p, n(m.total))
  const accepted = Math.max(0, Math.min(Math.floor(n(claimed)), allowance(kit, (now - since) / 1000)))
  // the bag is emptied either way: the budget restarts now
  await db.query('UPDATE babel_miners SET since = $1, last_seen = $1, name = $2 WHERE address = $3', [new Date(now), (name || m.name).slice(0, 32), address])
  if (accepted <= 0) return none
  const tw = await tower(db, now)
  const judging = tw.judgmentUntil > now
  const before = towerOf(tw.total, tw.era)
  let built = 0
  // MANY HANDS: builders delivering together raise the tower faster
  const others = n((await db.query('SELECT COUNT(DISTINCT address) AS c FROM babel_log WHERE at > $1 AND address <> $2', [new Date(now - BABEL.handsWindowSec * 1000), address])).rows[0]?.c)
  const hands = Math.min(BABEL.handsMax, others)
  const handsMult = 1 + hands * BABEL.handsStep
  if (!judging) {
    built = Math.min(Math.floor(accepted * handsMult), Math.max(0, before.goal - before.total))
    if (built > 0) {
      await db.query('UPDATE babel_tower SET total = total + $1 WHERE id = 1 AND era = $2', [built, tw.era])
      const nm = (name || m.name || 'Hunter').slice(0, 32)
      const u = await db.query('UPDATE babel_contrib SET amount = amount + $1, name = $2 WHERE era = $3 AND tier = $4 AND address = $5', [built, nm, tw.era, before.tier, address])
      if (!u.rowCount) await db.query('INSERT INTO babel_contrib (era, tier, address, name, amount) VALUES ($1, $2, $3, $4, $5)', [tw.era, before.tier, address, nm, built])
    }
  }
  const gold = Math.floor(accepted * BABEL.goldPerBtc)
  await addGold(db, address, gold)
  await db.query('UPDATE babel_miners SET total = total + $1, trips = trips + 1 WHERE address = $2', [accepted, address])
  await db.query('INSERT INTO babel_log (at, address, amount) VALUES ($1, $2, $3)', [new Date(now), address, accepted])
  if (Math.random() < 0.02) await db.query('DELETE FROM babel_log WHERE at < $1', [new Date(now - 3 * 86400e3)]).catch(() => 0)
  const after = towerOf((await tower(db, now)).total, tw.era)
  let bonus = 0
  const tierUp = after.tier > before.tier || (after.done && !before.done)
  if (tierUp) {
    const mineBefore = n((await db.query('SELECT amount FROM babel_contrib WHERE era = $1 AND tier = $2 AND address = $3', [tw.era, before.tier, address])).rows[0]?.amount)
    await payTier(db, tw.era, before.tier)
    bonus = Math.floor(mineBefore * BABEL.tierBonus)
  }
  const isJudgment = after.done && !before.done
  if (isJudgment) await judgment(db, tw.era, now)
  return { accepted, built, hands, handsMult, gold, tierUp, floorUp: after.floor > before.floor, bonus, smite: isJudgment || judging }
}

/** the god took them: the bag is lost */
export async function babelEaten(db: Sql, address: string, now = Date.now()) {
  await miner(db, address, '')
  await db.query('UPDATE babel_miners SET since = $1, last_seen = $1, eaten = eaten + 1 WHERE address = $2', [new Date(now), address])
}

/** a treasure chest from the fallen tower (only during a Judgment, a few per hunter) */
export async function babelTreasure(db: Sql, address: string, now = Date.now(), rand = Math.random) {
  const tw = await tower(db, now)
  if (!(tw.judgmentUntil > now)) return { ok: false, gold: 0, left: 0, error: 'no judgment right now' }
  const row = (await db.query('SELECT opened FROM babel_treasure WHERE era = $1 AND address = $2', [tw.era, address])).rows[0]
  const opened = n(row?.opened)
  if (opened >= BABEL.chests) return { ok: false, gold: 0, left: 0, error: 'you have opened all your chests' }
  const [lo, hi] = BABEL.chestGold
  const gold = Math.floor((lo + rand() * (hi - lo)) * eraMult(tw.era))
  if (row) await db.query('UPDATE babel_treasure SET opened = opened + 1, gold = gold + $1 WHERE era = $2 AND address = $3', [gold, tw.era, address])
  else await db.query('INSERT INTO babel_treasure (era, address, opened, gold) VALUES ($1, $2, 1, $3)', [tw.era, address, gold])
  await addGold(db, address, gold)
  return { ok: true, gold, left: BABEL.chests - opened - 1 }
}

type Authed = (fn: (req: Request, res: Response, a: { address: string; guest: boolean; meta: any }) => Promise<unknown>) => any

export function babelRoutes(app: Express, db: Sql, authed: Authed, getOrCreate: (db: Sql, a: string, n: string, g: boolean) => Promise<any>) {
  const nm = (req: Request) => String(req.body?.name ?? '').replace(/[^\w .\-#]/g, '').slice(0, 32)
  const bankOf = async (a: string) => n((await db.query('SELECT bank FROM players WHERE address = $1', [a])).rows[0]?.bank)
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
      res.json({ ok: true, guest: a.guest, kit: kitOf(p, me.total), me, bank: n(p.bank), ...(await babelState(db, Date.now(), a.address)) })
    })
  )
  app.post(
    '/api/babel/state',
    authed(async (_req, res, a) => {
      res.json({ ok: true, ...(await babelState(db, Date.now(), a.address)) })
    })
  )
  app.post(
    '/api/babel/deposit',
    authed(async (req, res, a) => {
      if (a.guest) return res.status(403).json({ ok: false, error: 'connect a wallet to build the tower' })
      const p = await getOrCreate(db, a.address, nm(req), a.guest)
      const r = await babelDeposit(db, a.address, nm(req) || p.name, n(req.body?.amount))
      const m = (await db.query('SELECT * FROM babel_miners WHERE address = $1', [a.address])).rows[0]
      res.json({ ok: true, ...r, me: meOf(m), kit: kitOf(p, n(m?.total)), bank: await bankOf(a.address), ...(await babelState(db, Date.now(), a.address)) })
    })
  )
  app.post(
    '/api/babel/tool/buy',
    authed(async (req, res, a) => {
      if (a.guest) return res.status(403).json({ ok: false, error: 'connect a wallet to buy mining machines' })
      await getOrCreate(db, a.address, nm(req), a.guest)
      const r = await buyTool(db, a.address, n(req.body?.tier))
      const p = (await db.query('SELECT * FROM players WHERE address = $1', [a.address])).rows[0]
      const m = (await db.query('SELECT total FROM babel_miners WHERE address = $1', [a.address])).rows[0]
      res.status(r.ok ? 200 : 400).json({ ...r, kit: kitOf(p, n(m?.total)), bank: n(p?.bank) })
    })
  )
  app.post(
    '/api/babel/eaten',
    authed(async (_req, res, a) => {
      await babelEaten(db, a.address)
      res.json({ ok: true })
    })
  )
  app.post(
    '/api/babel/treasure',
    authed(async (req, res, a) => {
      if (a.guest) return res.status(403).json({ ok: false, error: 'connect a wallet to open treasure' })
      await getOrCreate(db, a.address, nm(req), a.guest)
      const r = await babelTreasure(db, a.address)
      res.status(r.ok ? 200 : 400).json({ ...r, bank: await bankOf(a.address) })
    })
  )
}
