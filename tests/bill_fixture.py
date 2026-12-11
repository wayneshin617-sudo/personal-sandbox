"""실제 고지서 엑셀과 같은 탭·수식 구조의 가짜 데이터 파일을 만든다 (개인정보 없음)."""

from __future__ import annotations

import openpyxl

GA = [101, 102, 201, 202]
NA = [101, 102, 201]
FEES = {"D": 35000, "E": 50000, "F": 3000, "H": 1500, "I": 2500, "J": 5000, "K": 2500}


def build(path, water_month=10, next_month=11, with_match_tabs=False):
    wb = openpyxl.Workbook()
    fee = wb.active
    fee.title = "관리비"
    pay = wb.create_sheet("납부내역")
    meter = wb.create_sheet("수도검침")
    nxt = wb.create_sheet("수도검침 (다음달)")
    bill = wb.create_sheet("고지서")

    for col, h in zip("BCDEFGHIJKLMN", ["동", "호", "관리비", "적립금", "계단청소비", "수도요금", "공동전기료", "정화조", "방역", "음식물", "연체", "비고", "합계"]):
        fee[f"{col}2"] = h
    for col, h in zip("PQRSUVXY", ["주차비", "주민회의불참비", "상수도수혜", "미수금/과납", "입금액", "전월 청구금", "이름", "연락처"]):
        fee[f"{col}2"] = h
    pay.append(["동", "호", "입금 계좌명 1", "입금 계좌명 2", "전월 청구 금액",
                f"{water_month}월 납부 금액(계좌이체)", f"{water_month}월 납부 금액(현금납부)", f"{water_month}월 납부 금액", "비고"])

    units = [("가", h) for h in GA] + [("나", h) for h in NA]
    summary_row = 3 + len(units) + 4
    fee[f"B{summary_row}"] = water_month
    fee[f"C{summary_row}"] = "월분"
    fee[f"D{summary_row}"] = "수도감면"
    fee[f"E{summary_row}"] = -10800

    for i, (dong, ho) in enumerate(units):
        r = 3 + i
        q = 3 + i  # 수도검침 Q행: 가동 먼저, 나동 이어서
        fee[f"A{r}"], fee[f"C{r}"] = dong, ho
        for c, v in FEES.items():
            fee[f"{c}{r}"] = v
        if (dong, ho) == ("가", 201):
            fee[f"E{r}"] = "주인납부"
        fee[f"G{r}"] = f"=수도검침!Q{q}"
        fee[f"M{r}"] = f"=P{r}+Q{r}+R{r}+S{r}"
        fee[f"N{r}"] = f"=SUM(D{r}:M{r})"
        fee[f"Q{r}"] = 0
        if (dong, ho) == ("가", 102):
            fee[f"R{r}"] = f"=E{summary_row}"
        if (dong, ho) == ("나", 102):
            fee[f"L{r}"] = 3000
        fee[f"S{r}"] = f"=V{r}-U{r}"
        fee[f"U{r}"] = f"=SUMIFS(납부내역!$H:$H,납부내역!$A:$A,$A{r},납부내역!$B:$B,$C{r})"
        fee[f"V{r}"] = 100000 + i * 1000
        fee[f"X{r}"] = f"주민{i + 1}"
        p = 2 + i
        pay[f"A{p}"], pay[f"B{p}"], pay[f"C{p}"] = dong, ho, f"주민{i + 1}"
        pay[f"E{p}"] = f'=IF(ISNUMBER(관리비!V{r}),관리비!V{r},"")'
        pay[f"F{p}"] = 100000 + i * 1000 if i % 3 else None
        pay[f"G{p}"] = "=IF(COUNT(#REF!)=0,\"\",#REF!)"
        pay[f"H{p}"] = f'=IF(COUNT(F{p}:G{p})=0,"",SUM(F{p}:G{p}))'

    for ws, mon, filled in ((meter, water_month, True), (nxt, next_month, False)):
        ws["B1"], ws["K1"], ws["L1"], ws["M1"] = "상수도 검침내역서", "2026년        1 월", mon, "월"
        ws["O1"] = f"{mon}월 말 검침예정"
        for c, h in zip("ABCDEF", ["동", "호", f"{mon - 1}월말검침", f"{mon}월말검침", "사용량", "전월"]):
            ws[f"{c}2"] = h
        for c, h in zip("HIJKLM", ["동", "호", f"{mon - 1}월말검침", f"{mon}월말검침", "사용량", "전월"]):
            ws[f"{c}2"] = h
        ws["O2"], ws["P2"], ws["Q2"] = "동", "호", "수도요금"
        ws["I20"] = f"26/{mon}/1 ~ 26/{mon}/30 사용량"
        for i, ho in enumerate(GA):
            r = 3 + i
            ws[f"B{r}"], ws[f"C{r}"] = ho, 1000 + i * 100 + (0 if filled else 10)
            ws[f"D{r}"] = (1000 + i * 100 + 10) if filled else None
            ws[f"E{r}"] = f"=D{r}-C{r}" if filled else f'=IF(D{r}="","",D{r}-C{r})'
            ws[f"F{r}"] = 9
            ws[f"P{r}"], ws[f"Q{r}"] = ho, f'=IF(E{r}="","",ROUND(E{r}*1270,-2))'
        for i, ho in enumerate(NA):
            r = 3 + i
            ws[f"I{r}"], ws[f"J{r}"] = ho, 500 + i * 50 + (0 if filled else 7)
            ws[f"K{r}"] = (500 + i * 50 + 7) if filled else None
            ws[f"L{r}"] = f"=K{r}-J{r}" if filled else f'=IF(K{r}="","",K{r}-J{r})'
            ws[f"M{r}"] = 5
            q = 3 + len(GA) + i
            ws[f"P{q}"], ws[f"Q{q}"] = ho, f'=IF(L{r}="","",ROUND(L{r}*1270,-2))'
        if filled:
            # 나동 102: 계량기 교체로 사용량을 직접 적은 경우
            ws["K4"], ws["L4"] = 12, 12

    for i, _ in enumerate(units):
        top = 2 + i * 27
        r = 3 + i
        if i < len(GA):
            bill[f"E{top}"], bill[f"G{top}"] = f"=수도검침!C{3 + i}", f"=수도검침!D{3 + i}"
        else:
            j = i - len(GA)
            bill[f"E{top}"], bill[f"G{top}"] = f"=수도검침!J{3 + j}", f"=수도검침!K{3 + j}"
        bill[f"F{top + 5}"] = '=TEXT(EDATE(TODAY(),-1),"yyyy년 m월")&"분"' if i == 0 else "=$F$7"
        bill[f"D{top + 14}"] = f"=관리비!N{r}"
        bill[f"B{top + 15}"] = "납 부 기 한"
        bill[f"L{top + 15}"] = "납 부 기 한"
        bill[f"N{top + 15}"] = "=$D$17"
        bill[f"D{top + 15}"] = "=DATE(YEAR(TODAY()),MONTH(TODAY()),25)" if i == 0 else "=$D$17"
        bill[f"B{top + 21}"] = "2025 년          월          일"
    if with_match_tabs:
        # 예전 파일처럼 납부내역 F·G가 '입금 대조' 탭을 끌어오는 구조
        wb.create_sheet("계좌이체 현황")["A1"] = "거래일시"
        match = wb.create_sheet("입금 대조")
        for i, _ in enumerate(units):
            p, m = 2 + i, 4 + i
            match[f"F{m}"] = 90000 + i
            match[f"G{m}"] = 1000 if i == 0 else None
            pay[f"F{p}"] = f"=IF(COUNT('입금 대조'!F{m})=0,\"\",'입금 대조'!F{m})"
            pay[f"G{p}"] = f"=IF(COUNT('입금 대조'!G{m})=0,\"\",'입금 대조'!G{m})"
    wb.save(path)
    return units
