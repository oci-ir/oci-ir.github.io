"""공매도·대차 추이 (차트·멘트용).

- 공매도 거래량·전체 거래량: KRX [32001] srt/MDCSTAT30102 (거래량은 시간외 포함)
- 공매도 잔고: KRX [33001] srt/MDCSTAT30502 (T+2 공시)
- 대차잔고: 금융투자협회 FreeSIS 대차거래추이 STATSCU0100000140 (로그인 불필요, 다음 날 아침 공시)
- 비율 분모 = 그날 상장주식수 (KRX)
"""
import requests

from config import WINDOW

KOFIA = "https://freesis.kofia.or.kr"
KOFIA_SVC = "STATSCU0100000140"


def _num(v) -> float:
    s = str(v if v is not None else "").replace(",", "").strip()
    try:
        return float(s) if s not in ("", "-") else 0.0
    except ValueError:
        return 0.0


def _rows(js: dict) -> list:
    return js.get("OutBlock_1") or js.get("output") or js.get("block1") or []


def lending(code: str, start: str, end: str) -> dict[str, float]:
    """{YYYYMMDD: 대차잔고 주수}"""
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140 Safari/537.36"
    s.get(f"{KOFIA}/stat/FreeSIS.do?parentDivId=MSIS10000000000000&serviceId={KOFIA_SVC}", timeout=20)
    dm = {"tmpV40": "1", "tmpV41": "1", "tmpV1": "D", "tmpV45": start, "tmpV46": end,
          "tmpV72": code, "OBJ_NM": f"{KOFIA_SVC}BO"}
    rows = s.post(f"{KOFIA}/meta/getMetaDataList.do", json={"dmSearch": dm}, timeout=30).json().get("ds1", [])
    return {str(x["TMPV1"]): _num(x["TMPV5"]) for x in rows
            if str(x.get("TMPV1", "")).isdigit() and x.get("TMPV5") is not None}


def fetch(krx, stock: dict, start: str, date: str) -> list[dict]:
    """기준일까지 최근 WINDOW 거래일 [{date, short, bal, lend}] (단위 %, 없으면 None)."""
    p = {"isuCd": stock["isin"], "strtDd": start, "endDd": date, "share": "1", "money": "1"}
    listed = {r["TRD_DD"].replace("/", ""): _num(r["LIST_SHRS"]) for r in krx.price(stock["isin"], start, date)}
    short = {r["TRD_DD"].replace("/", ""): (_num(r["CVSRTSELL_TRDVOL"]), _num(r["ACC_TRDVOL"]))
             for r in _rows(krx._post({"bld": "dbms/MDC/STAT/srt/MDCSTAT30102", **p}))}
    bal = {r["RPT_DUTY_OCCR_DD"].replace("/", ""): _num(r["BAL_QTY"]) / _num(r["LIST_SHRS"]) * 100
           for r in _rows(krx._post({"bld": "dbms/MDC/STAT/srt/MDCSTAT30502", **p})) if _num(r["LIST_SHRS"])}
    try:
        lend = lending(stock["code"], start, date)
    except Exception as e:  # 대차잔고를 못 받아도 나머지는 그린다
        print(f"[경고] {stock['name']} 대차잔고 조회 실패: {e.__class__.__name__}")
        lend = {}
    days = sorted(d for d in listed if d <= date)
    # 당일 공매도 거래량이 아직 0으로만 나오면(집계 전) 그날 공매도 값은 비워 둔다
    if days and short.get(days[-1], (0, 0))[0] == 0:
        short.pop(days[-1], None)
    out = []
    for d in days[-WINDOW:]:
        s, vol = short.get(d, (0, 0))
        out.append({"date": d,
                    "short": s / vol * 100 if d in short and vol else None,
                    "bal": bal.get(d),
                    "lend": lend[d] / listed[d] * 100 if d in lend and listed.get(d) else None})
    return out


def latest(rows: list[dict], key: str):
    """(값, 날짜) — 값이 있는 마지막 날."""
    for r in reversed(rows):
        if r[key] is not None:
            return r[key], r["date"]
    return None, None


def average(rows: list[dict], key: str):
    v = [r[key] for r in rows if r[key] is not None]
    return sum(v) / len(v) if v else None
