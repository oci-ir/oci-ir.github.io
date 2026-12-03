"""OCI홀딩스·OCI 투자자별 순매수 리포트.

  python src/main.py build [--date YYYYMMDD] [--force]
      장 마감 후 데이터 조회 → 이력 누적 → 이미지·페이지 생성
      → docs/img/{날짜}_board.png : 종목마다 한 줄 [카드 | 누적 차트], 두 종목 위아래 한 장 (팀즈 공유용)
      → docs/msg/{날짜}.html      : 팀즈 멘트(인사 + 수급 표 + 맺음말, 페이지에서 [멘트 복사])
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import history  # noqa: E402
import message  # noqa: E402
import render  # noqa: E402
import shortsell  # noqa: E402
import summary  # noqa: E402
import webpage  # noqa: E402
from config import INVESTORS, KST, STOCKS  # noqa: E402
from krx import KRX  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "state.json"

READY_AT = (15, 41)     # 이 시각부터 조회
WAIT_MAX_SEC = 120      # 15:40 외부 알람처럼 이만큼 안쪽으로 일찍 깨면 READY_AT까지 기다림
DEADLINE = (18, 30)     # 이때까지 당일 데이터가 없으면 휴장일로 간주 (KRX 반영 지연 대비)
SHOW_SHORT = False  # 공매도 추이 차트 (2026-12-03 사용자 요청으로 잠시 뺌, True면 다시 생성)
POLL_SEC = 20       # 당일 데이터가 아직 없으면 이 간격으로 재조회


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

    # 너무 일찍 깨면 바로 끝낸다 (다음 알람이 다시 깨움). 직전(15:40 알람)이면 15:41까지만 기다린다.
    early = (at(*READY_AT) - now).total_seconds()
    if not args.date and not args.force and early > 0:
        if early > WAIT_MAX_SEC:
            print("15:41 이전이라 건너뜁니다.")
            return gh_output(ready="false")
        print(f"15:41까지 {early:.0f}초 대기", flush=True)
        time.sleep(early)

    krx = KRX(os.environ["KRX_ID"], os.environ["KRX_PW"])
    start = (datetime.strptime(date, "%Y%m%d") - timedelta(days=45)).strftime("%Y%m%d")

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
    items = []
    for s in STOCKS:
        sdf = df[(df["code"] == s["code"]) & (df["date"] <= date)].sort_values("date").reset_index(drop=True)
        line = summary.make(sdf)
        fname = f"{date}_{s['code']}.png"
        render.render(s, sdf, line, img_dir / fname)
        render.render_block(s, sdf, line, img_dir / f"{date}_{s['code']}_block.png")
        print(f"{s['name']}: {line}")
        rows = None
        if SHOW_SHORT:
            try:  # 공매도는 실패해도 수급 리포트는 그대로 나간다
                rows = shortsell.fetch(krx, s, start, date)
                render.render_short(s, rows, img_dir / f"{date}_{s['code']}_short.png")
                print(f"{s['name']} 공매도: {message.short_line(rows, date)}")
            except Exception as e:
                print(f"[경고] {s['name']} 공매도 차트 생략: {e.__class__.__name__}: {e}")
                rows = None
        t = sdf.iloc[-1]
        items.append({"name": s["name"], "close": float(t["close"]), "chg_rate": float(t["chg_rate"]),
                      "summary": line, "short_rows": rows, "df": sdf})
    # 한 장: 종목마다 한 줄 [카드 | 누적 차트] (공매도 차트는 SHOW_SHORT일 때만 생성, 보드에는 안 붙임)
    for s in STOCKS:   # 종목별 한 장 (블록 + 주석·자료)
        render.render_stock_image(date, s, img_dir, img_dir / f"{date}_{s['code']}_board.png")
    webpage.MSG.mkdir(parents=True, exist_ok=True)
    (webpage.MSG / f"{date}.html").write_text(message.make_short(date), encoding="utf-8")
    webpage.build()
    if not args.date:          # 오늘 처리 완료 → 남은 예약 실행은 바로 끝남
        st["last_sent"] = date
        save_state(st)
    gh_output(ready="true")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--date", default="")
    b.add_argument("--force", action="store_true")
    a = ap.parse_args()
    cmd_build(a)


if __name__ == "__main__":
    main()
