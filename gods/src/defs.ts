// WOW BUILDING BREAKER — shared numbers (must match server/src/bb.ts)
export const API_URL = 'https://wow-survivors-api.onrender.com'
/** the WOW Nightswarm castle (main scene), for the portal home */
export const CASTLE = { x: -106, y: 76 }

export const BB = { swords: 21, minFloorSec: 0.1, minBuildingSec: 5 }
const sig = (v: number) => {
  const p = Math.pow(10, Math.max(0, Math.floor(Math.log10(v)) - 2))
  return Math.round(v / p) * p
}
/** 100,000 → 100,000,000 gold in 20 steps */
export const swordPrice = (k: number) => (k <= 0 ? 0 : k >= 20 ? 100_000_000 : sig(100_000 * Math.pow(1000, (k - 1) / 19)))
export const floorGold = (stage: number) => Math.round(250 * Math.pow(1.17, Math.max(0, stage - 1)))
export const buildingGold = (stage: number) => floorGold(stage) * 8
/** floor toughness grows with the stage at the same rate as the gold */
// early stages are a breeze (stage 1: one slash per floor with the starter sword), then it climbs
export const floorHp = (stage: number, type: number) => {
  const s = Math.max(1, stage)
  const base = s <= 5 ? 0.7 * Math.pow(1.36, s - 1) : 0.7 * Math.pow(1.36, 4) * Math.pow(1.17, s - 5)
  return base * [1, 1.05, 1.1, 1.15, 1.2][type % 5]
}

/** what a sword does */
export function swordStats(k: number) {
  return {
    power: Math.pow(1.6, k),
    reach: 1.8 + 0.06 * k,
    cooldown: Math.max(0.08, 0.15 - 0.0035 * k)
  }
}
export const JUMP = 7.5          // metres, for everyone
export const GUARDS = 3

export const fmt = (n: number) => {
  const v = Math.floor(n)
  if (v >= 1e9) return (v / 1e9).toFixed(1) + 'B'
  if (v >= 1e6) return (v / 1e6).toFixed(v >= 1e7 ? 0 : 1) + 'M'
  if (v >= 1e4) return (v / 1e3).toFixed(v >= 1e5 ? 0 : 1) + 'K'
  return v.toLocaleString()
}
