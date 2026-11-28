// WOW — LAND OF THE GODS (estate -29,130): mine bitcoin under the eyes of a colossal god, raise the Tower of Babel.
// Shares the WOW Nightswarm save server: your Armory weapon is your pickaxe, your level decides your bag,
// every offering is paid into your Nightswarm gold bank.
import { setupSfx } from './sfx'
import { buildWorld } from './world'
import { setupGame } from './game'
import { setupUi } from './ui'

export function main() {
  setupSfx()
  buildWorld()
  setupGame()
  setupUi()
}
