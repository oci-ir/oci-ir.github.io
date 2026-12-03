"""팀즈에 이미지와 함께 붙여넣을 멘트."""
from datetime import datetime

import shortsell
import summary

WEEK = "월화수목금토일"
HELLO = "안녕하세요. IR팀입니다."
BYE = "세부 사항은 이미지 참고 부탁드립니다.\n감사합니다."


def _md(d: str) -> str:
    return f"{int(d[4:6])}/{int(d[6:])}"


def short_line(rows: list, date: str) -> str:
    sv, sd = shortsell.latest(rows, "short")
    bv, bd = shortsell.latest(rows, "bal")
    parts = []
    if sv is not None:
        avg = shortsell.average(rows, "short")
        when = "" if sd == date else f"({_md(sd)})"
        parts.append(f"비중 {sv:.1f}%{when} (20일 평균 {avg:.1f}%)")
    if bv is not None:
        parts.append(f"잔고 {bv:.2f}%({_md(bd)})")
    return " · ".join(parts)


def make(date: str, items: list[dict]) -> str:
    """items: [{name, close, chg_rate, df, short_rows}]"""
    d = datetime.strptime(date, "%Y%m%d")
    lines = [HELLO, f"{d.month}월 {d.day}일({WEEK[d.weekday()]}) OCI Group 수급 동향 공유드립니다.", ""]
    for it in items:
        r = it["chg_rate"]
        arrow = "▲" if r > 0 else "▼" if r < 0 else "-"
        lines.append(f"■ {it['name']} {it['close']:,.0f}원 ({arrow}{abs(r):.2f}%)")
        lines.append(f" - {summary.flows(it['df'])}")
    lines += ["", BYE]
    return "\n".join(lines)


# ── 팀즈에 붙여넣는 서식 멘트 (인사 + 수급 표 + 맺음말). 페이지에서 선택→복사하면 표 그대로 붙음
TABLE_COLS = ["개인", "외국인", "기관계", "금융투자", "투자신탁", "보험", "은행", "기타금융", "연기금등", "사모펀드", "기타법인"]
RED, BLUE, GRAY = "#d9363e", "#2f6fdb", "#3f3f3f"


def _c(v):
    return RED if v > 0 else BLUE if v < 0 else GRAY


FIG, PUNC = " ", " "   # 숫자 폭 공백, 쉼표·마침표 폭 공백


def _shape(text: str):
    """(숫자·부호 자리 수, 쉼표·마침표 수) — 칸 폭 비교용."""
    return (sum(ch not in ",." for ch in text), sum(ch in ",." for ch in text))


def _pad(text: str, width) -> str:
    n, p = _shape(text)
    return FIG * (width[0] - n) + PUNC * (width[1] - p) + text


def make_html(date: str, items: list[dict]) -> str:
    """세로 표: 행 = 항목, 열 = 종목. 팀즈는 style을 대부분 버리므로 굵게는 <b>, 정렬은 align 속성으로도 지정."""
    d = datetime.strptime(date, "%Y%m%d")
    th = "border:1px solid #c9ced4;background:#f2f4f7;padding:3px 10px;text-align:center"
    td = "border:1px solid #c9ced4;padding:3px 10px;text-align:right;white-space:nowrap"
    tl = "border:1px solid #c9ced4;padding:3px 10px;text-align:left;white-space:nowrap"
    last = [it["df"].iloc[-1] for it in items]

    def val(text, color=None, bold=False, width=None):
        t = _pad(text, width) if width else text
        t = f"<font color='{color}'>{t}</font>" if color else t
        t = f"<b>{t}</b>" if bold else t
        return f"<td align='right' style='{td}'>{t}</td>"

    def row(label, cells):
        return f"<tr><td align='left' style='{tl}'><b>{label}</b></td>{''.join(cells)}</tr>"

    rows = ["<tr>" + f"<th align='center' style='{th}'><b>구분</b></th>"
            + "".join(f"<th align='center' style='{th}'><b>{it['name']}</b></th>" for it in items) + "</tr>"]
    # 팀즈는 정렬 속성도 버림 → 열마다 가장 긴 값에 맞춰 앞을 숫자 폭 공백으로 채워 오른쪽 정렬처럼 보이게
    texts = [[f"{t['close']:,.0f}", f"{t['chg_rate']:+.2f}%", f"{t['volume']:,.0f}"]
             + [f"{t[f'{c}_qty']:+,.0f}" if t[f"{c}_qty"] else "0" for c in TABLE_COLS] for t in last]
    widths = [max(_shape(x) for x in col) for col in texts]
    rows.append(row("종가(원)", [val(texts[i][0], width=widths[i]) for i in range(len(last))]))
    rows.append(row("전일비", [val(texts[i][1], _c(t["chg_rate"]), width=widths[i]) for i, t in enumerate(last)]))
    rows.append(row("거래량(주)", [val(texts[i][2], width=widths[i]) for i in range(len(last))]))
    for k, c in enumerate(TABLE_COLS):
        main = c in ("개인", "외국인", "기관계")
        name = c if main or c == "기타법인" else "&nbsp;&nbsp;&nbsp;&nbsp;· " + c
        rows.append(row(name, [val(texts[i][3 + k], _c(t[f"{c}_qty"]) if t[f"{c}_qty"] else None, main, widths[i])
                               for i, t in enumerate(last)]))
    return (f"<p>{HELLO}<br>{d.month}월 {d.day}일({WEEK[d.weekday()]}) OCI Group 수급 동향 공유드립니다. (투자자별 순매수 수량, 주)</p>"
            f"<table style='border-collapse:collapse;font-size:13px'>{''.join(rows)}</table>"
            f"<p>{BYE.replace(chr(10), '<br>')}</p>")


def make_short(date: str) -> str:
    """현재 쓰는 멘트: 인사 + 날짜 한 줄 (2026-12-03 사용자 지정). 표 멘트는 make_html에 남겨 둠."""
    d = datetime.strptime(date, "%Y%m%d")
    return f"<p>{HELLO}<br>{d.month}월 {d.day}일({WEEK[d.weekday()]}) OCI Group 수급 동향 공유드립니다.</p>"
