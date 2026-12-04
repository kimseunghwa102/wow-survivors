// Five languages, picked on arrival. t('key', { n: 3 }) fills {n}.
export type Lang = 'en' | 'es' | 'ja' | 'ko' | 'zh'
export const LANGS: { id: Lang; name: string }[] = [
  { id: 'en', name: 'English' },
  { id: 'es', name: 'Español' },
  { id: 'ja', name: '日本語' },
  { id: 'ko', name: '한국어' },
  { id: 'zh', name: '中文' }
]
let LANG: Lang = 'en'
export const lang = () => LANG
const listeners: (() => void)[] = []
export function onLang(fn: () => void) {
  listeners.push(fn)
}
export function setLang(l: Lang) {
  LANG = l
  for (const f of listeners) f()
}

type Row = [string, string, string, string, string] // en es ja ko zh
const D: Record<string, Row> = {
  title: ['WOW SKY ACES', 'WOW SKY ACES', 'WOW スカイエース', 'WOW 스카이 에이스', 'WOW 天空王牌'],
  howtoSub: ['shoot down the AI fighters · upgrade your plane', 'derriba cazas IA · mejora tu avión', 'AI戦闘機を撃墜・機体を強化', 'AI 전투기를 격추하고 · 비행기를 강화하세요', '击落AI战机 · 升级你的飞机'],
  steer: ['STEER', 'DIRIGE', '操縦', '조종', '驾驶'],
  steerSub: ['A/D bank · W/S pitch', 'A/D inclinar · W/S cabeceo', 'A/Dバンク・W/Sピッチ', 'A/D 기울기 · W/S 기수', 'A/D 倾斜 · W/S 俯仰'],
  fire: ['AUTO GUNS', 'DISPARO AUTO', '自動射撃', '자동 기관총', '自动射击'],
  fireSub: ['enemy in the sight = fire', 'enemigo en la mira = fuego', '照準に入れば撃つ', '조준원에 들어오면 발사', '敌人进入准星即开火'],
  lock: ['LOCK + MISSILE', 'FIJA + MISIL', 'ロック+ミサイル', '락온 + 미사일', '锁定 + 导弹'],
  lockSub: ['red box = press MISSILE (E)', 'cuadro rojo = MISIL (E)', '赤い枠でミサイル(E)', '빨간 박스 = 미사일 (E)', '红框 = 按导弹 (E)'],
  play: ['PLAY', 'JUGAR', 'プレイ', '시작', '开始'],
  fly: ['FLY', 'VOLAR', '発進', '이륙', '起飞'],
  padSign: ['FLY - click the jet', 'VOLAR - toca el avión', '発進 - 機体をクリック', '이륙 - 비행기를 클릭', '起飞 - 点击飞机'],
  portal: ['RETURN TO WOW NIGHTSWARM', 'VOLVER A WOW NIGHTSWARM', 'WOW Nightswarmへ戻る', 'WOW Nightswarm으로 돌아가기', '返回 WOW Nightswarm'],
  gold: ['GOLD', 'ORO', 'ゴールド', '골드', '金币'],
  goldShared: ['shared with WOW Nightswarm', 'compartido con WOW Nightswarm', 'WOW Nightswarmと共通', 'WOW Nightswarm과 공유', '与 WOW Nightswarm 共享'],
  guestSave: ['guest — connect a wallet to save', 'invitado — conecta una billetera', 'ゲスト — ウォレットで保存', '게스트 — 지갑 연결 시 저장', '游客 — 连接钱包以保存'],
  guest: ['connect a wallet to save upgrades', 'conecta una billetera para mejorar', 'ウォレット接続で強化を保存', '지갑을 연결해야 강화가 저장돼요', '连接钱包才能保存升级'],
  hangar: ['HANGAR', 'HANGAR', 'ハンガー', '격납고', '机库'],
  upgrade: ['UPGRADE', 'MEJORAR', '強化', '강화', '升级'],
  max: ['MAX', 'MÁX', 'MAX', 'MAX', '满级'],
  best: ['best wave {n}', 'mejor oleada {n}', '最高ウェーブ {n}', '최고 웨이브 {n}', '最高波次 {n}'],
  aces: ['ACES', 'ASES', 'エース', '에이스 랭킹', '王牌榜'],
  waveN: ['WAVE {n}', 'OLEADA {n}', 'ウェーブ {n}', '웨이브 {n}', '第 {n} 波'],
  bossWave: ['WAVE {n} — BOMBER!', 'OLEADA {n} — ¡BOMBARDERO!', 'ウェーブ {n} — 爆撃機！', '웨이브 {n} — 폭격기 등장!', '第 {n} 波 — 轰炸机！'],
  waveClear: ['WAVE CLEAR  +{g} gold', 'OLEADA SUPERADA  +{g} oro', 'ウェーブクリア  +{g}', '웨이브 클리어  +{g} 골드', '本波完成  +{g} 金币'],
  shotDown: ['SHOT DOWN!', '¡DERRIBADO!', '撃墜された！', '격추당했어요!', '被击落了！'],
  evolved: ['YOUR PLANE EVOLVED!', '¡TU AVIÓN EVOLUCIONÓ!', '機体が進化した！', '비행기가 진화했어요!', '你的飞机进化了！'],
  locked: ['LOCKED — MISSILE!', 'FIJADO — ¡MISIL!', 'ロック — ミサイル！', '락온 — 미사일 발사!', '已锁定 — 发射导弹！'],
  missile: ['MISSILE', 'MISIL', 'ミサイル', '미사일', '导弹'],
  boost: ['BOOST', 'TURBO', 'ブースト', '부스트', '加速'],
  land: ['LAND', 'ATERRIZAR', '着陸', '착륙', '降落'],
  enemies: ['enemies {n}', 'enemigos {n}', '敵 {n}', '적 {n}', '敌人 {n}'],
  edge: ['TURN BACK', 'DA LA VUELTA', '引き返せ', '돌아가세요', '掉头'],
  ceil: ['TOO HIGH', 'DEMASIADO ALTO', '高すぎる', '너무 높아요', '太高了'],
  low: ['PULL UP!', '¡SUBE!', '機首を上げろ！', '기수를 올려요!', '拉起！'],
  report: ['MISSION REPORT', 'INFORME', '戦果報告', '전투 결과', '战报'],
  resWave: ['wave {n}', 'oleada {n}', 'ウェーブ {n}', '웨이브 {n}', '第 {n} 波'],
  resKills: ['{n} kills', '{n} derribos', '{n} 機撃墜', '{n}대 격추', '击落 {n}'],
  resGold: ['+{g} gold', '+{g} oro', '+{g} ゴールド', '+{g} 골드', '+{g} 金币'],
  again: ['FLY AGAIN', 'VOLAR OTRA VEZ', 'もう一度', '다시 이륙', '再次起飞'],
  wingman: ['WINGMAN x1.25 gold', 'COMPAÑERO x1,25 oro', '僚機 x1.25', '윙맨 보너스 x1.25', '僚机 x1.25 金币'],
  keys: ['A/D bank · W/S pitch · E missile · SPACE boost', 'A/D inclinar · W/S cabeceo · E misil · ESPACIO turbo', 'A/Dバンク W/Sピッチ E=ミサイル SPACE=ブースト', 'A/D 기울기 · W/S 기수 · E 미사일 · 스페이스 부스트', 'A/D倾斜 W/S俯仰 E导弹 空格加速'],
  takeoffHint: ['click the jet or press E to take off', 'toca el avión o pulsa E', '機体をクリックかEで発進', '비행기를 클릭하거나 E로 이륙', '点击飞机或按E起飞'],
  close: ['CLOSE', 'CERRAR', '閉じる', '닫기', '关闭'],
  nextPlane: ['next plane at {n} upgrades', 'siguiente avión: {n} mejoras', '次の機体まで 強化{n}', '다음 비행기: 강화 {n}회', '下一架：升级 {n} 次']
}
export const STAT_NAMES: Row[] = [
  ['ENGINE', 'MOTOR', 'エンジン', '엔진', '引擎'],
  ['GUNS', 'CAÑONES', '機関砲', '기관총', '机炮'],
  ['MISSILES', 'MISILES', 'ミサイル', '미사일', '导弹'],
  ['ARMOR', 'BLINDAJE', '装甲', '장갑', '装甲'],
  ['LOCK-ON', 'FIJACIÓN', 'ロックオン', '락온', '锁定']
]
export const STAT_DESC: Row[] = [
  ['faster · tighter turns', 'más rápido · giros cerrados', '速く・小回り', '더 빠르게 · 더 날카롭게', '更快 · 转弯更灵活'],
  ['more damage · longer range', 'más daño · más alcance', '威力・射程アップ', '데미지·사거리 증가', '伤害 · 射程提升'],
  ['more missiles · faster reload', 'más misiles · recarga rápida', '弾数・装填速度アップ', '미사일 수·재장전 속도', '导弹数 · 装填更快'],
  ['more HP', 'más vida', '耐久アップ', '체력 증가', '生命值提升'],
  ['locks faster · wider', 'fija antes · más amplio', '速く・広くロック', '더 빠르고 넓게 락온', '锁定更快 · 更广']
]
export const PLANE_NAMES: Row[] = [
  ['Sparrow', 'Gorrión', 'スパロー', '스패로우', '麻雀'],
  ['Falcon', 'Halcón', 'ファルコン', '팔콘', '猎鹰'],
  ['Raptor', 'Raptor', 'ラプター', '랩터', '猛禽'],
  ['Phantom', 'Fantasma', 'ファントム', '팬텀', '幻影'],
  ['Sky God', 'Dios del Cielo', 'スカイゴッド', '스카이 갓', '天空之神']
]
const IDX: Record<Lang, number> = { en: 0, es: 1, ja: 2, ko: 3, zh: 4 }
export const pick = (r: Row) => r[IDX[LANG]] ?? r[0]
export function t(key: string, vars: Record<string, string | number> = {}) {
  const r = D[key]
  let s = r ? pick(r) : key
  for (const k in vars) s = s.split(`{${k}}`).join(String(vars[k]))
  return s
}
