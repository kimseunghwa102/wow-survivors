// Sky Aces: take off, rewards capped by flight time, upgrades, routes.
import { newDb } from 'pg-mem'
import type { AddressInfo } from 'net'
import { createApp, devAuth } from '../src/app'
import { migrate, getOrCreate } from '../src/db'
import { SKY, takeoff, reward, upgrade, upCost, skyTop } from '../src/sky'

const assert = (c: any, m: string) => {
  if (!c) throw new Error('FAIL: ' + m)
  console.log('  ✓', m)
}

async function main() {
  const db = new (newDb().adapters.createPg().Pool)()
  await migrate(db)
  const A = '0x' + 'a1'.repeat(20)
  await getOrCreate(db, A, 'Ace', false)
  const now = Date.now()
  assert(!(await reward(db, A, { kills: 5, wave: 1 }, now)).ok, 'no reward before take-off')
  await takeoff(db, A, now)
  const r1 = await reward(db, A, { kills: 1000, boss: 0, waves: 50, wave: 3 }, now + 12_000)
  assert(r1.ok && r1.kills === Math.floor(12 / SKY.minKillSec) + 1, `kills capped by time (${r1.kills})`)
  const expect = r1.kills * (SKY.droneGold[0] + SKY.droneGold[1] * 3) + 2 * SKY.waveGold * 3
  assert(r1.gold === expect, `gold ${r1.gold} = kills + 2 waves`)
  const r2 = await reward(db, A, { kills: 2, boss: 1, waves: 1, wave: 5, wingman: true }, now + 40_000)
  assert(r2.gold === Math.floor((1 * (10 + 10) + 1 * (200 + 100) + 15 * 5) * 1.25), `boss + wingman ×1.25 → ${r2.gold}`)
  const bank = Number((await db.query('SELECT bank FROM players WHERE address = $1', [A])).rows[0].bank)
  assert(bank === r1.gold + r2.gold, 'gold banked')
  const u = await upgrade(db, A, 'engine')
  const bank2 = Number((await db.query('SELECT bank FROM players WHERE address = $1', [A])).rows[0].bank)
  assert(u.ok && u.level === 1 && bank - bank2 === upCost(0), 'engine upgrade 1')
  assert(!(await upgrade(db, A, 'rocket')).ok, 'unknown stat refused')
  await db.query('UPDATE players SET bank = 0 WHERE address = $1', [A])
  assert(!(await upgrade(db, A, 'guns')).ok, 'no gold, no upgrade')
  const top = await skyTop(db)
  assert(top.length === 1 && top[0].wave === 5, 'leaderboard: best wave 5')

  const app = createApp(db as any, devAuth)
  const server = app.listen(0)
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
  const post = async (path: string, body: any) => {
    const r = await fetch(base + path, { method: 'POST', headers: { 'content-type': 'application/json', 'x-dev-address': '0x' + 'd4'.repeat(20) }, body: JSON.stringify(body) })
    return { status: r.status, json: (await r.json()) as any }
  }
  const e = await post('/api/sky/enter', { name: 'Dan' })
  assert(e.status === 200 && e.json.ups.engine === 0 && Array.isArray(e.json.top), 'enter route')
  await post('/api/sky/takeoff', { name: 'Dan' })
  const rw = await post('/api/sky/reward', { name: 'Dan', kills: 1, wave: 1 })
  assert(rw.status === 200 && rw.json.gold === 12 && rw.json.bank === 12, 'reward route')
  const up = await post('/api/sky/upgrade', { name: 'Dan', stat: 'engine' })
  assert(up.status === 400 && /not enough gold/.test(up.json.error), 'upgrade route needs gold')
  server.close()
  console.log('\nSKY PASSED')
  process.exit(0)
}
main().catch((e) => {
  console.error(e)
  process.exit(1)
})
