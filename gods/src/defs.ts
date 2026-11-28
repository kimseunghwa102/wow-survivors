// Shared numbers for WOW — LAND OF THE GODS. BABEL / BAGS / TOWERS must match server/src/babel.ts,
// ARMORY mirrors the castle (src/game/defs.ts).
export const API_URL: string = (globalThis as any).__WOW_API__ ?? 'https://wow-survivors-api.onrender.com'
/** WOW Nightswarm, where hunters level up (and where the god throws you) */
export const CASTLE = { x: -106, y: 76 }

export type ArmoryDef = { name: string; color: string; range: number; cd: number; model: string; gun?: boolean }
export const ARMORY: ArmoryDef[] = [
  { name: 'Bare Fists', color: '#E8E2FF', range: 2.1, cd: 0.4, model: 'models/w_fist.glb' },
  { name: 'Frying Pan', color: '#FFB84A', range: 2.5, cd: 0.45, model: 'models/w_pan.glb' },
  { name: 'War Hammer', color: '#FFD86A', range: 2.8, cd: 0.7, model: 'models/w_hammer.glb' },
  { name: 'Flame Sword', color: '#FF6A1E', range: 3.7, cd: 0.38, model: 'models/w_flame.glb' },
  { name: 'Reaper Blade', color: '#B07BFF', range: 4.6, cd: 0.4, model: 'models/w_reaper.glb' },
  { name: 'Storm Minigun', color: '#7FE8FF', range: 9, cd: 0.12, model: 'models/w_minigun.glb', gun: true },
  { name: 'Doomsday Nuke', color: '#FF3B2E', range: 9, cd: 0.12, model: 'models/w_minigun.glb', gun: true },
  { name: "Zeus' Atomic Thunder", color: '#FFE45A', range: 9, cd: 0.22, model: 'models/w_zeus.glb' },
  { name: 'Divine Ascension', color: '#FFFFFF', range: 6, cd: 0.35, model: 'models/w_god.glb' }
]

export const BABEL = {
  total: 60_000_000,
  tierShare: [2, 3, 4, 5, 7, 8, 10, 12, 14, 16, 19],
  floorsPerTier: 10,
  mineRate: [1, 1.4, 1.9, 2.6, 3.4, 4.5, 6, 8, 11],
  idleSec: 30,
  warnSec: 20,
  maxLevel: 11111
}

export const TOWERS: { name: string; color: string }[] = [
  { name: 'The Crumbling Tower', color: '#C9B293' },
  { name: 'The Clay Tower', color: '#E07A50' },
  { name: 'The Bronze Tower', color: '#D08A40' },
  { name: 'The Silver Tower', color: '#DDE6F0' },
  { name: 'The Golden Tower', color: '#FFD45A' },
  { name: 'The Diamond Tower', color: '#B9F1FF' },
  { name: 'The Magma Tower', color: '#FF6A20' },
  { name: 'The Titanium Tower', color: '#8FD8FF' },
  { name: 'The Quantum Tower', color: '#7CF9FF' },
  { name: 'The Dark Energy Tower', color: '#C78CFF' },
  { name: 'The Tower of God', color: '#FFF3C4' }
]

export const BAGS: { lv: number; name: string; color: string }[] = [
  { lv: 1, name: 'Tattered Sack', color: '#B8A488' },
  { lv: 10, name: 'Burlap Sack', color: '#D8BE88' },
  { lv: 50, name: 'Leather Pouch', color: '#C08050' },
  { lv: 100, name: "Miner's Satchel", color: '#C8925A' },
  { lv: 200, name: 'Iron-Banded Pack', color: '#A8A8B0' },
  { lv: 400, name: 'Bronze Strongbox', color: '#D08A40' },
  { lv: 700, name: 'Silver Trove', color: '#DDE6F0' },
  { lv: 1111, name: 'Golden Hoard', color: '#FFD45A' },
  { lv: 2500, name: 'Dragonhide Vault', color: '#FF6A40' },
  { lv: 5000, name: 'Celestial Coffer', color: '#8FB8FF' },
  { lv: 11111, name: 'Bag of the Gods', color: '#FFF3C4' }
]
const clampLv = (l: number) => Math.max(1, Math.min(BABEL.maxLevel, Math.floor(l) || 1))
export const bagCap = (lvl: number) => Math.round(30 * Math.pow(clampLv(lvl), 0.6))
export function bagTier(lvl: number) {
  const l = clampLv(lvl)
  let t = 0
  for (let i = 0; i < BAGS.length; i++) if (l >= BAGS[i].lv) t = i
  return t
}
export const mineRate = (armory: number) => BABEL.mineRate[Math.max(0, Math.min(BABEL.mineRate.length - 1, Math.floor(armory)))]

export type Tower = {
  total: number
  goal: number
  tier: number
  name: string
  tierProgress: number
  floor: number
  floorProgress: number
  tierStart: number
  tierEnd: number
  pct: number
  done: boolean
}
/** same formula as the server (used offline and for instant feedback) */
export function towerOf(total: number): Tower {
  const t = Math.max(0, Math.min(BABEL.total, total))
  let start = 0
  for (let i = 0; i < BABEL.tierShare.length; i++) {
    const size = (BABEL.total * BABEL.tierShare[i]) / 100
    if (t < start + size || i === BABEL.tierShare.length - 1) {
      const p = Math.max(0, Math.min(1, (t - start) / size))
      const fl = Math.min(BABEL.floorsPerTier, Math.floor(p * BABEL.floorsPerTier))
      return {
        total: Math.floor(t), goal: BABEL.total, tier: i, name: TOWERS[i].name, tierProgress: p,
        floor: i * BABEL.floorsPerTier + fl, floorProgress: fl >= BABEL.floorsPerTier ? 1 : p * BABEL.floorsPerTier - fl,
        tierStart: Math.floor(start), tierEnd: Math.floor(start + size), pct: t / BABEL.total, done: t >= BABEL.total
      }
    }
    start += size
  }
  return towerOf(0)
}

export const fmt = (n: number) => (n >= 1e9 ? `${(n / 1e9).toFixed(2)}B` : n >= 1e6 ? `${(n / 1e6).toFixed(2)}M` : n >= 1e4 ? `${(n / 1e3).toFixed(1)}K` : Math.floor(n).toLocaleString())
