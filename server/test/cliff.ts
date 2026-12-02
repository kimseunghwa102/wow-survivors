// The Cliff Village: claim / move, upgrade, deposit (home vs camp), neglect + collapse, raids vs defences, repair, boots, routes.
import { newDb } from 'pg-mem'
import type { AddressInfo } from 'net'
import { createApp, devAuth } from '../src/app'
import { migrate, getOrCreate } from '../src/db'
import { CLIFF, claim, upgrade, deposit, raid, repair, buyGuard, buyBoots, cliffState, conditionOf, homes, visit } from '../src/cliff'
import { CLIFF_PLOTS } from '../src/cliff_plots'
import { miner } from '../src/babel'

const assert = (c: any, m: string) => {
  if (!c) throw new Error('FAIL: ' + m)
  console.log('  ✓', m)
}
const DAY = 86_400_000

async function main() {
  console.log('cliff: numbers')
  assert(CLIFF_PLOTS.length >= 30, `${CLIFF_PLOTS.length} ledges on the cliff`)
  assert(CLIFF_PLOTS.filter((p) => p.price === 0).length >= 4, 'a few free ledges at the bottom')
  assert(CLIFF_PLOTS.filter((p) => p.summit).length >= 4 && CLIFF_PLOTS.every((p, i) => p.id === i), 'a crown ledge on every summit, ids in order')
  const now0 = Date.now()
  assert(conditionOf({ care_at: new Date(now0), raid_dmg: 0 }, now0) === 100, 'fresh home 100%')
  assert(Math.round(conditionOf({ care_at: new Date(now0 - 2 * DAY), raid_dmg: 0 }, now0)) === 60, '2 days neglected → 60%')
  assert(conditionOf({ care_at: new Date(now0 - 5 * DAY), raid_dmg: 0 }, now0) === 0, '5 days neglected → gone')

  console.log('cliff: db')
  const db = new (newDb().adapters.createPg().Pool)()
  await migrate(db)
  const A = '0x' + 'a1'.repeat(20)
  const Bb = '0x' + 'b2'.repeat(20)
  const Cc = '0x' + 'c3'.repeat(20)
  for (const [a, nme] of [[A, 'Alice'], [Bb, 'Bob'], [Cc, 'Cara']]) {
    await getOrCreate(db, a, nme, false)
    await db.query('UPDATE players SET bank = 100000000 WHERE address = $1', [a])
  }
  let now = Date.now()
  const free = CLIFF_PLOTS.find((p) => p.price === 0)!
  const pricey = CLIFF_PLOTS.find((p) => p.price >= 20_000)!
  const r1 = await claim(db, A, 'Alice', free.id, now)
  assert(r1.ok && !r1.moved, 'Alice claims a free ledge')
  assert(!(await claim(db, Bb, 'Bob', free.id, now)).ok, 'Bob cannot take an occupied ledge')
  const bank0 = Number((await db.query('SELECT bank FROM players WHERE address = $1', [A])).rows[0].bank)
  const mv = await claim(db, A, 'Alice', pricey.id, now)
  const bank1 = Number((await db.query('SELECT bank FROM players WHERE address = $1', [A])).rows[0].bank)
  assert(mv.ok && mv.moved && bank0 - bank1 === pricey.price, `Alice moves up for ${pricey.price} gold (the old ledge is free again)`)
  assert((await claim(db, Bb, 'Bob', free.id, now)).ok, 'Bob takes the free ledge')
  // upgrade
  for (let i = 1; i <= 3; i++) assert((await upgrade(db, A, now)).ok, `Alice builds level ${i}`)
  const st = await cliffState(db, A, now)
  assert(st.me.level === 3 && st.plots.find((p: any) => p.mine)?.level === 3, 'state shows her Log Cabin')
  // deposit: the budget is time-capped, the house multiplies
  await miner(db, A, 'Alice')
  await db.query('UPDATE babel_miners SET since = $1 WHERE address = $2', [new Date(now - 3600e3), A])
  const d = await deposit(db, A, 'Alice', 30, false, now)
  assert(d.ok && d.accepted === 30 && d.gold === Math.floor(30 * CLIFF.houses[3].mult), `30 ore at a Log Cabin → ${d.gold} gold`)
  await db.query('UPDATE babel_miners SET since = $1 WHERE address = $2', [new Date(now - 3600e3), Cc])
  await miner(db, Cc, 'Cara')
  await db.query('UPDATE babel_miners SET since = $1 WHERE address = $2', [new Date(now - 3600e3), Cc])
  assert(!(await deposit(db, Cc, 'Cara', 30, false, now)).ok, 'no home → cannot stash at home')
  const camp = await deposit(db, Cc, 'Cara', 30, true, now)
  assert(camp.ok && camp.gold === 15, 'the base camp pays half')
  // raids
  const ra = await raid(db, Bb, 'Bob', pricey.id, now)
  assert(ra.ok && !ra.blocked && ra.damage === 25 && ra.loot! > 0, `Bob smashes Alice's cabin (loot ${ra.loot})`)
  assert(!(await raid(db, Bb, 'Bob', pricey.id, now + 1000)).ok, 'only one raid a day')
  assert(!(await raid(db, A, 'Alice', pricey.id, now)).ok, 'no raiding your own home')
  const st2 = await cliffState(db, A, now)
  assert(st2.me.hp === 75 && st2.me.news.some((e: any) => e.kind === 'raid'), 'Alice sees the damage + the news')
  // defences
  assert((await buyGuard(db, A, 1)).ok, 'Alice buys a Spike Trap (2 charges)')
  const rb = await raid(db, Cc, 'Cara', pricey.id, now)
  assert(rb.ok && rb.blocked && rb.launch, 'the trap blocks Cara and throws her off')
  const rr = await repair(db, A)
  assert(rr.ok && rr.cost! > 0 && (await cliffState(db, A, now)).me.hp === 100, `repairs cost ${rr.cost} gold`)
  // neglect: 3 days → 40 %, a visit heals the neglect
  now += 3 * DAY
  assert((await cliffState(db, A, now)).me.hp === 40, '3 days away → 40%')
  await visit(db, A, now)
  assert((await cliffState(db, A, now)).me.hp === 100, 'coming home stops the rot')
  // collapse: Bob away 5 days → his shack is gone, the ledge is free, he salvages one level less
  await upgrade(db, Bb, now)
  await db.query('UPDATE cliff_homes SET care_at = $1 WHERE address = $2', [new Date(now - 5 * DAY - 1000), Bb])
  await homes(db, now)
  const st3 = await cliffState(db, Bb, now)
  assert(st3.me.plot === -1 && st3.me.level === 0 && !st3.plots.some((p: any) => p.id === free.id), 'Bob neglected his home for 5 days: it collapsed, the ledge is free')
  // raids can finish off a weak house
  now += DAY + 1000
  await db.query('UPDATE cliff_homes SET raid_dmg = 60, guard = 0 WHERE address = $1', [A])
  const kill = await raid(db, Bb, 'Bob', pricey.id, now)
  assert(kill.ok && kill.destroyed, 'a raid finishes off a home at 20%')
  assert((await cliffState(db, A, now)).me.level === 2, 'Alice salvages level 2 from the rubble')
  // boots
  assert((await buyBoots(db, A, 2)).ok && !(await buyBoots(db, A, 1)).ok, 'boots: buy Spring Boots, no downgrade')

  console.log('cliff: routes')
  const app = createApp(db as any, devAuth)
  const server = app.listen(0)
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
  const post = async (path: string, body: any) => {
    const r = await fetch(base + path, { method: 'POST', headers: { 'content-type': 'application/json', 'x-dev-address': '0x' + 'd4'.repeat(20) }, body: JSON.stringify(body) })
    return { status: r.status, json: (await r.json()) as any }
  }
  const e = await post('/api/cliff/enter', { name: 'Dan' })
  assert(e.status === 200 && e.json.kit.cap === 40 && e.json.me.plot === -1 && Array.isArray(e.json.plots), 'enter: kit + village state')
  const free2 = CLIFF_PLOTS.find((p) => p.price === 0 && !e.json.plots.some((q: any) => q.id === p.id))!
  const c = await post('/api/cliff/claim', { name: 'Dan', plot: free2.id })
  assert(c.status === 200 && c.json.me.plot === free2.id, 'claim route')
  const u = await post('/api/cliff/upgrade', { name: 'Dan' })
  assert(u.status === 400 && /not enough gold/.test(u.json.error), 'upgrade route needs gold')
  const pub = await (await fetch(base + '/api/cliff')).json()
  assert(pub.ok && pub.plots.length >= 1 && pub.total === CLIFF_PLOTS.length, 'public village state')
  server.close()
  console.log('\nCLIFF PASSED')
  process.exit(0)
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
