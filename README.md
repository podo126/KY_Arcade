# KY Arcade — PIXEL ARCADE

쿵야 레스토랑즈 캐릭터가 나오는 픽셀 미니게임 모음입니다. 게임·그림·폰트·사운드가 모두 `index.html` 한 파일에 들어 있어, 빌드 없이 브라우저로 열면 바로 실행됩니다.

## 수록 게임

| No. | 게임 | 내용 | 조작 |
|-----|------|------|------|
| 001 | 할 일 피하기 | 떨어지는 할 일 주머니 피하기 | ◀ ▶ 이동 · [Z] 대시 |
| 002 | 스트레스 뿅망치 | 냄비 5개에서 튀어나오는 쿵야 잡기 (60초) | [Z] 위 · [X] 오른쪽 · [C] 왼쪽 · [V] 아래 · 가운데 = Z+X |
| 003 | 쿵야 온 더 스테이지 | 색 버튼 커맨드 리듬 게임 | [Z] [X] [C] [V] 순서대로 |
| 004 | 기묘한 양파실험 | 연타로 양파쿵야 귀 키우기 (30초) | [Z] [X] 번갈아 연타 |

1인용, 단일 난이도입니다. 게임별 밸런스는 `index.html`의 `DIFF_TABLE`에서 숫자만 바꾸면 됩니다.

## 실행

- **로컬**: `index.html`을 Chrome·Edge로 엽니다.
- **배포**: `npx wrangler deploy` (Cloudflare Workers). `worker.js`가 사이트 전체에 로그인(Basic Auth)을 겁니다. 비밀번호는 `SITE_PASSWORD` 시크릿, 아이디는 `SITE_USER`(기본 `ky`)입니다. 랭킹 공유 페이지 `/share.html`만 로그인 없이 열립니다.

## 조작

| 동작 | 키보드 | 게임패드 |
|------|--------|----------|
| 이동 | 방향키 / WASD | 십자키 · 스틱 |
| 버튼 노랑 · 초록 · 파랑 · 빨강 | Z X C V (또는 J K L ;) | A · B · Y/LB · X/RB |
| 시작 / 일시정지 | Space · 1 / Esc | START |
| 코인 | 5 | SELECT |

터치 기기에서는 화면에 가상 패드가 나옵니다.

## 파일

```
index.html      게임 본체 (단일 파일)
share.html      랭킹 공유 페이지 (QR로 열림, 기록 이미지 저장)
worker.js       Cloudflare Worker: 로그인 + 정적 파일 제공
wrangler.jsonc  배포 설정 (.assetsignore 에 적힌 파일은 업로드 제외)
assets/chars/   캐릭터 정면 원본 그림 (index.html 에 내장된 것과 같음)
assets/rig/     캐릭터 창 움직임 시트 (tools/make_rig.py 로 생성 · index.html 에 내장됨, preview.html 로 미리보기)
tools/          에셋 생성 스크립트 (make_anim.py 쪼꼬미 · make_rig.py 캐릭터 창 움직임)
```

`index.html` 안의 `<script data-src="...">` 블록이 기능별 모듈입니다.

| 모듈 | 역할 |
|------|------|
| `assets/sound.js` · `assets/characters.js` · `assets/stage_bg.js` | BGM · 캐릭터 도트 · 쿵야 레스토랑 배경 |
| `core/util.js` · `core/pixart.js` · `difficulty.js` | 공용 함수 · 도트 아트 도우미(명암·디더·구름) · 밸런스 표 |
| `core/juice.js` | 공통 HUD · 글자 스타일 · 타격감 연출 · 응원 이스터에그 |
| `games/dodge.js` · `whack.js` · `dance.js` · `sprout.js` | 게임 001 ~ 004 |
| `games.js` | 게임 목록 (메인 화면 순서·이름·조작 안내) |
| `cutscene.js` · `shell.js` · `mobile.js` | 타이틀 · 런처/입력/랭킹/설정 · 터치 조작 |

## 기록

- 랭킹(게임별 TOP 10)과 화면 필터 설정은 브라우저 `localStorage`(`pixelArcadeRanking_v2`, `pixelArcadeFilter`)에 저장됩니다. 게임 화면의 HI는 이 랭킹의 1위 점수입니다.
- 인터넷이 연결되어 있으면 Supabase에 플레이 통계와 점수도 함께 보냅니다(`log_event` · `start_run` · `submit_score`). 연결이 안 되면 이 부분만 건너뜁니다.
