// Minimal, picture-first UI (works with touch): a tower gauge on top, your gold top-right,
// your sack + one hint at the bottom. Everything else is in the world (the golden arrow shows where to go).
import ReactEcs, { ReactEcsRenderer, UiEntity, Label, Button } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, buy } from './game'
import { TOWERS, TOOLS, fmt } from './defs'

const C = (hex: string, a = 1) => Color4.fromHexString(hex + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0'))
const GOLD = C('#FFD86A')
const WHITE = C('#FFFFFF')
const DIM = C('#C8C0D8')
const nine = (src: string, k = 0.25) => ({ texture: { src }, textureMode: 'nine-slices' as const, textureSlices: { top: k, bottom: k, left: k, right: k } })
const FRAME = nine('images/ui_panel.png')
const MODAL = nine('images/ui_modal.png')
const BTN = (c: Color4) => ({ ...nine('images/ui_btn.png', 0.3), color: c })
const IMG = (src: string) => ({ texture: { src }, textureMode: 'stretch' as const })

function Bar(props: { frac: number; color: string; h: number; mt?: number }) {
  const f = Math.max(0, Math.min(1, props.frac))
  return (
    <UiEntity uiTransform={{ width: '100%', height: props.h, margin: { top: props.mt ?? 0 }, padding: 2 }} uiBackground={IMG('images/ui_track.png')}>
      <UiEntity uiTransform={{ width: `${f * 100}%`, height: '100%' }} uiBackground={{ color: C(props.color) }} />
    </UiEntity>
  )
}

/** top centre: the tower everyone is building */
function TowerGauge() {
  const tw = G.tower
  const col = TOWERS[tw.tier].color
  if (G.judgment > 0) {
    const m = Math.floor(G.judgment / 60)
    const sec = String(Math.floor(G.judgment % 60)).padStart(2, '0')
    return (
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 8 }, width: '100%', justifyContent: 'center' }}>
        <UiEntity uiTransform={{ width: 560, flexDirection: 'column', alignItems: 'center', padding: { left: 18, right: 18, top: 10, bottom: 10 } }} uiBackground={FRAME}>
          <Label value="<b>THE GOD STRUCK THE TOWER DOWN</b>" fontSize={22} color={C('#FF6A4A')} uiTransform={{ height: 28 }} />
          <Label value={`run into the golden chests! (${G.chestsLeft} left)`} fontSize={16} color={WHITE} uiTransform={{ height: 22 }} />
          <Label value={`a new tower begins in ${m}:${sec}`} fontSize={15} color={GOLD} uiTransform={{ height: 20 }} />
        </UiEntity>
      </UiEntity>
    )
  }
  const tierSize = Math.max(1, tw.tierEnd - tw.tierStart)
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 8 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ width: 520, flexDirection: 'column', alignItems: 'center', padding: { left: 16, right: 16, top: 8, bottom: 10 } }} uiBackground={FRAME}>
        <Label value={`<b>${tw.name.toUpperCase()}</b>   ·   floor ${tw.floor}`} fontSize={18} color={C(col)} uiTransform={{ height: 24 }} />
        <UiEntity uiTransform={{ width: '100%', height: 22, margin: { top: 4 }, padding: 2 }} uiBackground={IMG('images/ui_track.png')}>
          <UiEntity uiTransform={{ width: `${Math.max(0, Math.min(1, tw.tierProgress)) * 100}%`, height: '100%' }} uiBackground={{ color: C(col) }} />
          <UiEntity uiTransform={{ positionType: 'absolute', position: { left: 0, top: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }}>
            <Label value={`<b>${fmt(Math.max(0, tw.total - tw.tierStart))} / ${fmt(tierSize)}</b>`} fontSize={14} color={WHITE} uiTransform={{ height: 20 }} />
          </UiEntity>
        </UiEntity>
        <Label value={`next floor in <b>${fmt(tw.toFloor)}</b> stones   ·   stage ${tw.tier + 1} of 11`} fontSize={14} color={GOLD} uiTransform={{ height: 20, margin: { top: 4 } }} />
        {G.hands > 0 ? (
          <UiEntity uiTransform={{ margin: { top: 4 }, padding: { left: 10, right: 10, top: 2, bottom: 2 } }} uiBackground={{ color: C('#2E7A4A', 0.9) }}>
            <Label value={`<b>MANY HANDS ×${(1 + G.hands * 0.25).toFixed(2)}</b> — ${G.hands} other builder${G.hands > 1 ? 's' : ''} at work`} fontSize={14} color={WHITE} uiTransform={{ height: 20 }} />
          </UiEntity>
        ) : (
          <Label value="build together: each builder at work makes your stones count +25%" fontSize={12} color={DIM} uiTransform={{ height: 16, margin: { top: 2 } }} />
        )}
      </UiEntity>
    </UiEntity>
  )
}

/** top right: your gold (shared with WOW Nightswarm) + who is building */
function Right() {
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 22, right: 14 }, width: 250, flexDirection: 'column' }}>
      <UiEntity uiTransform={{ width: 250, height: 92, flexDirection: 'row', alignItems: 'center', padding: { left: 12, right: 12 } }} uiBackground={IMG('images/gold_panel.png')}>
        <UiEntity uiTransform={{ width: 56, height: 56, flexShrink: 0 }} uiBackground={IMG('images/coin.png')} />
        <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
          <Label value="<b>GOLD</b>" fontSize={12} color={C('#E8C670')} uiTransform={{ height: 14 }} textAlign="middle-left" />
          <Label value={G.online ? `<b>${Math.floor(G.bank).toLocaleString()}</b>` : '<b>···</b>'} fontSize={27} color={GOLD} uiTransform={{ height: 34 }} textAlign="middle-left" />
          <Label value={G.guest ? 'guest — connect a wallet to save' : 'shared with WOW Nightswarm'} fontSize={10} color={DIM} uiTransform={{ height: 14 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      {G.top.length ? (
        <UiEntity uiTransform={{ width: 250, flexDirection: 'column', margin: { top: 6 }, padding: { left: 12, right: 12, top: 6, bottom: 8 } }} uiBackground={FRAME}>
          <Label value="<b>TOP BUILDERS</b>" fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
          {G.top.slice(0, 5).map((t, i) => (
            <UiEntity key={`t${i}`} uiTransform={{ width: '100%', height: 17, flexDirection: 'row', justifyContent: 'space-between' }}>
              <Label value={`${i + 1}. ${t.n.slice(0, 16)}`} fontSize={12} color={i === 0 ? GOLD : WHITE} textAlign="middle-left" uiTransform={{ height: 17 }} />
              <Label value={fmt(t.b)} fontSize={12} color={DIM} textAlign="middle-right" uiTransform={{ height: 17 }} />
            </UiEntity>
          ))}
        </UiEntity>
      ) : null}
      {G.feed.slice(0, 4).map((f, i) => (
        <Label key={`f${i}`} value={f.text} fontSize={12} color={C(f.color, Math.min(1, f.t))} uiTransform={{ height: 16 }} textAlign="middle-right" />
      ))}
    </UiEntity>
  )
}

/** bottom centre: one hint + your sack */
function Sack() {
  if (G.rulesOpen) return null
  const full = G.bag >= G.kit.cap
  const hint =
    G.judgment > 0
      ? 'run into the golden chests!'
      : G.onTop && G.bag < 1 && G.tower.floor > 3
        ? 'step into the glowing ring to go down'
        : full
          ? 'climb the tower ramp and walk onto the top to BUILD'
          : G.mining
            ? ''
            : G.nearVein
              ? 'TAP THE GOLD ROCK TO MINE'
              : G.bag >= 1
                ? 'mine more — or carry it up the tower'
                : 'follow the golden arrow to a gold rock'
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 96 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
      {hint ? (
        <UiEntity uiTransform={{ padding: { left: 18, right: 18, top: 6, bottom: 6 }, margin: { bottom: 8 } }} uiBackground={{ color: C('#000000', 0.55) }}>
          <Label value={`<b>${hint}</b>`} fontSize={20} color={full ? GOLD : WHITE} uiTransform={{ height: 28 }} />
        </UiEntity>
      ) : null}
      {G.nearVein && !G.mining && !full ? (
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', margin: { bottom: 8 } }}>
          <UiEntity uiTransform={{ width: 30, height: 40 }} uiBackground={IMG('images/key_mouse.png')} />
          <Label value="tap / click   or hold" fontSize={13} color={DIM} uiTransform={{ height: 20, margin: { left: 8, right: 8 } }} />
          <UiEntity uiTransform={{ width: 110, height: 36 }} uiBackground={IMG('images/key_space.png')} />
        </UiEntity>
      ) : null}
      <UiEntity uiTransform={{ width: 340, height: 58, flexDirection: 'row', alignItems: 'center', padding: { left: 10, right: 14 } }} uiBackground={FRAME}>
        <UiEntity uiTransform={{ width: 44, height: 44, flexShrink: 0 }} uiBackground={IMG('images/coin.png')} />
        <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
          <Label value={full ? '<b>SACK FULL</b>' : `<b>SACK  ${Math.floor(G.bag)} / ${G.kit.cap}</b>`} fontSize={15} color={full ? C('#FF9A4A') : WHITE} uiTransform={{ height: 20 }} textAlign="middle-left" />
          <Bar frac={G.bag / Math.max(1, G.kit.cap)} color={full ? '#FF9A4A' : '#FFC23A'} h={14} mt={2} />
        </UiEntity>
      </UiEntity>
    </UiEntity>
  )
}

function Banner() {
  if (G.bannerT <= 0 || G.rulesOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 150 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ padding: { left: 22, right: 22, top: 8, bottom: 8 } }} uiBackground={{ color: C('#000000', 0.6) }}>
        <Label value={`<b>${G.banner}</b>`} fontSize={20} color={GOLD} />
      </UiEntity>
    </UiEntity>
  )
}

/** THE MINER'S SHOP */
function Shop() {
  if (!G.shopOpen) return null
  const own = G.kit.tool ?? 0
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.4) }}>
      <UiEntity uiTransform={{ width: 780, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 18, bottom: 18 } }} uiBackground={MODAL}>
        <Label value="<b>MINER'S SHOP</b>" fontSize={28} color={GOLD} uiTransform={{ height: 34 }} />
        <Label value="mine faster · paid with gold · yours forever" fontSize={15} color={DIM} uiTransform={{ height: 22 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', margin: { top: 12 } }}>
          {TOOLS.slice(1).map((t, j) => {
            const i = j + 1
            const owned = own >= i
            const can = !owned && G.bank >= t.cost
            return (
              <UiEntity key={`tool${i}`} uiTransform={{ width: 176, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
                <UiEntity uiTransform={{ width: 130, height: 130 }} uiBackground={IMG(t.icon ?? 'images/coin.png')} />
                <Label value={`<b>${t.name}</b>`} fontSize={17} color={WHITE} uiTransform={{ height: 24 }} />
                <Label value={`<b>×${t.mult}</b> faster`} fontSize={16} color={C('#FFB84A')} uiTransform={{ height: 22 }} />
                <Button
                  value={owned ? 'OWNED' : t.cost.toLocaleString()}
                  fontSize={15}
                  color={WHITE}
                  uiTransform={{ width: 156, height: 48, margin: { top: 6 } }}
                  uiBackground={BTN(C(owned ? '#2E7A4A' : can ? '#B88A20' : '#5A4A6A'))}
                  onMouseDown={() => {
                    if (!owned) buy(i)
                  }}
                />
              </UiEntity>
            )
          })}
        </UiEntity>
        <Label value={G.shopMsg || `your gold: ${Math.floor(G.bank).toLocaleString()}`} fontSize={15} color={G.shopMsg.startsWith('✓') ? C('#3DFF8E') : WHITE} uiTransform={{ height: 22, margin: { top: 10 } }} />
        <Button value="CLOSE" fontSize={17} color={WHITE} uiTransform={{ width: 200, height: 50, margin: { top: 8 } }} uiBackground={BTN(C('#5A4A6A'))} onMouseDown={() => (G.shopOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

/** first visit: three pictures, one button */
function HowTo() {
  if (!G.rulesOpen) return null
  const step = (img: string, n: string, title: string, sub: string) => (
    <UiEntity uiTransform={{ width: 210, flexDirection: 'column', alignItems: 'center' }}>
      <UiEntity uiTransform={{ width: 190, height: 190 }} uiBackground={IMG(img)} />
      <Label value={`<b>${n}  ${title}</b>`} fontSize={24} color={GOLD} uiTransform={{ height: 30 }} />
      <Label value={sub} fontSize={15} color={WHITE} uiTransform={{ height: 20 }} />
    </UiEntity>
  )
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.45) }}>
      <UiEntity uiTransform={{ width: 760, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 20, bottom: 22 } }} uiBackground={MODAL}>
        <Label value="<b>BUILD THE TOWER OF BABEL</b>" fontSize={30} color={GOLD} uiTransform={{ height: 38 }} />
        <Label value="together with everyone here" fontSize={16} color={DIM} uiTransform={{ height: 22 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', margin: { top: 14 } }}>
          {step('images/howto_mine.png', '1', 'MINE', 'tap a gold rock')}
          <Label value="→" fontSize={40} color={GOLD} uiTransform={{ height: 60 }} />
          {step('images/howto_climb.png', '2', 'CLIMB', 'walk up the tower')}
          <Label value="→" fontSize={40} color={GOLD} uiTransform={{ height: 60 }} />
          {step('images/howto_build.png', '3', 'BUILD', 'it rises under your feet')}
        </UiEntity>
        <Label value="every stone pays you gold" fontSize={15} color={WHITE} uiTransform={{ height: 22, margin: { top: 12 } }} />
        <Button value="PLAY" fontSize={26} color={WHITE} uiTransform={{ width: 260, height: 64, margin: { top: 12 } }} uiBackground={BTN(C('#B88A20'))} onMouseDown={() => (G.rulesOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

const Ui = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%', positionType: 'absolute' }}>
    <TowerGauge />
    <Right />
    <Sack />
    <Banner />
    <Shop />
    <HowTo />
  </UiEntity>
)

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(Ui)
}
