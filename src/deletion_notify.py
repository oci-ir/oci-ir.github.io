"""KOSPI200 편출 종목 수급 요약 → 카톡 (나에게).

수집·요약은 oci-ir/kospi200-deletion 저장소가 하고, 여기서는 그 페이지의 summary.json 문구를 그대로 보낸다.
같은 날짜는 한 번만 보낸다 (data/deletion_sent.txt).

  python src/deletion_notify.py          # 오늘 요약이 올라왔고 아직 안 보냈으면 발송
  python src/deletion_notify.py --test   # 날짜·발송기록 무시하고 최신 요약을 나에게 발송
"""
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kakao  # noqa: E402
import token_store  # noqa: E402
from config import KST  # noqa: E402

SUMMARY = "https://oci-ir.github.io/kospi200-deletion/summary.json"
SENT = Path(__file__).resolve().parent.parent / "data" / "deletion_sent.txt"


def main():
    test = "--test" in sys.argv
    today = datetime.now(KST).strftime("%Y%m%d")
    s = requests.get(SUMMARY, params={"t": int(time.time())}, timeout=20).json()
    sent = SENT.read_text().strip() if SENT.exists() else ""
    if not test:
        if s["date"] != today:
            print(f"오늘({today}) 요약이 아직 없음 (최신 {s['date']})")
            return
        if sent == today:
            print("오늘 이미 보냄")
            return

    access, new_refresh = kakao.refresh(os.environ["KAKAO_REST_KEY"], token_store.load(),
                                        os.environ.get("KAKAO_CLIENT_SECRET", ""))
    if new_refresh:
        token_store.save(new_refresh)
    tpl = kakao.text_template(s["kakao_text"], s["url"])
    tpl["button_title"] = "편출 종목 페이지"
    kakao.send_memo(access, tpl)
    print("발송:\n" + s["kakao_text"])
    if not test:
        SENT.write_text(today)


if __name__ == "__main__":
    main()
