"""규칙 기반 한 줄 요약."""
import pandas as pd

from config import MAIN_GROUPS, SUB_INST, WINDOW


def fmt_shares(v: float) -> str:
    a = abs(v)
    s = "+" if v > 0 else "-" if v < 0 else ""
    if a >= 1e4:
        return f"{s}{a / 1e4:,.1f}만주"
    return f"{s}{a:,.0f}주"


def streak(series: pd.Series) -> int:
    """최근일부터 같은 부호가 이어진 일수(양수=연속 순매수, 음수=연속 순매도)."""
    vals = list(series)[::-1]
    if not vals or vals[0] == 0:
        return 0
    sign = 1 if vals[0] > 0 else -1
    n = 0
    for v in vals:
        if v * sign > 0:
            n += 1
        else:
            break
    return n * sign


def make(df: pd.DataFrame) -> str:
    """요약(외국인·기관 중심, 개인 언급 없음). df: 한 종목의 날짜 오름차순 이력.

    1) 외국인·기관 중 당일 움직임(절대값)이 큰 쪽부터: 순매수/순매도, 기관은 세부 주도 주체, 3일+ 연속이면 표시
    2) 남은 한 주체도 의미 있게 움직였으면 덧붙임
    3) 연기금등 3일+ 연속 매매
    """
    t = df.iloc[-1]
    parts, used = [], set()

    def desc(col, label):
        q = t[f"{col}_qty"]
        word = "순매수" if q > 0 else "순매도"
        txt = f"{label} {fmt_shares(q)} {word}"
        st = streak(df[f"{col}_qty"])
        extra = []
        if col == "기관계":
            sign = 1 if q > 0 else -1
            lead = max(SUB_INST, key=lambda n: t[f"{n}_qty"] * sign)
            if t[f"{lead}_qty"] * sign >= abs(q) * 0.5:
                extra.append(f"{lead} 주도")
                used.add(lead)
        if abs(st) >= 3:
            extra.append(f"{abs(st)}일 연속")
        return txt + (f"({', '.join(extra)})" if extra else "")

    order = sorted([("외국인", "외국인"), ("기관계", "기관")], key=lambda x: -abs(t[f"{x[0]}_qty"]))
    for i, (col, label) in enumerate(order):
        q = t[f"{col}_qty"]
        if abs(q) < (1000 if i == 0 else 5000):
            continue
        parts.append(desc(col, label))

    st = streak(df["연기금등_qty"])
    if abs(st) >= 3 and "연기금등" not in used:
        parts.append(f"연기금등 {abs(st)}일 연속 순{'매수' if st > 0 else '매도'}")

    return " · ".join(parts[:3]) if parts else "외국인·기관 수급 변화 미미"


# ── 팀즈 멘트용: 수급 한 줄 / 특이점
def flows(df: pd.DataFrame) -> str:
    """기관 · 외국인 · 개인 당일 순매수 (예: 기관 +3.9만주 · 외국인 +2.1만주 · 개인 -6.3만주)."""
    t = df.iloc[-1]
    return " · ".join(f"{label} {fmt_shares(t[f'{col}_qty']) or '0주'}"
                      for label, col in (("기관", "기관계"), ("외국인", "외국인"), ("개인", "개인")))


def remarks(df: pd.DataFrame) -> str:
    """눈에 띄는 점: 기관 세부 주도 주체, 3일 이상 연속 매매, 없으면 20일 누적 우위."""
    t = df.iloc[-1]
    win = df.tail(WINDOW)
    out = []
    inst = t["기관계_qty"]
    if abs(inst) >= 1e4:
        sign = 1 if inst > 0 else -1
        lead = max(SUB_INST, key=lambda n: t[f"{n}_qty"] * sign)
        if t[f"{lead}_qty"] * sign >= abs(inst) * 0.5:
            out.append(f"기관 {'매수' if sign > 0 else '매도'}는 {lead} 주도({fmt_shares(t[f'{lead}_qty'])})")
    streaks = []
    for n in ["외국인", "기관계", "개인", "연기금등"]:
        s = streak(df[f"{n}_qty"])
        if abs(s) >= 3:
            streaks.append((abs(s), "기관" if n == "기관계" else n, s))
    for _, name, s in sorted(streaks, reverse=True)[:2]:
        out.append(f"{name} {abs(s)}일 연속 순{'매수' if s > 0 else '매도'}")
    if not out:
        cum = {n: win[f"{n}_qty"].sum() for n in MAIN_GROUPS}
        top = max(cum, key=lambda n: abs(cum[n]))
        name = "기관" if top == "기관계" else top
        out.append(f"{len(win)}일 누적 {name} 순{'매수' if cum[top] > 0 else '매도'} 우위({fmt_shares(cum[top])})")
    return " · ".join(out)
