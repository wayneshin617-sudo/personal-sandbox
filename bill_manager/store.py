"""월별 입력값·계산 결과·저장 파일 기록 (SQLite + 파일 폴더)."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from . import workbook as wbk

INPUT_FIELDS = ["prev_bill", "transfer", "cash", "meter_prev", "meter_cur", "usage_override", "prev_usage"]


APP_FOLDER = "고지서관리"
PREV_DIR = "전월 자료"        # 예전 고지서 엑셀을 넣어 두는 곳. 시작할 때 자동으로 가져온다.
OUT_DIR = "월별 고지서"       # 저장할 때마다 만들어지는 고지서 파일
BASE_DIR = "기준 파일"        # 달마다 쓰는 원본 엑셀 (프로그램 내부용)
DB_NAME = "고지서기록.db"
README_NAME = "이 폴더 안내.txt"
README_TEXT = f"""고지서 관리 프로그램의 자료 폴더입니다.

{PREV_DIR}  : 예전 달 고지서 엑셀(예: 고지서 26년 10월분.xlsx)을 여기에 넣어 두세요.
             파일 이름에 'OO년 O월'이 있으면 프로그램을 켤 때 그 달로 자동으로 가져옵니다.
{OUT_DIR}  : 저장할 때마다 만들어지는 고지서 파일이 달별 폴더로 쌓입니다.
{BASE_DIR}  : 프로그램이 쓰는 원본입니다. 고치거나 지우지 마세요.
{DB_NAME} : 입력값 기록입니다. 지우지 마세요.

이 폴더째 복사해 두면 백업이 됩니다.
"""


def _documents_dir() -> Path:
    if sys.platform.startswith("win"):
        try:
            import ctypes
            from ctypes import wintypes

            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:  # 5 = 내 문서
                return Path(buf.value)
        except Exception:  # noqa: BLE001
            pass
    docs = Path.home() / "Documents"
    return docs if docs.is_dir() else Path.home()


def default_data_dir() -> Path:
    env = os.environ.get("BILL_DATA_DIR")
    if env:
        return Path(env)
    legacy = Path.home() / APP_FOLDER
    if (legacy / "bills.db").exists() or (legacy / DB_NAME).exists():
        return legacy
    return _documents_dir() / APP_FOLDER


class Store:
    def __init__(self, data_dir: str | Path | None = None):
        self.dir = Path(data_dir) if data_dir else default_data_dir()
        for d in (PREV_DIR, OUT_DIR, BASE_DIR):
            (self.dir / d).mkdir(parents=True, exist_ok=True)
        if not (self.dir / README_NAME).exists():
            (self.dir / README_NAME).write_text(README_TEXT, encoding="utf-8-sig")
        self.db_path = self.dir / DB_NAME
        self._migrate_english_names()
        self._layout_cache: dict[tuple[str, float], wbk.Layout] = {}
        with self._conn() as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS months (
                    ym TEXT PRIMARY KEY,
                    base_file TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '[]'
                );
                CREATE TABLE IF NOT EXISTS entries (
                    ym TEXT NOT NULL,
                    unit TEXT NOT NULL,
                    prev_bill INTEGER, transfer INTEGER, cash INTEGER,
                    meter_prev INTEGER, meter_cur INTEGER,
                    usage_override INTEGER, prev_usage INTEGER,
                    PRIMARY KEY (ym, unit)
                );
                CREATE TABLE IF NOT EXISTS saves (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ym TEXT NOT NULL,
                    saved_at TEXT NOT NULL,
                    file TEXT NOT NULL,
                    total INTEGER NOT NULL,
                    unpaid_units INTEGER NOT NULL,
                    snapshot TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS scanned (
                    name TEXT PRIMARY KEY,
                    size INTEGER NOT NULL,
                    mtime REAL NOT NULL
                );
                """
            )

    def _migrate_english_names(self):
        """초기 버전의 영어 폴더(bases, files, bills.db)를 한글 이름으로 옮긴다."""
        old_db = self.dir / "bills.db"
        if not old_db.exists() or self.db_path.exists():
            return
        for old, new in (("bases", BASE_DIR), ("files", OUT_DIR)):
            src = self.dir / old
            if src.is_dir():
                for item in src.iterdir():
                    shutil.move(str(item), str(self.dir / new / item.name))
                src.rmdir()
        os.replace(old_db, self.db_path)
        with self._conn() as c:
            c.execute("UPDATE months SET base_file = ? || substr(base_file, 6) WHERE base_file LIKE 'bases/%'", (BASE_DIR,))
            c.execute("UPDATE saves SET file = ? || substr(file, 6) WHERE file LIKE 'files/%'", (OUT_DIR,))

    def folder(self, which: str) -> Path:
        return {"prev": self.dir / PREV_DIR, "out": self.dir / OUT_DIR}.get(which, self.dir)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    # ------------------------------------------------------------ 기준 파일

    def layout_for(self, ym: str) -> wbk.Layout:
        path = self.base_path(ym)
        key = (str(path), path.stat().st_mtime)
        if key not in self._layout_cache:
            self._layout_cache[key] = wbk.read_layout(path)
        return self._layout_cache[key]

    def base_path(self, ym: str) -> Path:
        row = self._month_row(ym)
        return self.dir / row["base_file"]

    def _month_row(self, ym: str):
        with self._conn() as c:
            row = c.execute("SELECT * FROM months WHERE ym=?", (ym,)).fetchone()
        if not row:
            raise wbk.WorkbookError(f"{ym} 청구월이 아직 없습니다.")
        return row

    # ------------------------------------------------------------ 월 목록

    def months(self) -> list[dict]:
        with self._conn() as c:
            rows = c.execute(
                """SELECT m.ym, m.updated_at, m.due_date,
                          (SELECT MAX(saved_at) FROM saves s WHERE s.ym=m.ym) AS last_saved
                   FROM months m ORDER BY m.ym DESC"""
            ).fetchall()
        return [dict(r) for r in rows]

    def import_workbook(self, src: str | Path, ym: str) -> dict:
        """엑셀 파일을 그 달의 기준 파일로 등록하고 수동 입력값을 가져온다."""
        rel = f"{BASE_DIR}/{_month_label(ym)}.xlsx"
        tmp = self.dir / f"{BASE_DIR}/{_month_label(ym)} 가져오는 중.xlsx"
        shutil.copyfile(src, tmp)
        try:
            layout, inputs, notes = wbk.read_inputs(tmp, ym)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
        os.replace(tmp, self.dir / rel)
        notes = notes + layout.warnings
        now = _now()
        with self._conn() as c:
            c.execute("DELETE FROM entries WHERE ym=?", (ym,))
            c.execute(
                """INSERT INTO months (ym, base_file, due_date, created_at, updated_at, notes)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(ym) DO UPDATE SET base_file=excluded.base_file,
                     updated_at=excluded.updated_at, notes=excluded.notes""",
                (ym, rel, wbk.default_due_date(ym).isoformat(), now, now, json.dumps(notes, ensure_ascii=False)),
            )
            self._write_entries(c, ym, inputs)
        return {"ym": ym, "notes": notes, "units": len(layout.units)}

    def start_next_month(self, ym: str) -> dict:
        """지난달 저장 결과로 다음 달을 만든다.

        전월 청구금 = 지난달 금월 청구금, 전월 검침 = 지난달 금월 검침,
        전월 사용량 = 지난달 사용량. 납부액과 금월 검침은 비운다.
        """
        nxt = wbk.shift_ym(ym, 1)
        with self._conn() as c:
            if c.execute("SELECT 1 FROM months WHERE ym=?", (nxt,)).fetchone():
                raise wbk.WorkbookError(f"{nxt} 청구월이 이미 있습니다.")
            last = c.execute(
                "SELECT file FROM saves WHERE ym=? ORDER BY id DESC LIMIT 1", (ym,)
            ).fetchone()
        if not last:
            raise wbk.WorkbookError(f"{ym}을 먼저 저장해 주세요. 저장한 파일이 다음 달의 기준이 됩니다.")
        detail = self.month_detail(ym)
        missing = [r for r in detail["rows"] if "검침 미입력" in r["flags"]]
        inputs = {}
        for r in detail["rows"]:
            inputs[r["key"]] = {
                "prev_bill": r["total"],
                "transfer": None,
                "cash": None,
                "meter_prev": r["input"]["meter_cur"],
                "meter_cur": None,
                "usage_override": None,
                "prev_usage": r["usage"],
            }
        rel = f"{BASE_DIR}/{_month_label(nxt)}.xlsx"
        shutil.copyfile(self.dir / last["file"], self.dir / rel)
        notes = []
        if missing:
            notes.append(
                f"{ym} 금월 검침이 비어 있던 {len(missing)}세대는 전월 검침이 비어 있습니다: "
                + ", ".join(f"{r['dong']}동 {r['ho']}호" for r in missing[:10])
            )
        now = _now()
        with self._conn() as c:
            c.execute(
                "INSERT INTO months (ym, base_file, due_date, created_at, updated_at, notes) VALUES (?,?,?,?,?,?)",
                (nxt, rel, wbk.default_due_date(nxt).isoformat(), now, now, json.dumps(notes, ensure_ascii=False)),
            )
            self._write_entries(c, nxt, inputs)
        return {"ym": nxt, "notes": notes}

    def delete_month(self, ym: str):
        with self._conn() as c:
            c.execute("DELETE FROM entries WHERE ym=?", (ym,))
            c.execute("DELETE FROM months WHERE ym=?", (ym,))

    # ------------------------------------------------------------ 입력·계산

    def _write_entries(self, c, ym: str, inputs: dict[str, dict]):
        for unit, it in inputs.items():
            vals = [_to_int(it.get(f)) for f in INPUT_FIELDS]
            c.execute(
                f"""INSERT INTO entries (ym, unit, {", ".join(INPUT_FIELDS)})
                    VALUES (?,?,{",".join("?" * len(INPUT_FIELDS))})
                    ON CONFLICT(ym, unit) DO UPDATE SET
                    {", ".join(f"{f}=excluded.{f}" for f in INPUT_FIELDS)}""",
                [ym, unit, *vals],
            )

    def inputs(self, ym: str) -> dict[str, dict]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM entries WHERE ym=?", (ym,)).fetchall()
        return {r["unit"]: {f: r[f] for f in INPUT_FIELDS} for r in rows}

    def update_inputs(self, ym: str, changes: dict[str, dict], due_date: str | None = None):
        layout = self.layout_for(ym)
        known = layout.by_key()
        current = self.inputs(ym)
        for unit, ch in changes.items():
            if unit not in known:
                raise wbk.WorkbookError(f"알 수 없는 세대입니다: {unit}")
            item = current.setdefault(unit, {f: None for f in INPUT_FIELDS})
            for f, v in ch.items():
                if f in INPUT_FIELDS:
                    item[f] = _to_int(v)
        with self._conn() as c:
            self._write_entries(c, ym, {u: current[u] for u in changes})
            if due_date:
                date.fromisoformat(due_date)
                c.execute("UPDATE months SET due_date=? WHERE ym=?", (due_date, ym))
            c.execute("UPDATE months SET updated_at=? WHERE ym=?", (_now(), ym))

    def month_detail(self, ym: str) -> dict:
        row = self._month_row(ym)
        layout = self.layout_for(ym)
        inputs = self.inputs(ym)
        results = wbk.compute(layout, inputs)
        for r in results:
            r["input"] = inputs.get(r["key"], {f: None for f in INPUT_FIELDS})
            u = layout.by_key()[r["key"]]
            r["pay_names"] = u.pay_names
            r["has_meter"] = u.meter_side is not None
        with self._conn() as c:
            saves = [
                dict(s)
                for s in c.execute(
                    "SELECT id, saved_at, total, unpaid_units FROM saves WHERE ym=? ORDER BY id DESC", (ym,)
                ).fetchall()
            ]
        y, m = wbk.parse_ym(ym)
        py, pm = wbk.parse_ym(wbk.shift_ym(ym, -1))
        return {
            "ym": ym,
            "label": f"{y}년 {m}월분",
            "prev_label": f"{pm}월",
            "month": m,
            "rate": layout.rate,
            "due_date": row["due_date"],
            "notes": json.loads(row["notes"] or "[]"),
            "file_name": wbk.file_name_for(ym),
            "rows": results,
            "saves": saves,
            "summary": _summary(results),
            "prev_check": self._prev_check(ym, results),
        }

    def _prev_totals(self, ym: str) -> dict[str, int] | None:
        """앞 달의 세대별 금월 청구금. 저장본이 있으면 마지막 저장본 기준."""
        prev = wbk.shift_ym(ym, -1)
        with self._conn() as c:
            if not c.execute("SELECT 1 FROM months WHERE ym=?", (prev,)).fetchone():
                return None
            row = c.execute("SELECT snapshot FROM saves WHERE ym=? ORDER BY id DESC LIMIT 1", (prev,)).fetchone()
        if row:
            return {u["unit"]: u["total"] for u in json.loads(row["snapshot"])}
        return {r["key"]: r["total"] for r in wbk.compute(self.layout_for(prev), self.inputs(prev))}

    def _prev_check(self, ym: str, results: list[dict]) -> dict | None:
        totals = self._prev_totals(ym)
        if totals is None:
            return None
        diff = [r for r in results if r["key"] in totals and totals[r["key"]] != r["input"].get("prev_bill")]
        return {
            "prev_label": _month_label(wbk.shift_ym(ym, -1)),
            "mismatch": len(diff),
            "examples": [f"{r['dong']}동 {r['ho']}호" for r in diff[:5]],
        }

    def fill_prev_bill(self, ym: str) -> int:
        """전월 청구금을 앞 달 금월 청구금으로 채운다."""
        totals = self._prev_totals(ym)
        if totals is None:
            raise wbk.WorkbookError(f"{_month_label(wbk.shift_ym(ym, -1))} 자료가 없습니다.")
        self.update_inputs(ym, {k: {"prev_bill": v} for k, v in totals.items() if k in self.layout_for(ym).by_key()})
        return len(totals)

    # ------------------------------------------------------------ 저장

    def save_month(self, ym: str, tag: str = "") -> dict:
        row = self._month_row(ym)
        detail = self.month_detail(ym)
        stamp = datetime.now().strftime("%Y-%m-%d %H시%M분%S초")
        rel = f"{OUT_DIR}/{_month_label(ym)}/{wbk.file_name_for(ym)[:-5]} ({tag}{stamp} 저장).xlsx"
        wbk.write_month(
            self.dir / row["base_file"],
            self.dir / rel,
            ym,
            self.inputs(ym),
            date.fromisoformat(row["due_date"]),
        )
        snapshot = [
            {
                "unit": r["key"],
                "dong": r["dong"],
                "ho": r["ho"],
                "name": r["name"],
                **{k: r["input"].get(k) for k in INPUT_FIELDS},
                "usage": r["usage"],
                "water_fee": r["water_fee"],
                "paid": r["paid"],
                "unpaid": r["unpaid"],
                "total": r["total"],
            }
            for r in detail["rows"]
        ]
        s = detail["summary"]
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO saves (ym, saved_at, file, total, unpaid_units, snapshot) VALUES (?,?,?,?,?,?)",
                (ym, _now(), rel, s["total"], s["unpaid_units"], json.dumps(snapshot, ensure_ascii=False)),
            )
            save_id = cur.lastrowid
        return {"id": save_id, "file": rel, "name": wbk.file_name_for(ym)}

    def save_file(self, save_id: int) -> tuple[Path, str]:
        with self._conn() as c:
            row = c.execute("SELECT ym, file FROM saves WHERE id=?", (save_id,)).fetchone()
        if not row:
            raise wbk.WorkbookError("저장 기록을 찾지 못했습니다.")
        return self.dir / row["file"], wbk.file_name_for(row["ym"])

    def latest_save(self, ym: str) -> int | None:
        with self._conn() as c:
            row = c.execute("SELECT id FROM saves WHERE ym=? ORDER BY id DESC LIMIT 1", (ym,)).fetchone()
        return row["id"] if row else None

    # ------------------------------------------------------------ 기간 조회

    def archive(self, start: str, end: str, basis: str = "saved", latest_only: bool = True) -> list[dict]:
        """기간 안의 저장 기록. basis='saved'는 저장일, 'month'는 청구월(그 달 1일) 기준."""
        d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
        with self._conn() as c:
            rows = [dict(r) for r in c.execute("SELECT * FROM saves ORDER BY ym, id").fetchall()]
        picked = []
        for r in rows:
            if basis == "month":
                y, m = wbk.parse_ym(r["ym"])
                d = date(y, m, 1)
            else:
                d = datetime.fromisoformat(r["saved_at"]).date()
            if d0 <= d <= d1:
                picked.append(r)
        if latest_only:
            last = {}
            for r in picked:
                last[r["ym"]] = r
            picked = list(last.values())
        for r in picked:
            r["name"] = wbk.file_name_for(r["ym"])
            r["exists"] = (self.dir / r["file"]).exists()
        return picked


    # ------------------------------------------------------------ 전월 자료 폴더

    def scan_prev_folder(self) -> list[str]:
        """'전월 자료' 폴더의 엑셀 중 아직 없는 달을 가져와 저장 파일로 남긴다."""
        msgs = []
        folder = self.dir / PREV_DIR
        existing = {m["ym"] for m in self.months()}
        with self._conn() as c:
            seen = {r["name"]: (r["size"], r["mtime"]) for r in c.execute("SELECT * FROM scanned")}
        for f in sorted(folder.glob("*.xlsx")):
            if f.name.startswith("~$"):
                continue
            st = f.stat()
            if seen.get(f.name) == (st.st_size, st.st_mtime):
                continue
            ym = wbk.guess_ym_from_filename(f.name)
            if not ym:
                msgs.append(f"{f.name}: 파일 이름에서 'OO년 O월'을 찾지 못해 건너뛰었습니다.")
            elif ym in existing:
                msgs.append(f"{f.name}: {_month_label(ym)}이 이미 있어 건너뛰었습니다. 바꾸려면 '엑셀 가져오기'를 쓰세요.")
            else:
                try:
                    self.import_workbook(f, ym)
                    self.save_month(ym, tag="전월 자료에서 가져옴 ")
                    existing.add(ym)
                    msgs.append(f"{f.name}: {_month_label(ym)}으로 가져왔습니다.")
                except Exception as e:  # noqa: BLE001
                    msgs.append(f"{f.name}: 가져오지 못했습니다 ({e}).")
                    continue
            with self._conn() as c:
                c.execute(
                    "INSERT OR REPLACE INTO scanned (name, size, mtime) VALUES (?,?,?)",
                    (f.name, st.st_size, st.st_mtime),
                )
        return msgs


def _month_label(ym: str) -> str:
    y, m = wbk.parse_ym(ym)
    return f"{y}년 {m}월분"


def _summary(results: list[dict]) -> dict:
    return {
        "units": len(results),
        "meter_done": sum(1 for r in results if r["has_meter"] and r["usage"] is not None),
        "meter_needed": sum(1 for r in results if r["has_meter"]),
        "paid_units": sum(1 for r in results if r["paid"]),
        "paid_sum": sum(r["paid"] for r in results),
        "prev_bill_sum": sum((r["input"].get("prev_bill") or 0) for r in results),
        "water_sum": sum(r["water_fee"] or 0 for r in results),
        "unpaid_units": sum(1 for r in results if r["unpaid"] > 0),
        "unpaid_sum": sum(r["unpaid"] for r in results if r["unpaid"] > 0),
        "total": sum(r["total"] for r in results),
        "flagged": sum(1 for r in results if r["flags"]),
    }


def _to_int(v):
    if v is None or v == "":
        return None
    if isinstance(v, str):
        v = v.replace(",", "").strip()
        if v == "":
            return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise wbk.WorkbookError(f"숫자가 아닙니다: {v!r}")
    return int(f) if f.is_integer() else f


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")
