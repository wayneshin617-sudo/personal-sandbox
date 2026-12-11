"""로컬 전용 HTTP 서버. 화면(static)과 JSON API를 함께 제공한다."""

from __future__ import annotations

import io
import json
import mimetypes
import os
import re
import subprocess
import sys
import tempfile
import traceback
import zipfile
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import workbook as wbk
from .store import Store

STATIC = Path(__file__).parent / "static"
MAX_UPLOAD = 30 * 1024 * 1024


def open_path(path: Path):
    if sys.platform.startswith("win"):
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


ARCHIVE_COLUMNS = [
    ("청구월", "ym"),
    ("저장일시", "saved_at"),
    ("동", "dong"),
    ("호", "ho"),
    ("이름", "name"),
    ("전월 청구금", "prev_bill"),
    ("계좌이체", "transfer"),
    ("현금", "cash"),
    ("납부 합계", "paid"),
    ("미수/과납", "unpaid"),
    ("전월 검침", "meter_prev"),
    ("금월 검침", "meter_cur"),
    ("사용량(톤)", "usage"),
    ("수도요금", "water_fee"),
    ("금월 청구금", "total"),
]


def archive_workbook(store: Store, rows: list[dict], title: str) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "세대별 목록"
    head_fill = PatternFill("solid", fgColor="E8EEF6")
    ws.append([h for h, _ in ARCHIVE_COLUMNS])
    with store._conn() as c:
        snaps = {r["id"]: json.loads(r["snapshot"]) for r in c.execute("SELECT id, snapshot FROM saves").fetchall()}
    for save in rows:
        for unit in snaps.get(save["id"], []):
            rec = {**unit, "ym": save["ym"], "saved_at": save["saved_at"].replace("T", " ")}
            ws.append([rec.get(k) for _, k in ARCHIVE_COLUMNS])
    money_cols = {"prev_bill", "transfer", "cash", "paid", "unpaid", "water_fee", "total"}
    for i, (h, key) in enumerate(ARCHIVE_COLUMNS, start=1):
        col = get_column_letter(i)
        ws[f"{col}1"].font = Font(bold=True)
        ws[f"{col}1"].fill = head_fill
        ws[f"{col}1"].alignment = Alignment(horizontal="center")
        ws.column_dimensions[col].width = 19 if key == "saved_at" else 12
        if key in money_cols:
            for cell in ws[col][1:]:
                cell.number_format = "#,##0"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    sm = wb.create_sheet("월별 요약")
    sm.append(["청구월", "저장일시", "세대 수", "금월 청구 합계", "미수 세대", "파일"])
    for save in rows:
        sm.append(
            [
                save["ym"],
                save["saved_at"].replace("T", " "),
                len(snaps.get(save["id"], [])),
                save["total"],
                save["unpaid_units"],
                save["name"],
            ]
        )
    for i, w in enumerate([10, 19, 9, 16, 10, 26], start=1):
        col = get_column_letter(i)
        sm.column_dimensions[col].width = w
        sm[f"{col}1"].font = Font(bold=True)
        sm[f"{col}1"].fill = head_fill
    for cell in sm["D"][1:]:
        cell.number_format = "#,##0"
    sm.append([])
    sm.append([title])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class Handler(BaseHTTPRequestHandler):
    store: Store

    def log_message(self, fmt, *args):
        if os.environ.get("BILL_DEBUG"):
            super().log_message(fmt, *args)

    # ------------------------------------------------------------ 응답 도우미

    def _send(self, status: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status=200):
        self._send(status, json.dumps(data, ensure_ascii=False, default=str).encode("utf-8"), "application/json; charset=utf-8")

    def _file(self, data: bytes, filename: str, ctype: str):
        ascii_name = re.sub(r"[^A-Za-z0-9_.-]", "_", filename)
        disp = f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename)}"
        self._send(200, data, ctype, {"Content-Disposition": disp})

    def _body_json(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def _guard_origin(self) -> bool:
        """다른 웹사이트가 이 로컬 서버에 쓰기 요청을 보내지 못하게 막는다."""
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        host = self.headers.get("Host", "")
        return urlparse(origin).netloc == host

    def _route(self, method: str):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        parts = [p for p in url.path.split("/") if p]
        try:
            if method != "GET" and not self._guard_origin():
                return self._json({"error": "허용되지 않은 요청입니다."}, 403)
            if not parts or parts[0] != "api":
                return self._static(url.path)
            return self._api(method, parts[1:], q)
        except (wbk.WorkbookError, ValueError) as e:
            return self._json({"error": str(e)}, 400)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._json({"error": f"처리 중 오류가 났습니다: {e}"}, 500)

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_DELETE(self):
        self._route("DELETE")

    # ------------------------------------------------------------ 정적 파일

    def _static(self, path: str):
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        target = (STATIC / rel).resolve()
        if STATIC.resolve() not in target.parents or not target.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)

    # ------------------------------------------------------------ API

    def _api(self, method: str, p: list[str], q: dict):
        st = self.store
        if method == "GET" and p == ["state"]:
            scan_notes = getattr(self.server, "scan_notes", [])
            self.server.scan_notes = []
            return self._json(
                {
                    "data_dir": str(st.dir),
                    "prev_dir": str(st.folder("prev")),
                    "out_dir": str(st.folder("out")),
                    "months": st.months(),
                    "scan_notes": scan_notes,
                }
            )

        if method == "POST" and p == ["scan"]:
            return self._json({"notes": st.scan_prev_folder(), "months": st.months()})

        if p[:1] == ["months"] and len(p) >= 2:
            ym = p[1]
            wbk.parse_ym(ym)
            rest = p[2:]
            if method == "GET" and not rest:
                return self._json(st.month_detail(ym))
            if method == "DELETE" and not rest:
                st.delete_month(ym)
                return self._json({"ok": True})
            if method == "POST" and rest == ["inputs"]:
                body = self._body_json()
                st.update_inputs(ym, body.get("changes") or {}, body.get("due_date"))
                return self._json(st.month_detail(ym))
            if method == "POST" and rest == ["save"]:
                body = self._body_json()
                if body.get("changes") or body.get("due_date"):
                    st.update_inputs(ym, body.get("changes") or {}, body.get("due_date"))
                saved = st.save_month(ym)
                return self._json({"saved": saved, "detail": st.month_detail(ym)})
            if method == "POST" and rest == ["fill-prev-bill"]:
                st.fill_prev_bill(ym)
                return self._json(st.month_detail(ym))
            if method == "POST" and rest == ["next"]:
                return self._json(st.start_next_month(ym))

        if method == "POST" and p == ["import"]:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_UPLOAD:
                raise wbk.WorkbookError("엑셀 파일 크기가 올바르지 않습니다.")
            ym = q.get("ym") or wbk.guess_ym_from_filename(q.get("name", ""))
            if not ym:
                raise wbk.WorkbookError("청구월을 정해 주세요.")
            data = self.rfile.read(n)
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
                f.write(data)
                tmp = f.name
            try:
                return self._json(st.import_workbook(tmp, ym))
            finally:
                os.unlink(tmp)

        if method == "GET" and p == ["guess-month"]:
            return self._json({"ym": wbk.guess_ym_from_filename(q.get("name", ""))})

        if p[:1] == ["saves"] and len(p) == 3:
            path, name = st.save_file(int(p[1]))
            if method == "GET" and p[2] == "download":
                return self._file(path.read_bytes(), name, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            if method == "POST" and p[2] == "open":
                open_path(path)
                return self._json({"ok": True})

        if method == "POST" and p == ["open-folder"]:
            open_path(st.folder(q.get("which", "")))
            return self._json({"ok": True})

        if p[:1] == ["archive"]:
            start, end = q.get("start"), q.get("end")
            if not start or not end:
                raise wbk.WorkbookError("시작일과 종료일을 골라 주세요.")
            basis = q.get("basis", "saved")
            latest = q.get("all") != "1"
            rows = st.archive(start, end, basis, latest)
            if method == "GET" and len(p) == 1:
                return self._json({"rows": rows})
            label = f"{start}~{end}"
            if method == "GET" and p[1:] == ["export.xlsx"]:
                basis_txt = "청구월" if basis == "month" else "저장일"
                data = archive_workbook(st, rows, f"조회 조건: {basis_txt} {start} ~ {end}, 만든 시각 {datetime.now():%Y-%m-%d %H:%M}")
                return self._file(data, f"고지서 목록 {label}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            if method == "GET" and p[1:] == ["export.zip"]:
                buf = io.BytesIO()
                used = set()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                    for r in rows:
                        fp = st.dir / r["file"]
                        if not fp.exists():
                            continue
                        name = r["name"] if latest else Path(r["file"]).name
                        if name in used:
                            name = Path(r["file"]).name
                        used.add(name)
                        z.write(fp, name)
                return self._file(buf.getvalue(), f"고지서 파일 {label}.zip", "application/zip")

        return self._json({"error": "없는 주소입니다."}, 404)


def make_server(store: Store, host="127.0.0.1", port=8765) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"store": store})
    last_err = None
    for p in [port] + list(range(port + 1, port + 20)) if port else [0]:
        try:
            return ThreadingHTTPServer((host, p), handler)
        except OSError as e:
            last_err = e
    raise last_err  # type: ignore[misc]
