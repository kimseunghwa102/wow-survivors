// The static land, the Tower of Babel (110 floors, 11 storeys, re-skinned per tower) and the colossus.
import {
  engine, Entity, Transform, GltfContainer, LightSource, Tween, TextShape, Billboard, BillboardMode, Font, TextAlignMode,
  MeshCollider, InputAction, pointerEventsSystem, ColliderLayer, EasingFunction, TweenSequence, TweenLoop, SkyboxTime
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color3, Color4 } from '@dcl/sdk/math'
import { teleportTo } from '~system/RestrictedActions'
import { LAYOUT } from './layout'
import { CASTLE, TOWERS, Tower } from './defs'
import { play } from './sfx'

export const V = Vector3.create
const HIDE = V(8, -40, 8)
const PHYS = ColliderLayer.CL_PHYSICS
const PTR = ColliderLayer.CL_POINTER
const T = LAYOUT.tower
export const NECK = V(LAYOUT.god.x, 47.0, LAYOUT.god.z - 1.5)
const EYE_LOCAL = V(0, 10.0, -5.6)

export function ent(src?: string, pos = HIDE, rot = Quaternion.Identity(), scale = V(1, 1, 1), parent?: Entity) {
  const e = engine.addEntity()
  Transform.create(e, { position: pos, rotation: rot, scale, parent })
  if (src) GltfContainer.create(e, { src, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
  return e
}
const yawQ = (d: number) => Quaternion.fromEulerDegrees(0, d, 0)

export function text(pos: Vector3, value: string, size: number, color: string, opts: { billboard?: boolean; outline?: string; rot?: Quaternion; parent?: Entity } = {}) {
  const e = engine.addEntity()
  Transform.create(e, { position: pos, rotation: opts.rot ?? Quaternion.Identity(), parent: opts.parent })
  TextShape.create(e, {
    text: value, fontSize: size, textColor: Color4.fromHexString(color), outlineWidth: opts.outline ? 0.18 : 0,
    outlineColor: Color3.fromHexString(opts.outline ?? '#000000'), font: Font.F_SANS_SERIF, textAlign: TextAlignMode.TAM_MIDDLE_CENTER
  })
  if (opts.billboard) Billboard.create(e, { billboardMode: BillboardMode.BM_Y })
  return e
}
export function setText(e: Entity, v: string) {
  const t = TextShape.getMutable(e)
  if (t.text !== v) t.text = v
}
function light(pos: Vector3, color: string, intensity: number, range: number) {
  const e = ent(undefined, pos)
  LightSource.create(e, { type: LightSource.Type.Point({}), color: Color3.fromHexString(color), intensity: intensity * 1000, range })
  return e
}

// ───────────────────────── the land ─────────────────────────
/** the Miner's Shop stall (faces the arrival) */
export const SHOP = { x: 25.0, z: 7.0, yaw: 90 }
export let onShop: (() => void) | null = null
let onVein: ((i: number) => void) | null = null
export function setVeinHandler(fn: (i: number) => void) {
  onVein = fn
}
export function setShopHandler(fn: () => void) {
  onShop = fn
}
export const veins: { e: Entity; glow: Entity; x: number; y: number; z: number; sx: number; sz: number }[] = []

export function buildWorld() {
  // a fixed golden dusk: the god glows against the sunset
  SkyboxTime.createOrReplace(engine.RootEntity, { fixedTime: 63000 })
  const land = ent()
  Transform.getMutable(land).position = V(0, 0, 0)
  GltfContainer.create(land, { src: 'models/terrain.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  const crags = ent(undefined, V(0, 0, 0))
  GltfContainer.create(crags, { src: 'models/crags.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  const pod = ent(undefined, V(0, 0, 0))
  GltfContainer.create(pod, { src: 'models/podium.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })

  for (const v of LAYOUT.veins) {
    const e = ent(undefined, V(v.x, v.y, v.z), yawQ(v.yaw))
    GltfContainer.create(e, { src: 'models/vein.glb', visibleMeshesCollisionMask: PHYS | PTR, invisibleMeshesCollisionMask: 0 })
    const idx = veins.length
    pointerEventsSystem.onPointerDown({ entity: e, opts: { button: InputAction.IA_POINTER, hoverText: 'TAP TO MINE', maxDistance: 12 } }, () => onVein && onVein(idx))
    const glow = ent('models/vein_glow.glb', V(v.x, v.y + 1.3, v.z))
    veins.push({ e, glow, x: v.x, y: v.y, z: v.z, sx: v.sx, sz: v.sz })
  }

  // lights: braziers, the arrival, the quarry, the god's face
  light(V(T.x, 3.5, T.z - T.r0 - 2.5), '#FFB040', 6, 18)
  light(V(T.x, 3.5, T.z + T.r0 + 2.5), '#FFB040', 6, 18)
  light(V(LAYOUT.spawn[0], 3, LAYOUT.spawn[1]), '#B48CFF', 3, 10)
  light(V(32, 12, 56), '#FFC860', 8, 30)
  light(V(NECK.x, NECK.y + 10, NECK.z - 14), '#FFE2A0', 10, 28)

  // the rift home
  const [px, pz] = LAYOUT.portal
  const portal = ent('models/fx_r_portal.glb', V(px, 2.2, pz), yawQ(45))
  Tween.setRotateContinuous(portal, Quaternion.multiply(yawQ(45), Quaternion.fromEulerDegrees(0, 0, -1)), 60)
  text(V(px, 5.0, pz), 'RETURN TO WOW NIGHTSWARM\n<size=60%>level up there · click the rift</size>', 1.9, '#E8C8FF', { billboard: true, outline: '#14001E' })
  const hit = ent(undefined, V(px, 2.2, pz), yawQ(45), V(3.2, 4.2, 0.4))
  MeshCollider.setBox(hit, PTR)
  pointerEventsSystem.onPointerDown({ entity: hit, opts: { button: InputAction.IA_POINTER, hoverText: 'Return to WOW Nightswarm', maxDistance: 12 } }, () => goCastle())

  // arrival signs
  const [sx, sz] = LAYOUT.spawn
  text(V(sx + 1.5, 6.2, sz + 3.5), 'WOW — LAND OF THE GODS', 4.2, '#FFE9A8', { billboard: true, outline: '#3A2400' })
  text(V(sx + 1.5, 5.2, sz + 3.5), 'mine gold · climb · build the Tower of Babel together', 1.8, '#FFF6D8', { billboard: true, outline: '#2A1A00' })
  // THE MINER'S SHOP by the arrival
  const shop = ent(undefined, V(SHOP.x, 0, SHOP.z), yawQ(SHOP.yaw))
  GltfContainer.create(shop, { src: 'models/shop.glb', visibleMeshesCollisionMask: PHYS | PTR, invisibleMeshesCollisionMask: 0 })
  pointerEventsSystem.onPointerDown({ entity: shop, opts: { button: InputAction.IA_POINTER, hoverText: "THE MINER'S SHOP — buy mining machines", maxDistance: 10 } }, () => onShop && onShop())
  text(V(SHOP.x, 3.6, SHOP.z), "⛏ THE MINER'S SHOP ⛏\n<size=60%>pickaxe · drill · dynamite · excavator</size>", 1.8, '#FFD86A', { billboard: true, outline: '#2A1A00' })
  const tools = ['models/tool_pickaxe.glb', 'models/tool_drill.glb', 'models/tool_dynamite.glb']
  for (let i = 0; i < 3; i++) {
    const a = ((SHOP.yaw + 90) * Math.PI) / 180
    const off = (i - 1) * 1.0
    const t = ent(tools[i], V(SHOP.x + Math.sin(a) * off, 1.35, SHOP.z + Math.cos(a) * off), Quaternion.fromEulerDegrees(-60, SHOP.yaw + 180, 0))
    Tween.setRotateContinuous(t, Quaternion.fromEulerDegrees(0, 1, 0), 30)
  }
  setupTower()
  setupGod()
}

export function goCastle() {
  play('g_portal')
  void teleportTo({ worldCoordinates: { x: CASTLE.x, y: CASTLE.y } })
}

// ───────────────────────── the Tower of Babel ─────────────────────────
const floors: Entity[] = []
const ramps: Entity[] = []
let altar: Entity
let descend: Entity
export let arrow: Entity
const storeyCol: Entity[] = []
let scaffold: Entity
let building: Entity
let crown: Entity
let towerSign: Entity
let towerSub: Entity
let shownFloor = -1
let shownTier = -1
let shownProg = -1
let buildingSrc = ''
let collapsed = false
export const storeyR = (s: number) => T.storeyR[Math.max(0, Math.min(T.storeyR.length - 1, s))]
export const floorY = (f: number) => T.podium + f * T.floorH
const sliceSrc = (tier: number, f: number) => `models/tower/t${String(tier).padStart(2, '0')}_${f % 10}.gltf`

function setupTower() {
  for (let f = 0; f < T.floors; f++) {
    const r = storeyR(Math.floor(f / 10))
    floors.push(ent(undefined, V(T.x, floorY(f), T.z), yawQ(Math.floor(f / 10) * 11.25), V(r, T.floorH, r)))
  }
  for (let s = 0; s < 11; s++) {
    const e = ent(undefined, HIDE)
    MeshCollider.setCylinder(e, 0.5, 0.5, PHYS)
    storeyCol.push(e)
  }
  // the spiral way up: one segment per floor, one turn per storey
  for (let f = 0; f < T.floors; f++) ramps.push(ent(undefined, V(T.x, floorY(f), T.z), yawQ(f * 36)))
  altar = ent('models/altar.glb')
  descend = ent('models/fx_ring.glb')
  arrow = ent('models/arrow.glb')
  Tween.setRotateContinuous(arrow, Quaternion.fromEulerDegrees(0, 1, 0), 90)
  scaffold = ent('models/scaffold.glb')
  building = ent()
  crown = ent('models/crown.glb')
  towerSign = text(V(T.x, 5.4, T.z - T.offerR - 0.6), '', 2.6, '#FFE9A8', { billboard: true, outline: '#2A1A00' })
  towerSub = text(V(T.x, 4.4, T.z - T.offerR - 0.6), '', 1.4, '#FFFFFF', { billboard: true, outline: '#000000' })
}

/** shows the tower `tw`; returns true when the visible floor count changed */
export function setTower(tw: Tower, judging = false) {
  if (judging) {
    if (!collapsed) collapseTower()
    setText(towerSign, 'THE JUDGMENT OF BABEL')
    TextShape.getMutable(towerSign).textColor = Color4.fromHexString('#FF6A4A')
    setText(towerSub, 'the god has struck the tower down · treasure lies in the valley')
    return false
  }
  if (collapsed) {
    collapsed = false
    shownFloor = -1
    shownTier = -1
    for (const f of floors) {
      Tween.deleteFrom(f)
      if (TweenSequence.has(f)) TweenSequence.deleteFrom(f)
    }
  }
  const fl = Math.max(0, Math.min(T.floors, tw.floor))
  const tier = tw.tier
  const prog = tw.done ? 1 : tw.floorProgress
  let changed = false
  if (tier !== shownTier || fl !== shownFloor) {
    changed = shownFloor >= 0 && fl > shownFloor
    for (let f = 0; f < T.floors; f++) {
      const r = storeyR(Math.floor(f / 10))
      const t = Transform.getMutable(floors[f])
      t.position = V(T.x, floorY(f), T.z)
      t.scale = V(r, T.floorH, r)
      t.rotation = yawQ(Math.floor(f / 10) * 11.25)
      if (f < fl) GltfContainer.createOrReplace(floors[f], { src: sliceSrc(tier, f), visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
      else if (GltfContainer.has(floors[f])) GltfContainer.deleteFrom(floors[f])
      const rs = `models/ramp_${String(Math.floor(f / 10)).padStart(2, '0')}.glb`
      if (f < fl) {
        if (!GltfContainer.has(ramps[f])) GltfContainer.create(ramps[f], { src: rs, visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: PHYS })
      } else if (GltfContainer.has(ramps[f])) GltfContainer.deleteFrom(ramps[f])
    }
    for (let s = 0; s < 11; s++) {
      const n = Math.max(0, Math.min(10, fl - s * 10))
      const t = Transform.getMutable(storeyCol[s])
      if (n <= 0) t.position = HIDE
      else {
        const r = storeyR(s) * 2
        t.position = V(T.x, floorY(s * 10) + (n * T.floorH) / 2, T.z)
        t.scale = V(r, n * T.floorH, r)
      }
    }
    shownTier = tier
    shownFloor = fl
    shownProg = -1
    // the construction site on top + the way down
    const ra = storeyR(Math.min(10, Math.floor(fl / 10)))
    const at = Transform.getMutable(altar)
    at.position = V(T.x, floorY(fl) + 0.02, T.z)
    at.scale = V(ra, 1, ra)
    const dt_ = Transform.getMutable(descend)
    dt_.position = fl > 3 ? V(T.x, floorY(fl) + 0.08, T.z) : HIDE
    dt_.scale = V(1.4, 1, 1.4)
  }
  if (Math.abs(prog - shownProg) > 0.002) {
    shownProg = prog
    const r = storeyR(Math.floor(fl / 10))
    const st = Transform.getMutable(scaffold)
    const bt = Transform.getMutable(building)
    const ct = Transform.getMutable(crown)
    if (fl >= T.floors) {
      st.position = HIDE
      bt.position = HIDE
      ct.position = V(T.x, floorY(fl), T.z)
      ct.scale = V(storeyR(10) * 0.9, storeyR(10) * 0.9, storeyR(10) * 0.9)
    } else {
      const h = Math.max(0.06, prog) * T.floorH
      st.position = V(T.x, floorY(fl), T.z)
      st.scale = V(r, T.floorH * 1.15, r)
      const src = sliceSrc(tier, fl)
      if (src !== buildingSrc) {
        buildingSrc = src
        GltfContainer.createOrReplace(building, { src, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
      }
      bt.position = V(T.x, floorY(fl), T.z)
      bt.rotation = yawQ(Math.floor(fl / 10) * 11.25)
      bt.scale = V(r, h, r)
      ct.position = V(T.x, floorY(fl) + h + 0.05, T.z)
      const cs = Math.min(r * 0.45, 1.2 + fl * 0.04)
      ct.scale = V(cs, cs, cs)
    }
  }
  setText(towerSign, `${TOWERS[tier].name.toUpperCase()}`)
  TextShape.getMutable(towerSign).textColor = Color4.fromHexString(TOWERS[tier].color)
  setText(towerSub, tw.done ? 'COMPLETE — the Tower of God stands' : `floor ${fl} / ${T.floors}  ·  ${(tw.pct * 100).toFixed(3)}% of the way to God`)
  return changed
}

export const towerTopY = () => floorY(Math.max(0, shownFloor)) + 2
/** the floor you stand on at the top of the tower */
export const topY = () => floorY(Math.max(0, shownFloor))
export const topR = () => storeyR(Math.min(10, Math.floor(Math.max(0, shownFloor) / 10)))

/** THE JUDGMENT: the god's fist comes down and the tower crumbles, top first */
function collapseTower() {
  collapsed = true
  const top = Math.max(1, shownFloor)
  const topY = floorY(top)
  const ft = Transform.getMutable(fist)
  ft.scale = V(3.2, 3.2, 3.2)
  ft.rotation = Quaternion.fromEulerDegrees(0, 180, 0)
  Tween.createOrReplace(fist, { mode: Tween.Mode.Move({ start: V(T.x, Math.min(88, topY + 30), T.z + 6), end: V(T.x, Math.max(6, topY - 2), T.z) }), duration: 1400, easingFunction: EasingFunction.EF_EASEINQUAD })
  for (let f = 0; f < T.floors; f++) {
    if (!GltfContainer.has(floors[f])) continue
    const p = Transform.get(floors[f]).position
    const r = storeyR(Math.floor(f / 10))
    const delay = 1200 + (top - f) * 22
    const a = f * 2.4
    const end = V(T.x + Math.cos(a) * 2, T.podium * 0.5, T.z + Math.sin(a) * 2)
    // a short wait, then the fall (Tween + TweenSequence)
    Tween.createOrReplace(floors[f], { mode: Tween.Mode.Move({ start: p, end: p }), duration: delay, easingFunction: EasingFunction.EF_LINEAR })
    TweenSequence.createOrReplace(floors[f], {
      sequence: [
        { mode: Tween.Mode.Move({ start: p, end }), duration: 900 + (f % 7) * 120, easingFunction: EasingFunction.EF_EASEINQUAD },
        { mode: Tween.Mode.Scale({ start: V(r, T.floorH, r), end: V(0.01, 0.01, 0.01) }), duration: 600, easingFunction: EasingFunction.EF_EASEINQUAD }
      ]
    })
  }
  for (const c of storeyCol) Transform.getMutable(c).position = HIDE
  for (const r of ramps) if (GltfContainer.has(r)) GltfContainer.deleteFrom(r)
  Transform.getMutable(altar).position = HIDE
  Transform.getMutable(descend).position = HIDE
  Transform.getMutable(scaffold).position = HIDE
  Transform.getMutable(building).position = HIDE
  Transform.getMutable(crown).position = HIDE
  play('g_grab')
  smiteT = 1.3
}
let smiteT = 0
export function worldStep(dt: number) {
  if (smiteT > 0) {
    smiteT -= dt
    if (smiteT <= 0) {
      play('g_devour')
      play('g_tierup')
      later2(2.6, () => (Transform.getMutable(fist).position = HIDE))
    }
  }
  for (let i = wtimers.length - 1; i >= 0; i--) {
    wtimers[i].t -= dt
    if (wtimers[i].t <= 0) {
      const f = wtimers[i].fn
      wtimers.splice(i, 1)
      f()
    }
  }
}
const wtimers: { t: number; fn: () => void }[] = []
function later2(t: number, fn: () => void) {
  wtimers.push({ t, fn })
}

// ───────────────────────── treasure from the rubble ─────────────────────────
export const chests: { e: Entity; x: number; y: number; z: number; open: boolean }[] = []
let chestsOn = false
export function showChests(on: boolean) {
  if (on === chestsOn) return
  chestsOn = on
  for (let i = 0; i < chests.length; i++) {
    const c = chests[i]
    if (on) {
      c.open = false
      // they drop from the sky one after another
      Tween.createOrReplace(c.e, { mode: Tween.Mode.Move({ start: V(c.x, Math.min(85, c.y + 40), c.z), end: V(c.x, c.y, c.z) }), duration: 1500 + i * 140, easingFunction: EasingFunction.EF_EASEINQUAD })
    } else {
      Tween.deleteFrom(c.e)
      Transform.getMutable(c.e).position = HIDE
    }
  }
}
export function takeChest(i: number) {
  const c = chests[i]
  c.open = true
  Tween.deleteFrom(c.e)
  Transform.getMutable(c.e).position = HIDE
}

// ───────────────────────── the colossus ─────────────────────────
export let head: Entity
let eyes: Entity
let eyesRed: Entity
let beam: Entity
export let hand: Entity
export let fist: Entity
let headRot = Quaternion.Identity()

function setupChests() {
  for (const [x, y, z] of LAYOUT.chests) {
    const e = ent('models/chest.glb', HIDE, yawQ((x * 37) % 360))
    chests.push({ e, x, y, z, open: true })
  }
}

function setupGod() {
  setupChests()
  ent('models/god_body.glb', V(0, 0, 0))
  head = ent('models/god_head.glb', NECK)
  eyes = ent('models/god_eyes.glb', V(0, 0, 0), undefined, V(1, 1, 1), head)
  eyesRed = ent('models/god_eyes_red.glb', V(0, 0, 0), undefined, V(0, 0, 0), head)
  beam = ent('models/fx_beam.glb')
  hand = ent('models/god_hand.glb')
  fist = ent('models/god_fist.glb')
}

/** the god watches `target`; hunting = red eyes + a beam on you (0…1 = how sure he is) */
export function godLook(target: Vector3, dt: number, hunting: number) {
  const dx = target.x - NECK.x
  const dz = target.z - NECK.z
  const eyeY = NECK.y + EYE_LOCAL.y
  const yaw = Math.max(-50, Math.min(50, (Math.atan2(-dx, -dz) * 180) / Math.PI))
  const pitch = Math.max(-40, Math.min(6, (Math.atan2(target.y + 1.2 - eyeY, Math.hypot(dx, dz)) * 180) / Math.PI))
  const want = Quaternion.fromEulerDegrees(pitch * 0.85, yaw, 0)
  headRot = Quaternion.slerp(headRot, want, Math.min(1, dt * (hunting > 0 ? 3.5 : 1.2)))
  Transform.getMutable(head).rotation = headRot
  Transform.getMutable(eyes).scale = hunting > 0 ? V(0, 0, 0) : V(1, 1, 1)
  const k = hunting > 0 ? 0.6 + 0.4 * hunting : 0
  Transform.getMutable(eyesRed).scale = V(k, k, k)
  const bt = Transform.getMutable(beam)
  if (hunting <= 0) {
    bt.position = HIDE
    return
  }
  const eye = Vector3.add(NECK, Vector3.rotate(EYE_LOCAL, headRot))
  const to = V(target.x, target.y + 0.4, target.z)
  const dir = Vector3.subtract(to, eye)
  const len = Vector3.length(dir)
  bt.position = eye
  bt.rotation = Quaternion.lookRotation(Vector3.normalize(dir))
  const r = 0.4 + 1.6 * hunting
  bt.scale = V(r, r, len)
}

// ───────────────────────── fx pools ─────────────────────────
export class Pool {
  free: Entity[] = []
  constructor(src: string, n: number) {
    for (let i = 0; i < n; i++) this.free.push(ent(src))
  }
  take() {
    return this.free.pop()
  }
  give(e: Entity) {
    Tween.deleteFrom(e)
    if (TweenSequence.has(e)) TweenSequence.deleteFrom(e)
    Transform.getMutable(e).position = HIDE
    this.free.push(e)
  }
}
export function fly(e: Entity, from: Vector3, to: Vector3, ms: number, ease = EasingFunction.EF_EASEINQUAD) {
  Transform.getMutable(e).position = from
  Tween.createOrReplace(e, { mode: Tween.Mode.Move({ start: from, end: to }), duration: ms, easingFunction: ease })
}
export function pulse(e: Entity, a: Vector3, b: Vector3, ms: number) {
  Tween.createOrReplace(e, { mode: Tween.Mode.Scale({ start: a, end: b }), duration: ms, easingFunction: EasingFunction.EF_EASESINE })
  TweenSequence.createOrReplace(e, { sequence: [], loop: TweenLoop.TL_YOYO })
}
export { HIDE }
