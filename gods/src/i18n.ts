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
  pickLang: ['Choose your language', 'Elige tu idioma', '言語を選んでください', '언어를 선택하세요', '选择语言'],
  place: ['SKY VILLAGE', 'ALDEA DEL CIELO', '天空の村', '하늘 마을', '天空之村'],
  howtoSub: ['only {n} ledges in the stone forest — get yours!', '¡solo {n} terrazas en el bosque de piedra — consigue la tuya!', '石の森に土地は{n}区画だけ — 早い者勝ち！', '돌기둥 숲에 집터는 단 {n}개 — 먼저 차지하세요!', '石林中只有{n}块地 — 快来抢！'],
  mine: ['MINE', 'MINA', '掘る', '채굴', '挖矿'],
  mineSub: ['tap a gold rock', 'toca una roca de oro', '金の岩をタップ', '금 바위를 탭', '点击金矿石'],
  climb: ['CLIMB', 'ESCALA', '登る', '등반', '攀登'],
  climbSub: ['jump up the stone pillars', 'salta por los pilares', '石の柱をジャンプで登る', '돌기둥을 점프로 올라가요', '跳上石柱'],
  home: ['HOME', 'HOGAR', '家', '내 집', '家园'],
  homeSub: ['ore → gold · build it up', 'mineral → oro · mejórala', '鉱石→ゴールド・家を強化', '광석 → 골드 · 집 업그레이드', '矿石→金币 · 升级房子'],
  howtoFoot: ['visit daily or it crumbles · 1 raid a day · defend with traps', 'visítala a diario o se derrumba · 1 asalto al día · defiéndela', '毎日帰らないと崩れる・1日1回襲撃できる・罠で守ろう', '매일 안 오면 무너져요 · 하루 1번 습격 · 함정으로 방어', '每天回家否则会倒塌 · 每天可袭击1次 · 用陷阱防守'],
  play: ['PLAY', 'JUGAR', 'プレイ', '시작', '开始'],
  gold: ['GOLD', 'ORO', 'ゴールド', '골드', '金币'],
  goldShared: ['shared with WOW Nightswarm', 'compartido con WOW Nightswarm', 'WOW Nightswarmと共通', 'WOW Nightswarm과 공유', '与 WOW Nightswarm 共享'],
  guestSave: ['guest — connect a wallet to save', 'invitado — conecta una billetera', 'ゲスト — ウォレットで保存', '게스트 — 지갑 연결 시 저장', '游客 — 连接钱包以保存'],
  finest: ['FINEST HOMES', 'MEJORES CASAS', '豪邸ランキング', '최고의 집', '豪宅排行'],
  homes: ['{n} / {t} homes', '{n} / {t} casas', '{n} / {t} 軒', '{n} / {t} 채', '{n} / {t} 栋'],
  goal: ['NEXT GOAL', 'SIGUIENTE META', '次の目標', '다음 목표', '下一个目标'],
  goalClaim: ['claim a free ledge', 'reclama una terraza gratis', '無料の土地を手に入れる', '무료 집터 차지하기', '占领一块免费地'],
  goalMax: ['Temple of the Gods built!', '¡Templo de los Dioses construido!', '神々の神殿 完成！', '신들의 신전 완성!', '众神神殿已建成！'],
  noHome: ['no home yet — climb a pillar and claim a ledge', 'sin casa — escala un pilar y reclama una terraza', 'まだ家がない — 柱を登って土地を取ろう', '아직 집이 없어요 — 기둥을 올라 집터를 차지하세요', '还没有家 — 爬上石柱占领一块地'],
  guestHome: ['guest — connect a wallet to own a home', 'invitado — conecta una billetera para tener casa', 'ゲスト — ウォレット接続で家が持てる', '게스트 — 지갑을 연결해야 집을 가질 수 있어요', '游客 — 连接钱包才能拥有房子'],
  raidReady: ['RAID READY', 'ASALTO LISTO', '襲撃OK', '습격 가능', '可以袭击'],
  raidIn: ['next raid {h}h', 'próximo asalto {h}h', '次の襲撃まで{h}時間', '다음 습격 {h}시간 후', '{h}小时后可再袭击'],
  warnRaid: ['raided! go home and repair', '¡asaltada! ve a repararla', '襲撃された！帰って修理', '습격당했어요! 집에 가서 수리', '被袭击了！回家修理'],
  warnRot: ['crumbling! go home', '¡se derrumba! vuelve a casa', '崩れかけ！家に帰ろう', '무너지는 중! 집에 가세요', '正在倒塌！快回家'],
  hintMine: ['TAP THE GOLD ROCK', 'TOCA LA ROCA DE ORO', '金の岩をタップ', '금 바위를 탭하세요', '点击金矿石'],
  hintFollow: ['follow the golden arrow', 'sigue la flecha dorada', '金の矢印についていこう', '금색 화살표를 따라가세요', '跟着金色箭头走'],
  hintHome: ['climb home — ore turns into gold there', 'sube a casa — allí el mineral se vuelve oro', '家まで登ろう — 鉱石がゴールドに', '집까지 올라가세요 — 거기서 광석이 골드로', '爬回家 — 矿石在家里变成金币'],
  hintClaim: ['climb a pillar and claim a ledge', 'escala un pilar y reclama una terraza', '柱を登って土地を取ろう', '기둥을 올라 집터를 차지하세요', '爬上石柱占领一块地'],
  hintAtHome: ['HOME — ore becomes gold here', 'HOGAR — aquí el mineral se vuelve oro', '家 — ここで鉱石がゴールドに', '내 집 — 여기서 광석이 골드로', '家 — 矿石在这里变成金币'],
  ore: ['ORE', 'MINERAL', '鉱石', '광석', '矿石'],
  full: ['SACK FULL', 'SACO LLENO', '袋がいっぱい', '가방 가득', '袋子满了'],
  height: ['HEIGHT', 'ALTURA', '高さ', '높이', '高度'],
  tapHold: ['tap / click — or hold', 'toca / clic — o mantén', 'タップ / クリック または長押し', '탭 / 클릭 또는 누르고 있기', '点击 或 按住'],
  ledge: ['LEDGE #{n}', 'TERRAZA #{n}', '土地 #{n}', '집터 #{n}', '地块 #{n}'],
  summit: ['SUMMIT', 'CIMA', '山頂', '정상', '山顶'],
  free: ['FREE', 'GRATIS', '無料', '무료', '免费'],
  makeHome: ['MAKE IT MY HOME', 'HACERLA MI CASA', 'ここを我が家に', '내 집으로 하기', '设为我的家'],
  moveHere: ['MOVE HERE', 'MUDARME AQUÍ', 'ここへ引っ越す', '여기로 이사', '搬到这里'],
  close: ['CLOSE', 'CERRAR', '閉じる', '닫기', '关闭'],
  myHome: ['MY HOME', 'MI CASA', '我が家', '내 집', '我的家'],
  goldX: ['gold ×{m}', 'oro ×{m}', 'ゴールド×{m}', '골드 ×{m}', '金币 ×{m}'],
  build: ['BUILD', 'CONSTRUIR', '建てる', '짓기', '建造'],
  repair: ['REPAIR', 'REPARAR', '修理', '수리', '修理'],
  defend: ['DEFEND', 'DEFENDER', '防衛', '방어', '防御'],
  blocks: ['blocks {n}', 'bloquea {n}', '{n}回防ぐ', '{n}회 방어', '挡{n}次'],
  raid: ['RAID', 'ASALTAR', '襲撃', '습격', '袭击'],
  raidDefended: ['defended — you may be thrown off!', '¡defendida — te pueden lanzar abajo!', '防衛中 — 落とされるかも！', '방어 중 — 떨어질 수도 있어요!', '有防御 — 你可能被扔下去！'],
  raidHint: ['−25% · you get gold', '−25% · ganas oro', '−25%・ゴールド獲得', '−25% · 골드 획득', '−25% · 获得金币'],
  connect: ['connect a wallet', 'conecta una billetera', 'ウォレットを接続', '지갑을 연결하세요', '请连接钱包'],
  shop: ["MINER'S SHOP", 'TIENDA MINERA', '鉱夫のショップ', '광부 상점', '矿工商店'],
  machines: ['MINE FASTER', 'MINA MÁS RÁPIDO', '速く掘る', '더 빨리 채굴', '挖得更快'],
  bootsTab: ['JUMP HIGHER', 'SALTA MÁS ALTO', '高く跳ぶ', '더 높이 점프', '跳得更高'],
  owned: ['OWNED', 'TUYO', '所持', '보유', '已拥有'],
  sell: ['SELL {n} ORE (×0.5)', 'VENDER {n} (×0,5)', '{n}個売る (×0.5)', '광석 {n}개 팔기 (×0.5)', '出售{n}矿石 (×0.5)'],
  sackFullHome: ['SACK FULL — climb home!', '¡SACO LLENO — sube a casa!', '袋がいっぱい — 家へ登ろう！', '가방 가득 — 집으로 올라가세요!', '袋子满了 — 爬回家！'],
  sackFullClaim: ['SACK FULL — climb a pillar and claim a ledge!', '¡SACO LLENO — escala y reclama una terraza!', '袋がいっぱい — 柱を登って土地を取ろう！', '가방 가득 — 기둥을 올라 집터를 차지하세요!', '袋子满了 — 爬上石柱占领一块地！'],
  nugget: ['GOLDEN NUGGET ×10', 'PEPITA DE ORO ×10', '金塊 ×10', '황금 덩어리 ×10', '金块 ×10'],
  stashed: ['+{g} gold', '+{g} oro', '+{g} ゴールド', '+{g} 골드', '+{g} 金币'],
  claimed: ['This ledge is yours!', '¡Esta terraza es tuya!', 'この土地はあなたのもの！', '이 집터는 이제 당신 거예요!', '这块地是你的了！'],
  firstHome: ['Your home! Bring ore here — visit every day or it crumbles.', '¡Tu casa! Trae mineral aquí — visítala cada día.', 'あなたの家！鉱石をここへ — 毎日帰ろう。', '내 집! 광석을 여기로 가져오세요 — 매일 와야 해요.', '你的家！把矿石带回来 — 每天都要回来。'],
  built: ['{house} built!', '¡{house} construida!', '{house} 完成！', '{house} 완성!', '{house} 建成！'],
  lift: ['Rope lift unlocked — ride it from the foot of the pillar!', '¡Ascensor desbloqueado!', 'ロープリフト解放！', '로프 리프트 해제! 기둥 아래에서 타세요', '绳索电梯已解锁！'],
  repaired: ['Repaired!', '¡Reparada!', '修理完了！', '수리 완료!', '修好了！'],
  guardOn: ['{guard} ready!', '¡{guard} listo!', '{guard} 設置！', '{guard} 설치!', '{guard} 已安装！'],
  bootsOn: ['{boots} — jump {j} m', '{boots} — salto {j} m', '{boots} — {j}mジャンプ', '{boots} — {j}m 점프', '{boots} — 跳{j}米'],
  toolOn: ['{tool} — mining ×{m}', '{tool} — minería ×{m}', '{tool} — 採掘×{m}', '{tool} — 채굴 ×{m}', '{tool} — 挖矿 ×{m}'],
  homeGone: ['YOUR HOME IS GONE — claim a new ledge', 'TU CASA DESAPARECIÓ — reclama otra', '家がなくなった — 新しい土地を', '집이 사라졌어요 — 새 집터를 차지하세요', '你的家没了 — 再占一块地'],
  blocked: ['{owner} was defended — you were thrown off!', '¡{owner} estaba defendido — te lanzaron!', '{owner}の防衛に落とされた！', '{owner}의 방어에 막혀 떨어졌어요!', '{owner}有防御 — 你被扔下去了！'],
  blockedSoft: ['{owner} was defended!', '¡{owner} estaba defendido!', '{owner}は防衛中だった！', '{owner}의 방어에 막혔어요!', '{owner}有防御！'],
  smashed: ["You smashed {owner}'s home! +{g} gold", '¡Golpeaste la casa de {owner}! +{g} oro', '{owner}の家を壊した！+{g}', '{owner}의 집을 부쉈어요! +{g} 골드', '你砸了{owner}的家！+{g}'],
  destroyed: ["You destroyed {owner}'s home!", '¡Destruiste la casa de {owner}!', '{owner}の家を破壊した！', '{owner}의 집을 무너뜨렸어요!', '你摧毁了{owner}的家！'],
  walkOnto: ['walk onto their ledge first', 'primero entra en su terraza', 'まず相手の土地に乗ろう', '먼저 그 집터 위로 가세요', '先走到对方的地块上'],
  liftNeed: ['the rope lift comes with a Log Cabin', 'el ascensor llega con la Cabaña', 'ロープリフトはログハウスから', '로프 리프트는 통나무집부터', '木屋才有绳索电梯'],
  claimFirst: ['claim a ledge first', 'primero reclama una terraza', 'まず土地を手に入れよう', '먼저 집터를 차지하세요', '先占一块地'],
  wake: ['server waking up — try again', 'el servidor despierta — reintenta', 'サーバー起動中 — もう一度', '서버 깨우는 중 — 다시 시도', '服务器启动中 — 请重试'],
  rankUp: ['RANK UP — your sack holds {n}', 'SUBES DE RANGO — tu saco: {n}', 'ランクアップ — 袋 {n}', '등급 상승 — 가방 {n}', '升级 — 袋子容量 {n}'],
  newsRaid: ['Your home was raided! Repair it and add defences.', '¡Asaltaron tu casa! Repárala y defiéndela.', '家が襲撃された！修理して守りを固めよう。', '집이 습격당했어요! 수리하고 방어물을 설치하세요.', '你的家被袭击了！修理并加防御。'],
  newsBlocked: ['Your defences stopped a raider!', '¡Tus defensas detuvieron un asalto!', '防衛が襲撃を防いだ！', '방어물이 습격을 막았어요!', '你的防御挡住了袭击！'],
  newsCollapse: ['A home collapsed — its ledge is free!', '¡Una casa se derrumbó — terraza libre!', '家が崩れた — 土地が空いた！', '집이 무너졌어요 — 집터가 비었어요!', '一栋房子倒塌 — 地块空出来了！'],
  feedClaim: ['a new neighbour moved in', 'llegó un vecino nuevo', '新しい住人が来た', '새 이웃이 이사 왔어요', '新邻居搬来了'],
  feedUp: ['someone built a bigger home', 'alguien mejoró su casa', '誰かが家を大きくした', '누군가 집을 키웠어요', '有人升级了房子'],
  feedRaid: ['a home was raided!', '¡asaltaron una casa!', '家が襲撃された！', '어떤 집이 습격당했어요!', '有房子被袭击了！'],
  forSale: ['FOR SALE · {p}', 'EN VENTA · {p}', '販売中・{p}', '매물 · {p}', '出售 · {p}'],
  freeLedge: ['FREE LEDGE', 'TERRAZA GRATIS', '無料の土地', '무료 집터', '免费地块'],
  walkOn: ['walk on · make it your home', 'entra · hazla tu casa', '乗って我が家に', '올라가서 내 집으로', '走上去 · 设为你的家'],
  homeOf: ["{owner}'s {house}", 'casa de {owner}: {house}', '{owner}の{house}', '{owner}의 {house}', '{owner}的{house}'],
  climbSign: ['CLIMB HERE', 'ESCALA AQUÍ', 'ここから登る', '여기서 등반', '从这里攀登'],
  liftSign: ['rope lift (Log Cabin+)', 'ascensor (Cabaña+)', 'ロープリフト（ログハウス〜）', '로프 리프트 (통나무집+)', '绳索电梯（木屋+）'],
  shopSign: ["MINER'S SHOP", 'TIENDA MINERA', '鉱夫のショップ', '광부 상점', '矿工商店'],
  portal: ['RETURN TO WOW NIGHTSWARM', 'VOLVER A WOW NIGHTSWARM', 'WOW Nightswarmへ戻る', 'WOW Nightswarm으로 돌아가기', '返回 WOW Nightswarm'],
  tapMine: ['TAP TO MINE', 'TOCA PARA MINAR', 'タップで採掘', '탭해서 채굴', '点击挖矿'],
  hoverLedge: ['ledge', 'terraza', '土地', '집터', '地块'],
  hoverLift: ['ROPE LIFT — up to your home', 'ASCENSOR — sube a tu casa', 'ロープリフト — 家まで', '로프 리프트 — 내 집까지', '绳索电梯 — 直达你家'],
  hoverShop: ["MINER'S SHOP", 'TIENDA MINERA', '鉱夫のショップ', '광부 상점', '矿工商店']
}
export const HOUSE_NAMES: Row[] = [
  ['Tent', 'Tienda', 'テント', '텐트', '帐篷'],
  ['Wooden Shack', 'Choza', '木の小屋', '판잣집', '木棚屋'],
  ['Stone Hut', 'Casa de Piedra', '石の家', '돌집', '石屋'],
  ['Log Cabin', 'Cabaña', 'ログハウス', '통나무집', '木屋'],
  ['Cliff Villa', 'Villa', 'ヴィラ', '빌라', '别墅'],
  ['Mansion', 'Mansión', '豪邸', '저택', '豪宅'],
  ['Golden Palace', 'Palacio Dorado', '黄金宮殿', '황금궁전', '黄金宫殿'],
  ['Temple of the Gods', 'Templo de los Dioses', '神々の神殿', '신들의 신전', '众神神殿']
]
export const GUARD_NAMES: Row[] = [
  ['Barricade', 'Barricada', 'バリケード', '바리케이드', '路障'],
  ['Spike Trap', 'Trampa de Púas', 'トゲの罠', '가시 함정', '尖刺陷阱'],
  ['Cannon', 'Cañón', '大砲', '대포', '大炮']
]
export const TOOL_NAMES: Row[] = [
  ['Bare Hands', 'Manos', '素手', '맨손', '徒手'],
  ['Pickaxe', 'Pico', 'つるはし', '곡괭이', '镐'],
  ['Electric Drill', 'Taladro', '電動ドリル', '전기드릴', '电钻'],
  ['Dynamite', 'Dinamita', 'ダイナマイト', '다이너마이트', '炸药'],
  ['Excavator', 'Excavadora', 'ショベルカー', '포크레인', '挖掘机']
]
export const BOOT_NAMES: Row[] = [
  ['Climbing Shoes', 'Zapatillas', 'クライミングシューズ', '등산화', '攀岩鞋'],
  ['Leather Boots', 'Botas de Cuero', '革のブーツ', '가죽 부츠', '皮靴'],
  ['Spring Boots', 'Botas Resorte', 'バネのブーツ', '스프링 부츠', '弹簧靴'],
  ['Wings of Icarus', 'Alas de Ícaro', 'イカロスの翼', '이카루스의 날개', '伊卡洛斯之翼']
]
const IDX: Record<Lang, number> = { en: 0, es: 1, ja: 2, ko: 3, zh: 4 }
export const pick = (r: Row) => r[IDX[LANG]] ?? r[0]
export function t(key: string, vars: Record<string, string | number> = {}) {
  const r = D[key]
  let s = r ? pick(r) : key
  for (const k in vars) s = s.split(`{${k}}`).join(String(vars[k]))
  return s
}
export const houseName = (i: number) => pick(HOUSE_NAMES[Math.max(0, Math.min(7, i))])
export const guardName = (i: number) => pick(GUARD_NAMES[Math.max(0, Math.min(2, i))])
export const toolName = (i: number) => pick(TOOL_NAMES[Math.max(0, Math.min(4, i))])
export const bootName = (i: number) => pick(BOOT_NAMES[Math.max(0, Math.min(3, i))])
