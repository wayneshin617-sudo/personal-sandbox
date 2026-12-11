"""고지서 엑셀 파일 읽기·계산·쓰기.

엑셀의 칸 위치는 파일에서 직접 찾는다. 관리비 탭 G열 수식(=수도검침!Q n)과
수도검침 Q열 수식(E n 또는 L n 참조)을 따라가 세대별 검침 칸을 정하므로,
행 순서가 바뀌어도 수식만 그대로면 동작한다.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import openpyxl

SHEET_FEE = "관리비"
SHEET_PAY = "납부내역"
SHEET_METER = "수도검침"
SHEET_METER_NEXT = "수도검침 (다음달)"
SHEET_BILL = "고지서"
# 예전 파일에 있던 보조 탭. 납부내역 F·G가 이 탭을 끌어오므로 값을 숫자로 옮긴 뒤 지운다.
DROP_SHEETS = ("계좌이체 현황", "입금 대조")

# 수도검침 탭은 왼쪽(가동)과 오른쪽(나동) 두 묶음이다. 사용량 열 이름으로 구분한다.
METER_SIDES = {
    "E": {"ho": "B", "prev": "C", "cur": "D", "usage": "E", "last": "F"},
    "L": {"ho": "I", "prev": "J", "cur": "K", "usage": "L", "last": "M"},
}

# 관리비 탭에서 합계(N = SUM(D:M))에 그대로 들어가는 고정 항목
FIXED_COLS = ["D", "E", "F", "H", "I", "J", "K", "L"]
# 비고(M = P+Q+R+S)에 들어가는 항목 중 S(미수금) 제외
NOTE_COLS = ["P", "Q", "R"]
FEE_LABELS = {
    "D": "관리비",
    "E": "적립금",
    "F": "계단청소비",
    "G": "수도요금",
    "H": "공동전기료",
    "I": "정화조",
    "J": "방역",
    "K": "음식물",
    "L": "연체",
    "P": "주차비",
    "Q": "주민회의불참비",
    "R": "상수도수혜",
    "S": "미수금/과납",
}

_REF_RE = re.compile(r"^=\$?([A-Z]{1,3})\$?(\d+)$")
_METER_LINK_RE = re.compile(r"^=수도검침!\$?Q\$?(\d+)$")
_Q_FORMULA_RE = re.compile(r"\b([EL])(\d+)\b")
_RATE_RE = re.compile(r"\*\s*(\d+(?:\.\d+)?)")


class WorkbookError(Exception):
    pass


# ---------------------------------------------------------------- 날짜 도우미

def parse_ym(ym: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d{4})-(\d{2})", ym or "")
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise WorkbookError(f"청구월 형식이 올바르지 않습니다: {ym!r} (예: 2026-11)")
    return int(m.group(1)), int(m.group(2))


def shift_ym(ym: str, months: int) -> str:
    y, m = parse_ym(ym)
    idx = y * 12 + (m - 1) + months
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def default_due_date(ym: str) -> date:
    y, m = parse_ym(shift_ym(ym, 1))
    return date(y, m, 25)


def file_name_for(ym: str) -> str:
    y, m = parse_ym(ym)
    return f"고지서 {y % 100:02d}년 {m}월분.xlsx"


def guess_ym_from_filename(name: str) -> str | None:
    m = re.search(r"(\d{2,4})\s*년\s*(\d{1,2})\s*월", name or "")
    if not m:
        return None
    y = int(m.group(1))
    if y < 100:
        y += 2000
    mon = int(m.group(2))
    return f"{y:04d}-{mon:02d}" if 1 <= mon <= 12 else None


def excel_round(value: float, digits: int) -> int | float:
    """Excel ROUND와 같은 반올림(0.5는 0에서 멀어지는 쪽)."""
    q = Decimal(1).scaleb(-digits)
    d = Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP)
    return int(d) if digits <= 0 else float(d)


def _num(v) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    return None


def _clean_int(v):
    n = _num(v)
    if n is None:
        return None
    return int(n) if float(n).is_integer() else n


# ---------------------------------------------------------------- 구조

@dataclass
class Unit:
    dong: str
    ho: int
    fee_row: int
    name: str = ""
    phone: str = ""
    pay_names: list[str] = field(default_factory=list)
    pay_rows: list[int] = field(default_factory=list)
    meter_side: str | None = None  # "E"(가동 묶음) 또는 "L"(나동 묶음)
    meter_row: int | None = None
    fixed: dict[str, float] = field(default_factory=dict)
    fixed_text: dict[str, str] = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.dong}-{self.ho}"


@dataclass
class Layout:
    units: list[Unit]
    rate: float
    warnings: list[str] = field(default_factory=list)

    def by_key(self) -> dict[str, Unit]:
        return {u.key: u for u in self.units}


def _require_sheets(wb):
    missing = [s for s in (SHEET_FEE, SHEET_PAY, SHEET_METER) if s not in wb.sheetnames]
    if missing:
        raise WorkbookError("엑셀에 필요한 탭이 없습니다: " + ", ".join(missing))


def _resolve(ws, value, warnings, where, depth=0):
    """고정 항목 칸 값. 숫자는 그대로, '=E77' 같은 단순 참조는 따라가서 읽는다."""
    if isinstance(value, str) and value.startswith("="):
        m = _REF_RE.match(value)
        if m and depth < 5:
            return _resolve(ws, ws[f"{m.group(1)}{m.group(2)}"].value, warnings, where, depth + 1)
        warnings.append(f"{where}: 계산할 수 없는 수식 {value} 은 0으로 보았습니다.")
        return 0, None
    n = _num(value)
    if n is not None:
        return n, None
    if isinstance(value, str) and value.strip():
        return 0, value.strip()
    return 0, None


def read_layout(path: str | Path) -> Layout:
    wb = openpyxl.load_workbook(path, read_only=False, data_only=False)
    try:
        return _layout_from_wb(wb)
    finally:
        wb.close()


def _layout_from_wb(wb) -> Layout:
    _require_sheets(wb)
    fee, pay, meter = wb[SHEET_FEE], wb[SHEET_PAY], wb[SHEET_METER]
    warnings: list[str] = []

    units: list[Unit] = []
    row = 3
    while True:
        dong = fee[f"A{row}"].value
        ho = _clean_int(fee[f"C{row}"].value)
        if not dong or ho is None:
            break
        u = Unit(dong=str(dong).strip(), ho=int(ho), fee_row=row)
        u.name = str(fee[f"X{row}"].value or "").strip()
        u.phone = str(fee[f"Y{row}"].value or "").strip()
        for col in FIXED_COLS + NOTE_COLS:
            val, text = _resolve(fee, fee[f"{col}{row}"].value, warnings, f"관리비 {col}{row}")
            u.fixed[col] = val
            if text:
                u.fixed_text[col] = text
        link = fee[f"G{row}"].value
        m = _METER_LINK_RE.match(link) if isinstance(link, str) else None
        if m:
            qf = meter[f"Q{m.group(1)}"].value
            mm = _Q_FORMULA_RE.search(qf) if isinstance(qf, str) else None
            if mm:
                u.meter_side, u.meter_row = mm.group(1), int(mm.group(2))
        if u.meter_row is None:
            warnings.append(f"{u.dong}동 {u.ho}호: 수도요금 칸(관리비 G{row})이 수도검침과 연결되어 있지 않습니다.")
        units.append(u)
        row += 1
    if not units:
        raise WorkbookError("관리비 탭 3행부터 세대 목록(A열 동, C열 호)을 찾지 못했습니다.")

    keyed = {u.key: u for u in units}
    r = 2
    while pay[f"A{r}"].value or pay[f"B{r}"].value:
        dong, ho = pay[f"A{r}"].value, _clean_int(pay[f"B{r}"].value)
        u = keyed.get(f"{str(dong).strip()}-{ho}") if dong and ho is not None else None
        if u:
            u.pay_rows.append(r)
            u.pay_names = [str(pay[f"{c}{r}"].value).strip() for c in "CD" if pay[f"{c}{r}"].value]
        r += 1
    for u in units:
        if not u.pay_rows:
            warnings.append(f"{u.dong}동 {u.ho}호: 납부내역 탭에 행이 없습니다.")

    rate = None
    for row in meter.iter_rows(min_col=17, max_col=17, min_row=3):
        v = row[0].value
        if isinstance(v, str) and (m := _RATE_RE.search(v)):
            rate = float(m.group(1))
            break
    if rate is None:
        raise WorkbookError("수도검침 탭 Q열에서 톤당 요금(예: *1270)을 찾지 못했습니다.")
    return Layout(units=units, rate=int(rate) if rate.is_integer() else rate, warnings=warnings)


# ---------------------------------------------------------------- 가져오기

def read_inputs(path: str | Path, ym: str) -> tuple[Layout, dict[str, dict], list[str]]:
    """엑셀에서 수동 입력값(관리비 V, 납부내역 F·G, 검침값)을 읽는다.

    수도검침 탭이 아직 지난달 것이면(L1 월 번호가 청구월이 아니면)
    '수도검침 (다음달)' 탭을 이번 달 검침으로 본다.
    """
    _, mon = parse_ym(ym)
    wb = openpyxl.load_workbook(path, data_only=False)
    cached = openpyxl.load_workbook(path, data_only=True)

    def val(ws, coord):
        """칸 값. 수식이면 엑셀이 마지막으로 계산해 둔 값을 쓴다."""
        v = ws[coord].value
        if isinstance(v, str) and v.startswith("="):
            v = cached[ws.title][coord].value
        return _clean_int(v)

    try:
        layout = _layout_from_wb(wb)
        fee, pay = wb[SHEET_FEE], wb[SHEET_PAY]
        notes: list[str] = []
        src = wb[SHEET_METER]
        cur_mon = _clean_int(src["L1"].value)
        if cur_mon != mon and SHEET_METER_NEXT in wb.sheetnames:
            nxt = wb[SHEET_METER_NEXT]
            if _clean_int(nxt["L1"].value) == mon:
                src = nxt
                notes.append(
                    f"수도검침 탭이 {cur_mon}월 상태여서 '수도검침 (다음달)' 탭을 {mon}월 검침으로 가져왔습니다."
                )
        if src.title == SHEET_METER and cur_mon != mon:
            notes.append(f"수도검침 탭의 월({cur_mon}월)이 청구월({mon}월)과 다릅니다. 검침값을 확인해 주세요.")

        inputs: dict[str, dict] = {}
        for u in layout.units:
            item = {
                "prev_bill": val(fee, f"V{u.fee_row}"),
                "transfer": None,
                "cash": None,
                "meter_prev": None,
                "meter_cur": None,
                "usage_override": None,
                "prev_usage": None,
            }
            for r in u.pay_rows[:1]:
                item["transfer"] = val(pay, f"F{r}")
                item["cash"] = val(pay, f"G{r}")
            if u.meter_side:
                cols, r = METER_SIDES[u.meter_side], u.meter_row
                item["meter_prev"] = val(src, f"{cols['prev']}{r}")
                item["meter_cur"] = val(src, f"{cols['cur']}{r}")
                item["prev_usage"] = val(src, f"{cols['last']}{r}")
                usage_cell = src[f"{cols['usage']}{r}"].value
                if _num(usage_cell) is not None:
                    item["usage_override"] = _clean_int(usage_cell)
            inputs[u.key] = item
        dropped = [n for n in DROP_SHEETS if n in wb.sheetnames]
        if dropped:
            notes.append(
                "납부내역의 계좌이체·현금 금액을 숫자로 옮겼고, 저장할 때 "
                + ", ".join(f"'{n}'" for n in dropped) + " 탭은 지웁니다."
            )
        return layout, inputs, notes
    finally:
        wb.close()
        cached.close()


# ---------------------------------------------------------------- 계산

def compute(layout: Layout, inputs: dict[str, dict]) -> list[dict]:
    """엑셀 수식과 같은 방식으로 세대별 금월 청구금(관리비 N열)을 계산한다."""
    out = []
    for u in layout.units:
        it = inputs.get(u.key, {})
        prev, cur, ov = it.get("meter_prev"), it.get("meter_cur"), it.get("usage_override")
        if ov is not None:
            usage = ov
        elif cur is not None and prev is not None:
            usage = cur - prev
        else:
            usage = None
        water = excel_round(usage * layout.rate, -2) if usage is not None else None
        paid = sum(v for v in (it.get("transfer"), it.get("cash")) if v is not None)
        prev_bill = it.get("prev_bill")
        unpaid = (prev_bill or 0) - paid
        items = {c: u.fixed.get(c, 0) for c in FIXED_COLS + NOTE_COLS}
        items["G"] = water or 0
        items["S"] = unpaid
        note_sum = sum(items[c] for c in NOTE_COLS) + unpaid
        total = sum(items[c] for c in FIXED_COLS) + items["G"] + note_sum

        flags = []
        if u.meter_side and cur is None and ov is None:
            flags.append("검침 미입력")
        if usage is not None and usage < 0:
            flags.append("사용량이 음수입니다(계량기 교체라면 사용량 직접 입력)")
        last = it.get("prev_usage")
        if usage is not None and last is not None and usage >= 10 and usage >= last * 2:
            flags.append(f"사용량이 전월({last})의 2배 이상")
        if prev_bill is None:
            flags.append("전월 청구금 없음")

        out.append(
            {
                "key": u.key,
                "dong": u.dong,
                "ho": u.ho,
                "name": u.name,
                "phone": u.phone,
                "usage": usage,
                "water_fee": water,
                "paid": paid,
                "unpaid": unpaid,
                "items": items,
                "texts": u.fixed_text,
                "note_sum": note_sum,
                "total": total,
                "flags": flags,
            }
        )
    return out


# ---------------------------------------------------------------- 쓰기

def _sub_month_text(ws, row: int, pattern: str, repl: str):
    rx = re.compile(pattern)
    for c in ws[row]:
        if isinstance(c.value, str) and rx.search(c.value):
            c.value = rx.sub(repl, c.value)


def _write_meter_sheet(ws, layout: Layout, readings: dict[str, dict], ym: str):
    """readings: key -> {prev, cur, usage_override, last}. ym은 이 탭이 다루는 검침월."""
    y, m = parse_ym(ym)
    py, pm = parse_ym(shift_ym(ym, -1))
    ws["L1"].value = m
    for c in ws[1]:
        if isinstance(c.value, str):
            c.value = re.sub(r"\d{4}년", f"{y}년", c.value)
            c.value = re.sub(r"\d{1,2}월 말 검침예정", f"{m}월 말 검침예정", c.value)
    for c in ws[2]:
        if isinstance(c.value, str) and re.fullmatch(r"\d{1,2}월말검침", c.value):
            col = c.column_letter
            is_prev = any(col == s["prev"] for s in METER_SIDES.values())
            c.value = f"{pm if is_prev else m}월말검침"
    last_day = calendar.monthrange(y, m)[1]
    period = f"{y % 100:02d}/{m}/1 ~ {y % 100:02d}/{m}/{last_day} 사용량"
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and re.fullmatch(r"\d{2}/\d{1,2}/\d{1,2} ~ \d{2}/\d{1,2}/\d{1,2} 사용량", c.value):
                c.value = period

    for u in layout.units:
        if not u.meter_side:
            continue
        cols, r = METER_SIDES[u.meter_side], u.meter_row
        rd = readings.get(u.key, {})
        ws[f"{cols['prev']}{r}"].value = rd.get("prev")
        ws[f"{cols['cur']}{r}"].value = rd.get("cur")
        ws[f"{cols['last']}{r}"].value = rd.get("last")
        if rd.get("usage_override") is not None:
            ws[f"{cols['usage']}{r}"].value = rd["usage_override"]
        else:
            cur, prev = f"{cols['cur']}{r}", f"{cols['prev']}{r}"
            ws[f"{cols['usage']}{r}"].value = f'=IF({cur}="","",{cur}-{prev})'


def _write_bill_labels(bill, label: str, due: date):
    """고지서 탭의 'O월분', 납부 기한, 년도를 고정값으로 넣는다.

    원본은 TODAY() 수식이라 파일을 여는 날에 따라 달이 바뀐다. 한 번 저장한 파일은
    고정값이 들어 있으므로 다음 달에는 그 고정값을 찾아 바꾼다.
    """
    due_dt = datetime(due.year, due.month, due.day)
    for row in bill.iter_rows():
        after_due_label = False
        for c in row:
            v = c.value
            if v is None:
                continue
            if after_due_label:
                after_due_label = False
                if isinstance(v, (datetime, date)) or (isinstance(v, str) and "TODAY()" in v):
                    c.value = due_dt
                continue
            if not isinstance(v, str):
                continue
            if v.replace(" ", "") == "납부기한":
                after_due_label = True
            elif v.startswith("=") and "EDATE(TODAY()" in v:
                c.value = label
            elif re.fullmatch(r"\d{4}년 \d{1,2}월분", v):
                c.value = label
            elif v.startswith("=") and "DATE(YEAR(TODAY())" in v:
                c.value = due_dt
            elif re.fullmatch(r"\d{4} 년\s+월\s+일", v):
                c.value = re.sub(r"^\d{4}", str(due.year), v)


def write_month(
    base_path: str | Path,
    out_path: str | Path,
    ym: str,
    inputs: dict[str, dict],
    due: date | None = None,
) -> Layout:
    """기준 엑셀에 이번 달 입력값과 월 이름을 넣어 새 파일로 저장한다."""
    y, m = parse_ym(ym)
    due = due or default_due_date(ym)
    wb = openpyxl.load_workbook(base_path)
    layout = _layout_from_wb(wb)
    fee, pay = wb[SHEET_FEE], wb[SHEET_PAY]

    for u in layout.units:
        it = inputs.get(u.key, {})
        fee[f"V{u.fee_row}"].value = it.get("prev_bill")
        for i, r in enumerate(u.pay_rows):
            pay[f"F{r}"].value = it.get("transfer") if i == 0 else None
            pay[f"G{r}"].value = it.get("cash") if i == 0 else None
            pay[f"H{r}"].value = f'=IF(COUNT(F{r}:G{r})=0,"",SUM(F{r}:G{r}))'
    _sub_month_text(pay, 1, r"\d{1,2}월 납부", f"{m}월 납부")

    for row in fee.iter_rows():
        for c in row:
            if c.value == "월분" and c.column > 1:
                left = fee.cell(row=c.row, column=c.column - 1)
                if _num(left.value) is not None:
                    left.value = m

    this_month = {}
    next_month = {}
    for u in layout.units:
        it = inputs.get(u.key, {})
        this_month[u.key] = {
            "prev": it.get("meter_prev"),
            "cur": it.get("meter_cur"),
            "usage_override": it.get("usage_override"),
            "last": it.get("prev_usage"),
        }
        usage = it.get("usage_override")
        if usage is None and it.get("meter_cur") is not None and it.get("meter_prev") is not None:
            usage = it["meter_cur"] - it["meter_prev"]
        next_month[u.key] = {"prev": it.get("meter_cur"), "cur": None, "last": usage}
    _write_meter_sheet(wb[SHEET_METER], layout, this_month, ym)
    if SHEET_METER_NEXT in wb.sheetnames:
        _write_meter_sheet(wb[SHEET_METER_NEXT], layout, next_month, shift_ym(ym, 1))

    if SHEET_BILL in wb.sheetnames:
        _write_bill_labels(wb[SHEET_BILL], f"{y}년 {m}월분", due)

    for name in DROP_SHEETS:
        if name in wb.sheetnames:
            wb.remove(wb[name])
            for ws in wb.worksheets:
                for row in ws.iter_rows():
                    for c in row:
                        if isinstance(c.value, str) and c.value.startswith("=") and name in c.value:
                            c.value = None

    wb.calculation.fullCalcOnLoad = True
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    wb.close()
    return layout
