// The sealed plaza (paving, the arena ring, sakura, houses, a shrine, painted far city + sky ceiling) and entity helpers.
import {
  engine, Entity, Transform, GltfContainer, TextShape, Billboard, BillboardMode, Font, TextAlignMode, MeshCollider, InputAction,
  pointerEventsSystem, ColliderLayer, SkyboxTime, Tween
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color3, Color4 } from '@dcl/sdk/math'
import { movePlayerTo } from '~system/RestrictedActions'
import { LAYOUT } from './layout'
import { t } from './i18n'

export const V = Vector3.create
export const HIDE = V(8, -40, 8)
const PHYS = ColliderLayer.CL_PHYSICS
const PTR = ColliderLayer.CL_POINTER
export const yawQ = (d: number) => Quaternion.fromEulerDegrees(0, d, 0)
export const ARENA = V(LAYOUT.arena[0], 0, LAYOUT.arena[1])

export function ent(src?: string, pos = HIDE, rot = Quaternion.Identity(), scale = V(1, 1, 1), parent?: Entity) {
  const e = engine.addEntity()
  Transform.create(e, { position: pos, rotation: rot, scale, parent })
  if (src) GltfContainer.create(e, { src, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
  return e
}
export function text(pos: Vector3, value: string, size: number, color: string, opts: { billboard?: boolean; outline?: string; parent?: Entity } = {}) {
  const e = engine.addEntity()
  Transform.create(e, { position: pos, parent: opts.parent })
  TextShape.create(e, {
    text: value, fontSize: size, textColor: Color4.fromHexString(color), outlineWidth: opts.outline ? 0.18 : 0,
    outlineColor: Color3.fromHexString(opts.outline ?? '#000000'), font: Font.F_SANS_SERIF, textAlign: TextAlignMode.TAM_MIDDLE_CENTER
  })
  if (opts.billboard) Billboard.create(e, { billboardMode: BillboardMode.BM_ALL })
  return e
}
export function setText(e: Entity, v: string) {
  const tx = TextShape.getMutable(e)
  if (tx.text !== v) tx.text = v
}
const langTexts: { e: Entity; fn: () => string }[] = []
export function refreshTexts() {
  for (const l of langTexts) setText(l.e, l.fn())
}

export function buildWorld() {
  SkyboxTime.createOrReplace(engine.RootEntity, { fixedTime: 43200 })
  const plaza = ent(undefined, V(0, 0, 0))
  GltfContainer.create(plaza, { src: 'models/plaza.glb', visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: PHYS })
  const castle = ent(undefined, V(0, 0, 0))
  GltfContainer.create(castle, { src: 'models/castle.glb', visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: PHYS })
  petals()
  const walls = ent(undefined, V(0, 0, 0))
  GltfContainer.create(walls, { src: 'models/walls.glb', visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: PHYS })
  const wallsHi = ent(undefined, V(0, 0, 0))
  GltfContainer.create(wallsHi, { src: 'models/walls_hi.glb', visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: PHYS })
  text(V(ARENA.x, 0.08, ARENA.z - LAYOUT.arenaR - 1.2), 'WOW BUILDING BREAKER', 1.4, '#FFE9A8', { outline: '#3A2400' })
  wormholes()
  refreshTexts()
}

const CELLSET = new Set((LAYOUT.cells as unknown as number[][]).map((c) => `${c[0]},${c[1]}`))
const inside = (x: number, z: number) => CELLSET.has(`${Math.floor(x / 16)},${Math.floor(z / 16)}`) && x % 16 > 0.3 && x % 16 < 15.7 && ((z % 16) + 16) % 16 > 0.3 && ((z % 16) + 16) % 16 < 15.7
// sakura petals drifting down around the arena
function petals() {
  type P = { e: Entity; x: number; y: number; z: number; vx: number; vz: number; ph: number; spin: number }
  const ps: P[] = []
  const reset = (p: P, top: boolean) => {
    const a = Math.random() * Math.PI * 2
    const r = 4 + Math.random() * 22
    p.x = ARENA.x + Math.cos(a) * r
    p.z = ARENA.z + Math.sin(a) * r
    p.y = top ? 9 + Math.random() * 6 : Math.random() * 14
    p.vx = 0.35 + Math.random() * 0.3
    p.vz = (Math.random() - 0.5) * 0.4
    p.ph = Math.random() * 6.28
  }
  for (let i = 0; i < 36; i++) {
    const p: P = { e: ent('models/petal.glb', HIDE, Quaternion.Identity(), V(1, 1, 1)), x: 0, y: 0, z: 0, vx: 0, vz: 0, ph: 0, spin: 60 + Math.random() * 120 }
    reset(p, false)
    ps.push(p)
  }
  let t = 0
  engine.addSystem((dt) => {
    t += dt
    for (const p of ps) {
      p.y -= dt * (0.55 + 0.25 * Math.sin(t * 1.3 + p.ph))
      p.x += dt * (p.vx + 0.4 * Math.sin(t * 0.9 + p.ph))
      p.z += dt * (p.vz + 0.3 * Math.cos(t * 0.7 + p.ph))
      if (p.y < 0.05 || Math.hypot(p.x - ARENA.x, p.z - ARENA.z) > 28 || !inside(p.x, p.z)) reset(p, true)
      const tr = Transform.getMutable(p.e)
      tr.position = V(p.x, p.y, p.z)
      tr.rotation = Quaternion.fromEulerDegrees(t * p.spin + p.ph * 50, t * p.spin * 0.7, p.ph * 30)
    }
  })
}

// two torii wormholes: walk into one and you step out of the other (same scene: no loading)
const WORMS = [
  { x: 42, z: -18, look: { x: LAYOUT.spawn[0], z: LAYOUT.spawn[1] }, s: 1.0, label: 'wormShops', model: 'worm_a', r: 1.2, out: 2.8, pond: false },
  // the village end stands in the pond: wade into the water and you are through
  { x: 46, z: 60, look: { x: 30, z: 55.6 }, s: 1.0, label: 'wormArena', model: 'worm_b', r: 4.4, out: 6.4, pond: true }
]
function wormholes() {
  const gates = WORMS.map((w) => {
    const yaw = Math.atan2(w.look.x - w.x, w.look.z - w.z) * 180 / Math.PI
    const fx = Math.sin(yaw * Math.PI / 180)
    const fz = Math.cos(yaw * Math.PI / 180)
    const gate = ent(`models/${w.model}.glb`, V(w.x, 0, w.z), yawQ(yaw + 180), V(w.s, w.s, w.s))
    const swirl = ent('models/worm_swirl.glb', V(0, 1.95, -0.04), Quaternion.Identity(), V(1, 1, 1), gate)
    Tween.setRotateContinuous(swirl, Quaternion.fromEulerDegrees(0, 0, -1), 70)
    if (w.pond) {
      // the pond itself turns into a slow whirlpool
      const flat = ent(undefined, V(w.x, 0.13, w.z), Quaternion.fromEulerDegrees(90, 0, 0), V(3.75, 2.57, 1))
      const pool = ent('models/worm_swirl.glb', V(0, 0, 0), Quaternion.Identity(), V(1, 1, 1), flat)
      Tween.setRotateContinuous(pool, Quaternion.fromEulerDegrees(0, 0, 1), 40)
    }
    const lbl = w.label
    langTexts.push({ e: text(V(w.x, 4.4, w.z), '', 1.0, '#E8C8FF', { billboard: true, outline: '#14001E' }), fn: () => t(lbl as any) })
    return { x: w.x, z: w.z, fx, fz, s: w.s, r: w.r, out: w.out }
  })
  let cool = 0
  engine.addSystem((dt) => {
    cool = Math.max(0, cool - dt)
    if (cool > 0) return
    const tr = Transform.getOrNull(engine.PlayerEntity)
    if (!tr) return
    const p = tr.position
    for (let i = 0; i < gates.length; i++) {
      const g = gates[i]
      if (p.y < 2.5 && Math.hypot(p.x - g.x, p.z - g.z) < g.r) {
        const o = gates[1 - i]
        const out = V(o.x + o.fx * o.out, 0.3, o.z + o.fz * o.out)
        cool = 1.5
        void movePlayerTo({ newRelativePosition: out, cameraTarget: V(o.x + o.fx * 12, 1.6, o.z + o.fz * 12) })
        break
      }
    }
  })
}
