// WOW SKY ACES: fly a small jet over a pixel archipelago, guns fire by themselves at whatever sits in the gunsight,
// hold an enemy in the sight to LOCK and fire a homing missile. Waves of AI fighters (a bomber every 5th wave);
// every kill pays gold (shared with WOW Nightswarm) that buys upgrades, and the plane evolves as it grows stronger.
import {
  engine, Entity, Transform, GltfContainer, Tween, EasingFunction, inputSystem, InputAction, PointerEventType, MainCamera, VirtualCamera,
  Billboard, BillboardMode, executeTask
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion } from '@dcl/sdk/math'
import { MessageBus } from '@dcl/sdk/message-bus'
import { getPlayer } from '@dcl/sdk/players'
import { movePlayerTo } from '~system/RestrictedActions'
import { STATS, Stat, Ups, ZERO, statsOf, tierOf, upCost, SKY, fmt } from './defs'
import * as api from './api'
import type { Top } from './api'
import { LAYOUT } from './layout'
import { V, ent, text, setText, HIDE, yawQ, free, blocked, groundY, CEIL, PAD, PAD_SCALE, BOOTH, HANGAR, setFlyHandler, setPadJet } from './world'
import { play } from './sfx'
import { t } from './i18n'

// ───────────────────────── state ─────────────────────────
export const G = {
  name: 'Pilot',
  id: '',
  online: false,
  guest: false,
  bank: 0,
  ups: { ...ZERO } as Ups,
  best: 0,
  kills: 0,
  top: [] as Top[],
  langOpen: true,
  rulesOpen: true,
  hangarOpen: false,
  flying: false,
  hp: 100,
  maxHp: 100,
  wave: 0,
  left: 0,
  missiles: 2,
  reloadT: 0,
  locked: false,
  lockFrac: 0,
  boosting: false,
  warn: '' as '' | 'edge' | 'ceil' | 'low',
  earned: 0,
  runKills: 0,
  wingman: false,
  padX: 0,
  padY: 0,
  padBoost: false,
  banner: '',
  bannerT: 0,
  msg: '',
  busy: false,
  dead: false,
  results: null as null | { wave: number; kills: number; gold: number },
  spd: 0,
  alt: 0,
  hdg: 0,
  pitch: 0,
  roll: 0,
  vs: 0,
  g: 1
}
export function banner(s: string, sec = 2.5) {
  G.banner = s
  G.bannerT = sec
}
const timers: { t: number; fn: () => void }[] = []
const later = (s: number, fn: () => void) => timers.push({ t: s, fn })
const fwdOf = (yaw: number, pitch: number) => {
  const cp = Math.cos((pitch * Math.PI) / 180)
  return V(Math.sin((yaw * Math.PI) / 180) * cp, Math.sin((pitch * Math.PI) / 180), Math.cos((yaw * Math.PI) / 180) * cp)
}
const rotOf = (yaw: number, pitch: number, roll: number) => Quaternion.fromEulerDegrees(-pitch, yaw, roll)
const wrap = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v))
/** angle (deg) between the forward vector and the direction to p */
function offAngle(from: Vector3, fwd: Vector3, p: Vector3) {
  const d = Vector3.subtract(p, from)
  const l = Vector3.length(d)
  if (l < 0.01) return 0
  return (Math.acos(clamp(Vector3.dot(fwd, Vector3.scale(d, 1 / l)), -1, 1)) * 180) / Math.PI
}
/** the world is a miniature: everything that flies is K times the size it would be */
const K = 0.5
const JET_SCALE = 0.38
/** steer away from the estate edge and the canyon walls: a yaw to head for, or null when the way ahead is clear */
function edgeYaw(p: Vector3, yaw: number, look: number) {
  const ok = (a: number) => {
    const f = fwdOf(a, 0)
    for (const d of [look * 0.5, look]) if (!free(p.x + f.x * d, p.z + f.z * d, 1.4)) return false
    return true
  }
  if (ok(yaw)) return null
  for (const o of [30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180]) if (ok(yaw + o)) return yaw + o
  // nothing clear ahead: head for the middle of the nearest owned cell
  let best: readonly number[] = LAYOUT.spawns[0]
  let bd = 1e9
  for (const s of LAYOUT.spawns) {
    const d = Math.hypot(s[0] - p.x, s[1] - p.z)
    if (d < bd) {
      bd = d
      best = s
    }
  }
  return (Math.atan2(best[0] - p.x, best[1] - p.z) * 180) / Math.PI
}

// ───────────────────────── finding the way around the notch ─────────────────────────
const NAV = LAYOUT.nav
const NAVE = LAYOUT.navE as unknown as readonly (readonly number[])[]
/** a clear line of flight between two points */
function los(ax: number, az: number, bx: number, bz: number) {
  const n = Math.max(2, Math.ceil(Math.hypot(bx - ax, bz - az) / 1.2))
  for (let k = 1; k < n; k++) if (!free(ax + ((bx - ax) * k) / n, az + ((bz - az) * k) / n, 0.9)) return false
  return true
}
/** distance along the graph from every node to the target point (refreshed now and then) */
let navD: number[] = []
let navFor = { x: 1e9, z: 1e9 }
function navTo(tx: number, tz: number) {
  if (Math.hypot(tx - navFor.x, tz - navFor.z) < 3 && navD.length) return
  navFor = { x: tx, z: tz }
  navD = NAV.map((n) => (los(n[0], n[1], tx, tz) ? Math.hypot(n[0] - tx, n[1] - tz) : 1e9))
  // a few relaxation passes (Bellman-Ford; the graph is small)
  for (let it = 0; it < 12; it++) {
    let changed = false
    for (let i = 0; i < NAV.length; i++)
      for (const j of NAVE[i]) {
        const d = navD[j] + Math.hypot(NAV[i][0] - NAV[j][0], NAV[i][1] - NAV[j][1])
        if (d < navD[i] - 0.01) {
          navD[i] = d
          changed = true
        }
      }
    if (!changed) break
  }
}
/** where to head from (x, z) to reach (tx, tz): the target itself when it is in sight, else the best visible node */
function navStep(x: number, z: number, tx: number, tz: number): [number, number] {
  if (los(x, z, tx, tz)) return [tx, tz]
  navTo(tx, tz)
  let best = -1
  let bv = 1e9
  const order = NAV.map((n, i) => [Math.hypot(n[0] - x, n[1] - z), i] as [number, number]).sort((a, b) => a[0] - b[0])
  let tried = 0
  for (const [d, i] of order) {
    if (tried >= 8) break
    if (d < 1.5 && navD[i] < 1e8) {
      // standing on the node: go on to its best neighbour
      for (const j of NAVE[i]) if (navD[j] + Math.hypot(NAV[j][0] - x, NAV[j][1] - z) < bv) {
        bv = navD[j] + Math.hypot(NAV[j][0] - x, NAV[j][1] - z)
        best = j
      }
      if (best >= 0) break
    }
    if (navD[i] >= 1e8) continue
    tried++
    if (!los(x, z, NAV[i][0], NAV[i][1])) continue
    const v = d + navD[i]
    if (v < bv) {
      bv = v
      best = i
    }
  }
  return best >= 0 ? [NAV[best][0], NAV[best][1]] : [tx, tz]
}

// ───────────────────────── fx pools ─────────────────────────
class Pool {
  items: Entity[] = []
  i = 0
  constructor(src: string, n: number) {
    for (let k = 0; k < n; k++) this.items.push(ent(src))
  }
  next() {
    const e = this.items[this.i]
    this.i = (this.i + 1) % this.items.length
    return e
  }
}
let puffs: Pool
let smokes: Pool
let booms: Pool
let tracers: Pool
let etracers: Pool
function puff(p: Vector3, size: number, life: number, smoke = false) {
  const e = (smoke ? smokes : puffs).next()
  const t = Transform.getMutable(e)
  t.position = p
  t.rotation = Quaternion.fromEulerDegrees(Math.random() * 90, Math.random() * 90, 0)
  Tween.createOrReplace(e, { mode: Tween.Mode.Scale({ start: V(size, size, size), end: V(0, 0, 0) }), duration: life * 1000, easingFunction: EasingFunction.EF_EASEINQUAD })
}
function boom(p: Vector3, size: number) {
  const e = booms.next()
  Transform.getMutable(e).position = p
  Tween.createOrReplace(e, { mode: Tween.Mode.Scale({ start: V(size * 0.4, size * 0.4, size * 0.4), end: V(0, 0, 0) }), duration: 700, easingFunction: EasingFunction.EF_EASEINQUAD })
  for (let k = 0; k < 4; k++) puff(V(p.x + (Math.random() - 0.5) * size, p.y + (Math.random() - 0.5) * size, p.z + (Math.random() - 0.5) * size), size * 0.5, 1.4, true)
  play('s_boom', 0.85 + Math.random() * 0.3)
}
function tracer(from: Vector3, to: Vector3, enemy = false) {
  const e = (enemy ? etracers : tracers).next()
  const tr = Transform.getMutable(e)
  tr.rotation = Quaternion.lookRotation(Vector3.subtract(to, from))
  tr.scale = V(0.45, 0.45, 0.45)
  Tween.createOrReplace(e, { mode: Tween.Mode.Move({ start: from, end: to }), duration: 110, easingFunction: EasingFunction.EF_LINEAR })
  later(0.12, () => (Transform.getMutable(e).position = HIDE))
}

// ───────────────────────── the player's plane ─────────────────────────
let jet: Entity
let camE: Entity
let lookE: Entity
let lockE: Entity
const P = { pos: V(0, 0, 0), yaw: 0, pitch: 0, roll: 0, speed: 0, gunT: 0, puffT: 0, hitT: 0 }
let S = statsOf(ZERO)
let tier = 0
let jetTier = -1
function setJet(tr: number) {
  if (tr === jetTier) return
  jetTier = tr
  GltfContainer.createOrReplace(jet, { src: `models/jet_${tr}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
}

// ───────────────────────── enemies ─────────────────────────
type Foe = { e: Entity; pos: Vector3; yaw: number; pitch: number; roll: number; speed: number; hp: number; max: number; boss: boolean; fireT: number; burst: number; alive: boolean; smokeT: number; wobble: number; planT: number; goal: [number, number] | null; prev: Vector3 }
const foes: Foe[] = []
let lockTarget: Foe | null = null
let lockT = 0
type Missile = { e: Entity; pos: Vector3; dir: Vector3; target: Foe | null; life: number; smokeT: number }
const missiles: Missile[] = []
let missilePool: Pool
let waveT = 0
let toSpawn = 0
let spawnT = 0
const pending = { kills: 0, boss: 0, waves: 0 }
let flushT = 0

function spawnFoe(boss: boolean) {
  const s = LAYOUT.spawns[Math.floor(Math.random() * LAYOUT.spawns.length)]
  const e = ent(boss ? 'models/bomber.glb' : 'models/drone.glb')
  const hp = boss ? 320 + G.wave * 40 : 16 + G.wave * 4
  const y = Math.min(CEIL - 8, Math.max(groundY(s[0], s[1]) + 8, 16 + Math.random() * 44))
  const f: Foe = {
    e, pos: V(s[0], y, s[1]), yaw: Math.random() * 360, pitch: 0, roll: 0, speed: (boss ? 6.5 : 7.8 + Math.min(3, G.wave * 0.2)) * K,
    hp, max: hp, boss, fireT: 1.5 + Math.random() * 2, burst: 0, alive: true, smokeT: 0, wobble: Math.random() * 10, planT: Math.random() * 0.6, goal: null, prev: V(s[0], y, s[1])
  }
  Transform.getMutable(e).scale = boss ? V(0.5, 0.5, 0.5) : V(0.5, 0.5, 0.5)
  foes.push(f)
}
function killFoe(f: Foe) {
  f.alive = false
  boom(f.pos, f.boss ? 2.2 : 1.1)
  engine.removeEntity(f.e)
  const g = f.boss ? SKY.bossGold[0] + SKY.bossGold[1] * G.wave : SKY.droneGold[0] + SKY.droneGold[1] * G.wave
  const gold = Math.floor(g * (G.wingman ? SKY.wingmanMult : 1))
  G.earned += gold
  G.runKills++
  pending.kills++
  if (f.boss) pending.boss++
  play('s_coin')
  floatGold(f.pos, `+${fmt(gold)}`)
  if (lockTarget === f) lockTarget = null
}
let floats: Entity[] = []
let floatI = 0
function floatGold(p: Vector3, s: string) {
  const e = floats[floatI]
  floatI = (floatI + 1) % floats.length
  setText(e, s)
  Tween.createOrReplace(e, { mode: Tween.Mode.Move({ start: V(p.x, p.y + 0.5, p.z), end: V(p.x, p.y + 2, p.z) }), duration: 1200, easingFunction: EasingFunction.EF_EASEOUTQUAD })
  later(1.25, () => (Transform.getMutable(e).position = HIDE))
}
function damageFoe(f: Foe, d: number) {
  if (!f.alive) return
  f.hp -= d
  if (f.hp <= 0) killFoe(f)
}

function nextWave() {
  G.wave++
  const boss = G.wave % 5 === 0
  toSpawn = boss ? 1 + Math.floor(G.wave / 2) : 2 + G.wave
  G.left = toSpawn
  spawnT = 0.5
  bossNext = boss
  banner(boss ? t('bossWave', { n: G.wave }) : t('waveN', { n: G.wave }), 2.5)
  play('s_wave')
}
let bossNext = false

// ───────────────────────── take off / land ─────────────────────────
export function takeOff() {
  if (G.flying || G.langOpen || G.rulesOpen) return
  S = statsOf(G.ups)
  tier = tierOf(G.ups)
  setJet(tier)
  G.flying = true
  G.dead = false
  G.results = null
  G.hangarOpen = false
  G.hp = G.maxHp = S.hp
  G.missiles = S.missiles
  G.reloadT = 0
  G.wave = 0
  G.earned = 0
  G.runKills = 0
  pending.kills = pending.boss = pending.waves = 0
  P.pos = V(PAD.x, PAD.y + 0.5, PAD.z + 1)
  P.yaw = 0
  P.pitch = 12
  P.roll = 0
  P.speed = S.speed
  lastGood = P.pos
  Transform.getMutable(jet).position = P.pos
  void movePlayerTo({ newRelativePosition: BOOTH })
  Transform.getMutable(camE).position = V(P.pos.x, P.pos.y + 1.2, P.pos.z - 3.5)
  MainCamera.createOrReplace(engine.CameraEntity, { virtualCameraEntity: camE })
  Transform.getMutable(PADJET()).scale = V(0, 0, 0)
  waveT = 2.0
  toSpawn = 0
  play('s_level', 0.8)
  if (!G.guest && G.online)
    executeTask(async () => {
      try {
        await api.takeoff(G.name)
      } catch {}
    })
}
const PADJET = () => padJetRef
let padJetRef: Entity
function land(dead: boolean) {
  G.flying = false
  G.dead = dead
  MainCamera.createOrReplace(engine.CameraEntity, {})
  Transform.getMutable(jet).position = HIDE
  Transform.getMutable(lockE).position = HIDE
  for (const f of foes) if (f.alive) engine.removeEntity(f.e)
  foes.length = 0
  for (const m of missiles) Transform.getMutable(m.e).position = HIDE
  missiles.length = 0
  lockTarget = null
  G.locked = false
  void movePlayerTo({ newRelativePosition: V(HANGAR.x + 1.5, HANGAR.y + 0.3, HANGAR.z + 8.5), cameraTarget: PAD })
  Transform.getMutable(PADJET()).scale = V(PAD_SCALE, PAD_SCALE, PAD_SCALE)
  G.results = { wave: G.wave, kills: G.runKills, gold: G.earned }
  void flush(true)
}
export const landNow = () => {
  if (G.flying) land(false)
}

async function flush(force = false) {
  if (G.guest || !G.online) return
  if (!force && pending.kills === 0 && pending.waves === 0) return
  const r = { kills: pending.kills, boss: pending.boss, waves: pending.waves, wave: Math.max(1, G.wave), wingman: G.wingman }
  pending.kills = pending.boss = pending.waves = 0
  try {
    const me = await api.reward(G.name, r)
    if (typeof me.bank === 'number') G.bank = me.bank
    if (me.top) G.top = me.top
    if (typeof me.best === 'number') G.best = me.best
  } catch {}
}

// ───────────────────────── upgrades ─────────────────────────
export function buyUp(stat: Stat) {
  if (G.busy) return
  if (G.guest) return banner(t('guest'), 3)
  if (G.bank < upCost(G.ups[stat])) return
  G.busy = true
  executeTask(async () => {
    try {
      const r = await api.upgrade(G.name, stat)
      if (r.ups) {
        const before = tierOf(G.ups)
        G.ups = r.ups
        G.bank = r.bank
        if (r.ok === false) G.msg = String(r.error ?? '')
        else {
          G.msg = ''
          play('s_level')
          const after = tierOf(G.ups)
          setPadJet(after)
          if (after > before) banner(t('evolved'), 4)
        }
      }
    } catch (e: any) {
      G.msg = String(e?.message ?? e).slice(0, 60)
    }
    G.busy = false
  })
}

// ───────────────────────── the loop ─────────────────────────
const bus = new MessageBus()
type Other = { e: Entity; tag: Entity; pos: Vector3; to: Vector3; yaw: number; pitch: number; roll: number; tier: number; last: number }
const others = new Map<string, Other>()
let sendT = 0

let lastGood = V(0, 0, 0)
let bounced = false
function flyStep(dt: number) {
  ;(globalThis as any).__skyP = { cam: Transform.get(camE).position, pos: P.pos, yaw: P.yaw, pitch: P.pitch, foes: foes.filter((f) => f.alive).map((f) => f.pos), wave: G.wave, hp: G.hp, kills: G.runKills, gold: G.earned, warn: G.warn, locked: G.locked, fire: fireMissile, nav: navStep }
  // ── input: keys / joystick / on-screen pad ──
  let turn = 0
  let climb = 0
  if (inputSystem.isPressed(InputAction.IA_LEFT)) turn -= 1
  if (inputSystem.isPressed(InputAction.IA_RIGHT)) turn += 1
  if (inputSystem.isPressed(InputAction.IA_FORWARD)) climb += 1
  if (inputSystem.isPressed(InputAction.IA_BACKWARD)) climb -= 1
  turn = clamp(turn + G.padX, -1, 1)
  climb = clamp(climb + G.padY, -1, 1)
  G.boosting = inputSystem.isPressed(InputAction.IA_JUMP) || G.padBoost
  if (inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN) || inputSystem.isTriggered(InputAction.IA_SECONDARY, PointerEventType.PET_DOWN)) fireMissile()

  // ── the estate edge / ceiling / ground take over the stick ──
  G.warn = ''
  const wantYaw: number | null = edgeYaw(P.pos, P.yaw, 3 + P.speed * 0.6)
  if (wantYaw !== null) {
    G.warn = 'edge'
    turn = clamp(wrap(wantYaw - P.yaw) / 30, -1, 1)
  }
  const gy = groundY(P.pos.x, P.pos.z)
  if (P.pos.y > CEIL - 6) {
    climb = Math.min(climb, -0.6)
    G.warn = 'ceil'
  }
  const f0 = fwdOf(P.yaw, 0)
  const ahead = Math.max(groundY(P.pos.x + f0.x * 3, P.pos.z + f0.z * 3), groundY(P.pos.x + f0.x * 6, P.pos.z + f0.z * 6))
  if (P.pos.y < gy + 2 || (ahead < LAYOUT.block && P.pos.y < ahead + 1.5)) {
    climb = Math.max(climb, 0.8)
    G.warn = 'low'
  }
  // ── flight model: bank to turn, pull to tighten, energy (climbing bleeds speed, diving builds it) ──
  const MAXBANK = 72
  const bankTarget = -turn * MAXBANK
  const rollRate = turn !== 0 ? 170 : 95
  P.roll += clamp(bankTarget - P.roll, -rollRate * dt, rollRate * dt)
  const bank = (P.roll * Math.PI) / 180
  const sb = Math.sin(-bank)
  const cbank = Math.cos(bank)
  // the lift vector turns the plane; pulling back while banked tightens the turn
  P.yaw += (S.turn * (sb / Math.sin((MAXBANK * Math.PI) / 180)) + climb * sb * 30) * dt
  const pitchRate = 60 * cbank
  const pitchTarget = clamp(P.pitch + climb * pitchRate * 0.6, -70, 70)
  P.pitch += clamp(pitchTarget - P.pitch, -pitchRate * dt, pitchRate * dt)
  if (climb === 0) P.pitch -= P.pitch * Math.min(1, dt * 0.35)             // trimmed: drifts back to level
  P.pitch -= Math.abs(sb) * 6 * dt * (climb > 0 ? 0 : 1)                    // a banked plane sinks unless you pull
  const target = S.speed * (G.boosting ? S.boost : 1)
  const grav = -Math.sin((P.pitch * Math.PI) / 180) * 3.2
  P.speed += (clamp(target - P.speed, -2.5, 2.5) * 1.2 + grav) * dt
  P.speed = clamp(P.speed, S.speed * 0.55, S.speed * S.boost * 1.25)
  G.g = 1 / Math.max(0.3, cbank) + Math.max(0, climb) * 1.5
  const f = fwdOf(P.yaw, P.pitch)
  const prev = P.pos
  P.pos = Vector3.add(P.pos, Vector3.scale(f, P.speed * dt))
  P.pos.y = Math.min(CEIL, P.pos.y)
  if (!free(P.pos.x, P.pos.z, 0.8)) {
    // never leave the estate / fly into the canyon wall: back to the last good spot, turned around
    P.pos = V(lastGood.x, prev.y, lastGood.z)
    if (!bounced) P.yaw += 180
    bounced = true
  } else bounced = false
  const gy2 = groundY(P.pos.x, P.pos.z)
  if (P.pos.y < gy2 + 0.4) {
    if (gy2 - prev.y > 1.2) {
      // flew into a cliff / a sea stack: knocked back
      const kb = V(prev.x - f.x * 0.6, prev.y, prev.z - f.z * 0.6)
      P.pos = free(kb.x, kb.z, 0.8) && groundY(kb.x, kb.z) < prev.y ? kb : V(lastGood.x, Math.max(prev.y, groundY(lastGood.x, lastGood.z) + 1), lastGood.z)
      P.yaw += 150
      P.pitch = 10
      puff(P.pos, 0.5, 0.8, true)
      hurt(10, true)
    } else {
      // scraped the ground / the sea
      P.pos.y = gy2 + 0.9
      P.pitch = 25
      hurt(12, true)
    }
  }
  if (free(P.pos.x, P.pos.z, 0.8) && P.pos.y > groundY(P.pos.x, P.pos.z) + 0.3) lastGood = P.pos
  const tr = Transform.getMutable(jet)
  tr.position = P.pos
  tr.rotation = rotOf(P.yaw, P.pitch, P.roll)
  tr.scale = V(JET_SCALE, JET_SCALE, JET_SCALE)
  // contrails
  P.puffT -= dt
  if (P.puffT <= 0) {
    P.puffT = 0.05
    const rgt = V(Math.cos((P.yaw * Math.PI) / 180), 0, -Math.sin((P.yaw * Math.PI) / 180))
    for (const s of [-1, 1]) puff(Vector3.add(Vector3.subtract(P.pos, Vector3.scale(f, 0.32)), Vector3.scale(rgt, s * 0.44)), G.boosting ? 0.1 : 0.07, 0.9)
    if (G.hp < G.maxHp * 0.35) puff(Vector3.subtract(P.pos, Vector3.scale(f, 0.42)), 0.2, 1.2, true)
  }
  // ── the chase camera ──
  const flat = fwdOf(P.yaw, P.pitch * 0.5)
  const side = V(Math.cos((P.yaw * Math.PI) / 180), 0, -Math.sin((P.yaw * Math.PI) / 180))
  const sway = (P.roll / MAXBANK) * 0.4
  const want = V(P.pos.x - flat.x * 2.5 + side.x * sway, P.pos.y + 0.7 - flat.y * 2.5, P.pos.z - flat.z * 2.5 + side.z * sway)
  const ct = Transform.getMutable(camE)
  const k = Math.min(1, dt * 4.5)
  let cp = V(ct.position.x + (want.x - ct.position.x) * k, ct.position.y + (want.y - ct.position.y) * k, ct.position.z + (want.z - ct.position.z) * k)
  // the camera never pokes through a wall (nothing outside may show): pull it in towards the plane
  for (const q of [1, 0.75, 0.5, 0.25, 0]) {
    const c = Vector3.lerp(P.pos, cp, q)
    if (q === 0 || free(c.x, c.z, 0.35)) {
      cp = c
      break
    }
  }
  const cg = groundY(cp.x, cp.z)
  if (cg < LAYOUT.block && cp.y < cg + 0.5) cp = V(cp.x, cg + 0.5, cp.z)
  ct.position = V(cp.x, Math.min(cp.y, CEIL + 1.5), cp.z)
  Transform.getMutable(lookE).position = Vector3.add(Vector3.add(P.pos, Vector3.scale(f, 5)), V(0, 0.2, 0))
  // instruments
  G.spd = P.speed
  G.alt = P.pos.y - LAYOUT.water
  G.hdg = ((P.yaw % 360) + 360) % 360
  G.pitch = P.pitch
  G.roll = P.roll
  G.vs = (P.pos.y - prev.y) / Math.max(dt, 0.001)

  // ── guns: fire by themselves at anything in the gunsight ──
  P.gunT -= dt
  let gunTarget: Foe | null = null
  let best = 1e9
  for (const fo of foes) {
    if (!fo.alive) continue
    const d = Vector3.distance(P.pos, fo.pos)
    if (d > S.gunRange) continue
    const a = offAngle(P.pos, f, fo.pos)
    if (a < (fo.boss ? 18 : 14) && a * d < best) {
      best = a * d
      gunTarget = fo
    }
  }
  if (gunTarget && P.gunT <= 0) {
    P.gunT = 1 / S.gunRate
    const nose = Vector3.add(P.pos, Vector3.scale(f, 0.6))
    tracer(nose, gunTarget.pos)
    play('s_gun', 0.9 + Math.random() * 0.2)
    damageFoe(gunTarget, S.gunDmg)
  }
  // ── lock-on ──
  let cand: Foe | null = null
  let cb = 1e9
  for (const fo of foes) {
    if (!fo.alive) continue
    const d = Vector3.distance(P.pos, fo.pos)
    if (d > S.lockRange) continue
    const a = offAngle(P.pos, f, fo.pos)
    if (a < S.lockCone && a < cb) {
      cb = a
      cand = fo
    }
  }
  if (cand && cand === lockTarget) lockT += dt
  else {
    lockTarget = cand
    lockT = 0
  }
  const wasLocked = G.locked
  G.lockFrac = lockTarget ? Math.min(1, lockT / S.lockTime) : 0
  G.locked = !!lockTarget && lockT >= S.lockTime
  if (lockTarget && !G.locked) play('s_lock')
  if (G.locked && !wasLocked) play('s_locked')
  const lt = Transform.getMutable(lockE)
  if (lockTarget) {
    lt.position = lockTarget.pos
    const s = G.locked ? (lockTarget.boss ? 1.1 : 0.6) : (lockTarget.boss ? 1.1 : 0.6) * (2.2 - G.lockFrac)
    lt.scale = V(s, s, s)
  } else lt.position = HIDE
  // ── missiles reload ──
  if (G.missiles < S.missiles) {
    G.reloadT += dt
    if (G.reloadT >= S.reload) {
      G.reloadT = 0
      G.missiles++
    }
  } else G.reloadT = 0

  // ── waves ──
  if (toSpawn > 0) {
    spawnT -= dt
    if (spawnT <= 0) {
      spawnT = 0.9
      const boss = bossNext && toSpawn === 1 + Math.floor(G.wave / 2)
      spawnFoe(boss)
      toSpawn--
    }
  }
  const alive = foes.filter((x) => x.alive).length
  G.left = alive + toSpawn
  if (G.left === 0) {
    waveT -= dt
    if (waveT <= 0) {
      if (G.wave > 0) {
        pending.waves++
        const g = Math.floor(SKY.waveGold * G.wave * (G.wingman ? SKY.wingmanMult : 1))
        G.earned += g
        G.hp = Math.min(G.maxHp, G.hp + G.maxHp * 0.3)
        banner(t('waveClear', { g: fmt(g) }), 2.2)
        play('s_level', 1.2)
      }
      waveT = 3.0
      later(2.4, () => {
        if (G.flying) nextWave()
      })
      toSpawn = -1
    }
  } else if (toSpawn < 0) toSpawn = 0
  for (let i = foes.length - 1; i >= 0; i--) if (!foes[i].alive) foes.splice(i, 1)

  // ── save gold now and then ──
  flushT -= dt
  if (flushT <= 0) {
    flushT = 8
    void flush()
  }
}
let wavePending = false
void wavePending

function fireMissile() {
  if (!G.flying) return
  if (G.missiles <= 0) return
  const target = G.locked ? lockTarget : null
  const f = fwdOf(P.yaw, P.pitch)
  const e = missilePool.next()
  const m: Missile = { e, pos: Vector3.add(P.pos, V(0, -0.15, 0)), dir: f, target, life: 4.5, smokeT: 0 }
  missiles.push(m)
  G.missiles--
  play('s_missile')
}
export const missileBtn = () => fireMissile()

function hurt(d: number, crash = false) {
  if (!G.flying) return
  G.hp -= d
  play(crash ? 's_boom' : 's_hit', 0.9 + Math.random() * 0.2)
  if (G.hp <= 0) {
    G.hp = 0
    boom(P.pos, 2)
    play('s_down')
    banner(t('shotDown'), 4)
    land(true)
  }
}

function foeStep(f: Foe, dt: number) {
  const toP = Vector3.subtract(P.pos, f.pos)
  const dist = Vector3.length(toP)
  // aim: chase the player (lead the shot a little); bosses cruise and turret-fire
  const lead = Vector3.add(P.pos, Vector3.scale(fwdOf(P.yaw, P.pitch), Math.min(5, dist * 0.25)))
  // out of sight behind the rock: follow the flight graph
  f.planT -= dt
  if (f.planT <= 0) {
    f.planT = 0.6
    const g = navStep(f.pos.x, f.pos.z, P.pos.x, P.pos.z)
    f.goal = g[0] === P.pos.x && g[1] === P.pos.z ? null : g
  }
  const want = f.goal ? V(f.goal[0] - f.pos.x, P.pos.y - f.pos.y, f.goal[1] - f.pos.z) : Vector3.subtract(lead, f.pos)
  f.wobble += dt
  let wy = (Math.atan2(want.x, want.z) * 180) / Math.PI + (f.boss || f.goal ? 0 : Math.sin(f.wobble * 0.7) * 25)
  let wp = clamp((Math.atan2(want.y, Math.hypot(want.x, want.z)) * 180) / Math.PI, -30, 30)
  if (dist < 3 && !f.boss) wy += 90   // break off, no collisions
  const ey = edgeYaw(f.pos, f.yaw, 5)
  if (ey !== null) wy = ey
  const gy = groundY(f.pos.x, f.pos.z)
  const fa = fwdOf(f.yaw, 0)
  const ahd = groundY(f.pos.x + fa.x * 4, f.pos.z + fa.z * 4)
  if (f.pos.y < gy + 3 || (ahd < LAYOUT.block && f.pos.y < ahd + 2)) wp = 30
  if (f.pos.y > CEIL - 6) wp = -20
  const turnRate = f.boss ? 25 : 52 + Math.min(40, G.wave * 2.5)
  const dy = clamp(wrap(wy - f.yaw), -turnRate * dt, turnRate * dt)
  f.yaw += dy
  f.pitch += clamp(wp - f.pitch, -50 * dt, 50 * dt)
  f.roll += clamp((-dy / Math.max(dt, 0.001)) * 0.6 - f.roll, -120 * dt, 120 * dt)
  const fw = fwdOf(f.yaw, f.pitch)
  f.pos = Vector3.add(f.pos, Vector3.scale(fw, f.speed * dt))
  if (!free(f.pos.x, f.pos.z, 0.8)) {
    f.pos = f.prev
    f.yaw += 180
    f.planT = 0
  } else f.prev = f.pos
  const g2 = groundY(f.pos.x, f.pos.z)
  f.pos = V(f.pos.x, clamp(f.pos.y, (g2 < LAYOUT.block ? g2 : gy) + 1.2, CEIL), f.pos.z)
  const tr = Transform.getMutable(f.e)
  tr.position = f.pos
  tr.rotation = rotOf(f.yaw, f.pitch, clamp(f.roll, -60, 60))
  if (f.hp < f.max * 0.5) {
    f.smokeT -= dt
    if (f.smokeT <= 0) {
      f.smokeT = 0.12
      puff(Vector3.subtract(f.pos, Vector3.scale(fw, 0.42)), 0.2, 1.0, true)
    }
  }
  // fire: bursts when the player sits in front of the nose (bosses: any direction, close)
  f.fireT -= dt
  const facing = offAngle(f.pos, fw, P.pos)
  const canShoot = f.boss ? dist < 12 : facing < 12 && dist < 13
  if (canShoot && f.fireT <= 0) {
    f.burst++
    f.fireT = f.burst % 5 === 0 ? 1.8 + Math.random() : 0.22
    const hit = Math.random() < (f.boss ? 0.25 : 0.2 + Math.min(0.2, G.wave * 0.01))
    const miss = V((Math.random() - 0.5) * 2, (Math.random() - 0.5) * 1.5, (Math.random() - 0.5) * 2)
    tracer(Vector3.add(f.pos, Vector3.scale(fw, 0.5)), hit ? P.pos : Vector3.add(P.pos, miss), true)
    if (hit) hurt(f.boss ? 4 : 2.5 + Math.min(4, G.wave * 0.15))
  }
}

function missileStep(m: Missile, dt: number) {
  m.life -= dt
  if (m.target && m.target.alive) {
    const want = Vector3.normalize(Vector3.subtract(m.target.pos, m.pos))
    const k = Math.min(1, dt * 5)
    m.dir = Vector3.normalize(Vector3.lerp(m.dir, want, k))
  }
  m.pos = Vector3.add(m.pos, Vector3.scale(m.dir, 26 * K * dt))
  const tr = Transform.getMutable(m.e)
  tr.position = m.pos
  tr.rotation = Quaternion.lookRotation(m.dir)
  tr.scale = V(0.5, 0.5, 0.5)
  m.smokeT -= dt
  if (m.smokeT <= 0) {
    m.smokeT = 0.04
    puff(Vector3.subtract(m.pos, Vector3.scale(m.dir, 0.25)), 0.15, 0.8)
  }
  for (const f of foes) {
    if (!f.alive) continue
    if (Vector3.distance(f.pos, m.pos) < (f.boss ? 1.3 : 0.75)) {
      damageFoe(f, S.missileDmg)
      boom(m.pos, 1)
      m.life = 0
      break
    }
  }
  if (m.pos.y < groundY(m.pos.x, m.pos.z) || blocked(m.pos.x, m.pos.z)) {
    if (m.life > 0) puff(m.pos, 0.4, 0.8, true)
    m.life = 0
  }
  if (m.life <= 0) tr.position = HIDE
}

function step(dt: number) {
  for (let i = timers.length - 1; i >= 0; i--) {
    timers[i].t -= dt
    if (timers[i].t <= 0) {
      const fn = timers[i].fn
      timers.splice(i, 1)
      fn()
    }
  }
  if (G.bannerT > 0) G.bannerT -= dt
  if (!G.flying) {
    // E on the runway = take off
    if (!G.langOpen && !G.rulesOpen && !G.hangarOpen && inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN)) takeOff()
    return
  }
  flyStep(dt)
  for (const f of foes) if (f.alive) foeStep(f, dt)
  for (let i = missiles.length - 1; i >= 0; i--) {
    missileStep(missiles[i], dt)
    if (missiles[i].life <= 0) missiles.splice(i, 1)
  }
  // wingman: someone else flying close by
  G.wingman = false
  const now = Date.now()
  for (const [, o] of others) if (now - o.last < 1500 && Vector3.distance(o.to, P.pos) < 15) G.wingman = true
}

// ───────────────────────── server + presence ─────────────────────────
async function connect() {
  try {
    const r = await api.enter(G.name)
    G.guest = !!r.guest
    G.bank = r.bank
    G.ups = r.ups ?? { ...ZERO }
    G.best = r.best
    G.kills = r.kills
    G.top = r.top ?? []
    G.online = true
    setPadJet(tierOf(G.ups))
  } catch {
    G.online = false
  }
}

export function setupGame() {
  jet = ent()
  camE = ent(undefined, V(PAD.x, PAD.y + 3, PAD.z - 6))
  lookE = ent(undefined, PAD)
  VirtualCamera.create(camE, { lookAtEntity: lookE, defaultTransition: { transitionMode: VirtualCamera.Transition.Time(0.6) } })
  lockE = ent('models/lock.glb')
  Billboard.create(lockE, { billboardMode: BillboardMode.BM_ALL })
  puffs = new Pool('models/puff.glb', 90)
  smokes = new Pool('models/smoke.glb', 40)
  booms = new Pool('models/boom.glb', 8)
  tracers = new Pool('models/bullet.glb', 12)
  etracers = new Pool('models/ebullet.glb', 16)
  missilePool = new Pool('models/missile.glb', 8)
  for (let i = 0; i < 6; i++) floats.push(text(HIDE, '', 1.3, '#FFD86A', { billboard: true, outline: '#2A1A00' }))
  setFlyHandler(() => takeOff())
  engine.addSystem(step)
  // presence: other pilots' planes
  bus.on('sp', (d: any) => {
    const id = String(d?.id ?? '').toLowerCase()
    if (!id || id === G.id) return
    let o = others.get(id)
    if (!o) {
      const e = ent()
      o = { e, tag: text(HIDE, String(d.n ?? 'Pilot').slice(0, 20), 0.7, '#9FE8FF', { billboard: true, outline: '#001020' }), pos: V(d.x, d.y, d.z), to: V(d.x, d.y, d.z), yaw: 0, pitch: 0, roll: 0, tier: -1, last: 0 }
      others.set(id, o)
    }
    o.to = V(Number(d.x) || 0, Number(d.y) || 0, Number(d.z) || 0)
    o.yaw = Number(d.a) || 0
    o.pitch = Number(d.p) || 0
    o.roll = Number(d.r) || 0
    o.last = Date.now()
    const tr = Math.max(0, Math.min(4, Number(d.t) || 0))
    if (tr !== o.tier) {
      o.tier = tr
      GltfContainer.createOrReplace(o.e, { src: `models/jet_${tr}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
    }
  })
  engine.addSystem((dt) => {
    sendT -= dt
    if (sendT <= 0 && G.id) {
      sendT = 0.15
      if (G.flying) bus.emit('sp', { id: G.id, n: G.name, x: +P.pos.x.toFixed(2), y: +P.pos.y.toFixed(2), z: +P.pos.z.toFixed(2), a: Math.round(P.yaw), p: Math.round(P.pitch), r: Math.round(P.roll), t: tier })
    }
    const now = Date.now()
    for (const [id, o] of others) {
      if (now - o.last > 2500) {
        engine.removeEntity(o.e)
        engine.removeEntity(o.tag)
        others.delete(id)
        continue
      }
      o.pos = Vector3.lerp(o.pos, o.to, Math.min(1, dt * 8))
      const tr = Transform.getMutable(o.e)
      tr.position = o.pos
      tr.rotation = rotOf(o.yaw, o.pitch, o.roll)
      tr.scale = V(JET_SCALE, JET_SCALE, JET_SCALE)
      Transform.getMutable(o.tag).position = V(o.pos.x, o.pos.y + 0.6, o.pos.z)
    }
  })
  // connect to the save server
  let enterT = 0
  let busy = false
  engine.addSystem((dt) => {
    if (!G.id) {
      const pl = getPlayer()
      if (pl) {
        G.id = pl.userId.toLowerCase()
        G.name = (pl.name || 'Pilot').slice(0, 32)
      }
    }
    if (G.online || busy || !G.id) return
    enterT -= dt
    if (enterT > 0) return
    enterT = 6
    busy = true
    executeTask(async () => {
      void api.pingServer()
      await connect()
      busy = false
    })
  })
}
/** what the radar sees: positions relative to the plane, rotated so the nose points up (x right, y ahead), metres */
export function radarContacts() {
  const out: { x: number; y: number; kind: 'foe' | 'boss' | 'pal' | 'lock'; dy: number }[] = []
  if (!G.flying) return out
  const a = (P.yaw * Math.PI) / 180
  const ca = Math.cos(a)
  const sa = Math.sin(a)
  const put = (p: Vector3, kind: 'foe' | 'boss' | 'pal' | 'lock') => {
    const dx = p.x - P.pos.x
    const dz = p.z - P.pos.z
    out.push({ x: dx * ca - dz * sa, y: dx * sa + dz * ca, kind, dy: p.y - P.pos.y })
  }
  for (const f of foes) if (f.alive) put(f.pos, lockTarget === f && G.locked ? 'lock' : f.boss ? 'boss' : 'foe')
  const now = Date.now()
  for (const [, o] of others) if (now - o.last < 1500) put(o.pos, 'pal')
  return out
}
export function bindPadJet(e: Entity) {
  padJetRef = e
}
export { STATS, upCost }
void LAYOUT
void yawQ
