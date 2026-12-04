// WOW BUILDING BREAKER (estate -29,130): buildings fall from the sky onto the arena — jump, slash them apart floor by
// floor, guard to push them back up. Gold is shared with WOW Nightswarm.
import { setupSfx } from './sfx'
import { buildWorld } from './world'
import { setupGame, G, startGame, slash, setGuard } from './game'
import { setupUi } from './ui'

export function main() {
  setupSfx()
  buildWorld()
  setupGame()
  setupUi()
}
// test hook (headless simulation)
;(globalThis as any).__bb = { G, startGame, slash, setGuard }
