import { engine, Entity, Transform, AudioSource } from '@dcl/sdk/ecs'

export type Sfx = 's_gun' | 's_missile' | 's_boom' | 's_hit' | 's_lock' | 's_locked' | 's_coin' | 's_level' | 's_wave' | 's_alarm' | 's_down'
const VOL: Record<Sfx, number> = { s_gun: 0.35, s_missile: 0.8, s_boom: 0.9, s_hit: 0.7, s_lock: 0.3, s_locked: 0.6, s_coin: 0.5, s_level: 0.9, s_wave: 0.8, s_alarm: 0.5, s_down: 1 }
const GAP: Partial<Record<Sfx, number>> = { s_gun: 0.07, s_hit: 0.12, s_lock: 0.18, s_boom: 0.08, s_alarm: 0.7 }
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
  AudioSource.create(music, { audioClipUrl: 'sounds/s_music.mp3', playing: true, loop: true, volume: 0.35, global: true })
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
