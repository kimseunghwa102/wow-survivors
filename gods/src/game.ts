// WOW — LAND OF THE GODS: THE CLIFF VILLAGE.
// Mine gold ore in the valley → climb the Gods' Cliff → bring it home to your own ledge (ore turns into gold there,
// the better the home the more it pays) → build your home up, buy defences, better machines and boots.
// Homes are visible to everyone: they crumble when neglected (gone after 5 days, the ledge is free again) and every
// player may raid one home a day. Gold is shared with WOW Nightswarm.
import {
  engine, Entity, Transform, GltfContainer, Tween, EasingFunction, TextShape, inputSystem, InputAction, PointerEventType,
  AvatarAttach, AvatarAnchorPointType, InputModifier, AvatarLocomotionSettings, executeTask
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color4 } from '@dcl/sdk/math'
import { MessageBus } from '@dcl/sdk/message-bus'
import { getPlayer } from '@dcl/sdk/players'
import { movePlayerTo } from '~system/RestrictedActions'
import { ARMORY, TOOLS, BAGS, RANKS, NUGGET, CLIFF, fmt, repairPerHp } from './defs'
import * as api from './api'
import type { Kit, Miner, Home, MyHome, News, Village, Full } from './api'
import { LAYOUT } from './layout'
import { V, ent, text, setText, veins, setShopHandler, setVeinHandler, setPlotHandler, setLiftHandler, setPlot, shakeHouse, PLOTS, PlotDef, onPlotAt, plotDoor, godLook, Pool, fly, HIDE, arrow, worldStep } from './world'
import { play } from './sfx'

// ───────────────────────── state ─────────────────────────
export const G = {
  name: 'Builder',
  id: '',
  online: false,
  guest: false,
  status: 'waking the save server…',
  kit: { armory: 0, tool: 0, rate: 1, level: 1, bag: 0, cap: 40, rank: 0, rankBonus: 0 } as Kit,
  miner: { total: 0, trips: 0, eaten: 0, rank: 0 } as Miner,
  bank: 0,
  bag: 0,
  homes: new Map<number, Home>(),
  home: null as MyHome | null,
  top: [] as Village['top'],
  taken: 0,
  total: PLOTS.length,
  mining: false,
  nearVein: false,
  tapVein: -1,
  /** the ledge you stand on (-1 none) */
  on: -1,
  /** the ledge whose card is open (-1 none) */
  panel: -1,
  height: 0,
  depositing: false,
  acting: false,
  msg: '',
  banner: '',
  bannerT: 0,
  feed: [] as { text: string; color: string; t: number }[],
  rulesOpen: true,
  shopOpen: false,
  shopTab: 0,
  shopMsg: '',
  firstHome: true
}
export function banner(t: string, s = 3) {
  G.banner = t
  G.bannerT = s
}
function feed(text: string, color = '#FFE9A8') {
  G.feed.unshift({ text, color, t: 10 })
  if (G.feed.length > 5) G.feed.pop()
}
export const bagDef = () => BAGS[Math.min(BAGS.length - 1, G.kit.bag)]
export const myPlot = () => (G.home && G.home.plot >= 0 ? PLOTS[G.home.plot] : null)
export const myLevel = () => (G.home ? G.home.level : 0)
const me = () => Transform.getOrNull(engine.PlayerEntity)?.position ?? V(LAYOUT.spawn[0], 0, LAYOUT.spawn[1])
const flat = (a: Vector3, x: number, z: number) => Math.hypot(a.x - x, a.z - z)
function bagPos() {
  const t = Transform.getOrNull(engine.PlayerEntity)
  if (!t) return me()
  return Vector3.add(t.position, Vector3.rotate(V(0, 0.55, -0.4), t.rotation))
}

// ───────────────────────── your gear (and everyone else's): bag on the back, weapon in hand ─────────────────────────
type Rig = {
  root: Entity; bag: Entity; wpn: Entity; label: Entity; pile: Entity[]; shown: number; mach: Entity; arm: Entity; tool: number; held: string; tk: number
  bagT: number; wT: number; swing: number; fill: number; last: number; cap: number; b: number; m: boolean
}
/** AAPT_POSITION sits at the avatar's feet: everything is lifted to the body */
const BODY_Y = 0.95
/** a heap of BTC coins on top of the bag (bag-local units): it grows with every coin you mine */
const PILE: { p: Vector3; q: Quaternion }[] = []
{
  const layers: [number, number, number][] = [[0.4, 0.36, 10], [0.5, 0.29, 9], [0.6, 0.22, 8], [0.7, 0.15, 6], [0.8, 0.08, 4], [0.9, 0, 1]]
  let k = 0
  for (const [y, r, n] of layers)
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + y * 7
      PILE.push({ p: V(Math.cos(a) * r, y + ((k * 37) % 10) * 0.004, Math.sin(a) * r), q: Quaternion.fromEulerDegrees(55 + ((k * 53) % 35), (k * 71) % 360, ((k * 29) % 30) - 15) })
      k++
    }
}
const COIN_S = 0.55
function makeRig(avatarId?: string): Rig {
  const root = engine.addEntity()
  AvatarAttach.create(root, avatarId ? { avatarId, anchorPointId: AvatarAnchorPointType.AAPT_POSITION } : { anchorPointId: AvatarAnchorPointType.AAPT_POSITION })
  const bag = ent(undefined, V(0, BODY_Y + 0.25, -0.4), undefined, V(1, 1, 1), root)
  const wpn = ent(undefined, V(0.38, BODY_Y + 0.15, 0.34), Quaternion.fromEulerDegrees(-35, -20, 0), V(1, 1, 1), root)
  const label = text(V(0, BODY_Y + 1.45, 0), '', 1.1, '#FFD86A', { billboard: true, outline: '#2A1A00', parent: root })
  const pile = PILE.map((c) => ent('models/coin.glb', c.p, c.q, V(0, 0, 0), bag))
  const mach = ent(undefined, V(1.35, 0, 0.35), undefined, V(0, 0, 0), root)
  const arm = ent('models/tool_excavator_arm.glb', V(0.2, 0.55, 0.3), undefined, V(1, 1, 1), mach)
  return { root, bag, wpn, label, pile, mach, arm, tool: -1, held: '', tk: 0, shown: 0, bagT: -1, wT: -1, swing: 0, fill: 0, last: 0, cap: 30, b: 0, m: false }
}
function drawRig(r: Rig, bagT: number, wT: number, b: number, cap: number, dt: number, tool = 0) {
  if (tool !== r.tool) {
    r.tool = tool
    if (tool >= 4) {
      GltfContainer.createOrReplace(r.mach, { src: 'models/tool_excavator.glb', visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
      Transform.getMutable(r.mach).scale = V(1, 1, 1)
    } else Transform.getMutable(r.mach).scale = V(0, 0, 0)
  }
  const heldSrc = tool >= 1 && tool <= 3 ? TOOLS[tool].model! : ARMORY[wT].model
  if (heldSrc !== r.held) {
    r.held = heldSrc
    GltfContainer.createOrReplace(r.wpn, { src: heldSrc, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
  }
  if (bagT !== r.bagT) {
    r.bagT = bagT
    GltfContainer.createOrReplace(r.bag, { src: `models/bag_${String(bagT).padStart(2, '0')}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
  }
  r.wT = wT
  const fill = cap > 0 ? Math.min(1, b / cap) : 0
  r.fill += (fill - r.fill) * Math.min(1, dt * 6)
  const s = 0.6 + 0.6 * r.fill
  Transform.getMutable(r.bag).scale = V(s, s, s)
  // the heap: one more coin pops onto the bag as it fills, all of them vanish when you offer
  const want = b <= 0 ? 0 : Math.max(1, Math.min(PILE.length, Math.round(Math.pow(fill, 0.8) * PILE.length)))
  if (want > r.shown) {
    for (let i = r.shown; i < want; i++)
      Tween.createOrReplace(r.pile[i], { mode: Tween.Mode.Scale({ start: V(0, 0, 0), end: V(COIN_S, COIN_S, COIN_S) }), duration: 260, easingFunction: EasingFunction.EF_EASEOUTBACK })
  } else if (want < r.shown) {
    for (let i = want; i < r.shown; i++) {
      Tween.deleteFrom(r.pile[i])
      Transform.getMutable(r.pile[i]).scale = V(0, 0, 0)
    }
  }
  r.shown = want
  if (r.swing > 0) r.swing = Math.max(0, r.swing - dt)
  const gun = tool >= 1 && tool <= 3 ? false : !!ARMORY[wT].gun
  const k = r.swing / 0.22
  if (tool >= 4) Transform.getMutable(r.arm).rotation = Quaternion.fromEulerDegrees(r.swing > 0 ? 25 - (1 - k) * 45 : -10, 0, 0)
  const wt = Transform.getMutable(r.wpn)
  wt.rotation = r.swing > 0 ? Quaternion.fromEulerDegrees(gun ? -4 : 10 + (1 - k) * 60, gun ? 0 : (1 - k) * 150 - 80, 0) : Quaternion.fromEulerDegrees(gun ? -4 : -35, gun ? 0 : -20, 0)
  setText(r.label, b > 0 ? `ORE ${fmt(b)}${b >= cap ? '  FULL' : ''}` : '')
  TextShape.getMutable(r.label).textColor = Color4.fromHexString(b >= cap ? '#FF8A5A' : BAGS[bagT].color)
}

const others = new Map<string, Rig>()
const bus = new MessageBus()

// ───────────────────────── fx ─────────────────────────
let sparks: Pool
let coins: Pool
let floats: Entity[] = []
let floatI = 0

function floatText(pos: Vector3, value: string, color: string, size = 1.4) {
  const e = floats[floatI++ % floats.length]
  const t = TextShape.getMutable(e)
  t.text = value
  t.fontSize = size
  t.textColor = Color4.fromHexString(color)
  fly(e, pos, V(pos.x, pos.y + 1.6, pos.z), 900, EasingFunction.EF_EASEOUTQUAD)
}
function spark(at: Vector3) {
  const e = sparks.take()
  if (!e) return
  Transform.getMutable(e).position = at
  Tween.createOrReplace(e, { mode: Tween.Mode.Scale({ start: V(0.4, 0.4, 0.4), end: V(1.6, 1.6, 1.6) }), duration: 220, easingFunction: EasingFunction.EF_EASEOUTQUAD })
  later(0.24, () => sparks.give(e))
}
function coinFly(from: Vector3, to: Vector3, ms: number, delay = 0) {
  later(delay, () => {
    const e = coins.take()
    if (!e) return
    fly(e, from, to, ms, EasingFunction.EF_EASEINQUAD)
    later(ms / 1000 + 0.02, () => coins.give(e))
  })
}
const timers: { t: number; fn: () => void }[] = []
function later(s: number, fn: () => void) {
  timers.push({ t: s, fn })
}


// ───────────────────────── server ─────────────────────────
let busy = false
let pollT = 99
let enterT = 0
let seenNews = 0
let seenFeed = 0
async function connect() {
  try {
    const r = await api.enter(G.name)
    G.guest = !!r.guest
    applyFull(r)
    G.online = true
    G.status = r.guest ? 'guest — connect a wallet to own a home' : 'gold shared with WOW Nightswarm'
  } catch (e: any) {
    G.online = false
    G.status = `waking the save server… (${String(e?.message ?? e).slice(0, 40)})`
  }
}
function applyFull(r: Full) {
  if (r.kit) {
    if (G.online && r.kit.rank > G.kit.rank) {
      play('g_tierup')
      later(1.6, () => banner(`⚒ ${RANKS[r.kit.rank].name.toUpperCase()} ⚒  your sack now holds ${r.kit.cap}`, 5))
    }
    G.kit = r.kit
  }
  if (r.miner) G.miner = r.miner
  if (typeof r.bank === 'number') G.bank = r.bank
  applyVillage(r)
}
function applyVillage(v: Village) {
  if (!v || !v.plots) return
  const next = new Map<number, Home>()
  for (const h of v.plots) next.set(h.id, h)
  for (const d of PLOTS) {
    const a = G.homes.get(d.id)
    const b = next.get(d.id) ?? null
    if (!a && !b && G.homes.size + next.size > 0) continue
    if (a && b && a.level === b.level && a.hp === b.hp && a.guard === b.guard && a.owner === b.owner && a.mine === b.mine) continue
    setPlot(d.id, b)
  }
  G.homes = next
  G.top = v.top ?? []
  G.taken = v.plots.length
  G.total = v.total ?? PLOTS.length
  if (v.me) {
    const was = G.home
    G.home = v.me
    G.bank = v.me.bank
    applyBoots(v.me.boots)
    if (was && was.plot >= 0 && v.me.plot < 0) banner('💥 YOUR HOME IS GONE — claim a new ledge', 6)
    for (const n of v.me.news ?? []) {
      if (n.at > seenNews) {
        if (seenNews > 0 || Date.now() - n.at < 6 * 3600e3) newsBanner(n)
      }
    }
    seenNews = Math.max(seenNews, ...(v.me.news ?? []).map((n) => n.at), seenNews)
  }
  for (const f of [...(v.feed ?? [])].reverse()) {
    if (f.at > seenFeed && seenFeed > 0) feed(f.text, f.kind === 'raid' ? '#FF8A6A' : f.kind === 'collapse' ? '#FF5A4A' : '#FFE9A8')
  }
  seenFeed = Math.max(seenFeed || 1, ...(v.feed ?? []).map((f) => f.at))
}
function newsBanner(n: News) {
  play(n.kind === 'raid' ? 'g_grab' : 'g_offer')
  banner((n.kind === 'raid' ? '⚔ ' : n.kind === 'blocked' ? '🛡 ' : '') + n.text, 6)
}
const firstHomePlaced = () => {
  if (G.firstHome) {
    G.firstHome = false
    later(1.2, () => banner('Your home! Bring ore here to turn it into gold. Visit at least once a day or it crumbles.', 7))
  }
}

let bootsShown = -1
function applyBoots(b: number) {
  if (b === bootsShown) return
  bootsShown = b
  const j = CLIFF.boots[Math.max(0, Math.min(CLIFF.boots.length - 1, b))].jump
  AvatarLocomotionSettings.createOrReplace(engine.PlayerEntity, { jumpHeight: j, runJumpHeight: j + 0.4, hardLandingCooldown: 0 })
}

/** run a server action that answers with the full state */
function action(label: string, fn: () => Promise<any>, ok?: (r: any) => void) {
  if (G.acting) return
  if (!G.online) return banner('The save server is waking up — try again in a moment', 3)
  if (G.guest) return banner('Connect a wallet to own a home (guests can mine and climb)', 4)
  G.acting = true
  G.msg = `${label}…`
  executeTask(async () => {
    try {
      const r = await fn()
      applyFull(r)
      if (r.ok === false) {
        G.msg = String(r.error ?? 'failed').slice(0, 90)
        play('g_full')
      } else {
        G.msg = ''
        ok && ok(r)
      }
    } catch (e: any) {
      G.msg = String(e?.message ?? e).slice(0, 90)
      play('g_full')
    }
    G.acting = false
  })
}

export function claimPlot(id: number) {
  const d = PLOTS[id]
  action('claiming', () => api.claim(id, G.name), (r) => {
    play('g_tierup')
    banner(r.moved ? `You moved to ledge #${id + 1}!` : `Ledge #${id + 1} is yours!`, 4)
    firstHomePlaced()
    bus.emit('gh', { n: G.name, k: 'claim', p: id })
    void d
  })
}
export function upgradeHome() {
  const next = CLIFF.houses[Math.min(7, myLevel() + 1)]
  action('building', () => api.upgrade(G.name), (r) => {
    play('g_tierup')
    play('g_rise')
    banner(`🏠 ${next.name.toUpperCase()} BUILT 🏠  ore pays ×${next.mult} here`, 5)
    if (r.level === CLIFF.liftLevel) later(2.2, () => banner('ROPE LIFT unlocked — click the lift at the foot of the cliff to ride straight home', 6))
    const d = myPlot()
    if (d) for (let i = 0; i < 12; i++) coinFly(V(d.x, d.y + 6, d.z), V(d.x + (Math.random() - 0.5) * 4, d.y + 0.5, d.z + (Math.random() - 0.5) * 4), 700, i * 0.05)
    bus.emit('gh', { n: G.name, k: 'up', p: G.home?.plot ?? -1 })
  })
}
export function repairHome() {
  action('repairing', () => api.repair(G.name), () => {
    play('g_offer')
    banner('Repaired! Your home is as good as new.', 3)
  })
}
export function buyGuard(k: number) {
  action('installing', () => api.buyGuard(k, G.name), () => {
    play('g_tierup')
    banner(`🛡 ${CLIFF.guards[k].name.toUpperCase()} INSTALLED — ${CLIFF.guards[k].desc}`, 4)
    bus.emit('gh', { n: G.name, k: 'guard', p: G.home?.plot ?? -1 })
  })
}
export function buyBoots(t: number) {
  action('buying', () => api.buyBoots(t, G.name), () => {
    play('g_tierup')
    G.shopMsg = `✓ ${CLIFF.boots[t].name} — you jump ${CLIFF.boots[t].jump} m now`
    banner(`👢 ${CLIFF.boots[t].name.toUpperCase()} — jump higher!`, 4)
  })
}
export function buyTool(t: number) {
  action('buying', () => api.buyTool(t, G.name), () => {
    play('g_tierup')
    G.shopMsg = `✓ ${TOOLS[t].name} — ×${TOOLS[t].mult} mining`
    banner(`⛏ ${TOOLS[t].name.toUpperCase()} ACQUIRED ⛏  mining ×${TOOLS[t].mult}`, 4)
  })
}
export function sellAtCamp() {
  const amount = Math.floor(G.bag)
  if (amount < 1) return
  action('selling', () => api.deposit(amount, true, G.name), (r) => {
    G.bag = Math.max(0, G.bag - amount)
    play('g_offer')
    G.shopMsg = `sold ${fmt(r.accepted)} ore for ${fmt(r.gold)} gold — a home pays double (or more)!`
  })
}
export function raidPlot(id: number) {
  const h = G.homes.get(id)
  if (!h) return
  const d = PLOTS[id]
  if (!onPlotAt(d, me()) && Vector3.distance(me(), V(d.x, d.y, d.z)) > 7) return banner('Walk onto their ledge to raid it', 3)
  action('raiding', () => api.raid(id, G.name), (r) => {
    G.panel = -1
    if (r.blocked) {
      play('g_grab')
      banner(`🛡 ${r.owner}'s ${r.guard} stopped you!${r.launch ? ' — and threw you off the cliff!' : ''}`, 5)
      if (r.launch) {
        later(0.4, () => void movePlayerTo({ newRelativePosition: V(LAYOUT.spawn[0] + 2, 0.5, LAYOUT.spawn[1] + 2) }))
      }
      return
    }
    play('g_devour')
    shakeHouse(id)
    spark(V(d.x, d.y + 2, d.z))
    floatText(V(d.x, d.y + 3, d.z), `⚔ −${r.damage}%   +${fmt(r.loot)} gold`, '#FF8A6A', 2)
    banner(r.destroyed ? `💥 You destroyed ${r.owner}'s home! The ledge is free.` : `⚔ You smashed ${r.owner}'s home (+${fmt(r.loot)} gold). Next raid in 24 h.`, 5)
    bus.emit('gh', { n: G.name, k: 'raid', p: id, o: r.owner })
  })
}

async function stash() {
  const amount = Math.floor(G.bag)
  if (amount < 1 || G.depositing) return
  if (!G.online || G.guest) return
  G.depositing = true
  const d = myPlot()
  const p = me()
  play('g_offer')
  if (d) for (let i = 0; i < 10; i++) coinFly(V(p.x, p.y + 0.9, p.z), V(d.x + d.nx * 1.0, d.y + 1.5, d.z + d.nz * 1.0), 500, i * 0.06)
  try {
    const r = await api.deposit(amount, false, G.name)
    applyFull(r)
    if (r.ok === false) throw new Error(r.error)
    G.bag = Math.max(0, G.bag - amount)
    floatText(V(p.x, p.y + 2.2, p.z), `+${fmt(r.gold)} gold${r.mult > 1 ? `  (×${r.mult} home)` : ''}`, '#FFD86A', 1.7)
    banner(`+${fmt(r.gold)} gold stashed at home · bank ${fmt(G.bank)}`, 3)
  } catch (e: any) {
    banner(`Could not stash: ${String(e?.message ?? e).slice(0, 60)}`, 3)
  }
  G.depositing = false
}

// ───────────────────────── the loop ─────────────────────────
let modState = 'none'
let atkT = 0
let sendT = 0
let visitT = 0
let lastOn = -1
let mineRig: Rig

function nearestVein(p: Vector3) {
  let best = -1
  let bd = 1e9
  for (let i = 0; i < veins.length; i++) {
    const d = flat(p, veins[i].x, veins[i].z)
    if (d < bd) {
      bd = d
      best = i
    }
  }
  return { i: best, d: bd }
}
/** the best free ledge you can afford (cheapest, then lowest) */
function bestFree(): PlotDef | null {
  let best: PlotDef | null = null
  for (const d of PLOTS) {
    if (G.homes.has(d.id) || d.price > G.bank) continue
    if (!best || d.price < best.price || (d.price === best.price && d.y < best.y)) best = d
  }
  return best
}

function step(dt: number) {
  for (let i = timers.length - 1; i >= 0; i--) {
    timers[i].t -= dt
    if (timers[i].t <= 0) {
      const f = timers[i].fn
      timers.splice(i, 1)
      f()
    }
  }
  worldStep(dt)
  if (G.bannerT > 0) G.bannerT -= dt
  for (const f of G.feed) f.t -= dt
  G.feed = G.feed.filter((f) => f.t > 0)
  const p = me()
  G.height = Math.max(0, p.y)

  // ── mining: tap a gold rock once (or hold SPACE / click) and keep mining while you stand there ──
  const nv = nearestVein(p)
  const reach = 3.8
  G.nearVein = nv.i >= 0 && nv.d <= reach && p.y < veins[nv.i].y + 3
  if (G.tapVein >= 0 && (flat(p, veins[G.tapVein].x, veins[G.tapVein].z) > reach + 1.2 || G.bag >= G.kit.cap)) G.tapVein = -1
  const holding = (inputSystem.isPressed(InputAction.IA_POINTER) || inputSystem.isPressed(InputAction.IA_JUMP) || G.tapVein >= 0) && !G.rulesOpen && !G.shopOpen
  G.mining = holding && G.nearVein && G.bag < G.kit.cap
  atkT -= dt
  if (G.mining && atkT <= 0) {
    const cd = 0.35
    atkT = cd
    const nugget = Math.random() < NUGGET.chance
    const gain = G.kit.rate * (1 + G.kit.rankBonus) * cd * (nugget ? NUGGET.mult : 1)
    G.bag = Math.min(G.kit.cap, G.bag + gain)
    mineRig.swing = 0.22
    const v = veins[nv.i]
    const hitAt = V(v.x + (p.x - v.x) * 0.25, v.y + 1.1 + Math.random() * 0.8, v.z + (p.z - v.z) * 0.25)
    spark(hitAt)
    coinFly(hitAt, bagPos(), 380)
    play('g_mine', 0.9 + Math.random() * 0.25)
    later(0.36, () => play('g_coin', 0.95 + Math.random() * 0.2))
    if (nugget) {
      floatText(V(hitAt.x, hitAt.y + 0.8, hitAt.z), `★ GOLDEN NUGGET ×10 ★`, '#FFF06A', 2.2)
      for (let i = 0; i < 6; i++) coinFly(hitAt, bagPos(), 420, i * 0.06)
      play('g_tierup', 1.4)
    }
    if (G.bag >= G.kit.cap) {
      play('g_full')
      banner(myPlot() ? 'SACK FULL — climb home to turn it into gold!' : 'SACK FULL — climb the cliff and claim a ledge!', 3)
      G.tapVein = -1
    }
  }

  // ── which ledge am I standing on? ──
  let on = -1
  if (p.y > 3) {
    for (const d of PLOTS) {
      if (onPlotAt(d, p)) {
        on = d.id
        break
      }
    }
  }
  G.on = on
  if (on !== lastOn) {
    lastOn = on
    if (on >= 0) {
      G.panel = on
      G.msg = ''
      const h = G.homes.get(on)
      if (h && h.mine) play('g_portal', 1.3)
    } else if (G.panel >= 0 && G.panel !== -2) G.panel = -1
  }
  const home = myPlot()
  const atHome = !!home && on === home.id
  if (atHome) {
    if (G.bag >= 1 && !G.depositing) void stash()
    visitT -= dt
    if (visitT <= 0 && G.home && G.home.hp < 100 && G.home.raidDmg < 100 - G.home.hp + 0.5 && !G.acting) {
      visitT = 60
      executeTask(async () => {
        try {
          applyFull(await api.visit(G.name))
        } catch {}
      })
    }
  } else visitT = 0

  // ── the golden arrow: where to go next ──
  const at = Transform.getMutable(arrow)
  const bob = Math.sin(Date.now() / 300) * 0.4
  const goUp = G.bag >= G.kit.cap * 0.999 || (G.bag >= 1 && !G.nearVein && p.y > 1.5)
  let tgt: PlotDef | null = null
  if (goUp) tgt = home ?? (G.guest ? null : bestFree())
  if (G.rulesOpen || (tgt && on === tgt.id)) at.position = HIDE
  else if (tgt) {
    at.position = V(tgt.x, Math.min(84, tgt.y + 6) + bob, tgt.z)
    at.scale = V(1.8, 1.8, 1.8)
  } else if (!G.nearVein && G.bag < G.kit.cap && nv.i >= 0) {
    const v = veins[nv.i]
    at.position = V(v.x, v.y + 4.2 + bob, v.z)
    at.scale = V(1.2, 1.2, 1.2)
  } else at.position = HIDE

  godLook(p, dt, 0)
  drawRig(mineRig, Math.min(BAGS.length - 1, G.kit.bag), 0, G.bag, G.kit.cap, dt, G.kit.tool ?? 0)

  // ── presence ──
  sendT -= dt
  if (sendT <= 0 && G.id) {
    sendT = 0.5
    bus.emit('gb', { id: G.id, n: G.name, b: Math.floor(G.bag), c: G.kit.cap, t: G.kit.bag, w: 0, k: G.kit.tool ?? 0, m: G.mining ? 1 : 0 })
  }
  const now = Date.now()
  for (const [id, r] of others) {
    if (now - r.last > 6000) {
      engine.removeEntityWithChildren(r.root)
      others.delete(id)
      continue
    }
    if (r.m && r.swing <= 0) r.swing = 0.22 + Math.random() * 0.1
    drawRig(r, r.bagT < 0 ? 0 : r.bagT, r.wT < 0 ? 0 : r.wT, r.b, r.cap, dt, r.tk)
  }
}

// ───────────────────────── setup ─────────────────────────
export function setupGame() {
  mineRig = makeRig()
  sparks = new Pool('models/fx_spark.glb', 8)
  coins = new Pool('models/coin.glb', 30)
  for (let i = 0; i < 6; i++) floats.push(text(HIDE, '', 1.4, '#FFD86A', { billboard: true, outline: '#2A1A00' }))
  applyBoots(0)
  setVeinHandler((i) => {
    if (G.rulesOpen) return
    G.tapVein = i
  })
  setShopHandler(() => {
    G.shopOpen = true
    G.shopMsg = ''
  })
  setPlotHandler((id) => {
    G.panel = id
    G.msg = ''
  })
  setLiftHandler(() => {
    const d = myPlot()
    if (!d) return banner('Claim a ledge first — the rope lift takes you home', 3)
    if (myLevel() < CLIFF.liftLevel) return banner(`The rope lift comes with a ${CLIFF.houses[CLIFF.liftLevel].name} — climb for now!`, 4)
    play('g_portal')
    void movePlayerTo({ newRelativePosition: plotDoor(d), cameraTarget: V(d.x, d.y + 2, d.z) })
  })
  bus.on('gb', (d: any) => {
    const id = String(d?.id ?? '').toLowerCase()
    if (!id || id === G.id) return
    let r = others.get(id)
    if (!r) {
      r = makeRig(id)
      others.set(id, r)
    }
    r.last = Date.now()
    r.b = Math.max(0, Number(d.b) || 0)
    r.cap = Math.max(1, Number(d.c) || 30)
    r.bagT = Math.max(0, Math.min(BAGS.length - 1, Number(d.t) || 0))
    r.wT = Math.max(0, Math.min(ARMORY.length - 1, Number(d.w) || 0))
    r.m = !!d.m
    r.tk = Math.max(0, Math.min(TOOLS.length - 1, Number(d.k) || 0))
  })
  // someone claimed / built / raided: refresh the village now
  bus.on('gh', (d: any) => {
    pollT = 99
    const p = Number(d?.p)
    if (d?.k === 'raid' && p >= 0) shakeHouse(p)
  })

  engine.addSystem(step)
  engine.addSystem((dt) => {
    if (!G.id) {
      const pl = getPlayer()
      if (pl) {
        G.id = pl.userId.toLowerCase()
        G.name = (pl.name || 'Builder').slice(0, 32)
      }
    }
    if (busy) return
    if (!G.online) {
      enterT -= dt
      if (enterT <= 0 && G.id) {
        enterT = 5
        busy = true
        executeTask(async () => {
          void api.pingServer()
          await connect()
          busy = false
        })
      }
      return
    }
    pollT += dt
    if (pollT >= 6 && !G.depositing && !G.acting) {
      pollT = 0
      busy = true
      executeTask(async () => {
        try {
          applyVillage(G.guest ? await api.publicState() : await api.myState())
        } catch {}
        busy = false
      })
    }
  })
  // E closes the rules / shop; near a vein SPACE mines instead of jumping
  engine.addSystem(() => {
    const e = inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN)
    if (G.rulesOpen) {
      if (e) G.rulesOpen = false
      return
    }
    if (e && G.shopOpen) G.shopOpen = false
    const want: string = G.nearVein ? 'jump' : 'none'
    if (want !== modState) {
      modState = want
      if (want === 'jump') InputModifier.createOrReplace(engine.PlayerEntity, { mode: InputModifier.Mode.Standard({ disableJump: true, disableDoubleJump: true, disableGliding: true }) })
      else InputModifier.deleteFrom(engine.PlayerEntity)
    }
  })
}
export { repairPerHp }
