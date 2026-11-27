"""DART 새 공시 → 카톡 알림.

  python src/dart_main.py          # 새 공시가 있으면 발송 (처음 실행이면 기존 공시는 기록만)
  python src/dart_main.py --test   # 나에게만 발송

환경변수: DART_API_KEY, KAKAO_REST_KEY, KAKAO_CLIENT_SECRET, KAKAO_REFRESH_TOKEN,
          KAKAO_TOKEN_KEY, KAKAO_RECEIVER_UUIDS
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kakao  # noqa: E402
import token_store  # noqa: E402
from config import KST  # noqa: E402

# DART 고유번호 (opendart corpCode.xml 기준)
CORPS = [
    {"name": "OCI홀딩스", "corp_code": "00148896"},
    {"name": "OCI", "corp_code": "01760738"},
]
SEEN = Path(__file__).resolve().parent.parent / "data" / "dart_seen.json"
PAGES = "https://oci-ir.github.io/"
RM = {"유": "유가증권시장 공시", "정": "정정", "연": "연결", "철": "철회"}


def fetch(corp_code: str, days: int = 3) -> list[dict]:
    today = datetime.now(KST)
    r = requests.get("https://opendart.fss.or.kr/api/list.json", params={
        "crtfc_key": os.environ["DART_API_KEY"], "corp_code": corp_code,
        "bgn_de": (today - timedelta(days=days)).strftime("%Y%m%d"),
        "end_de": today.strftime("%Y%m%d"), "page_count": 100,
    }, timeout=20)
    body = r.json()
    if body.get("status") == "013":  # 조회된 데이터 없음
        return []
    if body.get("status") != "000":
        raise RuntimeError(f"DART 조회 실패: {body.get('status')} {body.get('message')}")
    return body.get("list", [])


def message(corp: str, x: dict) -> dict:
    d = x["rcept_dt"]
    tags = [RM[c] for c in x.get("rm", "") if c in RM]
    text = (f"[{corp} 공시]\n{x['report_nm'].strip()}\n\n"
            f"제출인: {x['flr_nm']}\n접수: {d[:4]}.{d[4:6]}.{d[6:]}"
            + (f"\n({', '.join(tags)})" if tags else ""))
    link = f"{PAGES}dart.html?r={x['rcept_no']}"
    tpl = kakao.text_template(text, link)
    tpl["button_title"] = "공시 보기"
    return tpl


def main():
    test = "--test" in sys.argv
    seen = json.loads(SEEN.read_text(encoding="utf-8")) if SEEN.exists() else None
    first_run = seen is None
    seen = set(seen or [])

    new = []
    for c in CORPS:
        for x in fetch(c["corp_code"]):
            if x["rcept_no"] not in seen:
                new.append((c["name"], x))
    new.sort(key=lambda t: t[1]["rcept_no"])  # 접수 순서대로

    if first_run and not test:
        print(f"처음 실행: 기존 공시 {len(new)}건은 기록만 하고 보내지 않습니다.")
        new_sent = new
    elif not new:
        print("새 공시 없음")
        return
    else:
        access, new_refresh = kakao.refresh(os.environ["KAKAO_REST_KEY"], token_store.load(),
                                            os.environ.get("KAKAO_CLIENT_SECRET", ""))
        if new_refresh:
            token_store.save(new_refresh)
        uuids = [u.strip() for u in os.environ.get("KAKAO_RECEIVER_UUIDS", "").split(",") if u.strip()]
        targets = new[-1:] if test else new
        for corp, x in targets:
            tpl = message(corp, x)
            kakao.send_memo(access, tpl)
            if uuids and not test:
                failed = kakao.send_friends(access, uuids, tpl)
                if failed:
                    print(f"[경고] 일부 실패: {failed}")
            print(f"발송: {corp} {x['report_nm'].strip()} ({x['rcept_no']})")
            time.sleep(1)
        if test:
            return
        new_sent = new

    seen |= {x["rcept_no"] for _, x in new_sent}
    # 최근 것만 보관 (DART 접수번호는 날짜로 시작)
    cutoff = (datetime.now(KST) - timedelta(days=30)).strftime("%Y%m%d")
    SEEN.parent.mkdir(parents=True, exist_ok=True)
    SEEN.write_text(json.dumps(sorted(r for r in seen if r[:8] >= cutoff), indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
