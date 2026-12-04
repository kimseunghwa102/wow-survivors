// The static archipelago (sea, voxel islands, clouds, hangar), geometry queries, and small entity helpers.
import {
  engine, Entity, Transform, GltfContainer, TextShape, Billboard, BillboardMode, Font, TextAlignMode, MeshCollider, InputAction,
  pointerEventsSystem, ColliderLayer, SkyboxTime, Tween, AvatarModifierArea, AvatarModifierType
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color3, Color4 } from '@dcl/sdk/math'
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
/** inside the estate with `m` metres to spare in every direction */
export function safe(x: number, z: number, m: number) {
  if (!owned(x, z)) return false
  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4
    if (!owned(x + Math.cos(a) * m, z + Math.sin(a) * m)) return false
  }
  return true
}
const G = LAYOUT.grid
/** height of the land (or the sea) under (x, z) */
export function groundY(x: number, z: number) {
  const i = Math.floor((x - G.x0) / LAYOUT.vox)
  const j = Math.floor((z - G.z0) / LAYOUT.vox)
  if (i < 0 || j < 0 || i >= G.nx || j >= G.nz) return LAYOUT.water
  const h = G.h.charCodeAt(j * G.nx + i) - 48
  return Math.max(LAYOUT.water, h)
}
export const CEIL = LAYOUT.ceil
export const HANGAR = V(LAYOUT.hangar[0], LAYOUT.runwayY, LAYOUT.hangar[1])
/** where the jet waits (on the runway in front of the hangar) and where it takes off towards (+z) */
export const PAD = V(LAYOUT.hangar[0], LAYOUT.runwayY + 0.6, LAYOUT.hangar[1] + 5.5)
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
  const sea = ent(undefined, V(0, 0, 0))
  GltfContainer.create(sea, { src: 'models/sea.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: 0 })
  const isl = ent(undefined, V(0, 0, 0))
  GltfContainer.create(isl, { src: 'models/islands.glb', visibleMeshesCollisionMask: PHYS, invisibleMeshesCollisionMask: PHYS })
  ent('models/clouds.glb', V(0, 0, 0))

  // the jet on the pad: click it (or the FLY button) to take off
  padJet = ent(undefined, PAD, yawQ(0), V(1.6, 1.6, 1.6))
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

export function setPadJet(tier: number) {
  if (tier === padTier) return
  padTier = tier
  GltfContainer.createOrReplace(padJet, { src: `models/jet_${tier}.glb`, visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 0 })
}
