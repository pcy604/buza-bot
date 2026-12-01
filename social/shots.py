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
#   2026-12-02 차니:
#     ① 코스피·코스닥 차트 카드 + 업종 히트맵(크게)
#     ② 한국 상승 종목 비율 + 주간 52주 신고가·신저가(한국만)
#     ③④ '오늘의 시장' 8칸을 **2×2 두 장**으로 (`.hm-two` 는 570px 이상이면 자동 2열)
#        → 8칸을 한 장(2×4)에 담으면 세로가 폭의 두 배라 9:16 에서 글자가 작아진다.
CUT_SHOT = {
    'hook':    (('ix_duo', 'heatmap'), '지수와 업종 히트맵'),
    'heat':    (('ix_duo', 'heatmap'), '지수와 업종 히트맵'),
    'breadth': (('trend_kr', 'week52_kr'), '상승 종목 비율과 주간 신고가·신저가'),
    'hilo':    (('today_a',), '오늘의 시장'),
    'leaders': (('today_b',), '돈이 간 곳'),
    'rule':    (('rule',), '이번 주 시장 신호'),
}
# `ix_duo` 는 캡처 키가 아니라 **합성물**이다 — 코스피·코스닥 카드를 나란히 붙인다.
DUO = ('ix_kr', 'ix_kq')


# 지수 카드에서 **차트까지만** 쓴다. 아래 3줄(5일·1개월·고점)은 쇼츠에서 뺀다 —
#   그 세 줄이 카드 높이의 1/3을 먹고, 그만큼 히트맵이 잘렸다(2026-12-02 #46 실물).
#   차니의 1순위는 "히트맵 훨씬 더 크게" 다.
DUO_KEEP = 0.68
# 컷에서 **맨 위 그림이 차지할 폭의 비율**. 1.0 이면 아래 그림과 같은 폭.
#   컷① 은 히트맵이 주인공이라 지수 카드를 조금 좁게 둔다.
SHARE = {'hook': 0.82, 'heat': 0.82}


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


# 폰 폭(430 CSS px)으로 찍으면 세로로 길어져 9:16 카드에서 폭을 다 못 쓴다.
#   **가로로 퍼지는 그림**(히트맵 같은 트리맵)은 조금 넓게 찍는다 — 비율이 카드에 맞는다.
#   2026-12-01 #43: 430px 히트맵이 1290×1700 이라 카드 폭의 69%만 썼다.
# 2026-12-02 차니 1-2: 히트맵은 **폰 폭 그대로**(길쭉하게). 캡션·워터마크를 빼고 여백을
#   줄여 그림 자리가 1240px 이 됐으므로 세로로 긴 히트맵이 통째로 들어간다.
WIDE = {'today_a': 700, 'today_b': 700,   # `.hm-two` 가 570px 이상에서 2열이 된다
        'week52_kr': 700, 'trend_kr': 700}  # 막대 차트는 가로로 퍼져야 읽힌다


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
    """여러 캡처를 **한 장으로 세로로 합친다** (2026-12-02).

    왜 CSS 로 안 쌓나
      `.shots img{width:100%;object-fit:contain}` 으로 쌓았더니, 높이가 줄어들 때
      object-fit 이 **이미지 상자 안에서** 레터박스를 만들어 폭의 70%만 쓰였다.
      미리 합쳐 한 장으로 만들면 `_shot_fit`(자르기)과 `width:100%` 가 그대로 듣는다.
      지수 카드 두 장을 나란히 붙이는 `_duo` 와 같은 수법이다.
    """
    ps = [x for x in paths if x and Path(x).exists()]
    if len(ps) < 2:
        return ps[0] if ps else None
    try:
        from PIL import Image
        ims = [Image.open(x).convert('RGB') for x in ps]
        w = max(i.width for i in ims)
        # 위에 오는 것(지수 카드)은 **조금 좁게** 둔다 — 아래 주인공(히트맵)과 같은 폭으로
        #   늘리면 세로를 그만큼 더 먹어 주인공이 잘린다(2026-12-02 #46: 히트맵 62%만 보였다).
        share = [SHARE.get(key, 1.0)] + [1.0] * (len(ims) - 1)
        rs = [i.resize((int(w * sh), int(i.height * w * sh / i.width)))
              for i, sh in zip(ims, share)]
        gap = int(w * 0.018)
        out = Image.new('RGB', (w, sum(i.height for i in rs) + gap * (len(rs) - 1)), '#ffffff')
        y = 0
        for i in rs:
            out.paste(i, ((w - i.width) // 2, y))        # 좁은 것은 가운데로
            y += i.height + gap
        f = Path(out_dir) / f'stack_{key}.png'
        out.save(f)
        for i in ims:
            i.close()
        return str(f)
    except Exception as e:
        print(f'::warning::캡처 합치기 실패({key}): {type(e).__name__}: {e}', flush=True)
        return ps[0]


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
