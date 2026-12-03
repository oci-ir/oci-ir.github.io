"""모바일용 수급 이미지 렌더링 (큰 글씨).

- render_card : 종목별 3:4 표 이미지 (헤더 + 한 줄 요약 + 투자자별 표)
- render_chart: 보기 화면용 20거래일 누적 순매수 차트
"""
import glob
import textwrap
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from config import IMG_H, IMG_W, INVESTORS, MAIN_GROUPS, WINDOW  # noqa: E402

# 굵은 글씨가 확실히 나오도록 폰트 파일을 직접 지정 (리눅스: 나눔고딕, 윈도우: 맑은 고딕)
_CANDIDATES = [
    ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"),
    ("C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"),
]
_REG = _BOLD = None
for reg, bold in _CANDIDATES:
    if glob.glob(reg):
        _REG, _BOLD = FontProperties(fname=reg), FontProperties(fname=bold if glob.glob(bold) else reg)
        break
if _REG is None:
    _REG = _BOLD = FontProperties()
plt.rcParams["axes.unicode_minus"] = False

INK = "#191919"
INK2 = "#3f3f3f"
INK3 = "#666666"
RULE = "#e3e6ea"
RULE2 = "#c9ced4"
PANEL = "#f2f4f7"
UP = "#d9363e"     # 국내 관례: 상승/순매수 빨강
DOWN = "#2f6fdb"   # 하락/순매도 파랑
SERIES = {"개인": "#257de0", "외국인": "#f47230", "기관계": "#00b894"}
WEEK = "월화수목금토일"
DPI = 200          # 2배 해상도로 저장 → 확대해도 선명


def _sgn_color(v):
    return UP if v > 0 else DOWN if v < 0 else INK2


def _fmt_int(v):
    return f"{v:+,.0f}" if v else "0"


def _fmt_eok(v):
    return f"{v:+,.1f}" if abs(v) >= 0.05 else "0.0"


def _wrap(text, width):
    """' · ' 구분 단위로 줄바꿈(단위가 너무 길면 글자 단위로)."""
    lines, cur = [], ""
    for part in text.split(" · "):
        cand = f"{cur} · {part}" if cur else part
        if len(cand) <= width:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = part
    if cur:
        lines.append(cur)
    out = []
    for ln in lines:
        out.extend(textwrap.wrap(ln, width) or [ln])
    return out


def _canvas(w, h):
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=100)
    fig.patch.set_facecolor("white")

    def T(x, y, s, size=30, color=INK, bold=False, ha="left", va="center"):
        # size ≈ 글자 높이(px, 1배 기준)
        fig.text(x / w, 1 - y / h, s, fontsize=size * 0.72, color=color,
                 fontproperties=_BOLD, ha=ha, va=va)

    def hline(y, x0=50, x1=w - 50, color=RULE, lw=1.4):
        fig.add_artist(plt.Line2D([x0 / w, x1 / w], [1 - y / h] * 2, color=color, lw=lw,
                                  transform=fig.transFigure))

    return fig, T, hline


def _header(T, stock, t, w):
    d = datetime.strptime(t["date"], "%Y%m%d")
    T(50, 70, stock["name"], 58, bold=True)
    T(50, 140, f"{d:%Y.%m.%d} ({WEEK[d.weekday()]}) 장마감", 32, INK2)
    T(w - 50, 70, f"{t['close']:,.0f}원", 58, bold=True, ha="right")
    arrow = "▲" if t["chg"] > 0 else "▼" if t["chg"] < 0 else "-"
    T(w - 50, 140, f"{arrow} {abs(t['chg']):,.0f} ({t['chg_rate']:+.2f}%)", 34,
      _sgn_color(t["chg"]), bold=True, ha="right")


def render_card(stock: dict, df, summary: str, out_path):
    """df: 해당 종목 날짜 오름차순 이력(마지막 행이 기준일)."""
    t = df.iloc[-1]
    win = df.tail(WINDOW)
    W, H = IMG_W, IMG_H
    fig, T, hline = _canvas(W, H)
    _header(T, stock, t, W)

    # ── 표: 투자자 | 당일(주) | 금액(억) | N일 누적(주)
    # ── 한 줄 요약 (큰 글씨, 최대 2줄)
    lines = _wrap(summary, 24)[:2]
    top = 185
    box_h = 40 + 52 * len(lines)
    fig.add_artist(FancyBboxPatch(
        (50 / W, 1 - (top + box_h) / H), (W - 100) / W, box_h / H,
        boxstyle="round,pad=0,rounding_size=0.012", transform=fig.transFigure,
        facecolor=PANEL, edgecolor="none"))
    for i, ln in enumerate(lines):
        T(80, top + 46 + 52 * i, ln, 37, INK, bold=True)

    y0 = top + box_h + 48
    cols = [(590, "당일(주)"), (790, "금액(억)"), (W - 50, f"{len(win)}일 누적")]
    T(50, y0, "투자자", 27, INK3)
    for x, hd in cols:
        T(x, y0, hd, 27, INK3, ha="right")
    hline(y0 + 28, color=RULE2, lw=2)

    rows = len(INVESTORS)
    rh = min(78, (H - 70 - (y0 + 30)) / rows)
    y = y0 + 30 + rh / 2
    for name, _, sub in INVESTORS:
        q = t[f"{name}_qty"]
        a = t[f"{name}_amt"]
        c20 = win[f"{name}_qty"].sum()
        main = name in MAIN_GROUPS
        size = 41 if main else 36
        if sub:
            T(78, y, "· " + name, size, INK2)
        else:
            T(50, y, name, size, INK, bold=main)
        T(590, y, _fmt_int(q), size, _sgn_color(q), bold=main, ha="right")
        T(790, y, _fmt_eok(a), size - 3, _sgn_color(a if abs(a) >= 0.05 else 0), ha="right")
        T(W - 50, y, _fmt_int(c20), size - 5, _sgn_color(c20), ha="right")
        hline(y + rh / 2, color=RULE2 if name in ("기관계", "사모펀드") else RULE)
        y += rh

    T(50, H - 30, "자료: 한국거래소(KRX) · 순매수 수량 기준", 24, INK3)
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)


def render_chart(stock: dict, df, out_path):
    win = df.tail(WINDOW)
    W, H = 1080, 1080
    fig, T, _ = _canvas(W, H)
    T(50, 60, f"{stock['name']} · 최근 {len(win)}거래일 누적 순매수", 40, bold=True)
    T(50, 118, "단위: 만주", 28, INK2)
    T(50, H - 72, f"주석: 기준일 포함 최근 {len(win)}거래일 일별 순매수 수량(매수-매도)의 누적 합계", 23, INK3)
    T(50, H - 36, "자료: 한국거래소(KRX)", 23, INK3)

    top, bottom = 170, H - 170
    ax = fig.add_axes([130 / W, 1 - bottom / H, 650 / W, (bottom - top) / H])
    xs = list(range(len(win)))
    ends = []
    for n in MAIN_GROUPS:
        cum = win[f"{n}_qty"].cumsum() / 1e4
        ax.plot(xs, cum, color=SERIES[n], lw=4.5, solid_capstyle="round")
        ax.plot(xs[-1], cum.iloc[-1], "o", ms=14, color=SERIES[n], mec="white", mew=3)
        ends.append([cum.iloc[-1], n])
    ax.axhline(0, color="#a9afb7", lw=2, zorder=0)
    ax.grid(axis="y", color=RULE, lw=1.4)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors=INK2, length=0, pad=10)
    for lab in ax.get_xticklabels() + ax.get_yticklabels():
        lab.set_fontproperties(_BOLD)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    step = max(1, len(xs) // 3)
    ticks = sorted(set(xs[::step]) | {xs[-1]})
    if len(ticks) > 1 and ticks[-1] - ticks[-2] < step / 2:
        ticks.pop(-2)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{win['date'].iloc[i][4:6]}/{win['date'].iloc[i][6:]}" for i in ticks])
    for lab in ax.get_xticklabels() + ax.get_yticklabels():
        lab.set_fontproperties(_BOLD)
        lab.set_fontsize(22)
    ax.set_xlim(-0.4, max(xs[-1], 1) + 0.4)
    ax.margins(y=0.15)

    lo, hi = ax.get_ylim()
    gap = (hi - lo) * 62 / (bottom - top)  # 라벨 최소 간격 62px
    ends.sort()
    for i in range(1, len(ends)):
        if ends[i][0] - ends[i - 1][0] < gap:
            ends[i][0] = ends[i - 1][0] + gap
    for v, n in ends:
        real = win[f"{n}_qty"].sum() / 1e4
        ax.annotate("●", xy=(1.0, v), xycoords=("axes fraction", "data"), xytext=(14, 0),
                    textcoords="offset points", va="center", fontsize=20, color=SERIES[n],
                    annotation_clip=False, fontproperties=_BOLD)
        ax.annotate(n, xy=(1.0, v), xycoords=("axes fraction", "data"), xytext=(38, 9),
                    textcoords="offset points", va="center", fontsize=22, color=INK,
                    annotation_clip=False, fontproperties=_BOLD)
        ax.annotate(f"{real:+,.1f}", xy=(1.0, v), xycoords=("axes fraction", "data"),
                    xytext=(38, -13), textcoords="offset points", va="center", fontsize=21,
                    color=_sgn_color(real), annotation_clip=False, fontproperties=_BOLD)

    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)


def render(stock: dict, df, summary: str, out_path):
    """카드(out_path)와 차트(out_path의 _chart.png)를 함께 생성."""
    from pathlib import Path
    out_path = Path(out_path)
    render_card(stock, df, summary, out_path)
    render_chart(stock, df, out_path.with_name(out_path.stem + "_chart.png"))


# ── 공매도 추이 차트 (위: 공매도잔고 비율 선, 아래: 공매도 거래 비중 막대)
BAL_C, SHORT_C, SHORT_LAST = "#e0682b", "#8a94a3", "#3f4a5a"


def _md(d):
    return f"{int(d[4:6])}/{int(d[6:])}"


def render_short(stock: dict, rows: list, out_path):
    """rows: shortsell.fetch() 결과."""
    W, H = 1080, 1060
    fig, T, _ = _canvas(W, H)
    T(50, 60, f"{stock['name']} · 공매도 추이", 40, bold=True)
    T(50, 118, "단위: %", 28, INK2)
    xs = list(range(len(rows)))
    a1 = fig.add_axes([130 / W, 1 - 580 / H, 650 / W, 370 / H])
    a2 = fig.add_axes([130 / W, 1 - 875 / H, 650 / W, 215 / H], sharex=a1)

    ends = []
    series_max = 0
    for key, color, label in (("bal", BAL_C, "공매도잔고"),):
        pts = [(i, r[key]) for i, r in enumerate(rows) if r[key] is not None]
        if not pts:
            continue
        series_max = max(series_max, max(q[1] for q in pts))
        a1.plot([q[0] for q in pts], [q[1] for q in pts], color=color, lw=4.5, solid_capstyle="round")
        a1.plot(*pts[-1], "o", ms=13, color=color, mec="white", mew=3)
        ends.append([pts[-1][1], pts[-1][1], label, color])
    top = (series_max or 1) * 1.25   # 기간 중 최고값 기준 → 선이 위로 넘치지 않음
    a1.set_ylim(0, top)
    ends.sort()
    for i in range(1, len(ends)):  # 라벨 겹침 방지
        if ends[i][1] - ends[i - 1][1] < top * 0.17:
            ends[i][1] = ends[i - 1][1] + top * 0.17
    for v, y, label, color in ends:
        a1.annotate(label, xy=(1.0, y), xycoords=("axes fraction", "data"), xytext=(20, 10),
                    textcoords="offset points", va="center", fontsize=21, color=INK,
                    annotation_clip=False, fontproperties=_BOLD)
        a1.annotate(f"{v:.2f}%", xy=(1.0, y), xycoords=("axes fraction", "data"), xytext=(20, -13),
                    textcoords="offset points", va="center", fontsize=21, color=color,
                    annotation_clip=False, fontproperties=_BOLD)
    a1.text(0, 1.05, "공매도잔고 비율 (상장주식수 대비)", transform=a1.transAxes, fontsize=19, color=INK2,
            fontproperties=_BOLD)

    sv = [r["short"] for r in rows]
    have = [i for i, v in enumerate(sv) if v is not None]
    if have:
        last = have[-1]
        a2.bar(have, [sv[i] for i in have], width=0.62,
               color=[SHORT_LAST if i == last else SHORT_C for i in have])
        vals = [sv[i] for i in have]
        avg = sum(vals) / len(vals)
        a2.set_ylim(0, max(vals) * 1.35 or 1)
        a2.axhline(avg, color=SHORT_LAST, lw=2, ls=(0, (4, 3)))
        for dy, txt, c in ((34, f"{_md(rows[last]['date'])} {sv[last]:.1f}%", INK),
                           (-26, f"{len(vals)}일 평균 {avg:.1f}%", INK2)):
            a2.annotate(txt, xy=(1.0, 0.5), xycoords="axes fraction", xytext=(20, dy),
                        textcoords="offset points", va="center", fontsize=20, color=c,
                        annotation_clip=False, fontproperties=_BOLD)
    a2.text(0, 1.07, "공매도 거래 비중 (당일 거래량 대비)", transform=a2.transAxes, fontsize=19, color=INK2,
            fontproperties=_BOLD)

    for ax in (a1, a2):
        ax.grid(axis="y", color=RULE, lw=1.4)
        ax.set_axisbelow(True)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(colors=INK2, length=0, pad=10)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
        ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
    plt.setp(a1.get_xticklabels(), visible=False)
    step = max(1, len(xs) // 3)
    ticks = sorted(set(xs[::step]) | {xs[-1]})
    if len(ticks) > 1 and ticks[-1] - ticks[-2] < step / 2:
        ticks.pop(-2)
    a2.set_xticks(ticks)
    a2.set_xticklabels([f"{rows[i]['date'][4:6]}/{rows[i]['date'][6:]}" for i in ticks])
    for ax in (a1, a2):
        for lab in ax.get_xticklabels() + ax.get_yticklabels():
            lab.set_fontproperties(_BOLD)
            lab.set_fontsize(21)
    a1.set_xlim(-0.6, xs[-1] + 0.6)

    T(50, H - 106, "주석:", 22, INK3)
    T(122, H - 106, "공매도잔고 비율 = 공매도잔고 주식수 ÷ 상장주식수 (T+2 공시)", 22, INK3)
    T(122, H - 72, "공매도 비중 = 공매도 거래량 ÷ 전체 거래량 (시간외 포함)", 22, INK3)
    T(50, H - 38, "자료: 한국거래소(KRX)", 22, INK3)
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)


# ── 팀즈 공유용 한 장 이미지: 제목 + [종목별 카드 위, 차트 아래]를 나란히
BOARD_SCALE = 0.5   # 원본(2배 해상도)을 절반으로 → 가로 약 2200px
BOARD_BG = (238, 241, 245)


def _squeeze(im, keep=40):
    """카드 아래쪽의 빈 여백(표 끝 ~ 자료 문구 사이)을 keep px로 줄인다."""
    import numpy as np
    from PIL import Image
    a = np.asarray(im.convert("L"))
    blank = (a > 250).all(axis=1)
    best, start = (0, 0), None
    for y in range(a.shape[0] // 2, a.shape[0]):
        if blank[y] and start is None:
            start = y
        elif not blank[y] and start is not None:
            if y - start > best[1] - best[0]:
                best = (start, y)
            start = None
    s, e = best
    if e - s <= keep:
        return im
    cut = s + keep // 2, e - keep // 2
    out = Image.new("RGB", (im.width, im.height - (cut[1] - cut[0])), "white")
    out.paste(im.crop((0, 0, im.width, cut[0])), (0, 0))
    out.paste(im.crop((0, cut[1], im.width, im.height)), (0, cut[0]))
    return out


def render_board(date: str, stocks: list, img_dir, out_path):
    """img_dir의 {date}_{code}.png / _chart.png 를 이어 붙여 한 장으로 저장."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont
    img_dir = Path(img_dir)

    def load(name, squeeze=False):
        im = Image.open(img_dir / name).convert("RGB")
        if squeeze:
            im = _squeeze(im, keep=80)
        return im.resize((round(im.width * BOARD_SCALE), round(im.height * BOARD_SCALE)), Image.LANCZOS)

    cols = []
    for s in stocks:
        col = [load(f"{date}_{s['code']}.png", squeeze=True)]
        if (img_dir / f"{date}_{s['code']}_chart.png").exists():
            col.append(load(f"{date}_{s['code']}_chart.png"))
        if (img_dir / f"{date}_{s['code']}_short.png").exists():
            col.append(load(f"{date}_{s['code']}_short.png"))
        cols.append(col)

    pad, head = 24, 120
    cw = max(im.width for c in cols for im in c)
    colh = max(sum(im.height for im in c) + pad * (len(c) - 1) for c in cols)
    W, H = pad * (len(cols) + 1) + cw * len(cols), head + colh + pad
    board = Image.new("RGB", (W, H), BOARD_BG)
    dr = ImageDraw.Draw(board)
    reg, bold = next(((r, b) for r, b in _CANDIDATES if glob.glob(r)), (None, None))
    fb = ImageFont.truetype(bold if bold and glob.glob(bold) else reg, 46) if reg else ImageFont.load_default()
    fr = ImageFont.truetype(reg, 30) if reg else ImageFont.load_default()
    d = datetime.strptime(date, "%Y%m%d")
    title = "OCI Group 수급 리포트"
    dr.text((pad + 6, 34), title, font=fb, fill=INK)
    tx = pad + 6 + dr.textlength(title, font=fb) + 32
    dr.text((tx, 46), f"{d:%Y.%m.%d} ({WEEK[d.weekday()]}) 장마감 · 투자자별 순매수", font=fr, fill="#555555")
    for i, col in enumerate(cols):
        x, y = pad + i * (cw + pad), head
        for im in col:
            board.paste(im, (x, y))
            y += im.height + pad
    board.save(out_path, optimize=True)


def render_board_rows(date: str, stocks: list, img_dir, out_path):
    """한 장: 종목마다 한 덩어리 — 맨 위 종목명·가격(가로 전체), 아래 왼쪽 세부 수급 표 | 오른쪽 누적 차트."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont
    img_dir = Path(img_dir)
    S = BOARD_SCALE
    HEAD_Y = 350          # 카드(2배 해상도)에서 종목명·가격 영역 높이
    gap, pad, head = 0, 24, 120

    def sc(im):
        return im.resize((round(im.width * S), round(im.height * S)), Image.LANCZOS)

    blocks = []
    for s in stocks:
        card = Image.open(img_dir / f"{date}_{s['code']}.png").convert("RGB")
        hl = sc(card.crop((0, 0, card.width // 2, HEAD_Y)))
        hr = sc(card.crop((card.width // 2, 0, card.width, HEAD_Y)))
        body = sc(_squeeze(card.crop((0, HEAD_Y, card.width, card.height)), keep=80))
        f = img_dir / f"{date}_{s['code']}_chart.png"
        chart = sc(Image.open(f).convert("RGB")) if f.exists() else None
        bw = body.width + (gap + chart.width if chart else 0)
        hh = hl.height
        bh = hh + max(body.height, chart.height if chart else 0)
        blk = Image.new("RGB", (bw, bh), "white")
        blk.paste(hl, (0, 0))
        blk.paste(hr, (bw - hr.width, 0))
        ImageDraw.Draw(blk).line([(25, hh - 2), (bw - 25, hh - 2)], fill=RULE2, width=2)
        blk.paste(body, (0, hh))
        if chart:
            blk.paste(chart, (body.width + gap, hh))
        blocks.append(blk)

    W = max(b.width for b in blocks) + pad * 2
    H = head + sum(b.height + pad for b in blocks)
    board = Image.new("RGB", (W, H), BOARD_BG)
    y = head
    for blk in blocks:
        board.paste(blk, (pad, y))
        y += blk.height + pad
    dr = ImageDraw.Draw(board)
    reg, bold = next(((r, b) for r, b in _CANDIDATES if glob.glob(r)), (None, None))
    fb = ImageFont.truetype(bold if bold and glob.glob(bold) else reg, 46) if reg else ImageFont.load_default()
    fr = ImageFont.truetype(reg, 30) if reg else ImageFont.load_default()
    d = datetime.strptime(date, "%Y%m%d")
    title = "OCI Group 수급 리포트"
    dr.text((pad + 6, 34), title, font=fb, fill=INK)
    tx = pad + 6 + dr.textlength(title, font=fb) + 32
    dr.text((tx, 46), f"{d:%Y.%m.%d} ({WEEK[d.weekday()]}) 장마감 · 투자자별 순매수", font=fr, fill="#555555")
    board.save(out_path, optimize=True)


# ── 팀즈 PC용 가로 요약표 (누르지 않아도 대화창 폭에 맞춰 보이는 비율)
TABLE_COLS = ["개인", "외국인", "기관계", "금융투자", "투자신탁", "보험", "은행", "기타금융", "연기금등", "사모펀드", "기타법인"]


def render_table(date: str, items: list, out_path):
    """items: [{name, df}] — 종목별 한 줄: 종가·거래량·전일비·투자자별 순매수(주)."""
    from matplotlib.patches import Rectangle
    W = 1890
    head, row_h, top = 64, 74, 78
    H = top + head + row_h * len(items) + 50
    fig, T, hline = _canvas(W, H)
    d = datetime.strptime(date, "%Y%m%d")
    T(30, 38, "OCI Group 수급 요약", 32, bold=True)
    T(360, 40, f"{d:%Y.%m.%d} ({WEEK[d.weekday()]}) 장마감 · 순매수 수량(주)", 24, INK2)
    cols = [("", 185), ("종가", 120), ("거래량", 130), ("전일비", 105)] + [(c, 114) for c in TABLE_COLS]
    x0 = 20
    xs = []
    for _, w in cols:
        xs.append(x0)
        x0 += w
    right = x0
    # 머리글 배경
    fig.add_artist(Rectangle((20 / W, 1 - (top + head) / H), (right - 20) / W, head / H,
                             transform=fig.transFigure, facecolor=PANEL, edgecolor="none"))
    for (name, w), x in zip(cols, xs):
        T(x + w / 2, top + head / 2, name, 24, INK if name in MAIN_GROUPS else INK2,
          bold=name in MAIN_GROUPS or name in ("종가", "거래량", "전일비"), ha="center")
    hline(top, 20, right, RULE2, 2)
    hline(top + head, 20, right, RULE2, 2)
    for i, it in enumerate(items):
        t = it["df"].iloc[-1]
        y = top + head + row_h * i + row_h / 2
        vals = [(it["name"], INK, True), (f"{t['close']:,.0f}", INK, False), (f"{t['volume']:,.0f}", INK, False),
                (f"{t['chg_rate']:+.2f}%", _sgn_color(t["chg_rate"]), False)]
        for c in TABLE_COLS:
            q = t[f"{c}_qty"]
            vals.append((_fmt_int(q), _sgn_color(q), c in MAIN_GROUPS))
        for k, ((txt, color, bold), (name, w), x) in enumerate(zip(vals, cols, xs)):
            if k == 0:
                T(x + 14, y, txt, 28, color, bold=True)
            else:
                T(x + w - 14, y, txt, 27 if bold else 25, color, bold=bold, ha="right")
        hline(top + head + row_h * (i + 1), 20, right, RULE2 if i == len(items) - 1 else RULE, 2 if i == len(items) - 1 else 1.4)
    # 세로 구분선: 전일비 | 투자자, 기관계 | 세부
    for k in (4, 7):
        fig.add_artist(plt.Line2D([xs[k] / W] * 2, [1 - top / H, 1 - (top + head + row_h * len(items)) / H],
                                  color=RULE2, lw=2, transform=fig.transFigure))
    T(30, H - 22, "자료: 한국거래소(KRX) · 거래량은 정규장 기준", 20, INK3)
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)


# ── 종목 블록 (상세 이미지용): 위 [종목·가격 | 요약], 아래 [투자자 동향 표 | 20일 누적 순매수 차트]
BLOCK_W, BLOCK_H = 1800, 1010


def render_block(stock: dict, df, summary: str, out_path):
    t = df.iloc[-1]
    win = df.tail(WINDOW)
    W, H = BLOCK_W, BLOCK_H
    fig, T, hline = _canvas(W, H)
    d = datetime.strptime(t["date"], "%Y%m%d")

    # 머리: 종목명·날짜 | 가격·등락 | 요약 박스
    T(40, 58, stock["name"], 54, bold=True)
    T(40, 118, f"{d:%Y.%m.%d} ({WEEK[d.weekday()]}) 장마감", 28, INK2)
    T(740, 58, f"{t['close']:,.0f}원", 54, bold=True, ha="right")
    arrow = "▲" if t["chg"] > 0 else "▼" if t["chg"] < 0 else "-"
    T(740, 118, f"{arrow} {abs(t['chg']):,.0f} ({t['chg_rate']:+.2f}%)", 30, _sgn_color(t["chg"]), bold=True, ha="right")
    lines = _wrap(summary, 30)[:2]
    fig.add_artist(FancyBboxPatch((800 / W, 1 - 142 / H), (W - 840) / W, 116 / H,
                                  boxstyle="round,pad=0,rounding_size=0.008", transform=fig.transFigure,
                                  facecolor=PANEL, edgecolor="none"))
    for i, ln in enumerate(lines):
        T(830, 84 - (len(lines) - 1) * 22 + 44 * i, ln, 33, INK, bold=True)
    hline(168, 40, W - 40, RULE2, 2)

    # 소제목
    T(40, 222, "투자자 동향", 38, bold=True)
    T(880, 222, f"{len(win)}거래일 누적 순매수 동향", 38, bold=True)
    T(880 + 470, 224, "(단위: 만주)", 26, INK2)

    # 왼쪽 표
    x1, cols = 790, [(390, "당일(주)"), (560, "금액(십억)"), (790, f"{len(win)}일 누적")]
    y0 = 280
    T(40, y0, "투자자", 25, INK3)
    for x, hd in cols:
        T(x, y0, hd, 25, INK3, ha="right")
    hline(y0 + 24, 40, x1, RULE2, 2)
    rh = (H - 40 - (y0 + 26)) / len(INVESTORS)
    y = y0 + 26 + rh / 2
    for name, _, sub in INVESTORS:
        q, a, c20 = t[f"{name}_qty"], t[f"{name}_amt"], win[f"{name}_qty"].sum()
        main = name in MAIN_GROUPS
        size = 36 if main else 32
        if sub:
            T(64, y, "· " + name, size, INK2)
        else:
            T(40, y, name, size, INK, bold=main)
        T(390, y, _fmt_int(q), size, _sgn_color(q), bold=main, ha="right")
        b = a / 10   # 억원 → 십억원
        T(560, y, f"{b:+,.2f}" if abs(b) >= 0.005 else "0.00", size - 3, _sgn_color(b if abs(b) >= 0.005 else 0), ha="right")
        T(790, y, _fmt_int(c20), size - 4, _sgn_color(c20), ha="right")
        hline(y + rh / 2, 40, x1, RULE2 if name in ("기관계", "사모펀드") else RULE)
        y += rh

    # 오른쪽 차트
    top, bottom = 300, H - 90
    ax = fig.add_axes([960 / W, 1 - bottom / H, 620 / W, (bottom - top) / H])
    xs = list(range(len(win)))
    ends = []
    for n in MAIN_GROUPS:
        cum = win[f"{n}_qty"].cumsum() / 1e4
        ax.plot(xs, cum, color=SERIES[n], lw=4.5, solid_capstyle="round")
        ax.plot(xs[-1], cum.iloc[-1], "o", ms=14, color=SERIES[n], mec="white", mew=3)
        ends.append([cum.iloc[-1], n])
    ax.axhline(0, color="#a9afb7", lw=2, zorder=0)
    ax.grid(axis="y", color=RULE, lw=1.4)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(colors=INK2, length=0, pad=10)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    step = max(1, len(xs) // 3)
    ticks = sorted(set(xs[::step]) | {xs[-1]})
    if len(ticks) > 1 and ticks[-1] - ticks[-2] < step / 2:
        ticks.pop(-2)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{win['date'].iloc[i][4:6]}/{win['date'].iloc[i][6:]}" for i in ticks])
    for lab in ax.get_xticklabels() + ax.get_yticklabels():
        lab.set_fontproperties(_BOLD)
        lab.set_fontsize(22)
    ax.set_xlim(-0.4, max(xs[-1], 1) + 0.4)
    ax.margins(y=0.15)
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * 62 / (bottom - top)
    ends.sort()
    for i in range(1, len(ends)):
        if ends[i][0] - ends[i - 1][0] < gap:
            ends[i][0] = ends[i - 1][0] + gap
    for v, n in ends:
        real = win[f"{n}_qty"].sum() / 1e4
        ax.annotate("●", xy=(1.0, v), xycoords=("axes fraction", "data"), xytext=(14, 0),
                    textcoords="offset points", va="center", fontsize=20, color=SERIES[n],
                    annotation_clip=False, fontproperties=_BOLD)
        ax.annotate(n, xy=(1.0, v), xycoords=("axes fraction", "data"), xytext=(38, 9),
                    textcoords="offset points", va="center", fontsize=22, color=INK,
                    annotation_clip=False, fontproperties=_BOLD)
        ax.annotate(f"{real:+,.1f}", xy=(1.0, v), xycoords=("axes fraction", "data"), xytext=(38, -13),
                    textcoords="offset points", va="center", fontsize=21, color=_sgn_color(real),
                    annotation_clip=False, fontproperties=_BOLD)
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)


def render_board_blocks(date: str, stocks: list, img_dir, out_path):
    """제목 + 종목 블록들 + 맨 아래 주석·자료 한 번."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont
    img_dir = Path(img_dir)
    blocks = []
    for s in stocks:
        im = Image.open(img_dir / f"{date}_{s['code']}_block.png").convert("RGB")
        blocks.append(im.resize((round(im.width * BOARD_SCALE), round(im.height * BOARD_SCALE)), Image.LANCZOS))
    pad, head, foot = 24, 110, 110
    W = max(b.width for b in blocks) + pad * 2
    H = head + sum(b.height + pad for b in blocks) + foot
    board = Image.new("RGB", (W, H), BOARD_BG)
    y = head
    for b in blocks:
        board.paste(b, (pad, y))
        y += b.height + pad
    dr = ImageDraw.Draw(board)
    reg, bold = next(((r, b) for r, b in _CANDIDATES if glob.glob(r)), (None, None))
    font = lambda f, n: ImageFont.truetype(f, n) if f else ImageFont.load_default()
    fb, fr, fs = font(bold if bold and glob.glob(bold) else reg, 46), font(reg, 30), font(reg, 24)
    d = datetime.strptime(date, "%Y%m%d")
    title = "OCI Group 수급 리포트"
    dr.text((pad + 6, 32), title, font=fb, fill=INK)
    dr.text((pad + 6 + dr.textlength(title, font=fb) + 28, 44),
            f"{d:%Y.%m.%d} ({WEEK[d.weekday()]}) 장마감", font=fr, fill="#555555")
    lab = "주석: "
    lw = dr.textlength(lab, font=fs)
    dr.text((pad + 6, y + 8), lab, font=fs, fill="#666666")
    dr.text((pad + 6 + lw, y + 8), f"순매수 = 매수 - 매도 수량(주), 금액은 억원 · {WINDOW}일 누적 = 기준일 포함 최근 {WINDOW}거래일 합계",
            font=fs, fill="#666666")
    dr.text((pad + 6 + lw, y + 42), "기관계 = 금융투자·투자신탁·보험·은행·기타금융·연기금등·사모펀드 합계", font=fs, fill="#666666")
    dr.text((pad + 6, y + 76), "자료: 한국거래소(KRX)", font=fs, fill="#666666")
    board.save(out_path, optimize=True)


def render_stock_image(date: str, stock: dict, img_dir, out_path):
    """종목 한 장: 블록 + 아래 주석·자료 (팀즈에 종목별로 붙임)."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(Path(img_dir) / f"{date}_{stock['code']}_block.png").convert("RGB")
    im = im.resize((round(im.width * BOARD_SCALE), round(im.height * BOARD_SCALE)), Image.LANCZOS)
    foot = 112
    out = Image.new("RGB", (im.width, im.height + foot), "white")
    out.paste(im, (0, 0))
    dr = ImageDraw.Draw(out)
    dr.line([(20, im.height + 4), (im.width - 20, im.height + 4)], fill=RULE, width=2)
    reg = next((r for r, _ in _CANDIDATES if glob.glob(r)), None)
    fs = ImageFont.truetype(reg, 22) if reg else ImageFont.load_default()
    x, y = 20, im.height + 16
    lab = "주석: "
    lw = dr.textlength(lab, font=fs)
    c = "#666666"
    dr.text((x, y), lab, font=fs, fill=c)
    dr.text((x + lw, y), "순매수 = 매수 - 매도 수량(주)", font=fs, fill=c)
    dr.text((x + lw, y + 30), f"{WINDOW}일 누적 = 기준일 포함 최근 {WINDOW}거래일 합계", font=fs, fill=c)
    dr.text((x, y + 60), "자료: 한국거래소(KRX)", font=fs, fill=c)
    out.save(out_path, optimize=True)
