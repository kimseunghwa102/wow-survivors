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
  tierBase: 4000,
  tierGrowth: 1.15,
  eraGrowth: 1.5,
  tiers: 11,
  floorsPerTier: 10,
  mineRate: [1, 1.4, 1.9, 2.6, 3.4, 4.5, 6, 8, 11],
  idleSec: 30,
  warnSec: 20,
  maxLevel: 11111,
  chests: 10
}
/** THE MINER'S SHOP: machines bought with Nightswarm gold, kept forever (must match server/src/babel.ts TOOLS) */
export const TOOLS: { name: string; cost: number; mult: number; model?: string; icon?: string; desc: string }[] = [
  { name: 'Bare Hands', cost: 0, mult: 1, desc: 'your bare hands' },
  { name: 'Pickaxe', cost: 100_000, mult: 1.5, model: 'models/tool_pickaxe.glb', icon: 'images/icon_pickaxe.png', desc: 'a real miner\'s pick — ×1.5 mining' },
  { name: 'Electric Drill', cost: 500_000, mult: 2.5, model: 'models/tool_drill.glb', icon: 'images/icon_drill.png', desc: 'bores through gold rock — ×2.5 mining' },
  { name: 'Dynamite', cost: 1_000_000, mult: 4, model: 'models/tool_dynamite.glb', icon: 'images/icon_dynamite.png', desc: 'blast the veins open — ×4 mining' },
  { name: 'Excavator', cost: 10_000_000, mult: 8, icon: 'images/icon_excavator.png', desc: 'your own digging machine at your side — ×8 mining' }
]
/** GOLD RUSH: every 10 hits in a row add ×0.25 (up to ×3); a pause of 1.6 s breaks it */
export const COMBO = { step: 10, add: 0.25, max: 3, window: 1.6 }
/** a golden nugget: 4 % of hits pay ×10 */
export const NUGGET = { chance: 0.04, mult: 10 }
export const comboMult = (hits: number) => Math.min(COMBO.max, 1 + Math.floor(hits / COMBO.step) * COMBO.add)

/** MASON RANK by lifetime BTC offered (must match server/src/babel.ts RANKS) */
export const RANKS: { at: number; name: string; bonus: number }[] = [
  { at: 0, name: 'Apprentice', bonus: 0 },
  { at: 2_000, name: 'Hod Carrier', bonus: 0.03 },
  { at: 10_000, name: 'Bricklayer', bonus: 0.06 },
  { at: 30_000, name: 'Stonecutter', bonus: 0.09 },
  { at: 80_000, name: 'Mason', bonus: 0.12 },
  { at: 200_000, name: 'Master Mason', bonus: 0.16 },
  { at: 500_000, name: 'Builder of Babel', bonus: 0.2 },
  { at: 1_500_000, name: 'Architect of Heaven', bonus: 0.25 }
]
export const rankOf = (total: number) => {
  let r = 0
  for (let i = 0; i < RANKS.length; i++) if (total >= RANKS[i].at) r = i
  return r
}
export const eraMult = (era: number) => Math.pow(BABEL.eraGrowth, Math.max(0, Math.floor(era) - 1))
export const tierSize = (era: number, tier: number) => Math.round(BABEL.tierBase * Math.pow(BABEL.tierGrowth, tier) * eraMult(era))
export function eraGoal(era: number) {
  let s = 0
  for (let i = 0; i < BABEL.tiers; i++) s += tierSize(era, i)
  return s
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
  era: number
  total: number
  goal: number
  tier: number
  name: string
  tierProgress: number
  floor: number
  floorProgress: number
  toFloor: number
  floorSize: number
  tierStart: number
  tierEnd: number
  pct: number
  done: boolean
}
/** same formula as the server (used offline and for instant feedback) */
export function towerOf(total: number, era = 1): Tower {
  const goal = eraGoal(era)
  const t = Math.max(0, Math.min(goal, total))
  let start = 0
  for (let i = 0; i < BABEL.tiers; i++) {
    const size = tierSize(era, i)
    if (t < start + size || i === BABEL.tiers - 1) {
      const p = Math.max(0, Math.min(1, (t - start) / size))
      const fl = Math.min(BABEL.floorsPerTier, Math.floor(p * BABEL.floorsPerTier))
      const floorSize = size / BABEL.floorsPerTier
      return {
        era, total: Math.floor(t), goal, tier: i, name: TOWERS[i].name, tierProgress: p,
        floor: i * BABEL.floorsPerTier + fl, floorProgress: fl >= BABEL.floorsPerTier ? 1 : p * BABEL.floorsPerTier - fl,
        toFloor: fl >= BABEL.floorsPerTier ? 0 : Math.ceil(start + (fl + 1) * floorSize - t), floorSize: Math.round(floorSize),
        tierStart: Math.floor(start), tierEnd: Math.floor(start + size), pct: t / goal, done: t >= goal
      }
    }
    start += size
  }
  return towerOf(0, era)
}

export const fmt = (n: number) => (n >= 1e9 ? `${(n / 1e9).toFixed(2)}B` : n >= 1e6 ? `${(n / 1e6).toFixed(2)}M` : n >= 1e4 ? `${(n / 1e3).toFixed(1)}K` : Math.floor(n).toLocaleString())

/** THE CLIFF VILLAGE (must match server/src/cliff.ts CLIFF) */
export const CLIFF = {
  houses: [
    { name: 'Tent', cost: 0, mult: 1.0, h: 2.3 },
    { name: 'Wooden Shack', cost: 3_000, mult: 1.15, h: 3.1 },
    { name: 'Stone Hut', cost: 15_000, mult: 1.3, h: 5.1 },
    { name: 'Log Cabin', cost: 60_000, mult: 1.5, h: 5.6 },
    { name: 'Cliff Villa', cost: 250_000, mult: 1.75, h: 6.0 },
    { name: 'Mansion', cost: 1_000_000, mult: 2.0, h: 9.8 },
    { name: 'Golden Palace', cost: 4_000_000, mult: 2.5, h: 10.6 },
    { name: 'Temple of the Gods', cost: 15_000_000, mult: 3.0, h: 11.4 }
  ],
  liftLevel: 3,
  neglectPerDay: 20,
  raidDamage: 25,
  guards: [
    { name: 'Barricade', cost: 3_000, charges: 1, launch: false, desc: 'blocks 1 raid' },
    { name: 'Spike Trap', cost: 15_000, charges: 2, launch: true, desc: 'blocks 2 raids · throws raiders off' },
    { name: 'Cannon', cost: 60_000, charges: 5, launch: true, desc: 'blocks 5 raids · blasts raiders off' }
  ],
  guardMax: 10,
  repairMin: 20,
  repairK: 0.002,
  campMult: 0.5,
  boots: [
    { name: 'Climbing Shoes', cost: 0, jump: 1.6 },
    { name: 'Leather Boots', cost: 20_000, jump: 2.0 },
    { name: 'Spring Boots', cost: 150_000, jump: 2.6 },
    { name: 'Wings of Icarus', cost: 1_000_000, jump: 3.2 }
  ]
}
export const houseValue = (lv: number) => CLIFF.houses.slice(0, Math.max(0, Math.min(7, lv)) + 1).reduce((a, h) => a + h.cost, 0)
export const repairPerHp = (lv: number) => Math.max(CLIFF.repairMin, Math.round(houseValue(lv) * CLIFF.repairK))
