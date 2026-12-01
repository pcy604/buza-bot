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
    'hook':    (('ix_duo', 'heatmap'), '지수와 업종 히트맵'),
    'heat':    (('ix_duo', 'heatmap'), '지수와 업종 히트맵'),
    # 뒤쪽은 **짧은 날 채우는 예비** 다 — 카드가 짧게 나온 날에도 화면이 비지 않게.
    'breadth': (('trend_kr', 'week52_kr', 'newhigh', 'breadth'), '상승 종목 비율과 주간 신고가·신저가'),
    'hilo':    (('flow', 'sector_strong', 'sector_weak', 'breadth'), '수급과 업종'),
    'leaders': (('theme', 'bigcap', 'featured', 'newhigh'), '돈이 간 곳'),
    'rule':    (('rule', 'breadth'), '이번 주 시장 신호'),
}
# `ix_duo` 는 캡처 키가 아니라 **합성물**이다 — 코스피·코스닥 카드를 나란히 붙인다.
DUO = ('ix_kr', 'ix_kq')


# 지수 카드에서 **차트까지만** 쓴다. 아래 3줄(5일·1개월·고점)은 쇼츠에서 뺀다 —
#   그 세 줄이 카드 높이의 1/3을 먹고, 그만큼 히트맵이 잘렸다(2026-12-02 #46 실물).
#   차니의 1순위는 "히트맵 훨씬 더 크게" 다.
DUO_KEEP = 0.55



def _duo(out_dir: Path, got: dict):
    """코스피·코스닥 카드 두 장을 **나란히** 한 장으로 (차니: 히트맵 위에 이쁘게).

    각 카드는 위에서 DUO_KEEP 만큼만 쓴다 — 이름·지수·등락률·차트까지.
    """
    a, b = got.get('ix_kr'), got.get('ix_kq')
    if not (a and b):
        return a or b
    try:
        from PIL import Image
        with Image.open(a) as ia0, Image.open(b) as ib0:
            ia = ia0.crop((0, 0, ia0.width, int(ia0.height * DUO_KEEP)))
            ib = ib0.crop((0, 0, ib0.width, int(ib0.height * DUO_KEEP)))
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

# 그림 자리의 세로/가로 (card9.SHOT_H / SHOT_W). 쌓은 그림을 여기에 맞춘다.
TARGET = 1240 / 900
MIN_N = {'hook': 2, 'heat': 2}        # 이 컷은 지수 카드와 히트맵을 **둘 다** 넣는다
LEAD_MAX = {'hook': 0.82, 'heat': 0.82}   # 맨 위 그림이 가질 수 있는 최대 폭 비율
# 맨 위 그림을 줄일 수 있는 **하한**. 컷①은 지수 카드가 더 줄면 숫자를 못 읽으므로
#   줄이지 않고(=LEAD_MAX 와 같게) 히트맵 아래를 조금 자르는 쪽을 택한다.
LEAD_MIN = {'hook': 0.82, 'heat': 0.82}
# 2026-12-02 #50 실물: 0.42 까지 줄였더니 4페이지 맨 위 '강세 테마' 가 **엄지손톱**이 됐다.
#   읽을 수 없는 카드는 없는 것만 못하다 — 더 줄여야 하면 차라리 한 장 덜 담는다.
LEAD_MIN_DEF = 0.72


def grab(keys, out_dir: Path, mkt: str = 'KR') -> dict:
    """필요한 캡처만. 돌려주는 값 {쇼츠 키: 경로} — 못 찍은 키는 빠진다.

    폭이 다른 것은 따로 찍는다(Streamlit 은 뷰포트를 바꾸면 화면을 다시 그린다 —
    한 페이지에서 폭을 바꿔 가며 찍으면 요소 핸들이 떨어져 나간다).
    """
    if os.environ.get('SHORTS_NOSHOT'):
        return {}
    need = {}                       # 캡처 키 → 그 키를 쓰는 쇼츠 컷들
    for k in keys:
        if k not in CUT_SHOT:
            continue
        for sk in CUT_SHOT[k][0]:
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
            got = SH.shot_cards(ks, width=width, **kw) if width else \
                SH.shot_cards(ks, mobile=True, **kw)
        except Exception as e:
            print(f'::warning::사이트 캡처 실패(폭 {width or "폰"}) → 그 컷은 직접 그린다: '
                  f'{type(e).__name__}: {str(e)[:200]}', flush=True)
            continue
        for k, v in (got or {}).items():
            if k in need and v and Path(v).exists():
                raw[k] = str(v)
    duo = _duo(out_dir, raw)
    if duo:
        raw['ix_duo'] = duo
    out = {}
    for k in {c for cs in need.values() for c in cs}:
        got_paths = [raw[sk] for sk in CUT_SHOT[k][0] if sk in raw]
        if got_paths:
            one = _stack(out_dir, k, got_paths)     # 여러 장이면 미리 한 장으로 합친다
            if one:
                out[k] = one
    missing = sorted({c for cs in need.values() for c in cs} - set(out))
    if missing:
        print(f'::warning::캡처를 못 가져온 컷 {missing} — 그 컷만 직접 그린다', flush=True)
    print(f'  사이트 캡처 {len(raw)}장 → 컷 {len(out)}개: {sorted(out)}', flush=True)
    return out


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
        n = min(len(ims), max(1, MIN_N.get(key, 1)))
        while n < len(ims) and sum(hs[1:n + 1]) + gap * n + hs[0] * lo <= room:
            n += 1
        hs, use = hs[:n], ims[:n]

        lead = min(1.0, LEAD_MAX.get(key, 1.0))         # ② 넘치면 맨 위를 줄여 맞춘다
        rest = sum(hs[1:]) + gap * (n - 1)
        if hs[0] * lead + rest > room:
            lead = max(lo, min(lead, (room - rest) / hs[0]))

        share = [lead] + [1.0] * (n - 1)
        rs = [i.resize((max(1, int(W * sh)), max(1, int(h * sh))))
              for i, h, sh in zip(use, hs, share)]
        out = Image.new('RGB', (W, int(sum(i.height for i in rs) + gap * (n - 1))), '#ffffff')
        y = 0
        for i in rs:
            out.paste(i, ((W - i.width) // 2, int(y)))  # 좁은 것은 가운데로
            y += i.height + gap
        f = Path(out_dir) / f'stack_{key}.png'
        out.save(f)
        print(f'    {key}: 카드 {n}/{len(ps)}장 · 비율 {out.height / out.width:.2f}'
              f'(자리 {TARGET:.2f})' + (f' · 맨 위 {lead:.2f}배' if lead < 1 else ''), flush=True)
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
