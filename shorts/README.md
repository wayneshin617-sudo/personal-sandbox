# PerkupStudio 쇼츠 제작 도구

작업 규칙 전체는 `HANDOFF.md`(인수인계서)에 있다. 이 폴더는 그 문서를 기준으로 이 저장소에 다시 만든 렌더 도구다.
이전 Grok 봇 서버(`/workspace/shorts-auto/`)의 파일은 가져오지 못했다.

## 렌더

```bash
python3 shorts/render.py --check-only shorts/work/render-<배치>/<slug>.json   # 설정만 검사
python3 shorts/render.py shorts/work/render-<배치>/<slug>.json                # 렌더 (약 1분)
```

- 필요한 것: `ffmpeg`(libass, loudnorm, ebur128, zoompan 포함), Python 3.10 이상. 추가 패키지는 없다.
- 설정 JSON 형식은 인수인계서 8-3장과 같다. 상대 경로는 `shorts/` 기준이다.
- 결과: `shorts/finished/<slug>/` 에 `final.mp4, contact.jpg, subs.srt, meta.json, script.json, upload.md(초안), fact_check.md`.
- 마지막 줄 JSON의 `warnings` 에 원본 사용률 50% 이상, LUFS 벗어남, 길이 21~24초 밖 같은 문제가 나온다.
- 시험 설정: `work/render-test/eth-ladder-pipeline-test.json` (ETH 공식 클립, 업로드 금지).

## 인수인계서와 다른 점

| 항목 | 인수인계서 | 여기 |
|---|---|---|
| 렌더 진입점 | `work/ad-ilbun-4to6/run.py` (+ viral.py) | `shorts/render.py` 하나 |
| `zoom` 생략 시 | `in` | `none` (최근 영상 기준) |
| `hl_color` 생략 시 | 노랑 `#FFE14D` | 시안 `#5CE1E6`. 노랑·분홍 계열은 설정 오류로 막는다 |
| `speed < 1` | 금지(규칙) | 설정 오류로 막는다 |
| LUFS 보정 | 렌더 후 따로 9-2 절차 | 렌더 안에서 측정 → 게인 → 리미터로 -14 LUFS / TP -2 에 맞춘다 |
| 효과음 | Freesound CC0 38개 | ffmpeg 합성음 12개 (`assets/make_sfx.py`). 설명란 문구는 "효과음: 자체 제작" |
| 이미 다룬 기능 | `work/covered-features.md` (#57까지) | `covered-features.md` 복원본 — 빠진 항목이 있을 수 있다 |
| `no_tts` | 필수 true | 받기만 하고 무시한다 (항상 자막 전용) |

## 소스 영상

- 이 클라우드 서버에서는 YouTube가 봇 확인으로 막힌다. 인수인계서 규칙대로 쿠키·로그인 우회는 하지 않는다.
  YouTube에만 있는 원본은 주인이 받아서 올려 주거나, 공식 사이트·연구팀 페이지의 mp4를 쓴다.
- 원본은 `work/src/` 에 둔다. mp4·wav와 중간 산출물(`work/build-*`)은 git에 올리지 않는다.
