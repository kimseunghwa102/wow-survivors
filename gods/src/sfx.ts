import { engine, Entity, Transform, AudioSource } from '@dcl/sdk/ecs'

export type Sfx = 's_slash' | 's_crack' | 's_break' | 's_guard' | 's_land' | 's_heart' | 's_clear' | 's_coin' | 's_level' | 's_wave' | 's_alarm' | 's_down'
const VOL: Record<Sfx, number> = { s_slash: 0.55, s_crack: 0.75, s_break: 1, s_guard: 0.8, s_land: 1, s_heart: 0.8, s_clear: 0.9, s_coin: 0.5, s_level: 0.9, s_wave: 0.8, s_alarm: 0.5, s_down: 1 }
const GAP: Partial<Record<Sfx, number>> = { s_slash: 0.06, s_crack: 0.06, s_break: 0.1, s_alarm: 0.7 }
const chans = new Map<Sfx, Entity>()
const last = new Map<Sfx, number>()
let clock = 0

export function setupSfx() {
  for (const k of Object.keys(VOL) as Sfx[]) {
    const e = engine.addEntity()
    Transform.create(e)
    AudioSource.create(e, { audioClipUrl: `sounds/${k}.wav`, playing: false, volume: VOL[k], global: true })
    chans.set(k, e)
  }
  const music = engine.addEntity()
  Transform.create(music)
  AudioSource.create(music, { audioClipUrl: 'sounds/s_music.mp3', playing: true, loop: true, volume: 0.28, global: true })
  const amb = engine.addEntity()
  Transform.create(amb)
  AudioSource.create(amb, { audioClipUrl: 'sounds/s_amb.mp3', playing: true, loop: true, volume: 0.35, global: true })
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
