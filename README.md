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
네 게임 모두 화면 224×288(같은 비율)이고, 시작 전 조작 설명 창도 같은 위치·크기(`HELP_BOX`)를 씁니다.

### 점수 규칙 (`core/score.js`)

- 네 게임 모두 "잘한 한 판 ≈ 2만 점(`SCORE_REF`)"이 되도록 게임별 배율 `SCORE_MUL`을 한곳에서 맞춥니다.
- 점수는 항상 10점 단위입니다. 배율을 곱하고 남는 끝수는 모아 뒀다가 다음 득점에 더합니다.
- 점수는 `ScoreBook`이 한 판 단위로 관리합니다 (1인 전용).
- 이어하기를 하면 점수가 30%(`CONT_CUT`) 깎입니다.

## 실행

- **로컬**: `index.html`을 Chrome·Edge로 엽니다.
- **배포**: `npx wrangler deploy` (Cloudflare Workers). `worker.js`가 사이트 전체에 로그인(Basic Auth)을 겁니다. 비밀번호는 `SITE_PASSWORD` 시크릿, 아이디는 `SITE_USER`(기본 `ky`)입니다. 랭킹 공유 페이지 `/share.html`만 로그인 없이 열립니다.

## 조작

| 동작 | 키보드 | 게임패드 |
|------|--------|----------|
| 이동 | 방향키 / WASD | 십자키 · 스틱 |
| 버튼 노랑 · 초록 · 파랑 · 빨강 | Z X C V (또는 J K L ;) | A · B · Y/LB · X/RB |
| 시작 / 일시정지 | Space · 1 / Esc | START |

부스는 1인 전용 · 항상 무료(FREE PLAY)입니다. 연결된 패드(오락실 패드)는 모두 같은 플레이어로 인식합니다. 메인 화면의 코인 박스는 분위기용 장식입니다.

터치 기기에서는 화면에 가상 패드가 나옵니다.

## 파일

```
index.html      게임 본체 (단일 파일)
share.html      랭킹 공유 페이지 (QR로 열림, 기록 이미지 저장 · 게임과 같은 Neo둥근모 폰트)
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
| `core/score.js` | 점수 규칙 (게임별 배율 · 10점 단위 · 플레이어별 점수 장부 · 대결 순위 점수) |
| `core/juice.js` | 공통 HUD · 글자 스타일 · 타격감 연출 · 응원 이스터에그 |
| `games/dodge.js` · `whack.js` · `dance.js` · `sprout.js` | 게임 001 ~ 004 |
| `games.js` | 게임 목록 (메인 화면 순서·이름·조작 안내) |
| `cutscene.js` · `shell.js` · `mobile.js` | 타이틀 · 런처/입력/랭킹/설정 · 터치 조작 |

## 기록

- 아이디에 욕설·비방 단어가 들어 있으면 등록되지 않습니다. 금칙어 목록은 `shell.js`의 `BAD_WORDS`에 추가하면 됩니다. 공백·숫자·기호를 끼워 넣거나 영문을 숫자로 바꿔 써도 걸러집니다. 사람 이름에도 들어가는 낱말(한남·애자·병자 등)은 `BAD_EXACT`에 두며, 아이디 전체가 그 낱말일 때만 막습니다. 아이디는 최대 12자입니다. 같은 게임 랭킹(TOP 10)에 이미 있는 아이디는 등록할 수 없습니다(대소문자·띄어쓰기 구분: Kim Ya · kimya · KimYa 는 서로 다른 아이디, 다른 게임에서는 같은 아이디 사용 가능). 아이디를 비워 두면 랭킹에 없는 PLAYER · PLAYER2 … 로 등록됩니다.
- 방금 등록한 내 아이디가 칸보다 길면 랭킹표와 메인 화면 랭킹에서 좌우로 흘러가며 끝까지 보입니다. 다른 기록은 `…`로 줄여 보여 줍니다.
- 랭킹(게임별 TOP 10)과 화면 필터 설정은 브라우저 `localStorage`(`pixelArcadeRanking_v2`, `pixelArcadeFilter`)에 저장됩니다. 게임 화면의 HI는 이 랭킹의 1위 점수입니다.
- 인터넷이 연결되어 있으면 Supabase에 플레이 통계와 점수도 함께 보냅니다(`log_event` · `start_run` · `submit_score`). 연결이 안 되면 이 부분만 건너뜁니다.
