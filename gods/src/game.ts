// WOW — LAND OF THE GODS: mining, your bag, offerings to the Tower of Babel, and the god who eats idlers.
// Progress lives on the WOW Nightswarm save server: your weapon (Armory) and level come from there, and every
// bitcoin you offer is paid into your Nightswarm gold bank.
import {
  engine, Entity, Transform, GltfContainer, Tween, EasingFunction, TextShape, inputSystem, InputAction, PointerEventType,
  AvatarAttach, AvatarAnchorPointType, InputModifier, MeshCollider, ColliderLayer, executeTask
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color4 } from '@dcl/sdk/math'
import { MessageBus } from '@dcl/sdk/message-bus'
import { getPlayer } from '@dcl/sdk/players'
import { movePlayerTo } from '~system/RestrictedActions'
import { ARMORY, TOOLS, BABEL, BAGS, TOWERS, Tower, towerOf, bagCap, bagTier, mineRate, fmt, RANKS, comboMult, COMBO, NUGGET } from './defs'
import { enter, deposit, buyTool, eaten, publicState, myState, treasure, pingServer, Kit, Me, BabelState } from './api'
import { LAYOUT } from './layout'
import { V, ent, text, setText, veins, setShopHandler, setTower, godLook, hand, fist, NECK, Pool, fly, pulse, HIDE, goCastle, towerTopY, chests, showChests, takeChest, worldStep } from './world'
import { play, musicLevel } from './sfx'

// ───────────────────────── state ─────────────────────────
export type Phase = 'play' | 'grab' | 'banished'
export const G = {
  name: 'Hunter',
  id: '',
  online: false,
  guest: false,
  status: 'waking the save server…',
  kit: { armory: 0, tool: 0, rate: 1, level: 1, bag: 0, cap: 30, rank: 0, rankBonus: 0 } as Kit,
  me: { total: 0, trips: 0, eaten: 0, rank: 0 } as Me,
  bank: 0,
  bag: 0,
  tower: towerOf(0) as Tower,
  top: [] as { n: string; b: number }[],
  builders: 0,
  perHour: 0,
  etaMin: 0,
  era: 1,
  judgment: 0,
  mine: { era: 0, tier: 0 },
  lastEra: null as BabelState['lastEra'],
  combo: 0,
  comboT: 0,
  chestsLeft: BABEL.chests,
  idle: 0,
  mining: false,
  nearVein: false,
  inSanctuary: true,
  onRing: false,
  hauling: false,
  phase: 'play' as Phase,
  phaseT: 0,
  offering: false,
  banner: '',
  bannerT: 0,
  feed: [] as { text: string; color: string; t: number }[],
  rulesOpen: true,
  shopOpen: false,
  shopMsg: '',
  shopBusy: false,
  devourFlash: 0,
  lastGain: 0
}
export function banner(t: string, s = 3) {
  G.banner = t
  G.bannerT = s
}
function feed(text: string, color = '#FFE9A8') {
  G.feed.unshift({ text, color, t: 9 })
  if (G.feed.length > 5) G.feed.pop()
}
export function buy(tier: number) {
  if (G.shopBusy) return
  if (!G.online || G.guest) {
    G.shopMsg = 'log in with a wallet to buy machines'
    return
  }
  G.shopBusy = true
  G.shopMsg = 'buying…'
  executeTask(async () => {
    try {
      const r = await buyTool(tier)
      G.kit = r.kit
      G.bank = r.bank
      G.shopMsg = `✓ ${TOOLS[tier].name} is yours — ×${TOOLS[tier].mult} mining`
      play('g_tierup')
      banner(`⛏ ${TOOLS[tier].name.toUpperCase()} ACQUIRED ⛏  mining ×${TOOLS[tier].mult}`, 4)
    } catch (e: any) {
      G.shopMsg = String(e?.message ?? e).slice(0, 80)
    }
    G.shopBusy = false
  })
}
export const weapon = () => ARMORY[Math.max(0, Math.min(ARMORY.length - 1, G.kit.armory))]
export const bagDef = () => BAGS[G.kit.bag]
export const hunting = () => Math.max(0, Math.min(1, (G.idle - BABEL.warnSec) / (BABEL.idleSec - BABEL.warnSec)))
const T = LAYOUT.tower
const me = () => Transform.getOrNull(engine.PlayerEntity)?.position ?? V(LAYOUT.spawn[0], 0, LAYOUT.spawn[1])
const flat = (a: Vector3, x: number, z: number) => Math.hypot(a.x - x, a.z - z)
/** where your bag hangs, in the world */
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
  setText(r.label, b > 0 ? `BTC ${fmt(b)}${b >= cap ? '  FULL' : ''}` : '')
  TextShape.getMutable(r.label).textColor = Color4.fromHexString(b >= cap ? '#FF8A5A' : BAGS[bagT].color)
}

let mine: Rig
const others = new Map<string, Rig>()
const bus = new MessageBus()

// ───────────────────────── fx ─────────────────────────
let sparks: Pool
let coins: Pool
let floats: Entity[] = []
let floatI = 0
let ring: Entity
let pillar: Entity
let platform: Entity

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
async function connect() {
  try {
    const r = await enter(G.name)
    G.kit = r.kit
    G.me = r.me
    G.bank = r.bank
    G.guest = r.guest
    applyState(r)
    G.online = true
    G.status = r.guest ? 'guest — log in with a wallet to build the tower' : 'progress shared with WOW Nightswarm'
  } catch (e: any) {
    G.online = false
    G.status = `waking the save server… (${String(e?.message ?? e).slice(0, 40)})`
  }
}
function applyState(s: BabelState) {
  const before = G.tower
  const wasJudging = G.judgment > 0
  G.tower = s.tower
  G.top = s.top
  G.builders = s.builders
  G.perHour = s.perHour
  G.etaMin = s.etaMin
  G.judgment = s.judgment
  G.lastEra = s.lastEra
  if (s.mine) G.mine = s.mine
  const newEra = s.era > G.era && G.era > 0
  G.era = s.era
  const judging = s.judgment > 0
  const rose = setTower(s.tower, judging)
  showChests(judging)
  if (judging && !wasJudging) {
    G.chestsLeft = BABEL.chests
    banner('⚡ THE JUDGMENT OF BABEL ⚡  The god strikes the tower down — open the treasure chests in the valley!', 7)
    musicLevel(0.25)
  }
  if (!judging && wasJudging) musicLevel(0.5)
  if (newEra) {
    play('g_tierup')
    banner(`✦ ERA ${s.era} BEGINS ✦  Raise the tower again — bigger stones, bigger rewards (×${s.eraMult.toFixed(2)})`, 7)
  }
  if (rose && !judging) {
    play('g_rise')
    risePillar()
  }
  if (!judging && !newEra && s.tower.tier > before.tier && before.total > 0) {
    play('g_tierup')
    banner(`✦ ${TOWERS[s.tower.tier].name.toUpperCase()} RISES ✦  Every builder of the last stage is paid a bonus`, 6)
  }
}
function risePillar() {
  const y = towerTopY()
  const t = Transform.getMutable(pillar)
  t.position = V(T.x, y - 2, T.z)
  Tween.createOrReplace(pillar, { mode: Tween.Mode.Scale({ start: V(2, 4, 2), end: V(9, 60, 9) }), duration: 1800, easingFunction: EasingFunction.EF_EASEOUTQUAD })
  later(1.9, () => (Transform.getMutable(pillar).position = HIDE))
}

async function offer() {
  const amount = Math.floor(G.bag)
  if (amount < 1 || G.offering) return
  if (!G.online) return banner('The save server is waking up — try again in a moment', 3)
  if (G.guest) return banner('Log in with a wallet to build the tower (guests cannot offer)', 3)
  G.offering = true
  G.idle = 0
  const p = me()
  play('g_offer')
  for (let i = 0; i < 10; i++) coinFly(V(p.x, p.y + 0.9, p.z), V(T.x, T.podium + 2 + Math.random() * 4, T.z), 700, i * 0.08)
  const rt = Transform.getMutable(ring)
  rt.position = V(T.x, 0.12, T.z)
  Tween.createOrReplace(ring, { mode: Tween.Mode.Scale({ start: V(T.offerR * 1.6, 1, T.offerR * 1.6), end: V(T.offerR * 2.1, 1, T.offerR * 2.1) }), duration: 900, easingFunction: EasingFunction.EF_EASEOUTQUAD })
  later(1.0, () => (Transform.getMutable(ring).position = HIDE))
  try {
    const r = await deposit(amount, G.name)
    G.bag = Math.max(0, G.bag - amount)
    G.bank = r.bank
    G.me = r.me
    if (r.kit) {
      if (r.kit.rank > G.kit.rank) {
        play('g_tierup')
        later(0.1, () => banner(`⚒ MASON RANK UP: ${RANKS[r.kit.rank].name.toUpperCase()} ⚒  mining +${Math.round(r.kit.rankBonus * 100)}%`, 5))
      }
      G.kit = r.kit
    }
    applyState(r)
    floatText(V(p.x, p.y + 2.2, p.z), `+${fmt(r.accepted)} BTC → TOWER   +${fmt(r.gold)} gold`, '#FFD86A', 1.6)
    if (r.bonus > 0) later(1.2, () => floatText(V(p.x, p.y + 2.8, p.z), `STAGE BONUS +${fmt(r.bonus)} gold`, '#FFF3C4', 1.8))
    if (r.accepted < amount) banner(`The tower took ${fmt(r.accepted)} BTC — the rest crumbled to dust`, 3)
    else if (r.judgment > 0) banner(`The tower lies in ruins — your BTC still paid +${fmt(r.gold)} gold`, 3)
    else banner(`Offered ${fmt(r.accepted)} BTC · +${fmt(r.gold)} gold · ${fmt(r.tower.toFloor)} BTC to the next floor`, 3)
    bus.emit('go', { n: G.name, a: r.accepted })
    feed(`${G.name} offered ${fmt(r.accepted)} BTC`, '#FFD86A')
    if (r.tierUp) bus.emit('gt', { n: G.name, t: r.tower.tier })
  } catch (e: any) {
    const m = String(e?.message ?? e)
    banner(/wallet/i.test(m) ? 'Log in with a wallet to build the tower' : `Offering failed: ${m.slice(0, 60)}`, 3)
  }
  G.offering = false
}

let chestBusy = false
function openChest(i: number) {
  if (!G.online || G.guest) {
    if (fullCd <= 0) {
      fullCd = 3
      banner('Log in with a wallet to open treasure', 2)
    }
    return
  }
  chestBusy = true
  const c = chests[i]
  takeChest(i)
  play('g_offer', 1.2)
  spark(V(c.x, c.y + 1, c.z))
  executeTask(async () => {
    try {
      const r = await treasure(G.name)
      G.bank = r.bank
      G.chestsLeft = r.left
      floatText(V(c.x, c.y + 2, c.z), `TREASURE +${fmt(r.gold)} gold`, '#FFF06A', 2.2)
      banner(`Treasure! +${fmt(r.gold)} gold · ${r.left} chest${r.left === 1 ? '' : 's'} left for you`, 3)
    } catch (e: any) {
      G.chestsLeft = 0
      banner(String(e?.message ?? e).slice(0, 70), 3)
    }
    chestBusy = false
  })
}

// ───────────────────────── the god takes you ─────────────────────────
const MOUTH = V(NECK.x, NECK.y + 4.0, NECK.z - 11.5)
let heartT = 0
let gazed = false

function startDevour() {
  G.phase = 'grab'
  G.phaseT = 0
  G.mining = false
  const p = me()
  play('g_grab')
  musicLevel(0.15)
  const yaw = (Math.atan2(NECK.x - p.x, NECK.z - p.z) * 180) / Math.PI
  const ht = Transform.getMutable(hand)
  ht.rotation = Quaternion.fromEulerDegrees(0, yaw + 180, 0)
  ht.scale = V(1, 1, 1)
  fly(hand, V(p.x + (NECK.x - p.x) * 0.15, p.y + 30, p.z + (NECK.z - p.z) * 0.15), V(p.x, p.y + 2.6, p.z), 1000, EasingFunction.EF_EASEINQUAD)
  bus.emit('ge', { n: G.name })
  feed(`${G.name} was taken by the god`, '#FF7A6A')
}

function devourStep(dt: number) {
  G.phaseT += dt
  const t = G.phaseT
  const p = me()
  if (t >= 1.05 && Transform.get(fist).position.y < -10 && t < 1.3) {
    const hp = Transform.get(hand).position
    Transform.getMutable(fist).rotation = Transform.get(hand).rotation
    Transform.getMutable(fist).position = hp
    Transform.getMutable(hand).position = HIDE
    Tween.deleteFrom(hand)
    fly(fist, hp, MOUTH, 1400, EasingFunction.EF_EASEQUAD)
    // up to the god's face: an invisible ledge in front of the mouth holds you there
    Transform.getMutable(platform).position = V(MOUTH.x, MOUTH.y - 1.4, MOUTH.z - 2.0)
    void movePlayerTo({ newRelativePosition: V(MOUTH.x, MOUTH.y - 1.0, MOUTH.z - 2.0), cameraTarget: V(NECK.x, NECK.y + 10, NECK.z) })
  }
  if (t >= 2.5 && G.devourFlash === 0) {
    G.devourFlash = 2.2
    play('g_devour')
    G.bag = 0
    void eaten().catch(() => 0)
    G.me.eaten++
  }
  if (t >= 4.4 && G.phase === 'grab') {
    G.phase = 'banished'
    G.phaseT = 0
    G.idle = 0
    Transform.getMutable(fist).position = HIDE
    goCastle()
  }
  void p
}
function banishedStep(dt: number) {
  G.phaseT += dt
  // still here (teleport declined)? back to the arrival
  if (G.phaseT > 1.5 && Transform.get(platform).position.y > -10) {
    Transform.getMutable(platform).position = HIDE
    void movePlayerTo({ newRelativePosition: V(LAYOUT.spawn[0], 0.3, LAYOUT.spawn[1]), cameraTarget: V(T.x, 20, T.z) })
    musicLevel(0.5)
  }
}

// ───────────────────────── the loop ─────────────────────────
let fullCd = 0
let modState = 'none'
let lastP: Vector3 | null = null
let atkT = 0
let sendT = 0

function nearestVein(p: Vector3) {
  let best = -1
  let bd = 1e9
  for (let i = 0; i < veins.length; i++) {
    const v = veins[i]
    const d = flat(p, v.x, v.z)
    if (d < bd) {
      bd = d
      best = i
    }
  }
  return { i: best, d: bd }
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
  if (G.comboT > 0) {
    G.comboT -= dt
    if (G.comboT <= 0) G.combo = 0
  }
  if (G.bannerT > 0) G.bannerT -= dt
  if (G.devourFlash > 0) G.devourFlash = Math.max(0.0001, G.devourFlash - dt)
  for (const f of G.feed) f.t -= dt
  G.feed = G.feed.filter((f) => f.t > 0)
  const p = me()
  const spd = lastP ? Math.hypot(p.x - lastP.x, p.z - lastP.z) / Math.max(dt, 1e-3) : 0
  lastP = V(p.x, p.y, p.z)
  // carrying a heavy bag to the tower is honest work: the god does not count it
  G.hauling = spd > 1.5 && G.bag >= G.kit.cap * 0.5
  G.inSanctuary = flat(p, LAYOUT.spawn[0], LAYOUT.spawn[1]) < LAYOUT.sanctuaryR
  G.onRing = flat(p, T.x, T.z) <= T.offerR + 0.3 && p.y < 3.5

  if (G.phase === 'grab') devourStep(dt)
  else if (G.phase === 'banished') banishedStep(dt)
  else {
    // ── mining ──
    const w = weapon()
    const nv = nearestVein(p)
    const reach = w.range + 1.9
    G.nearVein = nv.i >= 0 && nv.d <= reach
    const holding = (inputSystem.isPressed(InputAction.IA_POINTER) || inputSystem.isPressed(InputAction.IA_JUMP)) && !G.rulesOpen && !G.shopOpen
    G.mining = holding && G.nearVein && G.bag < G.kit.cap
    if (fullCd > 0) fullCd -= dt
    if (holding && G.nearVein && G.bag >= G.kit.cap && fullCd <= 0) {
      fullCd = 4
      play('g_full')
      banner(`${bagDef().name.toUpperCase()} IS FULL — carry it to the TOWER OF BABEL`, 3)
    }
    atkT -= dt
    if (G.mining && atkT <= 0) {
      const cd = Math.max(0.25, w.cd)
      atkT = cd
      G.combo = G.comboT > 0 ? G.combo + 1 : 1
      G.comboT = Math.max(COMBO.window, cd + 0.6)
      const nugget = Math.random() < NUGGET.chance
      const gain = (G.kit.rate || mineRate(G.kit.armory)) * (1 + G.kit.rankBonus) * comboMult(G.combo) * cd * (nugget ? NUGGET.mult : 1)
      G.bag = Math.min(G.kit.cap, G.bag + gain)
      G.lastGain = gain
      G.idle = 0
      mine.swing = 0.22
      const v = veins[nv.i]
      const hitAt = V(v.x + (p.x - v.x) * 0.25, v.y + 1.1 + Math.random() * 0.8, v.z + (p.z - v.z) * 0.25)
      spark(hitAt)
      coinFly(hitAt, bagPos(), 380)
      play('g_mine', 0.9 + Math.random() * 0.25)
      later(0.36, () => play('g_coin', 0.95 + Math.random() * 0.2))
      if (nugget) {
        floatText(V(hitAt.x, hitAt.y + 0.8, hitAt.z), `★ GOLDEN NUGGET ★  +${gain.toFixed(0)} BTC`, '#FFF06A', 2.2)
        for (let i = 0; i < 6; i++) coinFly(hitAt, bagPos(), 420, i * 0.06)
        play('g_tierup', 1.4)
      } else if (Math.random() < 0.5) floatText(V(hitAt.x, hitAt.y + 0.4, hitAt.z), `+${gain.toFixed(1)} BTC`, '#FFD86A', 1.2)
      if (G.combo > 0 && G.combo % COMBO.step === 0 && comboMult(G.combo) < COMBO.max + 0.01 && comboMult(G.combo) > comboMult(G.combo - 1)) banner(`GOLD RUSH ×${comboMult(G.combo).toFixed(2)}`, 1.2)
      if (G.bag >= G.kit.cap) {
        play('g_full')
        banner(`${bagDef().name.toUpperCase()} IS FULL — carry it to the TOWER OF BABEL`, 3)
        fullCd = 4
      }
    }
    // ── treasure from the fallen tower ──
    if (G.judgment > 0 && G.chestsLeft > 0 && !chestBusy) {
      for (let i = 0; i < chests.length; i++) {
        const c = chests[i]
        if (!c.open && flat(p, c.x, c.z) < 2.2 && Math.abs(p.y - c.y) < 3) {
          openChest(i)
          break
        }
      }
    }
    // ── offering ──
    if (G.onRing && G.bag >= 1 && !G.offering) void offer()
    // ── the god's patience ──
    if (G.inSanctuary || G.rulesOpen || G.shopOpen || G.offering || G.judgment > 0) G.idle = Math.max(0, G.idle - dt * 4)
    else if (!G.mining && !G.hauling) G.idle += dt
    if (G.idle >= BABEL.warnSec && !gazed) {
      gazed = true
      play('g_gaze')
      banner('THE GOD IS WATCHING YOU — MINE!', 3)
    }
    if (G.idle < BABEL.warnSec - 1) gazed = false
    if (G.idle >= BABEL.warnSec) {
      heartT -= dt
      if (heartT <= 0) {
        heartT = Math.max(0.45, 1.3 - hunting() * 0.8)
        play('g_heart')
      }
    }
    if (G.idle >= BABEL.idleSec) startDevour()
  }
  godLook(p, dt, G.phase === 'play' ? hunting() : 1)
  drawRig(mine, G.kit.bag, G.kit.armory, G.bag, G.kit.cap, dt, G.kit.tool ?? 0)

  // ── presence ──
  sendT -= dt
  if (sendT <= 0 && G.id) {
    sendT = 0.5
    bus.emit('gb', { id: G.id, n: G.name, b: Math.floor(G.bag), c: G.kit.cap, t: G.kit.bag, w: G.kit.armory, k: G.kit.tool ?? 0, m: G.mining ? 1 : 0 })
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
  setShopHandler(() => {
    G.shopOpen = true
    G.shopMsg = ''
  })
  sparks = new Pool('models/fx_spark.glb', 8)
  coins = new Pool('models/coin.glb', 30)
  for (let i = 0; i < 8; i++) floats.push(text(HIDE, '', 1.2, '#FFD86A', { billboard: true, outline: '#2A1A00' }))
  ring = ent('models/fx_ring.glb')
  pillar = ent('models/fx_pillar.glb')
  platform = ent(undefined, HIDE, undefined, V(4, 0.3, 4))
  MeshCollider.setBox(platform, ColliderLayer.CL_PHYSICS)
  for (const v of veins) pulse(v.glow, V(0.7, 0.7, 0.7), V(1.25, 1.25, 1.25), 1200 + Math.floor(Math.random() * 900))
  mine = makeRig()
  setTower(G.tower)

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
  bus.on('go', (d: any) => feed(`${String(d?.n ?? 'Hunter').slice(0, 20)} offered ${fmt(Number(d?.a) || 0)} BTC`, '#FFD86A'))
  bus.on('ge', (d: any) => feed(`${String(d?.n ?? 'Hunter').slice(0, 20)} was taken by the god`, '#FF7A6A'))
  bus.on('gt', (d: any) => banner(`✦ ${TOWERS[Math.max(0, Math.min(10, Number(d?.t) || 0))].name.toUpperCase()} RISES ✦  (${String(d?.n ?? '').slice(0, 20)} laid the stone)`, 6))

  engine.addSystem(step)
  engine.addSystem((dt) => {
    if (!G.id) {
      const pl = getPlayer()
      if (pl) {
        G.id = pl.userId.toLowerCase()
        G.name = (pl.name || 'Hunter').slice(0, 32)
      }
    }
    if (busy) return
    if (!G.online) {
      enterT -= dt
      if (enterT <= 0 && G.id) {
        enterT = 5
        busy = true
        executeTask(async () => {
          void pingServer()
          await connect()
          busy = false
        })
      }
      return
    }
    pollT += dt
    if (pollT >= (G.judgment > 0 ? 2 : 5) && !G.offering) {
      pollT = 0
      busy = true
      executeTask(async () => {
        try {
          applyState(G.guest ? await publicState() : await myState())
        } catch {}
        busy = false
      })
    }
  })
  // E closes the rules (the cursor is usually locked), then toggles AUTO MINE
  engine.addSystem(() => {
    const e = inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN)
    if (G.rulesOpen) {
      if (e || inputSystem.isTriggered(InputAction.IA_POINTER, PointerEventType.PET_DOWN)) G.rulesOpen = false
      return
    }
    if (e && G.shopOpen) G.shopOpen = false
    // near a vein SPACE mines instead of jumping
    const want = G.phase === 'grab' ? 'all' : G.nearVein && G.phase === 'play' ? 'jump' : 'none'
    if (want !== modState) {
      modState = want
      if (want === 'all') InputModifier.createOrReplace(engine.PlayerEntity, { mode: InputModifier.Mode.Standard({ disableAll: true }) })
      else if (want === 'jump') InputModifier.createOrReplace(engine.PlayerEntity, { mode: InputModifier.Mode.Standard({ disableJump: true, disableDoubleJump: true, disableGliding: true }) })
      else InputModifier.deleteFrom(engine.PlayerEntity)
    }
  })
}
export { bagCap, bagTier }
