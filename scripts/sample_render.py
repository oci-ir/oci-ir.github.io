"""API 없이 가짜 데이터로 이미지 레이아웃을 확인하는 용도."""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

import render  # noqa: E402
import summary  # noqa: E402
from config import INVESTORS, STOCKS  # noqa: E402

random.seed(7)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "sample"
out.mkdir(parents=True, exist_ok=True)

for st in STOCKS:
    rows, d, px = [], date(2026, 10, 28), 98000 if st["code"] == "010060" else 72000
    while len(rows) < 22:
        d += timedelta(days=1)
        if d.weekday() >= 5:
            continue
        chg = round(px * random.uniform(-0.04, 0.04), -2)
        px += chg
        rec = {"date": d.strftime("%Y%m%d"), "code": st["code"], "close": px, "chg": chg,
               "chg_rate": chg / (px - chg) * 100, "volume": 300000}
        subs = {n: random.randint(-15000, 15000) for n, *_ in INVESTORS[3:10]}
        subs["연기금등"] += 4000
        rec["기관계_qty"] = sum(subs.values())
        rec["외국인_qty"] = random.randint(-40000, 60000)
        rec["기타법인_qty"] = random.randint(-3000, 3000)
        rec["개인_qty"] = -(rec["기관계_qty"] + rec["외국인_qty"] + rec["기타법인_qty"])
        for n, q in subs.items():
            rec[f"{n}_qty"] = q
        for n, *_ in INVESTORS:
            rec[f"{n}_amt"] = rec[f"{n}_qty"] * px / 1e8
        rows.append(rec)
    df = pd.DataFrame(rows)
    s = summary.make(df)
    p = out / f"sample_{st['code']}.png"
    render.render(st, df, s, p)
    print(p, "|", s)
