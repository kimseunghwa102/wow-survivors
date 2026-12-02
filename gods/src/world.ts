// The static land, the Gods' Cliff with its climbing routes and house ledges, and the colossus.
import {
  engine, Entity, Transform, GltfContainer, LightSource, Tween, TextShape, Billboard, BillboardMode, Font, TextAlignMode,
  MeshCollider, InputAction, pointerEventsSystem, ColliderLayer, EasingFunction, TweenSequence, TweenLoop, SkyboxTime
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color3, Color4 } from '@dcl/sdk/math'
import { teleportTo } from '~system/RestrictedActions'
import { LAYOUT } from './layout'
import { CASTLE, CLIFF, fmt } from './defs'
import { t, houseName } from './i18n'
import type { Home } from './api'
import { play } from './sfx'

export const V = Vector3.create
const HIDE = V(8, -40, 8)
const PHYS = ColliderLayer.CL_PHYSICS
const PTR = ColliderLayer.CL_POINTER
const CL = LAYOUT.cliff
const HOUSE_K = 0.7
const HOUSE_Z = 0.25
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
export const SHOP = { x: LAYOUT.shop[0], z: LAYOUT.shop[1], yaw: 180 }
export let onShop: (() => void) | null = null
let onVein: ((i: number) => void) | null = null
export function setVeinHandler(fn: (i: number) => void) {
  onVein = fn
}
export function setShopHandler(fn: () => void) {
  onShop = fn
}
const veinEnts: Entity[] = []
const langTexts: { e: Entity; fn: () => string }[] = []
export const veins: { e: Entity; glow: Entity; x: number; y: number; z: number; sx: number; sz: number }[] = []

export function buildWorld() {
  // a fixed golden dusk: the god glows against the sunset
  SkyboxTime.createOrReplace(engine.RootEntity, { fixedTime: 47000 })
  const land = ent()
  Transform.getMutable(land).position = V(0, 0, 0)
  GltfContainer.create(land, { src: 'models/terrain.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  const crags = ent(undefined, V(0, 0, 0))
  GltfContainer.create(crags, { src: 'models/crags.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })

  for (const v of LAYOUT.veins) {
    const e = ent(undefined, V(v.x, v.y, v.z), yawQ(v.yaw))
    GltfContainer.create(e, { src: 'models/vein.glb', visibleMeshesCollisionMask: PHYS | PTR, invisibleMeshesCollisionMask: 0 })
    const idx = veins.length
    pointerEventsSystem.onPointerDown({ entity: e, opts: { button: InputAction.IA_POINTER, hoverText: t('tapMine'), maxDistance: 12 } }, () => onVein && onVein(idx))
    veinEnts.push(e)
    const glow = ent('models/vein_glow.glb', V(v.x, v.y + 1.3, v.z))
    veins.push({ e, glow, x: v.x, y: v.y, z: v.z, sx: v.sx, sz: v.sz })
  }

  // lights: braziers, the arrival, the quarry, the god's face
  for (const pl of LAYOUT.pillars.slice(0, 3)) light(V(pl.x, 8, pl.z - pl.a - 5), '#FFE0A0', 4, 20)
  light(V(LAYOUT.spawn[0], 3, LAYOUT.spawn[1]), '#B48CFF', 3, 10)
  light(V(32, 12, 56), '#FFC860', 8, 30)
  light(V(NECK.x, NECK.y + 10, NECK.z - 14), '#FFE2A0', 10, 28)

  // the rift home
  const [px, pz] = LAYOUT.portal
  const portal = ent('models/fx_r_portal.glb', V(px, 2.2, pz), yawQ(45))
  Tween.setRotateContinuous(portal, Quaternion.multiply(yawQ(45), Quaternion.fromEulerDegrees(0, 0, -1)), 60)
  langTexts.push({ e: text(V(px, 5.0, pz), '', 1.9, '#E8C8FF', { billboard: true, outline: '#14001E' }), fn: () => t('portal') })
  const hit = ent(undefined, V(px, 2.2, pz), yawQ(45), V(3.2, 4.2, 0.4))
  MeshCollider.setBox(hit, PTR)
  pointerEventsSystem.onPointerDown({ entity: hit, opts: { button: InputAction.IA_POINTER, hoverText: 'Return to WOW Nightswarm', maxDistance: 12 } }, () => goCastle())

  // arrival signs
  const [sx, sz] = LAYOUT.spawn
  text(V(sx + 1.5, 6.2, sz + 3.5), 'WOW — LAND OF THE GODS', 4.2, '#FFE9A8', { billboard: true, outline: '#3A2400' })
  langTexts.push({ e: text(V(sx + 1.5, 5.2, sz + 3.5), '', 2.0, '#FFF6D8', { billboard: true, outline: '#2A1A00' }), fn: () => `${t('mine')} → ${t('climb')} → ${t('home')}` })
  // THE MINER'S SHOP by the arrival
  const shop = ent(undefined, V(SHOP.x, 0, SHOP.z), yawQ(SHOP.yaw))
  GltfContainer.create(shop, { src: 'models/shop.glb', visibleMeshesCollisionMask: PHYS | PTR, invisibleMeshesCollisionMask: 0 })
  pointerEventsSystem.onPointerDown({ entity: shop, opts: { button: InputAction.IA_POINTER, hoverText: "MINER'S SHOP", maxDistance: 10 } }, () => onShop && onShop())
  langTexts.push({ e: text(V(SHOP.x, 3.6, SHOP.z), '', 1.8, '#FFD86A', { billboard: true, outline: '#2A1A00' }), fn: () => t('shopSign') })
  const tools = ['models/tool_pickaxe.glb', 'models/tool_drill.glb', 'models/tool_dynamite.glb']
  for (let i = 0; i < 3; i++) {
    const a = ((SHOP.yaw + 90) * Math.PI) / 180
    const off = (i - 1) * 1.0
    const t = ent(tools[i], V(SHOP.x + Math.sin(a) * off, 1.35, SHOP.z + Math.cos(a) * off), Quaternion.fromEulerDegrees(-60, SHOP.yaw + 180, 0))
    Tween.setRotateContinuous(t, Quaternion.fromEulerDegrees(0, 1, 0), 30)
  }
  setupCliff()
  setupGod()
}

export function goCastle() {
  play('g_portal')
  void teleportTo({ worldCoordinates: { x: CASTLE.x, y: CASTLE.y } })
}

// ───────────────────────── the Gods' Cliff ─────────────────────────
export type PlotDef = { id: number; x: number; y: number; z: number; yaw: number; route: number; step: number; nx: number; nz: number; tx: number; tz: number; price: number; summit?: boolean }
export const PLOTS = LAYOUT.plots as unknown as readonly PlotDef[]
export let arrow: Entity
type PlotEnt = { def: PlotDef; house: Entity; guard: Entity; rubble: Entity; sign: Entity; title: Entity; sub: Entity; hit: Entity; lv: number; gk: number; hp: number; owned: boolean }
export const plotEnts: PlotEnt[] = []
let onPlot: ((id: number) => void) | null = null
let onLift: (() => void) | null = null
const liftEnts: Entity[] = []
export function setPlotHandler(fn: (id: number) => void) {
  onPlot = fn
}
export function setLiftHandler(fn: () => void) {
  onLift = fn
}
/** plot-local (u along the face, y, v out from the cliff) → world */
export function plotPoint(d: PlotDef, u: number, y: number, v: number) {
  return V(d.x + d.tx * u + d.nx * v, d.y + y, d.z + d.tz * u + d.nz * v)
}
export const plotHalf = (d: PlotDef) => (d.summit ? { u: 3.4, v: 3.4 } : { u: CL.plotAlong / 2, v: (CL.plotOut - CL.plotIn) / 2 })
/** where you stand when you arrive at a plot (the entry strip on the cliff side) */
export const plotDoor = (d: PlotDef) => plotPoint(d, 0, 0.3, -plotHalf(d).v + 0.6)
/** is `p` standing on this plot? */
export function onPlotAt(d: PlotDef, p: Vector3) {
  const dx = p.x - d.x
  const dz = p.z - d.z
  const u = dx * d.tx + dz * d.tz
  const v = dx * d.nx + dz * d.nz
  const h = plotHalf(d)
  return Math.abs(u) <= h.u + 0.3 && Math.abs(v) <= h.v + 0.4 && p.y > d.y - 0.6 && p.y < d.y + 4
}

function setupCliff() {
  const cliff = ent(undefined, V(0, 0, 0))
  GltfContainer.create(cliff, { src: 'models/cliff.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  const holds = ent(undefined, V(0, 0, 0))
  GltfContainer.create(holds, { src: 'models/holds.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  const trees = ent(undefined, V(0, 0, 0))
  GltfContainer.create(trees, { src: 'models/trees.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  ent('models/fog.glb', V(0, 0, 0))
  for (let r = 0; r < CL.starts.length; r++) {
    // the foot of each route: a rope lift + a sign
    const st = CL.starts[r]
    const yaw = (Math.atan2(st.nx, st.nz) * 180) / Math.PI
    const lp = V(st.x + st.nx * 2.5, 0, st.z + st.nz * 2.5)
    const lift = ent(undefined, lp, yawQ(yaw))
    GltfContainer.create(lift, { src: 'models/lift.glb', visibleMeshesCollisionMask: PHYS | PTR, invisibleMeshesCollisionMask: PHYS })
    pointerEventsSystem.onPointerDown({ entity: lift, opts: { button: InputAction.IA_POINTER, hoverText: 'ROPE LIFT', maxDistance: 8 } }, () => onLift && onLift())
    liftEnts.push(lift)
    langTexts.push({ e: text(V(lp.x, 4.6, lp.z), '', 1.6, '#FFD86A', { billboard: true, outline: '#2A1A00' }), fn: () => `${t('climbSign')}\n<size=55%>${t('liftSign')}</size>` })
  }
  for (const d of PLOTS) {
    if (!d.summit) {
      const slab = ent(undefined, V(d.x, d.y, d.z), yawQ(d.yaw))
      GltfContainer.create(slab, { src: 'models/plot.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
    }
    const hp_ = plotPoint(d, 0, 0, HOUSE_Z)
    const house = ent(undefined, hp_, yawQ(d.yaw), V(HOUSE_K, HOUSE_K, HOUSE_K))
    const guard = ent(undefined, V(d.x, d.y, d.z), yawQ(d.yaw))
    const rubble = ent(undefined, V(d.x, d.y, d.z), yawQ(d.yaw))
    const sp = plotPoint(d, 2.4, 0, -plotHalf(d).v + 0.7)
    const sign = ent('models/sale_sign.glb', sp, yawQ(d.yaw))
    const title = text(V(d.x, d.y + 3.2, d.z), '', 1.5, '#FFD86A', { billboard: true, outline: '#2A1A00' })
    const sub = text(V(d.x, d.y + 2.5, d.z), '', 1.0, '#FFFFFF', { billboard: true, outline: '#000000' })
    // a click target over the whole plot
    const h = plotHalf(d)
    const hit = ent(undefined, V(d.x, d.y + 1.6, d.z), yawQ(d.yaw), V(h.u * 2, 3.2, h.v * 2))
    MeshCollider.setBox(hit, PTR)
    pointerEventsSystem.onPointerDown({ entity: hit, opts: { button: InputAction.IA_POINTER, hoverText: 'Ledge', maxDistance: 14 } }, () => onPlot && onPlot(d.id))
    plotEnts.push({ def: d, house, guard, rubble, sign, title, sub, hit, lv: -1, gk: -1, hp: -1, owned: false })
  }
  arrow = ent('models/arrow.glb')
  Tween.setRotateContinuous(arrow, Quaternion.fromEulerDegrees(0, 1, 0), 90)
}

const bar = (hp: number) => {
  const n = Math.max(0, Math.min(10, Math.round(hp / 10)))
  return '|'.repeat(n) + '.'.repeat(10 - n)
}
const lastHome = new Map<number, Home | null>()
/** language changed: rewrite every sign, plot label and hover text */
export function refreshTexts() {
  for (const l of langTexts) setText(l.e, l.fn())
  for (const e of veinEnts) pointerEventsSystem.onPointerDown({ entity: e, opts: { button: InputAction.IA_POINTER, hoverText: t('tapMine'), maxDistance: 12 } }, () => onVein && onVein(veinEnts.indexOf(e)))
  for (const e of liftEnts) pointerEventsSystem.onPointerDown({ entity: e, opts: { button: InputAction.IA_POINTER, hoverText: t('hoverLift'), maxDistance: 8 } }, () => onLift && onLift())
  for (const p of plotEnts) {
    p.lv = p.owned ? p.lv : -2
    setPlot(p.def.id, lastHome.get(p.def.id) ?? null)
  }
}
/** show a plot as free (for sale) or as someone's home, crumbling with its condition */
export function setPlot(id: number, h: Home | null, myLevel = 0) {
  const p = plotEnts[id]
  if (!p) return
  lastHome.set(id, h)
  const d = p.def
  if (!h) {
    if (p.owned || p.lv !== -1) {
      if (GltfContainer.has(p.house)) GltfContainer.deleteFrom(p.house)
      if (GltfContainer.has(p.guard)) GltfContainer.deleteFrom(p.guard)
      if (GltfContainer.has(p.rubble)) GltfContainer.deleteFrom(p.rubble)
    }
    p.owned = false
    p.lv = -1
    p.gk = -1
    Transform.getMutable(p.sign).scale = V(1, 1, 1)
    setText(p.title, d.price > 0 ? t('forSale', { p: fmt(d.price) }) : t('freeLedge'))
    setText(p.sub, t('walkOn'))
    TextShape.getMutable(p.title).textColor = Color4.fromHexString(d.price > 0 ? '#9FE8FF' : '#7CFF9A')
    pointerEventsSystem.onPointerDown({ entity: p.hit, opts: { button: InputAction.IA_POINTER, hoverText: d.price > 0 ? t('forSale', { p: fmt(d.price) }) : t('freeLedge'), maxDistance: 14 } }, () => onPlot && onPlot(d.id))
    return
  }
  void myLevel
  Transform.getMutable(p.sign).scale = V(0, 0, 0)
  if (h.level !== p.lv) {
    GltfContainer.createOrReplace(p.house, { src: `models/house_${h.level}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: PHYS })
    p.lv = h.level
  }
  const gk = h.guard > 0 ? Math.max(1, h.guardKind) : 0
  if (gk !== p.gk) {
    if (gk > 0) GltfContainer.createOrReplace(p.guard, { src: `models/guard_${gk}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
    else if (GltfContainer.has(p.guard)) GltfContainer.deleteFrom(p.guard)
    p.gk = gk
  }
  const rub = h.hp < 60
  if (rub && !GltfContainer.has(p.rubble)) GltfContainer.create(p.rubble, { src: 'models/rubble.glb', visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
  if (!rub && GltfContainer.has(p.rubble)) GltfContainer.deleteFrom(p.rubble)
  // crumbling: the house sinks and leans as its condition drops
  const k = 1 - h.hp / 100
  const ht = Transform.getMutable(p.house)
  ht.position = plotPoint(d, 0, -0.5 * k * k, HOUSE_Z)
  ht.rotation = Quaternion.multiply(yawQ(d.yaw), Quaternion.fromEulerDegrees(9 * k * k, 0, 6 * k * k))
  const top = CLIFF.houses[h.level].h * HOUSE_K
  Transform.getMutable(p.title).position = V(d.x, d.y + top + 1.6, d.z)
  Transform.getMutable(p.sub).position = V(d.x, d.y + top + 0.9, d.z)
  setText(p.title, `${h.mine ? '* ' : ''}${t('homeOf', { owner: h.owner, house: houseName(h.level) })}${h.mine ? ' *' : ''}`)
  setText(p.sub, `${bar(h.hp)} ${h.hp}%${h.guard > 0 ? `   ${t('defend')} ${h.guard}` : ''}`)
  TextShape.getMutable(p.title).textColor = Color4.fromHexString(h.mine ? '#FFE27A' : '#FFFFFF')
  TextShape.getMutable(p.sub).textColor = Color4.fromHexString(h.hp >= 60 ? '#7CFF9A' : h.hp >= 30 ? '#FFC24A' : '#FF5A4A')
  p.owned = true
  p.hp = h.hp
  pointerEventsSystem.onPointerDown(
    { entity: p.hit, opts: { button: InputAction.IA_POINTER, hoverText: h.mine ? t('myHome') : t('homeOf', { owner: h.owner, house: houseName(h.level) }), maxDistance: 14 } },
    () => onPlot && onPlot(d.id)
  )
}

/** a raid hits this house: it shudders */
export function shakeHouse(id: number) {
  const p = plotEnts[id]
  if (!p) return
  const k = HOUSE_K
  Tween.createOrReplace(p.house, { mode: Tween.Mode.Scale({ start: V(k * 0.82, k * 0.7, k * 0.82), end: V(k, k, k) }), duration: 900, easingFunction: EasingFunction.EF_EASEOUTELASTIC })
}

export function worldStep(dt: number) {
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

// ───────────────────────── the colossus ─────────────────────────
export let head: Entity
let eyes: Entity
let eyesRed: Entity
let beam: Entity
export let hand: Entity
export let fist: Entity
let headRot = Quaternion.Identity()

function setupGod() {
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
