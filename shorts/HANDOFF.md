# PerkupStudio 쇼츠 제작 인수인계서 (A to Z)

- 대상 채널: **PerkupStudio** — https://www.youtube.com/@PerkupStudio
- 채널 주인: **승철 신** (모든 결과물을 한국어로 검토함)
- 작성 기준일: **2026-12-12 (Asia/Seoul)** — 아래 규칙은 이 날짜 기준 주인의 "최신 결정"이다. 예전 산출물·옛 스크립트와 충돌하면 **이 문서가 이긴다.** 옛 방식은 "폐기된 방식"으로 표시해 두었다.
- 읽는 대상: 이전 맥락이 전혀 없는 다른 AI. 이 문서만 읽고 후보 발굴 → 렌더 → 업로드 메모까지 이어서 할 수 있게 썼다.
- 작업 폴더(박스): `/workspace/shorts-auto/` (이하 `ROOT`). 모든 명령은 `cd /workspace/shorts-auto` 에서 실행한다.

---

## 목차

1. 채널 개요
2. 전체 흐름 (소싱 → 후보 카드 → 자막 대본 → 승인 → 렌더 → 영상 카드 → 업로드 메모)
3. 후보 소싱 규칙
4. 평가 카드(승인 / 수정 필요 / 폐기) 규칙
5. 대본·자막 규칙
6. 레이아웃 규칙
7. 사용 도구와 설치 방법 (새 머신 세팅 포함)
8. 렌더 방법 — run.py 정확한 사용법, 설정(JSON) 필드 전체
9. 품질 검사 — 프레임 확인, 길이, 원본 사용률, LUFS 측정·보정
10. 소스 영상 받는 법과 구간 고르는 법
11. 처음부터 끝까지 실전 예제 (LinkerBot 로봇 손 카드 마술)
12. 업로드 메모(upload.md) 형식
13. 주인 취향 요약 (승인/폐기 이력)
14. 파일·폴더 지도, 일일 루틴
15. 폐기된 옛 방식·아티팩트 (쓰지 말 것)
16. 납품 전 체크리스트

---

## 1. 채널 개요

- **PerkupStudio**: YouTube Shorts 채널. 주제는 **신기한 로봇**과 **신기한 IT 기기**, 시청자는 **한국인**, 화면 글자와 설명은 전부 한국어.
- 영상은 해외·국내 원본 영상(공식 채널, 연구팀 페이지, 방송, 셀럽 스트림 등)을 **짧게 편집(약 22초)** 하고 한국어 자막과 배경 설명을 붙이는 형식이다. 나레이션(AI 음성)은 **쓰지 않는다**.
- **수익화**
  - 쿠팡 파트너스 ID: **AF9601302** (채널 PerkupStudio로 가입, 2026-11-28).
  - AliExpress Portals: 신청 완료(승인 대기 또는 진행 중). 아직 링크가 없으면 쿠팡만 쓴다. (아마존 어소시에이트는 한국 배송 문제로 안 씀.)
- **광고(제휴) 영상 : 비광고 영상 = 약 1 : 2.** 비광고는 판매 여부와 무관하게 신기한 로봇/기기, 광고는 쿠팡에서 실제로 살 수 있는 제품.
- **업로드는 주인이 직접 한다.** 배경음악(BGM)도 주인이 업로드할 때 YouTube Shorts 편집기에서 직접 넣는다. 우리는 **영상 파일 + 업로드 메모**까지만 만든다.
- ⛔ **주인이 명시적으로 요청하기 전에는 업로드·게시·메시지 발송을 절대 하지 않는다.** 다른 사람에게 가는 메시지는 초안 카드를 거친다.

---

## 2. 전체 흐름

```
① 후보 소싱 (10개씩, 번호 목록)
   ↓
② 후보 평가 카드  → 주인이 승인 / 수정 필요 / 폐기
   ↓ (승인된 것만)
③ 자막 대본(아웃라인 .md) 작성  — 배경 설명 + 출처 포함
   ↓
④ 대본 평가 카드  → 주인 승인  (주인이 "그냥 해"라고 하면 이 단계 생략하고 바로 렌더)
   ↓
⑤ 렌더 (run.py + 설정 JSON)  → finished/<slug>/final.mp4
   ↓
⑥ 품질 검사 (프레임, 길이, 원본 사용률, -14 LUFS)
   ↓
⑦ 영상 평가 카드 (같은 턴에 업로드 메모 위치도 알려 줌)
   ↓
⑧ 업로드 메모 upload.md 작성  (주인이 직접 업로드)
```

핵심 약속
- **카드는 결과물을 보내는 같은 턴에 붙인다.** 나중에 따로 보내면 주인이 화낸다 (12/12 반복 지적, "승인 반려 카드 왜 안줘 까먹지마").
- 아웃라인 승인 전에는 렌더하지 않는다. 단, 주인이 "그냥 해/그냥 만들어"라고 한 턴은 바로 렌더해도 된다.
- 렌더 후 문제점(예: 로봇이 작게 보임, 자막-화면 불일치)은 **숨기지 말고 같이 적는다.**

---

## 3. 후보 소싱 규칙 (2026-12-12 기준)

### 3-1. 형식
- **한 번에 10개**, **번호 목록(1, 2, 3 …)** — 주인이 번호로 고른다.
- 10개가 안 채워지면 **"N개만 통과했다"고 솔직히 말하고** 억지로 채우지 않는다. (12/12 후보 10개를 못 채워 4개만 보냈을 때 오히려 "이번거 잘하네"라는 반응.)
- 구성: **대략 절반 로봇, 절반 신기한 IT 기기.** 비광고:광고 ≈ 2:1.
- 후보마다 필수 항목:
  1. 링크
  2. 조회수, 업로드 날짜
  3. 저작권 라벨: **공식**(회사·연구기관 채널) / **허락 필요**(방송사·개인 크리에이터)
  4. 광고/비광고 (광고 후보면 **원화 가격**, 쿠팡 판매 여부)
  5. 한 줄 훅
  6. **3줄 아웃라인** (오프닝 / 중간 / 엔딩)

### 3-2. 무엇을 고르나
- **진짜 신기하고 조회수가 높은 것**을 우선한다.
- 12/12 변경: **큰 동작이 꼭 있어야 하는 건 아니다.** 프레임 단위 동작 분석도 **하지 않는다** (제목·설명·조회수·기사로 판단하고, 영상은 렌더 단계에서 확인).
- 로봇: **휴머노이드**, 또는 사람 일을 뜻밖의 방식으로 하는 로봇(예: 머리 땋는 로봇). 그냥 바퀴 달린 로봇이나 격투 기계는 선호하지 않음.
- 기기: **기기 자체가 신기한 일을 한다**(카메라 칫솔, 걷는 속도를 올려 주는 신발 등).
- **셀럽 × 로봇/기기**는 가산점 (한국 연예인·유명인이 체험하는 것도 찾는 중 — 12/12 요청). 단, **주인공은 로봇/기기**여야 한다.
- 소싱 순서: 먼저 **최근 2주(주인이 허락하면 4주~3개월)의 한국·해외 뉴스**를 훑고 → 각 건의 **원본 영상까지 추적**한다. 조회수 높은 유튜브만 보면 "너무 얕다"고 혼났다(12/5).
- 한국 뉴스: 구글 뉴스 RSS(한/영), 네이버 뉴스, 해외는 Interesting Engineering, Humanoids Daily, RobotToday, The Robot Report 등. YouTube 메타 검색은 `yt-dlp --flat-playlist` + `--print`(7장 참고). X(트위터) 검색도 쓰지만 X/Reddit만 보고 고르면 품질이 나빴다.

### 3-3. 제외 목록 (해당하면 후보에 올리지 않는다)
- 액션캠·익스트림 스포츠 시점(GoPro, Insta360, DJI FPV, 윙슈트), 호버보드
- 잔잔한 기능 소개 영상, 원리/과정 설명 영상 (노잼 판정 이력 있음)
- 슬로모션으로 억지로 늘린 영상
- 로보택시·자율주행
- 군사·정치
- 몰래카메라, 일반인 조롱
- **AI로 만든 가짜 영상** (팩트체크 필수)
- 예전에 찍힌 영상이 **재유행**하는 것 (오래된 영상 재탕)

### 3-4. 이미 다룬 기능은 서칭도 하지 않는다 (가장 최근 규칙, 12/12 16:38)
- **`work/covered-features.md` 가 제외 목록이다.** 후보를 찾기 **전에** 읽고, 거기 있는 "기능"(춤, 격투, 축구, 농구, 낙상 복구, 계단 오르기, 날갯짓 비행, 로봇개, 드론 …)을 앞세운 소재는 찾지도 제안하지도 않는다. 같은 기능이면 다른 회사·다른 기종이라도 중복이다.
- 목록의 판단 단위는 "기능"(핵심 동작/능력). 완성본뿐 아니라 **후보로 올렸던 것, 개요만 쓴 것, 폐기된 것**도 포함한다 (주인이 이미 본 소재라서).
- 후보를 제안한 뒤에는 그 후보의 기능을 같은 파일 맨 아래 `## proposed <날짜>` 섹션에 **번호를 이어서 추가**한다 (현재 마지막은 #57).
- 파일 구조: A(소재별 목록) / B(중복 제외 목록, 번호 1~49) / C(사용법) / proposed 섹션.

### 3-5. 저작권·접근
- 라벨은 **공식**(회사/연구기관) 또는 **허락 필요**(방송사, 개인 크리에이터, 셀럽 스트림 클립 채널). 개인/방송 영상은 반드시 "허락 필요"로 표시.
- 원본은 **50% 미만**만 쓴다 (meta.json의 `usage.ratio` 로 확인, 9장).
- ⛔ **YouTube 봇 확인(bot check)을 우회하지 않는다.** yt-dlp가 막히면 쿠키 훔치기·로그인 세션 사용 같은 우회 금지 — 다른 소스(공식 사이트, 다른 업로드)를 찾거나 막혔다고 보고한다.
- 법적 판단 메모: `COPYRIGHT.md` (CC 라이선스 규칙. 옛 CC 파이프라인용이지만 원칙은 참고).

### 3-6. 후보 파일 형식
`work/candidates-YYYYMMDD-<시간대>.md` (예: `candidates-20261212-night.md`). 구조:
```
# 12/12 밤 후보 (규칙 요약) — 정직하게 통과 4개
기준: covered-features.md B 목록 + 이전 후보 파일 + finished/ 대조 ...
조사: (어디를 어떻게 훑었는지)
## 후보
1. 이름 (가젯/휴머노이드, 광고 후보/비광고, 공식/허락 필요)
- 링크 · 조회수 · 날짜
- 가격(원화) / 쿠팡 판매 여부
- 무슨 영상인지, 주의점
## 제외한 것  (왜 뺐는지)
## 결론 (10개 중 몇 개 통과)
```

---

## 4. 평가 카드(승인 / 수정 필요 / 폐기) 규칙

- **후보·아웃라인·영상 어느 것을 보내든, 같은 턴에 평가 카드를 붙인다.** 나중으로 미루지 않는다.
- 카드의 각 단계(항목)에 **그 항목의 아웃라인(오프닝 / 중간 / 엔딩)** 을 넣는다. 제목만 넣으면 안 된다 (주인이 두 번 교정함).
- **한 카드는 최대 8단계, 한 턴에 카드 1개.** 8개를 넘으면 다음 턴에 나눈다.
- 버튼은 세 개: **승인 / 수정 필요 / 폐기.** 주인은 버튼만 눌러 답한다.
- 카드를 보내는 방법: 이 시스템에서 사용자에게 질문/평가를 묻는 "평가 위젯(질문 카드)" 기능으로 보낸다 (이 에이전트의 부모 에이전트가 대화 창구라서, 서브에이전트라면 **카드에 들어갈 항목과 아웃라인을 최종 보고에 정리해서 부모에게 넘긴다**).
- 카드 답이 오면: 승인 → 다음 단계 진행(후보→대본, 대본→렌더, 영상→업로드 메모 확정). 수정 필요 → 피드백대로 고침. 폐기 → 이유를 기록하고 `covered-features.md` 에 "폐기"로 남겨 다시 안 꺼낸다.

---

## 5. 대본·자막 규칙

### 5-1. 자막 전용 — 나레이션/TTS 없음 (12/12 확정)
- **AI 음성·TTS·나레이션을 쓰지 않는다.** 화면 자막만.
- 자막 한 줄 = 한 화면, **한 줄에 약 16자 이하**(설정 `sub_chars` 20이 한계), 길이 **약 1.5~2.5초**, **컷과 타이밍을 맞춘다**.
- 줄마다 **시안(청록 #5CE1E6) 강조 단어 1개** (`kw`).
- **효과음 1~2개**, **BGM 없음**.

### 5-2. 배경과 이야기를 설명한다 (12/12 지적: "단순 상황 설명이잖아")
- 화면에 보이는 동작을 읊는 것만으로는 안 된다. 반드시 설명:
  - **누구/무엇인가** (사람, 로봇, 회사)
  - **언제·어디서·왜** 이 일이 벌어졌나
  - **왜 중요한가**
- **출처가 있는 사실만** 쓴다. 지어내지 않는다. 숫자는 기사·공식 페이지와 대조한 뒤 설정의 `facts` 에 (주장, 출처, 원문 인용) 으로 남긴다.
- **맞았다/이겼다** 같은 결과 단정은 **검증된 경우에만.** 모르면 "확인된 사실만" 쓴다.
- 회사가 주장하는 값(예: 2028년 1만 대 배치 목표)은 "회사 주장/목표"임을 밝힌다.

### 5-3. 구성 규칙
- **셀럽이 나오는 영상**: 0~2초 첫 컷에 그 셀럽이 **임팩트 있는 순간**으로 등장하고, **첫 자막에 이름**을 넣는다. 배경 설명은 그 다음 (예: "아이쇼스피드 vs 휴머노이드").
- **누가 한 말을 인용하면**: 그 사람이 실제로 말하는 **공식 영상**을 그 자막 구간에 보여 준다 (예: 머스크 주총 발언 → 주총 영상). 제품 B-roll로 때우지 않는다.
- **가격은 원화.** 달러·위안은 환산해서 쓴다 (예: 1,199달러 → "약 159만 원"). 환율 가정은 upload.md 메모에 남긴다.
- **광고 영상**은 마지막 자막이 반드시 **"가격은 약 N원"** (영상 안에서). "가격은 고정 댓글에서 확인" 같은 미루기 금지.
- **억지 반전·뻥 엔딩 금지.** 정말 반전이 있는 소재일 때만.
- 총 길이 **약 21~24초** (최근 영상은 22.0초, 자막 11줄 × 2초). 원본 하나당 **50% 미만** 사용.
- 원본이 느리면 **배속(speed ≥ 1)** 으로 빠르게. **슬로모션 금지.**
- 효과음은 첫 컷(whoosh 등) + 포인트(pop, ding 등) 1~2개. 볼륨은 **-14 LUFS**.

### 5-4. 아웃라인 파일(.md) 형식 — 렌더 전 승인용
`work/outlines-YYYYMMDD-<시간대>/<slug>.md`. 실제 예: `work/outlines-20261212-eve/linkerhand-o30-card-magic.md` (11장에 발췌). 섹션:
1. 머리: 상태(승인 대기 등) · 광고/비광고 · "내레이션 없음, 화면 자막만 · BGM 없음" · 총 길이 · 자막 줄 수 · 【】 = 시안 강조 단어
2. **제목(2줄)**: 1줄 흰색, 2줄 시안
3. **소스**: 로컬 파일 경로, 원본 링크·날짜·조회수·길이, **사용 구간 합과 비율(<50%)**, 배속, 장면 구분
4. **자막 타임라인 표**: # / 시간 / 컷(소스 구간·배속) / 자막
5. **배경 팩트와 출처**: 문장마다 출처 URL
6. **효과음** (1~2개, 시점)
7. **저작권**: 공식/허락 필요, 위험도
8. **평가 카드용 3줄 요약**: 오프닝 / 중간 / 엔딩

(뉴스 건의 v2 아웃라인 예: `work/outlines-20261212/news-galbot-dj-dance-v2.md` — "3줄 개요 + 자막 표 + 배경 팩트 출처" 구조.)

---

## 6. 레이아웃 규칙 (PerkupStudio 고정 레이아웃)

- 해상도 **1080×1920, 30fps** (viral.py: `W,H,FPS = 1080,1920,30`).
- 배경: **검정**(코드상 `#0B0B0F`).
- **제목 2줄**: 위쪽, 1줄 **흰색**, 2줄 **시안 #5CE1E6** (Pretendard Black, 기본 92pt, `title_y` 78). 설정 `title_hl: 1` = 2번째 줄을 강조색으로.
- **영상 띠**: 가로 전체(1080px) × 높이 1080px, y=400부터 (`BOX_Y=400, BOX_W=BOX_H=1080`).
- **자막 한 줄**: 영상 띠 바로 아래(y≈1536), Pretendard Black, 크기 `sub_size` 66, 줄마다 시안 강조 단어 1개.
- **크레딧**: 맨 아래 작게 (`credit_line`, 예: "영상: LinkerBot 공식 YouTube (2026.10.04)"). 52자가 넘으면 " · " 기준 두 줄.
- ⛔ **절대 금지**: 멘헤라 나레이터 캐릭터, AI 생성 배경, 작은 모니터 프레임(이건 별도 AI 나레이터 채널 스타일), **노랑·분홍**.
  - ⚠️ 함정: viral.py의 기본 강조색은 노랑(`#FFE14D`). **설정에 `"hl_color": "#5CE1E6"` 를 항상 넣어야 한다.**
- **기준 영상(레이아웃 참고)**: `finished/taishan-robot-climb/final.mp4`, 그리고 최신 예 `finished/linkerhand-o30-card-magic/`, `finished/eth-acp-ladder-climb/`, `finished/shift-moonwalkers-dusk/`. `contact.jpg` 로 한눈에 볼 수 있다.

---

## 7. 사용 도구와 설치 방법

### 7-1. 실제로 쓰는 도구 (이 박스의 버전, 2026-12-12 확인)

| 도구 | 버전 | 용도 | 위치 |
|---|---|---|---|
| ffmpeg / ffprobe | 7.1.6 (Debian 13), libass·loudnorm·ebur128·zoompan 필터 포함 | 컷 렌더, 자막 번인, 오디오 믹스, 길이·LUFS 측정, 프레임 추출 | 시스템 `/usr/bin` |
| Python | 3.11.18 (uv로 설치) | 렌더 스크립트 | `/workspace/shorts-auto/.venv/bin/python` |
| numpy | 2.4.6 | 오디오 믹스 계산 | .venv |
| opencv (cv2) | 5.1.0 | 프레임/장면 시트, 크롭 확인용 보조 스크립트 (`work/c1212eve2/sheet.py`, `work/outlines-20261212-eve/crop.py`) | .venv |
| faster-whisper | 1.2.1 | **run.py가 import만 함.** no_tts 모드에서는 쓰이지 않음 (옛 TTS 발음검사용). 모델 캐시: `~/.cache/huggingface/hub` (small, medium) | .venv |
| edge-tts | 7.4.2 | 옛 TTS용. **지금은 사용 금지** (import는 viral.py가 지연 import) | .venv |
| PyYAML 6.0.4, requests 2.34.2 | | 옛 소싱 스크립트용 | .venv |
| yt-dlp | 2026.10.26 (`/workspace/.ytvenv/bin/yt-dlp`), 2026.12.06 (`.venv/bin/yt-dlp`) | YouTube 메타 검색·다운로드 | 위 경로 |
| deno | 2.9.8 | yt-dlp의 YouTube JS 챌린지(EJS) 해결용 | `~/.deno/bin/deno` |
| 폰트 | Pretendard Black / ExtraBold (.otf), Noto Sans KR (가변) | ASS 자막 번인 | `/workspace/shorts-auto/fonts/` (+ `~/.local/share/fonts/`) |
| 효과음 | Freesound **CC0** mp3 38개 | 효과음 | `assets/sfx/` + 색인 `assets/index.json` |

- **Pillow, moviepy, scipy, soundfile 은 쓰지 않는다 / 설치돼 있지 않다.** 영상 합성은 전부 ffmpeg 필터(`zoompan`, `overlay`, `ass`)이고, 자막은 ASS 파일을 viral.py가 직접 생성한다.
- **Whisper는 지금 파이프라인에서 필요 없다** (TTS 발음 검사 전용이었음). 단, 소스 영상의 말을 확인하려고 쓰고 싶으면 faster-whisper로 따로 돌릴 수 있다.
- 효과음 이름(색인의 stem)으로 부른다: `whoosh, whoosh2, pop, pop2, ding, ding_correct, boing, boom, punch, slap, gasp, glitch, camera_shutter, notification, tada, vine_boom, record_scratch …` 전체 목록은 `ls assets/sfx`. 각 항목에 `gain_db`, `lead_silence`(앞 무음 자르기), 라이선스·출처가 들어 있고 (`assets/AUDIO_LICENSES.md`), 새 효과음은 `assets/fetch_freesound.py` 로 CC0만 받았다. 영상 설명란에 "효과음: Freesound CC0"를 적는다.
- `assets/bgm/` 폴더가 있지만 **BGM은 영상에 굽지 않는다.**

### 7-2. 새 머신에 설치 (처음부터)

```bash
# 0) 시스템 패키지 (Debian/Ubuntu)
sudo apt-get update && sudo apt-get install -y ffmpeg fontconfig curl unzip git
ffmpeg -filters | grep -E " ass |loudnorm|ebur128|zoompan"   # 네 개 모두 보여야 함

# 1) 작업 폴더 — shorts-auto 폴더(스크립트, assets, fonts, finished)를 통째로 복사해 와야 한다.
#    (sa_common.py, sa_audio.py, viral.py, assets/, fonts/, work/ad-ilbun-4to6/run.py 가 필수)
cd /workspace/shorts-auto

# 2) 파이썬 3.11 가상환경 (uv 사용)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python numpy opencv-python-headless faster-whisper edge-tts pyyaml requests yt-dlp

# 3) 폰트 등록 (viral.py는 fonts/ 폴더를 ass 필터에 직접 지정하지만, 시스템에도 넣어 두면 안전)
mkdir -p ~/.local/share/fonts && cp fonts/*.otf ~/.local/share/fonts/ && fc-cache -f
fc-list | grep -i pretendard

# 4) yt-dlp용 deno (YouTube 다운로드에 필요)
curl -fsSL https://deno.land/install.sh | sh        # ~/.deno/bin/deno
export PATH="$HOME/.deno/bin:$PATH"

# 5) 동작 확인 (no_tts 모드, 소스는 작은 테스트 영상)
.venv/bin/python work/ad-ilbun-4to6/run.py work/render-1212eve/linkerhand-o30-card-magic.json
# → 마지막 줄에 {"status": "done", "final": ".../finished/linkerhand-o30-card-magic/final.mp4", ...} 가 나오면 성공
```
- ⚠️ 위 5)의 설정 JSON이 가리키는 소스 파일(`work/c1212eve2/src/yt_3LhLPtGVqqg.mp4`)이 있어야 한다. 새 머신이면 10장 방법으로 다시 받는다.
- 이 박스에는 별도 yt-dlp 가상환경 `/workspace/.ytvenv` 도 있다 (소싱 스윕 스크립트들이 이 경로를 쓴다). 새 머신에서는 `.venv/bin/yt-dlp` 하나만 써도 된다.

---

## 8. 렌더 방법 — run.py 정확한 사용법

### 8-1. 반드시 지킬 것
- **렌더는 `work/ad-ilbun-4to6/run.py` 로만 한다.** (이 파일이 `viral.py` 를 불러와 PerkupStudio용 패치를 입힌다: bt709 색 통일, 컨택트시트, 그리고 **`no_tts: true` 자막 전용 모드**.)
- ⛔ **`run_ch.py`, `chlib.py` 는 절대 쓰지 않는다.** 이 둘은 별도 **AI 나레이터 채널**용이다 (멘헤라 캐릭터·생성 배경·모니터 프레임 레이아웃). PerkupStudio와 섞이면 레이아웃이 망가진다.
- ⛔ `viral.py` 를 직접 실행하지 않는다 (no_tts 패치가 없어서 TTS가 돈다).
- ⛔ `work/ad-ilbun-4to6/build.py` 는 TTS 길이 기준으로 컷을 짜는 옛 도구다. no_tts에서는 **shots를 손으로 쓴다.**

### 8-2. 실행 명령
```bash
cd /workspace/shorts-auto
.venv/bin/python work/ad-ilbun-4to6/run.py work/render-<배치>/<slug>.json > work/render-<배치>/<slug>.log 2>&1
tail -3 work/render-<배치>/<slug>.log
# 성공 시 마지막 줄 예:
# {"status": "done", "final": "/workspace/shorts-auto/finished/<slug>/final.mp4", "duration": 22.0, "lufs": -12.9, "avg_cut": 2.0, "pron": 1.0}
```
- `--whisper` 옵션은 no_tts에서는 의미 없다. `--check-only` 도 쓸 필요 없다.
- 렌더는 약 1~2분 걸린다.
- 설정 JSON 위치 관례: `work/render-<날짜+시간대>/<slug>.json` (예: `work/render-1212eve/linkerhand-o30-card-magic.json`).

### 8-3. 설정 JSON 필드 (no_tts 모드)

최상위
| 필드 | 설명 | 예 |
|---|---|---|
| `slug` | 영상 식별자 = 폴더명 (소문자-하이픈) | `"linkerhand-o30-card-magic"` |
| `out_dir` | 산출 폴더 (ROOT 기준) | `"finished/linkerhand-o30-card-magic"` |
| `no_tts` | **반드시 true** (자막 전용) | `true` |
| `title` | 제목 2줄 [흰색, 시안] | `["카드 마술을 하는","로봇 손"]` |
| `title_hl` | 강조색 줄 index | `1` |
| `hl_color` | 강조색. **항상 #5CE1E6** | `"#5CE1E6"` |
| `sub_size` | 자막 글자 크기 | `66` |
| `sub_chars` | 한 줄 자막 최대 글자 수(초과하면 쪼갬) | `20` |
| `sfx_max` | 효과음 최대 개수 | `2` |
| `checked_date` | 팩트체크 확인일 | `"2026-12-12 Asia/Seoul"` |
| `credit_line` | 맨 아래 크레딧 | `"영상: LinkerBot 공식 YouTube (2026.10.04)"` |
| `lines` | 자막 줄 목록 | 아래 |
| `shots` | 컷 목록 | 아래 |
| `sources` | [{name,url,license,usage,risk}] — upload.md 표용 | |
| `facts` | [{claim,source,url,quote,checked}] — fact_check.md용 | |
| `notes` | 팩트체크 메모(문장 리스트) | |
| `upload` | {titles[3], description, hashtags[]} — 자동 upload.md 초안용 (description은 비워 두고 upload.md를 손으로 쓴다, 12장) | |

`lines[i]`: `{ "text": "자막 한 줄", "kw": "강조 단어(text 안에 있어야 함)", "dur": 2, "sfx": "whoosh@start" }`
- `dur` = 그 자막이 화면에 있는 시간(초). **총 길이 = 모든 dur의 합.**
- `sfx` 형식: `이름@start | 이름@end | 이름@+초 [:dB]`. 쉼표로 여러 개 가능. 전체 개수는 `sfx_max` 로 잘린다.
- `kw` 가 text에 없으면 강조가 안 된다.

`shots[j]`: 컷. **dur 합계가 lines의 dur 합계와 같게** 쓴다 (다르면 run.py가 비례로 늘리고 줄인다).
| 필드 | 설명 |
|---|---|
| `src` | 소스 mp4 경로 (ROOT 기준 상대 또는 절대) |
| `start` | 소스에서 시작 시각(초) |
| `dur` | 화면 길이(초) |
| `speed` | 배속 (기본 1.0). 2이면 소스 2×dur초를 dur초로. **1 미만 금지** |
| `zoom` | `none` / `in` / `out` / `punch`. **생략하면 "in"(서서히 확대)이라서 최근 영상은 전부 `"none"` 으로 명시했다** |
| `crop` | [x,y,w,h] 소스 비율(0~1) 기준 부분 확대. 예: `[0.33,0,0.64,1]` |
| `x`, `y` | 가로/세로 패닝(0~1), 기본 0.5 |
| `fit` | true면 잘리지 않게 가로 맞춤 + 위아래 검정 여백 (글자 카드·분할 화면용) |
| `cut_bottom` | 소스 하단 자막/로고를 비율만큼 자름 |
| `eq` | ffmpeg eq 필터 문자열(밝기 보정) |
| `still` | true면 정지 이미지를 src로 사용 |
| `audio` | dB 값을 주면 소스 원음을 그 볼륨으로 섞음 (speed=1일 때만). **기본은 생략 = 원음 없음, 효과음만** |

### 8-4. run.py가 내부에서 하는 일 (디버깅용)
1. `build_narration`(패치): no_tts면 TTS 대신 `lines[].dur` 로 자막 구간을 만들고 무음 트랙을 만든다.
2. 컷마다 `render_shot`: ffmpeg로 소스를 `-ss start -t dur*speed` 로 잘라 `setpts=PTS/speed → crop/fit → 2배 확대 → zoompan` 후 1080×1080 영상 띠로 만든다 (모두 bt709로 통일). 결과: `work/viral-<slug>/shots/sNN.mp4`, 이어붙인 `work/viral-<slug>/box.mp4`.
3. 오디오: 효과음을 `assets/index.json`의 `gain_db + 2` 로 배치 → `loudnorm_2pass`(-14 LUFS, TP -1.5) → `mix_norm.wav`.
4. ASS 자막 생성(`work/viral-<slug>/viral.ass`): 제목 2줄, 줄별 자막(시안 강조 + 살짝 커지는 팝 애니메이션), 크레딧. 자막은 no_tts 패치가 **줄 단위로** 다시 만든다.
5. ffmpeg로 검정(#0B0B0F) 배경 위에 영상 띠를 올리고 `ass` 필터로 자막을 번인, AAC 192k, `-movflags +faststart` → `finished/<slug>/final.mp4`.
6. 산출물: `final.mp4, contact.jpg(12프레임 시트), subs.srt, meta.json(컷 표·효과음·원본 사용량·LUFS), script.json(설정 복사본), upload.md(자동 초안), fact_check.md`. no_tts면 "AI 음성/발음 검사" 문구는 자동 삭제된다.

---

## 9. 품질 검사 (렌더 직후 필수)

```bash
cd /workspace/shorts-auto; S=<slug>
# (1) 길이 / 해상도
ffprobe -v error -show_entries format=duration:stream=width,height,codec_name -of default=nw=1 finished/$S/final.mp4
# (2) 원본 사용률 (각 원본 < 0.5)
python3 - <<'PY'
import json; m=json.load(open('finished/<slug>/meta.json'))
print(m['duration'], m['lufs'], m['avg_cut'], m['sfx'])
for u in m['usage']: print(u['src'], u['used_s'], '/', u['src_dur'], round(u['ratio']*100), '%')
PY
# (3) 프레임 확인: 12프레임 시트를 열어 본다 (finished/$S/contact.jpg), 특정 시각은:
ffmpeg -v error -y -ss 1.0 -i finished/$S/final.mp4 -frames:v 1 /tmp/f1.jpg
ffmpeg -v error -y -ss 12.0 -i finished/$S/final.mp4 -frames:v 1 /tmp/f12.jpg
```
프레임에서 볼 것
- 0~2초: 훅이 되는 장면(셀럽이면 그 사람)이 보이는가.
- **자막 내용 ↔ 화면 대응**: 예) "장난감 차를 꺼내고" 자막인데 실제로 그 장면이 나오는가. 안 맞으면 shots의 `start` 를 바꿔 다시 렌더 (linkerhand에서 실제로 그렇게 고침, 11장).
- 소스 하단 로고/자막이 화면에 걸리면 `cut_bottom`/`crop`.
- 로봇이 너무 작게 보이거나(4분할 화면 등) 사람 몸이 신발보다 크게 나오는 구간은 **결과 보고에 솔직히 적는다.**
- 자막이 한 줄에 들어가고, 시안 강조 단어가 줄마다 하나, 노랑·분홍이 없는지.

### 9-1. 소스 영상 구간 찾기용 보조 (프레임 시트)
```bash
# 2초 간격 썸네일 시트 (6열) — 어느 구간에 무슨 장면이 있는지 확인
ffmpeg -v error -y -i work/c1212eve2/src/yt_3LhLPtGVqqg.mp4 -vf "fps=1/2,scale=320:-1,tile=6x5" -frames:v 1 /tmp/src_sheet.jpg
ffprobe -v error -show_entries format=duration -of csv=p=0 work/c1212eve2/src/yt_3LhLPtGVqqg.mp4
```
(`work/c1212eve2/sheet.py` 는 opencv로 비슷한 시트를 만들고 첫 2초 변화량도 구한다. 필수는 아님 — 12/12부터 **프레임 단위 동작 분석은 하지 않는다**. 위는 구간 위치를 찾는 용도다.)

### 9-2. 소리 크기(LUFS) 측정과 보정 — -14 LUFS가 기준
렌더 결과의 meta.json `lufs` 가 효과음만 있는 영상에서 **-12.9** 처럼 -14에서 벗어나는 일이 있었다 (효과음만 있는 트랙 특성). 항상 최종 파일을 직접 재서 -14.0 ±0.3 이 아니면 보정한다.

```bash
cd /workspace/shorts-auto; S=<slug>
# 측정 (마지막 "I:" 값이 통합 라우드니스)
ffmpeg -nostats -i finished/$S/final.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -A8 Summary | grep -E "I:|Peak"

# 보정: 원본 백업 → 오디오만 2-pass loudnorm → 영상은 복사(-c:v copy)로 재결합
cp finished/$S/final.mp4 work/render-<배치>/$S.prenorm.mp4
.venv/bin/python - <<'PY'
import sys, subprocess
sys.path.insert(0, '/workspace/shorts-auto')
from sa_common import loudnorm_2pass, measure_lufs
S = '<slug>'
src = f'work/render-<배치>/{S}.prenorm.mp4'
tmp = '/tmp/lufsfix'; subprocess.run(['mkdir','-p',tmp])
subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-vn','-ac','2','-ar','48000',f'{tmp}/a.wav'],check=True)
loudnorm_2pass(f'{tmp}/a.wav', f'{tmp}/a_n.wav', -14, -1.5)      # I=-14, TP=-1.5
subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-i',f'{tmp}/a_n.wav','-map','0:v','-map','1:a',
                '-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',f'finished/{S}/final.mp4'],check=True)
print('LUFS after:', measure_lufs(f'finished/{S}/final.mp4'))
PY
```
- 이 방법은 실제 박스에서 시험해 -12.9 → -14.1 LUFS 로 맞는 것을 확인했다. 최근 3편(ETH, LinkerBot, Shift)의 최종 파일은 모두 -14.0 LUFS.
- 보정 후 `finished/<slug>/meta.json` 의 `lufs` 값과 upload.md 메모의 LUFS 숫자를 **측정값으로 고쳐 쓴다.**
- 소스 원음을 섞고 싶으면(드묾) 컷마다 RMS -20dBFS로 맞춘 뒤 효과음과 합쳐 loudnorm 하는 `work/news-render-1212/audio_v2.py` 방식이 선례다. 기본은 **원음 없음 + 효과음 1~2개.**

---

## 10. 소스 영상 받는 법과 구간 고르는 법

### 10-1. YouTube (yt-dlp)
```bash
cd /workspace/shorts-auto
# 메타만 (조회수·날짜·길이·채널·제목) — 후보 확인용
.venv/bin/yt-dlp --skip-download --no-warnings --print '%(id)s %(upload_date)s %(view_count)s %(duration)s %(channel)s | %(title).80s' "https://www.youtube.com/watch?v=<ID>"
# 검색 (최근 업로드 필터 sp=EgQIBRAB 등) — flat-playlist로 ID만
.venv/bin/yt-dlp --flat-playlist --playlist-end 12 --print '%(id)s' "https://www.youtube.com/results?search_query=<URL인코딩 검색어>&sp=EgQIBRAB"
# 다운로드 (1080p 이하 mp4, 설명란/날짜 보존용 info-json) — 이 박스에서 실제로 쓴 형태
.venv/bin/yt-dlp --remote-components ejs:github --extractor-args "youtube:player_client=web_embedded" \
  -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]" --merge-output-format mp4 --write-info-json \
  -o "work/<배치>/src/yt_%(id)s.%(ext)s" -- "https://www.youtube.com/watch?v=<ID>"
```
- 파일명 관례: `yt_<유튜브ID>.mp4`. `.info.json` 에 업로드일·조회수·설명이 들어 있어 크레딧·upload.md 작성에 쓴다.
- deno가 PATH에 있어야 한다 (`export PATH="$HOME/.deno/bin:$PATH"`).
- 막히면: 다른 `player_client` (예: `tv_simply,web_embedded`) 를 시도할 수는 있으나, **봇 확인 우회·쿠키/세션 사용은 금지.** 막힌 영상은 후보에서 빼거나 "다운로드 실패(상태 코드)"로 보고한다.
- 대량 메타 검색은 `work/c1212eve2/ysweep.py` (검색어 파일 → 최근 업로드·조회수 15,000+ 필터, `seen.json` 으로 중복 방지) 같은 스크립트를 참고.

### 10-2. 공식 사이트·연구팀 페이지
- 연구팀 프로젝트 페이지(예: ETH ACP `https://leggedrobotics.github.io/ACP/`)에는 직접 mp4가 올라 있다. `curl -L -o work/<배치>/src/eth_ladder.mp4 https://leggedrobotics.github.io/ACP/static/videos/skills/ladder.mp4` 처럼 받는다.
- 회사 보도자료·공식 YouTube가 있으면 그쪽이 우선 (라벨 "공식").

### 10-3. X(트위터) 영상
- X에만 있는 영상은 게시글의 영상 mp4를 받아 `x_<이름>.mp4` 로 저장한 선례가 있다 (`work/c1212eve2/src/x_eth_ladder.mp4`). 가능하면 **같은 영상이 올라온 공식 원본(YouTube/프로젝트 페이지)** 을 찾아 그것을 쓰고 크레딧도 원본 쪽으로 쓴다. X/Reddit만 보고 고르면 품질이 나빴다.

### 10-4. 구간 고르기
1. `ffprobe` 로 길이 확인, 9-1의 썸네일 시트로 장면 위치 파악.
2. 자막 줄마다 어울리는 소스 구간(시작 초)을 정해 shots에 `start` 로 적는다. 한 영상에서 쓰는 총량 **50% 미만**.
3. 느린 영상은 `speed` 1.5~2.0. 4분할·글자 카드 영상은 `crop` 로 칸 하나만 확대하거나 `fit: true`.
4. 부족하면 같은 팀의 다른 클립을 섞는다 (ETH 사다리: 클립 4종 혼합).
5. 소스가 17초뿐이면 22초를 못 채운다 → 다른 클립을 섞거나 배속을 낮추지 말고(슬로모션 금지) 자막 줄 수를 줄인다.

---

## 11. 처음부터 끝까지 실전 예제 — LinkerBot 로봇 손 카드 마술

결과물: `finished/linkerhand-o30-card-magic/final.mp4` (22.0초, -14.0 LUFS, 원본 사용 43%, 비광고, 주인 승인).

**① 후보** (12/12 저녁 후보 #4): "LinkerBot 로봇 손 카드 마술 (비광고, 공식, 약 1.4만 회). 오프닝: 로봇 손이 카드 마술을 한다 / 중간: LinkerBot이 만든 정밀 로봇 손 / 엔딩: 확인된 사실만 정리" → 주인이 카드에서 **승인**.
(참고: 같은 '로봇 손 정교한 조작' 범주가 covered #21과 겹쳤지만, 주인이 승인했으므로 진행하고 차별점을 '카드·동전 마술'로 둠 — 이렇게 겹침을 아웃라인에 메모한다.)

**② 소스 받기**
```bash
cd /workspace/shorts-auto && export PATH="$HOME/.deno/bin:$PATH"
.venv/bin/yt-dlp --remote-components ejs:github --extractor-args "youtube:player_client=web_embedded" \
  -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]" --merge-output-format mp4 --write-info-json \
  -o "work/c1212eve2/src/yt_%(id)s.%(ext)s" -- "https://www.youtube.com/watch?v=3LhLPtGVqqg"
ffprobe -v error -show_entries format=duration -of csv=p=0 work/c1212eve2/src/yt_3LhLPtGVqqg.mp4   # 49.82
ffmpeg -v error -y -i work/c1212eve2/src/yt_3LhLPtGVqqg.mp4 -vf "fps=1/2,scale=320:-1,tile=6x5" -frames:v 1 /tmp/src_sheet.jpg   # 눈으로 장면 확인
```
장면 구분(프레임 확인): 0–3.6초 두 손이 카드를 다룸 / 3.6–16.3초 한 손이 카드를 들고 조작 / 16.3–20.9초 전환(흐림) / 20.9–45.3초 두 손으로 동전 조작 / 45.3초 이후 로고.

**③ 배경 팩트 수집 + 아웃라인 작성** → `work/outlines-20261212-eve/linkerhand-o30-card-magic.md`
- 팩트 출처: Interesting Engineering 2026-10-05 기사 (마술 3종, 관절 20개, 730g, ±0.20mm, 2023년 창업), 영상 설명란.
- 가격(49,900위안 ≈ 약 993만 원)은 자막에 안 넣고 메모로만 남김 (이 영상은 비광고라 가격 엔딩 불필요).
- 자막 타임라인 (발췌):

| # | 시간 | 소스 구간 | 자막 (【】=시안) |
|---|---|---|---|
| 1 | 0–2 | 0.0–2.0 | 로봇 손이 【카드 마술】을 한다 |
| 2 | 2–4 | 2.0–4.0 | 눈 깜짝할 새 【카드 바꾸기】 |
| 3 | 4–6 | 7.0–9.0 | 만든 곳 【LinkerBot】 |
| 4 | 6–8 | 9.0–11.0 | 2023년 창업한 【중국】 회사 |
| 5 | 8–10 | 17.5–19.5 (렌더에서 조정) | 로봇 손 이름은 【O30】 |
| … | | | |
| 10 | 18–20 | 36.0–38.0 | 【730g】에 정밀도 0.2mm |
| 11 | 20–22 | 42.0–44.0 | 휴머노이드의 【손】으로 쓰는 부품 |

**④ 대본 승인** → 주인이 승인 (평가 카드, 아웃라인 3줄 포함).

**⑤ 렌더 설정 JSON** → `work/render-1212eve/linkerhand-o30-card-magic.json` (발췌)
```json
{
 "slug": "linkerhand-o30-card-magic",
 "out_dir": "finished/linkerhand-o30-card-magic",
 "no_tts": true,
 "title": ["카드 마술을 하는", "로봇 손"],
 "title_hl": 1, "hl_color": "#5CE1E6",
 "sub_size": 66, "sub_chars": 20, "sfx_max": 2,
 "checked_date": "2026-12-12 Asia/Seoul",
 "credit_line": "영상: LinkerBot 공식 YouTube (2026.10.04)",
 "lines": [
  {"text": "로봇 손이 카드 마술을 한다", "kw": "카드 마술", "dur": 2, "sfx": "whoosh@start"},
  {"text": "눈 깜짝할 새 카드 바꾸기", "kw": "카드 바꾸기", "dur": 2},
  ...
  {"text": "이번엔 동전 사라지기", "kw": "동전", "dur": 2, "sfx": "pop@start"},
  ...
  {"text": "휴머노이드의 손으로 쓰는 부품", "kw": "손", "dur": 2}
 ],
 "shots": [
  {"src": "work/c1212eve2/src/yt_3LhLPtGVqqg.mp4", "start": 0,  "zoom": "none", "dur": 2},
  {"src": "work/c1212eve2/src/yt_3LhLPtGVqqg.mp4", "start": 2,  "zoom": "none", "dur": 2},
  {"src": "work/c1212eve2/src/yt_3LhLPtGVqqg.mp4", "start": 7,  "zoom": "none", "dur": 2},
  ...
  {"src": "work/c1212eve2/src/yt_3LhLPtGVqqg.mp4", "start": 42, "zoom": "none", "dur": 2}
 ],
 "sources": [{"name": "LinkerBot — We taught a robotic hand to do card tricks. Don't blink (49.8초)",
              "url": "https://www.youtube.com/watch?v=3LhLPtGVqqg", "license": "제조사 공식 채널 영상",
              "usage": "11컷", "risk": "중간 — 재사용 허락 표기 없음"}],
 "facts": [{"claim": "...", "source": "Interesting Engineering 2026-10-05", "url": "...", "quote": "...", "checked": "✅"}],
 "notes": ["나레이션·TTS 없음. 자막 전용. 효과음 2개. BGM 없음."],
 "upload": {"titles": ["카드 마술을 하는 로봇 손", "로봇 손이 보여 준 카드 마술", "관절 20개 로봇 손의 마술"],
            "description": "", "hashtags": ["#로봇손", "#LinkerBot", "#카드마술", "#로봇", "#shorts"]}
}
```
(전체 파일은 위 경로에 있다. shots는 lines와 같은 개수·같은 dur로 1:1이며, 자막과 화면이 안 맞으면 `start` 만 바꾼다. 실제로 5·6·7번 컷의 start를 17.5/10.5/12.5 로 조정했다. ETH 사다리 예제(`work/render-1212eve/eth-acp-ladder-climb.json`)는 한 줄에 컷 하나가 아니라 `speed`, `crop`, `fit`, 여러 소스를 섞은 고급 예다.)

**⑥ 렌더**
```bash
cd /workspace/shorts-auto
.venv/bin/python work/ad-ilbun-4to6/run.py work/render-1212eve/linkerhand-o30-card-magic.json > work/render-1212eve/linkerhand-o30-card-magic.log 2>&1
tail -2 work/render-1212eve/linkerhand-o30-card-magic.log
# {"status": "done", "final": ".../finished/linkerhand-o30-card-magic/final.mp4", "duration": 22.0, "lufs": -12.9, "avg_cut": 2.0, "pron": 1.0}
```

**⑦ 검사**
- `finished/linkerhand-o30-card-magic/contact.jpg` 로 12프레임 확인, 특정 프레임은 `ffmpeg -ss 13 -i final.mp4 -frames:v 1 /tmp/f.jpg`.
- 발견: "카드에서 장난감 차를 꺼내고" 자막 구간(12~14초)에 소스 17.5–19.5초를 썼더니 화면이 흐린 전환/카드만 든 장면 → 자동차 카드를 조작하는 소스 12.5–14.5초로 변경 후 재렌더.
- meta.json: 원본 사용 21.5초/49.8초 = **43%** (<50% OK), 길이 22.0초.
- LUFS: 렌더 직후 -12.9 → 9-2의 보정으로 **-14.0**.

**⑧ 영상 평가 카드** (결과물과 같은 턴): 항목 = "LinkerBot 로봇 손 마술 (22초) — 오프닝: 로봇 손 두 개가 카드를 바꾸치기 / 중간: 중국 LinkerBot O30, 관절 20개로 장난감 차·동전 마술 / 엔딩: 730g·정밀도 0.2mm 휴머노이드용 손" → 주인 **승인**.

**⑨ 업로드 메모** → `finished/linkerhand-o30-card-magic/upload.md` (12장 형식). 주인이 직접 업로드.

---

## 12. 업로드 메모(upload.md) 형식

`finished/<slug>/upload.md` 는 렌더 때 자동 초안이 만들어지지만 설명란이 비어 있고 옛 문구가 섞일 수 있어서, **렌더 후 항상 손으로 다시 쓴다.** (자동 초안의 "AI 음성" 줄은 run.py가 지워 준다. **AI 음성 고지는 쓰지 않는다 — 나레이션이 없으므로.**)

### 12-1. 비광고 영상
```
# 업로드 메모 — <slug> (업로드는 사용자가 직접) · 비광고

## 제목 후보
1. ... #shorts
2. ... #shorts
3. ... #shorts

## 설명란 (복붙용)
(코드블록 안에)
배경 설명 2~3문장 (누가·무엇을·언제·수치. 출처 있는 사실만)
(출처: 기관/매체명)

광고·협찬 아님.

📌 출처
- <원본 영상 제목> — <URL>

효과음: Freesound CC0. 원 제작사는 이 영상을 보증하지 않습니다.

#해시태그 ... #shorts

## 해시태그

## 메모
- 나레이션 없음(화면 자막만), BGM 없음 — 업로드 때 유튜브 편집기에서 음악 추가.
- 자막-화면 대응 확인 결과, 바꾼 점
- 저작권: 공식/허락 필요, 위험도(낮음/중간/높음)
- 길이 22.0초 · -14.0 LUFS · 원본 사용 21.5초/49.8초 (43%)
```
- 제목 후보는 3개, 모두 끝에 `#shorts`. 1번은 화면 제목과 같은 문장이 좋다.
- 설명란 출처 표기: 원본 제목+URL, 소스 라이선스 라벨. **허락 필요** 소스는 메모에 "허락 필요"와 요청 방법을 적는다.

### 12-2. 광고(쿠팡 파트너스) 영상
위 형식에 아래를 더한다 (예: `finished/shift-moonwalkers-dusk/upload.md` — 쿠팡 판매 미확인이라 비광고 기준 + 광고 전환 초안 포함).
- **상품명**, **원화 가격** (확인일·출처 포함), 쿠팡 검색어. 업로드 직전에 가격·재고를 다시 확인하라고 적는다.
- **고정 댓글(복붙용)** — 정확히 이 형식:
```
<상품명>
[여기에 쿠팡 파트너스 링크]
미국 판매가 1,199달러, 약 159만 원        ← 가격 줄(원화)
이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.
```
- 링크 자리는 반드시 `[여기에 쿠팡 파트너스 링크]` 로 두고, 주인이 쿠팡 파트너스(AF9601302)에서 링크를 만들어 넣는다. 우리는 링크를 지어내지 않는다.
- 설명란에도 수수료 고지 문구를 유지하고, 업로드 체크에 "YouTube Studio ‘유료 프로모션 포함’ 체크"를 적는다.
- 영상 마지막 자막은 **"가격은 약 N원"** (영상 안에서 이미 말함).
- 쿠팡 판매가 확인되지 않으면 **비광고로 업로드하도록 권하고**, 주인이 쿠팡에서 확인해 주면 광고용으로 바꾼다 (설명란의 "광고·협찬 아님." 삭제 + 고지 문구 추가).
- AliExpress 링크가 생기면 같은 자리에 추가하고 해당 제휴 고지 문구를 쓴다 (문구는 주인 확인).

### 12-3. fact_check.md
설정의 `facts` 로 자동 생성된다 (주장·출처 링크·원문 인용·확인 표시). 새 숫자를 자막에 넣을 때마다 facts에도 한 줄 추가한다.

---

## 13. 주인 취향 요약

### 승인된 것 (예)
- **Meta Muse Charm** (소형 AI 기기)
- **회식 카우보이 휴머노이드 춤 대결** (12/12 오후 후보 #2 — 출처 미확인이라 보류 중)
- **ETH 취리히 휴머노이드 사다리 오르기** (2배속으로 시작, 연구 배경 설명)
- **Shift Moonwalkers Dusk 전동 바퀴 신발** (가격 "약 159만 원" 엔딩)
- **LinkerBot LinkerHand O30 카드 마술**
- **다이슨 카메라 칫솔 CameraJet**, **HaloBraid 머리 땋는 로봇**, **나이키 하이퍼슬라이드 전자 슬리퍼** (밤 후보 — 대본 작성 단계)
- 뉴스 개요 #2, #3, #4 (스피드×톈궁, 부스터 골키퍼, 갤봇 DJ 등), 셀럽 v1 영상들(그러나 자막 전용으로 다시 만들라고 지시)

### 폐기된 것 (예)
- **잔잔한 제품 소개 광고 8편** (DJI 짐벌·포켓3, Apitor, Mirumi, Loona, EMO, Petato) — "노잼"
- **휴머노이드가 아닌 로봇**, 격투 기계, 바퀴 달린 비휴머노이드
- **액션캠/익스트림 시점** (GoPro, Insta360, DJI FPV, 윙슈트, 호버보드)
- **셀럽 v2 자막 영상 4편**(스피드 리얼스틸+미러, 스피드 브레이크댄스, 라페나 T800, 손흥민 아틀라스) — 이유 설명 없음(물어봤지만 답 없음)
- GENISOM NE01, 워커 S3·림엑스 영상, 뉴스 #1(REK×엔진AI)·#5(AnyShot), 12/5 스윕 #2–6·#8, 스피드×사람 같은 여성 로봇(밤 후보 #2)
- **AI가 만든 가짜 영상**, 재탕 영상, 군사·정치

### 반응이 좋았던 패턴
- 이번 12/12 저녁 후보: 신기하고 조회수 높은 것 + 정직하게 4개만 → "후보 5개 더 좋다 이번거 잘하네".
- 셀럽이 로봇/기기와 만나는 장면 (예: 스피드 vs 휴머노이드).
- 배경 설명이 있는 자막 (누구·왜·왜 중요한지).

### 주인이 화낸 포인트 (반복 금지)
- 평가 카드를 **같은 턴에** 안 붙임 / 카드에 버튼이 없음 / 카드에 아웃라인이 없음
- 대본이 "단순 상황 설명"
- 셀럽 영상인데 셀럽이 처음에 안 나옴
- 영상이 느리고 김, 나레이션이 깔림
- 이미 다룬 기능을 또 후보로 가져옴
- 후보를 10개 못 채우면서 억지로 채우거나 반대로 충분히 안 찾음

### 소통 방식
- **따뜻하고 가벼운 한국어(반말에 가까운 친근한 존댓말 톤), 절대 비꼬지 않는다.**
- 화났을 때: **짧게 사과하고 변명 없이 바로 행동.**
- 결과 보고는 짧게, 문제점은 솔직하게.

---

## 14. 파일·폴더 지도, 일일 루틴

```
/workspace/shorts-auto/
├─ work/
│  ├─ ad-ilbun-4to6/run.py        ★ 유일한 렌더 진입점 (no_tts 모드 포함)
│  │   ├─ run.py.bak-20261212     run.py 백업 (no_tts 추가 전)
│  │   ├─ build.py / ad_upload.py / finish.sh …  ⛔ TTS 시절 도구 (15장)
│  ├─ covered-features.md         ★ 이미 다룬 기능(중복 제외 목록)
│  ├─ candidates-YYYYMMDD-<시간대>.md   후보 파일 (예: candidates-20261212-night.md)
│  ├─ celeb-robot-20261212.md, news-sweep-2026120{5,12}.md   소싱 보고서
│  ├─ outlines-YYYYMMDD-<시간대>/<slug>.md   렌더 전 아웃라인 (예: outlines-20261212-eve/)
│  ├─ outlines-20261212/news-*-v2.md          뉴스 3편 자막 전용 v2 아웃라인
│  ├─ render-<배치>/<slug>.json (+ .log, .prenorm.mp4)   렌더 설정·로그 (예: render-1212eve/)
│  ├─ news-render-1212/, celeb-render-1212/   뉴스·셀럽 렌더 작업 (v2 json, audio_v2.py)
│  ├─ c1212eve2/src/              ★ 최근 소스 영상 보관 (yt_<ID>.mp4 등)
│  ├─ viral-<slug>/               렌더 중간 산출물 (shots/, box.mp4, viral.ass, mix.wav)
│  └─ …                           이전 배치 작업 폴더 (c1205*, c1212* 등)
├─ finished/<slug>/               ★ 완성본: final.mp4, contact.jpg, subs.srt, meta.json,
│                                    script.json, upload.md, fact_check.md
│                                 (뉴스는 final_v2.mp4, 셀럽 v2는 <slug>/v2/ 안 — 15장)
├─ assets/sfx/*.mp3, assets/index.json   효과음(CC0)과 색인, AUDIO_LICENSES.md
├─ fonts/                         Pretendard Black/ExtraBold, NotoSansKR
├─ viral.py, sa_common.py, sa_audio.py   run.py가 불러 쓰는 라이브러리 (직접 실행 금지)
├─ COPYRIGHT.md, README.md, SKILL_DRAFT.md
└─ (옛 CC 파이프라인: source.py, localize.py, run_batch.py, make_ad.py … — 지금은 안 씀)
```

### 일일 루틴
- **매일 07:00, 18:00 (KST)**: 후보 추천 루틴이 돈다. 루틴은 **먼저 `work/covered-features.md` 를 읽고**, 겹치는 기능은 찾지 않는다. 결과는 candidates 파일로 저장하고 번호 목록으로 보고하며, 후보 카드를 같은 턴에 붙인다. 후보를 낸 뒤에는 covered-features.md 맨 아래 proposed 섹션에 기능을 추가한다.
- 후보가 10개 안 되면 몇 개 통과했는지 정직하게 말한다.
- 소싱에 쓰는 보조 서비스: TubeAlfred(YouTube 검색) 크레딧은 현재 **0** 이라 yt-dlp 직접 검색을 쓴다.

---

## 15. 폐기된 옛 방식·아티팩트 (쓰지 말 것)

| 항목 | 상태 | 이유 |
|---|---|---|
| `run_ch.py`, `chlib.py` | ⛔ **절대 사용 금지** | 별도 AI 나레이터 채널용 (멘헤라·생성 배경·모니터 프레임) |
| 나레이션/TTS 방식 (edge-tts `ko-KR-HyunsuMultilingualNeural`, 6.47음절/초 등) | 폐기 (12/12) | 주인: "나레이션은 앞으로 깔지마, 자막만" |
| `viral.py` 직접 실행, `build.py`(TTS 길이 기준 컷 생성) | 폐기 | no_tts 패치는 run.py에만 있음 |
| `ad_upload.py` (광고 upload.md 덮어쓰기) | 폐기/참고만 | "AI 음성 고지" 문구가 들어 있고 TTS 시절 형식 — 12장 형식으로 직접 작성 |
| 옛 finished 영상 중 나레이션 있는 것 (celeb·news v1 final.mp4, 11/22~12/5 영상 다수) | 폐기/참고용 | 나레이션이 깔려 있음. 뉴스 3편은 `final_v2.mp4`(자막 전용), 셀럽 4편 v2는 폐기 판정 |
| 노란 강조색 레이아웃 (`#FFE14D` 기본값) | 폐기 | 노랑·분홍 금지, 시안 #5CE1E6 |
| `source.py/localize.py/run_batch.py` (CC 라이선스 영상 자동 더빙 파이프라인) | 옛 방식 | 지금은 사람이 소싱 → 아웃라인 → run.py |
| 고정 댓글에서 가격 확인 문구 | 폐기 | 가격은 영상 안에서 |
| 3~4줄 자막·긴 영상(40초대), 느린 템포 | 폐기 | 22초 자막 11줄이 기준 |

---

## 16. 납품 전 체크리스트

**후보 단계**
- [ ] covered-features.md의 B 목록과 겹치는 기능 없음, 후보 제안 후 proposed 섹션에 추가했다
- [ ] 10개 번호 목록(또는 "N개만 통과" 솔직히), 로봇/기기 절반, 광고:비광고 ≈ 1:2
- [ ] 각 후보: 링크·조회수·날짜·라벨(공식/허락 필요)·광고여부·원화 가격·한 줄 훅·3줄 아웃라인
- [ ] 제외 항목(액션캠, 군사, AI 가짜, 재탕 영상, 자율주행 …) 없음
- [ ] **평가 카드(승인/수정 필요/폐기)를 같은 턴에 붙였다** (항목당 아웃라인 포함, ≤8단계, 턴당 1개)

**대본 단계**
- [ ] 나레이션 없음, 자막 11줄 안팎, 줄당 ~16자, 줄마다 시안 강조 1개
- [ ] 배경(누구·왜·왜 중요) 포함, 모든 사실에 출처, 결과 단정 없음
- [ ] 셀럽이면 0~2초 첫 컷에 등장 + 첫 자막에 이름, 인용이면 그 사람 공식 영상
- [ ] 가격은 원화, 광고면 마지막 자막 "가격은 약 N원"
- [ ] 억지 반전 없음, 길이 약 21~24초, 원본당 50% 미만, 슬로모션 없음
- [ ] 아웃라인 승인 받음 (또는 주인이 "그냥 해"라고 함)

**렌더·검사**
- [ ] `work/ad-ilbun-4to6/run.py` 로만 렌더, `no_tts: true`, `hl_color: "#5CE1E6"`, `zoom: "none"` 명시
- [ ] 레이아웃: 검정 배경, 2줄 제목(흰+시안), 전폭 영상 띠, 한 줄 자막, 하단 작은 크레딧 — 멘헤라/생성 배경/모니터/노랑·분홍 없음
- [ ] contact.jpg와 주요 프레임 확인: 자막 ↔ 화면 일치, 훅이 0~2초에
- [ ] ffprobe 길이, meta.json 원본 사용률 < 50%
- [ ] **최종 파일을 직접 측정해 -14.0 LUFS ±0.3** (아니면 9-2 보정 후 숫자 갱신)
- [ ] 효과음 1~2개, BGM 없음

**전달**
- [ ] upload.md 작성 (제목 3개, 설명란, 출처, 크레딧, 저작권 라벨, 메모). 광고면 상품명 + 원화 가격 + 고정 댓글(`[여기에 쿠팡 파트너스 링크]` + 수수료 고지 문구 정확히)
- [ ] AI 음성 고지 없음
- [ ] 문제점(로봇이 작게 나옴 등)을 결과 보고에 솔직히 적었다
- [ ] **영상 평가 카드를 같은 턴에 붙였다**
- [ ] 업로드·게시·발송은 하지 않았다 (주인이 직접)
- [ ] 비밀번호·토큰·API 키는 문서·메모 어디에도 적지 않았다

---

*이 문서는 2026-12-12 기준 실제 박스의 스크립트(run.py, viral.py, sa_common.py), 설정(render-1212eve/*.json), 산출물(finished/*), 아웃라인·후보·covered-features 파일을 읽고 작성했다. 규칙이 바뀌면 주인의 최신 말을 우선하고 이 문서를 고친다.*
