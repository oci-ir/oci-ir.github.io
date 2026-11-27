"""API 응답 → 정리된 표, 누적 이력(CSV) 관리."""
from pathlib import Path

import pandas as pd

from config import INVESTORS

HISTORY = Path(__file__).resolve().parent.parent / "data" / "history.csv"


def to_frame(code: str, daily: dict[str, dict]) -> pd.DataFrame:
    """krx.KRX.daily() 결과 → 일자별 행. 금액은 억원."""
    recs = []
    for d, v in sorted(daily.items()):
        rec = {"date": d, "code": code, "close": v["close"], "chg": v["chg"],
               "chg_rate": v["chg_rate"], "volume": v["volume"]}
        for name, cols, _ in INVESTORS:
            rec[f"{name}_qty"] = sum(v["qty"].get(c, 0) for c in cols)
            rec[f"{name}_amt"] = round(sum(v["amt"].get(c, 0) for c in cols) / 1e8, 2)
        recs.append(rec)
    return pd.DataFrame(recs)


def load() -> pd.DataFrame:
    if HISTORY.exists():
        return pd.read_csv(HISTORY, dtype={"date": str, "code": str})
    return pd.DataFrame()


def merge_save(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    df = pd.concat([old, new], ignore_index=True) if len(old) else new.copy()
    df = (df.drop_duplicates(subset=["date", "code"], keep="last")
            .sort_values(["code", "date"]).reset_index(drop=True))
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(HISTORY, index=False, encoding="utf-8")
    return df
