#!/usr/bin/env python3
"""List PerkupStudio's public Shorts and flag ones missing from covered-features.md.

Reads only the public channel page (no login, no download).
Usage: python3 shorts/uploads.py [--all]
Prints one JSON object per short; with no flag, only shorts whose id is not in
covered-features.md (those need a row in section D before sourcing).
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

CHANNEL = "https://www.youtube.com/@PerkupStudio/shorts"
COVERED = Path(__file__).with_name("covered-features.md")
UA = {"User-Agent": "Mozilla/5.0", "Accept-Language": "ko-KR,ko"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=30).read().decode("utf8", "ignore")


def list_shorts():
    html = fetch(CHANNEL)
    out, seen = [], set()
    for m in re.finditer(r'"videoId":"([\w-]{11})"', html):
        vid = m.group(1)
        if vid in seen:
            continue
        seen.add(vid)
        tail = html[m.end():m.end() + 4000]
        t = re.search(r'"accessibilityText":"([^"]+?), 조회수', tail)
        out.append({"id": vid, "title": t.group(1) if t else "", "url": f"https://www.youtube.com/shorts/{vid}"})
    return out


def main(argv):
    shorts = list_shorts()
    covered = COVERED.read_text(encoding="utf8")
    for s in shorts:
        s["documented"] = s["id"] in covered
        if "--all" in argv or not s["documented"]:
            print(json.dumps(s, ensure_ascii=False))
    print(json.dumps({"total": len(shorts), "undocumented": sum(not s["documented"] for s in shorts)}))


if __name__ == "__main__":
    main(sys.argv[1:])
