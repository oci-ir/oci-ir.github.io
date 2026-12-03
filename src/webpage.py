"""GitHub Pages 리포트 페이지 생성.

첫 화면 맨 위에 두 종목 한 장 이미지(팀즈 공유용)와 [이미지 복사] 버튼.
"""
import re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from config import KST, STOCKS

DOCS = Path(__file__).resolve().parent.parent / "docs"
IMG = DOCS / "img"
MSG = DOCS / "msg"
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
main.wide{max-width:1120px}
.bar{display:flex;align-items:center;gap:10px;margin:0 0 10px;flex-wrap:wrap}
.copy{font:inherit;font-size:15px;font-weight:600;padding:10px 18px;border-radius:10px;border:0;
background:#2f6fdb;color:#fff;cursor:pointer}.copy:active{transform:translateY(1px)}
.copy.ok{background:#00a37a}.msg{color:var(--ink2);font-size:13px}
.step{font-weight:700;font-size:15px}
.boards{display:grid;grid-template-columns:1fr;gap:20px;align-items:start}
.boards img{margin:0}
textarea.ment{width:100%;box-sizing:border-box;font:inherit;font-size:15px;line-height:1.6;padding:12px 14px;
border:1px solid var(--rule);border-radius:12px;background:var(--panel);color:var(--ink);resize:vertical;margin:0 0 22px}
"""

COPY_JS = """<script>
document.querySelectorAll('.copy-text').forEach(function(b){
  var label=b.textContent, ta=document.getElementById(b.dataset.target);
  function done(t){b.textContent=t;b.classList.add('ok');setTimeout(function(){b.textContent=label;b.classList.remove('ok');},2500);}
  b.addEventListener('click',function(){
    var fallback=function(){ta.select();document.execCommand('copy');done('복사됨 · 팀즈에서 Ctrl+V');};
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(ta.value).then(function(){done('복사됨 · 팀즈에서 Ctrl+V');},fallback);
    }else{fallback();}
  });
});
document.querySelectorAll('.copy[data-src]').forEach(function(b){
  var label=b.textContent, src=b.dataset.src, name=b.dataset.name;
  function done(t){b.textContent=t;b.classList.add('ok');setTimeout(function(){b.textContent=label;b.classList.remove('ok');},2500);}
  function download(){var a=document.createElement('a');a.href=src;a.download=name;document.body.appendChild(a);a.click();a.remove();done('다운로드됨');}
  b.addEventListener('click',function(){
    if(!(navigator.clipboard&&window.ClipboardItem)){return download();}
    var blob=fetch(src,{cache:'no-store'}).then(function(r){return r.blob();});
    navigator.clipboard.write([new ClipboardItem({'image/png':blob})])
      .then(function(){done('복사됨 · 팀즈에서 Ctrl+V');})
      .catch(download);
  });
});
</script>"""


def _ment(d: str) -> str:
    f = MSG / f"{d}.txt"
    if not f.exists():
        return ""
    import html
    text = f.read_text(encoding="utf-8")
    rows = text.count("\n") + 2
    return (f"<div class='bar'><span class='step'>① 멘트</span><button class='copy copy-text' data-target='m{d}'>멘트 복사</button>"
            "<span class='msg'>고쳐서 복사해도 됩니다</span></div>"
            f"<textarea class='ment' id='m{d}' rows='{rows}' spellcheck='false'>{html.escape(text)}</textarea>")


def _boards(d: str, base: str) -> str:
    """① 멘트 + 종목별 한 장 이미지(②, ③ …)와 복사 버튼. base: 페이지에서 img 폴더까지 경로."""
    imgs = [(label, f) for label, f in (("요약표", f"{d}_table.png"), ("상세 이미지", f"{d}_board.png"))
            if (IMG / f).exists()]
    if not imgs:
        imgs = [(st["name"], f"{d}_{st['code']}_board.png") for st in STOCKS
                if (IMG / f"{d}_{st['code']}_board.png").exists()]
    if not imgs:
        return ""
    has_msg = (MSG / f"{d}.txt").exists()
    out = [_ment(d), "<div class='boards'>"]
    for i, (name, f) in enumerate(imgs):
        src = f"{base}{f}?v={_v(f)}"
        step = f"<span class='step'>{'②③④⑤'[i]} {name}</span>" if has_msg else f"<span class='step'>{name}</span>"
        out.append(f"<div><div class='bar'>{step}<button class='copy' data-src='{src}' "
                   f"data-name='{name}_수급_{d}.png'>이미지 복사</button></div>"
                   f"<img src='{src}' alt='{name} {d} 수급 리포트'></div>")
    out.append("</div><p class='msg'>각 버튼을 누른 뒤 팀즈 대화창에 Ctrl+V로 붙여넣기</p>")
    return "".join(out)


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


def _v(name: str) -> str:
    """이미지 내용이 바뀌면 주소도 바뀌게 (브라우저가 예전 이미지를 보여주지 않도록)."""
    import hashlib
    f = IMG / name
    return hashlib.md5(f.read_bytes()).hexdigest()[:8] if f.exists() else "0"


def _label(d: str) -> str:
    dt = datetime.strptime(d, "%Y%m%d")
    return f"{dt:%Y.%m.%d} ({WEEK[dt.weekday()]})"


def build():
    IMG.mkdir(parents=True, exist_ok=True)
    cutoff = (datetime.now(KST) - timedelta(days=KEEP_DAYS)).strftime("%Y%m%d")
    by_date = defaultdict(dict)
    for p in IMG.glob("*.png"):
        m = re.match(r"(\d{8})_(\d{6}|board|table)(_chart|_short|_board)?\.png$", p.name)
        if not m:
            continue
        if m.group(1) < cutoff:
            p.unlink()
            continue
        if not m.group(3) and m.group(2) != "board":
            by_date[m.group(1)][m.group(2)] = p.name
    dates = sorted(by_date, reverse=True)
    for f in MSG.glob("*.txt"):
        if f.stem < cutoff:
            f.unlink()
    names = {s["code"]: s["name"] for s in STOCKS}

    body = []
    if dates:
        d0 = dates[0]
        body.append(f"<h1>OCI Group 수급 리포트</h1><p class='sub'>{_label(d0)} 장마감 · 투자자별 순매수</p>")
        boards = _boards(d0, "img/")
        if boards:
            body.append(boards)
            body.append(f"<p class='sub'><a href='r/{d0}.html'>종목별로 크게 보기</a></p>")
        else:
            for s in STOCKS:
                if s["code"] in by_date[d0]:
                    body.append(f"<a href='r/{d0}.html#s{s['code']}'><img src='img/{by_date[d0][s['code']]}?v={_v(by_date[d0][s['code']])}' alt='{s['name']} {d0} 투자자별 순매수'></a>")
        if len(dates) > 1:
            body.append("<h2>지난 리포트</h2><ul>")
            for d in dates[1:]:
                links = " · ".join(f"<a href='r/{d}.html#s{c}'>{names.get(c, c)}</a>"
                                   for c in [s["code"] for s in STOCKS] if c in by_date[d])
                body.append(f"<li><span>{_label(d)}</span><span>{links}</span></li>")
            body.append("</ul>")
    else:
        body.append("<h1>OCI Group 수급 리포트</h1><p class='sub'>아직 생성된 리포트가 없습니다.</p>")

    # 날짜별 보기 화면 (한 장 이미지 + 종목별 크게 보기) — 핀치 확대 + 탭하면 2배 확대
    rdir = DOCS / "r"
    rdir.mkdir(exist_ok=True)
    for old in rdir.glob("*.html"):
        if old.stem not in by_date:
            old.unlink()
    for d in dates:
        board = _boards(d, "../img/")
        imgs = board + "".join(
            f"<section id='s{c}'><h2>{names.get(c, c)}</h2>"
            f"<div class='zoom'><img src='../img/{by_date[d][c]}?v={_v(by_date[d][c])}' alt='{names.get(c, c)} {d} 투자자별 순매수'></div>"
            + (f"<div class='zoom'><img src='../img/{d}_{c}_chart.png?v={_v(f'{d}_{c}_chart.png')}' alt='{names.get(c, c)} 20거래일 누적 순매수 차트'></div>"
               if (IMG / f"{d}_{c}_chart.png").exists() else "")
            + (f"<div class='zoom'><img src='../img/{d}_{c}_short.png?v={_v(f'{d}_{c}_short.png')}' alt='{names.get(c, c)} 공매도 추이'></div>"
               if (IMG / f"{d}_{c}_short.png").exists() else "")
            + "</section>"
            for c in [s["code"] for s in STOCKS] if c in by_date[d])
        (rdir / f"{d}.html").write_text(
            "<!doctype html><html lang='ko'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=6,user-scalable=yes'>"
            f"<meta name='robots' content='noindex'><title>OCI Group 수급 {_label(d)}</title>"
            f"<style>{STYLE}{VIEWER_STYLE}</style></head><body><main>"
            f"<h1>OCI Group 수급 리포트</h1><p class='sub'>{_label(d)} 장마감</p>"
            f"{imgs}<p class='sub'><a href='../'>지난 리포트 보기</a></p></main>{VIEWER_JS}{COPY_JS}</body></html>",
            encoding="utf-8")

    (DOCS / "index.html").write_text(
        "<!doctype html><html lang='ko'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=6,user-scalable=yes'>"
        "<meta name='robots' content='noindex'><title>OCI Group 수급 리포트</title>"
        f"<style>{STYLE}</style></head><body><main class='wide'>{''.join(body)}</main>{COPY_JS}</body></html>",
        encoding="utf-8")
