import json
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, datetime
from pathlib import Path

import openpyxl

from bill_manager import workbook as wbk
from bill_manager.server import make_server
from bill_manager.store import Store
from tests import bill_fixture


class BillManagerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / "고지서 26년 11월분_TEMPLATE.xlsx"
        self.units = bill_fixture.build(self.src)
        self.store = Store(self.tmp / "data")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _fill(self, ym, extra=None):
        d = self.store.month_detail(ym)
        changes = {r["key"]: {"meter_cur": r["input"]["meter_prev"] + 5} for r in d["rows"]}
        for key, ch in (extra or {}).items():
            changes.setdefault(key, {}).update(ch)
        self.store.update_inputs(ym, changes)
        return self.store.month_detail(ym)

    def test_layout_follows_formulas(self):
        layout = wbk.read_layout(self.src)
        self.assertEqual(len(layout.units), len(self.units))
        self.assertEqual(layout.rate, 1270)
        u = layout.by_key()
        self.assertEqual((u["가-101"].meter_side, u["가-101"].meter_row), ("E", 3))
        self.assertEqual((u["나-102"].meter_side, u["나-102"].meter_row), ("L", 4))
        self.assertEqual(u["가-102"].fixed["R"], -10800)
        self.assertEqual(u["가-201"].fixed_text["E"], "주인납부")

    def test_import_uses_next_tab_when_meter_tab_is_last_month(self):
        res = self.store.import_workbook(self.src, "2026-11")
        self.assertIn("다음달", res["notes"][0])
        inp = self.store.inputs("2026-11")
        self.assertEqual(inp["가-101"]["meter_prev"], 1010)
        self.assertIsNone(inp["가-101"]["meter_cur"])
        self.assertIsNone(inp["가-101"]["cash"])  # #REF! 수식은 값이 아니다
        self.assertEqual(inp["가-102"]["transfer"], 101000)

    def test_import_same_month_keeps_override(self):
        self.store.import_workbook(self.src, "2026-10")
        inp = self.store.inputs("2026-10")
        self.assertEqual(inp["나-102"]["usage_override"], 12)
        self.assertEqual(inp["가-101"]["meter_cur"], 1010)

    def test_compute_matches_sheet_formulas(self):
        self.store.import_workbook(self.src, "2026-11")
        d = self._fill("2026-11", {"가-102": {"meter_cur": 1110 + 8, "transfer": 101000, "cash": 500}})
        r = {x["key"]: x for x in d["rows"]}["가-102"]
        self.assertEqual(r["usage"], 8)
        self.assertEqual(r["water_fee"], wbk.excel_round(8 * 1270, -2))  # 10160 -> 10200
        self.assertEqual(r["water_fee"], 10200)
        self.assertEqual(r["unpaid"], 101000 - 101500)
        expected = sum(bill_fixture.FEES.values()) + 10200 + (-10800) + (101000 - 101500)
        self.assertEqual(r["total"], expected)
        owner = {x["key"]: x for x in d["rows"]}["가-201"]
        self.assertEqual(owner["items"]["E"], 0)

    def test_negative_and_missing_meter_are_flagged(self):
        self.store.import_workbook(self.src, "2026-11")
        self.store.update_inputs("2026-11", {"가-101": {"meter_cur": 1000}})
        rows = {x["key"]: x for x in self.store.month_detail("2026-11")["rows"]}
        self.assertTrue(any("음수" in f for f in rows["가-101"]["flags"]))
        self.assertIn("검침 미입력", rows["가-102"]["flags"])

    def test_save_writes_labels_and_inputs(self):
        self.store.import_workbook(self.src, "2026-11")
        self._fill("2026-11", {"가-101": {"cash": 7000}, "나-101": {"usage_override": 3}})
        saved = self.store.save_month("2026-11")
        path = self.store.dir / saved["file"]
        self.assertEqual(saved["name"], "고지서 26년 11월분.xlsx")
        wb = openpyxl.load_workbook(path)
        m, n, p, b, f = wb["수도검침"], wb["수도검침 (다음달)"], wb["납부내역"], wb["고지서"], wb["관리비"]
        self.assertEqual((m["L1"].value, m["C2"].value, m["D2"].value, m["O1"].value), (11, "10월말검침", "11월말검침", "11월 말 검침예정"))
        self.assertEqual(m["I20"].value, "26/11/1 ~ 26/11/30 사용량")
        self.assertEqual(m["D3"].value, 1015)
        self.assertEqual(m["E3"].value, '=IF(D3="","",D3-C3)')
        self.assertEqual(m["L3"].value, 3)
        self.assertEqual((n["L1"].value, n["C2"].value, n["C3"].value, n["D3"].value, n["F3"].value), (12, "11월말검침", 1015, None, 5))
        self.assertEqual(p["F1"].value, "11월 납부 금액(계좌이체)")
        self.assertEqual(p["G2"].value, 7000)
        self.assertEqual(b["F7"].value, "2026년 11월분")
        self.assertEqual(b["D17"].value, datetime(2026, 12, 25))
        self.assertEqual(b["B23"].value, "2026 년          월          일")
        self.assertEqual(f["V3"].value, 100000)
        self.assertEqual(f["C14"].value, "월분")
        self.assertEqual(f["B14"].value, 11)
        self.assertTrue(wb.calculation.fullCalcOnLoad)

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice 없음")
    def test_saved_file_recalculates_to_same_totals(self):
        self.store.import_workbook(self.src, "2026-11")
        d = self._fill("2026-11", {"가-101": {"cash": 7000}, "나-101": {"usage_override": 3}})
        saved = self.store.save_month("2026-11")
        out = self.tmp / "recalc"
        subprocess.run(
            ["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out), str(self.store.dir / saved["file"])],
            check=True, capture_output=True, timeout=180,
        )
        wb = openpyxl.load_workbook(next(out.glob("*.xlsx")), data_only=True)
        fee = wb["관리비"]
        layout = self.store.layout_for("2026-11")
        for u, r in zip(layout.units, d["rows"]):
            self.assertEqual(fee[f"N{u.fee_row}"].value, r["total"], u.key)

    def test_next_month_carries_bill_and_readings(self):
        self.store.import_workbook(self.src, "2026-11")
        with self.assertRaises(wbk.WorkbookError):
            self.store.start_next_month("2026-11")
        d = self._fill("2026-11")
        self.store.save_month("2026-11")
        res = self.store.start_next_month("2026-11")
        self.assertEqual(res["ym"], "2026-12")
        prev = {r["key"]: r for r in d["rows"]}
        nxt = self.store.inputs("2026-12")
        for key, it in nxt.items():
            self.assertEqual(it["prev_bill"], prev[key]["total"])
            self.assertEqual(it["meter_prev"], prev[key]["input"]["meter_cur"])
            self.assertEqual(it["prev_usage"], prev[key]["usage"])
            self.assertIsNone(it["transfer"])
            self.assertIsNone(it["meter_cur"])
        self._fill("2026-12")
        saved = self.store.save_month("2026-12")
        wb = openpyxl.load_workbook(self.store.dir / saved["file"])
        self.assertEqual(wb["고지서"]["F7"].value, "2026년 12월분")
        self.assertEqual(wb["고지서"]["D17"].value, datetime(2027, 1, 25))
        self.assertEqual(wb["고지서"]["B23"].value[:4], "2027")
        self.assertEqual(wb["납부내역"]["H1"].value, "12월 납부 금액")
        self.assertEqual(wb["수도검침"]["C2"].value, "11월말검침")

    def test_archive_by_period(self):
        self.store.import_workbook(self.src, "2026-11")
        self._fill("2026-11")
        self.store.save_month("2026-11")
        self.store.save_month("2026-11")
        today = date.today().isoformat()
        self.assertEqual(len(self.store.archive(today, today)), 1)
        self.assertEqual(len(self.store.archive(today, today, latest_only=False)), 2)
        self.assertEqual(len(self.store.archive("2026-11-01", "2026-11-30", basis="month")), 1)
        self.assertEqual(self.store.archive("2026-12-01", "2026-12-31", basis="month"), [])

    def test_month_helpers(self):
        self.assertEqual(wbk.shift_ym("2026-12", 1), "2027-01")
        self.assertEqual(wbk.shift_ym("2027-01", -1), "2026-12")
        self.assertEqual(wbk.guess_ym_from_filename("고지서 26년 11월분_TEMPLATE.xlsx"), "2026-11")
        self.assertEqual(wbk.excel_round(10795, -2), 10800)
        self.assertEqual(wbk.excel_round(-650, -2), -700)


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / "고지서 26년 11월분.xlsx"
        bill_fixture.build(self.src)
        self.httpd = make_server(Store(self.tmp / "data"), port=0)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def req(self, path, data=None, method=None, headers=None):
        body = json.dumps(data).encode() if isinstance(data, dict) else data
        r = urllib.request.Request(self.base + path, data=body, method=method, headers=headers or {})
        with urllib.request.urlopen(r) as resp:
            raw = resp.read()
            return resp, (json.loads(raw) if resp.headers.get_content_type() == "application/json" else raw)

    def test_full_flow(self):
        _, st = self.req("/api/state")
        self.assertEqual(st["months"], [])
        _, html = self.req("/")
        self.assertIn("고지서 관리", html.decode())
        _, res = self.req("/api/import?ym=2026-11", self.src.read_bytes(), "POST")
        self.assertEqual(res["units"], 7)
        _, d = self.req("/api/months/2026-11/inputs", {"changes": {"가-101": {"meter_cur": "1,020", "transfer": 100000}}}, "POST")
        row = d["rows"][0]
        self.assertEqual((row["usage"], row["paid"]), (10, 100000))
        _, s = self.req("/api/months/2026-11/save", {}, "POST")
        resp, data = self.req(f"/api/saves/{s['saved']['id']}/download")
        self.assertIn("UTF-8''", resp.headers["Content-Disposition"])
        self.assertEqual(data[:2], b"PK")
        today = date.today().isoformat()
        _, arc = self.req(f"/api/archive?start={today}&end={today}")
        self.assertEqual(len(arc["rows"]), 1)
        resp, x = self.req(f"/api/archive/export.xlsx?start={today}&end={today}")
        wb = openpyxl.load_workbook(__import__("io").BytesIO(x))
        self.assertEqual(wb["세대별 목록"].max_row, 1 + 7)
        resp, z = self.req(f"/api/archive/export.zip?start={today}&end={today}")
        self.assertEqual(z[:2], b"PK")

    def test_rejects_cross_site_writes(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.req("/api/import?ym=2026-11", self.src.read_bytes(), "POST", {"Origin": "https://evil.example"})
        self.assertEqual(cm.exception.code, 403)

    def test_bad_input_is_400(self):
        self.req("/api/import?ym=2026-11", self.src.read_bytes(), "POST")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.req("/api/months/2026-11/inputs", {"changes": {"가-101": {"meter_cur": "abc"}}}, "POST")
        self.assertEqual(cm.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
