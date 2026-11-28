import { engine, Entity, Transform, AudioSource } from '@dcl/sdk/ecs'

export type Sfx = 'g_mine' | 'g_coin' | 'g_offer' | 'g_rise' | 'g_tierup' | 'g_heart' | 'g_gaze' | 'g_grab' | 'g_devour' | 'g_full' | 'g_portal'
const VOL: Record<Sfx, number> = {
  g_mine: 0.55, g_coin: 0.35, g_offer: 0.9, g_rise: 1, g_tierup: 1, g_heart: 0.95, g_gaze: 0.9, g_grab: 1, g_devour: 1, g_full: 0.7, g_portal: 0.8
}
const GAP: Partial<Record<Sfx, number>> = { g_mine: 0.09, g_coin: 0.06 }
const chans = new Map<Sfx, Entity>()
const last = new Map<Sfx, number>()
let clock = 0
let music: Entity

export function setupSfx() {
  for (const k of Object.keys(VOL) as Sfx[]) {
    const e = engine.addEntity()
    Transform.create(e)
    AudioSource.create(e, { audioClipUrl: `sounds/${k}.wav`, playing: false, volume: VOL[k], global: true })
    chans.set(k, e)
  }
  music = engine.addEntity()
  Transform.create(music)
  AudioSource.create(music, { audioClipUrl: 'sounds/g_music.mp3', playing: true, loop: true, volume: 0.5, global: true })
  engine.addSystem((dt) => {
    clock += dt
  })
}

export function play(k: Sfx, pitch = 1) {
  if (clock - (last.get(k) ?? -9) < (GAP[k] ?? 0)) return
  last.set(k, clock)
  const e = chans.get(k)
  if (!e) return
  AudioSource.getMutable(e).pitch = pitch
  AudioSource.playSound(e, `sounds/${k}.wav`, true)
}

export function musicLevel(v: number) {
  if (music) AudioSource.getMutable(music).volume = v
}
