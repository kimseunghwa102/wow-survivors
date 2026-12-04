// The static archipelago (sea, voxel islands, clouds, hangar), geometry queries, and small entity helpers.
import {
  engine, Entity, Transform, GltfContainer, TextShape, Billboard, BillboardMode, Font, TextAlignMode, MeshCollider, InputAction,
  pointerEventsSystem, ColliderLayer, SkyboxTime, Tween, AvatarModifierArea, AvatarModifierType, MeshRenderer, Material,
  TextureWrapMode, TextureFilterMode, EasingFunction
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color3, Color4, Vector2 } from '@dcl/sdk/math'
import { teleportTo } from '~system/RestrictedActions'
import { LAYOUT } from './layout'
import { CASTLE } from './defs'
import { t } from './i18n'

export const V = Vector3.create
export const HIDE = V(8, -40, 8)
const PHYS = ColliderLayer.CL_PHYSICS
const PTR = ColliderLayer.CL_POINTER
export const yawQ = (d: number) => Quaternion.fromEulerDegrees(0, d, 0)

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

// ───────────────────────── geometry ─────────────────────────
const CELLS = new Set(LAYOUT.cells.map((c) => `${c[0]},${c[1]}`))
export const owned = (x: number, z: number) => CELLS.has(`${Math.floor(x / 16)},${Math.floor(z / 16)}`)
const G = LAYOUT.grid
/** height of the land (or the sea) under (x, z) */
export function groundY(x: number, z: number) {
  const i = Math.floor((x - G.x0) / LAYOUT.vox)
  const j = Math.floor((z - G.z0) / LAYOUT.vox)
  if (i < 0 || j < 0 || i >= G.nx || j >= G.nz) return LAYOUT.water
  const h = G.h.charCodeAt(j * G.nx + i) - 48
  return Math.max(LAYOUT.water, h)
}
/** the canyon rock (and anything outside the estate): never flyable */
export const blocked = (x: number, z: number) => !owned(x, z) || groundY(x, z) >= LAYOUT.block
/** open sky with `m` metres to spare in every direction */
export function free(x: number, z: number, m: number) {
  if (blocked(x, z)) return false
  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4
    if (blocked(x + Math.cos(a) * m, z + Math.sin(a) * m)) return false
  }
  return true
}
export const CEIL = LAYOUT.ceil
export const HANGAR = V(LAYOUT.hangar[0], LAYOUT.runwayY, LAYOUT.hangar[1])
/** where the jet waits (on the runway in front of the hangar) and where it takes off towards (+z) */
export const PAD = V(LAYOUT.hangar[0] + 0.5, LAYOUT.runwayY + 0.32, LAYOUT.hangar[1] + 5.5)
export const PAD_SCALE = 1.0
/** a closed booth under the runway where the pilot's avatar waits while the plane flies */
export const BOOTH = V(LAYOUT.hangar[0] - 2.6, LAYOUT.runwayY + 0.1, LAYOUT.hangar[1] - 1.6)

// ───────────────────────── the archipelago ─────────────────────────
let onFly: (() => void) | null = null
export const setFlyHandler = (fn: () => void) => (onFly = fn)
export let padJet: Entity
let padTier = -1
const langTexts: { e: Entity; fn: () => string }[] = []
export function refreshTexts() {
  for (const l of langTexts) setText(l.e, l.fn())
}

export function buildWorld() {
  SkyboxTime.createOrReplace(engine.RootEntity, { fixedTime: 43200 })
  ent('models/sea.glb', V(0, 0, 0))
  const isl = ent(undefined, V(0, 0, 0))
  GltfContainer.create(isl, { src: 'models/islands.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: PHYS })
  const cl = ent(undefined, V(0, 0, 0))
  GltfContainer.create(cl, { src: 'models/cliffs.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  ent('models/clouds.glb', V(0, 0, 0))
  buildLife()

  // the jet on the pad: click it (or the FLY button) to take off
  padJet = ent(undefined, PAD, yawQ(0), V(PAD_SCALE, PAD_SCALE, PAD_SCALE))
  setPadJet(0)
  const hit = ent(undefined, V(PAD.x, PAD.y + 0.4, PAD.z), yawQ(0), V(4, 1.8, 4))
  MeshCollider.setBox(hit, PTR)
  pointerEventsSystem.onPointerDown({ entity: hit, opts: { button: InputAction.IA_POINTER, hoverText: 'FLY', maxDistance: 14 } }, () => onFly && onFly())
  langTexts.push({ e: text(V(PAD.x, PAD.y + 3.0, PAD.z), '', 2.2, '#FFD86A', { billboard: true, outline: '#2A1A00' }), fn: () => t('padSign') })
  text(V(HANGAR.x, HANGAR.y + 8.6, HANGAR.z + 2.8), 'WOW SKY ACES', 3.2, '#FFE9A8', { outline: '#3A2400' })

  // the pilot's booth: closed on all sides, avatars inside are hidden
  const b = BOOTH
  for (const [x, z, sx, sz] of [[0, -0.9, 2, 0.2], [0, 0.9, 2, 0.2], [-0.9, 0, 0.2, 2], [0.9, 0, 0.2, 2]] as const) {
    const w = ent(undefined, V(b.x + x, b.y + 1.5, b.z + z), Quaternion.Identity(), V(sx, 3, sz))
    MeshCollider.setBox(w, PHYS)
  }
  const roof = ent(undefined, V(b.x, b.y + 3.0, b.z), Quaternion.Identity(), V(2, 0.2, 2))
  MeshCollider.setBox(roof, PHYS)
  const hideA = ent(undefined, V(b.x, b.y + 1.5, b.z))
  AvatarModifierArea.create(hideA, { area: V(1.8, 3, 1.8), modifiers: [AvatarModifierType.AMT_HIDE_AVATARS], excludeIds: [] })

  // the portal home
  const [px, pz] = [LAYOUT.spawn[0] - 7, LAYOUT.spawn[1] + 0.5]
  const portal = ent('models/fx_r_portal.glb', V(px, LAYOUT.runwayY + 1.8, pz), yawQ(90), V(0.7, 0.7, 0.7))
  Tween.setRotateContinuous(portal, Quaternion.fromEulerDegrees(0, 0, -1), 60)
  const ph = ent(undefined, V(px, LAYOUT.runwayY + 1.6, pz), Quaternion.Identity(), V(2, 3, 2))
  MeshCollider.setBox(ph, PTR)
  pointerEventsSystem.onPointerDown({ entity: ph, opts: { button: InputAction.IA_POINTER, hoverText: 'WOW Nightswarm', maxDistance: 10 } }, () => {
    void teleportTo({ worldCoordinates: { x: CASTLE.x, y: CASTLE.y } })
  })
  langTexts.push({ e: text(V(px, LAYOUT.runwayY + 3.8, pz), '', 1.4, '#E8C8FF', { billboard: true, outline: '#14001E' }), fn: () => t('portal') })
  refreshTexts()
}

// ───────────────────────── the living world ─────────────────────────
const tex = (src: string) =>
  Material.Texture.Common({ src, wrapMode: TextureWrapMode.TWM_REPEAT, filterMode: TextureFilterMode.TFM_POINT })
const planeUv = (u: number, v: number) => [0, 0, 0, v, u, v, u, 0, 0, 0, 0, v, u, v, u, 0]
type Mover = { e: Entity; a: Vector3; b: Vector3; t: number; T: number; bob: number; yaw: number; balloon: boolean }
const movers: Mover[] = []
let smoke: Entity[] = []
let smokeI = 0
let smokeT = 0

function buildLife() {
  // the sea: one animated sheet per parcel
  for (const [cx, cz] of LAYOUT.cells) {
    const e = ent(undefined, V(cx * 16 + 8, LAYOUT.water, cz * 16 + 8), Quaternion.fromEulerDegrees(90, 0, 0), V(16, 16, 1))
    MeshRenderer.setPlane(e, planeUv(5, 5))
    Material.setPbrMaterial(e, { texture: tex('images/water.png'), roughness: 0.25, metallic: 0.05, specularIntensity: 0.6 })
    Tween.setTextureMoveContinuous(e, Vector2.create(0.012, 0.02), 1)
  }
  // waterfalls pouring down the canyon walls
  for (const w of LAYOUT.waterfalls) {
    const h = w.top - LAYOUT.water
    const yaw = (Math.atan2(w.nx, w.nz) * 180) / Math.PI
    const e = ent(undefined, V(w.x + w.nx * 0.12, LAYOUT.water + h / 2, w.z + w.nz * 0.12), Quaternion.fromEulerDegrees(0, yaw, 0), V(w.w, h, 1))
    MeshRenderer.setPlane(e, planeUv(1, h / 4))
    Material.setPbrMaterial(e, {
      texture: tex('images/waterfall.png'), emissiveTexture: tex('images/waterfall.png'), emissiveColor: Color3.create(0.55, 0.7, 0.8), emissiveIntensity: 0.7,
      roughness: 0.3
    })
    Tween.setTextureMoveContinuous(e, Vector2.create(0, 0.35), 1)
  }
  // windmills
  for (const m of LAYOUT.windmills) {
    const e = ent('models/mill_blades.glb', V(m.x, m.y + 1.95, m.z - 0.42))
    Tween.setRotateContinuous(e, Quaternion.fromEulerDegrees(0, 0, 1), 40 + Math.random() * 30)
  }
  // sailboats + hot-air balloons drift back and forth
  for (const b of LAYOUT.boats)
    movers.push({ e: ent('models/boat.glb'), a: V(b.a[0], LAYOUT.water, b.a[1]), b: V(b.b[0], LAYOUT.water, b.b[1]), t: Math.random() * 30, T: 22 + Math.random() * 14, bob: Math.random() * 6, yaw: 0, balloon: false })
  LAYOUT.balloons.forEach((b, i) =>
    movers.push({ e: ent(`models/balloon_${i % 3}.glb`), a: V(b.a[0], b.y, b.a[1]), b: V(b.b[0], b.y, b.b[1]), t: Math.random() * 40, T: 34 + Math.random() * 20, bob: Math.random() * 6, yaw: 0, balloon: true })
  )
  // the volcano smokes
  for (let k = 0; k < 10; k++) smoke.push(ent('models/smoke.glb'))
  engine.addSystem(lifeStep)
}

function lifeStep(dt: number) {
  for (const m of movers) {
    m.t += dt
    const ph = (m.t % (2 * m.T)) / m.T            // 0..2: there and back
    const u = ph < 1 ? ph : 2 - ph
    const k = (1 - Math.cos(Math.PI * u)) / 2
    const pos = Vector3.lerp(m.a, m.b, k)
    const dir = ph < 1 ? Vector3.subtract(m.b, m.a) : Vector3.subtract(m.a, m.b)
    const want = (Math.atan2(dir.x, dir.z) * 180) / Math.PI
    const d = ((((want - m.yaw + 180) % 360) + 360) % 360) - 180
    if (!m.balloon) m.yaw += Math.max(-40 * dt, Math.min(40 * dt, d))
    const tr = Transform.getMutable(m.e)
    if (m.balloon) {
      tr.position = V(pos.x, pos.y + Math.sin((m.t + m.bob) * 0.5) * 1.2, pos.z)
      tr.rotation = Quaternion.fromEulerDegrees(0, m.t * 4, 0)
    } else {
      tr.position = V(pos.x, pos.y + Math.sin((m.t + m.bob) * 2) * 0.03, pos.z)
      tr.rotation = Quaternion.fromEulerDegrees(Math.sin(m.t * 1.7 + m.bob) * 3, m.yaw, Math.sin(m.t * 1.3 + m.bob) * 4)
    }
  }
  smokeT -= dt
  if (smokeT <= 0) {
    smokeT = 0.45
    const e = smoke[smokeI]
    smokeI = (smokeI + 1) % smoke.length
    const [cx, cz] = LAYOUT.crater
    const y = LAYOUT.craterY + 1
    const s = 0.8 + Math.random() * 1.0
    const tr = Transform.getMutable(e)
    tr.scale = V(s, s, s)
    tr.rotation = Quaternion.fromEulerDegrees(Math.random() * 90, Math.random() * 90, 0)
    const x0 = cx + (Math.random() - 0.5) * 2
    const z0 = cz + (Math.random() - 0.5) * 2
    Tween.createOrReplace(e, {
      mode: Tween.Mode.Move({ start: V(x0, y, z0), end: V(x0 + 2 + Math.random() * 2, y + 9 + Math.random() * 4, z0 + 1) }),
      duration: 4200,
      easingFunction: EasingFunction.EF_EASEOUTQUAD
    })
  }
}

export function setPadJet(tier: number) {
  if (tier === padTier) return
  padTier = tier
  GltfContainer.createOrReplace(padJet, { src: `models/jet_${tier}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
}
