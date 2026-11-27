"""KRX 로그인·조회 확인 (내 PC에서): python scripts/krx_check.py [YYYYMMDD]
사내망 SSL은 truststore(pip install truststore)로 자동 처리."""
import getpass
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from config import INVESTORS, KST, STOCKS  # noqa: E402
from krx import KRX  # noqa: E402

date = sys.argv[1] if len(sys.argv) > 1 else datetime.now(KST).strftime("%Y%m%d")
start = (datetime.strptime(date, "%Y%m%d") - timedelta(days=10)).strftime("%Y%m%d")
k = KRX(os.environ.get("KRX_ID") or input("KRX 아이디: "),
        os.environ.get("KRX_PW") or getpass.getpass("KRX 비밀번호: "))
k.login()
print(f"로그인 성공 ({datetime.now(KST):%H:%M:%S})")
for s in STOCKS:
    daily = k.daily(s["isin"], start, date)
    last = max(daily) if daily else None
    print(f"\n{s['name']} 최신 데이터 일자: {last}  {'(오늘 반영됨)' if last == date else '(오늘 미반영)'}")
    if last:
        v = daily[last]
        print(f"  종가 {v['close']:,.0f} ({v['chg_rate']:+.2f}%)")
        for name, cols, _ in INVESTORS:
            print(f"  {name:6s} {sum(v['qty'].get(c, 0) for c in cols):>+12,.0f}주")
