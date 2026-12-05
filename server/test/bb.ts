// Building Breaker: gold by stage, caps by time and stage, the 20-sword shop, routes.
import { newDb } from 'pg-mem'
import type { AddressInfo } from 'net'
import { createApp, devAuth } from '../src/app'
import { migrate, getOrCreate } from '../src/db'
import { start, reward, buy, swordPrice, floorGold, buildingGold, bbTop, knockout } from '../src/bb'

const assert = (c: any, m: string) => {
  if (!c) throw new Error('FAIL: ' + m)
  console.log('  ✓', m)
}

async function main() {
  assert(swordPrice(0) === 0 && swordPrice(1) === 100_000 && swordPrice(20) === 100_000_000, 'prices 0 / 100k / 100M')
  let ok = true
  for (let k = 2; k <= 20; k++) ok = ok && swordPrice(k) > swordPrice(k - 1)
  assert(ok, 'prices climb: ' + [1, 5, 10, 15, 20].map((k) => swordPrice(k).toLocaleString('en-US')).join(' / '))
  const db = new (newDb().adapters.createPg().Pool)()
  await migrate(db)
  const A = '0x' + 'b2'.repeat(20)
  await getOrCreate(db, A, 'Breaker', false)
  const now = Date.now()
  assert(!(await reward(db, A, { floors: 3, stage: 1 }, now)).ok, 'no reward before start')
  await start(db, A, now)
  const r1 = await reward(db, A, { floors: 999, buildings: 50, stage: 40 }, now + 3000)
  assert(r1.floors === Math.floor(3 / 0.1) + 1, `floors capped by time (${r1.floors})`)
  assert(r1.buildings === 1 && r1.stage === 2, `buildings capped (${r1.buildings}), stage climbs one per building (${r1.stage})`)
  assert(r1.gold === r1.floors * floorGold(1) + buildingGold(1), `gold ${r1.gold}`)
  const r2 = await reward(db, A, { floors: 5, buildings: 1, stage: 3 }, now + 9000)
  assert(r2.stage === 3 && r2.gold === 5 * floorGold(2) + buildingGold(2), `stage 3, gold ${r2.gold}`)
  assert(!(await buy(db, A, 2)).ok, 'swords in order')
  assert(!(await buy(db, A, 1)).ok, 'not enough gold')
  await db.query('UPDATE players SET bank = 250000 WHERE address = $1', [A])
  const b = await buy(db, A, 1)
  const bank = Number((await db.query('SELECT bank FROM players WHERE address = $1', [A])).rows[0].bank)
  assert(b.ok && bank === 150000, 'bought sword 1 for 100,000')
  assert(!(await buy(db, A, 1)).ok, 'already owned')
  const top = await bbTop(db)
  assert(top.length === 1 && top[0].stage === 3 && top[0].sword === 1, 'leaderboard')

  const app = createApp(db as any, devAuth)
  const server = app.listen(0)
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
  const post = async (path: string, body: any) => {
    const r = await fetch(base + path, { method: 'POST', headers: { 'content-type': 'application/json', 'x-dev-address': '0x' + 'e5'.repeat(20) }, body: JSON.stringify(body) })
    return { status: r.status, json: (await r.json()) as any }
  }
  const e = await post('/api/bb/enter', { name: 'Eve' })
  assert(e.status === 200 && e.json.sword === 0 && Array.isArray(e.json.top), 'enter route')
  await post('/api/bb/start', { name: 'Eve' })
  const rw = await post('/api/bb/reward', { name: 'Eve', floors: 1, buildings: 0, stage: 1 })
  assert(rw.status === 200 && rw.json.gold === floorGold(1) && rw.json.bank === floorGold(1), 'reward route')
  // duels: 5 % of the loser's gold to the winner, once per 20 s
  const L = '0x' + 'c3'.repeat(20)
  const Wn = '0x' + 'd4'.repeat(20)
  await getOrCreate(db, L, 'Loser', false)
  await getOrCreate(db, Wn, 'Winner', false)
  await db.query('UPDATE players SET bank = 1000000 WHERE address = $1', [L])
  await db.query('UPDATE players SET bank = 0 WHERE address = $1', [Wn])
  const k1 = await knockout(db, L, Wn, 1_000_000)
  assert(k1.ok && k1.lost === 50000, `ko takes 5% (${k1.lost})`)
  const k2 = await knockout(db, L, Wn, 1_005_000)
  assert(k2.lost === 0, 'ko cooldown')
  const wb = (await db.query('SELECT bank FROM players WHERE address = $1', [Wn])).rows[0]
  assert(Number(wb.bank) === 50000, 'winner gets the gold')
  assert(!(await knockout(db, L, L, 2_000_000)).ok, 'no self ko')
  const by = await post('/api/bb/buy', { name: 'Eve', sword: 1 })
  assert(by.status === 400 && /not enough gold/.test(by.json.error), 'buy route needs gold')
  server.close()
  console.log('\nBB PASSED')
  process.exit(0)
}
main().catch((e) => {
  console.error(e)
  process.exit(1)
})
