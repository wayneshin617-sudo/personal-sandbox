"""PerkupStudio 쇼츠 렌더러 (자막 전용, 나레이션 없음).

    python3 shorts/render.py shorts/work/render-<배치>/<slug>.json

설정 JSON의 상대 경로는 shorts/ 폴더 기준이다. 마지막 줄에 결과 JSON을 출력한다.
"""
import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONTS = ROOT / "fonts"
SFX_INDEX = ROOT / "assets" / "index.json"

W, H, FPS = 1080, 1920, 30
BOX_Y, BOX = 400, 1080
BG = "0x0B0B0F"
FONT = "Pretendard Black"
DEFAULT_HL = "#5CE1E6"
TARGET_LUFS, TARGET_TP = -14.0, -1.5
SR = 48000

TITLE_SIZE, TITLE_Y, TITLE_GAP = 92, 78, 112
SUB_Y = 1536
CREDIT_SIZE, CREDIT_Y, CREDIT_SPLIT = 30, 1868, 52

VIDEO_ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


class ConfigError(Exception):
    pass


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.stderr.write(" ".join(map(str, cmd)) + "\n" + r.stderr[-3000:])
        raise RuntimeError(f"command failed: {cmd[0]}")
    return r


def probe_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(r.stdout.strip())


def has_audio(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)])
    return bool(r.stdout.strip())


def measure_loudness(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    summary = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summary)
    tp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary)
    to_f = lambda m: float("-inf") if m is None or m.group(1) == "-inf" else float(m.group(1))
    return to_f(i), to_f(tp)


def resolve(p):
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def ass_color(hex_color):
    h = hex_color.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&".upper()


def is_banned_color(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    yellow = r > 180 and g > 160 and b < 130
    pink = r > 180 and b > 110 and g < r - 60
    return yellow or pink


# ---------- 설정 검사 ----------

def load_config(path):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = []
    for key in ("slug", "title", "lines", "shots"):
        if key not in cfg:
            errors.append(f"'{key}' 필드가 없습니다")
    if errors:
        raise ConfigError("; ".join(errors))
    cfg.setdefault("out_dir", f"finished/{cfg['slug']}")
    cfg.setdefault("title_hl", 1)
    cfg.setdefault("hl_color", DEFAULT_HL)
    cfg.setdefault("sub_size", 66)
    cfg.setdefault("sub_chars", 20)
    cfg.setdefault("sfx_max", 2)
    cfg.setdefault("credit_line", "")

    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", cfg["hl_color"]):
        errors.append("hl_color는 #RRGGBB 형식이어야 합니다")
    elif is_banned_color(cfg["hl_color"]):
        errors.append(f"hl_color {cfg['hl_color']}는 노랑/분홍 계열이라 쓸 수 없습니다 (#5CE1E6 사용)")
    if len(cfg["title"]) != 2:
        errors.append("title은 2줄 [흰색, 강조색] 이어야 합니다")
    for i, ln in enumerate(cfg["lines"], 1):
        if float(ln.get("dur", 0)) <= 0:
            errors.append(f"lines[{i}] dur가 0 이하입니다")
        if ln.get("kw") and ln["kw"] not in ln["text"]:
            errors.append(f"lines[{i}] 강조 단어 '{ln['kw']}'가 자막 '{ln['text']}' 안에 없습니다")
    for j, sh in enumerate(cfg["shots"], 1):
        if float(sh.get("speed", 1.0)) < 1.0:
            errors.append(f"shots[{j}] speed {sh['speed']} < 1 (슬로모션 금지)")
        if not resolve(sh["src"]).exists():
            errors.append(f"shots[{j}] 소스 파일이 없습니다: {sh['src']}")
        if float(sh.get("dur", 0)) <= 0:
            errors.append(f"shots[{j}] dur가 0 이하입니다")
        if sh.get("zoom", "none") not in ("none", "in", "out", "punch"):
            errors.append(f"shots[{j}] zoom은 none/in/out/punch 중 하나입니다")
    if errors:
        raise ConfigError("; ".join(errors))
    return cfg


def fit_shot_durations(cfg):
    total = sum(float(l["dur"]) for l in cfg["lines"])
    shot_total = sum(float(s["dur"]) for s in cfg["shots"])
    scale = total / shot_total
    for s in cfg["shots"]:
        s["dur"] = float(s["dur"]) * scale
    return total, scale


# ---------- 영상 ----------

def shot_filter(sh, dur):
    speed = float(sh.get("speed", 1.0))
    f = [f"setpts=(PTS-STARTPTS)/{speed}"]
    if sh.get("cut_bottom"):
        f.append(f"crop=iw:ih*(1-{float(sh['cut_bottom'])}):0:0")
    if sh.get("crop"):
        x, y, w, h = (float(v) for v in sh["crop"])
        f.append(f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y}")
    if sh.get("eq"):
        f.append(f"eq={sh['eq']}")
    zoom = sh.get("zoom", "none")
    # zoompan 떨림을 줄이려고 2배로 키운 뒤 내려 찍는다
    big = BOX * 2
    if sh.get("fit"):
        f.append(f"scale={big}:{big}:force_original_aspect_ratio=decrease,"
                 f"pad={big}:{big}:(ow-iw)/2:(oh-ih)/2:color={BG}")
    else:
        px, py = float(sh.get("x", 0.5)), float(sh.get("y", 0.5))
        f.append(f"scale={big}:{big}:force_original_aspect_ratio=increase,"
                 f"crop={big}:{big}:(iw-{big})*{px}:(ih-{big})*{py}")
    frames = max(1, round(dur * FPS))
    if zoom == "none":
        f.append(f"scale={BOX}:{BOX}")
    else:
        z = {"in": f"1+0.10*on/{frames}",
             "out": f"1.10-0.10*on/{frames}",
             "punch": f"if(lt(on,{FPS // 5}),1.18-0.18*on/{FPS // 5},1)"}[zoom]
        f.append(f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={BOX}x{BOX}:fps={FPS}")
    f += [f"fps={FPS}", "format=yuv420p", "setsar=1"]
    return ",".join(f), frames


def render_shots(cfg, build):
    shots_dir = build / "shots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    parts = []
    for j, sh in enumerate(cfg["shots"], 1):
        src = resolve(sh["src"])
        dur = sh["dur"]
        speed = float(sh.get("speed", 1.0))
        vf, frames = shot_filter(sh, dur)
        out = shots_dir / f"s{j:02d}.mp4"
        if sh.get("still"):
            inp = ["-loop", "1", "-t", f"{dur:.3f}", "-i", str(src)]
        else:
            inp = ["-ss", f"{float(sh.get('start', 0)):.3f}", "-t", f"{dur * speed + 0.5:.3f}", "-i", str(src)]
        run(["ffmpeg", "-v", "error", "-y", *inp, "-vf", vf, "-frames:v", str(frames), "-an", "-r", str(FPS),
             *VIDEO_ENC, str(out)])
        parts.append(out)
    lst = build / "shots.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    box = build / "box.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(box)])
    return box


def source_usage(cfg):
    spans = {}
    for sh in cfg["shots"]:
        if sh.get("still"):
            continue
        start = float(sh.get("start", 0))
        spans.setdefault(sh["src"], []).append((start, start + sh["dur"] * float(sh.get("speed", 1.0))))
    usage = []
    for src, iv in spans.items():
        iv.sort()
        merged = [list(iv[0])]
        for a, b in iv[1:]:
            if a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        src_dur = probe_duration(resolve(src))
        used = sum(min(b, src_dur) - min(a, src_dur) for a, b in merged)
        usage.append({"src": src, "used_s": round(used, 2), "src_dur": round(src_dur, 2),
                      "ratio": round(used / src_dur, 3), "cuts": len(iv)})
    return usage


# ---------- 오디오 ----------

def line_starts(cfg):
    t, out = 0.0, []
    for ln in cfg["lines"]:
        out.append(t)
        t += float(ln["dur"])
    return out


def parse_sfx(cfg):
    index = json.loads(SFX_INDEX.read_text(encoding="utf-8"))
    events = []
    for ln, t0 in zip(cfg["lines"], line_starts(cfg)):
        if not ln.get("sfx"):
            continue
        for spec in str(ln["sfx"]).split(","):
            spec = spec.strip()
            m = re.fullmatch(r"([\w-]+)@(start|end|\+[\d.]+)(?::(-?[\d.]+))?", spec)
            if not m:
                raise ConfigError(f"sfx 형식 오류: '{spec}' (예: whoosh@start, pop@+0.5:-3)")
            name, at, db = m.group(1), m.group(2), m.group(3)
            if name not in index:
                raise ConfigError(f"없는 효과음: '{name}' (있는 것: {', '.join(sorted(index))})")
            when = t0 if at == "start" else t0 + float(ln["dur"]) - 0.3 if at == "end" else t0 + float(at[1:])
            gain = float(index[name]["gain_db"]) + 2 + (float(db) if db else 0)
            events.append({"name": name, "t": round(when, 3), "gain_db": gain,
                           "file": str(ROOT / "assets" / index[name]["file"]),
                           "lead": float(index[name].get("lead_silence", 0))})
    events.sort(key=lambda e: e["t"])
    return events[: int(cfg["sfx_max"])]


def build_audio(cfg, total, build):
    """효과음 + (선택) 컷별 원음을 섞고 -14 LUFS / TP -1.5로 맞춘다."""
    inputs, labels, filters = [], [], []
    k = 0
    t = 0.0
    for sh in cfg["shots"]:
        db = sh.get("audio")
        if db is not None and float(sh.get("speed", 1.0)) == 1.0 and not sh.get("still") and has_audio(resolve(sh["src"])):
            inputs += ["-ss", f"{float(sh.get('start', 0)):.3f}", "-t", f"{sh['dur']:.3f}", "-i", str(resolve(sh["src"]))]
            d = int(t * 1000)
            filters.append(f"[{k}:a]aresample={SR},aformat=channel_layouts=stereo,volume={float(db)}dB,"
                           f"afade=t=in:d=0.03,afade=t=out:st={max(sh['dur'] - 0.05, 0):.3f}:d=0.05,"
                           f"adelay={d}|{d}[a{k}]")
            labels.append(f"[a{k}]")
            k += 1
        t += sh["dur"]
    events = parse_sfx(cfg)
    for e in events:
        inputs += ["-ss", f"{e['lead']:.3f}", "-i", e["file"]]
        d = int(e["t"] * 1000)
        filters.append(f"[{k}:a]aresample={SR},aformat=channel_layouts=stereo,volume={e['gain_db']}dB,"
                       f"adelay={d}|{d}[a{k}]")
        labels.append(f"[a{k}]")
        k += 1
    inputs += ["-f", "lavfi", "-t", f"{total:.3f}", "-i", f"anullsrc=r={SR}:cl=stereo"]
    labels.append(f"[{k}:a]")
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest,"
                   f"atrim=0:{total:.3f}[mix]")
    raw = build / "mix_raw.wav"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[mix]",
         "-ar", str(SR), "-c:a", "pcm_s24le", str(raw)])

    out = build / "mix_norm.wav"
    if not labels[:-1]:
        shutil.copy(raw, out)
        return out, events, None
    # 대부분 무음인 효과음 트랙은 loudnorm의 동적 모드가 엇나가서 측정 → 게인 → 리미터로 직접 맞춘다
    cur = raw
    for step in range(3):
        i, tp = measure_loudness(cur)
        if math.isinf(i):
            break
        if abs(i - TARGET_LUFS) <= 0.1 and tp <= TARGET_TP + 0.05:
            break
        gain = TARGET_LUFS - i
        nxt = build / f"mix_n{step}.wav"
        # AAC 인코딩에서 피크가 0.1~0.3dB 올라가서 0.5dB 여유를 둔다
        limit = 10 ** ((TARGET_TP - 0.5) / 20)
        run(["ffmpeg", "-v", "error", "-y", "-i", str(cur), "-af",
             f"volume={gain:.2f}dB,alimiter=limit={limit:.4f}:level=disabled:attack=1:release=50",
             "-ar", str(SR), "-c:a", "pcm_s24le", str(nxt)])
        cur = nxt
    shutil.copy(cur, out)
    return out, events, measure_loudness(out)


# ---------- 자막 ----------

def ass_time(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def ass_escape(s):
    return s.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def split_line(text, limit):
    if len(text) <= limit:
        return [text]
    words, chunks, cur = text.split(" "), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > limit:
            chunks.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        chunks.append(cur)
    return chunks


def sub_events(cfg):
    """(start, end, text, kw) — 긴 줄은 sub_chars 기준으로 나눠 시간도 나눈다."""
    out = []
    for ln, t0 in zip(cfg["lines"], line_starts(cfg)):
        parts = split_line(ln["text"], int(cfg["sub_chars"]))
        dur = float(ln["dur"]) / len(parts)
        for n, p in enumerate(parts):
            out.append((t0 + n * dur, t0 + (n + 1) * dur, p, ln.get("kw", "")))
    return out


def highlight(text, kw, hl):
    if kw and kw in text:
        a, b = text.split(kw, 1)
        return f"{ass_escape(a)}{{\\c{hl}}}{ass_escape(kw)}{{\\c&H00FFFFFF&}}{ass_escape(b)}"
    return ass_escape(text)


def credit_lines(credit):
    if len(credit) <= CREDIT_SPLIT or " · " not in credit:
        return [credit] if credit else []
    parts = credit.split(" · ")
    mid = max(range(1, len(parts)), key=lambda n: -abs(len(" · ".join(parts[:n])) - len(" · ".join(parts[n:]))))
    return [" · ".join(parts[:mid]), " · ".join(parts[mid:])]


def write_ass(cfg, total, path):
    hl = ass_color(cfg["hl_color"])
    end = ass_time(total)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,{FONT},{TITLE_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,40,40,0,1
Style: Sub,{FONT},{int(cfg['sub_size'])},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,5,0,8,30,30,0,1
Style: Credit,{FONT},{CREDIT_SIZE},&H00A0A0A0,&H00A0A0A0,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for n, line in enumerate(cfg["title"]):
        color = f"{{\\c{hl}}}" if n == int(cfg["title_hl"]) else ""
        ev.append(f"Dialogue: 0,0:00:00.00,{end},Title,,0,0,0,,{{\\pos({W // 2},{TITLE_Y + n * TITLE_GAP})}}"
                  f"{color}{ass_escape(line)}")
    pop = "{\\fscx92\\fscy92\\t(0,120,\\fscx106\\fscy106)\\t(120,220,\\fscx100\\fscy100)}"
    for a, b, text, kw in sub_events(cfg):
        ev.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Sub,,0,0,0,,{{\\pos({W // 2},{SUB_Y})}}{pop}"
                  f"{highlight(text, kw, hl)}")
    cl = credit_lines(cfg["credit_line"])
    if cl:
        ev.append(f"Dialogue: 0,0:00:00.00,{end},Credit,,0,0,0,,{{\\pos({W // 2},{CREDIT_Y})}}"
                  + "\\N".join(ass_escape(c) for c in cl))
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def write_srt(cfg, path):
    rows = [f"{n}\n{srt_time(a)} --> {srt_time(b)}\n{text}\n" for n, (a, b, text, _) in enumerate(sub_events(cfg), 1)]
    path.write_text("\n".join(rows), encoding="utf-8")


# ---------- 합성 / 산출물 ----------

def compose(cfg, total, box, audio, ass, final):
    fontsdir = str(FONTS).replace(":", r"\:")
    ass_arg = str(ass).replace(":", r"\:")
    vf = (f"color=c={BG}:s={W}x{H}:r={FPS}:d={total:.3f}[bg];"
          f"[0:v]setpts=PTS-STARTPTS[box];"
          f"[bg][box]overlay=0:{BOX_Y}:shortest=0:eof_action=pass,"
          f"ass=filename='{ass_arg}':fontsdir='{fontsdir}',format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(box), "-i", str(audio), "-filter_complex", vf,
         "-map", "[v]", "-map", "1:a", "-t", f"{total:.3f}", "-r", str(FPS), *VIDEO_ENC,
         "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", str(final)])


def contact_sheet(final, total, out):
    step = total / 12
    run(["ffmpeg", "-v", "error", "-y", "-i", str(final), "-vf",
         f"fps=1/{step:.4f},scale=270:-1,tile=6x2:padding=6:color=white", "-frames:v", "1", "-q:v", "3", str(out)])


def write_upload_md(cfg, meta, path):
    up = cfg.get("upload", {})
    titles = up.get("titles") or [" ".join(cfg["title"])]
    tags = " ".join(up.get("hashtags", []))
    src_rows = "\n".join(f"- {s.get('name', '')} — {s.get('url', '')}" for s in cfg.get("sources", []))
    lic = "\n".join(f"- {s.get('name', '')}: {s.get('license', '')} / 위험도 {s.get('risk', '')}" for s in cfg.get("sources", []))
    usage = " · ".join(f"{Path(u['src']).name} {u['used_s']}초/{u['src_dur']}초 ({round(u['ratio'] * 100)}%)"
                       for u in meta["usage"])
    lufs = "측정 불가" if meta["lufs"] is None else f"{meta['lufs']:.1f} LUFS"
    body = f"""# 업로드 메모 — {cfg['slug']} (업로드는 사용자가 직접) · 자동 초안

> 렌더가 만든 초안입니다. 설명란은 비어 있으니 손으로 다시 씁니다 (인수인계서 12장 형식).

## 제목 후보
{chr(10).join(f"{n}. {t} #shorts" for n, t in enumerate(titles[:3], 1))}

## 설명란 (복붙용)
```
{up.get('description', '')}

📌 출처
{src_rows}

효과음: 자체 제작. 원 제작사는 이 영상을 보증하지 않습니다.

{tags}
```

## 해시태그
{tags}

## 메모
- 나레이션 없음(화면 자막만), BGM 없음 — 업로드 때 유튜브 편집기에서 음악 추가.
- 저작권:
{lic}
- 길이 {meta['duration']:.1f}초 · {lufs} · 원본 사용 {usage}
"""
    path.write_text(body, encoding="utf-8")


def write_fact_check(cfg, path):
    rows = ["# 팩트체크 — " + cfg["slug"], "", f"확인일: {cfg.get('checked_date', '')}", "",
            "| # | 주장 | 출처 | 원문 인용 | 확인 |", "|---|---|---|---|---|"]
    for n, f in enumerate(cfg.get("facts", []), 1):
        src = f"[{f.get('source', '')}]({f.get('url', '')})" if f.get("url") else f.get("source", "")
        rows.append(f"| {n} | {f.get('claim', '')} | {src} | {f.get('quote', '')} | {f.get('checked', '')} |")
    if cfg.get("notes"):
        rows += ["", "## 메모"] + [f"- {n}" for n in cfg["notes"]]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def render(config_path):
    cfg = load_config(config_path)
    total, scale = fit_shot_durations(cfg)
    out_dir = resolve(cfg["out_dir"])
    build = ROOT / "work" / f"build-{cfg['slug']}"
    out_dir.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)

    box = render_shots(cfg, build)
    audio, events, loud = build_audio(cfg, total, build)
    ass = build / "subs.ass"
    write_ass(cfg, total, ass)
    final = out_dir / "final.mp4"
    compose(cfg, total, box, audio, ass, final)

    lufs, tp = measure_loudness(final)
    usage = source_usage(cfg)
    warnings = []
    if scale != 1.0:
        warnings.append(f"shots dur 합계가 lines와 달라 {scale:.3f}배로 맞췄습니다")
    for u in usage:
        if u["ratio"] >= 0.5:
            warnings.append(f"원본 사용률 50% 이상: {u['src']} {round(u['ratio'] * 100)}%")
    if not math.isinf(lufs) and abs(lufs - TARGET_LUFS) > 0.3:
        warnings.append(f"LUFS {lufs:.1f} (목표 -14.0 ±0.3)")
    # 길이는 이야기에 맞춘다(22초 고정 아님). 쇼츠 상한만 확인한다.
    if total > 60:
        warnings.append(f"길이 {total:.1f}초 (쇼츠 상한 60초 초과)")

    meta = {
        "slug": cfg["slug"],
        "duration": round(probe_duration(final), 2),
        "lufs": None if math.isinf(lufs) else round(lufs, 1),
        "true_peak": None if math.isinf(tp) else round(tp, 1),
        "avg_cut": round(total / len(cfg["shots"]), 2),
        "lines": len(cfg["lines"]),
        "sfx": [{"name": e["name"], "t": e["t"]} for e in events],
        "shots": [{"src": s["src"], "start": float(s.get("start", 0)), "dur": round(s["dur"], 3),
                   "speed": float(s.get("speed", 1.0)), "zoom": s.get("zoom", "none")} for s in cfg["shots"]],
        "usage": usage,
        "warnings": warnings,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    shutil.copy(config_path, out_dir / "script.json")
    write_srt(cfg, out_dir / "subs.srt")
    contact_sheet(final, total, out_dir / "contact.jpg")
    if not (out_dir / "upload.md").exists():
        write_upload_md(cfg, meta, out_dir / "upload.md")
    write_fact_check(cfg, out_dir / "fact_check.md")
    return {"status": "done", "final": str(final), "duration": meta["duration"], "lufs": meta["lufs"],
            "avg_cut": meta["avg_cut"], "usage_max": max((u["ratio"] for u in usage), default=0),
            "warnings": warnings}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--check-only", action="store_true", help="설정만 검사하고 렌더하지 않는다")
    args = ap.parse_args()
    try:
        if args.check_only:
            cfg = load_config(args.config)
            total, _ = fit_shot_durations(cfg)
            parse_sfx(cfg)
            result = {"status": "ok", "duration": total, "usage": source_usage(cfg)}
        else:
            result = render(args.config)
    except ConfigError as e:
        result = {"status": "config_error", "error": str(e)}
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(2)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
