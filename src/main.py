"""OCI홀딩스·OCI 투자자별 순매수 리포트.

  python src/main.py build [--date YYYYMMDD] [--force]
      장 마감 후 데이터 조회 → 이력 누적 → 이미지·페이지 생성
  python src/main.py send --pages-url URL [--test]
      생성된 이미지를 카톡으로 발송 (--test: 나에게만)
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

import history  # noqa: E402
import kakao  # noqa: E402
import render  # noqa: E402
import summary  # noqa: E402
import webpage  # noqa: E402
from config import IMG_H, IMG_W, INVESTORS, KST, STOCKS  # noqa: E402
from krx import KRX  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "state.json"
PENDING = ROOT / "data" / "pending.json"

READY_AT = (15, 40)     # 이 시각부터 조회
DEADLINE = (18, 30)     # 이때까지 당일 데이터가 없으면 휴장일로 간주 (KRX 반영 지연 대비)
POLL_SEC = 120


def load_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def save_state(st: dict):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def gh_output(**kv):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            for k, v in kv.items():
                f.write(f"{k}={v}\n")


def at(h: int, m: int) -> datetime:
    return datetime.now(KST).replace(hour=h, minute=m, second=0, microsecond=0)


def has_today(daily: dict, date: str) -> bool:
    v = daily.get(date)
    return bool(v and v["close"] and any(v["qty"].get(c) for _, cols, _ in INVESTORS for c in cols))


def cmd_build(args):
    now = datetime.now(KST)
    date = args.date or now.strftime("%Y%m%d")
    st = load_state()

    if not args.date and now.weekday() >= 5:
        print("주말이라 건너뜁니다.")
        return gh_output(ready="false")
    if not args.force and date in (st.get("last_sent"), st.get("last_skipped")):
        print(f"{date}는 이미 처리됨({st}).")
        return gh_output(ready="false")

    krx = KRX(os.environ["KRX_ID"], os.environ["KRX_PW"])
    start = (datetime.strptime(date, "%Y%m%d") - timedelta(days=45)).strftime("%Y%m%d")

    if not args.date:
        wait = (at(*READY_AT) - datetime.now(KST)).total_seconds()
        if wait > 0:
            print(f"{wait / 60:.1f}분 대기 (15:40까지)")
            time.sleep(wait)

    while True:
        raw = {s["code"]: krx.daily(s["isin"], start, date) for s in STOCKS}
        if all(has_today(r, date) for r in raw.values()):
            break
        if args.date or datetime.now(KST) >= at(*DEADLINE):
            print(f"{date} 데이터 없음 → 휴장일로 보고 건너뜁니다.")
            st["last_skipped"] = date
            save_state(st)
            return gh_output(ready="false", skipped="true")
        print("당일 데이터 대기 중…")
        time.sleep(POLL_SEC)

    df = history.load()
    for s in STOCKS:
        df = history.merge_save(df, history.to_frame(s["code"], raw[s["code"]]))

    img_dir = webpage.IMG
    img_dir.mkdir(parents=True, exist_ok=True)
    pending = {"date": date, "items": []}
    for s in STOCKS:
        sdf = df[(df["code"] == s["code"]) & (df["date"] <= date)].sort_values("date").reset_index(drop=True)
        line = summary.make(sdf)
        fname = f"{date}_{s['code']}.png"
        render.render(s, sdf, line, img_dir / fname)
        t = sdf.iloc[-1]
        pending["items"].append({"code": s["code"], "name": s["name"], "img": f"img/{fname}",
                                 "summary": line, "close": float(t["close"]), "chg_rate": float(t["chg_rate"])})
        print(f"{s['name']}: {line}")
    webpage.build()
    PENDING.write_text(json.dumps(pending, ensure_ascii=False, indent=2), encoding="utf-8")
    gh_output(ready="true")


def wait_url(url: str, timeout=300):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if requests.head(url, timeout=10).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(10)
    raise RuntimeError(f"페이지 배포 확인 실패: {url}")


def cmd_send(args):
    p = json.loads(PENDING.read_text(encoding="utf-8"))
    base = args.pages_url.rstrip("/") + "/"
    if not os.environ.get("KAKAO_REFRESH_TOKEN"):
        print(f"카카오 설정 전이라 발송은 건너뜁니다. 리포트: {base}")
        return
    rest_key = os.environ["KAKAO_REST_KEY"]
    secret = os.environ.get("KAKAO_CLIENT_SECRET", "")
    access, new_refresh = kakao.refresh(rest_key, os.environ["KAKAO_REFRESH_TOKEN"], secret)

    if new_refresh:  # 리프레시 토큰이 교체되면 시크릿도 갱신
        repo, pat = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_PAT")
        if repo and pat:
            import gh_secret
            gh_secret.update_secret(repo, "KAKAO_REFRESH_TOKEN", new_refresh, pat)
            print("카카오 리프레시 토큰 갱신 → 시크릿 업데이트 완료")
        else:
            print("[경고] 리프레시 토큰이 갱신됐지만 GH_PAT가 없어 저장하지 못했습니다.")

    uuids = [u.strip() for u in os.environ.get("KAKAO_RECEIVER_UUIDS", "").split(",") if u.strip()]
    d = datetime.strptime(p["date"], "%Y%m%d")
    failed = set()
    for it in p["items"]:
        img = base + it["img"]
        wait_url(img)
        tpl = kakao.feed_template(
            title=f"{it['name']} 수급 {d.month}/{d.day} ({it['chg_rate']:+.2f}%)",
            desc=it["summary"], image_url=f"{img}?v={p['date']}",
            link_url=f"{base}r/{p['date']}.html#s{it['code']}",
            w=IMG_W, h=IMG_H)
        kakao.send_memo(access, tpl)
        if uuids and not args.test:
            failed |= set(kakao.send_friends(access, uuids, tpl))
        time.sleep(1)

    print(f"발송 완료: 나 + 팀원 {0 if args.test else len(uuids)}명" +
          (f" (실패 {len(failed)}명: {sorted(failed)})" if failed else ""))
    if not args.test:
        st = load_state()
        st["last_sent"] = p["date"]
        save_state(st)
    if failed:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--date", default="")
    b.add_argument("--force", action="store_true")
    s = sub.add_parser("send")
    s.add_argument("--pages-url", required=True)
    s.add_argument("--test", action="store_true")
    a = ap.parse_args()
    cmd_build(a) if a.cmd == "build" else cmd_send(a)


if __name__ == "__main__":
    main()
