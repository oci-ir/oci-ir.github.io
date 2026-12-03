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


def make_html(date: str, items: list[dict]) -> str:
    """세로 표: 행 = 항목(종가·전일비·거래량·투자자), 열 = 종목 → 팀즈에서 가로 스크롤 없음."""
    d = datetime.strptime(date, "%Y%m%d")
    th = "border:1px solid #c9ced4;background:#f2f4f7;padding:3px 10px;text-align:center;font-weight:bold"
    td = "border:1px solid #c9ced4;padding:3px 10px;text-align:right;white-space:nowrap"
    tl = "border:1px solid #c9ced4;padding:3px 10px;text-align:left;white-space:nowrap"
    last = [it["df"].iloc[-1] for it in items]
    rows = ["<tr><th style='" + th + "'>구분</th>" + "".join(f"<th style='{th}'>{it['name']}</th>" for it in items) + "</tr>"]
    rows.append(f"<tr><td style='{tl}'>종가(원)</td>" + "".join(f"<td style='{td}'>{t['close']:,.0f}</td>" for t in last) + "</tr>")
    rows.append(f"<tr><td style='{tl}'>전일비</td>" + "".join(
        f"<td style='{td};color:{_c(t['chg_rate'])}'>{t['chg_rate']:+.2f}%</td>" for t in last) + "</tr>")
    rows.append(f"<tr><td style='{tl}'>거래량(주)</td>" + "".join(f"<td style='{td}'>{t['volume']:,.0f}</td>" for t in last) + "</tr>")
    for c in TABLE_COLS:
        main = c in ("개인", "외국인", "기관계")
        name = c if main or c == "기타법인" else f"· {c}"
        b = ";font-weight:bold" if main else ""
        cells = "".join(f"<td style='{td};color:{_c(t[f'{c}_qty'])}{b}'>{t[f'{c}_qty']:+,.0f}</td>" if t[f"{c}_qty"]
                        else f"<td style='{td}'>0</td>" for t in last)
        rows.append(f"<tr><td style='{tl}{b}'>{name}</td>{cells}</tr>")
    return (f"<p>{HELLO}<br>{d.month}월 {d.day}일({WEEK[d.weekday()]}) OCI Group 수급 동향 공유드립니다. (투자자별 순매수 수량, 주)</p>"
            f"<table style='border-collapse:collapse;font-size:13px'>{''.join(rows)}</table>"
            f"<p>{BYE.replace(chr(10), '<br>')}</p>")
