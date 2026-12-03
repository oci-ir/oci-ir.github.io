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
    d = datetime.strptime(date, "%Y%m%d")
    th = "border:1px solid #c9ced4;background:#f2f4f7;padding:4px 8px;text-align:center;font-weight:bold;white-space:nowrap"
    td = "border:1px solid #c9ced4;padding:4px 8px;text-align:right;white-space:nowrap"
    # 머리글은 두 줄로 끊어 열 폭을 좁게 (팀즈 대화창 폭에 맞춤)
    label = {"금융투자": "금융<br>투자", "투자신탁": "투자<br>신탁", "기타금융": "기타<br>금융",
             "연기금등": "연기금", "사모펀드": "사모<br>펀드", "기타법인": "기타<br>법인"}
    head = ["", "종가", "전일비", "거래량"] + [label.get(c, c) for c in TABLE_COLS]
    rows = ["<tr>" + "".join(f"<th style='{th}'>{h}</th>" for h in head) + "</tr>"]
    for it in items:
        t = it["df"].iloc[-1]
        nm = it["name"].replace("OCI홀딩스", "OCI<br>홀딩스")
        cells = [f"<td style='{td};text-align:left;font-weight:bold'>{nm}</td>",
                 f"<td style='{td}'>{t['close']:,.0f}</td>",
                 f"<td style='{td};color:{_c(t['chg_rate'])}'>{t['chg_rate']:+.2f}%</td>",
                 f"<td style='{td}'>{t['volume']:,.0f}</td>"]
        for c in TABLE_COLS:
            q = t[f"{c}_qty"]
            b = ";font-weight:bold" if c in ("개인", "외국인", "기관계") else ""
            cells.append(f"<td style='{td};color:{_c(q)}{b}'>{q:+,.0f}</td>" if q else f"<td style='{td}'>0</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return (f"<p>{HELLO}<br>{d.month}월 {d.day}일({WEEK[d.weekday()]}) OCI Group 수급 동향 공유드립니다. (순매수 수량, 주)</p>"
            f"<table style='border-collapse:collapse;font-size:13px'>{''.join(rows)}</table>"
            f"<p>{BYE.replace(chr(10), '<br>')}</p>")
