// Tower of Babel: stage sizes, budget, gold payout, stage bonus, the Judgment + new era, treasure, routes (dev auth).
import { newDb } from 'pg-mem'
import type { AddressInfo } from 'net'
import { createApp, devAuth } from '../src/app'
import { migrate, getOrCreate } from '../src/db'
import { BABEL, towerOf, tierSize, eraGoal, bagCap, bagTier, babelEnter, babelDeposit, babelEaten, babelState, babelTreasure, kitOf, allowance, rankOf } from '../src/babel'

const assert = (c: any, m: string) => {
  if (!c) throw new Error('FAIL: ' + m)
  console.log('  ✓', m)
}

async function main() {
  console.log('babel: numbers')
  assert(bagCap(1) === 30 && bagCap(11111) > bagCap(1111) && bagCap(1111) > bagCap(100), `bag grows with level (Lv1 ${bagCap(1)}, Lv100 ${bagCap(100)}, Lv1111 ${bagCap(1111)})`)
  assert(bagTier(1) === 0 && bagTier(1111) === 7 && bagTier(99999) === 10, 'bag tiers by level')
  assert(rankOf(0) === 0 && rankOf(2000) === 1 && rankOf(2e6) === 7, 'mason ranks')
  const t0 = towerOf(0)
  assert(t0.tier === 0 && t0.floor === 0 && t0.toFloor === tierSize(1, 0) / 10, 'starts as the Crumbling Tower at floor 0')
  const t1 = towerOf(tierSize(1, 0))
  assert(t1.tier === 1 && t1.floor === 10, 'stage 1 finished → Clay Tower, 10 floors')
  assert(towerOf(eraGoal(1)).done && towerOf(eraGoal(1)).floor === 110, 'the Tower of God stands at 110 floors')
  assert(eraGoal(2) > eraGoal(1) * 1.49, 'era 2 is 1.5× bigger')
  // ~1 h per stage for a builder with a Pickaxe (rank 2 sack): nuggets ×1.36, ~40 s climbing per trip
  const k = kitOf({ babel_tool: 1 }, 10_000)
  const rate = k.rate * (1 + k.rankBonus) * 1.36
  const eff = k.cap / (k.cap / rate + 40)
  const minutes = tierSize(1, 0) / eff / 60
  assert(minutes > 45 && minutes < 80, `one reference hunter finishes stage 1 in ~${minutes.toFixed(0)} min`)
  assert(allowance(k, 1e6) === k.cap, 'budget capped by the bag')

  console.log('babel: db')
  const db = new (newDb().adapters.createPg().Pool)()
  await migrate(db)
  const A = '0x' + 'a1'.repeat(20)
  await getOrCreate(db, A, 'Alice', false)
  await db.query('UPDATE players SET babel_tool = 4, bank = 0 WHERE address = $1', [A])
  let now = Date.now()
  await babelEnter(db, A, 'Alice', now)
  await db.query('UPDATE babel_miners SET total = 2000000 WHERE address = $1', [A])
  const early = await babelDeposit(db, A, 'Alice', 1e9, now + 1000)
  assert(early.accepted === Math.floor(8 * 1.25 * BABEL.multCap), `1 s of mining → only ${early.accepted} accepted`)
  const bank0 = Number((await db.query('SELECT bank FROM players WHERE address = $1', [A])).rows[0].bank)
  assert(bank0 === early.accepted, 'offered BTC is paid into the gold bank 1:1')
  await babelEaten(db, A, now + 2000)
  assert((await babelDeposit(db, A, 'Alice', 100, now + 2001)).accepted === 0, 'eaten by the god → the bag is gone')
  // fill stage 1 in big trips
  let tierUps = 0
  let bonusSeen = 0
  now += 5000
  for (let i = 0; i < 1000 && !(await babelState(db, now)).judgment; i++) {
    now += 3600e3
    const r = await babelDeposit(db, A, 'Alice', 1e9, now)
    if (r.tierUp) {
      tierUps++
      bonusSeen += r.bonus
    }
  }
  const st = await babelState(db, now, A)
  assert(tierUps === 11 && bonusSeen > 0, `11 stages finished (stage bonuses paid: ${bonusSeen} gold)`)
  assert(st.judgment > 0 && st.tower.done && st.era === 1, `THE JUDGMENT is on (${st.judgment}s)`)
  const during = await babelDeposit(db, A, 'Alice', 1e9, now + 60e3)
  assert(during.accepted > 0 && during.smite, 'offerings during the Judgment still pay gold')
  const c1 = await babelTreasure(db, A, now + 61e3, () => 0.5)
  assert(c1.ok && c1.gold === 900 && c1.left === BABEL.chests - 1, 'a treasure chest from the rubble')
  for (let i = 0; i < BABEL.chests; i++) await babelTreasure(db, A, now + 62e3)
  assert(!(await babelTreasure(db, A, now + 63e3)).ok, `only ${BABEL.chests} chests per hunter`)
  const after = await babelState(db, now + BABEL.judgmentSec * 1000 + 1000)
  assert(after.era === 2 && after.tower.total === 0 && after.judgment === 0 && after.lastEra?.top === 'Alice', 'the rubble settles → ERA 2 starts from floor 0')
  assert(!(await babelTreasure(db, A, now + BABEL.judgmentSec * 1000 + 2000)).ok, 'no treasure outside a Judgment')

  console.log('babel: miner\'s shop')
  const { buyTool, TOOLS } = await import('../src/babel')
  const C = '0x' + 'c3'.repeat(20)
  await getOrCreate(db, C, 'Cara', false)
  await db.query('UPDATE players SET bank = 150000 WHERE address = $1', [C])
  assert(!(await buyTool(db, C, 2)).ok, 'cannot afford the Electric Drill')
  assert((await buyTool(db, C, 1)).ok, 'bought the Pickaxe')
  const pc = (await db.query('SELECT bank, babel_tool, armory, best_level FROM players WHERE address = $1', [C])).rows[0]
  assert(Number(pc.bank) === 50000 && Number(pc.babel_tool) === 1, `gold paid, machine kept (${pc.bank}, ${pc.babel_tool})`)
  assert(!(await buyTool(db, C, 1)).ok, 'cannot buy the same machine twice')
  assert(kitOf(pc).rate === TOOLS[1].mult, 'mining speed = your machine (independent from Nightswarm)')

  console.log('babel: many hands')
  const D = '0x' + 'd4'.repeat(20)
  await getOrCreate(db, D, 'Dan', false)
  const t0h = Date.now() + 10 * 86400e3
  await babelEnter(db, C, 'Cara', t0h)
  await babelEnter(db, D, 'Dan', t0h)
  const solo = await babelDeposit(db, C, 'Cara', 10, t0h + 100e3)
  const pair = await babelDeposit(db, D, 'Dan', 10, t0h + 110e3)
  assert(solo.hands === 0 && pair.hands === 1 && pair.built === Math.floor(pair.accepted * 1.25), `delivering together: ×${pair.handsMult} (${pair.built} stones for ${pair.accepted} BTC)`)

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
  assert(e.status === 200 && e.json.kit.cap === 40 && e.json.kit.rate === 1 && e.json.kit.rank === 0 && e.json.era === 2, 'enter: a new builder gets bare hands + a 40 BTC sack, era 2')
  await new Promise((r) => setTimeout(r, 1200))
  const d = await post('/api/babel/deposit', { name: 'Bob', amount: 999 })
  assert(d.status === 200 && d.json.accepted >= 1 && d.json.accepted <= 3 && d.json.mine.era === d.json.built, `deposit route clamps (${d.json.accepted}) and counts my era share`)
  const pub = await (await fetch(base + '/api/babel')).json()
  assert(pub.ok && pub.top.length >= 1 && pub.tower.toFloor > 0, 'public tower state')
  // a tower that is already complete without a judgment (retuned sizes) gets judged on the next read
  const st0 = await babelState(db)
  await db.query('UPDATE babel_tower SET total = $1, judgment_until = NULL WHERE id = 1', [eraGoal(st0.era) + 5])
  const st1 = await babelState(db)
  assert(st1.judgment > 0, `stuck finished tower is judged (${st1.judgment})`)
  server.close()
  console.log('\nBABEL PASSED')
  process.exit(0)
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
