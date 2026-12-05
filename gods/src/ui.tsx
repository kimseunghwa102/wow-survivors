// Picture-first, touch-friendly UI in 5 languages: language → three pictures → the ring (START / SWORD SHOP) → the fight HUD.
import ReactEcs, { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'
import { Color4 } from '@dcl/sdk/math'
import { G, startGame, buySword, slash, setGuard } from './game'
import { swordPrice, swordStats, fmt, BB } from './defs'
import { LANGS, setLang, t, pick, SWORD_NAMES, BUILDING_NAMES } from './i18n'
import { LAYOUT } from './layout'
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
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 300, right: 14 }, width: 250, flexDirection: 'column' }}>
      <UiEntity uiTransform={{ width: 250, height: 84, flexDirection: 'row', alignItems: 'center', padding: { left: 12, right: 12 } }} uiBackground={nine('images/gold_panel.png', 0.3)}>
        <Icon src="images/coin.png" s={48} />
        <UiEntity uiTransform={{ flexDirection: 'column', margin: { left: 10 }, flexGrow: 1 }}>
          <Label value={`<b>${t('gold')}</b>`} fontSize={12} color={C('#E8C670')} uiTransform={{ height: 14 }} textAlign="middle-left" />
          <Label value={G.online ? `<b>${Math.floor(G.bank + (G.playing ? G.earned : 0)).toLocaleString()}</b>` : '<b>···</b>'} fontSize={26} color={GOLD} uiTransform={{ height: 32 }} textAlign="middle-left" />
          {G.guest ? <Label value={t('guestSave')} fontSize={10} color={DIM} uiTransform={{ height: 14 }} textAlign="middle-left" /> : null}
        </UiEntity>
      </UiEntity>
      {!G.playing && G.top.length ? (
        <UiEntity uiTransform={{ width: 250, flexDirection: 'column', margin: { top: 6 }, padding: { left: 12, right: 12, top: 6, bottom: 8 } }} uiBackground={FRAME}>
          <Label value={`<b>${t('ranks')}</b>`} fontSize={13} color={GOLD} uiTransform={{ height: 18 }} />
          {G.top.slice(0, 6).map((x, i) => (
            <UiEntity key={`a${i}`} uiTransform={{ width: '100%', height: 18, flexDirection: 'row', justifyContent: 'space-between' }}>
              <Label value={`${i + 1}. ${x.n.slice(0, 14)}`} fontSize={12} color={i === 0 ? GOLD : WHITE} textAlign="middle-left" uiTransform={{ height: 18 }} />
              <Label value={t('stageN', { n: x.stage })} fontSize={12} color={DIM} textAlign="middle-right" uiTransform={{ height: 18 }} />
            </UiEntity>
          ))}
        </UiEntity>
      ) : null}
    </UiEntity>
  )
}

// ───────────────────────── in the ring, between rounds ─────────────────────────
function Lobby() {
  if (G.playing || G.langOpen || G.rulesOpen || G.shopOpen) return null
  const k = G.sword
  const next = k + 1 < BB.swords ? k + 1 : -1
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
      <UiEntity uiTransform={{ width: 540, flexDirection: 'row', alignItems: 'center', padding: 10 }} uiBackground={FRAME}>
        <Icon src={`images/icon_sword_${k}.png`} s={88} mr={12} />
        <UiEntity uiTransform={{ flexDirection: 'column', flexGrow: 1 }}>
          <Label value={`<b>${pick(SWORD_NAMES[k])}</b>   ${t('dmg')} ${fmt(swordStats(k).power * 10)}`} fontSize={20} color={WHITE} uiTransform={{ height: 26 }} textAlign="middle-left" />
          {next > 0 ? (
            <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
              <Bar frac={G.bank / swordPrice(next)} color={GOLD} h={12} w={190} />
              <Icon src={`images/icon_sword_${next}.png`} s={34} ml={6} />
              <Label value={`${fmt(swordPrice(next))} G`} fontSize={13} color={GOLD} uiTransform={{ height: 18, margin: { left: 4 } }} />
            </UiEntity>
          ) : null}
          <Label value={t('best', { n: G.best })} fontSize={13} color={DIM} uiTransform={{ height: 18 }} textAlign="middle-left" />
        </UiEntity>
      </UiEntity>
      <UiEntity uiTransform={{ flexDirection: 'row', margin: { top: 6 } }}>
        <Btn label={r ? t('again') : t('start')} color="#C8281E" w={260} h={66} fs={26} on={startGame} />
        <Btn label={t('shop')} icon={`images/icon_sword_${Math.min(BB.swords - 1, k + 1)}.png`} color="#B88A20" w={240} h={66} fs={18} on={() => (G.shopOpen = true)} />
      </UiEntity>
      <Label value={G.inRing ? t('keys') : t('startHint')} fontSize={13} color={G.inRing ? DIM : GOLD} uiTransform={{ height: 18 }} />
    </UiEntity>
  )
}

function Shop() {
  if (!G.shopOpen || G.playing) return null
  const cards: any[] = []
  for (let k = 1; k < BB.swords; k++) {
    const owned = k <= G.sword
    const nextOne = k === G.sword + 1
    const price = swordPrice(k)
    const can = nextOne && G.bank >= price && !G.busy
    cards.push(
      <UiEntity key={`s${k}`} uiTransform={{ width: 138, height: 128, margin: 3, flexDirection: 'column', alignItems: 'center', padding: 4 }} uiBackground={nine(nextOne ? 'images/gold_panel.png' : 'images/ui_panel.png', 0.3)}>
        <UiEntity uiTransform={{ width: 54, height: 54 }} uiBackground={{ ...IMG(`images/icon_sword_${k}.png`), color: owned || nextOne ? WHITE : C('#FFFFFF', 0.35) }} />
        <Label value={`<b>${k}. ${pick(SWORD_NAMES[k])}</b>`} fontSize={12} color={owned ? GREEN : WHITE} uiTransform={{ height: 16 }} />
        <Label value={`${t('dmg')} ${fmt(swordStats(k).power * 10)}`} fontSize={11} color={DIM} uiTransform={{ height: 14 }} />
        {owned ? (
          <Label value={`<b>${k === G.sword ? t('equipped') : t('owned')}</b>`} fontSize={14} color={GREEN} uiTransform={{ height: 30 }} />
        ) : nextOne ? (
          <Btn label={t('buy')} sub={`${fmt(price)} G`} color="#C8281E" w={140} h={44} fs={14} off={!can} on={() => buySword(k)} />
        ) : (
          <Label value={`${fmt(price)} G`} fontSize={14} color={C('#FFC94A', 0.5)} uiTransform={{ height: 30 }} />
        )}
      </UiEntity>
    )
  }
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', justifyContent: 'center', alignItems: 'center' }} uiBackground={{ color: C('#000000', 0.5) }}>
      <UiEntity uiTransform={{ width: 900, flexDirection: 'column', alignItems: 'center', padding: { left: 14, right: 14, top: 12, bottom: 12 } }} uiBackground={MODAL}>
        <UiEntity uiTransform={{ flexDirection: 'row', alignItems: 'center' }}>
          <Icon src={`images/icon_sword_${G.sword}.png`} s={56} mr={10} />
          <Label value={`<b>${t('shop')}</b>   ·   ${t('gold')} <b>${Math.floor(G.bank).toLocaleString()}</b>`} fontSize={24} color={GOLD} uiTransform={{ height: 32 }} />
        </UiEntity>
        <Label value={t('shopSub')} fontSize={13} color={DIM} uiTransform={{ height: 18 }} />
        <UiEntity uiTransform={{ width: '100%', flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', margin: { top: 6 } }}>{cards}</UiEntity>
        {G.msg ? <Label value={G.msg} fontSize={13} color={RED} uiTransform={{ height: 18 }} /> : null}
        <Btn label={t('close')} color="#3A4452" w={200} h={44} on={() => (G.shopOpen = false)} />
      </UiEntity>
    </UiEntity>
  )
}

/** top right: the estate from above, you (white/red) and everyone else (blue), the arena pulsing when a building falls */
function MiniMap() {
  if (G.langOpen) return null
  const W = 176
  const H = Math.round((W * 112) / 80)
  const px = (x: number) => (x / 80) * W
  const pz = (z: number) => ((80 - z) / 112) * H
  const dot = (key: string, x: number, z: number, s: number, c: Color4) => (
    <UiEntity key={key} uiTransform={{ positionType: 'absolute', position: { left: px(x) - s / 2, top: pz(z) - s / 2 }, width: s, height: s }} uiBackground={{ color: c }} />
  )
  const blink = Math.floor(Date.now() / 300) % 2 === 0
  const [ax, az] = LAYOUT.arena
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 12, right: 14 }, width: W + 12, height: H + 30, flexDirection: 'column', alignItems: 'center', padding: 6 }} uiBackground={FRAME}>
      <UiEntity uiTransform={{ width: W, height: H }} uiBackground={IMG('images/minimap.png')}>
        {G.playing && blink ? dot('arena', ax, az, 26, C('#FF3A2A', 0.55)) : null}
        {G.others.slice(0, 20).map((o, i) => dot(`o${i}`, o.x, o.z, 8, C('#5AB8FF')))}
        {dot('me', G.me.x, G.me.z, 12, C('#FFFFFF'))}
        {dot('me2', G.me.x, G.me.z, 6, C('#FF3A2A'))}
      </UiEntity>
      <Label value={`<b>${t('map')}</b>  ·  ${t('you')} ●`} fontSize={11} color={DIM} uiTransform={{ height: 16 }} />
    </UiEntity>
  )
}

/** a big, plain instruction in the middle of the screen */
function Hint() {
  if (!G.playing || !G.hint) return null
  const msg = { goRing: t('hGoRing'), wait: t('hWait'), jump: t('hJump'), slash: t('hSlash'), guard: t('hGuard') }[G.hint]
  const col = G.hint === 'slash' ? C('#FF5A3A') : G.hint === 'guard' ? C('#5AB8FF') : G.hint === 'jump' ? GOLD : WHITE
  const pulse = G.hint === 'slash' || G.hint === 'guard' ? (Math.floor(Date.now() / 160) % 2 === 0 ? 1 : 0.75) : 1
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: '58%' }, width: '100%', justifyContent: 'center' }}>
      <UiEntity uiTransform={{ padding: { left: 24, right: 24, top: 8, bottom: 8 } }} uiBackground={{ color: C('#000000', 0.45) }}>
        <Label value={`<b>${msg}</b>`} fontSize={G.hint === 'wait' ? 20 : 30} color={Color4.create(col.r, col.g, col.b, pulse)} uiTransform={{ height: 40 }} />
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
          uiBackground={BTN(C(G.hint === 'slash' || G.hint === 'jump' ? '#FF5A2A' : '#8A2A22', 0.95))}
          onMouseDown={() => slash()}
        >
          <Icon src={`images/icon_sword_${G.sword}.png`} s={62} />
          <Label value={`<b>${t('slash')}  (E)</b>`} fontSize={18} color={WHITE} uiTransform={{ height: 24 }} />
        </UiEntity>
        <UiEntity
          uiTransform={{ width: 170, height: 76, margin: 4, flexDirection: 'row', alignItems: 'center', justifyContent: 'center' }}
          uiBackground={BTN(C(G.guarding ? '#2E8AE8' : G.hint === 'guard' ? '#3A9AFF' : '#1E4A7A', 0.9))}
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

// ───────────────────────── outside the ring: duel energy, the way to the ring, KO toasts ─────────────────────────
function Outside() {
  if (G.playing || G.langOpen || G.rulesOpen) return null
  const hpCol = G.hp > 50 ? GREEN : G.hp > 25 ? GOLD : RED
  return (
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%' }}>
      {G.guideDir >= 0 ? (
        <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 70 }, width: '100%', flexDirection: 'column', alignItems: 'center' }}>
          <UiEntity uiTransform={{ width: 92, height: 92 }} uiBackground={IMG(`images/arrow_${G.guideDir}.png`)} />
          <UiEntity uiTransform={{ padding: { left: 14, right: 14, top: 2, bottom: 2 } }} uiBackground={{ color: C('#000000', 0.5) }}>
            <Label value={`<b>${t('toRing', { d: G.guideDist })}</b>`} fontSize={20} color={GOLD} uiTransform={{ height: 28 }} />
          </UiEntity>
        </UiEntity>
      ) : null}
      <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 312, right: 10 }, width: 300, flexDirection: 'column', alignItems: 'center' }}>
        {!G.inRing ? (
          <UiEntity uiTransform={{ width: 300, flexDirection: 'column', alignItems: 'center', padding: 6 }} uiBackground={{ color: C(G.hpFlash > 0 ? '#5A0000' : '#000000', 0.55) }}>
            <Label value={`<b>${t('energy')}</b>  ${Math.round(G.hp)}`} fontSize={15} color={WHITE} uiTransform={{ height: 20 }} />
            <Bar frac={G.hp / 100} color={hpCol} h={14} />
            <Label value={t('duelZone')} fontSize={11} color={DIM} uiTransform={{ height: 30, width: 288 }} textWrap="wrap" />
          </UiEntity>
        ) : (
          <Label value={t('safeRing')} fontSize={14} color={GREEN} uiTransform={{ height: 20 }} />
        )}
      </UiEntity>
      {G.toastT > 0 ? (
        <UiEntity uiTransform={{ positionType: 'absolute', position: { top: '38%' }, width: '100%', justifyContent: 'center' }}>
          <UiEntity uiTransform={{ padding: { left: 24, right: 24, top: 8, bottom: 8 } }} uiBackground={{ color: C('#000000', 0.6) }}>
            <Label value={`<b>${G.toast}</b>`} fontSize={30} color={GOLD} uiTransform={{ height: 40 }} />
          </UiEntity>
        </UiEntity>
      ) : null}
    </UiEntity>
  )
}

const Ui = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%', positionType: 'absolute' }}>
    <Hud />
    <Hint />
    <Outside />
    <MiniMap />
    <Gold />
    <Lobby />
    <Banner />
    <Shop />
    <HowTo />
    <LangPicker />
  </UiEntity>
)
export function setupUi() {
  ReactEcsRenderer.setUiRenderer(Ui)
}
