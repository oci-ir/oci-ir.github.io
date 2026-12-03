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
    """요약(외국인·기관 중심, 개인 언급 없음). 줄바꿈(
)으로 구분된 최대 3줄.

    - 외국인·기관 중 당일 움직임이 큰 쪽부터 한 줄씩 (3일+ 연속이면 표시)
    - 기관 줄 바로 아래 └ 줄: 세부 주도 주체(절반 이상), 연기금등 3일+ 연속 매매
    """
    t = df.iloc[-1]
    lines = []

    def word(q):
        return "순매수" if q > 0 else "순매도"

    def actor(col, label):
        q = t[f"{col}_qty"]
        st = streak(df[f"{col}_qty"])
        return f"{label} {fmt_shares(q)} {word(q)}" + (f"({abs(st)}일 연속)" if abs(st) >= 3 else "")

    def inst_detail():
        q = t["기관계_qty"]
        sign = 1 if q > 0 else -1
        out = []
        lead = max(SUB_INST, key=lambda n: t[f"{n}_qty"] * sign)
        pst = streak(df["연기금등_qty"])
        if abs(q) >= 1000 and t[f"{lead}_qty"] * sign >= abs(q) * 0.5:
            txt = f"{lead} {fmt_shares(t[f'{lead}_qty'])} 주도"
            if lead == "연기금등" and abs(pst) >= 3:
                txt += f"({abs(pst)}일 연속)"
                pst = 0
            out.append(txt)
        if abs(pst) >= 3:
            out.append(f"연기금등 {abs(pst)}일 연속 {word(pst)}")
        return ", ".join(out)

    order = sorted([("외국인", "외국인"), ("기관계", "기관")], key=lambda x: -abs(t[f"{x[0]}_qty"]))
    inst_shown = False
    for i, (col, label) in enumerate(order):
        if abs(t[f"{col}_qty"]) < (1000 if i == 0 else 5000):
            continue
        lines.append(actor(col, label))
        if col == "기관계":
            inst_shown = True
            det = inst_detail()
            if det:
                lines.append(f"└ {det}")
    if not inst_shown:
        pst = streak(df["연기금등_qty"])
        if abs(pst) >= 3:
            lines.append(f"연기금등 {abs(pst)}일 연속 {word(pst)}")
    return "\n".join(lines[:3]) if lines else "외국인·기관 수급 변화 미미"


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
