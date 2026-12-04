// WOW SKY ACES — shared numbers (must match server/src/sky.ts SKY)
export const API_URL = 'https://wow-survivors-api.onrender.com'
/** the WOW Nightswarm castle (main scene), for the portal home */
export const CASTLE = { x: -106, y: 76 }

export const STATS = ['engine', 'guns', 'missile', 'armor', 'lock'] as const
export type Stat = (typeof STATS)[number]
export type Ups = Record<Stat, number>
export const SKY = {
  maxLevel: 20,
  costBase: 200,
  costGrowth: 1.45,
  droneGold: [10, 2] as [number, number],
  bossGold: [200, 20] as [number, number],
  waveGold: 15,
  wingmanMult: 1.25
}
export const upCost = (lv: number) => Math.round(SKY.costBase * Math.pow(SKY.costGrowth, lv))
export const ZERO: Ups = { engine: 0, guns: 0, missile: 0, armor: 0, lock: 0 }

/** what the upgrades do */
export function statsOf(u: Ups) {
  return {
    speed: 5.5 + 0.18 * u.engine,   // the world is a miniature (metres are half-size)
    boost: 1.65,
    turn: 78 + 2.6 * u.engine,
    gunDmg: 4 + 0.9 * u.guns,
    gunRange: 14 + 0.35 * u.guns,
    gunRate: 8 + 0.2 * u.guns,
    missiles: 2 + Math.floor(u.missile / 4),
    reload: Math.max(2, 5 - 0.15 * u.missile),
    missileDmg: 60 + 9 * u.missile,
    hp: 100 + 15 * u.armor,
    lockTime: Math.max(0.3, 0.9 - 0.03 * u.lock),
    lockCone: 30 + u.lock,
    lockRange: 22 + 0.5 * u.lock
  }
}
/** the plane evolves with the sum of all upgrade levels */
export const TIER_AT = [0, 10, 25, 45, 70]
export const tierOf = (u: Ups) => {
  const s = STATS.reduce((a, k) => a + u[k], 0)
  let t = 0
  for (let i = 0; i < TIER_AT.length; i++) if (s >= TIER_AT[i]) t = i
  return t
}
export const totalLv = (u: Ups) => STATS.reduce((a, k) => a + u[k], 0)

export const fmt = (n: number) => {
  const v = Math.floor(n)
  if (v >= 1e9) return (v / 1e9).toFixed(1) + 'B'
  if (v >= 1e6) return (v / 1e6).toFixed(1) + 'M'
  if (v >= 1e4) return (v / 1e3).toFixed(1) + 'K'
  return v.toLocaleString()
}
