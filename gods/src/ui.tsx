// Picture-first UI (works with touch, 5 languages): language → three pictures → play. On screen: one NEXT GOAL bar
// (what to save gold for), gold top-right, sack + one hint at the bottom, and a picture card for the ledge you stand on.
import ReactEcs, { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, myPlot, myLevel, claimPlot, upgradeHome, repairHome, buyGuard, buyBoots, buyTool, sellAtCamp, raidPlot } from './game'
import { TOOLS, CLIFF, fmt, repairPerHp } from './defs'
import { PLOTS } from './world'
import { LANGS, setLang, t, houseName, guardName, toolName, bootName } from './i18n'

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
const HOUSE_ICON = (lv: number) => `images/icon_house_${Math.max(0, Math.min(7, lv))}.png`

function Icon(props: { src: string; s: number; ml?: number; mr?: number }) {
  return <UiEntity uiTransform={{ width: props.s, height: props.s, flexShrink: 0, margin: { left: props.ml ?? 0, right: props.mr ?? 0 } }} uiBackground={IMG(props.src)} />
}
function Bar(props: { frac: number; color: Color4; h: number; mt?: number }) {
  const f = Math.max(0, Math.min(1, props.frac))
  return (
    <UiEntity uiTransform={{ width: '100%', height: props.h, margin: { top: props.mt ?? 0 }, padding: 2 }} uiBackground={IMG('images/ui_track.png')}>
      <UiEntity uiTransform={{ width: `${f * 100}%`, height: '100%' }} uiBackground={{ color: props.color }} />
    </UiEntity>
  )
}
/** a big touch button: optional icon + one or two lines */
function Btn(props: { key?: string; label: string; sub?: string; icon?: string; color: string; w?: number; h?: number; fs?: number; on: () => void; off?: boolean }) {
  const off = !!props.off
  const h = props.h ?? 52
  return (
    <UiEntity
      uiTransform={{ width: props.w ?? 200, height: h, margin: 4, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', padding: { left: 8, right: 8 } }}
      uiBackground={BTN(C(off ? '#4A4458' : props.color))}
      onMouseDown={() => {
        if (!off) props.on()
      }}
    >
      {props.icon ? <Icon src={props.icon} s={h - 14} mr={8} /> : null}
      <UiEntity uiTransform={{ flexDirection: 'column', alignItems: 'center' }}>
        <Label value={`<b>${props.label}</b>`} fontSize={props.fs ?? 16} color={off ? DIM : WHITE} uiTransform={{ height: (props.fs ?? 16) + 4 }} />
        {props.sub ? <Label value={props.sub} fontSize={13} color={off ? DIM : GOLD} uiTransform={{ height: 16 }} /> : null}
      </UiEntity>
    </UiEntity>
  )
}
const coinTxt = (n: number) => `${fmt(n)} G`

// ───────────────────────── top: NEXT GOAL ─────────────────────────
function Top() {
  if (G.langOpen || G.rulesOpen) return null
  const h = G.home
  const d = myPlot()
  const lv = myLevel()
  let goal
  if (!d) {
    goal = (
      <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', width: '100%' }}>
        <Icon src={HOUSE_ICON(0)} s={54} mr={10} />
        <Label value={`<b>${G.guest ? t('guestHome') : t('goalClaim')}</b>`} fontSize={17} color={WHITE} uiTransform={{ height: 24 }} textAlign="middle-left" />
      </UiEntity>
    )
  } else if (lv < 7) {
    const next = CLIFF.houses[lv + 1]
    goal = (
      <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', width: '100%' }}>
        <Icon src={HOUSE_ICON(lv)} s={48} />
        <Label value="→" fontSize={26} color={GOLD} uiTransform={{ width: 26, height: 30 }} />
        <Icon src={HOUSE_ICON(lv + 1)} s={58} mr={10} />
        <UiEntity uiTransform={{ flexDirection: 'column', flexGrow: 1 }}>
          <Label value={`<b>${houseName(lv + 1)}</b>   ${t('goldX', { m: next.mult })}`} fontSize={15} color={WHITE} uiTransform={{ height: 20 }} textAlign="middle-left" />
          <Bar frac={G.bank / next.cost} color={G.bank >= next.cost ? GREEN : C('#FFC23A')} h={16} mt={3} />
          <Label value={`${fmt(Math.min(G.bank, next.cost))} / ${fmt(next.cost)} G`} fontSize={13} color={G.bank >= next.cost ? GREEN : GOLD} uiTransform={{ height: 18 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
    )
  } else goal = <Label value={`<b>${t('goalMax')}</b>`} fontSize={18} color={GOLD} uiTransform={{ height: 26 }} />
  const hrs = h ? Math.ceil(h.raidIn / 3600) : 0
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 8 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ width: 500, flexDirection: 'column', alignItems: 'center', padding: { left: 14, right: 14, top: 6, bottom: 8 } }} uiBackground={FRAME}>
        <Label value={`<b>${t('goal')}</b>   ·   ${t('place')} ${t('homes', { n: G.taken, t: G.total })}`} fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
        {goal}
        {h && d ? (
          <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', alignItems: 'center', margin: { top: 4 } }}>
            <Icon src="images/icon_heart.png" s={20} mr={6} />
            <UiEntity uiTransform={{ flexGrow: 1 }}>
              <Bar frac={h.hp / 100} color={hpCol(h.hp)} h={12} />
            </UiEntity>
            <Label value={`${h.hp}%`} fontSize={13} color={hpCol(h.hp)} uiTransform={{ width: 44, height: 16 }} />
            <Icon src="images/icon_shield.png" s={20} ml={4} mr={2} />
            <Label value={`${h.guard}`} fontSize={13} color={WHITE} uiTransform={{ width: 22, height: 16 }} />
            <Icon src="images/icon_raid.png" s={20} ml={6} mr={2} />
            <Label value={hrs > 0 ? `${hrs}h` : 'OK'} fontSize={13} color={hrs > 0 ? DIM : C('#FF9A6A')} uiTransform={{ width: 34, height: 16 }} />
          </UiEntity>
        ) : null}
        {h && d && h.hp < 60 ? <Label value={`<b>${t(h.raidDmg > 0 ? 'warnRaid' : 'warnRot')}</b>`} fontSize={13} color={RED} uiTransform={{ height: 18 }} /> : null}
      </UiEntity>
    </UiEntity>
  )
}

// ───────────────────────── right: gold, finest homes, news ─────────────────────────
function Right() {
  if (G.langOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 22, right: 14 }, width: 250, flexDirection: 'column' }}>
      <UiEntity uiTransform={{ width: 250, height: 92, flexDirection: 'row', alignItems: 'center', padding: { left: 12, right: 12 } }} uiBackground={IMG('images/gold_panel.png')}>
        <Icon src="images/coin.png" s={56} />
        <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
          <Label value={`<b>${t('gold')}</b>`} fontSize={12} color={C('#E8C670')} uiTransform={{ height: 14 }} textAlign="middle-left" />
          <Label value={G.online ? `<b>${Math.floor(G.bank).toLocaleString()}</b>` : '<b>···</b>'} fontSize={27} color={GOLD} uiTransform={{ height: 34 }} textAlign="middle-left" />
          <Label value={G.guest ? t('guestSave') : t('goldShared')} fontSize={10} color={DIM} uiTransform={{ height: 14 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      {G.top.length ? (
        <UiEntity uiTransform={{ width: 250, flexDirection: 'column', margin: { top: 6 }, padding: { left: 10, right: 10, top: 6, bottom: 8 } }} uiBackground={FRAME}>
          <Label value={`<b>${t('finest')}</b>`} fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
          {G.top.slice(0, 5).map((x, i) => (
            <UiEntity key={`t${i}`} uiTransform={{ width: '100%', height: 26, flexDirection: 'row', alignItems: 'center' }}>
              <Label value={`${i + 1}`} fontSize={12} color={i === 0 ? GOLD : DIM} uiTransform={{ width: 16, height: 20 }} />
              <Icon src={HOUSE_ICON(x.level)} s={24} mr={6} />
              <Label value={x.n.slice(0, 16)} fontSize={12} color={i === 0 ? GOLD : WHITE} textAlign="middle-left" uiTransform={{ height: 20 }} />
            </UiEntity>
          ))}
        </UiEntity>
      ) : null}
      {G.feed.slice(0, 3).map((f, i) => (
        <Label key={`f${i}`} value={f.text} fontSize={12} color={C(f.color, Math.min(1, f.t))} uiTransform={{ height: 16 }} textAlign="middle-right" />
      ))}
    </UiEntity>
  )
}

// ───────────────────────── bottom: hint, sack, height ─────────────────────────
function Bottom() {
  if (G.rulesOpen || G.langOpen) return null
  const full = G.bag >= G.kit.cap
  const d = myPlot()
  const atHome = !!d && G.on === d.id
  const hint = atHome ? (G.bag >= 1 ? '' : t('hintAtHome')) : G.mining ? '' : G.nearVein ? t('hintMine') : full || G.bag >= 1 ? (d ? t('hintHome') : t('hintClaim')) : t('hintFollow')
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
          <Label value={t('tapHold')} fontSize={13} color={DIM} uiTransform={{ height: 20, margin: { left: 8, right: 8 } }} />
          <UiEntity uiTransform={{ width: 110, height: 36 }} uiBackground={IMG('images/key_space.png')} />
        </UiEntity>
      ) : null}
      <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
        <UiEntity uiTransform={{ width: 320, height: 58, flexDirection: 'row', alignItems: 'center', padding: { left: 10, right: 14 } }} uiBackground={FRAME}>
          <Icon src="images/coin.png" s={44} />
          <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
            <Label value={full ? `<b>${t('full')}</b>` : `<b>${t('ore')}  ${Math.floor(G.bag)} / ${G.kit.cap}</b>`} fontSize={15} color={full ? C('#FF9A4A') : WHITE} uiTransform={{ height: 20 }} textAlign="middle-left" />
            <Bar frac={G.bag / Math.max(1, G.kit.cap)} color={full ? C('#FF9A4A') : C('#FFC23A')} h={14} mt={2} />
          </UiEntity>
        </UiEntity>
        <UiEntity uiTransform={{ width: 96, height: 58, margin: { left: 8 }, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }} uiBackground={FRAME}>
          <Label value={t('height')} fontSize={11} color={DIM} uiTransform={{ height: 14 }} />
          <Label value={`<b>${Math.round(G.height)} m</b>`} fontSize={20} color={G.height > 40 ? GOLD : WHITE} uiTransform={{ height: 26 }} />
        </UiEntity>
      </UiEntity>
    </UiEntity>
  )
}

// ───────────────────────── the ledge card ─────────────────────────
function PlotCard() {
  if (G.panel < 0 || G.rulesOpen || G.langOpen || G.shopOpen) return null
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
      <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', width: '100%' }}>
        <Icon src={HOUSE_ICON(have ? lv : 0)} s={110} mr={12} />
        <UiEntity uiTransform={{ flexDirection: 'column', flexGrow: 1, alignItems: 'flex-start' }}>
          <Label value={`<b>${d.summit ? t('summit') : t('ledge', { n: d.id + 1 })}</b>   ${Math.round(d.y)} m`} fontSize={20} color={GOLD} uiTransform={{ height: 26 }} textAlign="middle-left" />
          <Label value={d.price > 0 ? coinTxt(d.price) : t('free')} fontSize={22} color={d.price > 0 ? (can ? WHITE : RED) : GREEN} uiTransform={{ height: 28 }} textAlign="middle-left" />
          <UiEntity uiTransform={{ flexDirection: 'row' }}>
            <Btn label={have ? t('moveHere') : t('makeHome')} icon={HOUSE_ICON(have ? lv : 0)} color="#2E9A5A" w={250} h={58} fs={17} off={!can || G.acting || G.guest} on={() => claimPlot(d.id)} />
            <Btn label={t('close')} color="#5A4A6A" w={110} h={58} on={close} />
          </UiEntity>
        </UiEntity>
      </UiEntity>
    )
  } else if (mine) {
    const next = h.level < 7 ? CLIFF.houses[h.level + 1] : null
    const dmg = G.home?.raidDmg ?? 0
    body = (
      <UiEntity uiTransform={{ flexDirection: 'column', alignItems: 'center', width: '100%' }}>
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
          <Icon src={HOUSE_ICON(h.level)} s={next ? 90 : 120} />
          {next ? (
            <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
              <Icon src="images/icon_up.png" s={44} ml={8} mr={8} />
              <Icon src={HOUSE_ICON(h.level + 1)} s={120} />
              <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 12 } }}>
                <Label value={`<b>${houseName(h.level + 1)}</b>`} fontSize={18} color={WHITE} uiTransform={{ height: 24 }} textAlign="middle-left" />
                <Label value={`${t('goldX', { m: CLIFF.houses[h.level].mult })}  →  <b>${t('goldX', { m: next.mult })}</b>`} fontSize={15} color={GREEN} uiTransform={{ height: 20 }} textAlign="middle-left" />
                <Btn label={t('build')} sub={coinTxt(next.cost)} icon="images/icon_up.png" color="#B88A20" w={210} h={58} off={G.bank < next.cost || G.acting} on={upgradeHome} />
              </UiEntity>
            </UiEntity>
          ) : (
            <Label value={`<b>${t('goalMax')}</b>`} fontSize={18} color={GOLD} uiTransform={{ height: 26, margin: { left: 12 } }} />
          )}
        </UiEntity>
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', margin: { top: 6 } }}>
          {dmg > 0 ? <Btn label={t('repair')} sub={coinTxt(dmg * repairPerHp(h.level))} icon="images/icon_repair.png" color="#2E7A9A" w={170} h={62} off={G.acting} on={repairHome} /> : null}
          {CLIFF.guards.map((g, k) => (
            <Btn key={`g${k}`} label={guardName(k)} sub={`${coinTxt(g.cost)} · ${t('blocks', { n: g.charges })}`} icon={`images/icon_guard_${k + 1}.png`} color="#7A3A2A" w={dmg > 0 ? 170 : 200} h={62} fs={14} off={G.acting || h.guard >= CLIFF.guardMax || G.bank < g.cost} on={() => buyGuard(k)} />
          ))}
        </UiEntity>
        <Btn label={t('close')} color="#5A4A6A" w={140} h={40} on={close} />
      </UiEntity>
    )
  } else {
    const hrs = G.home ? Math.ceil(G.home.raidIn / 3600) : 0
    const can = !G.guest && hrs <= 0
    body = (
      <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', width: '100%' }}>
        <Icon src={HOUSE_ICON(h.level)} s={110} mr={12} />
        <UiEntity uiTransform={{ flexDirection: 'column', flexGrow: 1, alignItems: 'flex-start' }}>
          <Label value={`<b>${t('homeOf', { owner: h.owner, house: houseName(h.level) })}</b>`} fontSize={18} color={WHITE} uiTransform={{ height: 24 }} textAlign="middle-left" />
          <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', width: 300, margin: { top: 2 } }}>
            <Icon src="images/icon_heart.png" s={20} mr={6} />
            <UiEntity uiTransform={{ flexGrow: 1 }}>
              <Bar frac={h.hp / 100} color={hpCol(h.hp)} h={12} />
            </UiEntity>
            <Icon src="images/icon_shield.png" s={20} ml={8} mr={2} />
            <Label value={`${h.guard}`} fontSize={14} color={WHITE} uiTransform={{ width: 24, height: 18 }} />
          </UiEntity>
          <Label value={h.guard > 0 ? t('raidDefended') : t('raidHint')} fontSize={13} color={h.guard > 0 ? RED : DIM} uiTransform={{ height: 18 }} textAlign="middle-left" />
          <UiEntity uiTransform={{ flexDirection: 'row' }}>
            <Btn label={t('raid')} sub={can ? '' : G.guest ? t('connect') : t('raidIn', { h: hrs })} icon="images/icon_raid.png" color="#B0302A" w={230} h={58} fs={18} off={!can || G.acting} on={() => raidPlot(d.id)} />
            <Btn label={t('close')} color="#5A4A6A" w={110} h={58} on={close} />
          </UiEntity>
        </UiEntity>
      </UiEntity>
    )
  }
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 168 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ width: 620, flexDirection: 'column', alignItems: 'center', padding: { left: 16, right: 16, top: 12, bottom: 12 } }} uiBackground={MODAL}>
        {body}
        {G.msg ? <Label value={G.msg} fontSize={13} color={G.msg.endsWith('…') ? DIM : RED} uiTransform={{ height: 18, margin: { top: 4 } }} /> : null}
      </UiEntity>
    </UiEntity>
  )
}

function Banner() {
  if (G.bannerT <= 0 || G.rulesOpen || G.langOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 175 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ padding: { left: 22, right: 22, top: 8, bottom: 8 }, maxWidth: 900 }} uiBackground={{ color: C('#000000', 0.6) }}>
        <Label value={`<b>${G.banner}</b>`} fontSize={19} color={GOLD} />
      </UiEntity>
    </UiEntity>
  )
}

// ───────────────────────── the shop ─────────────────────────
function Shop() {
  if (!G.shopOpen) return null
  const own = G.kit.tool ?? 0
  const boots = G.home?.boots ?? 0
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.4) }}>
      <UiEntity uiTransform={{ width: 800, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 16, bottom: 16 } }} uiBackground={MODAL}>
        <Label value={`<b>${t('shop')}</b>`} fontSize={28} color={GOLD} uiTransform={{ height: 34 }} />
        <UiEntity uiTransform={{ flexDirection: 'row' }}>
          <Btn label={t('machines')} icon="images/icon_pickaxe.png" color={G.shopTab === 0 ? '#B88A20' : '#4A3E5A'} w={230} h={50} on={() => (G.shopTab = 0)} />
          <Btn label={t('bootsTab')} icon="images/icon_boot.png" color={G.shopTab === 1 ? '#B88A20' : '#4A3E5A'} w={230} h={50} on={() => (G.shopTab = 1)} />
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', margin: { top: 10 } }}>
          {G.shopTab === 0
            ? TOOLS.slice(1).map((x, j) => {
                const i = j + 1
                const owned = own >= i
                return (
                  <UiEntity key={`tool${i}`} uiTransform={{ width: 178, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
                    <Icon src={x.icon ?? 'images/coin.png'} s={110} />
                    <Label value={`<b>${toolName(i)}</b>`} fontSize={15} color={WHITE} uiTransform={{ height: 22 }} />
                    <Label value={`×${x.mult}`} fontSize={20} color={C('#FFB84A')} uiTransform={{ height: 24 }} />
                    <Btn label={owned ? t('owned') : coinTxt(x.cost)} color={owned ? '#2E7A4A' : '#B88A20'} w={156} h={46} off={owned || G.bank < x.cost || G.acting} on={() => buyTool(i)} />
                  </UiEntity>
                )
              })
            : CLIFF.boots.slice(1).map((b, j) => {
                const i = j + 1
                const owned = boots >= i
                return (
                  <UiEntity key={`boot${i}`} uiTransform={{ width: 236, flexDirection: 'column', alignItems: 'center', padding: 10 }} uiBackground={FRAME}>
                    <Icon src="images/icon_boot.png" s={70 + j * 16} />
                    <Label value={`<b>${bootName(i)}</b>`} fontSize={16} color={WHITE} uiTransform={{ height: 24 }} />
                    <Label value={`${b.jump} m`} fontSize={20} color={C('#7FE8FF')} uiTransform={{ height: 24 }} />
                    <Btn label={owned ? t('owned') : coinTxt(b.cost)} color={owned ? '#2E7A4A' : '#B88A20'} w={180} h={46} off={owned || G.bank < b.cost || G.acting} on={() => buyBoots(i)} />
                  </UiEntity>
                )
              })}
        </UiEntity>
        {!myPlot() && G.bag >= 1 ? <Btn label={t('sell', { n: Math.floor(G.bag) })} icon="images/coin.png" color="#2E7A9A" w={420} h={50} off={G.acting} on={sellAtCamp} /> : null}
        <Label value={G.shopMsg || G.msg || `${t('gold')} ${Math.floor(G.bank).toLocaleString()}`} fontSize={14} color={G.shopMsg.startsWith('✓') ? GREEN : WHITE} uiTransform={{ height: 22, margin: { top: 8 } }} />
        <Btn label={t('close')} color="#5A4A6A" w={200} h={46} on={() => (G.shopOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

// ───────────────────────── arrival: language, then three pictures ─────────────────────────
function LangPicker() {
  if (!G.langOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.55) }}>
      <UiEntity uiTransform={{ width: 520, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 20, bottom: 22 } }} uiBackground={MODAL}>
        <Icon src="images/icon_lang.png" s={72} />
        <Label value="Language · Idioma · 言語 · 언어 · 语言" fontSize={18} color={GOLD} uiTransform={{ height: 26, margin: { top: 6, bottom: 8 } }} />
        {LANGS.map((l) => (
          <Btn
            key={l.id}
            label={l.name}
            color="#3A5A8A"
            w={340}
            h={56}
            fs={22}
            on={() => {
              setLang(l.id)
              G.langOpen = false
            }}
          />
        ))}
      </UiEntity>
    </UiEntity>
  )
}
function HowTo() {
  if (!G.rulesOpen || G.langOpen) return null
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
        <Label value={`<b>${t('place')}</b>`} fontSize={30} color={GOLD} uiTransform={{ height: 38 }} />
        <Label value={t('howtoSub', { n: G.total })} fontSize={16} color={DIM} uiTransform={{ height: 22 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', margin: { top: 12 } }}>
          {step('images/howto_mine.png', '1', t('mine'), t('mineSub'))}
          <Label value="→" fontSize={40} color={GOLD} uiTransform={{ height: 60 }} />
          {step('images/howto_climb.png', '2', t('climb'), t('climbSub'))}
          <Label value="→" fontSize={40} color={GOLD} uiTransform={{ height: 60 }} />
          {step('images/howto_home.png', '3', t('home'), t('homeSub'))}
        </UiEntity>
        <Label value={t('howtoFoot')} fontSize={14} color={WHITE} uiTransform={{ height: 20, margin: { top: 10 } }} />
        <Btn label={t('play')} color="#B88A20" w={260} h={62} fs={26} on={() => (G.rulesOpen = false)} />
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
    <LangPicker />
  </UiEntity>
)

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(Ui)
}
