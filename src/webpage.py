"""GitHub Pages용 모바일 페이지 생성 (카톡 카드의 '크게 보기' 대상)."""
import re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from config import KST, STOCKS

DOCS = Path(__file__).resolve().parent.parent / "docs"
IMG = DOCS / "img"
KEEP_DAYS = 120
WEEK = "월화수목금토일"

STYLE = """
:root{--bg:#ffffff;--ink:#191919;--ink2:#666;--rule:#e6e8eb;--panel:#f4f6f9}
@media (prefers-color-scheme:dark){:root{--bg:#141414;--ink:#efefef;--ink2:#9c9c9c;--rule:#2a2a2a;--panel:#1f1f1f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif}
main{max-width:640px;margin:0 auto;padding:20px 16px 48px}
h1{font-size:20px;margin:4px 0 2px}p.sub{color:var(--ink2);margin:0 0 16px;font-size:14px}
img{width:100%;height:auto;display:block;border-radius:12px;border:1px solid var(--rule);margin:0 0 14px;background:#fff}
h2{font-size:16px;margin:28px 0 8px}
ul{list-style:none;padding:0;margin:0}li{border-top:1px solid var(--rule);padding:12px 2px;display:flex;justify-content:space-between;gap:8px}
a{color:inherit}li a{color:var(--ink2);font-size:14px}
"""


VIEWER_STYLE = """
section{margin:0 0 22px}h2{margin:18px 0 8px}
.zoom{margin:0 0 12px;overflow:auto;-webkit-overflow-scrolling:touch;border-radius:12px;border:1px solid var(--rule);background:#fff}
.zoom img{border:0;border-radius:0;margin:0;cursor:zoom-in}
.zoom.on img{width:220%;max-width:none;cursor:zoom-out}
"""
VIEWER_JS = """<script>
document.querySelectorAll('.zoom').forEach(function(z){
  z.addEventListener('click',function(e){
    var r=z.getBoundingClientRect(),fx=(e.clientX-r.left)/r.width,fy=(e.clientY-r.top)/r.height;
    var on=z.classList.toggle('on');
    if(on){z.style.height=r.height+'px';z.scrollLeft=fx*z.scrollWidth-r.width/2;z.scrollTop=fy*z.scrollHeight-r.height/2;}
    else{z.style.height='';}
  });
});
</script>"""


def _label(d: str) -> str:
    dt = datetime.strptime(d, "%Y%m%d")
    return f"{dt:%Y.%m.%d} ({WEEK[dt.weekday()]})"


def build():
    IMG.mkdir(parents=True, exist_ok=True)
    cutoff = (datetime.now(KST) - timedelta(days=KEEP_DAYS)).strftime("%Y%m%d")
    by_date = defaultdict(dict)
    for p in IMG.glob("*.png"):
        m = re.match(r"(\d{8})_(\d{6})(_chart)?\.png$", p.name)
        if not m:
            continue
        if m.group(1) < cutoff:
            p.unlink()
            continue
        if not m.group(3):
            by_date[m.group(1)][m.group(2)] = p.name
    dates = sorted(by_date, reverse=True)
    names = {s["code"]: s["name"] for s in STOCKS}

    body = []
    if dates:
        d0 = dates[0]
        body.append(f"<h1>OCI 수급 리포트</h1><p class='sub'>{_label(d0)} 장마감 · 투자자별 순매수</p>")
        for s in STOCKS:
            if s["code"] in by_date[d0]:
                body.append(f"<a href='r/{d0}.html#s{s['code']}'><img src='img/{by_date[d0][s['code']]}' alt='{s['name']} {d0} 투자자별 순매수'></a>")
        if len(dates) > 1:
            body.append("<h2>지난 리포트</h2><ul>")
            for d in dates[1:]:
                links = " · ".join(f"<a href='r/{d}.html#s{c}'>{names.get(c, c)}</a>"
                                   for c in [s["code"] for s in STOCKS] if c in by_date[d])
                body.append(f"<li><span>{_label(d)}</span><span>{links}</span></li>")
            body.append("</ul>")
    else:
        body.append("<h1>OCI 수급 리포트</h1><p class='sub'>아직 생성된 리포트가 없습니다.</p>")

    # 날짜별 보기 화면 (카톡 카드 '크게 보기' 대상) — 핀치 확대 + 탭하면 2배 확대
    rdir = DOCS / "r"
    rdir.mkdir(exist_ok=True)
    for old in rdir.glob("*.html"):
        if old.stem not in by_date:
            old.unlink()
    for d in dates:
        imgs = "".join(
            f"<section id='s{c}'><h2>{names.get(c, c)}</h2>"
            f"<div class='zoom'><img src='../img/{by_date[d][c]}' alt='{names.get(c, c)} {d} 투자자별 순매수'></div>"
            + (f"<div class='zoom'><img src='../img/{d}_{c}_chart.png' alt='{names.get(c, c)} 20거래일 누적 순매수 차트'></div>"
               if (IMG / f"{d}_{c}_chart.png").exists() else "")
            + "</section>"
            for c in [s["code"] for s in STOCKS] if c in by_date[d])
        (rdir / f"{d}.html").write_text(
            "<!doctype html><html lang='ko'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=6,user-scalable=yes'>"
            f"<meta name='robots' content='noindex'><title>OCI 수급 {_label(d)}</title>"
            f"<style>{STYLE}{VIEWER_STYLE}</style></head><body><main>"
            f"<h1>OCI 수급 리포트</h1><p class='sub'>{_label(d)} 장마감 · 이미지를 누르면 확대 (두 손가락으로도 확대 가능)</p>"
            f"{imgs}<p class='sub'><a href='../'>지난 리포트 보기</a></p></main>{VIEWER_JS}</body></html>",
            encoding="utf-8")

    (DOCS / "index.html").write_text(
        "<!doctype html><html lang='ko'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=6,user-scalable=yes'>"
        "<meta name='robots' content='noindex'><title>OCI 수급 리포트</title>"
        f"<style>{STYLE}</style></head><body><main>{''.join(body)}</main></body></html>",
        encoding="utf-8")
