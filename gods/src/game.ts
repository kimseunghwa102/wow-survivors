// WOW BUILDING BREAKER: a building drops out of the sky onto the arena. Jump under it and slash: every hit chips the
// bottom floor, a broken floor bursts into rubble and the rest keeps falling. GUARD pushes it back up (limited).
// If it lands you lose a heart. Smash it completely for a bonus; the next one is tougher and faster.
import {
  engine, Entity, Transform, GltfContainer, Tween, EasingFunction, inputSystem, InputAction, PointerEventType, AvatarAttach,
  AvatarAnchorPointType, AvatarLocomotionSettings, Billboard, BillboardMode, TweenSequence, TweenLoop, executeTask, MainCamera, VirtualCamera, MeshCollider, ColliderLayer, MeshRenderer, Material, MaterialTransparencyMode, PlayerIdentityData,
  TextShape
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color4 } from '@dcl/sdk/math'
import { getPlayer } from '@dcl/sdk/players'
import { MessageBus } from '@dcl/sdk/message-bus'
import { movePlayerTo } from '~system/RestrictedActions'
import { swordStats, swordPrice, floorGold, buildingGold, floorHp, JUMP, GUARDS, BB, fmt } from './defs'
import * as api from './api'
import type { Top } from './api'
import { BUILDINGS } from './buildings'
import { LAYOUT } from './layout'
import { V, ent, HIDE, ARENA, text, setText } from './world'
import { play } from './sfx'
import { t } from './i18n'

// ───────────────────────── state ─────────────────────────
export const G = {
  name: 'Player',
  id: '',
  online: false,
  guest: false,
  bank: 0,
  sword: 0,
  best: 0,
  floors: 0,
  top: [] as Top[],
  langOpen: true,
  rulesOpen: true,
  shopOpen: false,
  playing: false,
  hearts: 3,
  stage: 1,
  score: 0,
  floorsLeft: 0,
  floorHp: 1,
  guards: 3,
  maxGuards: 3,
  guarding: false,
  earned: 0,
  runFloors: 0,
  btype: 0,
  danger: 0,          // 0..1 how close the building is to landing
  inRing: false,
  hint: '' as '' | 'goRing' | 'wait' | 'jump' | 'slash' | 'guard',
  me: { x: 0, z: 0 },
  others: [] as { x: number; z: number }[],
  banner: '',
  bannerT: 0,
  msg: '',
  busy: false,
  results: null as null | { stage: number; floors: number; gold: number; score: number },
  hp: 100,            // duel energy outside the ring
  hpFlash: 0,
  guideDir: -1,       // 0..7: which way the arena is on screen (0 = straight ahead, clockwise); -1 = hidden
  guideDist: 0,
  toast: '',
  toastT: 0
}
export function toast(s: string, sec = 2.6) {
  G.toast = s
  G.toastT = sec
}
export function banner(s: string, sec = 2.2) {
  G.banner = s
  G.bannerT = sec
}
const timers: { t: number; fn: () => void }[] = []
const later = (s: number, fn: () => void) => timers.push({ t: s, fn })
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v))
const rnd = (a: number, b: number) => a + Math.random() * (b - a)

// ───────────────────────── fx pools ─────────────────────────
class Pool {
  items: Entity[] = []
  i = 0
  constructor(src: string | null, n: number) {
    for (let k = 0; k < n; k++) this.items.push(ent(src ?? undefined))
  }
  next() {
    const e = this.items[this.i]
    this.i = (this.i + 1) % this.items.length
    return e
  }
}
let debris: Pool
let dust: Pool
let sparks: Pool
let slashes: Pool
const DEBRIS_OF: Record<string, string[]> = {
  plaster: ['plaster', 'wood', 'rooftile'],
  brick: ['brick', 'concrete', 'brick'],
  glass: ['glass', 'concrete', 'glass'],
  stone: ['stone', 'stone', 'rooftile'],
  concrete: ['concrete', 'brick', 'concrete']
}
function puffDust(p: Vector3, size: number, life = 1.4) {
  const e = dust.next()
  const tr = Transform.getMutable(e)
  tr.position = p
  Tween.createOrReplace(e, { mode: Tween.Mode.Scale({ start: V(size * 0.4, size * 0.4, size * 0.4), end: V(size, size * 0.8, size) }), duration: life * 1000, easingFunction: EasingFunction.EF_EASEOUTQUAD })
  later(life, () => (Transform.getMutable(e).position = HIDE))
}
function rubble(center: Vector3, halfW: number, mat: string, n: number) {
  const kinds = DEBRIS_OF[mat] ?? ['concrete']
  for (let k = 0; k < n; k++) {
    const e = debris.next()
    const kind = kinds[k % kinds.length]
    GltfContainer.createOrReplace(e, { src: `models/debris_${kind}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
    const a = Math.random() * Math.PI * 2
    const r = halfW * rnd(0.3, 1.0)
    const start = V(center.x + Math.cos(a) * r * 0.6, center.y + rnd(0, 1.5), center.z + Math.sin(a) * r * 0.6)
    const out = rnd(2, 7)
    const end = V(start.x + Math.cos(a) * out, 0.15, start.z + Math.sin(a) * out)
    const s = rnd(0.8, 2.2)
    const tr = Transform.getMutable(e)
    tr.scale = V(s, s, s)
    tr.rotation = Quaternion.fromEulerDegrees(rnd(0, 360), rnd(0, 360), rnd(0, 360))
    Tween.createOrReplace(e, { mode: Tween.Mode.Move({ start, end }), duration: 700 + Math.max(0, center.y) * 45, easingFunction: EasingFunction.EF_EASEINQUAD })
    later(2.6 + Math.random(), () => (Transform.getMutable(e).position = HIDE))
  }
}
function spark(p: Vector3) {
  const e = sparks.next()
  const tr = Transform.getMutable(e)
  tr.position = p
  tr.rotation = Quaternion.fromEulerDegrees(rnd(0, 360), rnd(0, 360), 0)
  Tween.createOrReplace(e, { mode: Tween.Mode.Scale({ start: V(1.4, 1.4, 1.4), end: V(0, 0, 0) }), duration: 260, easingFunction: EasingFunction.EF_EASEOUTQUAD })
}
function slashFx(p: Vector3) {
  const e = slashes.next()
  const tr = Transform.getMutable(e)
  tr.position = p
  tr.rotation = Quaternion.fromEulerDegrees(rnd(-25, 25) - 90, rnd(0, 360), rnd(-30, 30))
  Tween.createOrReplace(e, { mode: Tween.Mode.Scale({ start: V(0.5, 0.5, 0.5), end: V(1.5, 1.5, 1.5) }), duration: 180, easingFunction: EasingFunction.EF_EASEOUTQUAD })
  later(0.2, () => (Transform.getMutable(e).position = HIDE))
}

// ───────────────────────── the falling building ─────────────────────────
type Floor = { e: Entity; h: number; off: number; hp: number; max: number }
const B = {
  root: 0 as unknown as Entity,
  floors: [] as Floor[],
  i0: 0,            // the lowest floor still standing
  bottom: 40,       // world y of the bottom of floor i0
  speed: 1.2,
  halfW: 4.5,
  mat: 'plaster',
  alive: false,
  shakeT: 0,
  spin: 0,
  vy: 0             // vertical speed: negative = falling; a guard or a hit throws it up and it eases back to falling
}
const WIDTH = [9, 8.6, 8, 9.4, 7.2]
let S = swordStats(0)

function clearBuilding() {
  for (const f of B.floors) engine.removeEntity(f.e)
  B.floors = []
  B.alive = false
}
function spawnBuilding(stage: number, preview = false) {
  clearBuilding()
  const type = (stage - 1) % BUILDINGS.length
  const def = BUILDINGS[type]
  const loop = Math.floor((stage - 1) / BUILDINGS.length)
  G.btype = type
  B.mat = def.debris
  B.halfW = WIDTH[type] / 2
  const hp = Math.max(0.5, Math.round(floorHp(stage, type) * 10) / 10)
  let off = 0
  def.floors.forEach((h, k) => {
    const e = ent(undefined, V(0, off, 0), Quaternion.Identity(), V(1, 1, 1), B.root)
    GltfContainer.create(e, { src: `models/b${type}_${k}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
    B.floors.push({ e, h, off, hp, max: hp })
    off += h
  })
  B.i0 = 0
  B.bottom = preview ? 30 : LAYOUT.dropY
  B.speed = Math.min(6, 2.1 + stage * 0.13) * (1 + loop * 0.1)
  B.vy = 0
  B.alive = true
  G.floorsLeft = B.floors.length
  G.floorHp = 1
  placeBuilding()
}
// a solid box for what is left of the building: you bump your head on the bottom floor instead of jumping into it.
// it switches off in the last metres before the landing so a falling building never shoves you through the ground
let solidE: Entity
function placeSolid() {
  if (!solidE) return
  const f = B.floors[B.i0]
  const tr = Transform.getMutable(solidE)
  if (!B.alive || !f || B.bottom < 2.4) {
    tr.position = HIDE
    return
  }
  let h = 0
  for (let k = B.i0; k < B.floors.length; k++) h += B.floors[k].h
  tr.position = V(ARENA.x, B.bottom + h / 2, ARENA.z)
  tr.scale = V(B.halfW * 2, h, B.halfW * 2)
  tr.rotation = Quaternion.fromEulerDegrees(0, B.spin, 0)
}
function placeBuilding() {
  placeSolid()
  const f = B.floors[B.i0]
  const y = B.bottom - (f ? f.off : 0)
  const sx = B.shakeT > 0 ? rnd(-0.12, 0.12) : 0
  const sz = B.shakeT > 0 ? rnd(-0.12, 0.12) : 0
  const tr = Transform.getMutable(B.root)
  tr.position = V(ARENA.x + sx, y, ARENA.z + sz)
  tr.rotation = Quaternion.fromEulerDegrees(0, B.spin, 0)
}

function breakFloor() {
  const f = B.floors[B.i0]
  if (!f) return
  const c = V(ARENA.x, B.bottom + f.h * 0.5, ARENA.z)
  engine.removeEntity(f.e)
  rubble(c, B.halfW, B.mat, 9)
  for (let k = 0; k < 4; k++) puffDust(V(c.x + rnd(-B.halfW, B.halfW), c.y + rnd(-1, 1), c.z + rnd(-B.halfW, B.halfW)), rnd(2.5, 4.5))
  play('s_break', rnd(0.9, 1.1))
  const gold = floorGold(G.stage)
  G.earned += gold
  floatText(V(ARENA.x, B.bottom + 1, ARENA.z - B.halfW - 0.5), `+${fmt(gold)}`)
  G.runFloors++
  G.score += 100 * G.stage
  pending.floors++
  B.bottom += f.h
  B.i0++
  G.floorsLeft = B.floors.length - B.i0
  if (B.i0 >= B.floors.length) demolished()
}
function demolished() {
  B.alive = false
  boomCenter()
  const g = buildingGold(G.stage)
  G.earned += g
  G.score += 1000 * G.stage
  pending.buildings++
  play('s_clear')
  banner(t('cleared', { g: fmt(g) }), 2.6)
  later(2.6, () => {
    if (!G.playing) return
    G.stage++
    G.best = Math.max(G.best, G.stage)
    spawnBuilding(G.stage)
    banner(t('stageN', { n: G.stage }), 2)
    play('s_wave')
  })
}
function boomCenter() {
  for (let k = 0; k < 6; k++) puffDust(V(ARENA.x + rnd(-4, 4), rnd(2, 10) + Math.max(0, B.bottom - 10), ARENA.z + rnd(-4, 4)), rnd(4, 7), 2)
}

// where it will land: a red footprint on the ring that darkens as it comes down
let markE: Entity
let markLv = -1
function marker() {
  const tr = Transform.getMutable(markE)
  tr.position = V(ARENA.x, 0.09, ARENA.z)
  const lv = Math.round(G.danger * 8)
  if (lv === markLv) return
  markLv = lv
  Material.setPbrMaterial(markE, {
    albedoColor: Color4.create(1, 0.15, 0.1, 0.12 + 0.5 * G.danger),
    emissiveColor: Color4.create(1, 0.2, 0.1, 1),
    emissiveIntensity: 0.4 + G.danger,
    transparencyMode: MaterialTransparencyMode.MTM_ALPHA_BLEND
  })
  tr.scale = V(B.halfW * 2 + 1, B.halfW * 2 + 1, 1)
}
/** what to do right now, in plain words */
function hints(p: Vector3) {
  if (!G.playing || !B.alive) {
    G.hint = ''
    return
  }
  const head = p.y + 1.8
  const gap = B.bottom - head
  if (!underBuilding(p)) G.hint = 'goRing'
  else if (G.danger > 0.82 && G.guards > 0 && B.vy < 0) G.hint = 'guard'
  else if (gap <= S.reach) G.hint = 'slash'
  else if (gap <= S.reach + JUMP) G.hint = 'jump'
  else G.hint = 'wait'
}
let othersT = 0
function others() {
  othersT -= 1
  if (othersT > 0) return
  othersT = 10
  const out: { x: number; z: number }[] = []
  for (const [e, , tr] of engine.getEntitiesWith(PlayerIdentityData, Transform)) {
    if (e === engine.PlayerEntity) continue
    out.push({ x: tr.position.x, z: tr.position.z })
  }
  G.others = out
}
let floats: Entity[] = []
let floatI = 0
function floatText(p: Vector3, s: string) {
  const e = floats[floatI]
  floatI = (floatI + 1) % floats.length
  setText(e, s)
  Tween.createOrReplace(e, { mode: Tween.Mode.Move({ start: p, end: V(p.x, p.y + 3, p.z) }), duration: 1100, easingFunction: EasingFunction.EF_EASEOUTQUAD })
  later(1.15, () => (Transform.getMutable(e).position = HIDE))
}

// ───────────────────────── the player ─────────────────────────
let swordModel: Entity
let swordTier = -1
let swingT = 0
function swingSword() {
  if (!swordModel) return
  swingT = 0.22
  Tween.createOrReplace(swordModel, {
    mode: Tween.Mode.Rotate({ start: Quaternion.fromEulerDegrees(-95, 0, -25), end: Quaternion.fromEulerDegrees(75, 0, 20) }),
    duration: 130,
    easingFunction: EasingFunction.EF_EASEOUTQUAD
  })
}
function swingBack(dt: number) {
  if (swingT <= 0) return
  swingT -= dt
  if (swingT <= 0 && swordModel) {
    Tween.createOrReplace(swordModel, {
      mode: Tween.Mode.Rotate({ start: Quaternion.fromEulerDegrees(75, 0, 20), end: Quaternion.Identity() }),
      duration: 160,
      easingFunction: EasingFunction.EF_EASEOUTQUAD
    })
  }
}
function setSword(tier: number) {
  if (tier === swordTier) return
  swordTier = tier
  GltfContainer.createOrReplace(swordModel, { src: `models/sword_${tier}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
}
function applyStats() {
  S = swordStats(G.sword)
  G.maxGuards = GUARDS
  setSword(G.sword)
  AvatarLocomotionSettings.createOrReplace(engine.PlayerEntity, {
    jumpHeight: JUMP,
    runJumpHeight: JUMP,
    runSpeed: 9,
    jogSpeed: 7,
    hardLandingCooldown: 0
  })
}
function playerPos() {
  const tr = Transform.getOrNull(engine.PlayerEntity)
  return tr ? tr.position : V(ARENA.x, 0, ARENA.z - 3)
}
function underBuilding(p: Vector3) {
  return Math.abs(p.x - ARENA.x) < B.halfW + 0.8 && Math.abs(p.z - ARENA.z) < B.halfW + 0.8
}

let cool = 0
/** swing the sword: hits the bottom floor if it is within reach above your head */
let queued = false
export function slash() {
  if (!G.playing) return
  if (cool > 0) {
    queued = true                           // a press during the swing is not lost: it fires the moment the blade is back
    return
  }
  queued = false
  cool = S.cooldown
  swingSword()
  const p = playerPos()
  const head = p.y + 1.8
  slashFx(V(p.x, head + 0.6, p.z))
  play('s_slash', rnd(0.92, 1.12))
  if (!B.alive) return
  const f = B.floors[B.i0]
  if (!f) return
  const gap = B.bottom - head
  if (underBuilding(p) && gap <= S.reach && gap > -1.2) {
    f.hp -= S.power
    G.floorHp = Math.max(0, f.hp / f.max)
    B.vy += 0.9                             // every hit slows it a little
    B.shakeT = 0.12
    spark(V(p.x + rnd(-0.6, 0.6), B.bottom + 0.1, p.z + rnd(-0.6, 0.6)))
    puffDust(V(p.x, B.bottom, p.z), 1.4, 0.7)
    play('s_crack', rnd(0.9, 1.15))
    if (f.hp <= 0) breakFloor()
    else G.floorHp = f.hp / f.max
  }
}
export function setGuard(on: boolean) {
  G.guarding = on
}
let guardCool = 0
function tryGuard() {
  if (!G.guarding || guardCool > 0 || !B.alive) return
  const p = playerPos()
  const gap = B.bottom - (p.y + 1.8)
  if (!underBuilding(p) || gap > 2.2) return
  if (G.guards <= 0) {
    banner(t('noGuard'), 1.2)
    guardCool = 1
    return
  }
  G.guards--
  guardCool = 0.6
  B.vy = 15                                // thrown up, then it eases back into the fall
  B.shakeT = 0.25
  play('s_guard')
  banner(t('guarded'), 1)
  for (let k = 0; k < 3; k++) puffDust(V(p.x + rnd(-1, 1), p.y + 2.2, p.z + rnd(-1, 1)), 2.2, 0.8)
}

// ───────────────────────── the game camera ─────────────────────────
// while playing: a low camera a few metres behind you (away from the arena centre), looking up past you at the
// falling building, so you always see both your avatar and the floor you have to hit
let camE: Entity
let lookE: Entity
let camDir = { x: 0, z: -1 }
const cam = { x: 0, y: 0, z: 0, lx: 0, ly: 0, lz: 0 }
function gameCam(on: boolean) {
  if (on) {
    const p = playerPos()
    placeCam(p, 1)
    MainCamera.createOrReplace(engine.CameraEntity, { virtualCameraEntity: camE })
  } else MainCamera.createOrReplace(engine.CameraEntity, {})
}
function placeCam(p: Vector3, k: number) {
  const dx = p.x - ARENA.x
  const dz = p.z - ARENA.z
  const d = Math.hypot(dx, dz)
  if (d > 1.5) {
    // turn slowly towards the direction from the centre to the player
    const nx = dx / d
    const nz = dz / d
    camDir.x += (nx - camDir.x) * Math.min(1, k * 0.6)
    camDir.z += (nz - camDir.z) * Math.min(1, k * 0.6)
    const m = Math.hypot(camDir.x, camDir.z) || 1
    camDir = { x: camDir.x / m, z: camDir.z / m }
  }
  const back = 7.5
  let tx = p.x + camDir.x * back
  let tz = p.z + camDir.z * back
  const r = Math.hypot(tx - ARENA.x, tz - ARENA.z)
  if (r > 18) {
    tx = ARENA.x + ((tx - ARENA.x) / r) * 18
    tz = ARENA.z + ((tz - ARENA.z) / r) * 18
  }
  const ty = p.y + 2.6
  // look at a point above the player, raised towards the building's bottom floor
  const fy = B.alive ? clamp(B.bottom, p.y + 2.5, p.y + 9) : p.y + 3
  const lx = p.x * 0.7 + ARENA.x * 0.3
  const lz = p.z * 0.7 + ARENA.z * 0.3
  const a = Math.min(1, k)
  cam.x += (tx - cam.x) * a
  cam.y += (ty - cam.y) * a
  cam.z += (tz - cam.z) * a
  cam.lx += (lx - cam.lx) * a
  cam.ly += (fy - cam.ly) * a
  cam.lz += (lz - cam.lz) * a
  Transform.getMutable(camE).position = V(cam.x, cam.y, cam.z)
  Transform.getMutable(lookE).position = V(cam.lx, cam.ly, cam.lz)
}
function followCam(p: Vector3, dt: number) {
  if (G.playing) placeCam(p, dt * 5)
}

// ───────────────────────── the round ─────────────────────────
export function startGame() {
  if (G.playing || G.langOpen || G.rulesOpen) return
  applyStats()
  G.playing = true
  G.results = null
  G.shopOpen = false
  sentStage = 1
  G.hearts = 3
  G.stage = 1
  G.score = 0
  G.earned = 0
  G.runFloors = 0
  G.guards = G.maxGuards
  pending.floors = pending.buildings = 0
  spawnBuilding(1)
  gameCam(true)
  banner(t('incoming'), 2)
  play('s_wave')
  flushAt = Date.now()
  if (!G.guest && G.online)
    executeTask(async () => {
      try {
        await api.start(G.name)
      } catch {}
    })
}
function landed() {
  G.hearts--
  play('s_land')
  play('s_heart')
  boomCenter()
  banner(t('landed'), 2)
  B.shakeT = 0.4
  if (G.hearts <= 0) return gameOver()
  B.bottom = 0.2
  B.vy = 17                                // it bounces back up into the sky
}
function gameOver() {
  G.playing = false
  gameCam(false)
  play('s_down')
  banner(t('over'), 3)
  G.results = { stage: G.stage, floors: G.runFloors, gold: G.earned, score: G.score }
  G.best = Math.max(G.best, G.stage)
  void flush(true)
  later(3, () => {
    if (!G.playing) spawnBuilding(1, true)
  })
}

// ───────────────────────── saving ─────────────────────────
const pending = { floors: 0, buildings: 0 }
let flushAt = Date.now()
let flushT = 0
let sentStage = 1
async function flush(force = false) {
  if (G.guest || !G.online) return
  if (!force && pending.floors === 0) return
  // the server allows one floor per 0.3 s and one building per 5 s since the last claim: send what fits, keep the rest
  const sec = (Date.now() - flushAt) / 1000
  const floors = Math.min(pending.floors, Math.floor(sec / BB.minFloorSec) + 1)
  const buildings = Math.min(pending.buildings, floors, Math.floor(sec / BB.minBuildingSec) + 1)
  if (floors <= 0 && !force) return
  pending.floors -= floors
  pending.buildings -= buildings
  const stage = Math.min(G.stage, sentStage + buildings)
  flushAt = Date.now()
  try {
    const me = await api.reward(G.name, { floors, buildings, stage })
    if (typeof me.stage === 'number') sentStage = me.stage
    if (typeof me.bank === 'number') G.bank = me.bank
    if (me.top) G.top = me.top
    if (typeof me.best === 'number') G.best = Math.max(G.best, me.best)
  } catch {
    pending.floors += floors
    pending.buildings += buildings
  }
}

// ───────────────────────── the sword shop ─────────────────────────
export function buySword(k: number) {
  if (G.busy) return
  if (G.guest) return banner(t('guest'), 3)
  if (k !== G.sword + 1 || G.bank < swordPrice(k)) return
  G.busy = true
  executeTask(async () => {
    try {
      const r = await api.buy(G.name, k)
      if (typeof r.bank === 'number') G.bank = r.bank
      if (r.ok === false) G.msg = String(r.error ?? '')
      else {
        G.msg = ''
        G.sword = r.sword
        play('s_level')
        applyStats()
        banner(t('newSword'), 3)
      }
    } catch (e: any) {
      G.msg = String(e?.message ?? e).slice(0, 60)
    }
    G.busy = false
  })
}

// ───────────────────────── the loop ─────────────────────────
function step(dt: number) {
  swingBack(dt)
  duelStep(dt)
  guide(dt)
  for (let i = timers.length - 1; i >= 0; i--) {
    timers[i].t -= dt
    if (timers[i].t <= 0) {
      const fn = timers[i].fn
      timers.splice(i, 1)
      fn()
    }
  }
  if (G.bannerT > 0) G.bannerT -= dt
  cool = Math.max(0, cool - dt)
  if (queued && cool <= 0) slash()
  guardCool = Math.max(0, guardCool - dt)
  const p = playerPos()
  G.inRing = Math.hypot(p.x - ARENA.x, p.z - ARENA.z) < LAYOUT.arenaR
  G.me = { x: p.x, z: p.z }
  others()
  // keyboard: E slash, F guard
  if (!G.langOpen && !G.rulesOpen && !G.shopOpen) {
    if (inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN)) {
      if (G.playing) slash()
      else if (G.inRing) startGame()
      else duelStrike()
    }
    // left click / tap slashes too
    if (inputSystem.isTriggered(InputAction.IA_POINTER, PointerEventType.PET_DOWN)) {
      if (G.playing) slash()
      else if (!G.inRing) duelStrike()
    }
  }
  const fKey = inputSystem.isPressed(InputAction.IA_SECONDARY)
  if (fKey) G.guarding = true
  else if (guardKeyWas) G.guarding = false
  guardKeyWas = fKey
  if (B.shakeT > 0) B.shakeT -= dt
  if (!G.playing) {
    // the lobby: a building hangs over the ring, slowly turning
    if (B.alive) {
      B.spin += dt * 6
      placeBuilding()
    }
    G.hint = ''
    Transform.getMutable(markE).position = HIDE
    return
  }
  if (B.alive) {
    // fast from the sky down to the fight zone, then the stage speed; guards and hits throw it up smoothly
    const fall = B.bottom > 16 ? Math.max(B.speed * 3, 10) : B.speed
    B.vy += (-fall - B.vy) * Math.min(1, dt * (B.vy > 0 ? 1.6 : 4))
    B.bottom += B.vy * dt
    tryGuard()
    if (B.bottom <= 0.15 && B.vy < 0) landed()
    placeBuilding()
    G.danger = clamp(1 - (B.bottom - 0.15) / 14, 0, 1)
    marker()
  }
  hints(p)
  followCam(p, dt)
  // a guard comes back every 15 s
  regen += dt
  if (regen > 15) {
    regen = 0
    if (G.guards < G.maxGuards) G.guards++
  }
  flushT -= dt
  if (flushT <= 0) {
    flushT = 8
    void flush()
  }
}
let regen = 0
let guardKeyWas = false

async function connect() {
  try {
    const r = await api.enter(G.name)
    G.guest = !!r.guest
    G.bank = r.bank
    G.sword = r.sword ?? 0
    G.best = r.best
    G.floors = r.floors
    G.top = r.top ?? []
    G.online = true
    applyStats()
  } catch {
    G.online = false
  }
}


// ───────────────────────── ninja duels (outside the ring) ─────────────────────────
// E / click near another player outside the ring strikes them. Everyone has 100 energy, shown above the head.
// Energy 0 = knocked out: you respawn at the gate and 5 % of your gold (max 2M) goes to the winner (checked by the server).
const bus = new MessageBus()
type Bar = { root: Entity; fg: Entity; hp: number; seen: number }
const bars = new Map<string, Bar>()
let duelCool = 0
let lastHit = 99
let hpSent = 0
let koBusy = false
const RING = () => LAYOUT.arenaR + 0.5
const inRingAt = (x: number, z: number) => Math.hypot(x - ARENA.x, z - ARENA.z) < RING()
function bar(id: string, mine: boolean) {
  let b = bars.get(id)
  if (b) return b
  const root = engine.addEntity()
  Transform.create(root)
  AvatarAttach.create(root, mine ? { anchorPointId: AvatarAnchorPointType.AAPT_NAME_TAG } : { avatarId: id, anchorPointId: AvatarAnchorPointType.AAPT_NAME_TAG })
  const holder = ent(undefined, V(0, 0.42, 0), Quaternion.Identity(), V(1, 1, 1), root)
  Billboard.create(holder, { billboardMode: BillboardMode.BM_Y })
  const bg = ent(undefined, V(0, 0, 0.004), Quaternion.Identity(), V(0.9, 0.11, 1), holder)
  MeshRenderer.setPlane(bg)
  Material.setBasicMaterial(bg, { diffuseColor: Color4.create(0.15, 0.02, 0.02, 1) })
  const fg = ent(undefined, V(0, 0, -0.004), Quaternion.Identity(), V(0.86, 0.075, 1), holder)
  MeshRenderer.setPlane(fg)
  Material.setBasicMaterial(fg, { diffuseColor: Color4.create(0.3, 0.95, 0.35, 1) })
  b = { root, fg, hp: 100, seen: 0 }
  bars.set(id, b)
  return b
}
function setBar(b: Bar, hp: number) {
  b.hp = hp
  const f = clamp(hp / 100, 0, 1)
  const tr = Transform.getMutable(b.fg)
  tr.scale = V(Math.max(0.001, 0.86 * f), 0.075, 1)
  tr.position = V(-0.43 * (1 - f), 0, -0.004)
  Material.setBasicMaterial(b.fg, { diffuseColor: f > 0.5 ? Color4.create(0.3, 0.95, 0.35, 1) : f > 0.25 ? Color4.create(1, 0.8, 0.2, 1) : Color4.create(1, 0.25, 0.2, 1) })
}
function playersNear() {
  const out: { id: string; x: number; y: number; z: number }[] = []
  for (const [e, idd, tr] of engine.getEntitiesWith(PlayerIdentityData, Transform)) {
    if (e === engine.PlayerEntity) continue
    out.push({ id: idd.address.toLowerCase(), x: tr.position.x, y: tr.position.y, z: tr.position.z })
  }
  return out
}
function duelStrike() {
  if (G.playing || duelCool > 0 || G.langOpen || G.rulesOpen || G.shopOpen) return
  duelCool = Math.max(0.25, S.cooldown * 2)
  swingSword()
  const p = playerPos()
  slashFx(V(p.x, p.y + 1.3, p.z))
  play('s_slash', rnd(0.9, 1.1))
  if (inRingAt(p.x, p.z)) return
  let best: { id: string; d: number } | null = null
  for (const o of playersNear()) {
    if (inRingAt(o.x, o.z)) continue
    const d = Math.hypot(o.x - p.x, o.z - p.z)
    if (d < 2.8 && Math.abs(o.y - p.y) < 2.2 && (!best || d < best.d)) best = { id: o.id, d }
  }
  if (!best || !G.id) return
  const dmg = Math.round(8 + 1.5 * G.sword)
  bus.emit('bb_hit', { from: G.id, to: best.id, dmg })
  spark(V(p.x, p.y + 1.4, p.z))
  play('s_crack', rnd(0.9, 1.1))
}
function onHit(m: any) {
  if (!G.id || String(m?.to) !== G.id || G.playing || koBusy) return
  const p = playerPos()
  if (inRingAt(p.x, p.z)) return
  const from = String(m.from || '').toLowerCase()
  const a = playersNear().find((o) => o.id === from)
  if (!a || Math.hypot(a.x - p.x, a.z - p.z) > 4 || inRingAt(a.x, a.z)) return
  const dmg = clamp(Number(m.dmg) || 0, 0, 40)
  G.hp = Math.max(0, G.hp - dmg)
  G.hpFlash = 0.35
  lastHit = 0
  play('s_crack', 0.8)
  setBar(bar(G.id, true), G.hp)
  bus.emit('bb_hp', { id: G.id, hp: G.hp })
  if (G.hp <= 0) knockedOut(from)
}
function knockedOut(by: string) {
  koBusy = true
  play('s_down')
  let who = 'ninja'
  try {
    who = getPlayer({ userId: by })?.name || who
  } catch {}
  toast(t('koYou', { n: who }), 3)
  void movePlayerTo({ newRelativePosition: V(LAYOUT.spawn[0], 0.3, LAYOUT.spawn[1]), cameraTarget: V(ARENA.x, 2, ARENA.z) })
  executeTask(async () => {
    let lost = 0
    try {
      if (G.online && !G.guest) {
        const r: any = await api.ko(G.name, by)
        lost = Number(r?.lost) || 0
        if (typeof r?.bank === 'number') G.bank = r.bank
      }
    } catch {}
    bus.emit('bb_ko', { victim: G.id, killer: by, lost })
    if (lost > 0) toast(t('koLost', { g: fmt(lost) }), 3)
    G.hp = 100
    setBar(bar(G.id, true), 100)
    bus.emit('bb_hp', { id: G.id, hp: 100 })
    koBusy = false
  })
}
function onKo(m: any) {
  if (!G.id || String(m?.killer) !== G.id) return
  const lost = Number(m.lost) || 0
  play('s_clear')
  toast(lost > 0 ? t('koWin', { g: fmt(lost) }) : t('koWin0'), 3)
  executeTask(async () => {
    try {
      const r: any = await api.me(G.name)
      if (typeof r?.bank === 'number') G.bank = r.bank
    } catch {}
  })
}
function duelStep(dt: number) {
  duelCool = Math.max(0, duelCool - dt)
  G.hpFlash = Math.max(0, G.hpFlash - dt)
  if (G.toastT > 0) G.toastT -= dt
  lastHit += dt
  if (!G.id) return
  const mine = bar(G.id, true)
  // energy comes back after 4 s without a hit
  if (lastHit > 4 && G.hp < 100 && !koBusy) {
    G.hp = Math.min(100, G.hp + dt * 8)
    hpSent -= dt
    if (hpSent <= 0 || G.hp >= 100) {
      hpSent = 1
      bus.emit('bb_hp', { id: G.id, hp: Math.round(G.hp) })
    }
  }
  if (Math.abs(mine.hp - G.hp) > 0.5) setBar(mine, G.hp)
  // bars for the others; forget players who left
  const now = Date.now()
  for (const o of playersNear()) bar(o.id, false).seen = now
  for (const [k, b] of bars) {
    if (k !== G.id && now - b.seen > 5000) {
      engine.removeEntityWithChildren(b.root)
      bars.delete(k)
    }
  }
}

// ───────────────────────── the way to the ring ─────────────────────────
// a big golden arrow + beam over the ring, and a HUD arrow that turns towards it
let arrowE: Entity
let beamE: Entity
function guide(dt: number) {
  const p = playerPos()
  const show = !G.playing && !G.inRing
  if (arrowE) {
    Transform.getMutable(arrowE).scale = show ? V(1, 1, 1) : V(0, 0, 0)
    Transform.getMutable(beamE).scale = show ? V(1, 1, 1) : V(0, 0, 0)
  }
  if (!show) {
    G.guideDir = -1
    return
  }
  const cam = Transform.getOrNull(engine.CameraEntity)
  const dx = ARENA.x - p.x
  const dz = ARENA.z - p.z
  G.guideDist = Math.round(Math.hypot(dx, dz))
  if (!cam) return
  const q = cam.rotation
  // camera yaw from its quaternion (forward = +z rotated)
  const fx = 2 * (q.x * q.z + q.w * q.y)
  const fz = 1 - 2 * (q.x * q.x + q.y * q.y)
  const camYaw = Math.atan2(fx, fz)
  const bearing = Math.atan2(dx, dz)
  let rel = (bearing - camYaw) * 180 / Math.PI
  rel = ((rel % 360) + 360) % 360
  G.guideDir = Math.round(rel / 45) % 8
}

export function setupGame() {
  camE = ent(undefined, V(ARENA.x, 4, ARENA.z - 18))
  lookE = ent(undefined, V(ARENA.x, 4, ARENA.z))
  VirtualCamera.create(camE, { lookAtEntity: lookE, defaultTransition: { transitionMode: VirtualCamera.Transition.Time(0.7) } })
  arrowE = ent('models/guide_arrow.glb', V(ARENA.x, 9, ARENA.z))
  Tween.create(arrowE, { mode: Tween.Mode.Move({ start: V(ARENA.x, 8, ARENA.z), end: V(ARENA.x, 10.5, ARENA.z) }), duration: 900, easingFunction: EasingFunction.EF_EASESINE })
  TweenSequence.create(arrowE, { sequence: [], loop: TweenLoop.TL_YOYO })
  beamE = ent('models/guide_beam.glb', V(ARENA.x, 0, ARENA.z))
  bus.on('bb_hit', (m: any) => onHit(m))
  bus.on('bb_hp', (m: any) => {
    const id = String(m?.id || '').toLowerCase()
    if (id && id !== G.id) setBar(bar(id, false), clamp(Number(m.hp) || 0, 0, 100))
  })
  bus.on('bb_ko', (m: any) => onKo(m))
  B.root = ent(undefined, V(ARENA.x, 30, ARENA.z))
  solidE = ent(undefined, HIDE)
  MeshCollider.setBox(solidE, ColliderLayer.CL_PHYSICS)
  debris = new Pool(null, 54)
  dust = new Pool('models/dust.glb', 30)
  sparks = new Pool('models/spark.glb', 8)
  slashes = new Pool('models/slash.glb', 5)
  markE = ent(undefined, HIDE, Quaternion.fromEulerDegrees(90, 0, 0))
  MeshRenderer.setPlane(markE)
  for (let i = 0; i < 6; i++) floats.push(text(HIDE, '', 3, '#FFD86A', { billboard: true, outline: '#2A1A00' }))
  // the sword in your right hand + a ninja headband
  const swordE = engine.addEntity()
  Transform.create(swordE)
  AvatarAttach.create(swordE, { anchorPointId: AvatarAnchorPointType.AAPT_RIGHT_HAND })
  swordModel = ent(undefined, V(0, 0, 0), Quaternion.Identity(), V(1, 1, 1), swordE)
  const bandE = engine.addEntity()
  Transform.create(bandE)
  AvatarAttach.create(bandE, { anchorPointId: AvatarAnchorPointType.AAPT_HEAD })
  ent('models/headband.glb', V(0, 0.1, 0), Quaternion.Identity(), V(1, 1, 1), bandE)
  applyStats()
  spawnBuilding(1, true)
  engine.addSystem(step)
  // connect to the save server
  let enterT = 0
  let busy = false
  engine.addSystem((dt) => {
    if (!G.id) {
      const pl = getPlayer()
      if (pl) {
        G.id = pl.userId.toLowerCase()
        G.name = (pl.name || 'Player').slice(0, 32)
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
void HIDE
void TextShape
