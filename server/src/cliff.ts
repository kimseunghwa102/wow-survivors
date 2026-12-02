// WOW — LAND OF THE GODS: THE CLIFF VILLAGE (-29,130).
// Mine gold ore in the valley, climb the Gods' Cliff and make a ledge your home. Ore only turns into gold in your
// own home (the better the home, the more it pays). Homes are shared and visible to everyone and the ledges are few:
//  • NEGLECT: a home you have not visited for a day starts to crumble; after 5 days it is gone and the ledge is free.
//  • RAIDS: once a day every player may smash someone else's home (−25 condition). Owners buy defences with gold
//    (each one blocks raids; traps and cannons also throw the raider off the cliff) and pay to repair raid damage.
// Gold is the WOW Nightswarm gold bank (shared).
import type { Express, Request, Response } from 'express'
import type { Sql } from './db'
import { kitOf, miner, meOf, allowance, addGold, TOOLS, buyTool } from './babel'
import { CLIFF_PLOTS } from './cliff_plots'

/** Must match gods/src/defs.ts CLIFF */
export const CLIFF = {
  houses: [
    { name: 'Tent', cost: 0, mult: 1.0 },
    { name: 'Wooden Shack', cost: 3_000, mult: 1.15 },
    { name: 'Stone Hut', cost: 15_000, mult: 1.3 },
    { name: 'Log Cabin', cost: 60_000, mult: 1.5 },
    { name: 'Cliff Villa', cost: 250_000, mult: 1.75 },
    { name: 'Mansion', cost: 1_000_000, mult: 2.0 },
    { name: 'Golden Palace', cost: 4_000_000, mult: 2.5 },
    { name: 'Temple of the Gods', cost: 15_000_000, mult: 3.0 }
  ],
  /** the rope lift (straight up to your home) comes with this house */
  liftLevel: 3,
  /** condition lost per day without a visit (100 → 0 in 5 days) */
  neglectPerDay: 20,
  raidDamage: 25,
  raidCooldownH: 24,
  /** raider's loot: base + per level of the house hit */
  raidLoot: [300, 250] as [number, number],
  guards: [
    { name: 'Barricade', cost: 3_000, charges: 1, launch: false },
    { name: 'Spike Trap', cost: 15_000, charges: 2, launch: true },
    { name: 'Cannon', cost: 60_000, charges: 5, launch: true }
  ],
  guardMax: 10,
  /** gold per condition point of raid damage repaired: max(min, value × k) */
  repairMin: 20,
  repairK: 0.002,
  /** ore paid out at the base camp by players without a home */
  campMult: 0.5,
  boots: [
    { name: 'Climbing Shoes', cost: 0, jump: 1.6 },
    { name: 'Leather Boots', cost: 20_000, jump: 2.0 },
    { name: 'Spring Boots', cost: 150_000, jump: 2.6 },
    { name: 'Wings of Icarus', cost: 1_000_000, jump: 3.2 }
  ]
}

export const CLIFF_SCHEMA = `
CREATE TABLE IF NOT EXISTS cliff_homes (
  plot       INTEGER PRIMARY KEY,
  address    TEXT NOT NULL UNIQUE,
  name       TEXT NOT NULL DEFAULT '',
  level      INTEGER NOT NULL DEFAULT 0,
  care_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  raid_dmg   INTEGER NOT NULL DEFAULT 0,
  guard      INTEGER NOT NULL DEFAULT 0,
  guard_kind INTEGER NOT NULL DEFAULT 0,
  claimed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS cliff_events (
  id      SERIAL PRIMARY KEY,
  at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  kind    TEXT NOT NULL,
  plot    INTEGER NOT NULL DEFAULT -1,
  actor   TEXT NOT NULL DEFAULT '',
  target  TEXT NOT NULL DEFAULT '',
  text    TEXT NOT NULL DEFAULT ''
);
ALTER TABLE players ADD COLUMN IF NOT EXISTS cliff_level INTEGER NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS cliff_boots INTEGER NOT NULL DEFAULT 0;
ALTER TABLE players ADD COLUMN IF NOT EXISTS cliff_raid_at TIMESTAMPTZ
`

const n = (v: any) => (Number.isFinite(Number(v)) ? Number(v) : 0)
const ms = (d: any) => (d ? new Date(d).getTime() : 0)
const DAY = 86_400_000
const lvOf = (v: any) => Math.max(0, Math.min(CLIFF.houses.length - 1, Math.floor(n(v))))
/** everything paid into a house of this level */
export const houseValue = (lv: number) => CLIFF.houses.slice(0, lvOf(lv) + 1).reduce((a, h) => a + h.cost, 0)
export const repairPerHp = (lv: number) => Math.max(CLIFF.repairMin, Math.round(houseValue(lv) * CLIFF.repairK))
/** condition 0..100 */
export function conditionOf(h: { care_at: any; raid_dmg: any }, now = Date.now()) {
  const neglect = (Math.max(0, now - ms(h.care_at)) / DAY) * CLIFF.neglectPerDay
  return Math.max(0, Math.min(100, 100 - neglect - n(h.raid_dmg)))
}
const plotOf = (id: any) => CLIFF_PLOTS.find((p) => p.id === Math.floor(n(id)))

async function event(db: Sql, kind: string, plot: number, actor: string, target: string, text: string) {
  try {
    await db.query('INSERT INTO cliff_events (kind, plot, actor, target, text) VALUES ($1, $2, $3, $4, $5)', [kind, plot, actor, target, text.slice(0, 160)])
  } catch {}
}

/** a home at 0 condition collapses: the ledge is free again and the owner salvages one level less */
async function collapse(db: Sql, h: any, why: string) {
  const del = await db.query('DELETE FROM cliff_homes WHERE plot = $1 AND address = $2', [h.plot, h.address])
  if (!del.rowCount) return
  const pl = (await db.query('SELECT cliff_level FROM players WHERE address = $1', [h.address])).rows[0]
  await db.query('UPDATE players SET cliff_level = $1 WHERE address = $2', [Math.max(0, lvOf(Math.max(n(pl?.cliff_level), n(h.level))) - 1), h.address])
  await event(db, 'collapse', n(h.plot), '', h.address, `${h.name}'s ${CLIFF.houses[lvOf(h.level)].name} ${why}`)
}

/** all homes (collapsing the ones that fell apart) */
export async function homes(db: Sql, now = Date.now()) {
  const rows = (await db.query('SELECT * FROM cliff_homes')).rows
  const out = []
  for (const h of rows) {
    if (conditionOf(h, now) <= 0) {
      await collapse(db, h, 'crumbled to dust')
      continue
    }
    out.push(h)
  }
  return out
}

const pub = (h: any, now: number, me?: string) => ({
  id: n(h.plot),
  owner: String(h.name || 'Builder'),
  level: lvOf(h.level),
  hp: Math.round(conditionOf(h, now)),
  guard: n(h.guard),
  guardKind: n(h.guard_kind),
  mine: !!me && h.address === me
})

export async function cliffState(db: Sql, address?: string, now = Date.now()) {
  const hs = await homes(db, now)
  const plots = hs.map((h) => pub(h, now, address))
  const top = [...hs]
    .sort((a, b) => houseValue(n(b.level)) - houseValue(n(a.level)) || n(CLIFF_PLOTS[n(b.plot)]?.y) - n(CLIFF_PLOTS[n(a.plot)]?.y))
    .slice(0, 8)
    .map((h) => ({ n: String(h.name), level: lvOf(h.level), plot: n(h.plot) }))
  const feed = (await db.query('SELECT at, kind, text FROM cliff_events ORDER BY id DESC LIMIT 8')).rows.map((e: any) => ({ at: ms(e.at), kind: e.kind, text: e.text }))
  let me: any = null
  if (address) {
    const p = (await db.query('SELECT bank, cliff_level, cliff_boots, cliff_raid_at, babel_tool FROM players WHERE address = $1', [address])).rows[0]
    const mine = hs.find((h) => h.address === address)
    const raidIn = p?.cliff_raid_at ? Math.max(0, Math.ceil((ms(p.cliff_raid_at) + CLIFF.raidCooldownH * 3600_000 - now) / 1000)) : 0
    const news = (await db.query("SELECT at, kind, text FROM cliff_events WHERE target = $1 AND at > $2 ORDER BY id DESC LIMIT 5", [address, new Date(now - 3 * DAY)])).rows.map((e: any) => ({
      at: ms(e.at),
      kind: e.kind,
      text: e.text
    }))
    me = {
      plot: mine ? n(mine.plot) : -1,
      level: lvOf(mine ? mine.level : p?.cliff_level),
      hp: mine ? Math.round(conditionOf(mine, now)) : 0,
      raidDmg: mine ? n(mine.raid_dmg) : 0,
      guard: mine ? n(mine.guard) : 0,
      boots: Math.max(0, Math.min(CLIFF.boots.length - 1, n(p?.cliff_boots))),
      raidIn,
      bank: n(p?.bank),
      news
    }
  }
  return { plots, top, feed, me, now, total: CLIFF_PLOTS.length }
}

const myHome = async (db: Sql, address: string) => (await db.query('SELECT * FROM cliff_homes WHERE address = $1', [address])).rows[0]
const bankOf = async (db: Sql, a: string) => n((await db.query('SELECT bank FROM players WHERE address = $1', [a])).rows[0]?.bank)
/** pay gold (optimistic: only if the bank has not changed in between) */
async function pay(db: Sql, address: string, cost: number) {
  if (cost <= 0) return true
  const b = await bankOf(db, address)
  if (b < cost) return false
  const up = await db.query('UPDATE players SET bank = $1, updated_at = NOW() WHERE address = $2 AND bank = $3', [b - cost, address, b])
  return !!up.rowCount
}
const nice = (v: number) => Math.round(v).toLocaleString('en-US')

/** make a ledge your home (or move your home there) */
export async function claim(db: Sql, address: string, name: string, plotId: number, now = Date.now()) {
  const pl = plotOf(plotId)
  if (!pl) return { ok: false, error: 'no such ledge' }
  await homes(db, now)
  const taken = (await db.query('SELECT address FROM cliff_homes WHERE plot = $1', [pl.id])).rows[0]
  if (taken) return { ok: false, error: taken.address === address ? 'this is already your home' : 'someone lives here' }
  const p = (await db.query('SELECT cliff_level FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile' }
  if (!(await pay(db, address, pl.price))) return { ok: false, error: `not enough gold — this ledge costs ${nice(pl.price)}` }
  const old = await myHome(db, address)
  if (old) await db.query('DELETE FROM cliff_homes WHERE address = $1', [address])
  const lv = lvOf(old ? old.level : p.cliff_level)
  try {
    await db.query('INSERT INTO cliff_homes (plot, address, name, level, care_at, raid_dmg, guard, guard_kind) VALUES ($1, $2, $3, $4, $5, 0, $6, $7)', [
      pl.id,
      address,
      (name || 'Builder').slice(0, 32),
      lv,
      new Date(now),
      old ? n(old.guard) : 0,
      old ? n(old.guard_kind) : 0
    ])
  } catch {
    if (pl.price > 0) await addGold(db, address, pl.price)
    return { ok: false, error: 'someone was faster — pick another ledge' }
  }
  await event(db, 'claim', pl.id, address, '', `${(name || 'Builder').slice(0, 24)} moved into ledge #${pl.id + 1}`)
  return { ok: true, moved: !!old }
}

export async function upgrade(db: Sql, address: string, now = Date.now()) {
  const h = await myHome(db, address)
  if (!h) return { ok: false, error: 'claim a ledge first' }
  const next = lvOf(h.level) + 1
  if (next >= CLIFF.houses.length || n(h.level) >= CLIFF.houses.length - 1) return { ok: false, error: 'your home is already a Temple of the Gods' }
  const cost = CLIFF.houses[next].cost
  if (!(await pay(db, address, cost))) return { ok: false, error: `not enough gold — a ${CLIFF.houses[next].name} costs ${nice(cost)}` }
  await db.query('UPDATE cliff_homes SET level = $1, care_at = $2 WHERE address = $3', [next, new Date(now), address])
  await db.query('UPDATE players SET cliff_level = $1 WHERE address = $2', [next, address])
  await event(db, 'upgrade', n(h.plot), address, '', `${h.name} built a ${CLIFF.houses[next].name}!`)
  return { ok: true, level: next }
}

export async function repair(db: Sql, address: string) {
  const h = await myHome(db, address)
  if (!h) return { ok: false, error: 'claim a ledge first' }
  const dmg = n(h.raid_dmg)
  if (dmg <= 0) return { ok: false, error: 'nothing to repair' }
  const cost = dmg * repairPerHp(n(h.level))
  if (!(await pay(db, address, cost))) return { ok: false, error: `not enough gold — repairs cost ${nice(cost)}` }
  await db.query('UPDATE cliff_homes SET raid_dmg = 0 WHERE address = $1', [address])
  return { ok: true, cost }
}

export async function buyGuard(db: Sql, address: string, kind: number) {
  const k = Math.floor(n(kind))
  const g = CLIFF.guards[k]
  if (!g) return { ok: false, error: 'unknown defence' }
  const h = await myHome(db, address)
  if (!h) return { ok: false, error: 'claim a ledge first' }
  if (n(h.guard) >= CLIFF.guardMax) return { ok: false, error: `your home already has ${CLIFF.guardMax} defences` }
  if (!(await pay(db, address, g.cost))) return { ok: false, error: `not enough gold — a ${g.name} costs ${nice(g.cost)}` }
  await db.query('UPDATE cliff_homes SET guard = $1, guard_kind = $2 WHERE address = $3', [Math.min(CLIFF.guardMax, n(h.guard) + g.charges), Math.max(n(h.guard_kind), k + 1), address])
  return { ok: true }
}

export async function buyBoots(db: Sql, address: string, tier: number) {
  const t = Math.floor(n(tier))
  const b = CLIFF.boots[t]
  if (!b || t < 1) return { ok: false, error: 'unknown boots' }
  const p = (await db.query('SELECT cliff_boots FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile' }
  if (n(p.cliff_boots) >= t) return { ok: false, error: 'you already own these (or better)' }
  if (!(await pay(db, address, b.cost))) return { ok: false, error: `not enough gold — ${b.name} cost ${nice(b.cost)}` }
  await db.query('UPDATE players SET cliff_boots = $1 WHERE address = $2', [t, address])
  return { ok: true }
}

/** standing in your home: the neglect clock restarts */
export async function visit(db: Sql, address: string, now = Date.now()) {
  const up = await db.query('UPDATE cliff_homes SET care_at = $1 WHERE address = $2', [new Date(now), address])
  return { ok: !!up.rowCount }
}

/** bring the sack home (or sell it at the base camp for half): ore → gold */
export async function deposit(db: Sql, address: string, name: string, claimed: number, camp: boolean, now = Date.now()) {
  const p = (await db.query('SELECT * FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile', accepted: 0, gold: 0 }
  const h = camp ? null : await myHome(db, address)
  if (!camp && !h) return { ok: false, error: 'claim a ledge first', accepted: 0, gold: 0 }
  const m = await miner(db, address, name)
  const since = m.since ? ms(m.since) : now
  const kit = kitOf(p, n(m.total))
  const accepted = Math.max(0, Math.min(Math.floor(n(claimed)), allowance(kit, (now - since) / 1000)))
  await db.query('UPDATE babel_miners SET since = $1, last_seen = $1 WHERE address = $2', [new Date(now), address])
  const mult = camp ? CLIFF.campMult : CLIFF.houses[lvOf(h.level)].mult
  const gold = Math.floor(accepted * mult)
  if (accepted > 0) {
    await addGold(db, address, gold)
    await db.query('UPDATE babel_miners SET total = total + $1, trips = trips + 1 WHERE address = $2', [accepted, address])
  }
  if (h) await db.query('UPDATE cliff_homes SET care_at = $1 WHERE address = $2', [new Date(now), address])
  return { ok: true, accepted, gold, mult }
}

/** smash someone's home — once a day */
export async function raid(db: Sql, address: string, name: string, plotId: number, now = Date.now()) {
  const p = (await db.query('SELECT cliff_raid_at FROM players WHERE address = $1', [address])).rows[0]
  if (!p) return { ok: false, error: 'no profile' }
  const wait = p.cliff_raid_at ? ms(p.cliff_raid_at) + CLIFF.raidCooldownH * 3600_000 - now : 0
  if (wait > 0) return { ok: false, error: `your next raid is in ${Math.ceil(wait / 3600_000)} h` }
  await homes(db, now)
  const h = (await db.query('SELECT * FROM cliff_homes WHERE plot = $1', [Math.floor(n(plotId))])).rows[0]
  if (!h) return { ok: false, error: 'nobody lives here' }
  if (h.address === address) return { ok: false, error: 'that is your own home' }
  const up = await db.query('UPDATE players SET cliff_raid_at = $1 WHERE address = $2 AND (cliff_raid_at IS NULL OR cliff_raid_at < $3)', [
    new Date(now),
    address,
    new Date(now - CLIFF.raidCooldownH * 3600_000)
  ])
  if (!up.rowCount) return { ok: false, error: 'you already raided today' }
  const who = (name || 'Someone').slice(0, 24)
  const house = CLIFF.houses[lvOf(h.level)].name
  if (n(h.guard) > 0) {
    await db.query('UPDATE cliff_homes SET guard = guard - 1 WHERE plot = $1 AND guard > 0', [h.plot])
    const kind = Math.max(1, n(h.guard_kind))
    const g = CLIFF.guards[kind - 1]
    await event(db, 'blocked', n(h.plot), address, h.address, `${who} attacked your ${house} — your ${g.name} stopped them!`)
    return { ok: true, blocked: true, launch: g.launch, guard: g.name, owner: h.name }
  }
  await db.query('UPDATE cliff_homes SET raid_dmg = raid_dmg + $1 WHERE plot = $2', [CLIFF.raidDamage, h.plot])
  const after = (await db.query('SELECT * FROM cliff_homes WHERE plot = $1', [h.plot])).rows[0]
  const hp = after ? conditionOf(after, now) : 0
  const loot = CLIFF.raidLoot[0] + CLIFF.raidLoot[1] * lvOf(h.level)
  await addGold(db, address, loot)
  await event(db, 'raid', n(h.plot), address, h.address, `${who} smashed your ${house}! (−${CLIFF.raidDamage}) — repair it and buy defences`)
  let destroyed = false
  if (after && hp <= 0) {
    await collapse(db, after, `was smashed by ${who}`)
    destroyed = true
  }
  return { ok: true, blocked: false, damage: CLIFF.raidDamage, hp: Math.round(hp), loot, destroyed, owner: h.name }
}

type Authed = (fn: (req: Request, res: Response, a: { address: string; guest: boolean; meta: any }) => Promise<unknown>) => any

export function cliffRoutes(app: Express, db: Sql, authed: Authed, getOrCreate: (db: Sql, a: string, n: string, g: boolean) => Promise<any>) {
  const nm = (req: Request) => String(req.body?.name ?? '').replace(/[^\w .\-#]/g, '').slice(0, 32)
  const full = async (a: string, extra: any = {}) => {
    const p = (await db.query('SELECT * FROM players WHERE address = $1', [a])).rows[0]
    const m = (await db.query('SELECT * FROM babel_miners WHERE address = $1', [a])).rows[0]
    return { ...extra, kit: kitOf(p, n(m?.total)), miner: meOf(m), bank: n(p?.bank), ...(await cliffState(db, a)) }
  }
  const noGuest = (res: Response, what: string) => res.status(403).json({ ok: false, error: `connect a wallet to ${what}` })
  app.get('/api/cliff', async (_req, res, next) => {
    try {
      res.json({ ok: true, ...(await cliffState(db)) })
    } catch (e) {
      next(e)
    }
  })
  app.post(
    '/api/cliff/enter',
    authed(async (req, res, a) => {
      const p = await getOrCreate(db, a.address, nm(req), a.guest)
      const m = await miner(db, a.address, nm(req) || p.name)
      const now = Date.now()
      const away = !m.last_seen || now - ms(m.last_seen) > 120_000
      if (away || !m.since) await db.query('UPDATE babel_miners SET since = $1 WHERE address = $2', [new Date(now), a.address])
      await db.query('UPDATE babel_miners SET last_seen = $1 WHERE address = $2', [new Date(now), a.address])
      if (nm(req)) await db.query('UPDATE cliff_homes SET name = $1 WHERE address = $2', [nm(req), a.address])
      res.json({ ok: true, guest: a.guest, ...(await full(a.address)) })
    })
  )
  app.post(
    '/api/cliff/state',
    authed(async (_req, res, a) => {
      res.json({ ok: true, ...(await cliffState(db, a.address)) })
    })
  )
  const act = (path: string, what: string, fn: (req: Request, a: { address: string }, name: string) => Promise<any>) =>
    app.post(
      path,
      authed(async (req, res, a) => {
        if (a.guest) return noGuest(res, what)
        const p = await getOrCreate(db, a.address, nm(req), a.guest)
        const r = await fn(req, a, nm(req) || p.name)
        res.status(r.ok ? 200 : 400).json(await full(a.address, r))
      })
    )
  act('/api/cliff/claim', 'own a home', (req, a, name) => claim(db, a.address, name, n(req.body?.plot)))
  act('/api/cliff/upgrade', 'build', (_req, a) => upgrade(db, a.address))
  act('/api/cliff/repair', 'repair', (_req, a) => repair(db, a.address))
  act('/api/cliff/guard', 'buy defences', (req, a) => buyGuard(db, a.address, n(req.body?.kind)))
  act('/api/cliff/boots', 'buy boots', (req, a) => buyBoots(db, a.address, n(req.body?.tier)))
  act('/api/cliff/tool', 'buy machines', (req, a) => buyTool(db, a.address, n(req.body?.tier)))
  act('/api/cliff/visit', 'own a home', (_req, a) => visit(db, a.address))
  act('/api/cliff/deposit', 'save your gold', (req, a, name) => deposit(db, a.address, name, n(req.body?.amount), !!req.body?.camp))
  act('/api/cliff/raid', 'raid', (req, a, name) => raid(db, a.address, name, n(req.body?.plot)))
}
void TOOLS
