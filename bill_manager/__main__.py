"""실행: python -m bill_manager  (창을 닫아도 서버는 이 콘솔을 닫을 때까지 돈다)"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

from .server import make_server
from .store import Store


def _app_browser() -> str | None:
    """주소창 없는 앱 창으로 열 수 있는 Edge/Chrome 경로."""
    candidates = []
    if sys.platform.startswith("win"):
        for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if base:
                candidates += [
                    Path(base) / "Microsoft/Edge/Application/msedge.exe",
                    Path(base) / "Google/Chrome/Application/chrome.exe",
                ]
    for c in candidates:
        if c.exists():
            return str(c)
    for name in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def open_window(url: str):
    exe = _app_browser()
    if exe:
        try:
            subprocess.Popen([exe, f"--app={url}", "--window-size=1440,920"])
            return
        except OSError:
            pass
    webbrowser.open(url)


def main(argv=None):
    ap = argparse.ArgumentParser(description="고지서 관리")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--data-dir", default=None, help="자료 폴더 (기본: 문서/고지서관리)")
    ap.add_argument("--no-window", action="store_true", help="창을 자동으로 열지 않음")
    args = ap.parse_args(argv)

    store = Store(args.data_dir)
    httpd = make_server(store, port=args.port)
    httpd.scan_notes = store.scan_prev_folder()
    for note in httpd.scan_notes:
        print("전월 자료:", note)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    print(f"고지서 관리 실행 중: {url}")
    print(f"자료 폴더: {store.dir}")
    print("끝내려면 이 창을 닫거나 Ctrl+C 를 누르세요.")
    if not args.no_window:
        threading.Timer(0.6, open_window, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
