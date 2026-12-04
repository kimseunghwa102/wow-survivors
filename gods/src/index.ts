// WOW SKY ACES (estate -29,130): a pixel-art archipelago dogfight. Fly, shoot down AI fighters wave after wave,
// upgrade the plane with gold shared with WOW Nightswarm.
import { setupSfx } from './sfx'
import { buildWorld, padJet } from './world'
import { setupGame, bindPadJet, G, takeOff } from './game'
import { setupUi } from './ui'

export function main() {
  setupSfx()
  buildWorld()
  bindPadJet(padJet)
  setupGame()
  setupUi()
}
// test hook (headless flight simulation in CI)
;(globalThis as any).__sky = { G, takeOff, P: () => (globalThis as any).__skyP }
