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
import { V, ent, text, setText, HIDE, yawQ, safe, owned, groundY, CEIL, PAD, BOOTH, HANGAR, setFlyHandler, setPadJet } from './world'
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
  results: null as null | { wave: number; kills: number; gold: number }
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
/** steer away from the estate edge: a yaw to head for, or null when the way ahead is clear */
function edgeYaw(p: Vector3, yaw: number, look: number) {
  const ok = (a: number) => {
    const f = fwdOf(a, 0)
    for (const d of [look * 0.5, look]) if (!safe(p.x + f.x * d, p.z + f.z * d, 3)) return false
    return true
  }
  if (ok(yaw)) return null
  for (const o of [30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180]) if (ok(yaw + o)) return yaw + o
  // nothing clear ahead: head for the middle of the nearest owned cell
  const cx = Math.floor(p.x / 16) * 16 + 8
  const cz = Math.floor(p.z / 16) * 16 + 8
  return (Math.atan2(cx - p.x, cz - p.z) * 180) / Math.PI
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
  tr.scale = V(1, 1, 1)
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
type Foe = { e: Entity; pos: Vector3; yaw: number; pitch: number; roll: number; speed: number; hp: number; max: number; boss: boolean; fireT: number; burst: number; alive: boolean; smokeT: number; wobble: number }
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
  const f: Foe = {
    e, pos: V(s[0], 30 + Math.random() * 30, s[1]), yaw: Math.random() * 360, pitch: 0, roll: 0, speed: boss ? 6.5 : 7.8 + Math.min(3, G.wave * 0.2),
    hp, max: hp, boss, fireT: 1.5 + Math.random() * 2, burst: 0, alive: true, smokeT: 0, wobble: Math.random() * 10
  }
  Transform.getMutable(e).scale = boss ? V(1.4, 1.4, 1.4) : V(1.5, 1.5, 1.5)
  foes.push(f)
}
function killFoe(f: Foe) {
  f.alive = false
  boom(f.pos, f.boss ? 6 : 3)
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
  Tween.createOrReplace(e, { mode: Tween.Mode.Move({ start: V(p.x, p.y + 1, p.z), end: V(p.x, p.y + 4, p.z) }), duration: 1200, easingFunction: EasingFunction.EF_EASEOUTQUAD })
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
  P.pos = V(PAD.x, PAD.y + 1.2, PAD.z + 1)
  P.yaw = 0
  P.pitch = 12
  P.roll = 0
  P.speed = S.speed
  Transform.getMutable(jet).position = P.pos
  void movePlayerTo({ newRelativePosition: BOOTH })
  Transform.getMutable(camE).position = V(P.pos.x, P.pos.y + 2.5, P.pos.z - 7)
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
  Transform.getMutable(PADJET()).scale = V(1.6, 1.6, 1.6)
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

function flyStep(dt: number) {
  ;(globalThis as any).__skyP = { pos: P.pos, yaw: P.yaw, pitch: P.pitch, foes: foes.filter((f) => f.alive).map((f) => f.pos), wave: G.wave, hp: G.hp, kills: G.runKills, gold: G.earned, warn: G.warn, locked: G.locked, fire: fireMissile }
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
  let wantYaw: number | null = edgeYaw(P.pos, P.yaw, 10 + P.speed * 0.6)
  if (wantYaw !== null) {
    G.warn = 'edge'
    turn = clamp(wrap(wantYaw - P.yaw) / 25, -1, 1)
  }
  const gy = groundY(P.pos.x, P.pos.z)
  if (P.pos.y > CEIL - 6) {
    climb = Math.min(climb, -0.6)
    G.warn = 'ceil'
  }
  if (P.pos.y < gy + 3.5) {
    climb = Math.max(climb, 0.8)
    G.warn = 'low'
  }
  // ── flight model ──
  P.yaw += turn * S.turn * dt
  const tp = climb * 38
  P.pitch += clamp(tp - P.pitch, -90 * dt, 90 * dt)
  P.roll += clamp(-turn * 50 - P.roll, -160 * dt, 160 * dt)
  const target = S.speed * (G.boosting ? S.boost : 1)
  P.speed += clamp(target - P.speed, -14 * dt, 14 * dt)
  const f = fwdOf(P.yaw, P.pitch)
  P.pos = Vector3.add(P.pos, Vector3.scale(f, P.speed * dt))
  P.pos.y = Math.min(CEIL, P.pos.y)
  if (!owned(P.pos.x, P.pos.z)) {
    // never leave the estate: bounce back
    P.pos = Vector3.subtract(P.pos, Vector3.scale(f, P.speed * dt * 2))
    P.yaw += 180
  }
  if (P.pos.y < gy + 0.8) {
    // scraped the ground / the sea
    P.pos.y = gy + 1.6
    P.pitch = 25
    hurt(12, true)
  }
  const tr = Transform.getMutable(jet)
  tr.position = P.pos
  tr.rotation = rotOf(P.yaw, P.pitch, P.roll)
  tr.scale = V(1.2, 1.2, 1.2)
  // contrails
  P.puffT -= dt
  if (P.puffT <= 0) {
    P.puffT = 0.05
    const rgt = V(Math.cos((P.yaw * Math.PI) / 180), 0, -Math.sin((P.yaw * Math.PI) / 180))
    for (const s of [-1, 1]) puff(Vector3.add(Vector3.subtract(P.pos, Vector3.scale(f, 0.9)), Vector3.scale(rgt, s * 1.25)), G.boosting ? 0.28 : 0.18, 0.9)
    if (G.hp < G.maxHp * 0.35) puff(Vector3.subtract(P.pos, Vector3.scale(f, 1.2)), 0.5, 1.2, true)
  }
  // ── the chase camera ──
  const flat = fwdOf(P.yaw, P.pitch * 0.4)
  const want = V(P.pos.x - flat.x * 6.5, P.pos.y + 2.2 - flat.y * 6.5, P.pos.z - flat.z * 6.5)
  const ct = Transform.getMutable(camE)
  const k = Math.min(1, dt * 6)
  ct.position = V(ct.position.x + (want.x - ct.position.x) * k, ct.position.y + (want.y - ct.position.y) * k, ct.position.z + (want.z - ct.position.z) * k)
  Transform.getMutable(lookE).position = Vector3.add(P.pos, Vector3.scale(f, 8))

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
    const nose = Vector3.add(P.pos, Vector3.scale(f, 1.2))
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
    const s = G.locked ? (lockTarget.boss ? 3 : 1.6) : (lockTarget.boss ? 3 : 1.6) * (2.2 - G.lockFrac)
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
  const m: Missile = { e, pos: Vector3.add(P.pos, V(0, -0.3, 0)), dir: f, target, life: 4.5, smokeT: 0 }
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
    boom(P.pos, 4)
    play('s_down')
    banner(t('shotDown'), 4)
    land(true)
  }
}

function foeStep(f: Foe, dt: number) {
  const toP = Vector3.subtract(P.pos, f.pos)
  const dist = Vector3.length(toP)
  // aim: chase the player (lead the shot a little); bosses cruise and turret-fire
  const lead = Vector3.add(P.pos, Vector3.scale(fwdOf(P.yaw, P.pitch), Math.min(10, dist * 0.25)))
  const want = Vector3.subtract(lead, f.pos)
  f.wobble += dt
  let wy = (Math.atan2(want.x, want.z) * 180) / Math.PI + (f.boss ? 0 : Math.sin(f.wobble * 0.7) * 25)
  let wp = clamp((Math.atan2(want.y, Math.hypot(want.x, want.z)) * 180) / Math.PI, -30, 30)
  if (dist < 6 && !f.boss) wy += 90   // break off, no collisions
  const ey = edgeYaw(f.pos, f.yaw, 12)
  if (ey !== null) wy = ey
  const gy = groundY(f.pos.x, f.pos.z)
  if (f.pos.y < gy + 6) wp = 25
  if (f.pos.y > CEIL - 6) wp = -20
  const turnRate = f.boss ? 25 : 52 + Math.min(40, G.wave * 2.5)
  const dy = clamp(wrap(wy - f.yaw), -turnRate * dt, turnRate * dt)
  f.yaw += dy
  f.pitch += clamp(wp - f.pitch, -50 * dt, 50 * dt)
  f.roll += clamp((-dy / Math.max(dt, 0.001)) * 0.6 - f.roll, -120 * dt, 120 * dt)
  const fw = fwdOf(f.yaw, f.pitch)
  f.pos = Vector3.add(f.pos, Vector3.scale(fw, f.speed * dt))
  if (!owned(f.pos.x, f.pos.z)) {
    f.pos = Vector3.subtract(f.pos, Vector3.scale(fw, f.speed * dt * 2))
    f.yaw += 180
  }
  f.pos = V(f.pos.x, clamp(f.pos.y, gy + 2, CEIL), f.pos.z)
  const tr = Transform.getMutable(f.e)
  tr.position = f.pos
  tr.rotation = rotOf(f.yaw, f.pitch, clamp(f.roll, -60, 60))
  if (f.hp < f.max * 0.5) {
    f.smokeT -= dt
    if (f.smokeT <= 0) {
      f.smokeT = 0.12
      puff(Vector3.subtract(f.pos, Vector3.scale(fw, 1.2)), 0.5, 1.0, true)
    }
  }
  // fire: bursts when the player sits in front of the nose (bosses: any direction, close)
  f.fireT -= dt
  const facing = offAngle(f.pos, fw, P.pos)
  const canShoot = f.boss ? dist < 24 : facing < 12 && dist < 26
  if (canShoot && f.fireT <= 0) {
    f.burst++
    f.fireT = f.burst % 5 === 0 ? 1.8 + Math.random() : 0.22
    const hit = Math.random() < (f.boss ? 0.25 : 0.2 + Math.min(0.2, G.wave * 0.01))
    const miss = V((Math.random() - 0.5) * 4, (Math.random() - 0.5) * 3, (Math.random() - 0.5) * 4)
    tracer(Vector3.add(f.pos, Vector3.scale(fw, 1)), hit ? P.pos : Vector3.add(P.pos, miss), true)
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
  m.pos = Vector3.add(m.pos, Vector3.scale(m.dir, 26 * dt))
  const tr = Transform.getMutable(m.e)
  tr.position = m.pos
  tr.rotation = Quaternion.lookRotation(m.dir)
  tr.scale = V(1.4, 1.4, 1.4)
  m.smokeT -= dt
  if (m.smokeT <= 0) {
    m.smokeT = 0.04
    puff(Vector3.subtract(m.pos, Vector3.scale(m.dir, 0.5)), 0.3, 0.8)
  }
  for (const f of foes) {
    if (!f.alive) continue
    if (Vector3.distance(f.pos, m.pos) < (f.boss ? 3.2 : 1.8)) {
      damageFoe(f, S.missileDmg)
      boom(m.pos, 2)
      m.life = 0
      break
    }
  }
  if (m.pos.y < groundY(m.pos.x, m.pos.z) || !owned(m.pos.x, m.pos.z)) m.life = 0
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
  for (const [, o] of others) if (now - o.last < 1500 && Vector3.distance(o.to, P.pos) < 30) G.wingman = true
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
  for (let i = 0; i < 6; i++) floats.push(text(HIDE, '', 2.4, '#FFD86A', { billboard: true, outline: '#2A1A00' }))
  setFlyHandler(() => takeOff())
  engine.addSystem(step)
  // presence: other pilots' planes
  bus.on('sp', (d: any) => {
    const id = String(d?.id ?? '').toLowerCase()
    if (!id || id === G.id) return
    let o = others.get(id)
    if (!o) {
      const e = ent()
      o = { e, tag: text(HIDE, String(d.n ?? 'Pilot').slice(0, 20), 1.2, '#9FE8FF', { billboard: true, outline: '#001020' }), pos: V(d.x, d.y, d.z), to: V(d.x, d.y, d.z), yaw: 0, pitch: 0, roll: 0, tier: -1, last: 0 }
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
      tr.scale = V(1.2, 1.2, 1.2)
      Transform.getMutable(o.tag).position = V(o.pos.x, o.pos.y + 1.6, o.pos.z)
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
export function bindPadJet(e: Entity) {
  padJetRef = e
}
export { STATS, upCost }
void LAYOUT
void yawQ
