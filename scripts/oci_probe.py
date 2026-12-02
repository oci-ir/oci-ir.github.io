"""OCI(456040) 외국인 매도 성격 확인용 1회 조회: 공매도·외국인 보유·투자자별 매수/매도 총량."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from krx import KRX  # noqa: E402

ISIN, START, END = "KR7456040005", "20261118", os.environ.get("END", "20261202")

QUERIES = [
    ("공매도 거래 (일별)", {"bld": "dbms/MDC/STAT/srt/MDCSTAT30102", "isuCd": ISIN, "strtDd": START, "endDd": END}),
    ("공매도 잔고 (일별)", {"bld": "dbms/MDC/STAT/srt/MDCSTAT30502", "isuCd": ISIN, "strtDd": START, "endDd": END}),
    ("외국인 보유량 (일별)", {"bld": "dbms/MDC/STAT/standard/MDCSTAT03702", "searchType": "2", "mktId": "ALL",
                         "trdDd": END, "isuCd": ISIN, "strtDd": START, "endDd": END, "share": "1"}),
    ("투자자별 매도/매수 총량 (당일)", {"bld": "dbms/MDC/STAT/standard/MDCSTAT02301", "isuCd": ISIN,
                               "strtDd": END, "endDd": END, "inqTpCd": "1", "trdVolVal": "1",
                               "askBid": "3", "detailView": "1"}),
]

k = KRX(os.environ["KRX_ID"], os.environ["KRX_PW"])
for name, q in QUERIES:
    print(f"\n===== {name} [{q['bld'].split('/')[-1]}]")
    try:
        body = k._post(dict(q))
    except Exception as e:  # noqa: BLE001
        print("실패:", str(e)[:300])
        continue
    rows = next((v for v in body.values() if isinstance(v, list)), [])
    print(f"{len(rows)}행")
    for r in rows[:15]:
        print(json.dumps(r, ensure_ascii=False))
