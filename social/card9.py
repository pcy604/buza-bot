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
# 워터마크에 박히는 주소 — 캡처·공유될 때 출처가 남는다(2026-11-30 차니).
def _site() -> str:
    """화면 아래 배지에 적는 주소.

    2026-12-01: `config.DASHBOARD_URL` 을 따르게 해 봤더니 streamlit 이 자동으로 만든 주소
    (`stock-dashboard-dmfvhcig7brge7utl7et5r.streamlit.app`)가 배지에 찍혀 **두 줄로 깨졌다.**
    그건 딥링크용 주소지 사람에게 보여 줄 주소가 아니다. 배지에는 브랜드 주소를 쓴다.
    ⚠️ 이 컨테이너에서는 streamlit.app 에 닿지 못해 어느 주소가 사는지 확인할 수 없다 —
       차니가 확인해 주면 여기만 고치면 된다. 환경변수 SHORTS_SITE 가 이긴다.
    """
    # 2026-12-17 확인: stock-studian.streamlit.app 은 Not found. 없는 주소를 박지 않는다.
    s = os.environ.get('SHORTS_SITE', '').strip() or '@stock_studian'
    return re.sub(r'^https?://', '', s).rstrip('/')


SITE = _site()
# 이 안에 모든 글자가 들어와야 한다. 바닥 1600 = 아래 320px 를 플랫폼 UI(설명·버튼)에 비워 둔다.
#   2026-12-01: 자막을 10~12자씩 끊으면서 글상자가 한두 줄 길어져 그림이 눌렸다(감사기가 잡았다).
#   1504 는 416px 을 비워 두는 값이라 과했다 — 유튜브 쇼츠 UI 는 대개 230px 안쪽이다.
#   2026-12-01: 캡처가 들어오면서 자막 아래 420px 이 통째로 비었다 → 1680(아래 240px).
#   2026-12-02 차니: 위아래 흰 공백을 더 줄여 그림 자리를 키운다 → 76 ~ 1772.
# 2026-12-02 차니 2 — **유튜브 쇼츠·릴스 하단 UI**(채널명·버튼)에 자막이 가리지 않게
#   바닥에서 13%(250px)를 비운다. 전에는 148px(7.7%)이라 자막 아래가 UI 에 걸쳤다.
BOTTOM_SAFE = 250
# 제목 줄 높이 — **모든 컷에서 같다.** 2026-12-05 차니: "제목 위치는 항상 고정인 게 맞지 않니?"
#   컷①만 지수 카드 때문에 제목이 아래로 밀려 컷이 넘어갈 때 제목이 튀었다.
#   그리고 그림 자리도 컷마다 같아진다 — 같은 캡처가 컷마다 다른 크기로 보이지 않는다.
HEAD_H = 150
# 지수 칩 한 장의 폭. 두 장 + 간격이 제목 오른쪽에 들어가야 한다.
IX_W = 228
FOOT_H = 250          # 자막 상자 자리 — **모든 컷에서 같은 높이**. 그래야 그림 자리도 같다.
#   2026-12-06 차니: "하단 박스 글자 크기 줄이고 히트맵 더 늘리자. 지금도 짤려있네" → 300→250.
SAFE = dict(left=40, right=940, top=76, bottom=H - BOTTOM_SAFE)
# ── 히트맵 B안(2026-12-18 확정): 히트맵 컷만 여백·제목·자막 자리를 줄여 슬롯을 키운다.
#   예시(render_heat_ab.py B안)의 수치 그대로다 — 좌 72→36 · 우 144→64 · 위 76→44 ·
#   아래 안전 250→170 · 제목줄 150→110 · 자막 자리 250→190. 다른 컷은 기존 안전영역
#   (하단 13%·우측 버튼 자리)을 그대로 지킨다. A안(폰 폭 캡처)은 보류라 넣지 않는다.
HEAT_PAD_L, HEAT_PAD_R, HEAT_PAD_T, HEAT_BOTTOM = 36, 64, 44, 170
HEAT_HEAD_H, HEAT_FOOT_H = 110, 190
HEAT_SAFE = dict(left=30, right=1020, top=40, bottom=H - 160)
HEAT_SLOT_W = W - HEAT_PAD_L - HEAT_PAD_R                    # 980 (기존 864)
# 세로는 **브라우저 실측**이다(2026-12-18). 제목줄·자막 자리는 flex-basis(110/190)보다
#   내용(지수 칩·보조줄+자막 상자)이 커서 그만큼 슬롯이 준다 — 식으로 빼면 1340 이 나와
#   실제(자막 길이에 따라 1217~1260)보다 10% 낙관적이 된다. 캡처 자르기와
#   라벨 글꼴 계산이 이 값을 쓰므로 실측 중간값에 맞춘다.
HEAT_SLOT_H = 1240                                           # 기존 SHOT_H 1128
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
/* 2026-12-02 차니 1-1: 위아래 흰 공백을 줄여 그림 자리를 키운다(140/420 → 76/148).
   아래 148px 은 쇼츠 UI(설명·버튼)에 비워 둔다. */
.stage{position:absolute;inset:0;padding:76px 144px %(bsafe)dpx var(--pad);display:flex;flex-direction:column;overflow:hidden}
.stage::after{ /* 오른쪽 버튼 영역 — 글자가 침범하지 않게 눈으로도 보이게 하지 않는다(투명) */
  content:'';position:absolute;top:0;right:0;width:144px;height:100%%}
.top{display:flex;align-items:center;gap:14px;height:52px;flex:0 0 auto}
.brand{white-space:nowrap;font-size:28px;font-weight:900;letter-spacing:.12em;color:var(--gold)}
.logo{height:42px;width:42px;flex:0 0 auto;object-fit:contain;display:block}
.date{font-size:26px;color:var(--ink3);white-space:nowrap}
.dots{margin-left:auto;display:flex;gap:10px}
.dots i{width:26px;height:8px;border-radius:4px;background:var(--line)}
.dots i.on{background:var(--gold)}
h1{font-size:76px;font-weight:900;letter-spacing:-.03em;line-height:1.14;margin-top:18px;flex:0 0 auto}
body.wide h1{font-size:64px;margin-top:24px}
body.shot h1{font-size:58px;margin-top:10px}
body.shot .viz{margin-top:14px}
body.shot .foot{padding-top:14px}
body.wide .hero{margin-top:18px}
body.wide .lab{font-size:34px;margin-top:8px}
body.wide .viz{margin-top:22px}
/* 히트맵 B안 — 이 컷에서만 슬롯을 키운다(위 HEAT_* 상수와 같은 수치) */
body.bigslot{--pad:36px}
body.bigslot .stage{padding:44px 64px 170px var(--pad)}
body.bigslot .stage::after{width:64px}
body.bigslot .head{flex:0 0 110px}
body.bigslot .foot{flex:0 0 190px}
body.bigslot .viz{margin-top:14px}
.hero{margin-top:30px;flex:0 0 auto}
/* line-height 를 1 밑으로 두면 큰 글자가 줄상자를 넘는다(2026-11-30 208>196) */
.num{white-space:nowrap;font-size:180px;font-weight:900;line-height:1.08;letter-spacing:-.045em;font-variant-numeric:tabular-nums}
.hero.duo{display:flex;gap:26px;align-items:flex-start}
.hero.duo .ix{flex:1 1 0;min-width:0}
.num.duo{font-size:104px;letter-spacing:-.035em;line-height:1.06}
.hero.duo .lab{font-size:34px;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:clip}
.num.sm{font-size:112px;letter-spacing:-.03em;line-height:1.06}
.num.up{color:var(--up)} .num.dn{color:var(--dn)} .num.flat{color:var(--ink)}
.lab{font-size:36px;color:var(--ink2);margin-top:14px;font-weight:700;word-break:keep-all}
.viz{position:relative;zoom:var(--vz,1);   /* 넘치면 _fit_page 가 이걸 줄인다 — 모든 컷에 통하는 손잡이 */
     flex:1 1 auto;margin-top:36px;min-height:0;overflow:hidden;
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
/* ── 제목 줄 오른쪽의 지수 카드 (2026-12-04 차니) ─────────────────────
   2026-12-02 에는 대비 두 숫자를 그림 **위에 겹쳐** 놓았는데, 히트맵을 가렸다.
   대신 **제목 옆 빈자리**에 코스피·코스닥(미국은 S&P500·나스닥) 카드를 둔다.
   제목은 한 줄이라 오른쪽이 늘 비어 있었다 — 거길 쓰면 히트맵에서 뺏는 세로가
   거의 없다(제목 줄이 조금 높아질 뿐). 상승 종목 비율은 뺐다(차니).
   그림은 사이트의 그 지수 카드 캡처 그대로다 — 차트까지 들어간다. */
.head{display:flex;align-items:center;gap:20px;flex:0 0 %(head)dpx;margin-top:12px}
.head h1{margin-top:0;flex:1 1 auto;min-width:0;display:flex;align-items:center;gap:20px}
/* 제목 왼쪽 브랜드 악센트 (2026-12-05 차니) — 위 머리줄의 워드마크와 중복되지 않게
   글자가 아닌 **막대**로. 색은 브랜드 금색. */
.head h1::before{content:'';flex:0 0 auto;width:12px;height:0.78em;border-radius:6px;
                 background:var(--gold)}
/* 지수 칩 — 사이트 캡처를 축소해 넣으면 숫자를 못 읽는다(실측 20px). 같은 숫자·같은 색으로
   **우리가 그린다**. 크기를 우리가 정하니 제목 줄 높이에 정확히 맞출 수 있다. */
.ix2{flex:0 0 auto;display:flex;gap:14px;align-items:stretch;height:100%%;
     animation:pop .36s cubic-bezier(.2,.9,.25,1) .04s both}
.ixc{width:%(ixw)dpx;background:var(--card);border:1px solid var(--line);border-radius:16px;
     padding:10px 16px;display:flex;flex-direction:column;justify-content:center;gap:2px}
.ixc u{font-size:25px;font-weight:700;color:var(--ink2);text-decoration:none;letter-spacing:-.01em}
.ixc b{font-size:46px;font-weight:900;line-height:1.05;letter-spacing:-.035em;
       font-variant-numeric:tabular-nums}
.ixc.up b{color:var(--up)} .ixc.dn b{color:var(--dn)} .ixc.flat b{color:var(--ink)}
.ixc svg{width:100%%;height:34px;display:block;margin-top:2px}
/* 중간 컷 유입 넛지 (차니 4) — 마지막 컷에만 두면 거기까지 안 본 사람은 길을 모른다 */
/* 2026-12-04 #71 — 그림 위에 겹쳐 두었더니 **맨 아랫줄 숫자를 덮었다**(전선 -8.9 퍼센트).
   보조 줄(출처·수급)과 같은 줄의 오른쪽으로 뺀다. 그림을 한 픽셀도 가리지 않는다. */
.footrow{display:flex;align-items:center;gap:16px}
.footrow .note{flex:1 1 auto;min-width:0}
.nudge{flex:0 0 auto;margin-left:auto;background:rgba(22,24,29,.86);color:#fff;
       font-size:26px;font-weight:800;padding:9px 18px;border-radius:999px;letter-spacing:-.01em;
       white-space:nowrap;animation:rise .3s ease-out .5s both}
/* 사이트 캡처 — 비율 그대로, 남는 쪽을 비운다(잘라 내면 숫자가 사라진다) */
/* 캡처가 자리보다 작으면 **세로 가운데**에 둔다 — 위에 붙이면 아래가 통째로 비어 보인다 */
/* ⚠️ 2026-12-15 — 선택자를 `.viz` 안으로 **가둔다.** `shot` 은 그림 칸의 class 이면서
   동시에 **body 의 class** 다(`<body class="shot wide">`). 그래서 `.shot img` 가
   머리줄의 로고까지 잡아 **폭 100%%** 로 늘렸다 — 로고가 가로로 길쭉한 흰 띠가 되고
   그만큼 STOCK STUDIAN·날짜가 오른쪽으로 밀렸다(차니 지적). 캡처가 붙는 날에만
   나타나서 로컬 폴백 렌더로는 안 보였다 — 실제 영상 5장이 전부 그 상태였다. */
.viz .shot{flex:1 1 auto;min-height:0;display:flex;align-items:center;justify-content:center;overflow:hidden}
.viz .shot img{width:100%%;max-height:100%%;height:auto;object-fit:contain;display:block;
          border-radius:14px;box-shadow:0 2px 14px rgba(22,24,29,.07)}
.viz .shot.cover img{width:100%%;height:100%%;object-fit:cover;object-position:top center}
/* 캡처 여러 장 — 비율대로 나눠 갖고, 합쳐서 자리를 넘지 않는다 */
.viz .shots{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;gap:14px;
       align-items:center;justify-content:center;overflow:hidden}
.viz .shots img{width:100%%;min-height:0;object-fit:contain;object-position:center;display:block;
           border-radius:14px;box-shadow:0 2px 14px rgba(22,24,29,.07)}
.vcap{font-size:34px;color:var(--ink3);margin-bottom:-6px}
.jg{display:block;font-size:26px;font-weight:700;font-style:normal;margin-top:4px;
    padding:2px 10px;border-radius:7px;width:fit-content}
.jg.ok{background:rgba(22,112,74,.13);color:var(--up)}
.jg.no{background:rgba(163,44,44,.12);color:var(--dn)}
.gauge{font-size:30px;color:var(--ink3);margin-top:-8px;line-height:1.3}
/* 마지막 컷 밑줄 — 우리 원칙 · 올해 수익률 (2026-12-07 차니: "마지막 페이지에 우리 원칙이랑 YTD").
   그림(게이지) 아래 자리다. 글자를 자르지 않고 줄바꿈한다 — 규칙 문구는 잘리면 뜻이 바뀐다. */
.creed{margin-top:18px;padding-top:16px;border-top:2px solid var(--line);
       display:flex;flex-direction:column;gap:9px;animation:rise .35s ease-out .45s both}
.creed .cr{font-size:29px;line-height:1.32;color:var(--ink2);letter-spacing:-.01em}
.creed .cr b{display:inline-block;color:var(--gold);font-weight:900;margin-right:12px}
/* ── 업종 히트맵 — 면적=시총 · 색=등락 (사이트 '업종 히트맵') ── */
.heat{position:relative;width:100%%;flex:1 1 auto;min-height:260px;border-radius:14px;overflow:hidden;
      background:var(--card);animation:pop .45s cubic-bezier(.2,.9,.25,1) .06s both}
.heat i{font-style:normal;   /* 칸이 <i> 다 — 없으면 종목명이 기울어 나온다(2026-12-01) */
        position:absolute;border-radius:5px;display:flex;flex-direction:column;justify-content:center;
        align-items:center;overflow:hidden;color:#fff;line-height:1.08;text-align:center;padding:2px}
.heat u{position:absolute;text-decoration:none;border-radius:8px;overflow:hidden;
        background:rgba(22,24,29,.055);border:2px solid rgba(22,24,29,.10)}
.heat u q{position:absolute;left:10px;top:4px;z-index:2;quotes:none;font-weight:800;
          color:var(--ink2);letter-spacing:-.02em;white-space:nowrap}
.heat.sec i{border-radius:4px}
.heat i b{font-weight:800;letter-spacing:-.03em;white-space:nowrap;max-width:100%%;overflow:hidden}
.heat i b.w{white-space:normal;word-break:keep-all;line-height:1.05}   /* 두 줄 라벨 */
.heat i s{font-weight:700;text-decoration:none;opacity:.95;white-space:nowrap;max-width:100%%;overflow:hidden}
/* ── 30거래일 상승 비율 ── */
.b30wrap{width:100%%}
.b30{position:relative;height:310px}
.b30 i{position:absolute;bottom:0;border-radius:5px 5px 0 0;transform-origin:bottom center;
       animation:rise .4s ease-out both}
.b30 u{position:absolute;left:0;right:0;height:3px;background:var(--line);text-decoration:none}
.b30lab{display:flex;justify-content:space-between;margin-top:12px;font-size:34px;color:var(--ink3);font-weight:700}
.b30lab .mid{color:var(--ink3);font-weight:500}
/* ── 주간 52주 신고가·신저가 ── */
.hilo{width:100%%}
.multi{display:flex;flex-direction:column;gap:34px}
.multi.compact{gap:18px}.multi.compact .box{padding:18px 26px}.multi.compact .brow{font-size:32px;padding:4px 0}.multi.compact .box h3{margin-bottom:8px}
.box{background:var(--card);border-radius:18px;padding:26px 30px}
.box h3{font-size:34px;color:var(--ink);font-weight:800;margin:0 0 14px}
.box h3 span{font-weight:500;color:var(--ink3);font-size:27px}
.brow.flowrow{font-size:31px}.brow.flowrow span{white-space:normal;overflow:visible;text-overflow:clip}
.brow .fv{font-weight:800}.brow .fv.up{color:var(--up)}.brow .fv.dn{color:var(--dn)}
.brow{display:flex;align-items:baseline;gap:14px;font-size:36px;font-weight:800;padding:7px 0}
.brow span{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.brow em{font-size:28px;color:var(--ink3);font-style:normal;font-weight:600;white-space:nowrap}
.brow b{white-space:nowrap}.brow b.up{color:var(--up)}.brow b.dn{color:var(--dn)}

.hl-lab{display:flex;justify-content:space-between;align-items:baseline;font-size:38px;font-weight:800;margin-bottom:12px}
.hl-lab span{font-size:30px;color:var(--ink3);font-weight:600}
.hl-up,.hl-dn{position:relative;width:100%%}
.hl-up i,.hl-dn i{position:absolute;border-radius:5px;animation:rise .4s ease-out both}
.hl-mid{height:4px;background:var(--line);margin:6px 0}
.hl-x{display:flex;justify-content:space-between;margin-top:10px;font-size:28px;color:var(--ink3)}
.statcard{background:var(--card);border-radius:18px;padding:24px 30px;margin-top:20px}
.statcard h3{font-size:34px;font-weight:800;margin:0 0 8px}
.statcard h3 span{font-weight:500;color:var(--ink3);font-size:27px}
.statgrid{display:flex;gap:18px;align-items:baseline}
.statbig{font-size:92px;font-weight:900;line-height:1.05;letter-spacing:-.04em}
.statbig.up{color:var(--up)}.statbig.dn{color:var(--dn)}
.statmeta{font-size:30px;color:var(--ink2);font-weight:700;line-height:1.45}
.morebox{background:var(--card);border-radius:18px;padding:20px 30px;margin-top:20px}
.morebox h3{font-size:34px;font-weight:800;margin:0 0 14px}
.moregrid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.moregrid span{background:rgba(22,24,29,.05);border-radius:12px;padding:11px 18px;
  font-size:31px;font-weight:800;color:var(--ink2);white-space:nowrap}
.more-cta{margin-top:18px;font-size:33px;font-weight:800;color:var(--ink)}
.more-cta b{color:var(--gold)}
.num.xs{font-size:84px}
.head-side{flex:0 0 auto;text-align:right}
.head-side .num{font-size:92px;line-height:1.02}
.head-side .lab{font-size:30px;margin-top:2px;white-space:nowrap}

/* 2페이지 시장 체력 — 차트만이 아니라 서식 전체를 전폭으로 (2026-12-17 차니) */
body.full .stage{padding-left:44px;padding-right:76px}
body.full .brand{font-size:30px} body.full .date{font-size:28px}
body.full h1{font-size:82px} body.full .head-side .num{font-size:100px}
body.full .head-side .lab{font-size:33px}
body.full .hl-title{font-size:42px} body.full .hl-legend{font-size:36px;gap:26px}
body.full .hl-legend i{width:40px;height:8px}
/* 신고가 차트 머리줄만: 제목+기준일+범례가 한 줄에 들어가게 (2026-12-19 실물 줄바꿈 결함) */
.hilo[data-fit='hilo'] .hl-head{flex-wrap:nowrap}
.hilo[data-fit='hilo'] .hl-title{font-size:38px;white-space:nowrap}
.hilo[data-fit='hilo'] .hl-legend{font-size:32px;gap:20px;white-space:nowrap}
.hilo[data-fit='hilo'] .hl-legend i{width:34px}
body.full .hl-x{font-size:31px} body.full .note{font-size:37px}
body.full .viz{gap:26px}
.hl-head{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px}
.hl-title{font-size:38px;font-weight:800}
.hl-legend{display:flex;gap:22px;font-size:32px;font-weight:800}
.hl-legend i{display:inline-block;width:34px;height:6px;border-radius:3px;vertical-align:middle;margin-right:9px}
.linechart{width:100%%;display:block}
body.full .linechart{height:auto}
/* ── 강세 업종·테마 · 특징주 ── */
.leaders{width:100%%;display:flex;flex-direction:column;gap:7px}
.lgrp em{display:block;font-size:30px;color:var(--ink3);font-weight:700;margin-bottom:7px;font-style:normal}
.chips{display:flex;flex-wrap:wrap;gap:9px}
.chip{display:inline-flex;align-items:center;gap:9px;font-size:32px;font-weight:800;
      padding:8px 18px;border-radius:999px;background:var(--card);color:var(--ink)}
.chip.up b{color:var(--up)} .chip.dn b{color:var(--dn)}
.lrow{display:flex;align-items:baseline;gap:16px;font-size:34px;font-weight:800;padding:2px 0}
.lrow span{flex:1 1 auto} .lrow em{font-size:28px;color:var(--ink3);font-style:normal;font-weight:600}
.lrow b.up{color:var(--up)} .lrow b.dn{color:var(--dn)}
/* ── 워터마크 배지 — 캡처·공유될 때 출처가 남는다 ── */
.wm{display:flex;align-items:center;gap:14px;margin-bottom:14px;
    font-size:28px;color:var(--ink3);font-weight:700}
.wm b{color:var(--gold);letter-spacing:.04em}
.wm span{margin-left:auto;font-weight:600}
.stackwrap{width:100%%}
.stack{display:flex;height:104px;border-radius:14px;overflow:hidden;background:var(--card)}
.stack i{display:block;height:100%%;transform-origin:left center;animation:grow .45s cubic-bezier(.2,.9,.25,1) both}
.stacklab{display:flex;justify-content:space-between;margin-top:22px;font-size:44px;font-weight:800}
.stacklab span{color:var(--ink3)}
.mark{font-size:120px;font-weight:900;color:var(--gold);letter-spacing:.04em;line-height:1.1}
.mark small{display:block;font-size:54px;color:var(--ink);letter-spacing:0;margin-top:26px;font-weight:800}
/* 2026-12-02 차니 ⑤: 자막 상자를 최대한 아래로 — 그림이 쓸 공간이 그만큼 늘어난다 */
/* 자막 자리는 **고정 높이**다(2026-12-02). 컷마다 높이가 달라지면 그림 자리도 달라져
   같은 캡처가 컷마다 다른 크기로 보인다 — 차니 2: "허용 영역(safe box)을 고정하라". */
.foot{flex:0 0 %(foot)dpx;margin-top:auto;padding-top:22px;display:flex;flex-direction:column;justify-content:flex-end}
.note{font-size:34px;color:var(--ink3);margin-bottom:12px;line-height:1.35;word-break:keep-all;text-wrap:balance}
.sub{min-height:150px;display:flex;flex-direction:column;justify-content:center;background:var(--card);border-left:10px solid var(--gold);border-radius:18px;padding:20px 26px}
/* 자막 줄바꿈 (2026-12-01) — keep-all 이 없으면 브라우저가 '올랐' / '는데' 로 음절을 쪼갠다.
   문장은 `<p>` 로 하나씩 나눠, 줄바꿈이 **문장 경계**에서 먼저 일어나게 한다.
   `nobr` 는 숫자+단위+동사 묶음('1.1%% 올랐는데') 처럼 떨어지면 뜻이 흐려지는 덩어리다. */
.sub p{font-weight:800;line-height:1.34;letter-spacing:-.02em;color:var(--ink);
       word-break:keep-all;overflow-wrap:break-word;text-wrap:balance}
.sub p + p{margin-top:4px}   /* 8px 은 긴 업종명 판에서 자막이 3px 커져 컷④ 그림이 잘렸다 */
.sub p i{display:block;font-style:normal}
/* 말하는 수치에 형광펜 (2026-12-05 차니) — 자막에서 숫자만 눈에 먼저 들어오게.
   밑에서 56퍼센트 지점부터 칠해 글자를 덮지 않는다. 등장 모션 뒤에 한 번 번진다. */
.sub b.hl{font-weight:900;background-image:linear-gradient(transparent 56%%, rgba(201,162,39,.38) 56%%);
          background-repeat:no-repeat;background-size:0%% 100%%;
          animation:hl .42s cubic-bezier(.3,.8,.3,1) .34s forwards}
@keyframes hl{to{background-size:100%% 100%%}}
.subin{display:block}   /* 한 줄 = <i> 하나 (줄바꿈은 파이썬이 정한다) */
/* ── 등장 모션 (전체 0.6초) ───────────────────────────────────────── */
@keyframes rise{from{transform:translateY(14px)}to{transform:none}}
@keyframes pop{from{transform:scale(.94)}to{transform:none}}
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


def _creed(rows: list) -> str:
    """마지막 컷 밑줄 — 우리 원칙 · 올해 수익률 (2026-12-07 차니). 없으면 아무것도 안 그린다."""
    if not rows:
        return ''
    li = ''.join(f"<div class='cr' data-fit='creed'><b>{_esc(lab)}</b>{_esc(txt)}</div>"
                 for lab, txt in rows if txt)
    return f"<div class='creed'>{li}</div>" if li else ''


def _basis_chip(basis: str = '') -> str:
    """칩이 **어느 날 종가로** 내려진 판정인지 — 요일을 읽어서 적는다.

    ⚠️ 2026-12-16 — 컷⑤ 가 `칩 = 금요일(12-15) 판정` 으로 나갔다. 12-15 는 **화요일**이다.
    규칙이 금요일 종가로 판정하는 것은 맞지만, 계획표가 늘 금요일에 만들어지지는 않는다
    (이번엔 화요일에 월요일 종가로 만들어졌다). '금요일' 을 글자 그대로 박아 두고 날짜만
    갈아 끼우니 거짓말이 됐다 — `sources.basis_label` 과 같은 판단이다.
    금요일이면 `금요일(12-11)`, 아니면 `12-15(화) 종가` 라고 적는다.
    """
    t = str(basis or '')[:10]
    if len(t) != 10:
        return '금요일 종가'
    try:
        import datetime as _dt
        w = '월화수목금토일'[_dt.date.fromisoformat(t).weekday()]
    except Exception:
        return f'{t[5:]} 종가'
    return f'금요일({t[5:]})' if w == '금' else f'{t[5:]}({w}) 종가'


def _gauge(rows: list, lbl: str = '5주선', basis: str = '', us: bool = False, paused: bool = False) -> str:
    """오늘 종가와 주봉 기준선 거리 + **확정 판정**.

    2026-12-01 #31: 제목은 '부분 허용'인데 막대는 둘 다 초록이었다. 막대는 *오늘* 거리이고
    판정은 *지난 금요일 종가* 로 내려 둘이 갈릴 수 있는데, 화면에 판정이 없으니
    보는 사람에겐 그냥 모순이다. → 행마다 판정 칩을 달고 제목에 무엇이 무엇인지 적는다.
    """
    rs = [r for r in (rows or []) if r.get('gap') is not None]
    if not rs:
        return ''
    mx = max([abs(r['gap']) for r in rs] + ([5.0] if us else [])) or 1   # 미국은 줄이 하나 — ±5% 고정 눈금(-0.1% 가 꽉 차 보였다)
    out = [f"<div class='gauge'>막대 = {_esc(lbl)}까지 거리 · 참고 지표(미국은 실전 매매 없음)</div>" if us else
           f"<div class='gauge'>막대 = 오늘 {_esc(lbl)} 거리 · 칩 = {_esc(_basis_chip(basis))} 판정</div>"]
    for i, r in enumerate(rs):
        g = float(r['gap'])
        cls = 'up' if g >= 0 else 'dn'
        wpct = max(3.0, abs(g) / mx * 46)
        side = (f"left:50%;width:{wpct:.1f}%" if g >= 0 else f"right:50%;width:{wpct:.1f}%")
        org = 'left center' if g >= 0 else 'right center'
        ok = bool(r.get('ok'))
        last = r.get('last')
        amt = f" {last:,.0f}" if isinstance(last, (int, float)) else ''
        chip = (f"<em class='jg {'ok' if ok else 'no'}'>"
                f"{('종가' if us else ('5주선 위' if ok else '5주선 아래') if paused else '매수 가능' if ok else '매수 중지')}{amt}</em>")
        out.append(f"<div class='row {cls}' data-fit='gauge' style='animation-delay:{0.05 * i + .08:.2f}s'>"
                   f"<div class='nm'>{_esc(r.get('lab'))}{chip}</div>"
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


def _squarify(items: list, x: float, y: float, w: float, h: float) -> list:
    """시총 비례 사각형 배치(squarified treemap) — 사이트 업종 히트맵과 같은 그림.

    plotly 를 쓰지 않는다: 이 컨테이너·러너에 kaleido 를 더 깔아야 하고, 우리는 이미
    브라우저를 띄우고 있다. 사각형 좌표만 계산해 CSS 로 그리면 의존성이 0이다.
    """
    out, items = [], [i for i in items if i['v'] > 0]
    if not items:
        return out
    total = sum(i['v'] for i in items)
    scale = (w * h) / total if total else 0
    row, rx, ry, rw, rh = [], x, y, w, h

    def worst(r, side):
        if not r or side <= 0:
            return float('inf')
        s_ = sum(z['a'] for z in r)
        mx, mn = max(z['a'] for z in r), min(z['a'] for z in r)
        return max(side * side * mx / (s_ * s_), (s_ * s_) / (side * side * mn)) if s_ and mn else float('inf')

    for it in items:
        it = dict(it, a=it['v'] * scale)
        side = min(rw, rh)
        if row and worst(row + [it], side) > worst(row, side):
            out += _place(row, rx, ry, rw, rh)
            used = sum(z['a'] for z in row)
            if rw <= rh:
                ry, rh = ry + used / rw, rh - used / rw
            else:
                rx, rw = rx + used / rh, rw - used / rh
            row = []
        row.append(it)
    out += _place(row, rx, ry, rw, rh)
    return out


def _place(row: list, x: float, y: float, w: float, h: float) -> list:
    if not row or w <= 0 or h <= 0:
        return []
    tot = sum(z['a'] for z in row)
    out, off = [], 0.0
    if w <= h:                       # 가로 줄
        hh = tot / w if w else 0
        for z in row:
            ww = z['a'] / hh if hh else 0
            out.append(dict(z, x=x + off, y=y, w=ww, h=hh))
            off += ww
    else:                            # 세로 줄
        ww = tot / h if h else 0
        for z in row:
            hh = z['a'] / ww if ww else 0
            out.append(dict(z, x=x, y=y + off, w=ww, h=hh))
            off += hh
    return out


def _heat_color(ret: float) -> str:
    """사이트와 같은 축 — 오를수록 초록, 내릴수록 빨강. |값| 이 클수록 진하게."""
    t = min(abs(ret) / 8.0, 1.0)
    base = (22, 112, 74) if ret >= 0 else (163, 44, 44)
    bg = (247, 248, 250)
    r, g, b = (int(bg[i] + (base[i] - bg[i]) * (0.18 + 0.82 * t)) for i in range(3))
    return f'rgb({r},{g},{b})'


# 히트맵에 그리는 칸 수 — **읽히는 칸이 되도록 적게** (2026-12-01).
#   옛 판은 120칸이었다. 864×700 에 120칸이면 평균 한 칸이 76×76 이고, 그 안에 든 글자는
#   1080 폭 영상이 휴대폰에서 약 2.8배 줄어들며 6px 가 된다 — #31 영상의 '깨알같이 겹친 글자'다.
#   40칸이면 평균 147×147, 큰 칸은 300px 가 넘어 대표 종목 이름이 크게 읽힌다.
HEAT_N = 40
# 라벨 최소 글꼴 — 1080 폭 영상이 휴대폰(≈390pt)에서 2.77배 줄어든다. 32px → 화면 11.5px.
#   이 밑으로는 넣지 않는다. **못 읽는 글자는 정보가 아니라 얼룩이다**(차니 2026-12-01).
HEAT_FS_MIN = 32


# 긴 이름은 **줄여 쓴다** — 줄여서 끼워 넣는 쪽보다, 통용되는 짧은 이름이 더 읽힌다.
#   (화면에만 쓴다. 음성·자막은 정식 이름 그대로다.)
HEAT_SHORT = {'LG에너지솔루션': 'LG엔솔', '삼성바이오로직스': '삼성바이오', 'POSCO홀딩스': 'POSCO',
              '삼성SDI': '삼성SDI', '현대모비스': '모비스', '한국전력': '한전', 'KB금융': 'KB',
              '신한지주': '신한', '하나금융지주': '하나금융', '메리츠금융지주': '메리츠',
              'HD한국조선해양': 'HD조선', '한화에어로스페이스': '한화에어로', 'LG화학': 'LG화학',
              '삼성생명': '삼성생명', 'SK스퀘어': 'SK스퀘어', '두산에너빌리티': '두산에너빌',
              'HMM': 'HMM', '카카오뱅크': '카뱅', '크래프톤': '크래프톤', 'SK이노베이션': 'SK이노'}


def _heat_em(nm: str) -> float:
    """이름의 가로 폭(em). 한글은 글자 폭이 거의 1em 이다 — 0.6em 으로 잡아 칸이 넘쳤다(2026-11-30)."""
    #   영문 대문자는 0.56em 보다 넓다 — WMT·GOOG·XOM 이 칸 밖으로 잘렸다(2026-12-24)
    return sum(0.98 if '가' <= ch <= '힣' else 0.92 if ch in 'MW' else 0.82 if ch in 'GOQ' else 0.74 if 'A' <= ch <= 'Z' else 0.56 for ch in nm) or 1.0


def _heat_pct(ret: float, fs: int, cw: float, lo: int) -> str:
    """칸 안의 등락률 — 폭에 맞춰 줄이고, 그래도 안 들어가면 뺀다(잘린 숫자는 틀린 숫자다)."""
    t = f'{ret:+.1f}%'
    px = min(max(int(fs * .72), lo), int((cw - 8) / (0.62 * len(t))))
    return f"<s style='font-size:{px}px'>{t}</s>" if px >= 18 else ''


def _heat_fit(nm: str, cw: float, ch: float) -> tuple:
    """칸(cw×ch)에 이름을 넣을 글꼴과 줄 수. 못 넣으면 (0, 0) — **색 블록으로만 둔다**.

    한 줄로 재고, 작으면 두 줄로 다시 잰다. 두 줄이면 가로 폭은 절반이지만 높이가 두 배다.
    둘 다 HEAT_FS_MIN 밑이면 라벨을 포기한다(2026-12-01 #31 — 못 읽는 글자는 얼룩이다).
    """
    em = _heat_em(nm)
    best = (0, 0)
    for lines in (1, 2):
        if lines == 2 and len(nm) < 4:
            break                                   # 세 글자 이하를 두 줄로 쪼개면 더 안 읽힌다
        per = em / lines
        fs = int(min(54, ch * 0.34 / (1 if lines == 1 else 1.8), (cw - 14) / per))
        if fs >= HEAT_FS_MIN and ch > fs * (1.35 if lines == 1 else 2.5) and fs > best[0]:
            best = (fs, lines)
    return best


# 업종 블록 수 — 대시보드는 16묶음이지만 세로 화면에서 16개는 글자가 안 읽힌다.
HEAT_SECTORS = 9
HEAT_PAD = 7            # 업종 블록 테두리 안쪽 여백
# 업종 이름 줄 높이는 **글꼴에 따라 정한다**. 고정값(30px)으로 뒀더니 34px 이름이
#   종목 칸에 가려 '금융' 이 '그융' 으로 보였다(2026-12-01 실측).
HEAT_SEC_FS = 36        # 업종 이름 최대 글꼴 — 사이트처럼 업종이 먼저 읽혀야 한다


def _heatmap(rows: list, w: int = HEAT_SLOT_W, h: int = HEAT_SLOT_H) -> str:
    """업종 히트맵 — **사이트 종합 탭과 같은 그림**: 업종으로 묶고, 그 안에 종목 (2026-12-01).

    왜 다시 만들었나 (차니)
      사이트 히트맵은 '반도체 / 금융 / 자동차 / 2차전지 …' 업종 블록 안에 종목이 들어 있다.
      쇼츠는 종목 40칸을 그냥 흩뿌리고 있었다 — 제목만 '업종 히트맵' 이고 업종이 안 보였다.
      쇼츠를 보고 사이트에 온 사람이 **같은 화면**을 알아봐야 유입이 이어진다.

    짜임새
      ① 업종 시총 합으로 바깥 treemap → 시총 큰 업종이 큰 블록
      ② 블록 안에서 다시 종목 treemap
      ③ 업종 이름은 블록이 충분히 클 때만, 종목 이름은 칸이 충분히 클 때만
         (못 읽는 글자는 정보가 아니라 얼룩이다)
    """
    rows = [r for r in (rows or []) if (r.get('mc') or 0) > 0 and r.get('ret') is not None]
    if not rows:
        return ''
    secs = {}
    for r in rows:
        secs.setdefault(str(r.get('sec') or '기타'), []).append(r)
    if len(secs) < 2:                       # 업종 정보가 없는 판 — 옛 방식(종목만)으로
        return _heat_flat(rows, w, h)
    big = sorted(secs.items(), key=lambda kv: -sum(x['mc'] for x in kv[1]))[:HEAT_SECTORS]
    cells = _squarify([dict(v=sum(x['mc'] for x in v), d=(k, v)) for k, v in big], 0, 0, w, h)
    out = []
    for c in cells:
        name, items = c['d']
        bw, bh = max(c['w'] - 4, 1), max(c['h'] - 4, 1)
        # 업종 이름 — 블록이 작으면 생략하고 종목에 자리를 준다
        fs = int(min(HEAT_SEC_FS, bw / (_heat_em(name) or 1) - 4, bh * 0.20))
        head = fs >= 19 and bh > 100
        hh = fs + 12 if head else 0            # 이름 줄이 차지하는 높이
        out.append(f"<u style='left:{c['x'] / w * 100:.2f}%;top:{c['y'] / h * 100:.2f}%;"
                   f"width:{bw / w * 100:.2f}%;height:{bh / h * 100:.2f}%'>"
                   + (f"<q style='font-size:{fs}px'>{_esc(name)}</q>" if head else ''))
        iw, ih = bw - HEAT_PAD * 2, bh - HEAT_PAD * 2 - hh
        top = sorted(items, key=lambda x: -x['mc'])[:12]
        for t in _squarify([dict(v=x['mc'], d=x) for x in top], 0, 0, max(iw, 1), max(ih, 1)):
            d = t['d']
            nm = HEAT_SHORT.get(d['name'], d['name'])
            tfs, lines = _heat_fit(nm, t['w'] - 4, t['h'] - 4)
            txt = ''
            if tfs:
                cls = " class='w'" if lines > 1 else ''
                txt = f"<b{cls} style='font-size:{tfs}px'>{_esc(nm)}</b>"
                if t['h'] > tfs * (lines + 2.0):      # 둘째 줄은 넉넉할 때만 — 잘릴 바엔 뺀다
                    txt += _heat_pct(d['ret'], tfs, t['w'] - 4, 22)
            ink = '#fff' if abs(d['ret']) >= 2.2 else 'rgba(22,24,29,.80)'
            out.append(f"<i style='left:{(HEAT_PAD + t['x']) / bw * 100:.2f}%;"
                       f"top:{(HEAT_PAD + hh + t['y']) / bh * 100:.2f}%;"
                       f"width:{max(t['w'] - 3, 1) / bw * 100:.2f}%;"
                       f"height:{max(t['h'] - 3, 1) / bh * 100:.2f}%;"
                       f"background:{_heat_color(d['ret'])};color:{ink}'>{txt}</i>")
        out.append('</u>')
    return f"<div class='heat sec' data-fit='heat'>{''.join(out)}</div>"


def _heat_flat(rows: list, w: int, h: int) -> str:
    """업종 정보가 없을 때 — 종목만 흩뿌린다(미국판 등)."""
    rows = sorted(rows, key=lambda r: -r['mc'])[:HEAT_N]
    out = []
    for c in _squarify([dict(v=r['mc'], d=r) for r in rows], 0, 0, w, h):
        d = c['d']
        nm = HEAT_SHORT.get(d['name'], d['name'])
        fs, lines = _heat_fit(nm, c['w'], c['h'])
        txt = ''
        if fs:
            # f-string 식 안에 **역슬래시를 쓰지 않는다** — 파이썬 3.12 부터만 되는 문법이고
            #   Actions 러너는 3.11 이다. 여기 `\'w\'` 때문에 card9 가 러너에서 통째로
            #   SyntaxError 가 났고, 쇼츠가 매일 조용히 실패했다(2026-12-07 미국판).
            #   로컬(3.13)에서는 멀쩡히 돌아 테스트로도 안 잡혔다.
            cls = " class='w'" if lines > 1 else ''
            txt = f"<b{cls} style='font-size:{fs}px'>{_esc(nm)}</b>"
            if c['h'] > fs * (lines + 1.5):
                txt += _heat_pct(d['ret'], fs, c['w'], 24)
        ink = '#fff' if abs(d['ret']) >= 2.2 else 'rgba(22,24,29,.78)'
        out.append(f"<i style='left:{c['x'] / w * 100:.2f}%;top:{c['y'] / h * 100:.2f}%;"
                   f"width:{max(c['w'] - 3, 1) / w * 100:.2f}%;height:{max(c['h'] - 3, 1) / h * 100:.2f}%;"
                   f"background:{_heat_color(d['ret'])};color:{ink}'>{txt}</i>")
    return f"<div class='heat' data-fit='heat'>{''.join(out)}</div>"



def _xlab(domain) -> str:
    """x축 라벨 — 세 차트 공통. 같은 기간이면 같은 라벨이 같은 자리에 온다."""
    if not domain: return ''
    import datetime as _dt
    a=_dt.date.fromisoformat(str(domain[0])[:10]); b=_dt.date.fromisoformat(str(domain[1])[:10])
    labs=[a.strftime('%m-%d')]; cur=_dt.date(a.year,a.month,1)
    while cur<=b:
        if a<cur<b: labs.append(cur.strftime('%m월'))
        cur=_dt.date(cur.year+(cur.month==12), cur.month%12+1, 1)
    labs.append(b.strftime('%m-%d'))
    return ("<div class='hl-x' style='padding-left:20px;padding-right:8px'>"
            + ''.join(f"<span>{x}</span>" for x in labs) + "</div>")

def _xs(dates, domain, W, pad, gut):
    import datetime as _dt
    if domain:
        a=_dt.date.fromisoformat(str(domain[0])[:10]); b=_dt.date.fromisoformat(str(domain[1])[:10])
        span=max((b-a).days,1)
        return [gut+(_dt.date.fromisoformat(str(d)[:10])-a).days/span*(W-gut-pad) for d in dates]
    n=len(dates)
    return [gut+i*(W-gut-pad)/max(n-1,1) for i in range(n)]

def _bars30(rows: list, domain=None) -> str:
    """최근 30거래일 상승 종목 비율 — 꺾은선 (52주 신고가·신저가와 같은 형식)."""
    pts = []
    for r in rows or []:
        tot = (r.get('up') or 0) + (r.get('down') or 0) + (r.get('flat') or 0)
        if tot:
            pts.append((r.get('date'), (r['up'] or 0) / tot * 100))
    if not pts:
        return ''
    # y축 — 종합 탭 상승 비율 카드와 같은 자: 0·50·100%, 50% 점선 = 반반
    # y축 라벨을 그림 안쪽에 둬 좌우 여백을 실제 선이 쓰게 한다 (2026-12-17 차니).
    W, H, pad, gut = 864, 208, 8, 92
    pady = 24
    n = len(pts)
    xs = _xs([d for d,_ in pts], domain, W, pad, gut)
    ys = [H - pady - v / 100 * (H - 2 * pady) for _, v in pts]
    line = ' '.join(f'{x:.1f},{y:.1f}' for x, y in zip(xs, ys))
    area = f"{gut},{H-pady} " + line + f" {W-pad},{H-pady}"
    grid = ''
    for tv in (0, 50, 100):
        ty = H - pady - tv / 100 * (H - 2 * pady)
        dash = " stroke-dasharray='10 8'" if tv == 50 else ''
        grid += (f"<line x1='{gut}' y1='{ty:.1f}' x2='{W-pad}' y2='{ty:.1f}' "
                 f"stroke='var(--line)' stroke-width='3'{dash}/>"
                 f"<text x='{gut-12}' text-anchor='end' y='{ty + 9:.1f}' font-size='27' "
                 f"font-weight='700' fill='var(--ink3)' stroke='#fff' stroke-width='5' "
                 f"paint-order='stroke'>{tv}%</text>")
    dots = ''.join(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='5' fill='var(--up)'/>"
                   for x, y in zip(xs[::5], ys[::5]))
    svg = (f"<svg class='linechart' viewBox='0 0 {W} {H}' height='{H}'>{grid}"
           f"<polygon points='{area}' fill='var(--up)' opacity='0.12'/>"
           f"<polyline points='{line}' fill='none' stroke='var(--up)' stroke-width='6' "
           f"stroke-linejoin='round' stroke-linecap='round'/>{dots}"
           f"<circle cx='{xs[-1]:.1f}' cy='{ys[-1]:.1f}' r='10' fill='var(--up)'/></svg>")
    return (f"<div class='b30wrap' data-fit='b30'>{svg}"
            f"<div class='b30lab'><span>상승 종목 비율</span>"
            f"<span>주간 기준</span></div>{_xlab(domain)}</div>")

def _week_lab(wk) -> str:
    """주 라벨 — 주의 **금요일** 날짜다. 진행 중인 주는 그게 미래 날짜라 그대로 찍으면 안 된다.

    2026-12-01 #31: X축 끝에 `12-04` 가 찍혔다(그날은 12-01 화요일). 아직 오지 않은 날이다.
    오늘보다 뒤면 '이번 주' 로 바꾼다 — 거짓 날짜보다 정확하고, 뜻도 그게 맞다.
    """
    import datetime as _dt
    t = str(wk or '')
    try:
        if _dt.date.fromisoformat(t[:10]) > _dt.date.today():
            return '이번 주'
    except ValueError:
        pass
    return t[5:10]


def _hilo_x_labels(rows: list) -> str:
    """x축 라벨 — 종합 탭처럼 월 단위 눈금만 찍는다 (26주를 다 찍으면 겹친다)."""
    seen = set()
    out = []
    for r in rows:
        m = str(r[0])[5:7]
        if m in seen:
            continue
        seen.add(m)
        out.append(f"<span>{_esc(_week_lab(r[0]))}</span>")
    return ''.join(out)

def _hilo(rows: list, domain=None) -> str:
    """주간 52주 신고가·신저가 — 꺾은선 두 줄 (상승 비율과 같은 형식).
    범례는 제목 우측 공백에 둔다."""
    rows = [r for r in (rows or []) if r]
    if not rows:
        return ''
    mx = max(max(a, b) for _, a, b in rows) or 1
    # y축 — 종합 탭 주간 52주 차트와 같은 자: 0에서 시작, 데이터 범위에 맞는 눈금
    import math as _math
    step = next(s for s in (10, 20, 25, 50, 100, 200, 500) if mx / s <= 5)
    top = max(step, _math.ceil(mx / step) * step)
    W, H, pad, gut = 864, 208, 8, 92
    pady = 24
    n = len(rows)
    xs = _xs([r[0] for r in rows], domain, W, pad, gut)
    def _y(v):
        return H - pady - v / top * (H - 2 * pady)
    def pts(idx):
        return ' '.join(f"{x:.1f},{_y(r[idx]):.1f}" for x, r in zip(xs, rows))
    last = rows[-1]
    grid = ''
    for tv in range(0, top + 1, step):
        ty = _y(tv)
        grid += (f"<line x1='{gut}' y1='{ty:.1f}' x2='{W-pad}' y2='{ty:.1f}' "
                 f"stroke='var(--line)' stroke-width='3'/>"
                 f"<text x='{gut-12}' text-anchor='end' y='{ty + 9:.1f}' font-size='27' "
                 f"font-weight='700' fill='var(--ink3)' stroke='#fff' stroke-width='5' "
                 f"paint-order='stroke'>{tv}</text>")
    svg = (f"<svg class='linechart' viewBox='0 0 {W} {H}' height='{H}'>{grid}"
           f"<polyline points='{pts(1)}' fill='none' stroke='var(--up)' stroke-width='6' "
           f"stroke-linejoin='round' stroke-linecap='round'/>"
           f"<polyline points='{pts(2)}' fill='none' stroke='var(--dn)' stroke-width='6' "
           f"stroke-linejoin='round' stroke-linecap='round'/>"
           f"<circle cx='{xs[-1]:.1f}' cy='{_y(last[1]):.1f}' r='10' fill='var(--up)'/>"
           f"<circle cx='{xs[-1]:.1f}' cy='{_y(last[2]):.1f}' r='10' fill='var(--dn)'/></svg>")
    # f-string 식 안 백슬래시 금지 — Python 3.11(Actions 러너) SyntaxError. 변수로 뺀다.
    basis = (" <span style='font-size:27px;color:var(--ink3);font-weight:500'>("
             + str(domain[1])[5:10] + " 기준)</span>") if domain else ''
    return (f"<div class='hilo' data-fit='hilo'>"
            f"<div class='hl-head'><span class='hl-title'>주간 52주 신고가 · 신저가"
            f"{basis}</span>"
            f"<span class='hl-legend'>"
            f"<b style='color:var(--up)'><i style='background:var(--up)'></i>신고가 {last[1]}</b>"
            f"<b style='color:var(--dn)'><i style='background:var(--dn)'></i>신저가 {last[2]}</b>"
            f"</span></div>{svg}"
            f"{_xlab(domain) or '<div class=hl-x>'+_hilo_x_labels(rows)+'</div>'}</div>")

# 컷④ 에 **실제로 그리는** 개수 — `script.cut_leaders` 의 보조줄이 이 값을 센다.
#   2026-12-01 #31: 보조줄은 '테마 3 · 특징주 6종' 인데 화면엔 테마 2 · 특징주 3 이었다.
#   세는 곳과 그리는 곳이 달라서다. 한 곳(여기)에서만 정한다.
# 컷④ 에 그리는 개수의 **상한**. 실제로 몇 개를 그릴지는 `_leaders_plan` 이 높이를 보고 정한다.
# 컷④ 에 그리는 개수의 상한. 실제 개수는 `_leaders_plan` 이 넘침을 보고 정한다.
# 2026-12-10 — `losers`(하락 주도)가 **같은 카드의 한 묶음**으로 들어왔다. 전날 이걸
#   별도 컷으로 쪼갰다가 되돌렸다: 상승일의 약세 업종(−2.8%)은 한 페이지 값을 못 하고,
#   진짜 재료는 하락 **종목**(−25.1%)인데 그건 상승 상위 옆에 나란히 둘 때 가장 세게 읽힌다.
LEAD_N = dict(sectors=3, themes=2, stocks=2, gainers=3, losers=3)
# 덜어 내는 순서 — **특징주부터**. 특징주(거래대금 순위)는 상승 상위와 종목이 겹치고,
#   테마의 '24/26종 상승' 이 더 많은 것을 말해 준다. 업종은 끝까지 남는다.
#   넘치면 덜어 내는 순서 — 상승/하락 **짝**은 마지막까지 지킨다(그게 이 카드의 요지다).
LEAD_DROP = ('stocks', 'themes', 'gainers', 'losers')


def _leaders_plan(themes: list, sectors: list, stocks: list, gainers: list,
                  drop: int = 0, losers: list = ()) -> dict:
    """컷④ 에 **실제로 그릴 개수**. `drop` 만큼 덜 중요한 묶음부터 한 개씩 덜어 낸다.

    `_leaders`(그리기)와 `script.cut_leaders`(보조줄 세기)가 **같은 함수를 부르므로**
    화면과 보조줄이 어긋날 수 없다(2026-12-01 #31 에서 그게 어긋나 있었다).
    `drop` 은 `shoot`/`audit` 이 넘침을 재고 올려 준다 — 사람이 px 를 고르지 않는다.
    """
    n = dict(sectors=min(len(sectors or []), LEAD_N['sectors']),
             themes=min(len(themes or []), LEAD_N['themes']),
             stocks=min(len([x for x in (stocks or []) if x.get('ret') is not None]),
                        LEAD_N['stocks']),
             gainers=min(len(gainers or []), LEAD_N['gainers']),
             losers=min(len([x for x in (losers or []) if x.get('ret') is not None]),
                        LEAD_N['losers']))
    for _ in range(max(int(drop), 0)):
        k = next((k for k in LEAD_DROP if n[k]), None)
        if not k:
            break
        n[k] -= 1
    return n


def _grp_lab(vals, what: str) -> str:
    """묶음 머리말은 **보여 주는 값의 부호**가 정한다 (2026-12-15).

    12-15(코스피 -2.7%) 실물: 오른 업종이 하나도 없는 날이라 덜 빠진 업종 셋이 올라왔는데
    머리말은 '강세 업종' 이었다 — 화면에 **'강세 업종 · 항공 여객 운송 -6.9%'** 가 찍혔다.
    사실이 뒤집힌다. 컷③은 2026-12-04 #69 에 같은 일로 이미 고쳤다(부호로 판단).
    여기도 같은 규칙으로 간다. 섞인 날은 그냥 '업종' — 그게 정직하다.
    """
    vs = [v for v in vals if v is not None]
    if vs and all(v < 0 for v in vs):
        return f'약세 {what}'
    if vs and all(v >= 0 for v in vs):
        return f'강세 {what}'
    return what


def _leaders_note(themes: list, sectors: list, stocks: list, gainers: list, drop: int = 0,
                  losers: list = ()) -> str:
    """컷④ 보조줄 — **그리는 곳에서 센다.**

    2026-12-01 #31: 보조줄은 대본이, 그림은 카드가 따로 세어 '테마 3' 인데 화면엔 2 였다.
    #36 뒤로는 넘치면 재료를 덜어 내므로(`drop`) 대본이 미리 셀 수가 없다.
    """
    n = _leaders_plan(themes, sectors, stocks, gainers, drop, losers)
    labs = dict(sectors=_grp_lab([x[1] for x in sectors[:n['sectors']]], '업종'),
                themes=_grp_lab([t.get('ret') for t in themes[:n['themes']]], '테마'),
                stocks='특징주', gainers='상승 상위', losers='하락 주도')
    bits = [f'{labs[k]}\u00a0{n[k]}'
            for k in ('sectors', 'themes', 'stocks', 'gainers', 'losers') if n[k]]
    return ' · '.join(bits)


def _leaders(themes: list, sectors: list, stocks: list, gainers: list = (), drop: int = 0,
             losers: list = ()) -> str:
    """강세 업종·테마 + 특징주 + 상승 상위 — **사이트 종합 탭과 같은 표기** (2026-12-01).

    사이트는 '전선 7종 · 가온전선·대한전선 +10.0%', '양자암호 +11.0% 24/26종 상승' 처럼
    **몇 종 중 몇 종인지**를 같이 보여 준다. 그게 설득력이다 — 이름만으로는 한 종목이
    끌었는지 업종 전체가 갔는지 알 수 없다.
    음성은 대장주 1~2개만, 나머지는 화면에만(유입 설계).
    """
    stocks = [x for x in (stocks or []) if x.get('ret') is not None]
    gainers = [x for x in (gainers or []) if x.get('ret') is not None]
    losers = [x for x in (losers or []) if x.get('ret') is not None]
    n = _leaders_plan(themes, sectors, stocks, gainers, drop, losers)
    blocks = []
    if n['sectors']:
        ch = ''
        for x in sectors[:n['sectors']]:
            nm, v = x[0], x[1]
            cnt = x[2] if len(x) > 2 else None
            sub = f"<u>{cnt}종</u>" if cnt else ''
            ch += (f"<span class='chip {'up' if v >= 0 else 'dn'}'>{_esc(nm)}{sub}"
                   f"<b>{v:+.1f}%</b></span>")
        _lab = _grp_lab([x[1] for x in sectors[:n['sectors']]], '업종')
        blocks.append(f"<div class='lgrp'><em>{_lab}</em><div class='chips'>{ch}</div></div>")
    if n['themes']:
        ch = ''
        for t in themes[:n['themes']]:
            sub = (f"<u>{t['up']}/{t['n']}종</u>" if t.get('up') and t.get('n') else '')
            ch += (f"<span class='chip {'up' if (t.get('ret') or 0) >= 0 else 'dn'}'>"
                   f"{_esc(str(t['name']).split('/')[0])}{sub}<b>{t['ret']:+.1f}%</b></span>")
        _lab = _grp_lab([t.get('ret') for t in themes[:n['themes']]], '테마')
        blocks.append(f"<div class='lgrp'><em>{_lab}</em><div class='chips'>{ch}</div></div>")
    if n['stocks']:
        rows = ''.join(f"<div class='lrow'><span>{_esc(x['name'])}</span>"
                       f"<em>{_esc(x.get('tag') or '')}</em>"
                       f"<b class='{'up' if (x.get('ret') or 0) >= 0 else 'dn'}'>{x['ret']:+.1f}%</b></div>"
                       for x in stocks[:n['stocks']])
        blocks.append(f"<div class='lgrp'><em>특징주</em>{rows}</div>")
    if n['gainers']:
        # 상승 상위 — 사이트 '상승 상위(시총 1,000억+)'. 전부 보여 주지 않는다(유입 설계).
        #   ⚠️ 색은 **부호로** 고른다. `chip up` 으로 박아 두었더니 하락 컷의 −12% 가 초록이었다.
        more = max(len(gainers) - n['gainers'], 0)
        ch = ''.join(f"<span class='chip {'up' if (x.get('ret') or 0) >= 0 else 'dn'}'>"
                     f"{_esc(x['name'])}<b>{x['ret']:+.1f}%</b></span>"
                     for x in gainers[:n['gainers']])
        if more:
            ch += f"<span class='chip more'>나머지 {more}종은 사이트에</span>"
        blocks.append(f"<div class='lgrp'><em>상승 상위</em><div class='chips'>{ch}</div></div>")
    if n['losers']:
        # 하락 주도 — 상승 상위 **바로 밑**에 둔다. 2026-12-10 차니와 확인: 이 카드의 요지는
        #   '+41.2% 와 −25.1% 가 한 화면에' 다. 떨어뜨려 놓으면 대비가 사라진다.
        more = max(len(losers) - n['losers'], 0)
        ch = ''.join(f"<span class='chip dn'>{_esc(x['name'])}<b>{x['ret']:+.1f}%</b></span>"
                     for x in losers[:n['losers']])
        if more:
            ch += f"<span class='chip more'>나머지 {more}종은 사이트에</span>"
        blocks.append(f"<div class='lgrp'><em>하락 주도</em><div class='chips'>{ch}</div></div>")
    return f"<div class='leaders' data-fit='leaders'>{''.join(blocks)}</div>" if blocks else ''



# 자막 한 줄 길이. 줄은 브라우저가 아니라 여기서 나눈다(낱말 가운데를 안 자르려고).
#   2026-12-01 1차: 10~12자. → 차니 "오른쪽에 왤캐 공간이 비는거야".
#   글상자 실폭은 838px(SAFE 900 − padding 52 − border 10)이고 한글은 글꼴 크기만큼 먹는다.
#   글꼴은 **가장 긴 줄에서 거꾸로 계산**한다(`SUB_W / maxlen`) — 줄 길이와 글꼴을 따로
#   고르면 어느 한쪽이 늘 어긋난다. 그래서 한 줄 상한을 19자까지 열어 둬도 안 넘친다.
# ⚠️ 2026-12-15 브라우저 실측 — `.subin` 의 clientWidth 는 **802px** 이다(838 이 아니다).
#   838 은 SAFE 900 에서 손으로 뺀 수였고 실제 박스보다 36px 낙관적이었다. 글꼴을 이 폭에서
#   거꾸로 계산하므로, 낙관적인 폭은 곧 **넘치는 줄**이다(23자 한글 한 덩어리 = 828px > 802).
SUB_W = 802            # 글상자 실폭(px) · playwright 로 `.subin` clientWidth 를 재서 넣은 값
SUB_H = 300            # 글상자가 쓸 수 있는 세로(px) — 이보다 커지면 그림을 밀어낸다
# ⭐ 2026-12-15 차니 (4p) "박스 안에 줄바꿈도 맘에 안들어" — 상한 19 → 23.
#   19 자에서는 '반대로 아이티센엔텍'(10) / '12.4% 하락.'(9) 처럼 **종목명과 등락률이 갈렸다.**
#   한 문장이 한 줄에 들어가면 줄바꿈 자체가 사라진다. 지금 쓰는 문장은 거의 다 23자 안이다.
#   글꼴은 `_subtitle` 이 `min(36, SUB_W/longest, …)` 로 되맞춘다 — 23자 한 줄이면 34px,
#     그보다 짧으면 상한 36px 그대로다. 넓혀도 넘치지 않는 이유가 이것이다.
SUB_MIN, SUB_MAX = 13, 23
# 숫자 + 단위 + 바로 뒤 동사는 한 덩어리 — 줄 끝에서 '0.3%' / '내렸습니다' 로 갈리면 읽기 나쁘다
_CHUNK = re.compile(r'^[-−+]?\d[\d,.]*\s*(?:%p|%|퍼센트포인트|퍼센트|조원|조|억원|억|원|배|종목|종|개)?$')


def _wrap(sen: str, lo: int = SUB_MIN, hi: int = SUB_MAX) -> list:
    """한 문장 → 10~12자 줄 목록. **낱말 가운데서 자르지 않는다.**

    숫자 덩어리('1.1%')와 바로 뒤 낱말('올랐는데,')은 붙여서 한 덩어리로 본다 —
    둘이 줄에서 갈리면 숫자만 덩그러니 남아 뜻이 흐려진다.
    한 낱말이 hi 보다 길면(긴 종목명) 그 줄은 그냥 길게 둔다 — 쪼개는 쪽이 더 안 읽힌다.
    """
    ws = [w for w in str(sen or '').split() if w]
    toks = []
    i = 0
    while i < len(ws):
        if _CHUNK.match(ws[i]) and i + 1 < len(ws) and len(ws[i]) + len(ws[i + 1]) + 1 <= hi + 4:
            toks.append(ws[i] + ' ' + ws[i + 1])
            i += 2
        else:
            toks.append(ws[i])
            i += 1
    # 줄을 **고르게** 나눈다. 앞에서부터 채우면 '오늘 코스피(6자)' / '1.1% 올랐는데, 왜(12자)'
    #   처럼 들쭉날쭉해져 읽는 리듬이 끊긴다. 남는 칸의 제곱합이 가장 작은 나눔을 고른다.
    n = len(toks)
    best = [None] * (n + 1)
    best[n] = (0.0, [])
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n + 1):
            line = ' '.join(toks[i:j])
            if len(line) > hi and j > i + 1:
                break                              # 한 낱말이 hi 보다 길면 그 줄은 길게 둔다
            tail = best[j]
            if tail is None:
                continue
            over = max(len(line) - hi, 0)
            # 마지막 줄이 아닌데 반쪽도 안 차면 크게 벌준다 — '오늘 코스피(6자)' 같은 줄이 생긴다
            cost = ((hi - len(line)) ** 2 + over * 60
                    + (40 if (j < n and len(line) < hi * 0.6) else 0))
            if j == n:
                cost *= 0.35                       # 마지막 줄이 짧은 건 자연스럽다
                # …다만 **낱말 하나만** 남는 마지막 줄은 외톨이로 읽힌다 — 2026-12-10 쇼츠
                #   5페이지가 '전체 히트맵은 프로필 링크에서' / '무료.' 로 나갔다(차니: "줄바꿈 별로").
                #   앞 줄에서 한 낱말 당겨 올 길이 있으면 그쪽을 고르게 세게 벌준다.
                #   (줄 비용은 (hi-len)^2 라 최대 150 쯤이다. 900 이면 대안이 있을 때 반드시 진다.)
                if i > 0 and j - i == 1 and len(line) <= 6:
                    cost += 900
            if best[i] is None or cost + tail[0] < best[i][0]:
                best[i] = (cost + tail[0], [line] + tail[1])
    return (best[0][1] if best[0] else [' '.join(toks)]) or ['']


# 자막에서 형광펜을 칠할 것 — 숫자·퍼센트·조/억/종. (줄을 나눈 **뒤에** 칠한다.
#   먼저 칠하면 태그 글자까지 세어 줄 길이가 틀어진다.)
_NUMTOK = re.compile(r'(\d[\d,.]*\s?(?:%|조원|조|억원|억|종|배|포인트)?)')


def _mark_nums(line: str) -> str:
    return _NUMTOK.sub(lambda m: f"<b class='hl'>{m.group(1)}</b>" if any(c.isdigit() for c in m.group(1))
                       else m.group(1), line)


def _subtitle(say: str) -> str:
    """자막 HTML — 문장마다 한 덩어리, 그 안에서 **10~12자씩** 줄을 나눈다 (2026-12-01).

    옛 판은 `<p>문장 전체</p>` 하나였고 줄바꿈을 브라우저에 맡겼다. 한 줄이 18자쯤 되어
    휴대폰에서 눈이 가로로 길게 움직였고, keep-all 이 없을 땐 '올랐/는데' 로 음절이 쪼개졌다.
    """
    sens = [x.strip() for x in re.split(r'(?<=[.?!])\s+', str(say or '')) if x.strip()]
    out, n = [], 0
    for sen in sens or ['']:
        # **먼저 escape 하고** 줄을 나눈다. 순서를 바꾸면 '<' 가 그대로 HTML 로 나간다.
        ls = [_mark_nums(x) for x in _wrap(_esc(sen))]
        n += len(ls)
        out.append('<p>' + ''.join(f'<i>{l}</i>' for l in ls) + '</p>')
    # 글꼴은 **가장 긴 줄**과 **줄 수**에서 거꾸로 계산한다 — 둘을 따로 고르면 늘 어긋난다.
    #   한글 한 글자는 글꼴 크기만큼 먹는다(가로), 줄 높이는 1.34배(세로).
    #   ⚠️ 태그를 뺀 **보이는 글자 수**로 재야 한다 — <b class='hl'> 를 세면 글꼴이 과하게 작아진다.
    longest = max((len(re.sub(r'<[^>]+>', '', l)) for p_ in out
                   for l in re.findall(r'<i>(.*?)</i>', p_)), default=1)
    #   2026-12-07 차니 — 자막이 제목(58px)보다 커 보였다. 상한 52 → 44.
    #     자막은 '보조'다. 제목보다 크면 시선이 먼저 아래로 간다.
    # 상한 36 — 제목(body.shot h1 = 58px)보다 확실히 작아야 한다.
    # 2026-12-06 차니: "하단 박스 설명 글자가 제목보다 더 큰 것 같다". 44 는 너무 컸다.
    fs = int(min(36, SUB_W / max(longest, 1), SUB_H / max(n * 1.34, 1)))
    fs = max(fs, 30)
    return f"<div class='subin' style='font-size:{fs}px'>{''.join(out)}</div>"


# 캡처가 들어갈 자리(px). 세로는 컷마다 조금 다르지만 이 비율에 맞춰 이미지를 **직접 자른다**.
# 그림 자리 = 1080 − 좌우 여백 × 세로(헤더·제목·자막·하단 안전영역을 뺀 나머지).
#   손으로 적어 두면 CSS 를 고칠 때마다 어긋난다 — `tests/test_card9.py` 가 **브라우저에서 재서**
#   이 값과 3% 안으로 같은지 검사한다(2026-12-02).
# 실제 content box 폭 = 1080 − padding-right 144 − padding-left --pad(72). SAFE 는 글자 검사용
#   경계라 이보다 조금 느슨하다 — 그걸 그림 자리로 쓰면 36px 어긋난다(2026-12-02 브라우저 실측).
SHOT_W = W - 144 - 72                                       # 864
SHOT_H = (H - 76 - BOTTOM_SAFE                              # stage 위·아래 여백
          - 52                                              # 머리줄
          - HEAD_H                                           # 제목 줄(모든 컷 같은 높이)
          - FOOT_H - 14)                                     # 자막 자리 + viz margin-top
SHOT_CROP = 0.30        # 원본 세로의 이만큼까지만 버린다. 더 버려야 하면 그냥 작게 넣는다.


def _blank_near(im, aim: int, w: int, h: int, band: float = 0.06) -> int:
    """`aim` 근처에서 **색이 고른 띠**(글줄 사이·칸 사이)를 찾아 그 자리로 당긴다 (2026-12-04 #71 실물).

    비율대로 자르니 컷③ 맨 아래 '전선 7종 · 가온전선·대한전선 −8.9%' 줄이 반으로 잘렸다.
    숫자가 반만 보이는 화면은 없느니만 못하다. `shots._keep` 과 같은 수법이다 —
    카드 테두리는 세로로 이어지므로 안쪽만 본다.
    """
    try:
        px = im.convert('L').load()
        step = max(1, w // 120)
        xs = list(range(int(w * 0.06), int(w * 0.94), step))
        lo, hi = max(1, int(aim - h * band)), min(h, int(aim + h * band))
        NEED = 6
        # 2026-12-06 — '빈 띠' 를 흰색으로만 보면 히트맵에서는 하나도 못 찾는다.
        #   트리맵은 칸 사이 틈이 어두운 배경색이라 칸 한가운데가 잘렸다(차니: "지금도 짤려있네").
        #   그래서 '흰 줄' 이 아니라 **색이 고른 줄**(글자·경계가 지나지 않는 줄)을 찾는다.
        def _flat(y):
            v = [px[x, y] for x in xs]
            return (max(v) - min(v)) <= 6
        empty = [_flat(y) for y in range(lo, hi)]
        runs, i = [], 0
        while i < len(empty):
            if empty[i]:
                j = i
                while j < len(empty) and empty[j]:
                    j += 1
                if j - i >= NEED:
                    runs.append(lo + (i + j) // 2)
                i = j
            else:
                i += 1
        return min(runs, key=lambda y: abs(y - aim)) if runs else aim
    except Exception:
        return aim


def _shot_fit(path, slot=None, crop=True):
    """세로로 긴 캡처를 **슬롯 비율에 맞게 위에서 잘라** 새 파일로. 못 자르면 원본 그대로.

    왜 CSS(object-fit:cover)로 안 하나 (2026-12-01 #43 실물)
      CSS 로 자르면 **얼마나 잘리는지를 코드가 모른다.** 슬롯 높이를 900 으로 어림잡았는데
      실제는 700 이어서, 24% 잘릴 줄 알았던 히트맵이 39% 잘려 금융·에너지·소비재가
      이름만 남았다. 이미지를 직접 자르면 잘린 양이 정확히 SHOT_CROP 이하로 보장된다.

    왜 자르기는 하나
      캡처는 세로로 길다(1290×1700쯤). 비율을 그대로 두면 높이에 맞춰 **폭의 60%**만 쓴다.
      위쪽이 핵심이고 "전체는 사이트에서" 가 이 제품의 CTA 다 — 조금 자르고 크게 보여 준다.
    """
    try:
        from PIL import Image
        src = Path(path)
        #   ⭐ 2026-12-16 — `_whole` 은 `shots._stack` 이 "이건 한 조각도 자르지 마라" 로
        #   붙인 표시다(쌓은 것이 전부 차트·수급·업종 같은 '통째' 카드일 때). 넘치는 몫은
        #   `_fit_page` 가 전체를 줄여서 낸다 — 자르면 상자가 깨진 것처럼 보인다.
        # 2026-12-18 실물 — 히트맵은 자르면 하단 업종(바이오·전력기기·방산·운송)이
        #   이름 띠만 남고 타일이 경계 아래로 잘린다. 히트맵 컷은 통째로 넣고
        #   CSS contain 이 슬롯 안에 맞춰 줄인다(잘림 없음이 크기보다 우선).
        if src.stem.endswith('_whole') or not crop:
            return src
        with Image.open(src) as im:
            w, h = im.size
            sw, sh = slot or (SHOT_W, SHOT_H)
            want = int(w * sh / sw)                    # 슬롯 비율이면 이 높이
            if h <= want * 1.02:
                return src                              # 이미 비슷하다 — 그냥 쓴다
            keep = max(want, int(h * (1 - SHOT_CROP)))  # 아무리 잘라도 SHOT_CROP 까지만
            keep = _blank_near(im, keep, w, h)          # 글자 한가운데를 자르지 않게 당긴다
            out = src.with_name(src.stem + '_fit.png')
            im.crop((0, 0, w, keep)).save(out)
            return out
    except Exception:
        return Path(path)


def _shots(paths, caption: str = '', slot=None) -> str:
    """캡처 **여러 장**을 세로로 쌓는다 (2026-12-02 차니).

      컷① 코스피·코스닥 카드 + 업종 히트맵
      컷② 상승 종목 비율 + 주간 52주 신고가·신저가
    9:16 은 세로가 길다 — 한 장만 넣으면 아래가 빈다. 사이트 카드를 더 보여 주는 쪽이 낫다.
    """
    ps = [p for p in (paths or []) if p and Path(p).exists()]
    if not ps:
        return ''
    if len(ps) == 1:
        return _shot(ps[0], caption, slot=slot)
    imgs = ''.join(f"<img src='{Path(x).resolve().as_uri()}' alt=''>" for x in ps)
    return f"<div class='shots'>{imgs}</div>"


def _shot(path, caption: str = '', fit: str = '', slot=None) -> str:
    """그림 자리에 **사이트 화면 캡처** 그대로 (2026-12-01 차니).

    왜 직접 그리기를 그만뒀나
      2026-11-30 첫 지적은 "width=1300 가로 캡처를 9:16 에 우겨넣어 글자가 작다" 였다.
      거기서 '캡처가 틀렸으니 처음부터 다시 그리자' 로 갔는데, 옳은 답은 **폰 폭으로 캡처**였다.
      직접 그리는 바람에 넘침·줄바꿈·라벨 크기 같은 **애초에 없었어야 할 버그**를 열 번 고쳤고,
      무엇보다 사이트와 **다른 그림**이 나가 유입된 사람이 같은 화면을 못 알아봤다.
    """
    if not path:
        return ''
    # 히트맵 슬롯(bigslot)으로 온 캡처는 자르지 않는다 — 위 _shot_fit 주석.
    src = _shot_fit(path, slot, crop=slot != (HEAT_SLOT_W, HEAT_SLOT_H)).resolve().as_uri()
    # 2026-12-02 차니: 회색 '사이트 · …' 캡션은 뺀다 — 자리만 먹고 아무것도 안 알려 준다.
    return f"<div class='shot {fit or 'contain'}'><img src='{src}' alt=''></div>"


def _rows(items):
    out=''
    for name,sub,val in items:
        cls='up' if (val or 0)>=0 else 'dn'
        txt=f"{val:+.1f}%" if isinstance(val,(int,float)) else str(val)
        out+=f"<div class='brow'><span>{_esc(name)}</span><em>{_esc(sub)}</em><b class='{cls}'>{_esc(txt)}</b></div>"
    return out

def _won_txt(v):
    if v is None:
        return '-'
    v=float(v)
    return f"{v/10000:+.1f}조" if abs(v)>=10000 else f"{v:+,.0f}억"

def _flowsec(v):
    # 종합 탭 '오늘의 시장' 박스와 같은 구조·표기·순서:
    # 수급 — 투자자별 매매 (오늘 잠정 · 날짜) / 강세 업종 (산업분류 · 시총가중) / 약세 업종 (산업분류 · 시총가중)
    parts=[]
    fl=v.get('flow') or {}
    if fl:
        rows=[]
        for mkt,fg in (('코스피',v.get('foreign') or {}),('코스닥',v.get('foreign_kq') or {})):
            d=fl.get(mkt) or {}
            if d:
                bits=[]
                for k in ('외국인','기관','개인'):
                    if k in d:
                        val=d[k][0] if isinstance(d[k],(list,tuple)) else d[k]
                        lab=k
                        cls='up' if (val or 0)>=0 else 'dn'
                        bits.append(f"{lab} <b class='fv {cls}'>{_esc(_won_txt(val))}</b>")
                rows.append(f"<div class='brow flowrow'><span><b>{mkt}</b> {' · '.join(bits)}</span></div>")
                if fg.get('d5') is not None:
                    rows.append(f"<div class='brow flowrow'><span><em>5일 {_esc(_won_txt(fg.get('d5')))} · 20일 {_esc(_won_txt(fg.get('d20')))}</em></span></div>")
        cr=v.get('credit') or {}
        if cr.get('v') is not None:
            rows.append(f"<div class='brow flowrow'><span><b>신용잔고</b> {cr['v']/1e4:,.1f}조</span>"
                        f"<em>(고점 대비 {cr.get('from_peak',0):+.1f}% · {_esc(cr.get('date'))})</em></div>")
        if rows:
            when=_esc(v.get('date') or '')
            parts.append(f"<div class='box'><h3>수급 — 투자자별 매매 <span>(오늘 잠정 · {when})</span></h3>{''.join(rows)}</div>")
    for title,secs,leads in (('강세 업종',v.get('up') or [],v.get('leads') or []),
                             ('약세 업종',v.get('dn') or [],v.get('leads_dn') or [])):
        if secs:
            ld={x['sector']:x for x in leads}
            items=[]
            for n,val in secs[:4]:
                x=ld.get(n) or {}
                mem='·'.join(x.get('members') or ([x['lead']] if x.get('lead') else []))
                sub=f"{x.get('n')}종 · {mem} ▶" if x.get('n') else ''
                items.append((n,sub,val))
            parts.append(f"<div class='box'><h3>{title} <span>(산업분류 · 시총가중)</span></h3>{_rows(items)}</div>")
    return "<div class='multi'>" + ''.join(parts) + "</div>"

def _movers(v):
    # 종합 탭 순서: 상승 상위 (시총 1,000억+) → 하락 상위 (시총 1,000억+) — 화살표는 뺐다(2026-12-18)
    cap='(시총 $3억+)' if v.get('kind')!='kr' else '(시총 1,000억+)'
    parts=[]
    for title,items in (('상승 상위',v.get('gainers') or []),('하락 상위',v.get('losers') or [])):
        if items:
            rows=[(x['name'],x.get('tag') or '',x.get('ret')) for x in items[:6]]
            parts.append(f"<div class='box'><h3>{title} <span>{cap}</span></h3>{_rows(rows)}</div>")
    return "<div class='multi'>" + ''.join(parts) + "</div>"


def _flowchart(rows: list, domain=None) -> str:
    """투자자별 매매 추이 — 외국인·기관만 그린다 (개인 제외, 2026-12-17 차니)."""
    rows=[r for r in (rows or []) if r]
    if len(rows)<5: return ''
    series=[('외국인','#0057D9'),('기관','#E8590C')]
    vals=[abs(float(r[k])) for r in rows for k,_ in series if r.get(k) is not None]
    mx=max(vals) if vals else 1
    import math as _m
    step=next(x for x in (1000,2000,5000,10000,20000,50000) if mx/x<=3)
    top=_m.ceil(mx/step)*step
    W,H,pad,gut=864,192,8,92
    pady=24
    n=len(rows); xs=_xs([r.get('date') for r in rows], domain, W, pad, gut)
    def Y(v): return H/2 - float(v)/top*(H/2-pady)
    grid=''
    for tv in (-top,0,top):
        ty=Y(tv); lab='0' if tv==0 else f"{tv/10000:+.0f}조" if abs(tv)>=10000 else f"{tv:+,.0f}억"
        grid+=(f"<line x1='{gut}' y1='{ty:.1f}' x2='{W-pad}' y2='{ty:.1f}' stroke='var(--line)' stroke-width='3'/>"
               f"<text x='{gut-12}' text-anchor='end' y='{ty + 9:.1f}' font-size='27' font-weight='700' "
               f"fill='var(--ink3)'>{lab}</text>")
    lines=''; legend=''
    for k,col in series:
        pts=' '.join(f"{x:.1f},{Y(r.get(k) or 0):.1f}" for x,r in zip(xs,rows))
        lines+=f"<polyline points='{pts}' fill='none' stroke='{col}' stroke-width='6' stroke-linejoin='round' stroke-linecap='round'/>"
        legend+=f"<b style='color:{col}'><i style='background:{col}'></i>{k}</b>"
    svg=f"<svg class='linechart' viewBox='0 0 {W} {H}' height='{H}'>{grid}{lines}</svg>"
    return (f"<div class='hilo' data-fit='flowchart'><div class='hl-head'>"
            f"<span class='hl-title'>투자자별 매매 <span style='font-size:27px;color:var(--ink3);font-weight:500'>(코스피 · 일별 순매수)</span></span>"
            f"<span class='hl-legend'>{legend}</span></div>{svg}"
            f"{_xlab(domain)}</div>")

def _secboxes(v):
    parts=[]
    for title,secs,leads in (('강세 업종',v.get('up') or [],v.get('leads') or []),
                             ('약세 업종',v.get('dn') or [],v.get('leads_dn') or [])):
        if secs:
            ld={x['sector']:x for x in leads}; items=[]
            for n,val in secs[:4]:
                x=ld.get(n) or {}; mem='·'.join(x.get('members') or ([x['lead']] if x.get('lead') else []))
                items.append((n, f"{x.get('n')}종 · {mem} ▶" if x.get('n') else '', val))
            parts.append(f"<div class='box'><h3>{title} <span>(산업분류 · 시총가중)</span></h3>{_rows(items)}</div>")
    return parts

def _near_rank(tag) -> str:
    """'거래대금 755위' 는 정보가 아니다 — 100위 안만 적는다(2026-12-24)."""
    m = re.match(r'거래대금 (\d+)위', str(tag or ''))
    return '' if m and int(m[1]) > 100 else str(tag or '')


def _vix(v):
    """변동성지수 — 최근 60거래일 꺾은선. 축은 다른 두 그림과 같은 모양."""
    pts = [float(x) for x in v.get('points') or []]
    if len(pts) < 2:
        return ''
    lo, hi = min(pts), max(pts); W_, H_, pad, gut = 864, 192, 14, 92
    X = lambda i: gut + i * (W_ - gut - pad) / (len(pts) - 1)
    Y = lambda p: H_ - pad - (p - lo) / ((hi - lo) or 1) * (H_ - 2 * pad)
    grid = ''.join(f"<line x1='{gut}' y1='{Y(t):.1f}' x2='{W_ - pad}' y2='{Y(t):.1f}' stroke='var(--line)' stroke-width='3'/>"
                   f"<text x='{gut - 12}' text-anchor='end' y='{Y(t) + 9:.1f}' font-size='27' font-weight='700' fill='var(--ink3)'>{t:.0f}</text>"
                   for t in (lo, (lo + hi) / 2, hi))
    line = ' '.join(f'{X(i):.1f},{Y(p):.1f}' for i, p in enumerate(pts))
    d = f" ({v['d1']:+.1f}%)" if v.get('d1') is not None else ''
    return (f"<div class='hilo' data-fit='vix'><div class='hl-head'><span class='hl-title'>변동성지수 VIX "
            f"<span style='font-size:27px;color:var(--ink3);font-weight:500'>(최근 {len(pts)}거래일)</span></span>"
            f"<span class='hl-legend'><b style='color:#0057D9'><i style='background:#0057D9'></i>{v.get('last') or pts[-1]:.1f}{d}</b></span></div>"
            f"<svg class='linechart' viewBox='0 0 {W_} {H_}' height='{H_}'>{grid}"
            f"<polyline points='{line}' fill='none' stroke='#0057D9' stroke-width='6' stroke-linejoin='round' stroke-linecap='round'/></svg></div>")


def _secmovers(v):
    parts=_secboxes(v)
    cap='(시총 $3억+)' if v.get('kind')!='kr' else '(시총 1,000억+)'
    for title,items in (('상승 상위',v.get('gainers') or []),('하락 상위',v.get('losers') or [])):
        if items:
            rows=[(x['name'],_near_rank(x.get('tag')),x.get('ret')) for x in items[:4]]
            parts.append(f"<div class='box'><h3>{title} <span>{cap}</span></h3>{_rows(rows)}</div>")
    return "<div class='multi compact'>" + ''.join(parts) + "</div>"

def _newhigh(v):
    parts=[]
    nh=v.get('new_high') or []
    if nh:
        rows=[(x['name'],'',x.get('ret')) for x in nh[:8]]
        parts.append(f"<div class='box'><h3>52주 신고가 {v.get('new_high_n') or len(nh)}종 <span>/ {_esc(v.get('universe') or '')}종</span></h3>{_rows(rows)}</div>")
    mega=v.get('megacaps') or []
    if mega:
        parts.append(f"<div class='box'><h3>대형주 <span>(시총 상위 · 하루 등락)</span></h3>{_rows([(x['name'],'',x['ret']) for x in mega[:10]])}</div>")
    pos=v.get('positions') or []
    if pos:
        def _pct(x):
            return f"{x:+.1f}%" if isinstance(x,(int,float)) else '—'
        def _cls(x):
            return 'up' if isinstance(x,(int,float)) and x>=0 else 'dn'
        hdr="<div class='brow' style='font-size:26px;color:var(--ink3);font-weight:700'><span>종목</span><em>편입 · 불타기</em><b>당일</b><b>편입 후</b></div>"
        body=''
        for x in pos[:10]:
            sub=str(x.get('opened') or '')
            if x.get('adds'): sub+=(f" · 불타기 {x['adds']}회" if sub else f"불타기 {x['adds']}회")
            day=x.get('day_ret', x.get('today_ret', x.get('ret_1d')))
            body+=(f"<div class='brow'><span>{_esc(x['name'])}</span><em>{_esc(sub)}</em>"
                   f"<b class='{_cls(day)}'>{_pct(day)}</b><b class='{_cls(x.get('ret_pct'))}'>{_pct(x.get('ret_pct'))}</b></div>")
        rows=hdr+body
        avg=v.get('avg_ret')
        title=f"우리 필터 종목 수익률 <span>({ _esc(v.get('asof') or '')} 기준 · {len(pos)}종"
        title+=f" · 평균 {avg:+.1f}%)</span>" if avg is not None else ")</span>"
        parts.append(f"<div class='box'><h3>{title}</h3>{rows}</div>")
    return "<div class='multi'>" + ''.join(parts) + "</div>"

def _benchchart(series):
    """포트폴리오 vs 벤치마크(KODEX 200) 누적 수익률 두 줄 — 정본 series 가 있을 때만.
    series = [[날짜, 포트폴리오 %, 벤치마크 %], ...] (public_perf, 비율만). 없으면 그리지 않는다."""
    rows=[r for r in (series or []) if r and len(r)>=3 and r[1] is not None and r[2] is not None]
    if len(rows)<2: return ''
    vals=[float(r[i]) for r in rows for i in (1,2)]+[0.0]
    lo,hi=min(vals),max(vals); rng=(hi-lo) or 1.0
    W,H,pad,gut=864,200,14,92
    n=len(rows); xs=[gut+i*(W-gut-pad)/max(n-1,1) for i in range(n)]
    def Y(v): return H-pad-(float(v)-lo)/rng*(H-2*pad)
    grid=''
    for tv in (lo,0.0,hi):
        ty=Y(tv)
        grid+=(f"<line x1='{gut}' y1='{ty:.1f}' x2='{W-pad}' y2='{ty:.1f}' stroke='var(--line)' stroke-width='3'/>"
               f"<text x='{gut-12}' y='{ty+11:.1f}' text-anchor='end' font-size='28' font-weight='700' fill='var(--ink3)'>{tv:+.0f}%</text>")
    lines=''
    for idx,col in ((1,'var(--up)'),(2,'var(--ink3)')):
        pts=' '.join(f"{x:.1f},{Y(r[idx]):.1f}" for x,r in zip(xs,rows))
        lines+=f"<polyline points='{pts}' fill='none' stroke='{col}' stroke-width='5' stroke-linejoin='round' stroke-linecap='round'/>"
    svg=f"<svg class='linechart' viewBox='0 0 {W} {H}' height='{H}'>{grid}{lines}</svg>"
    return (f"<div class='hilo' data-fit='benchchart'><div class='hl-head'>"
            f"<span class='hl-title'>누적 수익률 <span style='font-size:27px;color:var(--ink3);font-weight:500'>({rows[0][0]} → {rows[-1][0]})</span></span>"
            f"<span class='hl-legend'><b style='color:var(--up)'><i style='background:var(--up)'></i>포트폴리오 {float(rows[-1][1]):+.1f}%</b>"
            f"<b style='color:var(--ink3)'><i style='background:var(--ink3)'></i>KODEX 200 {float(rows[-1][2]):+.1f}%</b></span></div>{svg}</div>")


def _statcard(st):
    if not st or st.get('avg_ret') is None: return ''
    # 2026-12-25 — 큰 숫자가 '지금 든 종목의 평균'(+1.5%)인데 '자동매매 기록 · 11-03 → 12-25' 아래 놓여 있었다. 판 종목의
    #   손실이 빠진 값이라 계좌 성적(시간가중 -1.8%)과 부호까지 달랐다. 계좌 성적이 있으면 그것을 크게 쓴다.
    y=st.get('ytd') or {}
    acct=y.get('pct') is not None
    avg=y['pct'] if acct else st['avg_ret']; cls='up' if avg>=0 else 'dn'
    meta=[]
    if acct:
        meta.append(f"{y.get('base_date')} → {y.get('asof')}")
        meta.append(f"지금 든 종목 평균 {st['avg_ret']:+.1f}%")
    elif st.get('since') and st.get('asof'): meta.append(f"{st['since']} → {st['asof']}")
    ser=[r for r in (st.get('series') or []) if r and len(r)>=3 and r[1] is not None and r[2] is not None]
    if ser: meta.append(f"벤치마크 대비 {float(ser[-1][1])-float(ser[-1][2]):+.1f}%p")
    if st.get('n'): meta.append(f"보유 {st['n']}종 · 상승 {st.get('win_n','-')}종")
    if st.get('cash_pct') is not None: meta.append(f"현금 비중 {float(st['cash_pct']):.0f}%")
    if st.get('worst_peak') is not None: meta.append(f"고점 대비 최대 {st['worst_peak']:.1f}%")
    what=('올해 계좌 수익률' if y.get('basis')=='ytd' else '기록 시작 이후 계좌 수익률') if acct else '지금 든 종목 평균 · 판 종목 제외'
    asof=y.get('asof') if acct else st.get('asof')
    basis=f"({asof} 기준 · {what})" if asof else f"({what})"
    return (f"<div class='statcard' data-fit='statcard'><h3>자동매매 기록 <span>{_esc(basis)}</span></h3>"
            f"<div class='statgrid'><div class='statbig {cls}'>{avg:+.1f}%</div>"
            f"<div class='statmeta'>{'<br>'.join(_esc(m) for m in meta)}</div></div>{_benchchart(st.get('series'))}</div>")


def _morebox() -> str:
    """5페이지 홍보 박스 — 기능 이름은 종합 탭 박스 이름 그대로, 핸들은 여기 한 번만(2026-12-18)."""
    feats=('히트맵 · 시장 체력','종목 발굴 · 분석','내 포트폴리오','BUZA ALARM BOT')
    chips=''.join(f"<span>{_esc(f)}</span>" for f in feats)
    return (f"<div class='morebox' data-fit='morebox'><h3>STOCK STUDIAN에서 더 보기</h3>"
            f"<div class='moregrid'>{chips}</div>"
            f"<div class='more-cta'>프로필 링크에서 확인하세요 <b>{_esc(SITE)}</b></div></div>")

def _viz(v: dict) -> str:
    v = v or {}
    t = v.get('type')
    if t == 'spark':
        cap = (f"<div class='vcap'>{_esc(v.get('caption'))}</div>" if v.get('caption') else '')
        return cap + _spark(v.get('points'), v.get('dir') != 'down')
    if t == 'bars':
        return _bars(v.get('items'), v.get('unit', '%'))
    if t == 'gauge':
        # basis(확정 기준일)를 넘긴다 — 2026-12-07 까지 빠져 있어 제목이 '금요일 종가 확정' 까지만 나갔다
        return _gauge(v.get('rows'), v.get('lbl', '5주선'), v.get('basis') or '', bool(v.get('us')), bool(v.get('paused'))) + _statcard(v.get('stat')) + _morebox()
    if t == 'heat':
        # 라벨 글꼴 계산도 실제 B안 슬롯 크기로 한다 — 옛 864×700 으로 계산하면
        # 커진 칸에서도 글자만 옛 크기로 남는다. script 가 넘기는 h(660)는 옛 슬롯 값이라 무시한다.
        return _heatmap(v.get('rows'), w=HEAT_SLOT_W, h=HEAT_SLOT_H)
    if t == 'b30':
        return _bars30(v.get('rows'), v.get('domain'))
    if t == 'hilo':
        return _hilo(v.get('rows'), v.get('domain'))
    if t == 'flowsec':
        return _flowsec(v)
    if t == 'movers':
        return _movers(v)
    if t == 'vix':
        return _vix(v)
    if t == 'flowchart':
        return _flowchart(v.get('rows'), v.get('domain'))
    if t == 'secmovers':
        return _secmovers(v)
    if t == 'newhigh':
        return _newhigh(v)
    if t == 'multi':
        return "<div class='multi'>" + ''.join(_viz(x) for x in (v.get('items') or [])) + "</div>"
    if t == 'shot':
        slot = (HEAT_SLOT_W, HEAT_SLOT_H) if v.get('_bigslot') else None
        if v.get('paths'):
            return _shots(v['paths'], v.get('caption') or '', slot=slot)
        return _shot(v.get('path'), v.get('caption') or '', v.get('fit') or '', slot=slot)
    if t == 'leaders':
        return _leaders(v.get('themes') or [], v.get('sectors') or [], v.get('stocks') or [],
                        v.get('gainers') or [], int(v.get('drop') or 0), v.get('losers') or [])
    if t == 'stack':
        return _stack(v.get('up') or 0, v.get('flat') or 0, v.get('down') or 0)
    if t == 'flow':
        return _flow(v.get('items'))
    if t == 'brand':
        return ("<div class='mark' data-fit='brand'>STOCK STUDIAN"
                "<small>공개 규칙 · 공개 원장 · 매일 장 마감 기록</small></div>")
    return ''


def _note_of(cut: dict) -> str:
    """화면 보조줄. 컷④ 만은 **그림이 직접 센다**(재료를 덜어 내면 숫자가 달라지므로)."""
    v = cut.get('viz') or {}
    if v.get('type') == 'leaders':
        return _leaders_note(v.get('themes') or [], v.get('sectors') or [],
                             v.get('stocks') or [], v.get('gainers') or [], int(v.get('drop') or 0),
                             v.get('losers') or [])
    import re as _re
    return _re.sub(r'출처:\s*\S+\.py\s*', '출처: STOCK DASHBOARD · ', str(cut.get('note') or ''))


# 중간 컷 유입 넛지 — 어느 컷에 무엇을 적을지. 컷 키로 고른다(2026-12-02 차니 4).
# 프로필 링크 안내 — **마지막 컷 한 번만** (2026-12-06).
#   차니: "전체 업종 → 프로필 링크 이거 달아놓은 거 이게 없는거 보다 낫나 싶기도 하고…".
#   재어 보니 28초짜리에 CTA 가 셋이었다(hilo 뱃지 · leaders 뱃지 · 마지막 대사).
#   쇼츠에서 CTA 는 끝에 한 번이 정석이고, 중간 뱃지는 숫자를 가리기도 했다(#71).
NUDGE = {}  # CTA는 자막 한 번만 (중복 제거 2026-12-17)


def _nudge(cut: dict) -> str:
    t = NUDGE.get(cut.get('key') or '')
    return f"<div class='nudge'>{_esc(t)}</div>" if t else ''


LOGO = Path(__file__).with_name('assets') / 'logo.png'


def _logo() -> str:
    """머리줄 워드마크 왼쪽의 로고 (2026-12-07 차니). 파일이 없으면 글자만 나간다."""
    return f"<img class='logo' src='{LOGO.resolve().as_uri()}' alt=''>" if LOGO.exists() else ''


def _footrow(cut: dict) -> str:
    """보조 줄 — 출처·수급 한 줄 + (해당 컷이면) 오른쪽에 유입 배지."""
    note = _note_of(cut)
    nd = _nudge(cut)
    if not note and not nd:
        return ''
    body = f'<div class="note" data-fit="note">{_esc(note)}</div>' if note else '<div class="note"></div>'
    return f'<div class="footrow">{body}{nd}</div>'


def _spark_svg(pts: list, up: bool) -> str:
    """지수 칩 안의 작은 선 — 사이트 스파크라인과 같은 모양, 같은 색."""
    v = [float(x) for x in (pts or []) if x is not None][-60:]
    if len(v) < 4:
        return ''
    lo, hi = min(v), max(v)
    rng = (hi - lo) or 1.0
    n = len(v) - 1
    d = ' '.join(f'{i / n * 100:.1f},{(1 - (x - lo) / rng) * 100:.1f}' for i, x in enumerate(v))
    c = 'var(--up)' if v[-1] >= v[0] else 'var(--dn)'
    y0 = (1 - (v[0] - lo) / rng) * 100
    return (f"<svg viewBox='0 0 100 100' preserveAspectRatio='none'>"
            f"<line x1='0' y1='{y0:.1f}' x2='100' y2='{y0:.1f}' stroke='var(--ink3)' stroke-width='1.5' stroke-dasharray='4 4' vector-effect='non-scaling-stroke'/>"
            f"<polyline points='{d}' fill='none' stroke='{c}' stroke-width='3.5' "
            f"vector-effect='non-scaling-stroke' stroke-linejoin='round'/></svg>")


def _head(cut: dict) -> str:
    """제목 줄 — **높이가 모든 컷에서 같다**(HEAD_H). 제목 오른쪽에 지수 칩.

    2026-12-05 차니: "제목 위치는 항상 고정인 게 맞지 않니? 지수 카드 크기를 조정해서."
      · 전에는 사이트 지수 카드 캡처를 통째로 넣어 컷①만 머리가 300px 가까이 됐고
        제목이 아래로 밀렸다. 캡처를 칩 높이로 줄이면 숫자가 20px 이 돼 못 읽는다.
      · 그래서 **같은 숫자·같은 색으로 우리가 그린다.** 크기를 우리가 정하니 제목 줄에
        정확히 맞고, 그림 자리도 컷마다 같아진다.
    """
    t = cut.get('title')
    if not t:
        return ''
    chips = ''
    for x in (cut.get('ix') or [])[:2]:
        tone = x.get('tone') or 'flat'
        chips += (f"<div class='ixc {tone}'><u>{_esc(x.get('name'))}</u>"
                  f"<b>{_esc(x.get('pct'))}</b>{_spark_svg(x.get('spark'), tone == 'up')}</div>")
    bar = f"<div class='ix2'>{chips}</div>" if chips else ''
    if cut.get('big_side') and cut.get('big'):
        cls = _tone(str(cut['big']), cut.get('big_tone') or 'auto')
        bar += (f"<div class='head-side'><div class='num {cls}' data-fit='big'>{_esc(cut['big'])}</div>"
                f"<div class='lab' data-fit='label'>{_esc(cut.get('big_label'))}</div></div>")
    return f"<div class='head'><h1 data-fit='title'>{_esc(t)}</h1>{bar}</div>"


def _is_bigslot(cut: dict) -> bool:
    """히트맵 컷인가 — B안 슬롯 확대는 이 컷에만 적용한다.

    캡처가 붙으면 viz 가 'shot' 으로 바뀌므로 컷 키(hook/heat)로 가린다.
    캡처를 못 가져와 직접 그리는 날(viz='heat')도 같은 슬롯을 써야
    캡처 유무에 따라 히트맵 크기가 달라지지 않는다."""
    vz = (cut.get('viz') or {}).get('type')
    return cut.get('key') in ('hook', 'heat') and vz in ('heat', 'shot')


def _safe_for(cut: dict) -> dict:
    if _is_bigslot(cut):
        return HEAT_SAFE
    if (cut.get('viz') or {}).get('type') == 'multi':   # 2페이지 전폭 서식
        return dict(SAFE, left=36, right=1012)
    return SAFE


def html(cut: dict, idx: int, total: int, date: str) -> str:
    try:
        from datetime import date as _d
        _y,_m,_dd = (int(x) for x in str(date)[:10].split('-'))
        date = f"{date}({'월화수목금토일'[_d(_y,_m,_dd).weekday()]})"
    except Exception:
        pass
    """컷 하나 → 완결된 1080×1920 문서."""
    big = str(cut.get('big') or '')
    cls = _tone(big, cut.get('big_tone') or 'auto')
    # 그림이 주인공인 컷(히트맵)은 큰 숫자를 작게 — 지도가 화면을 차지해야 한다(2026-11-30 차니)
    vz = (cut.get('viz') or {}).get('type')
    sm = (' xs' if cut.get('big_xs') else ' sm' if (not re.search(r'\d', big)) or len(re.sub(r'[^0-9A-Za-z가-힣]', '', big)) > 5
          or vz in ('heat', 'leaders') else '')
    dots = ''.join(f"<i class='{'on' if i < idx else ''}'></i>" for i in range(total))
    duo = cut.get('duo') or None
    # 사이트 캡처를 쓰는 컷은 **큰 숫자를 겹쳐 쓰지 않는다** (2026-12-01).
    #   캡처 안에 이미 그 숫자가 있다. 헤더가 자리를 먹으면 캡처가 폭의 1/3로 쪼그라든다.
    #   2026-12-02: 컷① 도 캡처에 **코스피·코스닥 차트 카드**가 들어가므로 예외가 없어졌다.
    #   헤더를 비운 만큼 히트맵이 커진다(차니: "히트맵 훨씬 더 크게").
    # 제목 옆 지수 칩(ix)이 이미 코스피·코스닥을 보여 주면 아래 큰 숫자(hero duo)는
    # 같은 숫자의 중복이다 — 캡처를 못 가져와 직접 그리는 날에도 겹치지 않게 막는다
    # (2026-12-17 v6 실물: 칩 +2.3/+1.5% 아래에 같은 숫자가 또 크게 떴다).
    if vz == 'shot' or cut.get('big_side') or cut.get('ix'):
        big = ''
    if big and duo and duo.get('big'):
        # 사이트 '글로벌 마켓' 의 코스피·코스닥 박스처럼 **둘을 나란히**(2026-12-01 차니 ⑥).
        #   한 지수만 크게 띄우면 "코스닥은 왜 언급 없는데?" 가 된다.
        d2 = _tone(duo['big'], 'auto')
        hero = (f"<div class='hero duo' data-fit='big'>"
                f"<div class='ix'><div class='num duo {cls}'>{_esc(big)}</div>"
                f"<div class='lab'>{_esc(cut.get('big_label'))}</div></div>"
                f"<div class='ix'><div class='num duo {d2}'>{_esc(duo['big'])}</div>"
                f"<div class='lab'>{_esc(duo.get('lab') or '')}"
                f"{(' ' + duo['sub']) if duo.get('sub') else ''}</div></div></div>")
    else:
        hero = (f"<div class='hero'><div class='num {cls}{sm}' data-fit='big'>{_esc(big)}</div>"
                f"<div class='lab' data-fit='label'>{_esc(cut.get('big_label'))}</div></div>") if big else ''
    bigslot = _is_bigslot(cut)
    viz = dict(cut.get('viz') or {}, _bigslot=True) if bigslot else cut.get('viz')
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>cut{idx}</title>
<style>{CSS % dict(family=FAMILY, bsafe=BOTTOM_SAFE, foot=FOOT_H, ixw=IX_W, head=HEAD_H)}</style>{f'<style>:root{{--vz:{cut["_vz"]:.3f}}}</style>' if cut.get("_vz") else ""}</head><body class="{('shot ' if vz == 'shot' else '') + ('wide' if vz in ('heat', 'leaders', 'shot') else '') + (' full' if vz == 'multi' else '') + (' bigslot' if bigslot else '')}">
<div class="stage">
  <div class="top">{_logo()}<span class="brand">STOCK STUDIAN</span><span class="date">{_esc(date)}</span>
    <span class="dots">{dots}</span></div>
  {_head(cut)}
  {hero}
  <div class="viz">{_viz(viz)}</div>
  <div class="foot">
    {_footrow(cut)}
    <div class="sub" data-fit="sub">{_subtitle(cut.get('say'))}</div>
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
  /* 2026-12-15 — 가로는 안 보고 있었다. `--vz` 를 줄이는 데만 쓰던 동안에는 가로가 남기만
     했으니 티가 안 났는데, 키우는 쪽(_grow)을 넣자마자 상승 비율 막대의 **맨 오른쪽 막대가
     잘렸다**(864>640, 실측). `.viz` 는 overflow:hidden 이라 소리 없이 잘린다. */
  if (vz && vz.scrollWidth > vz.clientWidth + 1)
    out.push(`viz: 미니차트 가로 잘림 ${vz.scrollWidth}>${vz.clientWidth}`);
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


MAX_SHRINK = 6        # 이만큼 줄여도 안 되면 진짜 문제다 — 그때는 막는다


def _fit_page(pg, c: dict, i: int, n: int, date: str, write) -> list:
    """한 컷을 그리고 **넘치면 줄여서 다시** 그린다. 남은 문제를 돌려준다.

    2026-12-01 #36·#39: 높이를 px 로 맞춰 두면 그날 데이터에만 맞는다. 브라우저가 재는 값이
    유일한 사실이므로, 재고 → 줄이고 → 다시 잰다.

    줄이는 순서
      ① 컷④(leaders)는 **재료를 덜어 낸다** — 글자를 줄이는 것보다 낫다(덜 중요한 묶음부터).
      ② 그래도 넘치면, 그리고 다른 컷은 처음부터, `.viz` 를 조금씩 축소한다(`--vz`).
         #39: 미국판 컷②가 445>440 으로 5px 넘쳤는데 축소가 컷④에만 있어 영상이 통째로
         옛 v2(6초·2컷)로 떨어졌다. **손잡이는 모든 컷에 있어야 한다.**
    """
    is_lead = (c.get('viz') or {}).get('type') == 'leaders'   # 캡처 컷은 덜어 낼 재료가 없다
    base = dict(c)
    for k in range(MAX_SHRINK + 1):
        cc = base
        if k:
            drop = min(k, 3) if is_lead else 0
            vz = 0.96 ** max(k - (3 if is_lead else 0), 0)
            cc = dict(base, viz=dict(base.get('viz') or {}, drop=drop))
            if vz < 1:
                cc['_vz'] = vz
        f = write(html(cc, i, n, date))
        pg.goto(f.resolve().as_uri(), wait_until='load')
        pg.evaluate("() => document.fonts.ready")
        pg.evaluate("() => { document.getAnimations().forEach(a => a.finish());"
                    " return document.body.offsetHeight; }")      # 모션 끝난 화면에서 검사
        safe = _safe_for(c)
        bad = pg.evaluate(_AUDIT_JS % json.dumps(safe))
        if not bad:
            if k == 0 and not base.get('_vz'):
                _grow(pg, base, i, n, date, write)
            return []
        if k == MAX_SHRINK:
            return bad
        print(f"  컷{i} 넘침 — 줄여서 다시 그린다({k + 1}/{MAX_SHRINK}): {bad[0]}", flush=True)
    return []


# `.viz` 안에서 그림이 실제로 쓰는 세로 비율. 1.0 이면 꽉 찬 것.
_USED_JS = """() => {
  const v = document.querySelector('.viz');
  if (!v || !v.clientHeight) return 1;
  const ch = [...v.children].filter(e => e.getBoundingClientRect().height > 0);
  if (!ch.length) return 1;
  const top = Math.min(...ch.map(e => e.getBoundingClientRect().top));
  const bot = Math.max(...ch.map(e => e.getBoundingClientRect().bottom));
  return (bot - top) / v.getBoundingClientRect().height;
}"""
GROW_MAX = 1.35          # 이보다 키우면 선·글자가 다른 컷과 눈에 띄게 달라 보인다


def _grow(pg, base: dict, i: int, n: int, date: str, write) -> None:
    """그림이 자리를 많이 비우면 **키워서** 다시 그린다 (2026-12-15 차니 5p).

    `--vz` 는 여태 줄이는 쪽으로만 썼다. 그래서 재료가 적은 컷(규칙 게이지 두 줄)은
    가운데에 작게 떠 있고 위아래가 하얗게 남았다 — 차니 5페이지 "지금은 답 없다 그냥".
    같은 손잡이를 반대로도 쓴다. 키운 뒤 검사에 걸리면 그냥 원래대로 둔다(되돌려 그린다).
    """
    try:
        used = float(pg.evaluate(_USED_JS))
    except Exception:
        return
    if not (0 < used < 0.80):        # 이미 어지간히 차 있으면 손대지 않는다
        return
    for vz in (min(GROW_MAX, 0.95 / used), 1.18, 1.08):
        if vz <= 1.02:
            continue
        f = write(html(dict(base, _vz=round(vz, 3)), i, n, date))
        pg.goto(f.resolve().as_uri(), wait_until='load')
        pg.evaluate("() => document.fonts.ready")
        pg.evaluate("() => { document.getAnimations().forEach(a => a.finish());"
                    " return document.body.offsetHeight; }")
        if not pg.evaluate(_AUDIT_JS % json.dumps(_safe_for(base))):
            print(f'  컷{i} 그림이 자리의 {used:.0%}만 썼다 — {vz:.2f}배로 키운다', flush=True)
            return
    f = write(html(base, i, n, date))          # 다 걸렸다 — 원래 화면으로 되돌린다
    pg.goto(f.resolve().as_uri(), wait_until='load')
    pg.evaluate("() => document.fonts.ready")
    pg.evaluate("() => { document.getAnimations().forEach(a => a.finish()); return document.body.offsetHeight; }")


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
            def _w(h, _f=out_dir / f'cut{i:02d}.html'):
                _f.write_text(h, encoding='utf-8')
                return _f
            bad = _fit_page(pg, c, i, n, date, _w)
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
            def _w(h, _f=tmp / f'a{i:02d}.html'):
                _f.write_text(h, encoding='utf-8')
                return _f
            out += [f'컷{i}({c.get("key")}) {x}' for x in _fit_page(pg, c, i, n, date, _w)]
        b.close()
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    from . import script as SC
    kind = next((a for a in sys.argv[1:] if a in ('kr', 'daily')), 'kr')
    out = Path(next((a for a in sys.argv[1:] if a.startswith('/') or a.startswith('.')), 'social/out/card9'))
    s = SC.build(kind=kind)
    cuts = [dict(key=c.key, title=c.title, say=c.say, big=c.big, big_label=c.big_label,
                 big_tone=c.big_tone, note=c.note, duo=c.duo, viz=c.viz, big_xs=c.big_xs, big_side=c.big_side) for c in s.cuts]
    made = shoot(cuts, out, s.date, frames='--frames' in sys.argv)
    print(f'{len(made)}장 → {out}')
    for p, _, i in made:
        if p.name.count('_') == 0:
            print(' ', p)
