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
.ment{overflow-x:auto;background:#fff!important;color:#191919!important;font-size:14px;line-height:1.6;padding:12px 14px;
border:1px solid var(--rule);border-radius:12px;background:var(--panel);color:var(--ink);resize:vertical;margin:0 0 22px}
"""

COPY_JS = """<script>
document.querySelectorAll('.copy-text').forEach(function(b){
  var label=b.textContent, ta=document.getElementById(b.dataset.target);
  function done(t){b.textContent=t;b.classList.add('ok');setTimeout(function(){b.textContent=label;b.classList.remove('ok');},2500);}
  b.addEventListener('click',function(){
    var r=document.createRange();r.selectNodeContents(ta);var sel=window.getSelection();
    sel.removeAllRanges();sel.addRange(r);document.execCommand('copy');sel.removeAllRanges();
    done('복사됨 · 팀즈에서 Ctrl+V');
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
    f = MSG / f"{d}.html"
    if not f.exists():
        return ""
    return (f"<div class='bar'><span class='step'>① 멘트</span><button class='copy copy-text' data-target='m{d}'>멘트 복사</button>"
            "<span class='msg'>표까지 그대로 붙습니다 · 고쳐서 복사해도 됩니다</span></div>"
            f"<div class='ment' id='m{d}' contenteditable='true' spellcheck='false'>{f.read_text(encoding='utf-8')}</div>")


def _boards(d: str, base: str) -> str:
    """① 멘트 + 종목별 한 장 이미지(②, ③ …)와 복사 버튼. base: 페이지에서 img 폴더까지 경로."""
    imgs = [(st["name"], f"{d}_{st['code']}_board.png") for st in STOCKS
            if (IMG / f"{d}_{st['code']}_board.png").exists()]
    if not imgs and (IMG / f"{d}_board.png").exists():
        imgs = [("상세 이미지", f"{d}_board.png")]
    if not imgs:
        return ""
    has_msg = (MSG / f"{d}.html").exists()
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


# 평일 15:40 이후인데 화면이 오늘 것이 아니면(아직 안 나왔거나 브라우저가 10분 캐시를 보여줄 때)
# 안내를 띄우고 20초마다 캐시 없이 확인해, 오늘 리포트가 올라오면 저절로 새로 고친다.
FRESH_JS = """<script>(function(){
var m=document.querySelector('main[data-d]');if(!m)return;var shown=m.getAttribute('data-d');
function today(){var k=new Date(Date.now()+9*3600e3);return{d:k.toISOString().slice(0,10).replace(/-/g,''),
dow:k.getUTCDay(),hm:k.getUTCHours()*100+k.getUTCMinutes()};}
var t=today();if(t.dow<1||t.dow>5||t.hm<1540||t.hm>=2100||shown===t.d)return;
var w=document.getElementById('wait');w.style.display='block';
w.textContent='오늘('+t.d.slice(4,6)*1+'/'+t.d.slice(6)*1+') 리포트 준비 중입니다. 보통 15:46쯤 올라오며, 올라오면 이 화면이 저절로 바뀝니다. (휴장일엔 없음)';
function chk(){fetch('./?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.text();}).then(function(h){
if(h.indexOf("data-d='"+today().d+"'")>=0){location.replace('./?t='+Date.now());}else{setTimeout(chk,20000);}
}).catch(function(){setTimeout(chk,20000);});}
chk();})();</script>"""


def _label(d: str) -> str:
    dt = datetime.strptime(d, "%Y%m%d")
    return f"{dt:%Y.%m.%d} ({WEEK[dt.weekday()]})"


def build():
    IMG.mkdir(parents=True, exist_ok=True)
    cutoff = (datetime.now(KST) - timedelta(days=KEEP_DAYS)).strftime("%Y%m%d")
    by_date = defaultdict(dict)
    for p in IMG.glob("*.png"):
        m = re.match(r"(\d{8})_(\d{6}|board|table)(_chart|_short|_board|_block)?\.png$", p.name)
        if not m:
            continue
        if m.group(1) < cutoff:
            p.unlink()
            continue
        if not m.group(3) and m.group(2) != "board":
            by_date[m.group(1)][m.group(2)] = p.name
    dates = sorted(by_date, reverse=True)
    for f in list(MSG.glob("*.txt")) + list(MSG.glob("*.html")):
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
        f"<style>{STYLE}</style></head><body><main class='wide' data-d='{dates[0] if dates else ''}'>"
        f"<p id='wait' class='msg' style='display:none;font-size:15px;padding:10px 14px;background:#fff6db;color:#5a4500;border-radius:10px;margin:0 0 14px'></p>"
        f"{''.join(body)}</main>{COPY_JS}{FRESH_JS}</body></html>",
        encoding="utf-8")
