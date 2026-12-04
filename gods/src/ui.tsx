// Picture-first, touch-friendly UI in 5 languages: language → three pictures → the runway (FLY / HANGAR) → the HUD.
import ReactEcs, { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, takeOff, landNow, buyUp, missileBtn } from './game'
import { STATS, upCost, tierOf, totalLv, TIER_AT, SKY, fmt, statsOf } from './defs'
import { LANGS, setLang, t, pick, STAT_NAMES, STAT_DESC, PLANE_NAMES } from './i18n'
import { refreshTexts } from './world'

const C = (hex: string, a = 1) => Color4.fromHexString(hex + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0'))
const GOLD = C('#FFD86A')
const WHITE = C('#FFFFFF')
const DIM = C('#C8C0D8')
const RED = C('#FF5A4A')
const GREEN = C('#7CFF9A')
const nine = (src: string, k = 0.25) => ({ texture: { src }, textureMode: 'nine-slices' as const, textureSlices: { top: k, bottom: k, left: k, right: k } })
const FRAME = nine('images/ui_panel.png')
const MODAL = nine('images/ui_modal.png')
const BTN = (c: Color4) => ({ ...nine('images/ui_btn.png', 0.3), color: c })
const IMG = (src: string) => ({ texture: { src }, textureMode: 'stretch' as const })
const UP_ICON = ['images/up_engine.png', 'images/up_guns.png', 'images/up_missile.png', 'images/up_armor.png', 'images/up_lock.png']

function Icon(props: { src: string; s: number; ml?: number; mr?: number }) {
  return <UiEntity uiTransform={{ width: props.s, height: props.s, flexShrink: 0, margin: { left: props.ml ?? 0, right: props.mr ?? 0 } }} uiBackground={IMG(props.src)} />
}
function Bar(props: { frac: number; color: Color4; h: number; w?: number | string }) {
  const f = Math.max(0, Math.min(1, props.frac))
  return (
    <UiEntity uiTransform={{ width: (props.w as any) ?? '100%', height: props.h, padding: 2 }} uiBackground={IMG('images/ui_track.png')}>
      <UiEntity uiTransform={{ width: `${f * 100}%`, height: '100%' }} uiBackground={{ color: props.color }} />
    </UiEntity>
  )
}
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
      {props.icon ? <Icon src={props.icon} s={h - 16} mr={8} /> : null}
      <UiEntity uiTransform={{ flexDirection: 'column', alignItems: 'center' }}>
        <Label value={`<b>${props.label}</b>`} fontSize={props.fs ?? 16} color={off ? DIM : WHITE} uiTransform={{ height: (props.fs ?? 16) + 4 }} />
        {props.sub ? <Label value={props.sub} fontSize={13} color={off ? DIM : GOLD} uiTransform={{ height: 16 }} /> : null}
      </UiEntity>
    </UiEntity>
  )
}
/** a button you hold (touch pad / boost) */
function Hold(props: { icon?: string; label?: string; w: number; h: number; color: string; set: (v: boolean) => void }) {
  return (
    <UiEntity
      uiTransform={{ width: props.w, height: props.h, margin: 4, alignItems: 'center', justifyContent: 'center' }}
      uiBackground={BTN(C(props.color, 0.75))}
      onMouseDown={() => props.set(true)}
      onMouseUp={() => props.set(false)}
      onMouseLeave={() => props.set(false)}
    >
      {props.icon ? <Icon src={props.icon} s={props.h - 22} /> : null}
      {props.label ? <Label value={`<b>${props.label}</b>`} fontSize={18} color={WHITE} uiTransform={{ height: 24 }} /> : null}
    </UiEntity>
  )
}

// ───────────────────────── always: gold ─────────────────────────
function Gold() {
  if (G.langOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 22, right: 14 }, width: 250, flexDirection: 'column' }}>
      <UiEntity uiTransform={{ width: 250, height: 92, flexDirection: 'row', alignItems: 'center', padding: { left: 12, right: 12 } }} uiBackground={IMG('images/gold_panel.png')}>
        <Icon src="images/coin.png" s={52} />
        <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
          <Label value={`<b>${t('gold')}</b>`} fontSize={12} color={C('#E8C670')} uiTransform={{ height: 14 }} textAlign="middle-left" />
          <Label value={G.online ? `<b>${Math.floor(G.bank + (G.flying ? G.earned : 0)).toLocaleString()}</b>` : '<b>···</b>'} fontSize={27} color={GOLD} uiTransform={{ height: 34 }} textAlign="middle-left" />
          <Label value={G.guest ? t('guestSave') : t('goldShared')} fontSize={10} color={DIM} uiTransform={{ height: 14 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      {!G.flying && G.top.length ? (
        <UiEntity uiTransform={{ width: 250, flexDirection: 'column', margin: { top: 6 }, padding: { left: 12, right: 12, top: 6, bottom: 8 } }} uiBackground={FRAME}>
          <Label value={`<b>${t('aces')}</b>`} fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
          {G.top.slice(0, 6).map((x, i) => (
            <UiEntity key={`a${i}`} uiTransform={{ width: '100%', height: 18, flexDirection: 'row', justifyContent: 'space-between' }}>
              <Label value={`${i + 1}. ${x.n.slice(0, 14)}`} fontSize={12} color={i === 0 ? GOLD : WHITE} textAlign="middle-left" uiTransform={{ height: 18 }} />
              <Label value={t('waveN', { n: x.wave })} fontSize={12} color={DIM} textAlign="middle-right" uiTransform={{ height: 18 }} />
            </UiEntity>
          ))}
        </UiEntity>
      ) : null}
    </UiEntity>
  )
}

// ───────────────────────── on the runway ─────────────────────────
function Runway() {
  if (G.flying || G.langOpen || G.rulesOpen || G.hangarOpen) return null
  const tr = tierOf(G.ups)
  const next = TIER_AT[tr + 1]
  const r = G.results
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 80 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
      {r ? (
        <UiEntity uiTransform={{ width: 420, flexDirection: 'column', alignItems: 'center', padding: 12, margin: { bottom: 8 } }} uiBackground={MODAL}>
          <Label value={`<b>${t('report')}</b>`} fontSize={22} color={GOLD} uiTransform={{ height: 28 }} />
          <Label value={`${t('resWave', { n: r.wave })}   ·   ${t('resKills', { n: r.kills })}`} fontSize={18} color={WHITE} uiTransform={{ height: 24 }} />
          <Label value={`<b>${t('resGold', { g: fmt(r.gold) })}</b>`} fontSize={22} color={GOLD} uiTransform={{ height: 28 }} />
        </UiEntity>
      ) : null}
      <UiEntity uiTransform={{ width: 520, flexDirection: 'row', alignItems: 'center', padding: 10 }} uiBackground={FRAME}>
        <Icon src={`images/icon_jet_${tr}.png`} s={96} mr={12} />
        <UiEntity uiTransform={{ flexDirection: 'column', flexGrow: 1 }}>
          <Label value={`<b>${pick(PLANE_NAMES[tr])}</b>   Lv ${totalLv(G.ups)}`} fontSize={20} color={WHITE} uiTransform={{ height: 26 }} textAlign="middle-left" />
          {next !== undefined ? (
            <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
              <Bar frac={(totalLv(G.ups) - TIER_AT[tr]) / (next - TIER_AT[tr])} color={C('#7FD8FF')} h={12} w={160} />
              <Icon src={`images/icon_jet_${tr + 1}.png`} s={36} ml={6} />
            </UiEntity>
          ) : null}
          <Label value={t('best', { n: G.best })} fontSize={13} color={DIM} uiTransform={{ height: 18 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      <UiEntity uiTransform={{ flexDirection: 'row', margin: { top: 6 } }}>
        <Btn label={r ? t('again') : t('fly')} color="#2E9A5A" w={260} h={66} fs={26} on={takeOff} />
        <Btn label={t('hangar')} icon="images/up_engine.png" color="#B88A20" w={220} h={66} fs={20} on={() => (G.hangarOpen = true)} />
      </UiEntity>
      <Label value={t('takeoffHint')} fontSize={13} color={DIM} uiTransform={{ height: 18 }} />
    </UiEntity>
  )
}

function Hangar() {
  if (!G.hangarOpen || G.flying) return null
  const s = statsOf(G.ups)
  const val = [`${s.speed.toFixed(1)} m/s`, `${s.gunDmg.toFixed(1)} dmg`, `x${s.missiles} · ${s.reload.toFixed(1)}s`, `${s.hp} HP`, `${s.lockTime.toFixed(2)}s`]
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.45) }}>
      <UiEntity uiTransform={{ width: 900, flexDirection: 'column', alignItems: 'center', padding: { left: 20, right: 20, top: 14, bottom: 14 } }} uiBackground={MODAL}>
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
          <Icon src={`images/icon_jet_${tierOf(G.ups)}.png`} s={70} mr={10} />
          <Label value={`<b>${t('hangar')}</b>  ·  ${pick(PLANE_NAMES[tierOf(G.ups)])}`} fontSize={26} color={GOLD} uiTransform={{ height: 34 }} />
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', margin: { top: 8 } }}>
          {STATS.map((k, i) => {
            const lv = G.ups[k]
            const maxed = lv >= SKY.maxLevel
            const cost = upCost(lv)
            return (
              <UiEntity key={k} uiTransform={{ width: 166, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
                <Icon src={UP_ICON[i]} s={76} />
                <Label value={`<b>${pick(STAT_NAMES[i])}</b>`} fontSize={16} color={WHITE} uiTransform={{ height: 22 }} />
                <Label value={pick(STAT_DESC[i])} fontSize={11} color={DIM} uiTransform={{ height: 28 }} />
                <Bar frac={lv / SKY.maxLevel} color={C('#7FD8FF')} h={12} />
                <Label value={`Lv ${lv}/${SKY.maxLevel}  ·  ${val[i]}`} fontSize={12} color={C('#7FD8FF')} uiTransform={{ height: 18 }} />
                <Btn label={maxed ? t('max') : t('upgrade')} sub={maxed ? '' : `${fmt(cost)} G`} color="#B88A20" w={150} h={54} off={maxed || G.bank < cost || G.busy} on={() => buyUp(k)} />
              </UiEntity>
            )
          })}
        </UiEntity>
        {G.msg ? <Label value={G.msg} fontSize={13} color={RED} uiTransform={{ height: 18 }} /> : null}
        <Btn label={t('close')} color="#5A4A6A" w={200} h={46} on={() => (G.hangarOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

// ───────────────────────── flying HUD ─────────────────────────
function Hud() {
  if (!G.flying) return null
  const s = statsOf(G.ups)
  const warn = G.warn === 'edge' ? t('edge') : G.warn === 'ceil' ? t('ceil') : G.warn === 'low' ? t('low') : ''
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%' }}>
      {/* the gunsight */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: '50%', left: '50%' }, margin: { top: -56, left: -36 }, width: 72, height: 72 }} uiBackground={IMG(G.locked ? 'images/hud_lock.png' : 'images/hud_cross.png')} />
      {/* wave + hp */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 10 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
        <UiEntity uiTransform={{ width: 420, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
          <Label value={`<b>${t('waveN', { n: Math.max(1, G.wave) })}</b>   ·   ${t('enemies', { n: G.left })}`} fontSize={18} color={GOLD} uiTransform={{ height: 24 }} />
          <Bar frac={G.hp / G.maxHp} color={G.hp > G.maxHp * 0.35 ? GREEN : RED} h={16} />
          {G.wingman ? <Label value={`<b>${t('wingman')}</b>`} fontSize={13} color={C('#9FE8FF')} uiTransform={{ height: 18 }} /> : null}
        </UiEntity>
        {G.bannerT > 0 ? <Label value={`<b>${G.banner}</b>`} fontSize={26} color={GOLD} uiTransform={{ height: 34, margin: { top: 10 } }} /> : null}
        {warn ? <Label value={`<b>${warn}</b>`} fontSize={30} color={RED} uiTransform={{ height: 38, margin: { top: 6 } }} /> : null}
        {G.locked ? <Label value={`<b>${t('locked')}</b>`} fontSize={22} color={RED} uiTransform={{ height: 30, margin: { top: 70 } }} /> : null}
      </UiEntity>
      {/* left: the touch pad */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 70, left: 20 }, width: 210, height: 210, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <Hold icon="images/pad_up.png" w={70} h={64} color="#2A3A5A" set={(v) => (G.padY = v ? 1 : 0)} />
        <UiEntity uiTransform={{ flexDirection: 'row' }}>
          <Hold icon="images/pad_left.png" w={70} h={64} color="#2A3A5A" set={(v) => (G.padX = v ? -1 : 0)} />
          <UiEntity uiTransform={{ width: 50, height: 64 }} />
          <Hold icon="images/pad_right.png" w={70} h={64} color="#2A3A5A" set={(v) => (G.padX = v ? 1 : 0)} />
        </UiEntity>
        <Hold icon="images/pad_down.png" w={70} h={64} color="#2A3A5A" set={(v) => (G.padY = v ? -1 : 0)} />
      </UiEntity>
      {/* right: missile + boost */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 80, right: 24 }, flexDirection: 'column', alignItems: 'center' }}>
        <UiEntity
          uiTransform={{ width: 170, height: 110, margin: 4, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}
          uiBackground={BTN(C(G.missiles > 0 ? (G.locked ? '#D8342A' : '#8A2A22') : '#4A4458'))}
          onMouseDown={() => missileBtn()}
        >
          <Icon src="images/up_missile.png" s={48} />
          <Label value={`<b>${t('missile')}  ${G.missiles}/${s.missiles}</b>`} fontSize={16} color={WHITE} uiTransform={{ height: 22 }} />
          {G.missiles < s.missiles ? <Bar frac={G.reloadT / s.reload} color={GOLD} h={8} w={130} /> : null}
        </UiEntity>
        <Hold label={t('boost')} w={170} h={60} color="#2E6FD0" set={(v) => (G.padBoost = v)} />
        <Label value={t('keys')} fontSize={12} color={DIM} uiTransform={{ height: 16 }} />
      </UiEntity>
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 130, right: 24 } }}>
        <Btn label={t('land')} color="#5A4A6A" w={120} h={42} on={landNow} />
      </UiEntity>
    </UiEntity>
  )
}
function Banner() {
  if (G.flying || G.bannerT <= 0 || G.langOpen || G.rulesOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 140 }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ padding: { left: 22, right: 22, top: 8, bottom: 8 } }} uiBackground={{ color: C('#000000', 0.6) }}>
        <Label value={`<b>${G.banner}</b>`} fontSize={22} color={GOLD} />
      </UiEntity>
    </UiEntity>
  )
}

// ───────────────────────── arrival ─────────────────────────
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
              refreshTexts()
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
    <UiEntity uiTransform={{ width: 220, flexDirection: 'column', alignItems: 'center' }}>
      <UiEntity uiTransform={{ width: 180, height: 180 }} uiBackground={IMG(img)} />
      <Label value={`<b>${n}  ${title}</b>`} fontSize={22} color={GOLD} uiTransform={{ height: 28 }} />
      <Label value={sub} fontSize={14} color={WHITE} uiTransform={{ height: 20 }} />
    </UiEntity>
  )
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.45) }}>
      <UiEntity uiTransform={{ width: 780, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 18, bottom: 20 } }} uiBackground={MODAL}>
        <Label value={`<b>${t('title')}</b>`} fontSize={32} color={GOLD} uiTransform={{ height: 40 }} />
        <Label value={t('howtoSub')} fontSize={16} color={DIM} uiTransform={{ height: 22 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', margin: { top: 12 } }}>
          {step('images/howto_steer.png', '1', t('steer'), t('steerSub'))}
          {step('images/howto_fire.png', '2', t('fire'), t('fireSub'))}
          {step('images/howto_lock.png', '3', t('lock'), t('lockSub'))}
        </UiEntity>
        <Btn label={t('play')} color="#B88A20" w={260} h={62} fs={26} on={() => (G.rulesOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

const Ui = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%', positionType: 'absolute' }}>
    <Hud />
    <Gold />
    <Runway />
    <Banner />
    <Hangar />
    <HowTo />
    <LangPicker />
  </UiEntity>
)
export function setupUi() {
  ReactEcsRenderer.setUiRenderer(Ui)
}
