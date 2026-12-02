"""OCI(456040) 12/2 외국인 매도 원인 가설 검증용 1회 조회.

1) KOSPI200 편출/편입 종목들의 외국인 매매 (12/2 당일, 발표 후 11/18~12/1 누적)
2) 12/2 코스피 외국인 순매도 상위 + 시장 전체 외국인
3) OCI 외국인 보유량 추이
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from krx import KRX, _num  # noqa: E402

D = os.environ.get("END", "20261202")
PRE_S, PRE_E = "20261118", "20261201"

DEL = ["지역난방공사", "OCI", "대한유화", "TKG휴켐스", "코스모화학", "아세아", "율촌화학",
       "SK아이이테크놀로지", "한화머시너리앤서비스홀딩스", "영풍", "한샘", "대상"]
ADD = ["두산퓨얼셀", "삼아알미늄", "한국쉘석유", "PI첨단소재", "가온전선", "일진전기", "대덕전자",
       "효성", "서울보증보험", "현대지에프홀딩스", "SK네트웍스"]
PEER = ["OCI홀딩스", "한화솔루션", "롯데케미칼", "금호석유화학", "SKC", "LG화학"]

k = KRX(os.environ["KRX_ID"], os.environ["KRX_PW"])


def rows(body):
    return next((v for v in body.values() if isinstance(v, list)), [])


# 종목 찾기
fin = rows(k._post({"bld": "dbms/comm/finder/finder_stkisu", "mktsel": "ALL", "typeNo": "0", "searchText": ""}))
by_name = {r["codeName"]: r for r in fin}


def find(name):
    if name in by_name:
        return by_name[name]
    c = [r for n, r in by_name.items() if name in n]
    return c[0] if c else None


def inv_sum(isin, s, e):
    out = {}
    for r in rows(k._post({"bld": "dbms/MDC/STAT/standard/MDCSTAT02301", "isuCd": isin, "strtDd": s, "endDd": e,
                           "inqTpCd": "1", "trdVolVal": "2", "askBid": "3", "detailView": "1"})):
        out[r["INVST_TP_NM"]] = r
    return out


def hold(isin):
    r = rows(k._post({"bld": "dbms/MDC/STAT/standard/MDCSTAT03702", "searchType": "2", "mktId": "ALL",
                      "trdDd": D, "isuCd": isin, "strtDd": PRE_S, "endDd": D, "share": "1"}))
    return r


def price(isin):
    r = rows(k._post({"bld": "dbms/MDC/STAT/standard/MDCSTAT01701", "isuCd": isin, "strtDd": D, "endDd": D,
                      "adjStkPrc_check": "", "adjStkPrc": "1", "share": "1", "money": "1"}))
    return r[0] if r else {}


def eok(v):
    return f"{_num(v) / 1e8:+.1f}억"


print("===== 1) 그룹별 외국인 순매수 (금액)  [당일 12/2 | 발표후 11/18~12/1 누적]  당일등락 · 당일 외국인 매도/매수 비중")
for label, names in (("편출", DEL), ("편입", ADD), ("업종", PEER)):
    print(f"--- {label}")
    for n in names:
        f = find(n)
        if not f:
            print(f"{n}: 종목 못 찾음")
            continue
        isin = f["full_code"]
        try:
            t = inv_sum(isin, D, D)
            p = inv_sum(isin, PRE_S, PRE_E)
            pr = price(isin)
            fo, ind, fin_, pen, trust = (t.get(x, {}) for x in ("외국인", "개인", "금융투자", "연기금 등", "투신"))
            tot = _num(t.get("전체", {}).get("ASK_TRDVAL", 0)) or 1
            print(f"{f['codeName']:<14} 당일 외인 {eok(fo.get('NETBID_TRDVAL', 0)):>8} (매도 {_num(fo.get('ASK_TRDVAL', 0)) / tot * 100:4.0f}% / 매수 {_num(fo.get('BID_TRDVAL', 0)) / tot * 100:4.0f}%)"
                  f" 개인 {eok(ind.get('NETBID_TRDVAL', 0)):>8} 금투 {eok(fin_.get('NETBID_TRDVAL', 0)):>7} 투신 {eok(trust.get('NETBID_TRDVAL', 0)):>7} 연기금 {eok(pen.get('NETBID_TRDVAL', 0)):>7}"
                  f" | 발표후 외인 {eok(p.get('외국인', {}).get('NETBID_TRDVAL', 0)):>8} | 등락 {pr.get('FLUC_RT', '?')}% 거래대금 {_num(pr.get('ACC_TRDVAL', 0)) / 1e8:.0f}억")
        except Exception as e:  # noqa: BLE001
            print(f"{n}: 실패 {str(e)[:150]}")

print("\n===== 2) 12/2 코스피 외국인 순매수/순매도 상위")
try:
    top = rows(k._post({"bld": "dbms/MDC/STAT/standard/MDCSTAT02401", "mktId": "STK", "invstTpCd": "9000",
                        "strtDd": D, "endDd": D}))
    print(f"{len(top)}종목, 키: {list(top[0].keys()) if top else ''}")
    srt = sorted(top, key=lambda r: _num(r.get("NETBID_TRDVAL", 0)))
    print("순매도 상위 15:")
    for r in srt[:15]:
        print(f"  {r.get('ISU_NM')} {eok(r.get('NETBID_TRDVAL', 0))}")
    print("순매수 상위 5:")
    for r in srt[-5:][::-1]:
        print(f"  {r.get('ISU_NM')} {eok(r.get('NETBID_TRDVAL', 0))}")
    tot = sum(_num(r.get("NETBID_TRDVAL", 0)) for r in top)
    print(f"코스피 전체 외국인 순매수 합: {tot / 1e8:+.0f}억")
    rank = [i for i, r in enumerate(srt) if r.get("ISU_NM") == "OCI"]
    print("OCI 순매도 순위:", rank[0] + 1 if rank else "?")
except Exception as e:  # noqa: BLE001
    print("실패", str(e)[:200])

print("\n===== 3) 편출 종목 외국인 보유율 (11/18 → 12/2)")
for n in DEL:
    f = find(n)
    if not f:
        continue
    try:
        h = hold(f["full_code"])
        if h:
            print(f"{f['codeName']:<14} {h[-1]['FORN_SHR_RT']}% → {h[0]['FORN_SHR_RT']}%  (보유 {h[-1]['FORN_HD_QTY']} → {h[0]['FORN_HD_QTY']})")
    except Exception as e:  # noqa: BLE001
        print(n, "실패", str(e)[:100])
