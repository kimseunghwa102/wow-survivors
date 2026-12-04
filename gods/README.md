# WOW Sky Aces (-29,130)

에스테이트 6534 (23파셀, ㄷ자 모양 — 가운데 y=132 줄 + 131/132 일부는 남의 땅). 비행 슈팅 게임.

## 게임
- 활주로의 전투기를 클릭(또는 E / FLY 버튼) → 이륙, 추격 카메라(VirtualCamera)
- WASD / 화면 화살표로 조종, SPACE·BOOST 가속
- 기관총은 조준원 안 적에게 자동 발사, 적을 조준원에 잡고 있으면 락온 → E / MISSILE 로 유도 미사일
- 웨이브제 (5웨이브마다 폭격기), 격추·웨이브마다 골드 (WOW Nightswarm 골드 공유), 다른 조종사가 30m 안에 있으면 윙맨 ×1.25
- 격납고: 엔진·기관총·미사일·장갑·락온 업그레이드 (각 20레벨), 합계 레벨로 기체 진화 (Sparrow → Falcon → Raptor → Phantom → Sky God)
- 5개 국어 (EN/ES/JA/KO/ZH)

## 빌드
- `python3 blender/build_sky.py` — 모든 모델/아이콘 (sky_layout.py 가 src/layout.ts 생성)
- `python3 blender/make_sky_sfx.py` — 사운드
- `python3 blender/check_sky.py` — 파셀 경계 검사
- 서버: `server/src/sky.ts` (/api/sky/*)
- 배포: `deploy.command` 더블클릭
