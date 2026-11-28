import ReactEcs, { ReactEcsRenderer, UiEntity, Label, Button } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, weapon, bagDef, hunting, buy } from './game'
import { BABEL, BAGS, TOWERS, TOOLS, RANKS, COMBO, comboMult, fmt, mineRate } from './defs'
import { goCastle } from './world'

const C = (hex: string, a = 1) => Color4.fromHexString(hex + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0'))
const GOLD = C('#FFD86A')
const WHITE = C('#FFFFFF')
const DIM = C('#B8B0C8')
const RED = C('#FF5A4A')
const nine = (src: string, k = 0.25) => ({ texture: { src }, textureMode: 'nine-slices' as const, textureSlices: { top: k, bottom: k, left: k, right: k } })
const FRAME = nine('images/ui_panel.png')
const MODAL = nine('images/ui_modal.png')
const BTN = (c: Color4) => ({ ...nine('images/ui_btn.png', 0.3), color: c })
const IMG = (src: string) => ({ texture: { src }, textureMode: 'stretch' as const })

function Bar(props: { frac: number; color: string; h: number; mt?: number }) {
  const f = Math.max(0, Math.min(1, props.frac))
  return (
    <UiEntity uiTransform={{ width: '100%', height: props.h, margin: { top: props.mt ?? 0 }, padding: 1 }} uiBackground={IMG('images/ui_track.png')}>
      <UiEntity uiTransform={{ width: `${f * 100}%`, height: '100%' }} uiBackground={{ color: C(props.color) }} />
    </UiEntity>
  )
}
function Row(props: { k: string; v: string; c?: Color4 }) {
  return (
    <UiEntity uiTransform={{ width: '100%', height: 18, flexDirection: 'row', justifyContent: 'space-between' }}>
      <Label value={props.k} fontSize={12} color={DIM} textAlign="middle-left" uiTransform={{ height: 18 }} />
      <Label value={props.v} fontSize={12} color={props.c ?? WHITE} textAlign="middle-right" uiTransform={{ height: 18 }} />
    </UiEntity>
  )
}

/** left: you — tool, bag, gold, the god's patience, the tower */
function Hud() {
  const w = weapon()
  const b = bagDef()
  const next = BAGS[G.kit.bag + 1]
  const tw = G.tower
  const hunt = hunting()
  const safe = G.inSanctuary
  const left = Math.max(0, BABEL.idleSec - G.idle)
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 400, left: 64 }, width: 270, flexDirection: 'column' }}>
      <UiEntity uiTransform={{ width: '100%', flexDirection: 'column', padding: { left: 14, right: 14, top: 10, bottom: 12 } }} uiBackground={FRAME}>
        <Label value="<b>LAND OF THE GODS</b>" fontSize={17} color={GOLD} uiTransform={{ height: 22 }} textAlign="middle-left" />
        <Label value={G.status} fontSize={10} color={G.online ? C('#9FE8B0') : DIM} uiTransform={{ height: 14 }} textAlign="middle-left" />
        <Row k="WEAPON" v={`<b>${w.name}</b>`} c={C(w.color)} />
        <Row k="MACHINE" v={`<b>${TOOLS[G.kit.tool ?? 0].name}</b>  ×${TOOLS[G.kit.tool ?? 0].mult}  ·  ${(G.kit.rate || mineRate(G.kit.armory)).toFixed(1)} BTC/s`} c={C('#FFB84A')} />
        <Row k="NIGHTSWARM LEVEL" v={`<b>${G.kit.level.toLocaleString()}</b>`} />
        <Row k="BAG" v={`<b>${b.name}</b>`} c={C(b.color)} />
        <Bar frac={G.bag / G.kit.cap} color={G.bag >= G.kit.cap ? '#FF8A4A' : '#FFC23A'} h={14} mt={2} />
        <Label value={`BTC ${fmt(G.bag)} / ${fmt(G.kit.cap)}${G.bag >= G.kit.cap ? '  ·  FULL — go to the tower' : ''}`} fontSize={11} color={WHITE} uiTransform={{ height: 16 }} textAlign="middle-left" />
        {next ? <Label value={`next bag: ${next.name} at Lv ${next.lv.toLocaleString()} (level up in Nightswarm)`} fontSize={9} color={DIM} uiTransform={{ height: 13 }} textAlign="middle-left" /> : null}
        <Row k="MASON RANK" v={`<b>${RANKS[G.kit.rank].name}</b>${G.kit.rankBonus > 0 ? `  +${Math.round(G.kit.rankBonus * 100)}%` : ''}`} c={C('#FFD86A')} />
        {RANKS[G.kit.rank + 1] ? (
          <Bar frac={(G.me.total - RANKS[G.kit.rank].at) / (RANKS[G.kit.rank + 1].at - RANKS[G.kit.rank].at)} color="#FFD86A" h={5} mt={1} />
        ) : null}
        {RANKS[G.kit.rank + 1] ? (
          <Label value={`next: ${RANKS[G.kit.rank + 1].name} at ${fmt(RANKS[G.kit.rank + 1].at)} BTC offered (+${Math.round(RANKS[G.kit.rank + 1].bonus * 100)}%)`} fontSize={9} color={DIM} uiTransform={{ height: 13 }} textAlign="middle-left" />
        ) : null}
        <Row k="YOUR OFFERINGS" v={`BTC ${fmt(G.me.total)}  ·  ${G.me.trips} trips`} />
        <UiEntity uiTransform={{ width: '100%', height: 1, margin: { top: 6, bottom: 6 } }} uiBackground={{ color: C('#FFFFFF', 0.15) }} />
        <Row k="THE GOD'S PATIENCE" v={safe ? 'SAFE (arrival)' : G.mining ? 'mining…' : G.hauling ? 'hauling…' : `${left.toFixed(0)}s`} c={safe ? C('#9FE8B0') : hunt > 0 ? RED : WHITE} />
        <Bar frac={1 - G.idle / BABEL.idleSec} color={hunt > 0 ? '#FF3A2A' : G.idle > 10 ? '#FFB040' : '#7FE89A'} h={10} mt={2} />
      </UiEntity>
      <UiEntity uiTransform={{ width: '100%', flexDirection: 'column', margin: { top: 6 } }}>
        {G.feed.map((f, i) => (
          <Label key={`f${i}`} value={f.text} fontSize={11} color={C(f.color, Math.min(1, f.t))} uiTransform={{ height: 15 }} textAlign="middle-left" />
        ))}
      </UiEntity>
    </UiEntity>
  )
}

/** top centre: the tower, big — how much is left, what you put in */
function TowerGauge() {
  const tw = G.tower
  const col = TOWERS[tw.tier].color
  if (G.judgment > 0) {
    const m = Math.floor(G.judgment / 60)
    const sec = String(G.judgment % 60).padStart(2, '0')
    return (
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 8 }, width: '100%', justifyContent: 'center' }}>
        <UiEntity uiTransform={{ width: 640, flexDirection: 'column', alignItems: 'center', padding: { left: 18, right: 18, top: 10, bottom: 10 } }} uiBackground={FRAME}>
          <Label value="<b>⚡ THE JUDGMENT OF BABEL ⚡</b>" fontSize={24} color={C('#FF6A4A')} uiTransform={{ height: 30 }} />
          <Label value={`the god struck the tower down · every builder of era ${G.era} was paid · open treasure chests in the valley (${G.chestsLeft} left for you)`} fontSize={12} color={WHITE} uiTransform={{ height: 18 }} />
          <Label value={`ERA ${G.era + 1} begins in ${m}:${sec}`} fontSize={16} color={GOLD} uiTransform={{ height: 22 }} />
        </UiEntity>
      </UiEntity>
    )
  }
  const tierSize = tw.tierEnd - tw.tierStart
  const myPct = tierSize > 0 ? (G.mine.tier / Math.max(1, tw.total - tw.tierStart)) * 100 : 0
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 8 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ width: 660, flexDirection: 'column', alignItems: 'center', padding: { left: 18, right: 18, top: 8, bottom: 10 } }} uiBackground={FRAME}>
        <UiEntity uiTransform={{ width: '100%', height: 26, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
          <Label value={`ERA ${G.era}`} fontSize={13} color={DIM} uiTransform={{ width: 90, height: 24 }} textAlign="middle-left" />
          <Label value={`<b>${tw.name.toUpperCase()}</b>`} fontSize={20} color={C(col)} uiTransform={{ height: 26 }} />
          <Label value={`stage ${tw.tier + 1} / 11`} fontSize={13} color={DIM} uiTransform={{ width: 90, height: 24 }} textAlign="middle-right" />
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', height: 22, margin: { top: 4 }, padding: 2 }} uiBackground={IMG('images/ui_track.png')}>
          <UiEntity uiTransform={{ width: `${Math.max(0, Math.min(1, tw.tierProgress)) * 100}%`, height: '100%' }} uiBackground={{ color: C(col) }} />
          <UiEntity uiTransform={{ positionType: 'absolute', position: { left: 0, top: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }}>
            <Label value={`<b>BTC ${fmt(tw.total - tw.tierStart)} / ${fmt(tierSize)}</b>   ·   ${(tw.tierProgress * 100).toFixed(1)}%`} fontSize={13} color={WHITE} uiTransform={{ height: 20 }} />
          </UiEntity>
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', height: 8, margin: { top: 3 }, flexDirection: 'row' }}>
          {Array.from({ length: 10 }, (_, i) => {
            const fl = tw.floor - tw.tier * 10
            const f = i < fl ? 1 : i === fl ? tw.floorProgress : 0
            return (
              <UiEntity key={`fl${i}`} uiTransform={{ width: '9.4%', height: 8, margin: { right: '0.6%' }, padding: 1 }} uiBackground={{ color: C('#000000', 0.5) }}>
                <UiEntity uiTransform={{ width: `${f * 100}%`, height: '100%' }} uiBackground={{ color: C(i < fl ? col : '#FFFFFF', i < fl ? 1 : 0.75) }} />
              </UiEntity>
            )
          })}
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', height: 18, margin: { top: 4 }, flexDirection: 'row', justifyContent: 'space-between' }}>
          <Label value={`next floor: <b>${fmt(tw.toFloor)} BTC</b>`} fontSize={12} color={GOLD} uiTransform={{ height: 18 }} textAlign="middle-left" />
          <Label value={`you this stage: <b>${fmt(G.mine.tier)}</b> (${myPct.toFixed(0)}%) · stage bonus 10%`} fontSize={12} color={WHITE} uiTransform={{ height: 18 }} />
          <Label value={G.etaMin > 0 ? `~${G.etaMin.toLocaleString()} min at this pace` : `${G.builders} builders`} fontSize={12} color={DIM} uiTransform={{ height: 18 }} textAlign="middle-right" />
        </UiEntity>
        <Bar frac={tw.pct} color="#FFF3C4" h={4} mt={4} />
        <Label value={`to the TOWER OF GOD: ${(tw.pct * 100).toFixed(2)}% — when it reaches heaven the god strikes it down and its builders share the reward`} fontSize={10} color={DIM} uiTransform={{ height: 14 }} />
      </UiEntity>
    </UiEntity>
  )
}

/** bottom centre: the gold-rush combo */
function Combo() {
  if (G.combo < 2 || G.phase !== 'play') return null
  const m = comboMult(G.combo)
  const into = G.combo % COMBO.step
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 170 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ width: 260, flexDirection: 'column', alignItems: 'center' }}>
        <Label value={`<b>GOLD RUSH ×${m.toFixed(2)}</b>`} fontSize={m >= COMBO.max ? 26 : 22} color={C(m >= COMBO.max ? '#FF9A3A' : '#FFD86A')} uiTransform={{ height: 30 }} />
        <Label value={`${G.combo} hits${m >= COMBO.max ? '  ·  MAX' : ''}`} fontSize={12} color={WHITE} uiTransform={{ height: 16 }} />
        <Bar frac={m >= COMBO.max ? 1 : into / COMBO.step} color="#FFB020" h={6} mt={2} />
        <Bar frac={Math.max(0, G.comboT / COMBO.window)} color="#FFFFFF" h={3} mt={2} />
      </UiEntity>
    </UiEntity>
  )
}

/** top right, like in WOW Nightswarm: your gold */
function GoldHud() {
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 22, right: 14 }, width: 250, height: 92, flexDirection: 'row', alignItems: 'center', padding: { left: 12, right: 12 } }} uiBackground={IMG('images/gold_panel.png')}>
      <UiEntity uiTransform={{ width: 56, height: 56, flexShrink: 0 }} uiBackground={IMG('images/coin.png')} />
      <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
        <Label value="<b>GOLD</b>" fontSize={11} color={C('#E8C670')} uiTransform={{ height: 14 }} textAlign="middle-left" />
        <Label value={G.online ? `<b>${Math.floor(G.bank).toLocaleString()}</b>` : '<b>···</b>'} fontSize={27} color={GOLD} uiTransform={{ height: 34 }} textAlign="middle-left" />
        <Label value={G.online ? (G.guest ? '● guest — not saved' : '● shared with WOW Nightswarm') : '● loading your gold…'} fontSize={10} color={G.online && !G.guest ? C('#3DFF8E') : C('#FFB347')} uiTransform={{ height: 14 }} textAlign="middle-left" />
      </UiEntity>
    </UiEntity>
  )
}

/** bottom centre, when you stand at a vein: how to mine */
function MineHint() {
  if (!G.nearVein || G.mining || G.phase !== 'play' || G.rulesOpen || G.shopOpen || G.bag >= G.kit.cap) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 110 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', padding: { left: 16, right: 16, top: 8, bottom: 8 } }} uiBackground={{ color: C('#000000', 0.55) }}>
        <Label value="HOLD" fontSize={18} color={WHITE} uiTransform={{ height: 30 }} />
        <UiEntity uiTransform={{ width: 150, height: 48, margin: { left: 10, right: 10 } }} uiBackground={IMG('images/key_space.png')} />
        <Label value="or" fontSize={14} color={DIM} uiTransform={{ height: 30 }} />
        <UiEntity uiTransform={{ width: 36, height: 48, margin: { left: 10, right: 10 } }} uiBackground={IMG('images/key_mouse.png')} />
        <Label value="<b>TO MINE</b>" fontSize={18} color={GOLD} uiTransform={{ height: 30 }} />
      </UiEntity>
    </UiEntity>
  )
}

/** THE MINER'S SHOP */
function Shop() {
  if (!G.shopOpen) return null
  const own = G.kit.tool ?? 0
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }}>
      <UiEntity uiTransform={{ width: 760, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 18, bottom: 18 } }} uiBackground={MODAL}>
        <Label value="<b>⛏ THE MINER'S SHOP ⛏</b>" fontSize={26} color={GOLD} uiTransform={{ height: 32 }} />
        <Label value={`machines are paid with your WOW Nightswarm gold and kept forever · your gold: ${Math.floor(G.bank).toLocaleString()}`} fontSize={12} color={DIM} uiTransform={{ height: 18 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', margin: { top: 12 } }}>
          {TOOLS.slice(1).map((t, j) => {
            const i = j + 1
            const owned = own >= i
            const can = !owned && G.bank >= t.cost
            return (
              <UiEntity key={`tool${i}`} uiTransform={{ width: 170, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
                <UiEntity uiTransform={{ width: 120, height: 120 }} uiBackground={IMG(t.icon!)} />
                <Label value={`<b>${t.name}</b>`} fontSize={16} color={WHITE} uiTransform={{ height: 22 }} />
                <Label value={`<b>×${t.mult}</b> mining`} fontSize={14} color={C('#FFB84A')} uiTransform={{ height: 20 }} />
                <Label value={t.desc} fontSize={10} color={DIM} textWrap="wrap" uiTransform={{ width: 150, height: 30 }} />
                <Button
                  value={owned ? (own === i ? 'EQUIPPED' : 'OWNED') : `${t.cost.toLocaleString()} gold`}
                  fontSize={13}
                  color={WHITE}
                  uiTransform={{ width: 150, height: 34, margin: { top: 6 } }}
                  uiBackground={BTN(C(owned ? '#2E7A4A' : can ? '#B88A20' : '#5A4A6A'))}
                  onMouseDown={() => (owned ? undefined : buy(i))}
                />
              </UiEntity>
            )
          })}
        </UiEntity>
        <Label value={G.shopMsg || 'mining speed = your weapon × your machine · combo, nuggets and mason rank come on top'} fontSize={12} color={G.shopMsg.startsWith('✓') ? C('#3DFF8E') : WHITE} uiTransform={{ height: 20, margin: { top: 10 } }} />
        <Button value="CLOSE  (E)" fontSize={14} color={WHITE} uiTransform={{ width: 160, height: 36, margin: { top: 8 } }} uiBackground={BTN(C('#5A4A6A'))} onMouseDown={() => (G.shopOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

/** right: the builders of Babel */
function Builders() {
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 122, right: 14 }, width: 250, flexDirection: 'column', padding: { left: 12, right: 12, top: 9, bottom: 10 } }} uiBackground={FRAME}>
      <Label value={`<b>BUILDERS · ERA ${G.era}</b>`} fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
      {G.top.length ? (
        G.top.slice(0, 10).map((t, i) => (
          <UiEntity key={`t${i}`} uiTransform={{ width: '100%', height: 15, flexDirection: 'row', justifyContent: 'space-between' }}>
            <Label value={`${i + 1}. ${t.n.slice(0, 16)}`} fontSize={11} color={i === 0 ? GOLD : WHITE} textAlign="middle-left" uiTransform={{ height: 15 }} />
            <Label value={`BTC ${fmt(t.b)}`} fontSize={11} color={DIM} textAlign="middle-right" uiTransform={{ height: 15 }} />
          </UiEntity>
        ))
      ) : (
        <Label value="no stone laid yet — be the first" fontSize={11} color={DIM} uiTransform={{ height: 16 }} />
      )}
    </UiEntity>
  )
}

function Center() {
  const hunt = hunting()
  const hint = G.phase !== 'play'
    ? ''
    : G.onRing && G.bag >= 1
      ? 'OFFERING…'
      : G.bag >= G.kit.cap
        ? 'BAG FULL — walk onto the golden ring around the TOWER OF BABEL'
        : G.nearVein
          ? ''
          : G.bag > 0
            ? 'keep mining at a BTC vein, or offer your bag at the tower'
            : 'find a glowing BTC vein at the foot of the cliffs'
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', flexDirection: 'column', alignItems: 'center' }}>
      {hunt > 0 && G.phase === 'play' ? <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%' }} uiBackground={{ color: C('#FF0000', 0.08 + hunt * 0.3) }} /> : null}
      {G.bannerT > 0 ? (
        <UiEntity uiTransform={{ margin: { top: 150 }, padding: { left: 22, right: 22, top: 8, bottom: 8 } }} uiBackground={{ color: C('#000000', 0.55) }}>
          <Label value={`<b>${G.banner}</b>`} fontSize={20} color={GOLD} />
        </UiEntity>
      ) : null}
      {hunt > 0 && G.phase === 'play' ? (
        <UiEntity uiTransform={{ positionType: 'absolute', position: { top: '34%' }, flexDirection: 'column', alignItems: 'center' }}>
          <Label value="<b>THE GOD SEES YOU IDLE</b>" fontSize={30} color={RED} />
          <Label value={`<b>MINE NOW — ${Math.max(0, BABEL.idleSec - G.idle).toFixed(1)}s</b>`} fontSize={24} color={WHITE} />
        </UiEntity>
      ) : null}
      {hint ? (
        <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 120 }, padding: { left: 16, right: 16, top: 6, bottom: 6 } }} uiBackground={{ color: C('#000000', 0.45) }}>
          <Label value={hint} fontSize={15} color={WHITE} />
        </UiEntity>
      ) : null}
    </UiEntity>
  )
}

function Devoured() {
  if (G.devourFlash <= 0 && G.phase !== 'banished') return null
  const a = G.phase === 'banished' ? 0.75 : Math.min(1, G.devourFlash)
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', flexDirection: 'column', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#3A0000', a * 0.85) }}>
      <Label value="<b>DEVOURED BY THE GOD</b>" fontSize={44} color={C('#FF3A2A', Math.max(0.6, a))} />
      <Label value="you stopped mining — your bag is gone" fontSize={18} color={WHITE} />
      {G.phase === 'banished' ? (
        <UiEntity uiTransform={{ flexDirection: 'column', alignItems: 'center', margin: { top: 18 } }}>
          <Label value="The god casts you back to WOW NIGHTSWARM. Level up there for a bigger bag, then return." fontSize={14} color={DIM} />
          <Button value="RETURN TO WOW NIGHTSWARM" fontSize={16} color={WHITE} uiTransform={{ width: 320, height: 46, margin: { top: 12 } }} uiBackground={BTN(C('#B0302A'))} onMouseDown={() => goCastle()} />
        </UiEntity>
      ) : null}
    </UiEntity>
  )
}

function Rules() {
  if (!G.rulesOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }}>
      <UiEntity uiTransform={{ width: 560, flexDirection: 'column', alignItems: 'center', padding: { left: 30, right: 30, top: 24, bottom: 22 } }} uiBackground={MODAL}>
        <Label value="<b>WOW — LAND OF THE GODS</b>" fontSize={26} color={GOLD} uiTransform={{ height: 32 }} />
        <Label value="a savage mountain of bitcoin, under the eyes of a god" fontSize={13} color={DIM} uiTransform={{ height: 20 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'column', margin: { top: 12 } }}>
          {[
            ['⛏', 'Hold SPACE (or LEFT CLICK) at a glowing BTC vein to mine. Your WOW NIGHTSWARM weapon is your pickaxe — buy machines (×1.5 to ×8) at THE MINER\'S SHOP by the arrival.'],
            ['🎒', `Your bag follows your Nightswarm level: from the Tattered Sack (Lv 1) to the Bag of the Gods (Lv 11,111). You cannot level up here.`],
            ['🗼', 'Carry it to the TOWER OF BABEL and step on the golden ring. The tower rises, and the same BTC is paid into your Nightswarm gold bank.'],
            ['👁', 'Stop mining for 30 seconds and the god takes you: your bag is lost and you are thrown back to Nightswarm. (Hauling a half-full bag to the tower is honest work — it does not count.)'],
            ['✦', 'Eleven stages, from the Crumbling Tower to the Tower of God. Every finished stage pays its builders a bonus. Mine without pausing for GOLD RUSH (up to ×3) — and watch for golden nuggets (×10).'],
            ['⚡', 'When the Tower of God reaches heaven, the god strikes it down: THE JUDGMENT OF BABEL. Its builders are paid, treasure rains on the valley, and a bigger era begins.']
          ].map(([i, t], k) => (
            <UiEntity key={`r${k}`} uiTransform={{ width: '100%', flexDirection: 'row', margin: { bottom: 6 } }}>
              <Label value={i} fontSize={16} color={GOLD} uiTransform={{ width: 30, height: 42 }} />
              <Label value={t} fontSize={13} color={WHITE} textWrap="wrap" textAlign="middle-left" uiTransform={{ width: 460, height: 42 }} />
            </UiEntity>
          ))}
        </UiEntity>
        <Button value="LET'S MINE  (E)" fontSize={17} color={WHITE} uiTransform={{ width: 240, height: 46, margin: { top: 10 } }} uiBackground={BTN(C('#B88A20'))} onMouseDown={() => (G.rulesOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

const Ui = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%', positionType: 'absolute' }}>
    <Center />
    <TowerGauge />
    <GoldHud />
    <MineHint />
    <Combo />
    <Hud />
    <Builders />
    <Devoured />
    <Shop />
    <Rules />
  </UiEntity>
)

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(Ui)
}
