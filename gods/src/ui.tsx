// Picture-first UI (works with touch): the village + your home on top, your gold top-right, your sack + one hint at
// the bottom, and a card for the ledge you stand on (claim / build / defend / raid). The golden arrow shows where to go.
import ReactEcs, { ReactEcsRenderer, UiEntity, Label, Button } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, myPlot, myLevel, claimPlot, upgradeHome, repairHome, buyGuard, buyBoots, buyTool, sellAtCamp, raidPlot } from './game'
import { TOOLS, CLIFF, fmt, repairPerHp } from './defs'
import { PLOTS } from './world'

const C = (hex: string, a = 1) => Color4.fromHexString(hex + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0'))
const GOLD = C('#FFD86A')
const WHITE = C('#FFFFFF')
const DIM = C('#C8C0D8')
const RED = C('#FF6A4A')
const GREEN = C('#7CFF9A')
const nine = (src: string, k = 0.25) => ({ texture: { src }, textureMode: 'nine-slices' as const, textureSlices: { top: k, bottom: k, left: k, right: k } })
const FRAME = nine('images/ui_panel.png')
const MODAL = nine('images/ui_modal.png')
const BTN = (c: Color4) => ({ ...nine('images/ui_btn.png', 0.3), color: c })
const IMG = (src: string) => ({ texture: { src }, textureMode: 'stretch' as const })
const hpCol = (hp: number) => (hp >= 60 ? GREEN : hp >= 30 ? C('#FFC24A') : RED)

function Bar(props: { frac: number; color: Color4; h: number; mt?: number }) {
  const f = Math.max(0, Math.min(1, props.frac))
  return (
    <UiEntity uiTransform={{ width: '100%', height: props.h, margin: { top: props.mt ?? 0 }, padding: 2 }} uiBackground={IMG('images/ui_track.png')}>
      <UiEntity uiTransform={{ width: `${f * 100}%`, height: '100%' }} uiBackground={{ color: props.color }} />
    </UiEntity>
  )
}
function Btn(props: { key?: string; label: string; color: string; w?: number; h?: number; fs?: number; on: () => void; off?: boolean }) {
  return (
    <Button
      value={props.label}
      fontSize={props.fs ?? 16}
      color={WHITE}
      uiTransform={{ width: props.w ?? 200, height: props.h ?? 48, margin: 4 }}
      uiBackground={BTN(C(props.off ? '#4A4458' : props.color))}
      onMouseDown={() => {
        if (!props.off) props.on()
      }}
    />
  )
}

/** top centre: the village + my home */
function Top() {
  const h = G.home
  const d = myPlot()
  const hrs = h ? Math.ceil(h.raidIn / 3600) : 0
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 8 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ width: 540, flexDirection: 'column', alignItems: 'center', padding: { left: 16, right: 16, top: 8, bottom: 10 } }} uiBackground={FRAME}>
        <Label value={`<b>THE CLIFF VILLAGE</b>   ·   ${G.taken} / ${G.total} homes built`} fontSize={16} color={GOLD} uiTransform={{ height: 22 }} />
        {h && d ? (
          <UiEntity uiTransform={{ width: '100%', flexDirection: 'column', alignItems: 'center' }}>
            <Label value={`★ MY ${CLIFF.houses[h.level].name.toUpperCase()} · ledge #${d.id + 1} · ${Math.round(d.y)} m · ore ×${CLIFF.houses[h.level].mult}`} fontSize={14} color={WHITE} uiTransform={{ height: 20, margin: { top: 2 } }} />
            <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', alignItems: 'center', margin: { top: 2 } }}>
              <Label value="condition" fontSize={12} color={DIM} uiTransform={{ width: 70, height: 16 }} />
              <UiEntity uiTransform={{ flexGrow: 1 }}>
                <Bar frac={h.hp / 100} color={hpCol(h.hp)} h={14} />
              </UiEntity>
              <Label value={`${h.hp}%   🛡 ${h.guard}`} fontSize={12} color={hpCol(h.hp)} uiTransform={{ width: 90, height: 16 }} />
            </UiEntity>
            <Label
              value={h.hp < 60 ? (h.raidDmg > 0 ? '⚠ raided — go home and REPAIR it' : '⚠ crumbling — go home (it falls apart in a few days)') : 'visit daily or it crumbles · gone after 5 days'}
              fontSize={12}
              color={h.hp < 60 ? RED : DIM}
              uiTransform={{ height: 16, margin: { top: 2 } }}
            />
          </UiEntity>
        ) : (
          <Label value={G.guest ? 'guest — connect a wallet to own a home' : 'no home yet — climb the cliff and claim a ledge'} fontSize={14} color={WHITE} uiTransform={{ height: 20, margin: { top: 2 } }} />
        )}
        {h && !G.guest ? (
          <Label value={hrs > 0 ? `⚔ next raid in ${hrs} h` : '⚔ RAID READY — walk onto a rival home and smash it'} fontSize={12} color={hrs > 0 ? DIM : C('#FF9A6A')} uiTransform={{ height: 16, margin: { top: 2 } }} />
        ) : null}
      </UiEntity>
    </UiEntity>
  )
}

/** top right: gold (shared with WOW Nightswarm), the finest homes, news */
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
          <Label value="<b>FINEST HOMES</b>" fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
          {G.top.slice(0, 6).map((t, i) => (
            <UiEntity key={`t${i}`} uiTransform={{ width: '100%', height: 17, flexDirection: 'row', justifyContent: 'space-between' }}>
              <Label value={`${i + 1}. ${t.n.slice(0, 14)}`} fontSize={12} color={i === 0 ? GOLD : WHITE} textAlign="middle-left" uiTransform={{ height: 17 }} />
              <Label value={CLIFF.houses[t.level].name} fontSize={11} color={DIM} textAlign="middle-right" uiTransform={{ height: 17 }} />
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

/** bottom: one hint, the sack, how high you are */
function Bottom() {
  if (G.rulesOpen) return null
  const full = G.bag >= G.kit.cap
  const d = myPlot()
  const atHome = !!d && G.on === d.id
  const hint = atHome
    ? G.bag >= 1
      ? ''
      : 'HOME — ore you bring here turns into gold'
    : G.mining
      ? ''
      : G.nearVein
        ? 'TAP THE GOLD ROCK TO MINE'
        : full || G.bag >= 1
          ? d
            ? '↑ climb home (follow the arrow) to turn ore into gold'
            : '↑ climb the cliff and claim a ledge as your home'
          : 'follow the golden arrow to a gold rock'
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 92 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
      {hint && G.panel < 0 ? (
        <UiEntity uiTransform={{ padding: { left: 18, right: 18, top: 6, bottom: 6 }, margin: { bottom: 8 } }} uiBackground={{ color: C('#000000', 0.55) }}>
          <Label value={`<b>${hint}</b>`} fontSize={19} color={full ? GOLD : WHITE} uiTransform={{ height: 26 }} />
        </UiEntity>
      ) : null}
      {G.nearVein && !G.mining && !full && G.panel < 0 ? (
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', margin: { bottom: 8 } }}>
          <UiEntity uiTransform={{ width: 30, height: 40 }} uiBackground={IMG('images/key_mouse.png')} />
          <Label value="tap / click   or hold" fontSize={13} color={DIM} uiTransform={{ height: 20, margin: { left: 8, right: 8 } }} />
          <UiEntity uiTransform={{ width: 110, height: 36 }} uiBackground={IMG('images/key_space.png')} />
        </UiEntity>
      ) : null}
      <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
        <UiEntity uiTransform={{ width: 340, height: 58, flexDirection: 'row', alignItems: 'center', padding: { left: 10, right: 14 } }} uiBackground={FRAME}>
          <UiEntity uiTransform={{ width: 44, height: 44, flexShrink: 0 }} uiBackground={IMG('images/coin.png')} />
          <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
            <Label value={full ? '<b>SACK FULL</b>' : `<b>ORE  ${Math.floor(G.bag)} / ${G.kit.cap}</b>`} fontSize={15} color={full ? C('#FF9A4A') : WHITE} uiTransform={{ height: 20 }} textAlign="middle-left" />
            <Bar frac={G.bag / Math.max(1, G.kit.cap)} color={full ? C('#FF9A4A') : C('#FFC23A')} h={14} mt={2} />
          </UiEntity>
        </UiEntity>
        <UiEntity uiTransform={{ width: 96, height: 58, margin: { left: 8 }, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }} uiBackground={FRAME}>
          <Label value="HEIGHT" fontSize={11} color={DIM} uiTransform={{ height: 14 }} />
          <Label value={`<b>${Math.round(G.height)} m</b>`} fontSize={20} color={G.height > 40 ? GOLD : WHITE} uiTransform={{ height: 26 }} />
        </UiEntity>
      </UiEntity>
    </UiEntity>
  )
}

/** the card for the ledge you stand on (or clicked): claim · build · defend · raid */
function PlotCard() {
  if (G.panel < 0 || G.rulesOpen || G.shopOpen) return null
  const d = PLOTS[G.panel]
  if (!d) return null
  const h = G.homes.get(d.id)
  const mine = !!h && h.mine
  const lv = myLevel()
  const close = () => (G.panel = -1)
  let body
  if (!h) {
    const have = !!myPlot()
    const can = G.bank >= d.price
    body = (
      <UiEntity uiTransform={{ flexDirection: 'column', alignItems: 'center', width: '100%' }}>
        <Label value={`<b>${d.summit ? '👑 SUMMIT LEDGE' : `LEDGE #${d.id + 1}`}</b> · ${Math.round(d.y)} m high`} fontSize={20} color={GOLD} uiTransform={{ height: 26 }} />
        <Label value={d.price > 0 ? `price ${fmt(d.price)} gold` : 'FREE'} fontSize={16} color={d.price > 0 ? WHITE : GREEN} uiTransform={{ height: 22 }} />
        <Label value={have ? `move your ${CLIFF.houses[lv].name} here (keeps its level)` : 'make it your home — ore you bring here becomes gold'} fontSize={13} color={DIM} uiTransform={{ height: 18 }} />
        <UiEntity uiTransform={{ flexDirection: 'row', margin: { top: 6 } }}>
          <Btn label={have ? 'MOVE HERE' : 'MAKE IT MY HOME'} color="#2E9A5A" w={240} h={54} fs={18} off={!can || G.acting} on={() => claimPlot(d.id)} />
          <Btn label="CLOSE" color="#5A4A6A" w={120} h={54} on={close} />
        </UiEntity>
      </UiEntity>
    )
  } else if (mine) {
    const next = h.level < 7 ? CLIFF.houses[h.level + 1] : null
    const dmg = G.home?.raidDmg ?? 0
    body = (
      <UiEntity uiTransform={{ flexDirection: 'column', alignItems: 'center', width: '100%' }}>
        <Label value={`<b>★ MY ${CLIFF.houses[h.level].name.toUpperCase()}</b> · ore ×${CLIFF.houses[h.level].mult}`} fontSize={20} color={GOLD} uiTransform={{ height: 26 }} />
        <Label value={`condition ${h.hp}%   ·   defences 🛡 ${h.guard}`} fontSize={14} color={hpCol(h.hp)} uiTransform={{ height: 20 }} />
        <UiEntity uiTransform={{ flexDirection: 'row', margin: { top: 6 }, flexWrap: 'wrap', justifyContent: 'center' }}>
          {next ? (
            <Btn label={`BUILD ${next.name.toUpperCase()}\n${fmt(next.cost)} gold · ore ×${next.mult}`} color="#B88A20" w={260} h={60} fs={14} off={G.bank < next.cost || G.acting} on={upgradeHome} />
          ) : null}
          {dmg > 0 ? <Btn label={`REPAIR\n${fmt(dmg * repairPerHp(h.level))} gold`} color="#2E7A9A" w={150} h={60} fs={14} off={G.acting} on={repairHome} /> : null}
        </UiEntity>
        <Label value="DEFENCES — stop raiders (traps & cannons throw them off the cliff)" fontSize={12} color={DIM} uiTransform={{ height: 18, margin: { top: 4 } }} />
        <UiEntity uiTransform={{ flexDirection: 'row' }}>
          {CLIFF.guards.map((g, k) => (
            <Btn key={`g${k}`} label={`${g.name}\n${fmt(g.cost)} · +${g.charges}🛡`} color="#7A3A2A" w={150} h={54} fs={13} off={G.acting || h.guard >= CLIFF.guardMax} on={() => buyGuard(k)} />
          ))}
        </UiEntity>
        <Btn label="CLOSE" color="#5A4A6A" w={140} h={40} on={close} />
      </UiEntity>
    )
  } else {
    const hrs = G.home ? Math.ceil(G.home.raidIn / 3600) : 0
    const can = !G.guest && hrs <= 0
    body = (
      <UiEntity uiTransform={{ flexDirection: 'column', alignItems: 'center', width: '100%' }}>
        <Label value={`<b>${h.owner.toUpperCase()}'S ${CLIFF.houses[h.level].name.toUpperCase()}</b>`} fontSize={20} color={WHITE} uiTransform={{ height: 26 }} />
        <Label value={`condition ${h.hp}%   ·   defences 🛡 ${h.guard}`} fontSize={14} color={hpCol(h.hp)} uiTransform={{ height: 20 }} />
        <Label value={h.guard > 0 ? 'defended — your raid will be blocked (and you may be thrown off!)' : `a raid knocks off ${CLIFF.raidDamage}% and pays you loot`} fontSize={12} color={DIM} uiTransform={{ height: 18 }} />
        <UiEntity uiTransform={{ flexDirection: 'row', margin: { top: 6 } }}>
          <Btn label={can ? '⚔ RAID (once a day)' : G.guest ? 'connect a wallet to raid' : `next raid in ${hrs} h`} color="#B0302A" w={260} h={54} fs={16} off={!can || G.acting} on={() => raidPlot(d.id)} />
          <Btn label="CLOSE" color="#5A4A6A" w={120} h={54} on={close} />
        </UiEntity>
      </UiEntity>
    )
  }
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 168 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ width: 560, flexDirection: 'column', alignItems: 'center', padding: { left: 16, right: 16, top: 12, bottom: 12 } }} uiBackground={MODAL}>
        {body}
        {G.msg ? <Label value={G.msg} fontSize={13} color={G.msg.endsWith('…') ? DIM : RED} uiTransform={{ height: 18, margin: { top: 4 } }} /> : null}
      </UiEntity>
    </UiEntity>
  )
}

function Banner() {
  if (G.bannerT <= 0 || G.rulesOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 190 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ padding: { left: 22, right: 22, top: 8, bottom: 8 }, maxWidth: 900 }} uiBackground={{ color: C('#000000', 0.6) }}>
        <Label value={`<b>${G.banner}</b>`} fontSize={19} color={GOLD} />
      </UiEntity>
    </UiEntity>
  )
}

/** THE MINER'S SHOP: machines (mine faster) · boots (jump higher) · sell ore here without a home */
function Shop() {
  if (!G.shopOpen) return null
  const own = G.kit.tool ?? 0
  const boots = G.home?.boots ?? 0
  const tab = (i: number, label: string) => <Btn label={label} color={G.shopTab === i ? '#B88A20' : '#4A3E5A'} w={200} h={42} on={() => (G.shopTab = i)} />
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.4) }}>
      <UiEntity uiTransform={{ width: 800, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 16, bottom: 16 } }} uiBackground={MODAL}>
        <Label value="<b>⛏ MINER'S SHOP ⛏</b>" fontSize={28} color={GOLD} uiTransform={{ height: 34 }} />
        <UiEntity uiTransform={{ flexDirection: 'row' }}>
          {tab(0, 'MACHINES · mine faster')}
          {tab(1, 'BOOTS · jump higher')}
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', margin: { top: 10 } }}>
          {G.shopTab === 0
            ? TOOLS.slice(1).map((t, j) => {
                const i = j + 1
                const owned = own >= i
                return (
                  <UiEntity key={`tool${i}`} uiTransform={{ width: 178, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
                    <UiEntity uiTransform={{ width: 120, height: 120 }} uiBackground={IMG(t.icon ?? 'images/coin.png')} />
                    <Label value={`<b>${t.name}</b>`} fontSize={16} color={WHITE} uiTransform={{ height: 22 }} />
                    <Label value={`<b>×${t.mult}</b> mining`} fontSize={15} color={C('#FFB84A')} uiTransform={{ height: 20 }} />
                    <Btn label={owned ? 'OWNED' : fmt(t.cost)} color={owned ? '#2E7A4A' : '#B88A20'} w={156} h={46} off={owned || G.bank < t.cost || G.acting} on={() => buyTool(i)} />
                  </UiEntity>
                )
              })
            : CLIFF.boots.slice(1).map((b, j) => {
                const i = j + 1
                const owned = boots >= i
                return (
                  <UiEntity key={`boot${i}`} uiTransform={{ width: 236, flexDirection: 'column', alignItems: 'center', padding: 10 }} uiBackground={FRAME}>
                    <Label value={['👢', '🦘', '🪽'][j]} fontSize={54} color={WHITE} uiTransform={{ height: 80 }} />
                    <Label value={`<b>${b.name}</b>`} fontSize={17} color={WHITE} uiTransform={{ height: 24 }} />
                    <Label value={`jump <b>${b.jump} m</b>`} fontSize={15} color={C('#7FE8FF')} uiTransform={{ height: 20 }} />
                    <Btn label={owned ? 'OWNED' : fmt(b.cost)} color={owned ? '#2E7A4A' : '#B88A20'} w={180} h={46} off={owned || G.bank < b.cost || G.acting} on={() => buyBoots(i)} />
                  </UiEntity>
                )
              })}
        </UiEntity>
        {!myPlot() && G.bag >= 1 ? (
          <Btn label={`SELL ${Math.floor(G.bag)} ORE HERE (×${CLIFF.campMult} — a home pays more)`} color="#2E7A9A" w={480} h={46} fs={14} off={G.acting} on={sellAtCamp} />
        ) : null}
        <Label value={G.shopMsg || G.msg || `your gold: ${Math.floor(G.bank).toLocaleString()}`} fontSize={14} color={G.shopMsg.startsWith('✓') ? GREEN : WHITE} uiTransform={{ height: 22, margin: { top: 8 } }} />
        <Btn label="CLOSE" color="#5A4A6A" w={200} h={46} on={() => (G.shopOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

/** first visit: three pictures, one button */
function HowTo() {
  if (!G.rulesOpen) return null
  const step = (img: string, n: string, title: string, sub: string) => (
    <UiEntity uiTransform={{ width: 210, flexDirection: 'column', alignItems: 'center' }}>
      <UiEntity uiTransform={{ width: 180, height: 180 }} uiBackground={IMG(img)} />
      <Label value={`<b>${n}  ${title}</b>`} fontSize={24} color={GOLD} uiTransform={{ height: 30 }} />
      <Label value={sub} fontSize={14} color={WHITE} uiTransform={{ height: 20 }} />
    </UiEntity>
  )
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.45) }}>
      <UiEntity uiTransform={{ width: 780, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 18, bottom: 20 } }} uiBackground={MODAL}>
        <Label value="<b>THE CLIFF VILLAGE</b>" fontSize={30} color={GOLD} uiTransform={{ height: 38 }} />
        <Label value={`only ${G.total} ledges on the Gods' Cliff — get yours`} fontSize={16} color={DIM} uiTransform={{ height: 22 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', margin: { top: 12 } }}>
          {step('images/howto_mine.png', '1', 'MINE', 'tap a gold rock')}
          <Label value="→" fontSize={40} color={GOLD} uiTransform={{ height: 60 }} />
          {step('images/howto_climb.png', '2', 'CLIMB', 'jump up the cliff')}
          <Label value="→" fontSize={40} color={GOLD} uiTransform={{ height: 60 }} />
          {step('images/howto_home.png', '3', 'HOME', 'ore → gold · build it up')}
        </UiEntity>
        <Label value="visit your home daily or it crumbles · one raid a day on a rival · defend with traps" fontSize={14} color={WHITE} uiTransform={{ height: 20, margin: { top: 10 } }} />
        <Btn label="PLAY" color="#B88A20" w={260} h={62} fs={26} on={() => (G.rulesOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

const Ui = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%', positionType: 'absolute' }}>
    <Top />
    <Right />
    <Bottom />
    <PlotCard />
    <Banner />
    <Shop />
    <HowTo />
  </UiEntity>
)

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(Ui)
}
