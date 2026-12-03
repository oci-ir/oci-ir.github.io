"""팀즈에 이미지와 함께 붙여넣을 멘트."""
from datetime import datetime

import shortsell

WEEK = "월화수목금토일"
HELLO = "안녕하세요. IR팀입니다."
BYE = "세부 사항은 이미지 참고 부탁드립니다.\n감사합니다."


def _md(d: str) -> str:
    return f"{int(d[4:6])}/{int(d[6:])}"


def short_line(rows: list, date: str) -> str:
    sv, sd = shortsell.latest(rows, "short")
    lv, ld = shortsell.latest(rows, "lend")
    parts = []
    if sv is not None:
        avg = shortsell.average(rows, "short")
        when = "" if sd == date else f"({_md(sd)})"
        parts.append(f"공매도 비중 {sv:.1f}%{when} (20일 평균 {avg:.1f}%)")
    if lv is not None:
        when = "" if ld == date else f"({_md(ld)})"
        parts.append(f"대차잔고 {lv:.2f}%{when}")
    return " · ".join(parts)


def make(date: str, items: list[dict]) -> str:
    """items: [{name, close, chg_rate, summary, short_rows}]"""
    d = datetime.strptime(date, "%Y%m%d")
    lines = [HELLO, f"{d.month}월 {d.day}일({WEEK[d.weekday()]}) OCI Group 수급 동향 공유드립니다.", ""]
    for it in items:
        r = it["chg_rate"]
        arrow = "▲" if r > 0 else "▼" if r < 0 else "-"
        lines.append(f"■ {it['name']} {it['close']:,.0f}원 ({arrow}{abs(r):.2f}%)")
        lines.append(f" - {it['summary']}")
        if it.get("short_rows"):
            sl = short_line(it["short_rows"], date)
            if sl:
                lines.append(f" - {sl}")
    lines += ["", BYE]
    return "\n".join(lines)
