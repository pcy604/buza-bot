# -*- coding: utf-8 -*-
"""9:16 네이티브 카드 — JSON 숫자 → 1080×1920 HTML/CSS → 컷 PNG (2026-11-30).

왜 HTML 인가 (캡처·PIL 을 둘 다 버린 이유)
  ① 캡처(`social/shot.py` + `social/frame.py`): 대시보드를 **가로 1300px** 로 찍어 9:16 가운데에
     넣었다. 세로 1920 중 카드가 1160px 뿐이고 좌우가 비어, 폰에서 글자가 작았다("PPT 슬라이드").
     글자 크기를 우리가 정할 수 없다 — 사이트 CSS 가 정한다.
  ② PIL 직접 그리기(`shorts_v2.py`): 좌표를 손으로 계산한다(`Y_TOP + 150`). 종목명이 길어지거나
     숫자 자리수가 늘면 겹치는데, 겹쳤는지 **알 방법이 없다**.
  → HTML 은 flexbox 가 재배치하고, 무엇보다 **브라우저에서 넘침을 기계로 측정**할 수 있다
    (`audit()`). "글자 잘림 없음" 을 눈대중이 아니라 검사로 만든다.

프레임 (1080×1920)
  ┌─────────────────────┐  ← 위 150px 비움(플랫폼 UI)
  │ STOCK STUDIAN  날짜  ●●●○○ │
  │ 컷 제목                     │
  │ ▌+4.9%                     │  큰 숫자 하나
  │   코스피 5,155              │
  │ ┌─ 미니 차트 ─┐             │  스파크라인 · 막대 · 게이지
  │ └────────────┘             │
  │ 보조 한 줄                  │
  │ ▏자막 (최대 3줄)            │  ← 아래 420px 비움(자막·CTA UI)
  └─────────────────────┘     오른쪽 144px 비움(좋아요·댓글 버튼)

등장 모션
  CSS @keyframes 로 0.6초. 영상에 넣을 때는 **브라우저 녹화가 아니라** Web Animations API 로
  `currentTime` 을 0→600ms 로 옮기며 프레임을 찍는다(`shoot()`). 녹화는 프레임을 흘리고
  (`social/render.py` 옛 판의 한계였다) 같은 입력에 같은 결과가 안 나온다.

색·글꼴 — **사이트와 같은 토큰을 쓴다** (2026-11-30 차니: "대시보드 모바일 버전처럼 통일")
  stock_screener/dashboard.py `:root` 와 같은 값이다. 쇼츠를 보고 사이트에 온 사람이 **같은 화면**을
  본다 — 그게 이 개편의 유입 설계다. 숫자 색도 사이트와 같은 쪽으로 뒤집었다:
  **상승 초록(--pos #16704A) · 하락 빨강(--neg #A32C2C)**. 한국 관례(상승 빨강)를 쓰던 v2 와 반대다.
  사이트와 쇼츠가 반대 색이면 같은 숫자를 두 번 다르게 가르치는 셈이라 통일을 택했다.
  등락이 아닌 값(`big_tone='flat'`)은 칠하지 않는다.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

W, H = 1080, 1920
SAFE = dict(left=40, right=940, top=130, bottom=1504)     # 이 안에 모든 글자가 들어와야 한다
FPS = 30
ANIM_MS = 600                                             # 등장 모션 전체 길이

# 폰트 — 설치 폰트(fontconfig) 를 먼저 쓰고, 없으면 파일에서 직접 불러온다.
#   웹훅 러너(run.yml)는 apt 없이 `.fonts/` 만 들고 있다(2026-11-30 frame._FONTS 와 같은 사정).
_FONT_FILES = [
    ROOT / '.fonts' / 'NanumGothicBold.ttf',
    ROOT / '.fonts' / 'NanumGothic.ttf',
    Path('/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf'),
    Path(r'C:\Windows\Fonts\malgunbd.ttf'),
    Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'),
]


_GOOD_KR = re.compile(r'nanum|noto.*(cjk|kr)|malgun|apple ?sd|source ?han|pretendard', re.I)
_READY = {}


def _system_has_korean() -> bool:
    """크로미움이 쓸 수 있는 한글 폰트가 깔려 있나."""
    if os.name == 'nt':
        return any(Path(rf'C:\Windows\Fonts\{n}').exists() for n in ('malgunbd.ttf', 'malgun.ttf'))
    try:
        out = subprocess.run(['fc-list', ':lang=ko'], capture_output=True, text=True, timeout=10).stdout
        return any(_GOOD_KR.search(ln) for ln in out.splitlines())
    except Exception:
        return False


def ensure_font() -> bool:
    """한글 폰트가 없으면 `.fonts/` 의 파일을 **fontconfig 에 등록**한다. 쓸 수 있으면 True.

    왜 @font-face 가 아닌가 (2026-11-30 실측)
      `src:url(file://…)` 은 크로미움이 막는다(file: 문서끼리도 출처가 달라 폰트 같은 CORS 자원은
      못 읽는다 — `--allow-file-access-from-files` 로도 안 된다).
      data URI 로 심어 봐도 **NanumGothicBold 는 OTS 가 거부한다**
      ("OTS parsing error: TSI3: zero-length table" — 빈 VTT 힌팅 테이블).
      설치 경로(fontconfig)는 OTS 를 타지 않으므로 같은 파일이 그대로 그려진다. 실측으로 확인했다:
      폰트 0개면 글자 폭이 0, fc-cache 뒤에는 465.
    여기서도 실패하면 `audit()` 이 '크기 0' 으로 잡아 영상을 만들지 않는다(두부 영상이 나가는 것보다 낫다).
    """
    if 'ok' in _READY:
        return _READY['ok']
    ok = _system_has_korean()
    if not ok and os.name != 'nt':
        try:
            dst = Path.home() / '.fonts'
            dst.mkdir(parents=True, exist_ok=True)
            n = 0
            for src in _FONT_FILES:
                if src.exists() and src.suffix.lower() in ('.ttf', '.otf', '.ttc'):
                    shutil.copy(str(src), str(dst / src.name))
                    n += 1
            if n:
                subprocess.run(['fc-cache', '-f', str(dst)], capture_output=True, timeout=60)
                ok = _system_has_korean()
                print(f'[card9] 한글 폰트 {n}개를 fontconfig 에 등록했다 → 사용 가능 {ok}')
        except Exception as e:
            print(f'[card9] 한글 폰트 등록 실패: {type(e).__name__}: {e}')
    if not ok:
        print('[card9] ⚠️ 한글 폰트가 없다 — 글자가 안 그려진다. fonts-nanum 설치 또는 .fonts/ 에 TTF 를 둘 것')
    _READY['ok'] = ok
    return ok


# 사이트는 Pretendard 를 쓴다(.streamlit/config.toml). 러너에 없으면 Nanum 으로 내려간다 —
#   글자 모양은 달라져도 레이아웃·색은 같다.
FAMILY = ("'Pretendard','Pretendard Variable','NanumSquare','NanumGothic','NanumBarunGothic',"
          "'Malgun Gothic','Noto Sans KR','Apple SD Gothic Neo',sans-serif")

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
:root{
  /* stock_screener/dashboard.py :root 와 같은 값 — 사이트와 쇼츠가 같은 화면이어야 한다 */
  --bg:#FFFFFF; --card:#F7F8FA; --line:#E3E5EA;
  --ink:#16181D; --ink2:#4B5058; --ink3:#767C86;
  --up:#16704A; --dn:#A32C2C;                   /* 사이트와 같게: 상승 초록 · 하락 빨강 */
  --up-bg:#E8F3EE; --dn-bg:#FBECEC;
  --gold:#1F4E79;                               /* 사이트의 단일 강조(--accent) */
  --pad:72px;
}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--bg)}
body{font-family:%(family)s;color:var(--ink);-webkit-font-smoothing:antialiased}
/* 오른쪽 144px 은 좋아요·댓글 버튼 자리 — 글자가 들어가면 손가락에 가린다 */
.stage{position:absolute;inset:0;padding:140px 144px 420px var(--pad);display:flex;flex-direction:column;overflow:hidden}
.stage::after{ /* 오른쪽 버튼 영역 — 글자가 침범하지 않게 눈으로도 보이게 하지 않는다(투명) */
  content:'';position:absolute;top:0;right:0;width:144px;height:100%%}
.top{display:flex;align-items:center;gap:20px;height:52px;flex:0 0 auto}
.brand{font-size:28px;font-weight:900;letter-spacing:.12em;color:var(--gold)}
.date{font-size:26px;color:var(--ink3)}
.dots{margin-left:auto;display:flex;gap:10px}
.dots i{width:26px;height:8px;border-radius:4px;background:var(--line)}
.dots i.on{background:var(--gold)}
h1{font-size:76px;font-weight:900;letter-spacing:-.03em;line-height:1.14;margin-top:34px;flex:0 0 auto}
.hero{margin-top:30px;flex:0 0 auto}
/* line-height 를 1 밑으로 두면 큰 글자가 줄상자를 넘는다(2026-11-30 208>196) */
.num{font-size:200px;font-weight:900;line-height:1.08;letter-spacing:-.045em;font-variant-numeric:tabular-nums}
.num.sm{font-size:132px;letter-spacing:-.03em}
.num.up{color:var(--up)} .num.dn{color:var(--dn)} .num.flat{color:var(--ink)}
.lab{font-size:40px;color:var(--ink2);margin-top:14px;font-weight:700}
.viz{flex:1 1 auto;margin-top:36px;min-height:0;overflow:hidden;
     display:flex;flex-direction:column;justify-content:center;gap:22px}
.row{display:flex;align-items:center;gap:22px;min-height:96px}
.row .nm{width:290px;font-size:46px;font-weight:800;line-height:1.16}   /* '미국 반도체' 가 두 줄이 되어도 겹치지 않게 */
.row .track{flex:1 1 auto;height:56px;position:relative}
.row .track{background:var(--card);border-radius:10px}
.row .track i{position:absolute;top:0;bottom:0;border-radius:10px;background:var(--line)}
.row .vl{width:160px;text-align:right;font-size:44px;font-weight:800;font-variant-numeric:tabular-nums}
.row.up .track i,.row.up .vl{color:var(--up)} .row.up .track i{background:var(--up)}
.row.dn .track i,.row.dn .vl{color:var(--dn)} .row.dn .track i{background:var(--dn)}
.zero{position:absolute;top:-10px;bottom:-10px;width:3px;background:var(--line)}
.spark{width:100%%;flex:1 1 auto;min-height:240px;max-height:420px;display:block}
.vcap{font-size:34px;color:var(--ink3);margin-bottom:-6px}
.gauge{font-size:34px;color:var(--ink3);margin-top:-8px}
.stackwrap{width:100%%}
.stack{display:flex;height:104px;border-radius:14px;overflow:hidden;background:var(--card)}
.stack i{display:block;height:100%%;transform-origin:left center;animation:grow .45s cubic-bezier(.2,.9,.25,1) both}
.stacklab{display:flex;justify-content:space-between;margin-top:22px;font-size:44px;font-weight:800}
.stacklab span{color:var(--ink3)}
.mark{font-size:120px;font-weight:900;color:var(--gold);letter-spacing:.04em;line-height:1.1}
.mark small{display:block;font-size:54px;color:var(--ink);letter-spacing:0;margin-top:26px;font-weight:800}
.foot{flex:0 0 auto}
.note{font-size:34px;color:var(--ink3);margin-bottom:18px;line-height:1.35}
.sub{background:var(--card);border-left:10px solid var(--gold);border-radius:18px;padding:24px 28px}
.sub p{font-size:46px;font-weight:800;line-height:1.34;letter-spacing:-.02em;color:var(--ink)}
/* ── 등장 모션 (전체 0.6초) ───────────────────────────────────────── */
@keyframes rise{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:scale(.86)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(.02)}to{transform:none}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
h1{animation:rise .30s ease-out both}
.num{animation:pop .42s cubic-bezier(.2,.9,.25,1) .06s both}
.lab{animation:rise .28s ease-out .20s both}
.note,.sub{animation:rise .30s ease-out .18s both}
.row{animation:rise .26s ease-out both}
.row .track i{transform-origin:var(--org,left center);animation:grow .40s cubic-bezier(.2,.9,.25,1) both}
.spark path.ln{stroke-dasharray:1;animation:draw .52s ease-out .08s both}
.mark{animation:pop .40s cubic-bezier(.2,.9,.25,1) both}
html.freeze *,html.freeze *::before,html.freeze *::after{animation-play-state:paused!important}
"""


def _esc(s) -> str:
    return (str(s if s is not None else '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def _tone(big: str, tone: str) -> str:
    if tone == 'flat':
        return 'flat'
    if tone == 'down':
        return 'dn'
    if tone == 'up':
        return 'up'      # 부호가 없는 값(비율 81%)도 뜻이 있으면 칠한다
    s = str(big or '')
    return 'up' if s.startswith('+') else 'dn' if s.startswith(('-', '−')) else 'flat'


def _spark(points: list, up: bool) -> str:
    v = [float(x) for x in (points or []) if x is not None]
    if len(v) < 5:
        return ''
    lo, hi = min(v), max(v)
    rg = (hi - lo) or 1
    w, h = 864, 300
    xs = [i / (len(v) - 1) * w for i in range(len(v))]
    ys = [h - 16 - (x - lo) / rg * (h - 40) for x in v]
    ln = ' '.join(f'{x:.1f},{y:.1f}' for x, y in zip(xs, ys))
    col = 'var(--up)' if up else 'var(--dn)'
    return (f"<svg class='spark' viewBox='0 0 {w} {h}' preserveAspectRatio='none'>"
            f"<polygon points='0,{h} {ln} {w},{h}' fill='{col}' opacity='.14'/>"
            f"<polyline class='ln' points='{ln}' fill='none' stroke='{col}' stroke-width='6' "
            f"stroke-linejoin='round' pathLength='1'/>"
            f"<circle cx='{xs[-1]:.1f}' cy='{ys[-1]:.1f}' r='11' fill='{col}'/></svg>")


def _bars(items: list, unit: str = '%') -> str:
    its = [(n, float(v)) for n, v in (items or []) if v is not None][:4]
    if not its:
        return ''
    mx = max(abs(v) for _, v in its) or 1
    out = []
    for i, (n, v) in enumerate(its):
        cls = 'up' if v >= 0 else 'dn'
        wpct = max(4.0, abs(v) / mx * 100)
        out.append(f"<div class='row {cls}' data-fit='bar' style='animation-delay:{0.05 * i + .08:.2f}s'>"
                   f"<div class='nm'>{_esc(n)}</div>"
                   f"<div class='track'><i style='left:0;width:{wpct:.1f}%;animation-delay:{0.05 * i + .12:.2f}s'></i></div>"
                   f"<div class='vl'>{v:+.1f}{unit}</div></div>")
    return ''.join(out)


def _gauge(rows: list, lbl: str = '5주선') -> str:
    rs = [r for r in (rows or []) if r.get('gap') is not None]
    if not rs:
        return ''
    mx = max(abs(r['gap']) for r in rs) or 1
    out = [f"<div class='gauge'>오늘 종가와 주봉 {_esc(lbl)} 거리</div>"]
    for i, r in enumerate(rs):
        g = float(r['gap'])
        cls = 'up' if g >= 0 else 'dn'
        wpct = max(3.0, abs(g) / mx * 46)
        side = (f"left:50%;width:{wpct:.1f}%" if g >= 0 else f"right:50%;width:{wpct:.1f}%")
        org = 'left center' if g >= 0 else 'right center'
        out.append(f"<div class='row {cls}' data-fit='gauge' style='animation-delay:{0.05 * i + .08:.2f}s'>"
                   f"<div class='nm'>{_esc(r.get('lab'))}</div>"
                   f"<div class='track'><span class='zero' style='left:50%'></span>"
                   f"<i style='{side};--org:{org};animation-delay:{0.05 * i + .12:.2f}s'></i></div>"
                   f"<div class='vl'>{g:+.1f}%</div></div>")
    return ''.join(out)


def _stack(up: int, flat: int, down: int) -> str:
    """상승/보합/하락 띠 — 사이트 `ui_home._breadth_box` 의 `hm-bar` 와 같은 그림."""
    tot = (up or 0) + (flat or 0) + (down or 0)
    if not tot:
        return ''
    seg = [('up', up, 'var(--up)'), ('flat', flat, 'var(--line)'), ('dn', down, 'var(--dn)')]
    bars = ''.join(f"<i style='width:{n / tot * 100:.1f}%;background:{c};animation-delay:{.08 + i * .06:.2f}s'></i>"
                   for i, (_, n, c) in enumerate(seg) if n)
    return (f"<div class='stackwrap' data-fit='stack'><div class='stack'>{bars}</div>"
            f"<div class='stacklab'><b style='color:var(--up)'>상승 {up:,}</b>"
            f"<span>보합 {flat:,}</span>"
            f"<b style='color:var(--dn)'>하락 {down:,}</b></div></div>")


def _flow(items: list) -> str:
    """투자자별 순매수 — 가운데 0, 사면 오른쪽(초록) 팔면 왼쪽(빨강). 사이트 flow_box 와 같은 뜻."""
    its = [(n, float(v), t) for n, v, t in (items or []) if v is not None][:3]
    if not its:
        return ''
    mx = max(abs(v) for _, v, _ in its) or 1
    out = []
    for i, (n, v, t) in enumerate(its):
        cls = 'up' if v >= 0 else 'dn'
        w = max(3.0, abs(v) / mx * 46)
        side = (f'left:50%;width:{w:.1f}%' if v >= 0 else f'right:50%;width:{w:.1f}%')
        org = 'left center' if v >= 0 else 'right center'
        out.append(f"<div class='row {cls}' data-fit='flow' style='animation-delay:{.05 * i + .08:.2f}s'>"
                   f"<div class='nm'>{_esc(n)}</div>"
                   f"<div class='track'><span class='zero' style='left:50%'></span>"
                   f"<i style='{side};--org:{org};animation-delay:{.05 * i + .12:.2f}s'></i></div>"
                   f"<div class='vl'>{_esc(t)}</div></div>")
    return ''.join(out)


def _viz(v: dict) -> str:
    v = v or {}
    t = v.get('type')
    if t == 'spark':
        cap = (f"<div class='vcap'>{_esc(v.get('caption'))}</div>" if v.get('caption') else '')
        return cap + _spark(v.get('points'), v.get('dir') != 'down')
    if t == 'bars':
        return _bars(v.get('items'), v.get('unit', '%'))
    if t == 'gauge':
        return _gauge(v.get('rows'), v.get('lbl', '5주선'))
    if t == 'stack':
        return _stack(v.get('up') or 0, v.get('flat') or 0, v.get('down') or 0)
    if t == 'flow':
        return _flow(v.get('items'))
    if t == 'brand':
        return ("<div class='mark' data-fit='brand'>STOCK STUDIAN"
                "<small>공개 규칙 · 공개 원장 · 매일 장 마감 기록</small></div>")
    return ''


def html(cut: dict, idx: int, total: int, date: str) -> str:
    """컷 하나 → 완결된 1080×1920 문서."""
    big = str(cut.get('big') or '')
    cls = _tone(big, cut.get('big_tone') or 'auto')
    sm = ' sm' if (not re.search(r'\d', big)) or len(re.sub(r'[^0-9A-Za-z가-힣]', '', big)) > 5 else ''
    dots = ''.join(f"<i class='{'on' if i < idx else ''}'></i>" for i in range(total))
    hero = (f"<div class='hero'><div class='num {cls}{sm}' data-fit='big'>{_esc(big)}</div>"
            f"<div class='lab' data-fit='label'>{_esc(cut.get('big_label'))}</div></div>") if big else ''
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>cut{idx}</title>
<style>{CSS % dict(family=FAMILY)}</style></head><body>
<div class="stage">
  <div class="top"><span class="brand">STOCK STUDIAN</span><span class="date">{_esc(date)}</span>
    <span class="dots">{dots}</span></div>
  {f'<h1 data-fit="title">{_esc(cut.get("title"))}</h1>' if cut.get('title') else ''}
  {hero}
  <div class="viz">{_viz(cut.get('viz'))}</div>
  <div class="foot">
    {f'<div class="note" data-fit="note">{_esc(cut.get("note"))}</div>' if cut.get('note') else ''}
    <div class="sub" data-fit="sub"><p>{_esc(cut.get('say'))}</p></div>
  </div>
</div></body></html>"""


_AUDIT_JS = """() => {
  const S = %s, out = [];
  const R = el => el.getBoundingClientRect();
  document.querySelectorAll('[data-fit]').forEach(el => {
    const k = el.dataset.fit, r = R(el);
    const ov = getComputedStyle(el).overflow;
    if (ov !== 'visible') {   /* 자르는 상자만 — 큰 글자는 줄상자를 조금 넘지만 잘리지 않는다 */
      if (el.scrollHeight > el.clientHeight + 1)
        out.push(`${k}: 세로 잘림 ${el.scrollHeight}>${el.clientHeight}`);
      if (el.scrollWidth > el.clientWidth + 1)
        out.push(`${k}: 가로 잘림 ${el.scrollWidth}>${el.clientWidth}`);
    }
    if (r.width < 1 || r.height < 1) out.push(`${k}: 크기 0 (안 보인다)`);
    if (r.left < S.left - 1 || r.right > S.right + 1 || r.top < S.top - 1 || r.bottom > S.bottom + 1)
      out.push(`${k}: 안전영역 밖 [${Math.round(r.left)},${Math.round(r.top)},`
               + `${Math.round(r.right)},${Math.round(r.bottom)}]`);
  });
  const vz = document.querySelector('.viz');
  if (vz && vz.scrollHeight > vz.clientHeight + 1)
    out.push(`viz: 미니차트 잘림 ${vz.scrollHeight}>${vz.clientHeight}`);
  const d = document.documentElement;
  if (d.scrollHeight > 1920 + 1) out.push(`문서 세로 ${d.scrollHeight}>1920`);
  if (d.scrollWidth > 1080 + 1) out.push(`문서 가로 ${d.scrollWidth}>1080`);
  return out;
}"""


def chromium_path() -> str | None:
    """컨테이너에 미리 깔린 크로미움 — playwright 가 자기 것을 못 찾을 때 쓴다."""
    for p in (os.environ.get('CHROMIUM_PATH'), '/opt/pw-browsers/chromium'):
        if p and Path(p).exists():
            return p
    return shutil.which('chromium') or shutil.which('chromium-browser')


def _launch(pw):
    ensure_font()
    kw = dict(args=['--no-sandbox', '--font-render-hinting=none', '--disable-lcd-text'])
    try:
        return pw.chromium.launch(**kw)
    except Exception:
        ex = chromium_path()
        if not ex:
            raise
        return pw.chromium.launch(executable_path=ex, **kw)


def shoot(cuts: list, out_dir: Path, date: str = '', frames: bool = True) -> list:
    """컷 목록 → [(png, 초, 컷번호)]. frames=True 면 등장 모션을 프레임으로 찍는다.

    돌려주는 PNG 는 **그 컷의 마지막(완성) 화면이 맨 끝**이다. 영상은 모션 프레임을 1/30초씩
    보여 주고 마지막 프레임을 남은 시간 동안 유지한다.
    """
    from playwright.sync_api import sync_playwright
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    made, problems = [], []
    n = len(cuts)
    step = 1000.0 / FPS
    with sync_playwright() as pw:
        b = _launch(pw)
        pg = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        for i, c in enumerate(cuts, 1):
            # set_content 는 about:blank 에 넣는 것이라 file:// 폰트가 막힌다(2026-11-30 실측:
            #   .fonts/ 만 있는 러너에서 한글이 통째로 두부가 된다). 파일로 쓰고 열어야 한다.
            f = out_dir / f'cut{i:02d}.html'
            f.write_text(html(c, i, n, date), encoding='utf-8')
            pg.goto(f.resolve().as_uri(), wait_until='load')
            pg.evaluate("() => document.fonts.ready")
            pg.evaluate("() => { document.getAnimations().forEach(a => a.finish());"
                        " return document.body.offsetHeight; }")      # 모션 끝난 화면에서 검사
            bad = pg.evaluate(_AUDIT_JS % json.dumps(SAFE))
            problems += [f'컷{i}({c.get("key")}) {x}' for x in bad]
            pg.evaluate("() => document.documentElement.classList.add('freeze')")
            ts = [k * step for k in range(int(ANIM_MS / step) + 1)] if frames else []
            for k, t in enumerate(ts):
                pg.evaluate("t => document.getAnimations().forEach(a => { a.currentTime = t; })", t)
                p = out_dir / f'cut{i:02d}_f{k:02d}.png'
                pg.screenshot(path=str(p), clip=dict(x=0, y=0, width=W, height=H))
                made.append((p, 1.0 / FPS, i))
            # 완성 화면 — 자막·숫자가 다 보이는 이 한 장이 컷의 대표 이미지다
            pg.evaluate("() => document.getAnimations().forEach(a => { a.finish(); })")
            p = out_dir / f'cut{i:02d}.png'
            pg.screenshot(path=str(p), clip=dict(x=0, y=0, width=W, height=H))
            made.append((p, 0.0, i))
        b.close()
    if problems:
        raise Overflow(problems)
    return made


class Overflow(RuntimeError):
    """글자 잘림·안전영역 침범 — 영상을 만들기 전에 멈춘다."""

    def __init__(self, problems: list):
        self.problems = problems
        super().__init__(f'{len(problems)}건: ' + ' | '.join(problems[:6]))


def audit(cuts: list, date: str = '') -> list:
    """영상 없이 검사만 — 테스트가 쓴다. 빈 목록이면 통과."""
    import tempfile

    from playwright.sync_api import sync_playwright
    out, n = [], len(cuts)
    tmp = Path(tempfile.mkdtemp(prefix='card9_'))
    with sync_playwright() as pw:
        b = _launch(pw)
        pg = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        for i, c in enumerate(cuts, 1):
            f = tmp / f'a{i:02d}.html'
            f.write_text(html(c, i, n, date), encoding='utf-8')
            pg.goto(f.as_uri(), wait_until='load')
            pg.evaluate("() => document.fonts.ready")
            pg.evaluate("() => { document.getAnimations().forEach(a => a.finish());"
                        " return document.body.offsetHeight; }")
            out += [f'컷{i}({c.get("key")}) {x}' for x in pg.evaluate(_AUDIT_JS % json.dumps(SAFE))]
        b.close()
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    from . import script as SC
    kind = next((a for a in sys.argv[1:] if a in ('kr', 'daily')), 'kr')
    out = Path(next((a for a in sys.argv[1:] if a.startswith('/') or a.startswith('.')), 'social/out/card9'))
    s = SC.build(kind=kind)
    cuts = [dict(key=c.key, title=c.title, say=c.say, big=c.big, big_label=c.big_label,
                 big_tone=c.big_tone, note=c.note, viz=c.viz) for c in s.cuts]
    made = shoot(cuts, out, s.date, frames='--frames' in sys.argv)
    print(f'{len(made)}장 → {out}')
    for p, _, i in made:
        if p.name.count('_') == 0:
            print(' ', p)
