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
    """df: 한 종목의 날짜 오름차순 이력."""
    today = df.iloc[-1]
    win = df.tail(WINDOW)
    parts = []

    # 1) 오늘의 주도 주체 (개인/외국인/기관 중 순매수 최대)
    buyer = max(MAIN_GROUPS, key=lambda n: today[f"{n}_qty"])
    seller = min(MAIN_GROUPS, key=lambda n: today[f"{n}_qty"])
    if today[f"{buyer}_qty"] > 0:
        txt = f"{buyer} {fmt_shares(today[f'{buyer}_qty'])} 순매수"
        if buyer == "기관계":
            top_sub = max(SUB_INST, key=lambda n: today[f"{n}_qty"])
            if today[f"{top_sub}_qty"] > 0:
                txt = f"기관 {fmt_shares(today['기관계_qty'])} 순매수({top_sub} 주도)"
        parts.append(txt)
    if today[f"{seller}_qty"] < 0:
        name = "기관" if seller == "기관계" else seller
        parts.append(f"{name} 매도")

    # 2) 눈에 띄는 연속 매매 (3일 이상, 가장 긴 것)
    cands = []
    for n in ["외국인", "기관계", "연기금등", "개인"]:
        s = streak(df[f"{n}_qty"])
        if abs(s) >= 3:
            cands.append((abs(s), n, s))
    if cands:
        _, n, s = max(cands)
        name = "기관" if n == "기관계" else n
        st_txt = f"{abs(s)}일 연속 순{'매수' if s > 0 else '매도'}"
        if s > 0 and n == buyer and parts and parts[0].startswith(name):
            parts[0] = parts[0].replace(" 순매수", f" 순매수, {abs(s)}일 연속", 1)
        elif s < 0 and n == seller and parts and parts[-1] == f"{name} 매도":
            parts[-1] = f"{name} {st_txt}"
        else:
            parts.append(f"{name} {st_txt}")
    else:
        # 3) 없으면 20일 누적 최대 순매수 주체
        cum = {n: win[f"{n}_qty"].sum() for n in MAIN_GROUPS}
        top = max(cum, key=cum.get)
        if cum[top] > 0:
            name = "기관" if top == "기관계" else top
            parts.append(f"{len(win)}일 누적 {name} 우위({fmt_shares(cum[top])})")

    return " · ".join(parts[:3]) if parts else "주요 주체 순매수 변화 미미"
