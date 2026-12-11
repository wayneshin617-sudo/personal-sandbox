"""월별 입력값·계산 결과·저장 파일 기록 (SQLite + 파일 폴더)."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from . import workbook as wbk

INPUT_FIELDS = ["prev_bill", "transfer", "cash", "meter_prev", "meter_cur", "usage_override", "prev_usage"]


def default_data_dir() -> Path:
    env = os.environ.get("BILL_DATA_DIR")
    return Path(env) if env else Path.home() / "고지서관리"


class Store:
    def __init__(self, data_dir: str | Path | None = None):
        self.dir = Path(data_dir) if data_dir else default_data_dir()
        (self.dir / "bases").mkdir(parents=True, exist_ok=True)
        (self.dir / "files").mkdir(parents=True, exist_ok=True)
        self.db_path = self.dir / "bills.db"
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
                """
            )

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
        wbk.parse_ym(ym)
        rel = f"bases/{ym}.xlsx"
        tmp = self.dir / f"bases/{ym}.importing.xlsx"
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
        rel = f"bases/{nxt}.xlsx"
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
        }

    # ------------------------------------------------------------ 저장

    def save_month(self, ym: str) -> dict:
        row = self._month_row(ym)
        detail = self.month_detail(ym)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        rel = f"files/{ym}/{wbk.file_name_for(ym)[:-5]} ({stamp}).xlsx"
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
