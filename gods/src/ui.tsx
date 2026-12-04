// Picture-first, touch-friendly UI in 5 languages: language → three pictures → the runway (FLY / HANGAR) → the HUD.
import ReactEcs, { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, takeOff, landNow, buyUp, missileBtn, radarContacts } from './game'
import { STATS, upCost, tierOf, totalLv, TIER_AT, SKY, fmt, statsOf } from './defs'
import { LANGS, setLang, t, pick, STAT_NAMES, STAT_DESC, PLANE_NAMES } from './i18n'
import { refreshTexts } from './world'

const C = (hex: string, a = 1) => Color4.fromHexString(hex + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0'))
const GOLD = C('#FFC94A')
const WHITE = C('#FFFFFF')
const DIM = C('#9FB4C0')
const RED = C('#FF5A4A')
const GREEN = C('#7CFFB0')
const HUDC = C('#7CFFB0')
const HUDD = C('#7CFFB0', 0.55)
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
  if (G.langOpen || G.flying) return null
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

// ───────────────────────── flying HUD (cockpit avionics) ─────────────────────────
const ABS = (top: number | string | undefined, left: number | string | undefined, w: number, h: number, extra: any = {}) => ({
  positionType: 'absolute' as const,
  position: { ...(top !== undefined ? { top } : {}), ...(left !== undefined ? { left } : {}) },
  width: w,
  height: h,
  ...extra
})
function Txt(props: { key?: string; v: string; x: number; y: number; w: number; fs: number; c?: Color4; align?: 'middle-left' | 'middle-right' | 'middle-center' }) {
  return (
    <Label
      value={props.v}
      fontSize={props.fs}
      color={props.c ?? HUDC}
      textAlign={props.align ?? 'middle-center'}
      uiTransform={{ positionType: 'absolute', position: { top: props.y - props.fs * 0.7, left: props.x }, width: props.w, height: props.fs * 1.4 }}
    />
  )
}
const CARD = ['N', '03', '06', 'E', '12', '15', 'S', '21', '24', 'W', '30', '33']
/** the heading tape across the top */
function HeadingTape() {
  const W = 440
  const span = 40
  const marks: any[] = []
  const h0 = Math.floor((G.hdg - span) / 5) * 5
  for (let h = h0; h <= G.hdg + span; h += 5) {
    const x = ((h - G.hdg) / span) * (W / 2) + W / 2
    if (x < 6 || x > W - 6) continue
    const hh = ((h % 360) + 360) % 360
    const major = hh % 10 === 0
    marks.push(<UiEntity key={`t${h}`} uiTransform={ABS(major ? 22 : 28, x - 1, 2, major ? 12 : 6)} uiBackground={{ color: HUDC }} />)
    if (hh % 30 === 0) marks.push(<Txt key={`l${h}`} v={`<b>${CARD[hh / 30]}</b>`} x={x - 20} y={10} w={40} fs={14} />)
  }
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 8, left: '50%' }, margin: { left: -W / 2 }, width: W, height: 62 }}>
      {marks}
      <UiEntity uiTransform={ABS(34, W / 2 - 1, 2, 16)} uiBackground={{ color: GOLD }} />
      <UiEntity uiTransform={ABS(46, W / 2 - 26, 52, 22, { justifyContent: 'center', alignItems: 'center' })} uiBackground={{ color: C('#000000', 0.5) }}>
        <Label value={`<b>${String(Math.round(G.hdg) % 360).padStart(3, '0')}</b>`} fontSize={15} color={GOLD} uiTransform={{ height: 20 }} />
      </UiEntity>
    </UiEntity>
  )
}
/** a vertical tape (speed on the left, altitude on the right) */
function Tape(props: { side: 'left' | 'right'; value: number; step: number; label: string; unit: string; warn?: boolean }) {
  const H = 260
  const W = 86
  const px = 34
  const marks: any[] = []
  const v0 = Math.floor(props.value / props.step) * props.step
  for (let k = -5; k <= 5; k++) {
    const v = v0 + k * props.step
    const y = H / 2 - ((v - props.value) / props.step) * px
    if (y < 10 || y > H - 10 || v < 0) continue
    marks.push(<UiEntity key={`m${k}`} uiTransform={ABS(y - 1, props.side === 'left' ? W - 14 : 0, 14, 2)} uiBackground={{ color: HUDD }} />)
    marks.push(<Txt key={`v${k}`} v={`${v}`} x={props.side === 'left' ? 2 : 16} y={y} w={W - 18} fs={13} c={HUDD} align={props.side === 'left' ? 'middle-right' : 'middle-left'} />)
  }
  return (
    <UiEntity
      uiTransform={{ positionType: 'absolute', position: { top: '50%', ...(props.side === 'left' ? { left: '50%' } : { left: '50%' }) }, margin: { top: -H / 2 - 30, left: props.side === 'left' ? -300 : 300 - W }, width: W, height: H }}
      uiBackground={{ color: C('#000000', 0.18) }}
    >
      {marks}
      <UiEntity uiTransform={ABS(H / 2 - 16, -4, W + 8, 32, { justifyContent: 'center', alignItems: 'center' })} uiBackground={nine('images/ui_panel.png', 0.3)}>
        <Label value={`<b>${Math.round(props.value)}</b>`} fontSize={20} color={props.warn ? RED : HUDC} uiTransform={{ height: 26 }} />
      </UiEntity>
      <Txt v={`<b>${props.label}</b>`} x={0} y={-12} w={W} fs={13} c={GOLD} />
      <Txt v={props.unit} x={0} y={H + 10} w={W} fs={11} c={HUDD} />
    </UiEntity>
  )
}
/** the attitude indicator: a pre-rotated card per 5 degrees of bank, slid by pitch */
function Attitude() {
  const N = 420
  const Wn = 160
  const a = Math.max(-80, Math.min(80, -G.roll))
  const idx = Math.round((a + 80) / 5)
  const ar = (idx * 5 - 80) * (Math.PI / 180)
  const p = Math.max(-65, Math.min(65, G.pitch)) * 1.2
  const dx = Math.sin(ar) * p
  const dy = Math.cos(ar) * p
  return (
    <UiEntity uiTransform={{ width: Wn, height: Wn, overflow: 'hidden', margin: { left: 8, right: 8 } }}>
      <UiEntity uiTransform={ABS(Wn / 2 - N / 2 + dy, Wn / 2 - N / 2 + dx, N, N)} uiBackground={IMG(`images/att_${idx}.png`)} />
      <UiEntity uiTransform={ABS(0, 0, Wn, Wn)} uiBackground={IMG('images/att_bezel.png')} />
    </UiEntity>
  )
}
let sweepT = 0
/** the radar scope, top right: nose up, 45 m range */
function Radar() {
  const S = 220
  const R = S / 2 - 12
  const RANGE = 45
  sweepT = (sweepT + 1) % 48
  const blips = radarContacts().map((b, i) => {
    let x = b.x / RANGE
    let y = b.y / RANGE
    const d = Math.hypot(x, y)
    if (d > 1) {
      x /= d
      y /= d
    }
    const sz = b.kind === 'boss' ? 16 : b.kind === 'lock' ? 18 : 11
    return (
      <UiEntity key={`b${i}`} uiTransform={ABS(S / 2 - y * R - sz / 2, S / 2 + x * R - sz / 2, sz, sz)} uiBackground={IMG(`images/blip_${b.kind}.png`)} />
    )
  })
  const n = (-G.hdg * Math.PI) / 180
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 10, right: 12 }, width: S, height: S + 22, flexDirection: 'column', alignItems: 'center' }}>
      <UiEntity uiTransform={{ width: S, height: S }} uiBackground={IMG('images/radar.png')}>
        <UiEntity uiTransform={ABS(0, 0, S, S)} uiBackground={IMG(`images/radar_sweep_${Math.floor(sweepT / 4)}.png`)} />
        {blips}
        <Txt v="<b>N</b>" x={S / 2 + Math.sin(n) * (R - 6) - 10} y={S / 2 - Math.cos(n) * (R - 6)} w={20} fs={13} c={GOLD} />
      </UiEntity>
      <Label value={`RADAR  ${45 * 20} ft`} fontSize={11} color={HUDD} uiTransform={{ height: 16 }} />
    </UiEntity>
  )
}
function Hud() {
  if (!G.flying) return null
  const s = statsOf(G.ups)
  const warn = G.warn === 'edge' ? t('edge') : G.warn === 'ceil' ? t('ceil') : G.warn === 'low' ? 'PULL UP' : ''
  const blink = Math.floor(Date.now() / 250) % 2 === 0
  const kts = G.spd * 60
  const ft = G.alt * 100
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%' }}>
      {/* the gunsight */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: '50%', left: '50%' }, margin: { top: -94, left: -48 }, width: 96, height: 96 }} uiBackground={IMG(G.locked ? 'images/hud_lock.png' : 'images/hud_cross.png')} />
      <HeadingTape />
      <Tape side="left" value={kts} step={50} label="SPD" unit="KTS" warn={G.spd < s.speed * 0.65} />
      <Tape side="right" value={ft} step={500} label="ALT" unit={`FT   VS ${G.vs >= 0 ? '+' : ''}${Math.round(G.vs * 6000 / 60)}`} warn={G.warn === 'low'} />
      {/* mission strip under the heading tape */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 78 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
        <Label value={`<b>${t('waveN', { n: Math.max(1, G.wave) })}</b>   ·   ${t('enemies', { n: G.left })}${G.wingman ? '   ·   ' + t('wingman') : ''}`} fontSize={15} color={HUDC} uiTransform={{ height: 20 }} />
        {G.bannerT > 0 ? <Label value={`<b>${G.banner}</b>`} fontSize={24} color={GOLD} uiTransform={{ height: 32, margin: { top: 6 } }} /> : null}
      </UiEntity>
      {warn && blink ? (
        <UiEntity uiTransform={{ positionType: 'absolute', position: { top: '50%', left: '50%' }, margin: { top: 20, left: -130 }, width: 260, height: 44, justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#5A0000', 0.55) }}>
          <Label value={`<b>${warn}</b>`} fontSize={24} color={RED} uiTransform={{ height: 30 }} />
        </UiEntity>
      ) : null}
      {G.locked ? <Label value={`<b>${t('locked')}</b>`} fontSize={20} color={RED} uiTransform={{ positionType: 'absolute', position: { top: '50%', left: '50%' }, margin: { top: 4, left: -100 }, width: 200, height: 26 }} /> : null}
      <Radar />
      {/* bottom centre: attitude + G + integrity */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 14 }, width: '100%', flexDirection: 'row', justifyContent: 'center', alignItems: 'flex-end' }}>
        <UiEntity uiTransform={{ width: 150, flexDirection: 'column', alignItems: 'flex-end', margin: { bottom: 10 } }}>
          <Label value={`<b>G ${G.g.toFixed(1)}</b>`} fontSize={18} color={G.g > 3 ? GOLD : HUDC} uiTransform={{ height: 24 }} />
          <Label value={`BANK ${Math.round(Math.abs(G.roll))}°`} fontSize={13} color={HUDD} uiTransform={{ height: 18 }} />
          <Label value={`PITCH ${Math.round(G.pitch)}°`} fontSize={13} color={HUDD} uiTransform={{ height: 18 }} />
        </UiEntity>
        <Attitude />
        <UiEntity uiTransform={{ width: 150, flexDirection: 'column', margin: { bottom: 10 } }}>
          <Label value="<b>INTEGRITY</b>" fontSize={13} color={HUDD} uiTransform={{ height: 18 }} textAlign="middle-left" />
          <Bar frac={G.hp / G.maxHp} color={G.hp > G.maxHp * 0.35 ? GREEN : RED} h={14} w={140} />
          <Label value={`<b>+${fmt(G.earned)} G</b>`} fontSize={15} color={GOLD} uiTransform={{ height: 22 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      {/* left: the touch stick */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 60, left: 20 }, width: 200, height: 200, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <Hold icon="images/pad_up.png" w={64} h={58} color="#1E3A30" set={(v) => (G.padY = v ? 1 : 0)} />
        <UiEntity uiTransform={{ flexDirection: 'row' }}>
          <Hold icon="images/pad_left.png" w={64} h={58} color="#1E3A30" set={(v) => (G.padX = v ? -1 : 0)} />
          <UiEntity uiTransform={{ width: 46, height: 58 }} />
          <Hold icon="images/pad_right.png" w={64} h={58} color="#1E3A30" set={(v) => (G.padX = v ? 1 : 0)} />
        </UiEntity>
        <Hold icon="images/pad_down.png" w={64} h={58} color="#1E3A30" set={(v) => (G.padY = v ? -1 : 0)} />
      </UiEntity>
      {/* right: weapons */}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 60, right: 20 }, flexDirection: 'column', alignItems: 'center' }}>
        <UiEntity
          uiTransform={{ width: 170, height: 100, margin: 4, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}
          uiBackground={BTN(C(G.missiles > 0 ? (G.locked ? '#C8281E' : '#5A2420') : '#30343C', 0.85))}
          onMouseDown={() => missileBtn()}
        >
          <Label value={`<b>MSL  ${G.missiles}/${s.missiles}</b>`} fontSize={22} color={WHITE} uiTransform={{ height: 28 }} />
          <Label value={G.locked ? `<b>${t('locked')}</b>` : G.lockFrac > 0 ? 'LOCKING…' : 'GUN AUTO'} fontSize={13} color={G.locked ? GOLD : HUDD} uiTransform={{ height: 18 }} />
          {G.missiles < s.missiles ? <Bar frac={G.reloadT / s.reload} color={GOLD} h={8} w={130} /> : null}
        </UiEntity>
        <Hold label="BOOST" w={170} h={54} color="#1E4A6A" set={(v) => (G.padBoost = v)} />
        <Label value={t('keys')} fontSize={11} color={HUDD} uiTransform={{ height: 16 }} />
      </UiEntity>
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 262, right: 62 } }}>
        <Btn label={t('land')} color="#2A3440" w={120} h={38} fs={14} on={landNow} />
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
