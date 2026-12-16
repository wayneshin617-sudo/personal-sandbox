"""YouTube 공개 페이지에서 후보 확인용 메타(제목·채널·조회수·날짜·길이)를 읽는다. 다운로드는 하지 않는다.

    python3 shorts/ytmeta.py video <ID 또는 URL> ...
    python3 shorts/ytmeta.py search "검색어" [--recent] [--n 12]
"""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
                                               "Cookie": "CONSENT=YES+1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "ignore")


def video_id(s):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([\w-]{11})", s)
    return m.group(1) if m else s


def first(pattern, text):
    m = re.search(pattern, text)
    return m.group(1) if m else None


def video(vid):
    vid = video_id(vid)
    html = fetch(f"https://www.youtube.com/watch?v={vid}&hl=en")
    views = first(r'"originalViewCount":"(\d+)"', html) or first(r'"viewCount":"(\d+)"', html)
    return {
        "id": vid,
        "title": first(r'"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', html),
        "channel": first(r'"videoOwnerRenderer":\{"thumbnail".{0,1500}?"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', html),
        "views": int(views) if views else None,
        "date": first(r'"publishDate":\{"simpleText":"([^"]+)"', html) or first(r'"dateText":\{"simpleText":"([^"]+)"', html),
        "url": f"https://www.youtube.com/watch?v={vid}",
    }


def search(query, recent=False, n=12):
    sp = "&sp=EgQIBRAB" if recent else ""
    html = fetch(f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}&hl=en{sp}")
    out, seen = [], set()
    for chunk in html.split('"videoRenderer":{"videoId":"')[1:]:
        vid, body = chunk[:11], chunk[:12000]
        if vid in seen:
            continue
        seen.add(vid)
        out.append({
            "id": vid,
            "title": first(r'"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', body),
            "channel": first(r'"longBylineText":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', body),
            "views": first(r'"viewCountText":\{"simpleText":"([^"]+)"', body),
            "length": first(r'"lengthText":\{.{0,120}?"simpleText":"([^"]+)"', body),
            "published": first(r'"publishedTimeText":\{"simpleText":"([^"]+)"', body),
        })
        if len(out) >= n:
            break
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("video")
    v.add_argument("ids", nargs="+")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--recent", action="store_true", help="이번 주 업로드만")
    s.add_argument("--n", type=int, default=12)
    a = ap.parse_args()
    if a.cmd == "video":
        for i in a.ids:
            try:
                print(json.dumps(video(i), ensure_ascii=False))
            except Exception as e:
                print(json.dumps({"id": i, "error": str(e)}, ensure_ascii=False))
    else:
        for row in search(a.query, a.recent, a.n):
            print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
