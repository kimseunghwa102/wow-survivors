// Tower of Babel: budget, bag cap, gold payout, tiers, routes (dev auth).
import { newDb } from 'pg-mem'
import type { AddressInfo } from 'net'
import { createApp, devAuth } from '../src/app'
import { migrate, getOrCreate } from '../src/db'
import { BABEL, towerOf, bagCap, bagTier, babelEnter, babelDeposit, babelEaten, babelState, kitOf, allowance } from '../src/babel'

const assert = (c: any, m: string) => {
  if (!c) throw new Error('FAIL: ' + m)
  console.log('  ✓', m)
}

async function main() {
  console.log('babel: numbers')
  assert(bagCap(1) === 30 && bagCap(11111) > bagCap(1111) && bagCap(1111) > bagCap(100), `bag grows with level (Lv1 ${bagCap(1)}, Lv100 ${bagCap(100)}, Lv1111 ${bagCap(1111)}, Lv11111 ${bagCap(11111)})`)
  assert(bagTier(1) === 0 && bagTier(1111) === 7 && bagTier(99999) === 10, 'bag tiers by level')
  assert(BABEL.tierShare.reduce((a, b) => a + b, 0) === 100, 'tower shares add up to 100%')
  const t0 = towerOf(0)
  assert(t0.tier === 0 && t0.floor === 0, 'starts as the Crumbling Tower at floor 0')
  const t1 = towerOf(BABEL.total * 0.02)
  assert(t1.tier === 1 && t1.floor === 10, 'first 2% finishes the crumbling tower → Clay Tower, 10 floors')
  const tEnd = towerOf(BABEL.total)
  assert(tEnd.tier === 10 && tEnd.floor === 110 && tEnd.done, 'the Tower of God stands at 110 floors')
  // the 10-year solo pace: Lv 100, Flame Sword, 2 h a day, 20 s round trips
  const k = kitOf({ armory: 3, best_level: 100 })
  const fill = k.cap / k.rate
  const eff = (k.rate * fill) / (fill + 20)
  const years = BABEL.total / (eff * 7200) / 365
  assert(years > 8 && years < 13, `one reference hunter needs ~${years.toFixed(1)} years`)
  assert(allowance(k, 10) === Math.floor(k.rate * BABEL.slack * 10) && allowance(k, 1e6) === k.cap, 'budget = rate × time, capped by the bag')

  console.log('babel: db')
  const db = new (newDb().adapters.createPg().Pool)()
  await migrate(db)
  const A = '0x' + 'a1'.repeat(20)
  await getOrCreate(db, A, 'Alice', false)
  await db.query('UPDATE players SET armory = 3, best_level = 100, bank = 0 WHERE address = $1', [A])
  const now = Date.now()
  await babelEnter(db, A, 'Alice', now)
  const early = await babelDeposit(db, A, 'Alice', 10_000, now + 1000)
  assert(early.accepted === Math.floor(2.6 * BABEL.slack * 1), `1 s of mining → only ${early.accepted} ₿ accepted`)
  const full = await babelDeposit(db, A, 'Alice', 10_000, now + 1000 + 3600e3)
  assert(full.accepted === bagCap(100), `an hour later the bag cap holds (${full.accepted})`)
  const bank = Number((await db.query('SELECT bank FROM players WHERE address = $1', [A])).rows[0].bank)
  assert(bank === early.accepted + full.accepted, 'offered ₿ is paid into the Nightswarm gold bank 1:1')
  await babelEaten(db, A, now + 3601e3 + 60e3)
  const after = await babelDeposit(db, A, 'Alice', 100, now + 3601e3 + 60e3 + 1)
  assert(after.accepted === 0, 'eaten by the god → the bag is gone')
  const st = await babelState(db, now + 3601e3 + 70e3)
  assert(st.tower.total === early.accepted + full.accepted && st.top[0].n === 'Alice' && st.builders === 1, 'tower total + top builders')

  console.log('babel: routes')
  const app = createApp(db, devAuth)
  const server = app.listen(0)
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
  const B = '0x' + 'b2'.repeat(20)
  const post = async (path: string, body: any) => {
    const r = await fetch(base + path, { method: 'POST', headers: { 'content-type': 'application/json', 'x-dev-address': B }, body: JSON.stringify(body) })
    return { status: r.status, json: (await r.json()) as any }
  }
  const e = await post('/api/babel/enter', { name: 'Bob' })
  assert(e.status === 200 && e.json.kit.cap === 30 && e.json.kit.rate === 1 && e.json.tower.tier === 0, 'enter: new hunter gets fists + Tattered Sack')
  await new Promise((r) => setTimeout(r, 1200))
  const d = await post('/api/babel/deposit', { name: 'Bob', amount: 999 })
  assert(d.status === 200 && d.json.accepted >= 1 && d.json.accepted <= 2 && d.json.bank === d.json.accepted, `deposit route clamps (${d.json.accepted})`)
  const pub = await (await fetch(base + '/api/babel')).json()
  assert(pub.ok && pub.top.length === 2, 'public tower state')
  server.close()
  console.log('\nBABEL PASSED')
  process.exit(0)
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
