"""대시보드 화면 캡처 — 포토카드·숏츠 배경의 원천.

Streamlit Cloud 는 래퍼 페이지 안에 iframe 으로 앱을 띄우므로 래퍼가 아니라 iframe 주소(`/~/+/`)를 직접 연다.

사용:
  python -m social.shot cards                 → 🏠 종합 탭 카드 전부 (social/out/card_*.png)
  python -m social.shot cards breadth flow    → 지정한 카드만
  python -m social.shot cards --mobile        → 세로(1080×1920) — 숏츠 배경용
  python -m social.shot list                  → 지금 화면에 있는 카드 제목을 찍어 본다(선택자 디버깅)
  python -m social.shot top SOXX              → 종목 분석 상단
  python -m social.shot cycle SOXX            → 사이클·낙폭 섹션

2026-11-22 고장 수리
  `_page` 가 `text=종목명 또는 코드` 가 **보일 때까지** 기다렸는데, 11-16 '검색 줄 38px 정렬'
  작업에서 그 라벨이 `label_visibility="collapsed"` 가 됐다(dashboard.py:6137 · ui_cycle.py:31).
  DOM 에는 있지만 숨어 있어 영원히 visible 이 되지 않고 2분 뒤 타임아웃으로 죽었다.
  마지막 성공 캡처가 11-15 다.
  → 라벨 대신 **① Streamlit 실행 표시가 사라졌는지 ② 호출자가 원하는 요소가 떴는지** 를 본다.
     라벨은 `label_visibility` 로 언제든 숨겨질 수 있으므로 다시는 기준으로 쓰지 않는다.
"""
import os
import re
import sys
import time
from pathlib import Path

import config

APP = config.DASHBOARD_URL.rstrip('/') + '/~/+/'
OUT = Path('social/out')

# 카드 키 → 그 카드 <h5> 제목에 들어 있는 글자. ui_home.py 가 <div class='hm-box'><h5>제목</h5> 로 그린다.
#   제목은 사람이 읽는 문구라 label_visibility 같은 것에 숨지 않는다.
CARDS = {
    # 2026-12-22 — '오른 종목 비율' 박스가 추이 카드(ui_home.charts)로 합쳐졌다.
    'breadth':       '상승 종목 비율',
    'flow':          '투자자별 순매수',     # 2026-12-22 옛 '수급 — 투자자별 매매'
    # 2026-11-23 화면에서 '강한/약한' → '강세/약세' 로 개명했는데 여기를 안 고쳐
    #   다음 캡처에서 두 장이 통째로 빠졌다. 화면 문구를 바꾸면 이 표도 같이 본다.
    # 2026-12-16 — 사이트에서 강세·약세 업종이 **한 상자**로 합쳐졌다(ui_home '업종 등락').
    'sector':        '업종 등락',
    'theme':         '테마 등락',
    'newhigh':       '52주 신고가',
    # 2026-12-22 — 상승 상위·하락 상위가 '특징주' 한 상자(상승 4 · 하락 4)로 합쳐졌다. 미국의 '돈이 몰린 종목' 칸은
    #   없어지고 거래대금 꼬리표로 남았다. 화면 문구를 바꾸면 이 표도 같이 본다(안 고치면 조용히 '없음').
    'bigcap':        '특징주',
}
# 카드가 아니라 구역 단위로 잡는 것
REGIONS = {
    'global':  ('.hm-grid', 0),      # 글로벌 마켓 14칸 (첫 번째 그리드)
    'heatmap': ('.st-key-home_hm .js-plotly-plot, [data-testid="stExpander"]:has-text("업종 히트맵") .js-plotly-plot', 0),   # 2026-12-22 접기 폐지(뒤쪽은 옛 화면)
                   # 2026-11-28 히트맵이 위로 옮겨 '마지막 plotly'가 아니다
    # 2026-11-24 — 숏츠 마지막 컷('내 규칙')에 카드가 없어 빈 화면이 나갔다.
    #   ui_home.gate() 가 그리는 상단 배지가 그 자리다(div.hm-hero · '이번 주 시장 신호').
    'rule':    ('.hm-hero', 0),
    'today':   ('.hm-four', 0),      # 오늘의 시장 네 칸(업종 · 신고가 · 테마 · 특징주)
}
# 2026-11-25 글자로 찾는 구역 — 시황 '이미지+문장' 카드뉴스용. ui_home 이 st.html 로 <div class='hm'> 안에 그린다.
REGION_TEXT = {
    'pulse': ('div.hm', '시장 추세 판정'),        # 오닐 4개 지수 카드
    'trend': ('.hm-card', '상승 종목 비율'),      # 고른 시장의 상승 종목 비율
    'week52': ('.hm-card', '신고가 · 신저가'),    # 2026-12-22 plotly → 카드 한 장(옛 클립은 사라진 글자를 끝으로 찾았다)
    # 2026-12-02 차니: 쇼츠 컷① 에 코스피·코스닥 **차트 카드**를 넣는다(사이트 글로벌 마켓의 그 박스).
    #   `.hm-card` 가 지수 한 칸이다(ui_home.py:64). 두 장을 따로 찍어 나란히 붙인다.
    'ix_kr': ('.hm-card', '코스피'),
    'ix_kq': ('.hm-card', '코스닥'),
    # 2026-12-04 #70 실물 — **미국판 제목 옆에 코스피·코스닥 카드가 붙었다.** 지수 카드 키를
    #   한국으로 고정해 둔 탓이다. 미국 화면의 글로벌 마켓에는 S&P500·나스닥 카드가 있다.
    'ix_sp': ('.hm-card', 'S&P500'),
    'ix_nq': ('.hm-card', '나스닥'),
    # 2026-12-02 #48 — 상승 종목 비율도 `_trend_card` 가 그리는 **`.hm-card` 한 칸**이다
    #   (ui_home.py:686). 글자 사이를 자르지 말고 카드를 통째로 집는다.
    'trend_kr': ('.hm-card', '한국 상승 종목 비율'),
    # 2026-12-02 #53 실물 — **미국판 쇼츠에 한국 상승 비율 차트가 들어갔다.** 같은 페이지에
    #   한·미 카드가 나란히 있어서 키를 한국으로 고정해 둔 탓이다. 시장별로 다른 키를 쓴다.
    'trend_us': ('.hm-card', '미국 상승 종목 비율'),
}
# 2026-11-25 두 글자 사이를 통째로 — 머리(st.html)와 차트(plotly)가 따로 그려지는 구역.
#   (위 글자, 아래 글자, 아래 여백 px). 차니: "실컷 만들어둔 이것들은 왜 활용 안 해?"
REGION_CLIP = {
    # 2026-12-02 #48 실물 — 여기 있던 `trend_kr`·`today_a`·`today_b` 는 **넓게(700px) 찍었다가
    #   전부 깨졌다.** 570px 이 넘으면 `.hm-two`·`st.columns` 가 2열이 되는데, 클립의 위/아래
    #   글자가 **같은 줄에 나란히** 놓여 높이 2px 짜리 빈 띠가 찍혔다(2페이지가 백지였다).
    #   → 세로로 겹치는 폰 폭에서만 클립을 쓴다. 8칸은 카드 단위로 따로 찍어 `shots._stack` 이 쌓는다.
    # 2026-12-22 — 남아 있던 today·week52 도 요소 단위로 옮겼다(위 REGIONS · REGION_TEXT). 지금은 비어 있다.
}


def _clip_between(p, top_txt, bot_txt, pad_bottom, out: Path, width=1300):
    top = p.get_by_text(top_txt, exact=False).first
    bot = p.get_by_text(bot_txt, exact=False).last
    top.scroll_into_view_if_needed(timeout=30_000)
    a, b = top.bounding_box(), bot.bounding_box()
    if not a or not b:
        raise RuntimeError('위치 없음')
    # 2026-11-26 차니: '52주 캡처에 위쪽 다른 게 들어감' — 위 여백 40 → 6(머리 줄만)
    y0 = max(a['y'] - (40 if top_txt.startswith('지수 아래') else 6), 0)
    y1 = b['y'] + b['height'] + pad_bottom
    # 2026-12-02 #48 — **납작하면 실패로 친다.** 넓은 뷰포트에서 위/아래 글자가 2열로 나란히
    #   놓이면 높이 2px 짜리 빈 띠가 나오는데, 그게 그대로 쇼츠 한 페이지로 나갔다.
    #   빈 띠를 내보내느니 그 컷만 직접 그리는 쪽이 낫다.
    if y1 - y0 < width * 0.12:
        raise RuntimeError(f'구역이 너무 납작하다({int(y1 - y0)}px) — 2열로 그려졌을 수 있다')
    out.parent.mkdir(parents=True, exist_ok=True)
    p.screenshot(path=str(out), clip={'x': 0, 'y': y0, 'width': width, 'height': y1 - y0}, full_page=True)
    return out


def _switch_market(p, mkt):
    """종합 탭 '오늘의 시장'의 🇰🇷/🇺🇸 토글. 미국 리포트는 미국 화면을 찍는다."""
    lab = '🇺🇸 미국' if mkt == 'US' else '🇰🇷 한국'
    btn = p.get_by_text(lab, exact=True).first
    if btn.count():
        btn.click()
        _settle(p, min_wait=6)



def _settle(p, timeout=180_000, min_wait=8):
    """Streamlit 이 다 그릴 때까지.

    ⚠️ 2026-11-22: 처음엔 '실행 표시(stStatusWidget)가 사라지면 끝' 으로 판정했는데,
    그 위젯은 **처음부터 안 뜰 때가 있다**(캐시된 페이지). count()==0 으로 즉시 빠져나와
    4초만 기다렸고, 그 시점엔 카드가 0개였다(실측: +4초 0개 → +10초 9개).
    '없음'을 '끝났음'으로 읽은 것이다. → 본문 길이가 **더 이상 늘지 않을 때까지** 기다린다.
    """
    p.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=timeout)
    end, last, stable = time.time() + timeout / 1000, -1, 0
    t0 = time.time()
    while time.time() < end:
        time.sleep(1.5)
        try:
            n = len(p.inner_text('body'))
        except Exception:
            continue
        stable = stable + 1 if n == last else 0
        last = n
        if stable >= 3 and time.time() - t0 >= min_wait:   # 3회 연속 그대로 + 최소 대기
            break
    time.sleep(3)          # plotly·폰트 렌더 여유


def _page(pw, url, width=1300, height=1100, mobile=False, ready=None, dsf=2):
    # 2026-12-07 — 맨 `pw.chromium.launch()` 는 playwright 가 **자기 번들 브라우저**만 본다.
    #   컨테이너(그리고 playwright 를 올린 PC)에서는 그 경로가 비어 있어 캡처가 통째로 죽었다.
    #   card9 는 같은 문제를 이미 풀어 뒀다 — 실패하면 미리 깔린 크로미움으로 되넘어간다.
    from .card9 import _launch
    b = _launch(pw)
    kw = dict(viewport={'width': width, 'height': height}, device_scale_factor=dsf, locale='ko-KR')
    if mobile:             # 모바일 UA 를 줘야 대시보드가 IS_MOBILE 분기로 세로 레이아웃을 그린다
        kw['user_agent'] = ('Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 '
                            '(KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36')
        kw['is_mobile'] = True
        kw['has_touch'] = True
    ctx = b.new_context(**kw)
    p = ctx.new_page()
    p.goto(url, wait_until='domcontentloaded', timeout=120_000)
    _settle(p)
    if ready:
        p.wait_for_selector(ready, timeout=120_000)
        time.sleep(2)
    return b, p


# 캡처 글자 배율 (2026-12-02 차니 3: "모바일 쇼츠 화면에서 너무 작다").
#   폰 폭 캡처를 9:16 카드 폭(900px)에 맞추면 글자가 작아진다. 사이트 CSS 는 px 고정이라
#   뷰포트를 넓히면 글자가 **더** 작아진다 — 반대로 `zoom` 으로 키운다.
#   카드가 그만큼 길어지므로 한 컷에 들어가는 카드 수는 줄어든다(shots._stack 이 알아서 줄인다).
#   그게 맞는 교환이다 — 8개를 못 읽게 넣느니 4개를 읽히게 넣는다.
ZOOM = float(os.environ.get('SHOT_ZOOM', '1.22'))


def _zoom(p, z: float = None):
    """사이트 카드(.hm)와 히트맵을 통째로 확대. 실패해도 캡처는 계속한다."""
    z = ZOOM if z is None else z
    if z == 1.0:
        return
    try:
        p.evaluate("""(z) => {
          for (const el of document.querySelectorAll('.hm, .hm-hero')) el.style.zoom = z;
        }""", z)
        time.sleep(2)      # 다시 그릴 여유(plotly 포함)
    except Exception as e:
        print(f'[글자 키우기 실패 — 원래 크기로] {type(e).__name__}: {e}', file=sys.stderr)


def _save(loc, out: Path, pad=10):
    """요소 하나를 파일로. locator.screenshot 이 스크롤·클리핑을 알아서 한다."""
    loc.scroll_into_view_if_needed(timeout=30_000)
    time.sleep(1)
    out.parent.mkdir(parents=True, exist_ok=True)
    loc.screenshot(path=str(out))
    return out


# 화면에서 **직접 읽어 오는** 값 — 쇼츠 음성이 화면과 어긋나지 않게 (2026-12-02 차니 1).
#   #51 에서 음성은 "테마는 2026 하반기 신규상장이 앞섰습니다" 라고 했는데 화면의 강세 테마
#   카드에는 고체산화물 연료전지·요소수·페라이트만 있었다. 둘 다 `themes_top` 을 읽지만
#   **읽는 시점이 다르다**(리포트 재료는 새로 뽑고, 사이트는 배포된 산출물을 본다).
#   필드 이름을 맞추는 걸로는 못 막는다 — 같은 DOM 에서 읽어야 100% 같다.
READ_BOX = {
    #        (카드 제목, 묶음)  — 묶음은 카드 안 '강세'/'약세' 머리말. None 이면 묶음이 없는 카드.
    'theme':      ('테마 등락', '강세'),
    'sector_up':  ('업종 등락', '강세'),
    'sector_dn':  ('업종 등락', '약세'),
    'gainer':     ('특징주', '상승'),
    # 2026-12-02 — 컷③ 음성이 "오늘 돈이 몰린 업종이 뚜렷했습니다" 라는 **군말**로 나갔다.
    #   화면에는 외국인 순매수 금액이 또렷이 있는데 재료 쪽 flow_today 가 비어 있어서다.
    #   화면에 있는 숫자를 화면에서 읽어 쓴다 — 그게 이 파일이 존재하는 이유다.
    'flow':       ('투자자별 순매수', None),
}
#   ⭐ 2026-12-16 — 전에는 `코스피 외국인 +7,828억` 을 찾았다. 그 문구는 수급 카드 개편으로
#   **닫힌 <details> 안으로 들어갔고**, 닫힌 details 의 글자는 `inner_text()` 에 나오지 않는다.
#   그래서 flow_fgn 이 조용히 사라져, 카드는 '-2.7조' 인데 자막은 '2.8조원' 이라고 말했다(실측).
#   이제 차트 줄(`외국인 / 막대 / -2.7조`, 코스피+코스닥 합산 당일)을 읽는다 — 화면에 **크게
#   찍힌 바로 그 숫자**라 자막과 어긋날 수가 없다. 소수점(`-2.7조`)이 붙는다.
_FLOW = re.compile(r'외국인\s*([+-][\d,]+(?:\.\d+)?)\s*(억|조)')
#   ⭐ 2026-12-16 — 기관도 같이 읽는다. 전에는 외국인만 읽어서 `shots.reconcile` 이 외국인만
#   화면 값으로 덮었고, 기관은 재료(스냅샷) 값이 그대로 남았다. 그래서 컷③ 한 장 안에서
#   카드는 `기관 +1,444억`(화면) · 아래 캡션은 `기관 +2,154억`(스냅샷) 이라고 말했다(실측).
#   한 화면에 두 출처가 섞이면 보는 사람에겐 둘 중 하나가 틀린 것이다.
_FLOW_INST = re.compile(r'기관\s*([+-][\d,]+(?:\.\d+)?)\s*(억|조)')
_FLOW_RETL = re.compile(r'개인\s*([+-][\d,]+(?:\.\d+)?)\s*(억|조)')


def _amt(m) -> float:
    """정규식 짝 → 억원."""
    return float(m.group(1).replace(',', '')) * (1e4 if m.group(2) == '조' else 1)
#   집계 카드(업종·테마·상승 상위)의 줄을 **구조로** 읽는다. 한 줄을 통째로 정규식에 넣으면
#   보조문구가 이름에 섞인다 — 2026-12-16 실측 '전자결제 10/12종 상승 · 쿠콘·갤럭시아머니트리'.
#   (옛 정리 정규식은 `\d+종` 만 떼어 `10/12종` 을 못 잡았다.)
#   줄 모양은 `_sec_rows` · `_rank_box` 가 같다: <span>이름 <em>보조</em></span><span>±N%</span>.
_ROWS_JS = r"""el => {
  let grp = '';
  const out = [];
  for (const ch of el.querySelectorAll('.hm-sep, .hm-row, details.hm-det')) {   // 종목 2열(.hm-rk2) 안쪽까지
    if (ch.classList.contains('hm-sep')) { grp = ch.textContent.trim(); continue; }
    const r = ch.matches('details.hm-det') ? ch.querySelector(':scope > summary')
            : (ch.classList.contains('hm-row') ? ch : null);
    if (!r) continue;
    const sps = [...r.querySelectorAll(':scope > span')];
    if (sps.length < 2) continue;
    const c = sps[0].cloneNode(true);
    c.querySelectorAll('em, i').forEach(x => x.remove());
    const m = (sps[sps.length - 1].textContent || '').match(/([+-]\d+(?:\.\d+)?)%/);
    if (m) out.push({grp: grp, name: c.textContent.replace(/[\s\u00a0\u00b7\u25b6]+$/, '').trim(),
                     ret: parseFloat(m[1])});
  }
  return out;
}"""


def read_facts(p) -> dict:
    """지금 화면의 카드에서 1위 이름·등락률을 읽는다. 못 읽은 항목은 빠진다."""
    out, rows = {}, {}
    for key, (title, grp) in READ_BOX.items():
        try:
            loc = p.locator('div.hm-box').filter(has_text=title).first
            if not loc.count():
                continue
            if key == 'flow':
                txt = loc.inner_text(timeout=5_000)
                m = _FLOW.search(txt)
                if m:
                    out['flow_fgn'] = ('외국인', _amt(m))        # 단위: 억원
                mi = _FLOW_INST.search(txt)
                if mi:
                    out['flow_inst'] = ('기관', _amt(mi))        # 단위: 억원
                mr = _FLOW_RETL.search(txt)
                if mr:
                    out['flow_retl'] = ('개인', _amt(mr))        # 단위: 억원
                continue
            if title not in rows:
                rows[title] = loc.evaluate(_ROWS_JS)
            #   ⚠️ 2026-12-16 — 강세·약세가 **한 카드**로 합쳐졌다. 묶음을 보지 않으면
            #   sector_dn 이 카드 첫 줄(= 강세 1위)을 집어, 약세 업종 자리에 '정밀기기 +4.5%'
            #   가 들어간다(실측). 묶음이 비어 있으면 묶음 없는 카드이므로 그대로 쓴다.
            hit = [r for r in rows[title] if (not grp) or r['grp'] == grp]
            if hit:
                out[key] = (hit[0]['name'], float(hit[0]['ret']))
        except Exception as e:
            print(f'[화면 읽기 실패 {key}] {type(e).__name__}: {e}', file=sys.stderr)
    return out


def list_cards(mobile=False) -> list:
    """지금 화면에 실제로 있는 카드 제목을 돌려준다. 선택자가 안 맞을 때 먼저 이걸 본다."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b, p = _page(pw, APP, **({'width': 1080, 'height': 1920, 'mobile': True} if mobile else {}))
        got = []
        box = p.locator('div.hm-box')
        for i in range(box.count()):
            try:
                got.append(box.nth(i).locator('h5').inner_text(timeout=3_000).strip())
            except Exception:
                got.append('(제목 없음)')
        extra = {k: p.locator(s).count() for k, (s, _) in REGIONS.items()}
        b.close()
        return got, extra


# 히트맵만 폰 폭으로 따로 찍는다(2026-12-18 A/B 실측 — 폰 폭 398 CSS px·dsf 4 에서
#   종목명·업종명이 읽혔다). 600px 캡처(report_album·social/auto)는 글로벌 마켓 3열·
#   오늘의 시장 2×4 반응형 레이아웃을 의도한 폭이라, 뷰포트 전체를 폰 폭으로 바꾸면
#   히트맵 외 다른 컷이 깨진다. 그래서 생산 캡처(width=600 앨범 · mobile 쇼츠)에서
#   'heatmap' 키만 분리해 모바일 UA(IS_MOBILE 분기 — 쇼츠 폰 폭 캡처가 이미 쓰는
#   경로)로 다시 찍고, 나머지 키는 기존 폭·dsf 그대로 한 페이지에서 찍는다.
#   한국·미국 모두 같은 방식이다(mkt 를 그대로 넘기므로 미국판은 ?home=US 화면).
HEATMAP_PHONE_WIDTH = 398
HEATMAP_PHONE_DSF = 4


def _capture_size(mobile=False, width: int = None, dsf: int = None) -> dict:
    """캡처 뷰포트. 기존 호출(width=600·mobile 단독·기본)의 값은 종전과 같다."""
    size = ({'width': 430, 'height': 9000, 'mobile': True, 'dsf': 3} if mobile
            else {'width': 1300, 'height': 6000})
    if width:   # 2026-11-28 쇼츠 = 600px(2배) — 글로벌 마켓 3열·오늘의 시장 2×4 가 사이트 반응형 그대로 나온다
        size = {'width': width, 'height': 9000, 'dsf': dsf or 2}
        if mobile:   # 폰 폭 히트맵 전용 — 폭을 지정해도 모바일 UA 분기는 유지한다
            size['mobile'] = True
    return size


def _date_text(expect: str, mkt: str = 'KR'):
    """화면의 기준 날짜 줄('한국 12-22 · 미국 12-21 종가 기준')에서 그 시장의 날짜 (2026-12-22 — 전에는 연도까지 적혀 있었다)."""
    return re.compile(('미국' if mkt == 'US' else '한국') + r' ' + re.escape(str(expect)[5:10]) + r'\b.*종가 기준')


def shot_cards(keys=None, mobile=False, out_dir: Path = OUT, mkt: str = 'KR', expect: str = None,
               width: int = None, seen: dict = None, dsf: int = None,
               _heatmap_separate: bool = True) -> dict:
    """🏠 종합 탭 카드를 키별 PNG 로. 돌려주는 값 {키: 경로} — 못 찾은 키는 빠진다.

    `seen` 을 주면 **화면에서 읽은 값**(강세 테마·업종 1위 …)을 거기에 채워 준다.
    쇼츠 음성이 화면과 어긋나지 않게 하려는 것이다 — `read_facts` 의 주석을 볼 것.
    """
    seen = {} if seen is None else seen
    want = list(keys) if keys else list(CARDS) + list(REGIONS) + list(REGION_TEXT)
    if (_heatmap_separate and 'heatmap' in want and (width or mobile)
            and not (mobile and width == HEATMAP_PHONE_WIDTH and dsf == HEATMAP_PHONE_DSF)):
        # 히트맵만 폰 폭+고해상도로 분리. 나머지 키는 기존 캡처(600px 또는 폰 폭 430) 그대로다.
        rest = [k for k in want if k != 'heatmap']
        done = (shot_cards(rest, mobile=mobile, out_dir=out_dir, mkt=mkt, expect=expect,
                           width=width, seen=seen, dsf=dsf, _heatmap_separate=False)
                if rest else {})
        try:
            heat = shot_cards(['heatmap'], mobile=True, out_dir=out_dir, mkt=mkt,
                              expect=expect, width=HEATMAP_PHONE_WIDTH,
                              seen=seen if not rest else {}, dsf=HEATMAP_PHONE_DSF,
                              _heatmap_separate=False)
            if 'heatmap' not in heat:   # 페이지는 떴는데 요소만 없는 경우도 종전 방식으로
                raise RuntimeError('폰 폭 화면에서 히트맵 요소를 못 찾음')
        except Exception as e:
            # 폰 폭 캡처가 죽어도 앨범에서 히트맵 한 장이 통째로 빠지면 안 된다 —
            # 종전 방식(기존 폭)으로 되돌려 찍는다.
            print(f'[히트맵 폰 폭 캡처 실패 → 기존 폭으로] {type(e).__name__}: {e}',
                  file=sys.stderr)
            heat = shot_cards(['heatmap'], mobile=mobile, out_dir=out_dir, mkt=mkt,
                              expect=expect, width=width, seen={}, dsf=dsf,
                              _heatmap_separate=False)
        done.update(heat)
        return done
    from playwright.sync_api import sync_playwright
    done, miss = {}, []
    with sync_playwright() as pw:
        # ⚠️ 뷰포트를 아주 길게 잡는다(2026-11-22). 짧은 뷰포트에서는 요소를 스크롤해 찍는데,
        #    Streamlit 의 고정 헤더가 요소 윗부분을 덮어 **글로벌 마켓 첫 줄의 지수명과 종가가
        #    통째로 잘렸다**(−3.70% 만 남고 'S&P500 6,910.39' 가 사라짐).
        #    전부 화면 안에 들어오게 해 두면 스크롤이 필요 없어 잘릴 일이 없다. shot_cycle 과 같은 수법.
        # 2026-11-24 — 모바일 폭을 1080 → 430 CSS px(진짜 폰 폭)으로. 1080 은 태블릿에 가까워
        #   규칙 배지가 가로 4:1 배너로 그려졌고, 9:16 프레임에 넣으면 세로 260px 로 줄어
        #   폰에서 글자를 못 읽었다. 430 이면 카드가 세로로 접혀 9:16 에 맞는다.
        #   해상도는 device_scale_factor 로 보충한다(430×3 = 1290px 출력).
        size = _capture_size(mobile=mobile, width=width, dsf=dsf)
        # 카드 하나라도 떠야 의미가 있다
        # 2026-11-26 미국 화면은 주소로 연다(?home=US) — 토글 버튼 클릭이 실패해 미국판에 한국 화면이 찍혔다
        b, p = _page(pw, APP + ('?home=US' if mkt == 'US' else ''), ready='div.hm-box', **size)
        tag = 'm' if mobile else 'w'
        # 화면 값은 **확대 전에** 읽는다(글자만 커질 뿐 내용은 같지만, 읽기 실패 위험을 줄인다)
        seen.update(read_facts(p))
        _zoom(p)
        if expect:
            # 2026-11-26 사이트가 새 결과를 아직 안 읽었으면(배포 직후) 어제 화면을 찍게 된다 —
            #   오늘 날짜가 보일 때까지 다시 연다.
            # 2026-12-07 — 전에는 **45초를 통째로 자고** 새로고침했다. 사이트가 20초 만에
            #   올라와도 45초를 다 기다렸다. 미국판은 리포트 직후(06:11 KST)에 돌아 거의 항상
            #   이 구간에 걸리므로 체감이 여기서 갈린다. 총 인내심(3분)은 그대로 두고
            #   **8초마다 들여다본다** — 준비되면 바로 간다.
            budget, step, waited, tries = 180, 8, 0, 0
            want_dt = _date_text(expect, mkt)
            while not p.get_by_text(want_dt).count():
                if waited >= budget:
                    b.close()
                    raise RuntimeError(f'사이트가 {expect} 자료를 {budget}초 동안 안 보여 준다 — 캡처 안 함')
                p.wait_for_timeout(step * 1000)
                waited += step
                if waited % 45 == 0:       # 45초마다 한 번만 새로고침(매번 다시 열면 더 느려진다)
                    tries += 1
                    print(f'[shot] 화면에 {expect} 없음 → 새로고침({tries}) · {waited}초 경과', flush=True)
                    p.reload()
                    _settle(p)
            if waited:
                print(f'[shot] 사이트가 {expect} 를 보여 주기까지 {waited}초 기다렸다', flush=True)
        p.add_style_tag(content='.hm-zm{display:none!important}'      # 차트 '확대' 버튼은 그림에 넣지 않는다(2026-12-22)
                              '.st-key-home_hm [data-testid="stPlotlyChart"]{margin-top:0!important;clip-path:none!important}')   # 화면이 가린 윗부분이 빈 띠로 찍힌다
        for k in want:
            try:
                if k in REGION_CLIP:
                    a, z, pad = REGION_CLIP[k]
                    done[k] = _clip_between(p, a, z, pad, out_dir / f'card_{tag}_{k}.png', width=size['width'])
                    continue
                if k in REGION_TEXT:
                    sel, txt = REGION_TEXT[k]
                    loc = p.locator(sel).filter(has_text=txt).last   # 가장 안쪽(마지막) — 바깥 래퍼가 같이 걸리지 않게
                    if loc.count() == 0:
                        miss.append(f'{k}("{txt}" 없음)')
                        continue
                elif k in REGIONS:
                    sel, idx = REGIONS[k]
                    loc = p.locator(sel)
                    n = loc.count()
                    if n == 0:
                        miss.append(f'{k}(요소 0개)')
                        continue
                    loc = loc.nth(idx if idx >= 0 else n + idx)
                else:
                    loc = p.locator('div.hm-box').filter(has_text=CARDS[k]).first
                    if loc.count() == 0:
                        miss.append(f'{k}("{CARDS[k]}" 없음)')
                        continue
                done[k] = _save(loc, out_dir / f'card_{tag}_{k}.png')
            except Exception as e:
                miss.append(f'{k}({type(e).__name__})')
        if miss:                                   # 실패해도 전체 화면은 남긴다 — 왜 못 찾았는지 눈으로 본다
            out_dir.mkdir(parents=True, exist_ok=True)
            p.screenshot(path=str(out_dir / f'card_{tag}_FAIL_fullpage.png'), full_page=True)
        b.close()
    if miss:
        print('못 찾음:', ', '.join(miss), f'(전체 화면은 {out_dir}/card_*_FAIL_fullpage.png)', file=sys.stderr)
    return done


def shot_top(sym: str, out: Path) -> Path:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        # 라벨이 아니라 **입력창 자체**를 기다린다. label_visibility 와 무관하다.
        b, p = _page(pw, f'{APP}?sym={sym}', ready='input[aria-label*="종목명"], [data-testid="stTextInput"] input')
        p.screenshot(path=str(out), clip={'x': 0, 'y': 0, 'width': 1300, 'height': 1100})
        b.close()
    return out


def shot_cycle(sym: str, out: Path) -> Path:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        # Streamlit 은 window 가 아니라 내부 컨테이너가 스크롤된다 → 뷰포트를 길게 잡아 전부 보이게 하고 좌표로 자른다
        # (중간에 viewport 를 바꾸면 Streamlit 이 전부 다시 그려서 요소 핸들이 떨어져 나간다)
        b, p = _page(pw, f'{APP}?sym={sym}', height=9000,
                     ready='input[aria-label*="종목명"], [data-testid="stTextInput"] input')

        def _box(needle):
            loc = p.locator(f'text={needle}')
            for k in range(loc.count()):
                bb = loc.nth(k).bounding_box()
                if bb and bb['width'] > 0:
                    return bb
            return None

        log = []
        for bt in p.get_by_role('button', name='히스토리').all():
            try:
                bt.scroll_into_view_if_needed(timeout=5_000)
                bt.click(timeout=5_000)
                p.wait_for_selector('text=사이클·낙폭', timeout=20_000)
            except Exception as e:
                log.append(f'skip: {type(e).__name__}')
                continue
            time.sleep(6)
            hb, ub = _box('사이클·낙폭'), _box('상승 구간 (저점 → 고점)')
            log.append(f'hb={hb} ub={ub}')
            if hb:
                y0 = max(0, hb['y'] - 16)
                y1 = (ub['y'] - 8) if ub else hb['y'] + 900
                p.screenshot(path=str(out), clip={'x': 0, 'y': y0, 'width': 1300, 'height': max(400, y1 - y0)})
                b.close()
                return out
        p.screenshot(path=str(out.with_name(out.stem + '_fail.png')))
        b.close()
        raise RuntimeError('사이클 섹션 캡처 실패: ' + ' | '.join(log))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    argv = [a for a in sys.argv[1:] if a != '--mobile']
    mob = '--mobile' in sys.argv
    cmd = (argv[0] if argv else 'cards').lower()
    OUT.mkdir(parents=True, exist_ok=True)

    if cmd == 'list':
        titles, extra = list_cards(mobile=mob)
        print(f'hm-box {len(titles)}개:')
        for t in titles:
            print('  -', t)
        print('구역:', extra)
    elif cmd == 'cards':
        got = shot_cards(argv[1:] or None, mobile=mob)
        for k, v in got.items():
            print(f'{k:14s} {v}')
        print(f'— {len(got)}장')
        sys.exit(0 if got else 1)
    elif cmd == 'top':
        print(shot_top((argv[1] if len(argv) > 1 else 'SOXX').upper(), OUT / 'shot_top.png'))
    elif cmd == 'cycle':
        s = (argv[1] if len(argv) > 1 else 'SOXX').upper()
        print(shot_cycle(s, OUT / f'shot_{s.lower()}_cycle.png'))
    else:
        print(__doc__)
        sys.exit(2)
