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
  title: ['WOW BUILDING BREAKER', 'WOW ROMPEEDIFICIOS', 'WOW ビル破壊', 'WOW 건물부수기', 'WOW 拆楼大师'],
  howtoSub: ['buildings fall from the sky — smash them before they land!', '¡los edificios caen del cielo — rómpelos antes de que aterricen!', '空からビルが落ちてくる — 着地する前に壊せ！', '하늘에서 건물이 떨어져요 — 땅에 닿기 전에 부수세요!', '楼从天而降 — 落地前把它拆掉！'],
  jump: ['JUMP', 'SALTA', 'ジャンプ', '점프', '跳跃'],
  jumpSub: ['SPACE — get under it', 'ESPACIO — ponte debajo', 'SPACE — 下に入れ', '스페이스 — 건물 밑으로', '空格 — 站到楼下'],
  slash: ['SLASH', 'CORTA', '斬る', '베기', '斩击'],
  slashSub: ['E — break the bottom floor', 'E — rompe el piso de abajo', 'E — 一番下の階を壊す', 'E — 맨 아래층을 부숴요', 'E — 劈碎最底层'],
  guard: ['GUARD', 'BLOQUEA', '防御', '막기', '格挡'],
  guardSub: ['F — push it back up', 'F — empújalo arriba', 'F — 押し返す', 'F — 위로 튕겨내요', 'F — 把楼顶回去'],
  play: ['PLAY', 'JUGAR', 'プレイ', '시작', '开始'],
  start: ['START', 'EMPEZAR', 'スタート', '시작', '开始'],
  again: ['PLAY AGAIN', 'OTRA VEZ', 'もう一度', '다시 하기', '再来一次'],
  dojo: ['DOJO', 'DOJO', '道場', '도장', '道场'],
  koYou: ['KNOCKED OUT by {n}!', '¡KO por {n}!', '{n} にやられた！', '{n} 에게 쓰러졌어요!', '被 {n} 击倒！'],
  koLost: ['−{g} gold to the winner', '−{g} oro para el ganador', '勝者に −{g} ゴールド', '승자에게 −{g} 골드', '输给对方 −{g} 金币'],
  koWin: ['KO! +{g} gold', '¡KO! +{g} oro', 'KO！ +{g} ゴールド', 'KO! +{g} 골드', 'KO！+{g} 金币'],
  koWin0: ['KO!', '¡KO!', 'KO！', 'KO!', 'KO！'],
  energy: ['ENERGY', 'ENERGÍA', '体力', '체력', '体力'],
  duelZone: ['DUEL ZONE · E / click near a ninja to strike · the loser drops 5 % of their gold', 'ZONA DE DUELO · E / clic cerca de un ninja · el perdedor suelta el 5 % de su oro', '決闘ゾーン · 忍者の近くで E / クリック · 負けるとゴールドの5%を失う', '결투 구역 · 닌자 옆에서 E / 클릭으로 공격 · 지면 골드 5% 뺏김', '决斗区 · 靠近忍者按 E / 点击攻击 · 输家失去5%金币'],
  safeRing: ['SAFE · the ring is for building breaking', 'SEGURO · el círculo es para romper edificios', '安全 · 円の中はビル壊し専用', '안전 · 원 안은 건물부수기 전용', '安全 · 圈内只能拆楼'],
  toRing: ['BUILDING BREAKER  {d} m', 'ROMPE-EDIFICIOS  {d} m', 'ビル壊し  {d} m', '건물부수기  {d} m', '拆楼  {d} 米'],
  wormShops: ['WORMHOLE → SHOP STREET', 'AGUJERO → CALLE DE TIENDAS', 'ワームホール → 商店街', '웜홀 → 상점가', '虫洞 → 商店街'],
  wormArena: ['WORMHOLE → ARENA', 'AGUJERO → ARENA', 'ワームホール → 闘技場', '웜홀 → 경기장', '虫洞 → 竞技场'],
  gold: ['GOLD', 'ORO', 'ゴールド', '골드', '金币'],
  goldShared: ['shared with WOW Nightswarm', 'compartido con WOW Nightswarm', 'WOW Nightswarmと共通', 'WOW Nightswarm과 공유', '与 WOW Nightswarm 共用'],
  guestSave: ['guest — connect a wallet to save', 'invitado — conecta una billetera', 'ゲスト — ウォレットで保存', '게스트 — 지갑을 연결하면 저장돼요', '游客 — 连接钱包以保存'],
  guest: ['connect a wallet to save upgrades', 'conecta una billetera para mejorar', 'ウォレット接続で強化を保存', '지갑을 연결해야 강화가 저장돼요', '连接钱包才能保存升级'],
  upgrade: ['UPGRADE', 'MEJORAR', '強化', '강화', '升级'],
  max: ['MAX', 'MÁX', 'MAX', 'MAX', '满级'],
  best: ['best stage {n}', 'mejor fase {n}', '最高ステージ {n}', '최고 스테이지 {n}', '最高关卡 {n}'],
  ranks: ['BREAKERS', 'ROMPEDORES', 'ランキング', '랭킹', '排行榜'],
  stageN: ['STAGE {n}', 'FASE {n}', 'ステージ {n}', '스테이지 {n}', '第 {n} 关'],
  floorsLeft: ['{n} floors left', 'quedan {n} pisos', '残り {n} 階', '{n}층 남음', '剩 {n} 层'],
  incoming: ['INCOMING!', '¡CUIDADO!', '来るぞ！', '떨어진다!', '来了！'],
  cleared: ['DEMOLISHED!  +{g} gold', '¡DEMOLIDO!  +{g} oro', '完全破壊！  +{g}', '완파!  +{g} 골드', '彻底拆除！ +{g} 金币'],
  landed: ['IT LANDED!  -1 ♥', '¡ATERRIZÓ!  -1 ♥', '着地された！ -1 ♥', '땅에 닿았다!  -1 ♥', '落地了！ -1 ♥'],
  guarded: ['GUARD!', '¡BLOQUEO!', 'ガード！', '막았다!', '挡住了！'],
  noGuard: ['no guard left', 'sin bloqueos', 'ガードなし', '막기 없음', '没有格挡了'],
  over: ['GAME OVER', 'FIN DEL JUEGO', 'ゲームオーバー', '게임 오버', '游戏结束'],
  resStage: ['stage {n}', 'fase {n}', 'ステージ {n}', '스테이지 {n}', '第 {n} 关'],
  resFloors: ['{n} floors smashed', '{n} pisos rotos', '{n} 階破壊', '{n}층 부숨', '拆了 {n} 层'],
  resGold: ['+{g} gold', '+{g} oro', '+{g} ゴールド', '+{g} 골드', '+{g} 金币'],
  evolved: ['YOUR SWORD EVOLVED!', '¡TU ESPADA EVOLUCIONÓ!', '剣が進化した！', '칼이 진화했어요!', '你的剑进化了！'],
  keys: ['SPACE jump · E slash · F guard', 'ESPACIO saltar · E cortar · F bloquear', 'SPACE ジャンプ・E 斬る・F 防御', '스페이스 점프 · E 베기 · F 막기', '空格 跳 · E 斩 · F 挡'],
  startHint: ['stand in the ring, then START', 'ponte en el círculo y EMPEZAR', '円の中でスタート', '원 안에 서서 시작', '站进圆圈再开始'],
  close: ['CLOSE', 'CERRAR', '閉じる', '닫기', '关闭'],
  shop: ['WEAPON SHOP', 'TIENDA DE ARMAS', '武器屋', '무기 상점', '武器商店'],
  buy: ['BUY', 'COMPRAR', '購入', '구매', '购买'],
  owned: ['OWNED', 'TUYA', '所持', '보유', '已拥有'],
  equipped: ['IN HAND', 'EN MANO', '装備中', '장착 중', '装备中'],
  locked: ['buy the one before first', 'compra la anterior primero', '前の刀を先に', '앞의 칼부터 사세요', '先买前一把'],
  newSword: ['NEW WEAPON!', '¡NUEVA ARMA!', '新しい武器！', '새 무기 획득!', '新武器到手！'],
  dmg: ['power', 'poder', '威力', '파워', '威力'],
  shopSub: ['better swords break tougher buildings · gold grows with the stage', 'mejores espadas rompen edificios más duros · el oro crece con la fase', '強い刀ほど硬いビルを壊せる・ステージが上がるほど金も増える', '좋은 칼일수록 단단한 건물을 부숴요 · 스테이지가 오를수록 골드도 늘어요', '剑越好越能拆硬楼 · 关卡越高金币越多'],
  hGoRing: ['GO UNDER THE BUILDING ↓  (into the red ring)', 'PONTE DEBAJO DEL EDIFICIO ↓  (círculo rojo)', 'ビルの下へ ↓  (赤い円の中)', '건물 밑으로 가요 ↓  (빨간 원 안)', '到楼下去 ↓（红圈里）'],
  hWait: ['GET READY…  it is coming down', 'PREPÁRATE…  ya baja', '構えて… 落ちてくる', '준비…  내려오고 있어요', '准备… 楼在下降'],
  hJump: ['JUMP (SPACE) + SLASH (E)!', '¡SALTA (ESPACIO) + CORTA (E)!', 'ジャンプ(SPACE)＋斬る(E)！', '점프(스페이스) + 베기(E)!', '跳(空格)+斩(E)！'],
  hSlash: ['SLASH NOW! (E)', '¡CORTA YA! (E)', '今だ、斬れ！(E)', '지금 베요! (E)', '快斩！(E)'],
  hGuard: ['GUARD NOW! (F)', '¡BLOQUEA YA! (F)', 'ガード！(F)', '지금 막아요! (F)', '快挡！(F)'],
  map: ['MAP', 'MAPA', 'マップ', '지도', '地图'],
  you: ['YOU', 'TÚ', 'あなた', '나', '你'],
  score: ['SCORE', 'PUNTOS', 'スコア', '점수', '分数']
}
export const SWORD_NAMES: Row[] = [
  ['Bokken', 'Bokken', '木刀', '목검', '木刀'],
  ['Frying Pan', 'Sartén', 'フライパン', '프라이팬', '平底锅'],
  ['Poop on a Stick', 'Caca en un Palo', 'うんち棒', '똥 막대기', '便便棒'],
  ['Giant Fork', 'Tenedor Gigante', '巨大フォーク', '거대 포크', '巨型叉子'],
  ['Baseball Bat', 'Bate de Béisbol', '野球バット', '야구 방망이', '棒球棒'],
  ['Frozen Tuna', 'Atún Congelado', '冷凍マグロ', '냉동 참치', '冷冻金枪鱼'],
  ['Steel Katana', 'Katana de Acero', '鋼の刀', '강철 카타나', '钢之武士刀'],
  ['Spiked Club', 'Garrote con Púas', 'トゲこん棒', '가시 몽둥이', '狼牙棒'],
  ['Squeaky Hammer', 'Martillo de Juguete', 'ピコピコハンマー', '뿅망치', '玩具锤'],
  ['Sledgehammer', 'Mazo', '大ハンマー', '해머', '大锤'],
  ['Giant Lollipop', 'Piruleta Gigante', '巨大キャンディ', '거대 막대사탕', '巨型棒棒糖'],
  ['Frost Brand', 'Marca de Escarcha', '氷結の剣', '서리의 검', '霜之剑'],
  ['Sword of Fire', 'Espada de Fuego', '炎の剣', '불의 검', '火焰之剑'],
  ['Giant Green Fist', 'Puño Verde Gigante', '緑の巨人の拳', '초록 거인 주먹', '绿巨拳'],
  ['Spiked Mace', 'Maza con Púas', 'トゲ鉄球', '가시 철퇴', '刺锤'],
  ['Shadow Katana', 'Katana Sombría', '影の刀', '그림자 카타나', '暗影武士刀'],
  ['Plasma Blade', 'Hoja de Plasma', 'プラズマブレード', '플라즈마 블레이드', '等离子刃'],
  ['Lightning Bolt', 'Rayo', '稲妻', '번개 볼트', '闪电'],
  ['Thunder Hammer', 'Martillo del Trueno', '雷神の槌', '천둥 망치', '雷霆之锤'],
  ['100 m Pencil', 'Lápiz de 100 m', '100メートル鉛筆', '100미터 연필', '100米铅笔'],
  ['Dragon Fang', 'Colmillo de Dragón', '竜の牙', '용의 송곳니', '龙牙'],
  ['Golden Scythe', 'Guadaña Dorada', '黄金の大鎌', '황금 낫', '黄金镰刀'],
  ['Heaven Splitter', 'Partecielos', '天割り', '하늘 가르개', '裂天'],
  ['Legend of WOW', 'Leyenda de WOW', 'WOWの伝説', 'WOW의 전설', 'WOW传说'],
  ['Blazing Dragon Tail', 'Cola de Dragón Ardiente', '燃える竜の尾', '불타는 용의 꼬리', '燃烧龙尾']
]
export const BUILDING_NAMES: Row[] = [
  ['Pagoda', 'Pagoda', '五重塔', '오층탑', '五重塔'],
  ['Apartment', 'Apartamentos', 'マンション', '아파트', '公寓'],
  ['Office Tower', 'Torre de Oficinas', 'オフィスビル', '오피스 빌딩', '写字楼'],
  ['Castle Keep', 'Torre del Castillo', '天守閣', '성 망루', '城堡主楼'],
  ['Clock Tower', 'Torre del Reloj', '時計塔', '시계탑', '钟楼']
]
const IDX: Record<Lang, number> = { en: 0, es: 1, ja: 2, ko: 3, zh: 4 }
export const pick = (r: Row) => r[IDX[LANG]] ?? r[0]
export function t(key: string, vars: Record<string, string | number> = {}) {
  const r = D[key]
  let s = r ? pick(r) : key
  for (const k in vars) s = s.split(`{${k}}`).join(String(vars[k]))
  return s
}
