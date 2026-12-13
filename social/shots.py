# -*- coding: utf-8 -*-
"""쇼츠 컷에 쓸 **사이트 화면 캡처** (2026-12-01 차니).

왜 이 파일이 생겼나
  쇼츠가 대시보드의 히트맵·막대·칩을 HTML 로 **다시 그리고** 있었다. 그 바람에
    · 사이트와 다른 그림이 나가 유입된 사람이 같은 화면을 못 알아봤고
    · 넘침·줄바꿈·라벨 크기 같은, 캡처였으면 없었을 버그를 열 번 넘게 고쳤다.
  `social/shot.py` 에 캡처 설비는 **처음부터 다 있었다**(CARDS·REGIONS·REGION_CLIP).
  여기서는 "쇼츠 컷 → 어느 캡처" 만 정하고 그걸 가져온다.

못 가져올 때
  이 컨테이너는 streamlit.app 에 닿지 못한다(네트워크 정책). 캡처가 없으면 **직접 그리는
  옛 그림으로 되돌아간다** — 발행이 멈추는 것보다 낫다. 무엇으로 그렸는지는 로그에 남긴다.
"""
import os
from pathlib import Path

# 쇼츠 컷 → 사이트 캡처. **여러 장이면 세로로 쌓는다**(9:16 은 세로가 길다).
#   값은 '이 컷에 쓸 카드 후보' 를 **중요한 순서대로** 적은 것이다. 실제로 몇 장을 쌓을지는
#   `_stack` 이 **그림 자리가 찰 때까지** 정한다 — 카드 높이는 그날 내용에 따라 달라지므로
#   장수를 여기 고정하면 어떤 날은 넘치고 어떤 날은 절반이 빈다.
#   2026-12-02 #48 실물: '오늘의 시장' 8칸을 2×2 로 넓게 찍었더니 가로:세로가 1.5:1 이라
#   9:16 그림 자리(0.73:1)에 넣으면 **위아래가 절반 넘게 비었다.** 차니: "캡쳐본이 너무
#   작아 화면에 꽉 채워줘". 폰 폭 카드 2~3장을 쌓으면 비율이 그림 자리와 거의 같아진다.
CUT_SHOT = {
    # 2026-12-04 차니 — 지수 카드는 그림 자리가 아니라 **제목 오른쪽**으로 갔다(card9 `.ixbar`).
    #   그림 자리는 히트맵이 통째로 쓴다. 전에는 둘을 쌓느라 히트맵 아래가 29% 잘렸다.
    'hook':    (('heatmap',), '업종 히트맵'),
    'heat':    (('heatmap',), '업종 히트맵'),
    # 뒤쪽은 **짧은 날 채우는 예비** 다 — 카드가 짧게 나온 날에도 화면이 비지 않게.
    'breadth': (('trend_kr', 'week52', 'newhigh', 'breadth'), '상승 종목 비율과 주간 신고가·신저가'),
    'hilo':    (('flow', 'sector_strong', 'sector_weak', 'breadth'), '수급과 업종'),
    # ⭐ 2026-12-10 — 재료 **순서**가 이 컷의 전부다. `_stack` 은 자리가 찰 때까지만 담는데
    #   실측으로 두 장에서 찬다(2/4장). 전에는 ('theme','bigcap','newhigh','losers') 라
    #   앞 두 장이 다 상승 쪽이었고 **하락 주도가 한 번도 화면에 안 나왔다**(12-07 차니 요청이
    #   코드에는 들어갔는데 영상에는 안 나온 채 사흘).
    #   하루 동안 이걸 '페이지를 하나 더 만들어서' 풀었다가 되돌렸다 — 상승일의 약세 업종
    #   (−2.8%)은 한 페이지 값을 못 하고, 그 페이지가 쓰던 약세 업종 카드는 컷③ 재탕이었다.
    #   고칠 것은 순서다: 상승 상위와 하락 주도를 **맨 앞 두 장**으로 둔다. 그래야 +41.2% 와
    #   −25.1% 가 한 화면에 나란히 선다. 업종·테마는 뒤로(자리가 남는 날만).
    'leaders': (('bigcap', 'losers', 'theme', 'newhigh'), '가장 많이 움직인 종목'),
    #   rule 카드는 꼬리를 46%만 남겨(KEEP) 글자를 키웠다 — 그만큼 짧아져서 뒤에 두 장을 더 받는다.
    #   ⚠️ 2026-12-10 차니 "빼자" — 예비에서 `breadth` 를 뺐다. 그 카드의 '참고 · 전 종목
    #   2,656종 · 상한가 6 · 하한가 1' 문단이 쇼츠 한 장에 너무 빽빽했고, 같은 카드가
    #   이미 2페이지에 나온다. 그 숫자는 사이트에만 둔다.
    'rule':    (('rule', 'newhigh', 'week52'), '이번 주 시장 신호'),
}
# `ix_duo` 는 캡처 키가 아니라 **합성물**이다 — 코스피·코스닥 카드를 나란히 붙인다.
#   이제 컷의 그림이 아니라 **제목 옆 띠**로 쓰인다(`apply` 가 `cut['ixbar']` 에 넣는다).
DUO = ('ix_kr', 'ix_kq')
DUO_US = ('ix_sp', 'ix_nq')        # 미국판은 S&P500·나스닥(2026-12-04 #70 — 코스피가 붙어 있었다)
# 2026-12-05 — 제목 옆 지수는 **card9 가 직접 그린다**(캡처를 줄이면 숫자가 20px 이 돼
#   못 읽는다). 그래서 지수 카드는 더 이상 찍지 않는다 — 캡처 2장·약 8초가 준다.
ALWAYS = ()


def _duo_keys(mkt: str):
    return DUO_US if mkt == 'US' else DUO


# 카드에서 **위에서부터 이만큼만** 쓴다(세로 비율). 나머지는 쇼츠에 필요 없는 꼬리다.
#   ix_* : 이름·지수·등락률·스파크라인까지. 아래 3줄(5일·1개월·고점)은 뺀다.
#          2026-12-02 차니 2: 0.55 로 두었더니 **스파크라인 아래가 잘렸다**. 0.70 으로 연다.
#   rule : 판정 한 줄 + 확정/5주선 수치까지. 그 아래 '진행 중·오늘 시장' 10줄은 뺀다
#          (차니 2: "10줄짜리 작은 본문을 그대로 넣지 말고 핵심 판정 + 5주선 수치만 크게").
#          잘라낸 만큼 같은 자리에서 글자가 두 배로 커진다.
KEEP = {'ix_kr': 0.70, 'ix_kq': 0.70, 'rule': 0.40}
DUO_KEEP = KEEP['ix_kr']      # 옛 이름 — 테스트·문서가 가리킨다



def _duo(out_dir: Path, got: dict, mkt: str = 'KR'):
    """코스피·코스닥 카드 두 장을 **나란히** 한 장으로 (차니: 히트맵 위에 이쁘게).

    각 카드는 위에서 DUO_KEEP 만큼만 쓴다 — 이름·지수·등락률·차트까지.
    """
    ka, kb = _duo_keys(mkt)
    a, b = got.get(ka), got.get(kb)
    if not (a and b):
        return a or b
    try:
        from PIL import Image
        with Image.open(a) as ia0, Image.open(b) as ib0:
            ia = Image.open(_keep(a, KEEP['ix_kr'])).convert('RGB')
            ib = Image.open(_keep(b, KEEP['ix_kr'])).convert('RGB')
            h = max(ia.height, ib.height)
            ia2 = ia.resize((int(ia.width * h / ia.height), h))
            ib2 = ib.resize((int(ib.width * h / ib.height), h))
            gap = int(h * 0.05)
            im = Image.new('RGB', (ia2.width + gap + ib2.width, h), '#ffffff')
            im.paste(ia2, (0, 0))
            im.paste(ib2, (ia2.width + gap, 0))
            out = Path(out_dir) / 'card_m_ix_duo.png'
            im.save(out)
            return str(out)
    except Exception as e:
        print(f'::warning::지수 카드 합성 실패: {type(e).__name__}: {e}', flush=True)
        return a


# 전부 **폰 폭(430 CSS px · dsf 3)** 으로 찍는다.
#   한때 "가로로 퍼지는 그림은 넓게" 로 갔는데(#43), 570px 을 넘으면 `.hm-two` 와
#   `st.columns` 가 2열이 되면서 ① 글자 사이를 자르는 클립이 높이 2px 로 무너지고
#   ② 비율이 1.5:1 이 되어 9:16 그림 자리의 절반이 비었다(#48 실물 2·3·4페이지).
#   폰 폭이면 카드가 세로로 접혀 쌓기만 하면 그림 자리와 비율이 맞는다.
WIDE: dict = {}      # 전부 폰 폭. 넓게 찍으면 2열이 되어 클립도 비율도 다 깨진다(#48).

# 그림 자리의 세로/가로. **card9 에서 가져온다** — 손으로 두 군데 적으면 CSS 를 고칠 때
#   어긋난다(2026-12-02 하단 안전영역을 13% 로 넓히면서 1240 → 1152 가 됐다).
def _target():
    from . import card9 as _C9
    return _C9.SHOT_H / _C9.SHOT_W


TARGET = _target()
# 이 컷에는 **반드시** 이만큼 넣는다. 자리가 남느냐로 정하지 않는 칸들이다.
#   hook·heat : 지수 카드와 히트맵을 둘 다.
#   hilo      : 수급 · 강세 업종 · **약세 업종** 세 칸 (2026-12-07 차니 — "약세 업종 박스 하나 더").
#     왜 ①의 '자리가 차나' 판정에 맡기지 않나: 세 칸을 전폭으로 쌓으면 비율이 1.5 쯤 되어
#     자리(1.31)를 넘는다. 그러면 ①이 두 칸에서 끊고, 약세 업종은 **매번** 빠진다.
#     오르는 업종만 보여 주고 빠지는 업종을 숨기면 그날 시장을 반만 말하는 것이다 —
#     그래서 '들어가면 좋은 칸'이 아니라 '반드시 들어가는 칸'으로 둔다. 넘치는 만큼은
#     아래 ②가 맨 위 카드(수급)의 꼬리를 잘라 메운다(신용잔고 줄이 잘리고 외국인 두 줄은 남는다).
#   leaders 2 — 상승 상위 **와** 하락 주도. 한 장만 들어가면 그날의 한쪽만 보여 준다.
MIN_N = {'hook': 2, 'heat': 2, 'hilo': 3, 'leaders': 2}
LEAD_MAX = {'hook': 0.82, 'heat': 0.82}   # 맨 위 그림이 가질 수 있는 최대 폭 비율
# 맨 위 그림을 줄일 수 있는 **하한**. 컷①은 지수 카드가 더 줄면 숫자를 못 읽으므로
#   줄이지 않고(=LEAD_MAX 와 같게) 히트맵 아래를 조금 자르는 쪽을 택한다.
LEAD_MIN = {'hook': 0.82, 'heat': 0.82}
# 2026-12-02 #50 실물: 0.42 까지 줄였더니 4페이지 맨 위 '강세 테마' 가 **엄지손톱**이 됐다.
#   읽을 수 없는 카드는 없는 것만 못하다 — 더 줄여야 하면 차라리 한 장 덜 담는다.
LEAD_MIN_DEF = 0.72
# `card9._shot_fit` 이 군말 없이 잘라 주는 양. 이만큼까지는 넘겨 담는 쪽이 비는 쪽보다 낫다.
CROP_OK = 0.18
# 쌓고 나서 자리가 **남을 때** 한 장 더 넣는다 (2026-12-07 차니 "3페이지 박스 하나 더").
#   ①의 판정은 '맨 위를 최대로 줄여도 들어가나' 라서, 줄일 필요가 없는 날에는 한 장 덜 담고
#   끝난다 — 실측으로 한국 컷③이 비율 1.15(자리 1.31)로 **12%를 하얗게** 비웠다.
#   맨 위만 자르고 맨 아래는 안 자르던 것이 원인이다. 꼬리를 잘라 한 장을 더 받는다.
FILL_MIN = 0.93      # 자리의 이만큼도 못 채우면 한 장 더 시도한다
TAIL_MIN = 0.55      # 마지막 장이 이보다 적게 남으면 넣지 않는다 — 제목만 남은 조각은 빈 자리만 못하다


def reconcile(fa: dict, seen: dict) -> dict:
    """대본 재료를 **화면에서 읽은 값**으로 덮는다 (2026-12-02 차니 1).

    #51 에서 음성은 "테마는 2026 하반기 신규상장이 앞섰습니다" 라고 했는데, 화면의 강세 테마
    카드에는 고체산화물 연료전지·요소수·페라이트만 있었다. 둘 다 `themes_top` 을 읽지만
    **읽는 시점이 다르다** — 리포트 재료는 그때 새로 뽑고, 사이트는 배포된 산출물을 본다.
    필드 이름을 맞추는 걸로는 못 막는다. 쇼츠에 들어가는 그림이 사이트 화면 그 자체이므로,
    **말도 그 화면에서 읽어** 와야 100% 같다.

    바꾼 항목은 로그에 남긴다 — 조용히 덮으면 왜 달라졌는지 알 수 없다.
    """
    if not seen:
        return fa
    chg = []

    def _pair(key, cur_name):
        got = seen.get(key)
        if not got or not got[0]:
            return None
        if got[0] != cur_name:
            chg.append(f'{key}: {cur_name or "(비어 있음)"} → {got[0]}')
        return got

    # ⚠️ 2026-12-04 #70 — 재료가 **비어 있으면** 그냥 넘어갔다. 그래서 미국판 컷③·④가
    #   화면에 강세 업종·상승 상위가 또렷한데도 "돈이 몰린 곳이 뚜렷했습니다" 라는
    #   군말로 나갔다. 빈 칸이야말로 화면에서 채워야 할 자리다.
    th = list(fa.get('themes_full') or [])
    got = _pair('theme', (th[0] or {}).get('name') if th else None)
    if got:
        if th:
            same = got[0] == (th[0] or {}).get('name')
            th[0] = dict(th[0], name=got[0], ret=got[1])
            if not same:   # 화면 1위가 바뀌면 그 아래 '구성 종목'은 다른 테마의 것이다
                th[0]['members'], th[0]['lead'] = [], []
        else:
            th = [dict(name=got[0], ret=got[1], n=None, up=None, members=[], lead=[])]
        fa = dict(fa, themes_full=th)
    for key, fld in (('sector_up', 'sectors_up'), ('sector_dn', 'sectors_dn')):
        rows = list(fa.get(fld) or [])
        got = _pair(key, rows[0][0] if rows else None)
        if got:
            if rows:
                rows[0] = (got[0], got[1])
            else:
                rows = [(got[0], got[1])]
            fa = dict(fa, **{fld: rows})
    # 수급 — 재료가 비어 있을 때만 채운다(화면에서 읽은 값이 유일한 출처가 된다).
    #   이게 없으면 컷③ 이 "오늘 돈이 몰린 업종이 뚜렷했습니다" 라는 군말로 열린다.
    fg = seen.get('flow_fgn')
    if fg and not (fa.get('flow_today') or {}).get('외국인'):
        amt = fg[1]
        txt = f"{amt / 1e4:+.1f}조" if abs(amt) >= 1e4 else f"{amt:+,.0f}억"
        fa = dict(fa, flow_today=dict(fa.get('flow_today') or {}, 외국인=[amt, txt]))
        chg.append(f'수급(외국인): 화면에서 {txt}')
    gn = list(fa.get('gainers') or [])
    got = _pair('gainer', (gn[0] or {}).get('name') if gn else None)
    if got:
        if gn:
            gn[0] = dict(gn[0], name=got[0], ret=got[1])
        else:
            gn = [dict(name=got[0], ret=got[1])]
        fa = dict(fa, gainers=gn)
    print('  화면과 맞춤: ' + ('; '.join(chg) if chg else '다를 것 없음'), flush=True)
    return fa


def _keep(path, frac: float, band: float = 0.12):
    """카드 위에서 frac 만큼만 남긴다 — 꼬리를 버린 만큼 같은 자리에서 글자가 커진다.

    자르는 자리는 **줄과 줄 사이의 빈 줄**로 당긴다(목표의 ±band 안에서 가장 하얀 행).
    비율만 믿고 자르면 글자 가운데가 잘린다 — 2026-12-02 실측에서 규칙 카드의
    '확정 코스피 4,915.70' 줄이 반으로 잘렸다. 숫자가 반만 보이는 건 없느니만 못하다.
    """
    try:
        from PIL import Image
        src = Path(path)
        with Image.open(src) as im0:
            im = im0.convert('RGB')
            h, w = im.height, im.width
            aim = max(1, int(h * frac))
            lo, hi = max(1, int(h * (frac - band))), min(h, int(h * (frac + band)))
            gray = im.convert('L')
            px = gray.load()
            step = max(1, w // 120)                       # 가로는 듬성듬성 봐도 충분하다
            # 카드 **테두리**는 세로로 끝까지 이어진다 — 가장자리를 같이 보면 '완전히 빈 줄'이
            #   하나도 없어 목표 비율 그대로 잘린다(2026-12-02 실측). 안쪽만 본다.
            xs = list(range(int(w * 0.06), int(w * 0.94), step))
            # **연속으로 비어 있는 띠**를 찾는다. 한 줄만 보면 글자의 획 사이를 지나가는 행이
            #   '하얗다'로 집계돼 숫자가 반으로 잘린다(2026-12-02 실측: 521px = 글자 한가운데).
            #   글줄 사이의 진짜 여백은 세로로 여러 픽셀 이어진다.
            NEED = 8
            empty = [all(px[x, y] >= 250 for x in xs) for y in range(lo, hi)]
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
            best = min(runs, key=lambda y: abs(y - aim)) if runs else aim
            out = src.with_name(src.stem + '_keep.png')
            # 빈 띠에서 잘라도 '여기서 끝'처럼 보인다 — 아래로 더 있다는 걸 흐림으로 말한다
            #   (2026-12-10 차니: "박스 짤린 거 특히 잘 봐").
            _fade_cut(im.crop((0, 0, w, best))).save(out)
            return str(out)
    except Exception as e:
        print(f'::warning::카드 자르기 실패({path}): {type(e).__name__}: {e}', flush=True)
        return str(path)


# 시장별 캡처 키 (2026-12-02 #53) — 종합 탭에는 한·미 카드가 **나란히** 있다.
#   키를 한국으로 고정해 두었더니 미국판 쇼츠 2페이지에 한국 상승 비율이 들어갔다.
#   미국 주간 52주 차트는 아래 끊을 글자가 없어(마지막 요소) 클립이 안 된다 → 미국판에선 뺀다.
#   2026-12-07 — 사이트가 **고른 시장 하나만** 그리게 바뀌었다(dashboard `_hilo_chart(kr)` ·
#   `trend_box`). 그래서 주간 52주는 시장 구분 없이 `week52` 한 키로 통한다.
MKT_KEY = {'US': {'trend_kr': 'trend_us',
                  # 미국 화면에는 '투자자별 매매' 카드가 없다. 그런데 `div.hm-box` 를 '수급' 으로
                  #   거르면 **한국 장 마감 요약 카드**가 걸려, 미국판 컷③에 한국 지수 글이 들어갔다
                  #   (2026-12-02 #66 실물). 미국판에서는 뺀다 — 그 컷은 업종이 주어다.
                  # 2026-12-07 — 미국에도 돈의 흐름 칸이 있다('돈이 몰린 종목 · 거래대금 상위').
                  #   제목이 '수급' 과 달라 한국 장마감 카드가 끌려올 일이 없다(그게 2026-12-02 #66 의
                  #   원인이었다). 이걸 쓰면 미국판 컷③도 한국판과 같은 '돈 + 업종' 이 된다.
                  'flow': 'turnover_us'}}

# 컷 순서 — 한 영상 안에서 **같은 카드를 두 번 쓰지 않으려고** 순서가 필요하다.
#   #66 실물에서 '52주 신고가' 가 컷④와 컷⑤에 둘 다 들어갔다(미국판은 후보가 적어 겹친다).
CUT_ORDER = ('hook', 'heat', 'breadth', 'hilo', 'leaders', 'rule')

# 이름은 달라도 **보는 사람에겐 같은 주제**인 카드 (2026-12-13).
#   겹침 판정은 이 주제로 한다 — `grab()` 의 `used`·`seen_t` 참고.
#   여기 한 줄을 더하는 기준: 두 카드의 **머리글이 같은 말로 읽히는가**.
#   한 영상에 두 번까지는 둔다(주간 추이 ≠ 오늘 목록). 막는 것은 **한 컷 안에 둘 다**와 세 번째다.
TOPIC = {'week52': '52주신고가', 'newhigh': '52주신고가'}


def _for_mkt(cand, mkt: str):
    m = MKT_KEY.get(mkt) or {}
    return tuple(x for x in (m.get(k, k) for k in cand) if x)


def _lead_order(cand, regime: str):
    """하락장이면 '하락 주도' 를 맨 앞으로 — 그날의 머리기사는 내린 쪽이다(2026-12-10).

    상승장·보합에서는 손대지 않는다. 억지로 뒤집으면 +41% 가 아래로 밀린다.
    """
    if regime != 'down' or 'losers' not in cand:
        return cand
    return ('losers',) + tuple(x for x in cand if x != 'losers')


def _needed_later(topic: str, rest, cand: dict, taken: set) -> bool:
    """`topic` 을 지금 집으면 **뒤 컷 중 하나가 제 카드 2장을 못 채우는가.**

    `rest` = 아직 배치하지 않은 컷들(순서대로) · `cand` = 컷별 후보 캡처 키 ·
    `taken` = 이미 쓴 주제 + 이 컷이 방금 집은 주제. 자기 자리를 2장도 못 채우는 컷은
    겹치는 예비를 빌려야 하므로(#68), 그걸 만들지 않으려고 세 장째를 포기한다.
    """
    for c in rest:
        left = {TOPIC.get(sk, sk) for sk in cand[c]} - taken
        if topic in left and len(left) <= 2:
            return True
    return False


def plan(have: set, want_cuts, mkt: str = 'KR', regime: str = '') -> dict:
    """어느 컷이 어느 캡처를 쓸지 — **파일 없이** 정해지는 부분만. {컷: [캡처 키]} (컷 순서대로).

    캡처가 성공한 키 집합(`have`)만 있으면 결과가 정해지므로 테스트가 바로 잡는다
    (`tests/test_shorts_dedup.py`). 캡처·합치기는 `grab()` 이 한다.

    규칙 둘
      ① 안 쓴 것 먼저, 이미 쓴 것은 **뒤에 예비로**. `_stack` 은 자리가 찰 때까지만 담으므로
         예비는 자리가 남을 때만 들어간다. 2026-12-04 #68: 겹침을 막았더니 컷⑤가 규칙 카드
         한 장(자리의 45%)만 남아 아래가 하얗게 비었다. 예비는 **한 장까지만** 빌린다 —
         빈자리를 메우는 용도지 내용을 늘리는 용도가 아니다.
      ② 겹침은 **카드 이름이 아니라 주제**(`TOPIC`)로 센다 — 2026-12-13.
         `week52`(주간 52주 신고가·신저가 막대)와 `newhigh`(오늘 52주 신고가 목록)는 다른
         카드지만 보는 사람에겐 둘 다 '52주 신고가' 다. 이름으로만 세면 둘이 **한 컷 안에**
         나란히 들어간다 — `trend_kr`·`trend_us` 캡처가 빠진 날 컷②가 그 둘을 집고,
         컷⑤가 `newhigh` 를 예비로 또 빌려 **한 영상에 세 번**이 된다(2026-12-04 #70 ·
         차니가 본 영상). 캡처가 다 붙는 날엔 안 터져서 '가끔' 나는 결함으로 보였다.
      ③ **세 장째는 뒤 컷에 양보한다** — 2026-12-13. ①②를 넣고도 '52주 신고가' 가 컷②와
         컷⑤에 남았다. 원인은 산수다: 쓸 수 있는 주제가 10개인데 컷들이 원하는 자리는
         11개(컷② 3 + 컷③ 3 + 컷④ 3 + 컷⑤ 2)라, 앞 컷이 욕심내면 뒤 컷은 반드시 빌린다.
         어느 한 컷이 3장 대신 2장만 가지면 10=10 이 되어 겹침이 **0** 이 된다.
         그래서 이미 2장을 쥔 컷은, 그 주제를 놓치면 2장을 못 채우는 뒤 컷이 있을 때
         세 장째를 집지 않는다. 컷②가 `week52` 를 놓고 `trend_kr`+`breadth` 로 가면
         컷⑤가 `rule`+`newhigh` 로 제 카드 2장을 채운다(실측: 겹침 없음).
    """
    order = [c for c in CUT_ORDER if c in want_cuts] + sorted(set(want_cuts) - set(CUT_ORDER))
    cand = {c: [sk for sk in _for_mkt(_lead_order(CUT_SHOT[c][0], regime), mkt) if sk in have]
            for c in order}
    out, used = {}, set()        # used = 이미 다른 컷이 쓴 **주제**
    for i, k in enumerate(order):
        keys = cand[k]
        seen_t, fresh = set(), []            # seen_t = 이 컷이 이미 집은 주제
        for sk in keys:
            t = TOPIC.get(sk, sk)
            if t in used or t in seen_t:
                continue
            if _needed_later(t, order[i + 1:], cand, used | seen_t):
                #   ③ 뒤 컷이 이 주제를 놓치면 2장을 못 채운다. **내가 2장을 채울 수 있을
                #   때만** 양보한다(안 그러면 빈자리를 뒤로 떠넘기는 것일 뿐이다).
                alts = {TOPIC.get(x, x) for x in keys} - used - seen_t - {t}
                if len(fresh) + len(alts) >= 2:
                    continue
            fresh.append(sk)
            seen_t.add(t)
        #   예비는 **제 카드가 2장도 안 되는 컷에만** 준다 (2026-12-13). 전에는 빈자리가
        #   없는 컷도 순서가 빠르다는 이유로 먼저 빌려 갔다 — `leaders`(제 카드 3장)가
        #   `newhigh` 를 집어 가고, 정작 비는 `rule`(제 카드 1장)도 또 집어서 같은 카드가
        #   세 컷에 걸렸다. 예비는 빈자리를 메우는 것이지 먼저 오는 컷의 몫이 아니다.
        spare = ([sk for sk in keys if sk not in fresh and TOPIC.get(sk, sk) not in seen_t][:1]
                 if len(fresh) < 2 else [])
        used.update(TOPIC.get(sk, sk) for sk in fresh)
        if fresh + spare:
            out[k] = fresh + spare
    return out


def grab(keys, out_dir: Path, mkt: str = 'KR', seen: dict = None, regime: str = '') -> dict:
    """필요한 캡처만. 돌려주는 값 {쇼츠 키: 경로} — 못 찍은 키는 빠진다.

    폭이 다른 것은 따로 찍는다(Streamlit 은 뷰포트를 바꾸면 화면을 다시 그린다 —
    한 페이지에서 폭을 바꿔 가며 찍으면 요소 핸들이 떨어져 나간다).
    """
    if os.environ.get('SHORTS_NOSHOT'):
        return {}
    need = {}                       # 캡처 키 → 그 키를 쓰는 쇼츠 컷들
    for sk in _duo_keys(mkt):
        need.setdefault(sk, set())
    for k in keys:
        if k not in CUT_SHOT:
            continue
        for sk in _for_mkt(CUT_SHOT[k][0], mkt):
            for real in (DUO if sk == 'ix_duo' else (sk,)):
                need.setdefault(real, set()).add(k)
    if not need:
        return {}
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw, groups = {}, {}
    for shot_key in need:
        groups.setdefault(WIDE.get(shot_key), []).append(shot_key)
    for width, ks in groups.items():
        try:
            from . import shot as SH
            kw = dict(out_dir=out_dir, mkt=mkt)
            kw['seen'] = seen if seen is not None else {}
            got = SH.shot_cards(ks, width=width, **kw) if width else \
                SH.shot_cards(ks, mobile=True, **kw)
        except Exception as e:
            print(f'::warning::사이트 캡처 실패(폭 {width or "폰"}) → 그 컷은 직접 그린다: '
                  f'{type(e).__name__}: {str(e)[:200]}', flush=True)
            continue
        for k, v in (got or {}).items():
            if k in need and v and Path(v).exists():
                raw[k] = str(v)
    duo = _duo(out_dir, raw, mkt)
    for k, frac in KEEP.items():          # 지수 카드는 _duo 가 이미 잘랐다
        if k in raw and not k.startswith('ix_'):
            raw[k] = _keep(raw[k], frac)
    out = {}
    want_cuts = {c for cs in need.values() for c in cs}   # ALWAYS 는 빈 집합이라 안 들어온다
    for k, keys in plan(set(raw), want_cuts, mkt, regime).items():
        got_paths = [raw[sk] for sk in keys]
        if got_paths:
            one = _stack(out_dir, k, got_paths)     # 여러 장이면 미리 한 장으로 합친다
            if one:
                out[k] = one
    if duo:
        out['_ixbar'] = duo          # 컷이 아니라 제목 옆 띠 — `apply` 가 알아서 쓴다
    missing = sorted({c for cs in need.values() for c in cs} - set(out))
    if missing:
        print(f'::warning::캡처를 못 가져온 컷 {missing} — 그 컷만 직접 그린다', flush=True)
    print(f'  사이트 캡처 {len(raw)}장 → 컷 {len(out)}개: {sorted(out)}', flush=True)
    return out


def _fade_cut(im, px: int = 26):
    """잘라 낸 자리를 **흐리게 풀어 준다** (2026-12-10 차니: "박스 짤린 거 특히 잘 봐").

    `_stack` 이 카드 꼬리를 자르면 테두리 없이 글이 뚝 끊긴 모양이 된다 — 보는 사람에겐
    '고장' 으로 읽힌다(쇼츠 3페이지 약세 업종이 55%만 남아 바닥선 없이 끝났다).
    마지막 몇 줄을 흰색으로 서서히 풀면 '이 아래로 더 있다' 로 읽힌다. 자르는 양은
    그대로다 — 보이는 방식만 바꾼다.
    """
    from PIL import Image
    h = min(px, max(1, im.height // 6))
    if h < 4:
        return im
    strip = im.crop((0, im.height - h, im.width, im.height))
    white = Image.new('RGB', strip.size, '#ffffff')
    mask = Image.linear_gradient('L').resize(strip.size)     # 위 0 → 아래 255
    im.paste(Image.composite(white, strip, mask), (0, im.height - h))
    return im


def _stack(out_dir: Path, key: str, paths: list):
    """캡처 여러 장을 **그림 자리가 찰 만큼만** 세로로 합친다 (2026-12-02 #48).

    왜 장수를 고정하지 않나
      카드 높이는 그날 내용(업종 몇 개, 테마 몇 줄)에 따라 달라진다. 장수를 고정하면
      어떤 날은 넘쳐 잘리고 어떤 날은 절반이 빈다. 그래서 **넘치기 직전까지** 담는다.

    왜 맨 위만 줄이나
      컷①의 주인공은 히트맵이고 지수 카드는 머리글이다. 넘칠 때 주인공을 자르는 대신
      머리글을 줄인다. #46 에서 히트맵이 62%만 보였던 게 이 반대로 했기 때문이다.

    왜 CSS 로 안 쌓나
      `object-fit:contain` 은 **이미지 상자 안에서** 레터박스를 만들어 폭의 70%만 쓴다.
      미리 한 장으로 합치면 `_shot_fit`(자르기)과 `width:100%` 가 그대로 듣는다.
    """
    ps = [x for x in paths if x and Path(x).exists()]
    if len(ps) < 2:
        return ps[0] if ps else None
    ims = []
    try:
        from PIL import Image
        ims = [Image.open(x).convert('RGB') for x in ps]
        W = max(i.width for i in ims)
        hs = [i.height * W / i.width for i in ims]      # 전폭으로 놓았을 때의 높이
        gap = W * 0.018
        room = TARGET * W

        lo = LEAD_MIN.get(key, LEAD_MIN_DEF)
        # ① **맨 위를 최대로 줄여서도 들어갈 수 있을 때까지** 담는다.
        #   `<= room` 으로 보수적으로 끊었더니 한 장 덜 담겨 높이의 30%가 비었다(#48 4페이지).
        #   2026-12-02 #52: 그래도 한 장만 담겨 67%만 찬 컷이 나왔다. `_shot_fit` 이 흡수할 수
        #   있는 만큼(CROP_OK)은 넘겨 담는다 — 조금 잘리는 쪽이 하얗게 비는 쪽보다 낫다.
        n = min(len(ims), max(1, MIN_N.get(key, 1)))
        while n < len(ims) and sum(hs[1:n + 1]) + gap * n + hs[0] * lo <= room * (1 + CROP_OK):
            n += 1
        hs, use = hs[:n], ims[:n]

        # ①-b 자리가 남으면 **한 장 더** 받고 그 마지막 장의 꼬리를 자른다 (2026-12-07).
        #   ①은 '맨 위를 최대로 줄여도 들어가나' 로만 보기 때문에, 줄일 필요가 없는 날에는
        #   한 장 덜 담고 끝난다. 랭킹 카드의 아래쪽 몇 줄은 잘려도 뜻이 안 바뀐다(상위 N 이다)
        #   — 머리글·핵심 숫자가 있는 위쪽은 그대로 남는다.
        tail = 1.0
        if n < len(ims) and sum(hs) + gap * (n - 1) < room * FILL_MIN:
            nxt = ims[n].height * W / ims[n].width
            left = room - (sum(hs) + gap * n)                 # 새 칸과 간격을 뺀 남은 높이
            frac = left / nxt if nxt else 0
            if frac >= TAIL_MIN:
                use, hs, n, tail = ims[:n + 1], hs + [nxt], n + 1, min(1.0, frac)
            else:
                print(f'    {key}: 한 장 더는 안 넣는다 — 마지막 장이 {frac:.0%}만 남는다',
                      flush=True)

        # ② 넘치면 맨 위를 **세로로 잘라** 맞춘다 (2026-12-06).
        #    전에는 폭째 줄였다. 그러면 윗박스만 좁아져 아래 박스와 크기가 달라 보인다
        #    (차니: "4페이지에 윗박스 아랫박스 크기 다름"). 모든 박스는 폭이 같아야 한다.
        #    세로로 자르면 카드 위쪽(제목·핵심 숫자)이 원래 크기로 남는다.
        lead = min(1.0, LEAD_MAX.get(key, 1.0))
        rest = sum(hs[1:]) + gap * (n - 1)
        if hs[0] * lead + rest > room:
            lead = max(lo, min(lead, (room - rest) / hs[0]))
        # ②-b 맨 위를 하한까지 줄여도 넘치면 **맨 아래 꼬리**도 자른다 (2026-12-07).
        #   MIN_N 으로 '반드시 들어가는 칸'이 생기면서 필요해졌다 — 전에는 모자란 만큼을
        #   맨 위에서만 떼었고, 그걸로 안 되면 ③이 카드를 **버렸다.** 반드시 넣어야 하는 칸을
        #   버릴 수는 없으니 모자란 만큼을 위아래가 나눠 낸다. 아래쪽은 랭킹의 하위 몇 줄이라
        #   잘려도 뜻이 안 바뀐다(상위 N 이다). 여기서도 TAIL_MIN 밑으로는 안 내려간다 —
        #   제목만 남은 조각은 빈 자리만 못하다. 그래도 넘치면 ③이 맡는다.
        if n > 1 and hs[0] * lead + rest > room:
            over = hs[0] * lead + rest - room
            tail = max(TAIL_MIN, min(tail, (hs[-1] - over) / hs[-1]))
            rest = sum(hs[1:-1]) + hs[-1] * tail + gap * (n - 1)
        # ③ 그래도 많이 넘치면 **맨 위를 버린다**. 컷①에서 주인공은 히트맵이고, 지수 카드는
        #   머리글이다 — 게다가 코스피·코스닥 숫자는 이제 훅 배지가 크게 박는다(2026-12-02 #52:
        #   비율 1.87 → 히트맵 아래 29%가 잘려 업종 몇 줄이 통째로 사라졌다).
        if n > max(1, MIN_N.get(key, 1)) and hs[0] * lead + rest > room * (1 + CROP_OK):
            print(f'    {key}: 맨 위 그림을 버린다 — 넣으면 주인공이 '
                  f'{1 - room / (hs[0] * lead + rest):.0%} 잘린다', flush=True)
            use, hs, lead = use[1:], hs[1:], 1.0
            n -= 1

        rs = [i.resize((W, max(1, int(h)))) for i, h in zip(use, hs)]   # 폭은 전부 같다
        if lead < 1.0 and rs:
            keep = max(1, int(rs[0].height * lead))
            try:                                   # 칸·글줄 한가운데를 자르지 않게 당긴다
                from .card9 import _blank_near
                keep = _blank_near(rs[0], keep, rs[0].width, rs[0].height)
            except Exception:
                pass
            rs[0] = _fade_cut(rs[0].crop((0, 0, rs[0].width, keep)))
        if tail < 1.0 and len(rs) > 1:            # 마지막 장의 꼬리 — 맨 위와 같은 방식으로 자른다
            keep = max(1, int(rs[-1].height * tail))
            try:
                from .card9 import _blank_near
                keep = _blank_near(rs[-1], keep, rs[-1].width, rs[-1].height)
            except Exception:
                pass
            rs[-1] = _fade_cut(rs[-1].crop((0, 0, rs[-1].width, keep)))
        out = Image.new('RGB', (W, int(sum(i.height for i in rs) + gap * (n - 1))), '#ffffff')
        y = 0
        for i in rs:
            out.paste(i, ((W - i.width) // 2, int(y)))  # 좁은 것은 가운데로
            y += i.height + gap
        f = Path(out_dir) / f'stack_{key}.png'
        out.save(f)
        print(f'    {key}: 카드 {n}/{len(ps)}장 · 비율 {out.height / out.width:.2f}'
              f'(자리 {TARGET:.2f})' + (f' · 맨 위 세로 {lead:.0%}만' if lead < 1 else '')
              + (f' · 맨 아래 세로 {tail:.0%}만' if tail < 1 else ''), flush=True)
        return str(f)
    except Exception as e:
        print(f'::warning::캡처 합치기 실패({key}): {type(e).__name__}: {e}', flush=True)
        return ps[0]
    finally:
        for i in ims:
            try:
                i.close()
            except Exception:
                pass


def apply(cuts: list, shots: dict) -> int:
    """컷의 그림을 캡처로 바꾼다. 바꾼 개수를 돌려준다.

    원래 그림은 `viz_drawn` 에 남겨 둔다 — 캡처가 없을 때 되돌아갈 자리이고,
    테스트가 '직접 그린 그림도 여전히 멀쩡한가' 를 볼 수 있게.
    """
    n = 0
    for c in cuts:
        key = c.get('key')
        # 컷① 은 글로벌 마켓이 아니라 **히트맵**을 쓴다(차니: 위에 지수, 밑에 히트맵)
        k = 'heat' if key == 'hook' else key
        pth = shots.get(k)
        if not pth:
            continue
        c['viz_drawn'] = c.get('viz')
        c['viz'] = dict(type='shot', path=str(pth), caption=CUT_SHOT[k][1])
        n += 1
    return n
