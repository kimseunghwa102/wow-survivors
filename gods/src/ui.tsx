// Picture-first, touch-friendly UI in 5 languages: language → three pictures → the ring (START / DOJO) → the fight HUD.
import ReactEcs, { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, startGame, buyUp, slash, setGuard } from './game'
import { STATS, upCost, tierOf, totalLv, TIER_AT, SKY, fmt, statsOf } from './defs'
import { LANGS, setLang, t, pick, STAT_NAMES, STAT_DESC, SWORD_NAMES, BUILDING_NAMES } from './i18n'
import { refreshTexts } from './world'

const C = (hex: string, a = 1) => Color4.fromHexString(hex + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0'))
const GOLD = C('#FFC94A')
const WHITE = C('#FFFFFF')
const DIM = C('#B8C4D0')
const RED = C('#FF5A4A')
const GREEN = C('#7CFFB0')
const nine = (src: string, k = 0.25) => ({ texture: { src }, textureMode: 'nine-slices' as const, textureSlices: { top: k, bottom: k, left: k, right: k } })
const FRAME = nine('images/ui_panel.png')
const MODAL = nine('images/ui_modal.png')
const BTN = (c: Color4) => ({ ...nine('images/ui_btn.png', 0.3), color: c })
const IMG = (src: string) => ({ texture: { src }, textureMode: 'stretch' as const })
const UP_ICON = ['images/up_jump.png', 'images/up_power.png', 'images/up_speed.png', 'images/up_guard.png', 'images/up_reach.png']

function Icon(props: { key?: string; src: string; s: number; ml?: number; mr?: number }) {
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

// ───────────────────────── gold + ranking (top right) ─────────────────────────
function Gold() {
  if (G.langOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 18, right: 14 }, width: 250, flexDirection: 'column' }}>
      <UiEntity uiTransform={{ width: 250, height: 84, flexDirection: 'row', alignItems: 'center', padding: { left: 12, right: 12 } }} uiBackground={nine('images/gold_panel.png', 0.3)}>
        <Icon src="images/coin.png" s={48} />
        <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
          <Label value={`<b>${t('gold')}</b>`} fontSize={12} color={C('#E8C670')} uiTransform={{ height: 14 }} textAlign="middle-left" />
          <Label value={G.online ? `<b>${Math.floor(G.bank + (G.playing ? G.earned : 0)).toLocaleString()}</b>` : '<b>···</b>'} fontSize={26} color={GOLD} uiTransform={{ height: 32 }} textAlign="middle-left" />
          <Label value={G.guest ? t('guestSave') : t('goldShared')} fontSize={10} color={DIM} uiTransform={{ height: 14 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      {!G.playing && G.top.length ? (
        <UiEntity uiTransform={{ width: 250, flexDirection: 'column', margin: { top: 6 }, padding: { left: 12, right: 12, top: 6, bottom: 8 } }} uiBackground={FRAME}>
          <Label value={`<b>${t('ranks')}</b>`} fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
          {G.top.slice(0, 6).map((x, i) => (
            <UiEntity key={`a${i}`} uiTransform={{ width: '100%', height: 18, flexDirection: 'row', justifyContent: 'space-between' }}>
              <Label value={`${i + 1}. ${x.n.slice(0, 14)}`} fontSize={12} color={i === 0 ? GOLD : WHITE} textAlign="middle-left" uiTransform={{ height: 18 }} />
              <Label value={t('stageN', { n: x.wave })} fontSize={12} color={DIM} textAlign="middle-right" uiTransform={{ height: 18 }} />
            </UiEntity>
          ))}
        </UiEntity>
      ) : null}
    </UiEntity>
  )
}

// ───────────────────────── in the ring, between rounds ─────────────────────────
function Lobby() {
  if (G.playing || G.langOpen || G.rulesOpen || G.dojoOpen) return null
  const tr = tierOf(G.ups)
  const next = TIER_AT[tr + 1]
  const r = G.results
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 70 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
      {r ? (
        <UiEntity uiTransform={{ width: 460, flexDirection: 'column', alignItems: 'center', padding: 12, margin: { bottom: 8 } }} uiBackground={MODAL}>
          <Label value={`<b>${t('over')}</b>`} fontSize={24} color={RED} uiTransform={{ height: 30 }} />
          <Label value={`${t('resStage', { n: r.stage })}   ·   ${t('resFloors', { n: r.floors })}`} fontSize={18} color={WHITE} uiTransform={{ height: 24 }} />
          <Label value={`<b>${t('score')} ${r.score.toLocaleString()}   ·   ${t('resGold', { g: fmt(r.gold) })}</b>`} fontSize={20} color={GOLD} uiTransform={{ height: 28 }} />
        </UiEntity>
      ) : null}
      <UiEntity uiTransform={{ width: 520, flexDirection: 'row', alignItems: 'center', padding: 10 }} uiBackground={FRAME}>
        <Icon src={`images/icon_sword_${tr}.png`} s={88} mr={12} />
        <UiEntity uiTransform={{ flexDirection: 'column', flexGrow: 1 }}>
          <Label value={`<b>${pick(SWORD_NAMES[tr])}</b>   Lv ${totalLv(G.ups)}`} fontSize={20} color={WHITE} uiTransform={{ height: 26 }} textAlign="middle-left" />
          {next !== undefined ? (
            <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
              <Bar frac={(totalLv(G.ups) - TIER_AT[tr]) / (next - TIER_AT[tr])} color={C('#7FD8FF')} h={12} w={160} />
              <Icon src={`images/icon_sword_${tr + 1}.png`} s={34} ml={6} />
            </UiEntity>
          ) : null}
          <Label value={t('best', { n: G.best })} fontSize={13} color={DIM} uiTransform={{ height: 18 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      <UiEntity uiTransform={{ flexDirection: 'row', margin: { top: 6 } }}>
        <Btn label={r ? t('again') : t('start')} color="#C8281E" w={260} h={66} fs={26} on={startGame} />
        <Btn label={t('dojo')} icon="images/up_power.png" color="#B88A20" w={200} h={66} fs={20} on={() => (G.dojoOpen = true)} />
      </UiEntity>
      <Label value={G.inRing ? t('keys') : t('startHint')} fontSize={13} color={G.inRing ? DIM : GOLD} uiTransform={{ height: 18 }} />
    </UiEntity>
  )
}

function Dojo() {
  if (!G.dojoOpen || G.playing) return null
  const s = statsOf(G.ups)
  const val = [`${s.jump.toFixed(1)} m`, `${s.power.toFixed(1)} dmg`, `${(1 / s.cooldown).toFixed(1)}/s`, `x${s.guards}`, `${s.reach.toFixed(1)} m`]
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.45) }}>
      <UiEntity uiTransform={{ width: 900, flexDirection: 'column', alignItems: 'center', padding: { left: 20, right: 20, top: 14, bottom: 14 } }} uiBackground={MODAL}>
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
          <Icon src={`images/icon_sword_${tierOf(G.ups)}.png`} s={64} mr={10} />
          <Label value={`<b>${t('dojo')}</b>  ·  ${pick(SWORD_NAMES[tierOf(G.ups)])}`} fontSize={26} color={GOLD} uiTransform={{ height: 34 }} />
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', margin: { top: 8 } }}>
          {STATS.map((k, i) => {
            const lv = G.ups[k]
            const maxed = lv >= SKY.maxLevel
            const cost = upCost(lv)
            return (
              <UiEntity key={k} uiTransform={{ width: 166, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
                <Icon src={UP_ICON[i]} s={72} />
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
        <Btn label={t('close')} color="#3A4452" w={200} h={46} on={() => (G.dojoOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

// ───────────────────────── the fight HUD ─────────────────────────
function Hud() {
  if (!G.playing) return null
  const hearts = [0, 1, 2].map((i) => <Icon key={`h${i}`} src={i < G.hearts ? 'images/heart_full.png' : 'images/heart_empty.png'} s={46} mr={4} />)
  const dangerCol = G.danger > 0.75 ? RED : G.danger > 0.45 ? GOLD : GREEN
  const blink = Math.floor(Date.now() / 200) % 2 === 0
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%' }}>
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 10 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
        <UiEntity uiTransform={{ width: 460, flexDirection: 'column', alignItems: 'center', padding: 8 }} uiBackground={FRAME}>
          <Label value={`<b>${t('stageN', { n: G.stage })}</b>  ·  ${pick(BUILDING_NAMES[G.btype])}  ·  ${t('floorsLeft', { n: G.floorsLeft })}`} fontSize={17} color={GOLD} uiTransform={{ height: 24 }} />
          <Bar frac={G.floorHp} color={C('#FF8A3A')} h={12} />
        </UiEntity>
        {G.bannerT > 0 ? <Label value={`<b>${G.banner}</b>`} fontSize={28} color={GOLD} uiTransform={{ height: 36, margin: { top: 10 } }} /> : null}
      </UiEntity>
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: '30%', left: 16 }, width: 26, height: 260, flexDirection: 'column', justifyContent: 'flex-end', padding: 3 }} uiBackground={IMG('images/ui_track.png')}>
        <UiEntity uiTransform={{ width: '100%', height: `${Math.round(G.danger * 100)}%` }} uiBackground={{ color: dangerCol }} />
      </UiEntity>
      {G.danger > 0.8 && blink ? (
        <Label value="<b>!!</b>" fontSize={40} color={RED} uiTransform={{ positionType: 'absolute', position: { top: '24%', left: 12 }, width: 40, height: 44 }} />
      ) : null}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 14 }, width: '100%', flexDirection: 'row', justifyContent: 'center', alignItems: 'center' }}>
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center', padding: { left: 14, right: 14, top: 6, bottom: 6 } }} uiBackground={FRAME}>
          <Icon src="images/guard.png" s={40} mr={6} />
          <Bar frac={G.guards / Math.max(1, G.maxGuards)} color={C('#5AA8FF')} h={16} w={120} />
          <Label value={`${G.guards}`} fontSize={18} color={WHITE} uiTransform={{ width: 30, height: 24, margin: { left: 6, right: 14 } }} />
          {hearts}
          <Label value={`<b>${String(G.score).padStart(8, '0')}</b>`} fontSize={34} color={WHITE} uiTransform={{ width: 220, height: 42, margin: { left: 14 } }} />
          <Label value={`+${fmt(G.earned)} G`} fontSize={16} color={GOLD} uiTransform={{ width: 110, height: 24 }} />
        </UiEntity>
      </UiEntity>
      <UiEntity uiTransform={{ positionType: 'absolute', position: { bottom: 90, right: 22 }, flexDirection: 'column', alignItems: 'center' }}>
        <UiEntity
          uiTransform={{ width: 170, height: 120, margin: 4, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}
          uiBackground={BTN(C('#C8281E', 0.9))}
          onMouseDown={() => slash()}
        >
          <Icon src={`images/icon_sword_${tierOf(G.ups)}.png`} s={62} />
          <Label value={`<b>${t('slash')}  (E)</b>`} fontSize={18} color={WHITE} uiTransform={{ height: 24 }} />
        </UiEntity>
        <UiEntity
          uiTransform={{ width: 170, height: 76, margin: 4, flexDirection: 'row', alignItems: 'center', justifyContent: 'center' }}
          uiBackground={BTN(C(G.guarding ? '#2E8AE8' : '#1E4A7A', 0.9))}
          onMouseDown={() => setGuard(true)}
          onMouseUp={() => setGuard(false)}
          onMouseLeave={() => setGuard(false)}
        >
          <Icon src="images/guard.png" s={44} mr={6} />
          <Label value={`<b>${t('guard')}  (F)</b>`} fontSize={17} color={WHITE} uiTransform={{ height: 24 }} />
        </UiEntity>
        <Label value={t('keys')} fontSize={11} color={DIM} uiTransform={{ height: 16 }} />
      </UiEntity>
    </UiEntity>
  )
}
function Banner() {
  if (G.playing || G.bannerT <= 0 || G.langOpen || G.rulesOpen) return null
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 120 }, width: '100%', justifyContent: 'center' }}>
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
    <UiEntity uiTransform={{ width: 230, flexDirection: 'column', alignItems: 'center' }}>
      <UiEntity uiTransform={{ width: 180, height: 180 }} uiBackground={IMG(img)} />
      <Label value={`<b>${n}  ${title}</b>`} fontSize={22} color={GOLD} uiTransform={{ height: 28 }} />
      <Label value={sub} fontSize={14} color={WHITE} uiTransform={{ height: 20 }} />
    </UiEntity>
  )
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.45) }}>
      <UiEntity uiTransform={{ width: 800, flexDirection: 'column', alignItems: 'center', padding: { left: 24, right: 24, top: 18, bottom: 20 } }} uiBackground={MODAL}>
        <Label value={`<b>${t('title')}</b>`} fontSize={32} color={GOLD} uiTransform={{ height: 40 }} />
        <Label value={t('howtoSub')} fontSize={16} color={DIM} uiTransform={{ height: 22 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', margin: { top: 12 } }}>
          {step('images/howto_jump.png', '1', t('jump'), t('jumpSub'))}
          {step('images/howto_slash.png', '2', t('slash'), t('slashSub'))}
          {step('images/howto_guard.png', '3', t('guard'), t('guardSub'))}
        </UiEntity>
        <Btn label={t('play')} color="#C8281E" w={260} h={62} fs={26} on={() => (G.rulesOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

const Ui = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%', positionType: 'absolute' }}>
    <Hud />
    <Gold />
    <Lobby />
    <Banner />
    <Dojo />
    <HowTo />
    <LangPicker />
  </UiEntity>
)
export function setupUi() {
  ReactEcsRenderer.setUiRenderer(Ui)
}
