# WOW — Land of the Gods (-29,130)

에스테이트 6534 "WOW-Land of the Gods", 23파셀 (가운데 y=132 줄은 남의 땅이라 ㄷ자 모양). 씬 안 텍스트는 전부 영어.

## 게임

- 거대한 신이 지켜보는 험한 산에서 **₿ 광맥**을 캔다. 광맥 앞에서 **왼쪽 클릭 홀드**.
- **곡괭이 = WOW Nightswarm 무기고 최고 무기** (주먹 1 ₿/s … Divine Ascension 11 ₿/s)
- **보따리 = Nightswarm 최고 레벨** (Lv1 Tattered Sack 30 ₿ … Lv11,111 Bag of the Gods ~8,000 ₿). 여기선 레벨업 불가.
- 보따리를 **바벨탑 주변 금색 링**에 가져가면 자동으로 바침 → 탑이 올라가고 **같은 양의 골드가 Nightswarm 은행에** 들어감.
- **30초 동안 채굴 안 하면** 신의 손이 내려와 잡아먹음 → 보따리 소실, Nightswarm(-106,76)으로 추방. 20초부터 눈이 빨개지고 경고.
  - 도착 지점(포탈 주변)은 안전 구역. 반 이상 찬 보따리를 들고 이동 중이면 "운반 중"이라 카운트 안 함.
- 바벨탑: 11단계 × 10층 = 110층 (최대 높이 ~83m, 씬 한도 91.7m). 단계가 끝나면 탑 전체가 다음 재질로 바뀜:
  Crumbling → Clay → Bronze → Silver → Gold → Diamond → Magma → Titanium → Quantum → Dark Energy → Tower of God
- 전체 6,000만 ₿. 기준 유저(Lv100 + Flame Sword, 하루 2시간) 혼자면 ~10년, 10명이면 ~1년.

## 파일

- `blender/layout.py` — 지형·광맥·탑·신 좌표 (→ `src/layout.ts` 자동 생성)
- `blender/build_gods.py` — 모든 모델 (지형, 바위, 광맥, 탑 슬라이스 110개(`models/tower/*.gltf`, 텍스처 공유), 신, 손, 보따리 11종, fx)
- `blender/make_gods_sfx.py` — 효과음 + 음악 합성
- `blender/check_bounds.py` — 모든 메시가 파셀 안·높이 한도 안인지 검사
- `blender/render_preview.py` — 미리보기 렌더
- `src/game.ts` 채굴/보따리/바치기/신 · `src/world.ts` 정적 씬·탑·신 · `src/ui.tsx` HUD(왼쪽)
- 서버: `../server/src/babel.ts` (`/api/babel`, `/api/babel/enter`, `/api/babel/deposit`, `/api/babel/eaten`)

## 배포

1. 서버(Render): 레포 push 후 배포 + 환경변수 `ALLOWED_PARCELS`에 신의 땅 23파셀 추가 (`render.yaml` 값 그대로 복사)
2. `gods/deploy.command` 더블클릭 → 신의 땅 에스테이트 소유 지갑으로 서명
3. 본맵 `deploy.command` → 2층 GOD LOUNGE 개방 + 신의 땅 게이트 열림

```bash
npm install
pip install bpy numpy pillow scipy   # 모델 다시 만들 때만
npm run models
npm start
```
