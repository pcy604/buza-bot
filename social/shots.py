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

# 쇼츠 컷 키 → (shot.py 의 캡처 키, 화면에 적을 캡션)
#   사이트 종합 탭의 어느 자리인지 **그 이름 그대로** 적는다 — 보는 사람이 찾아갈 수 있게.
CUT_SHOT = {
    'hook':    ('global',  '사이트 · 글로벌 마켓'),
    'heat':    ('heatmap', '사이트 · 업종 히트맵'),
    'breadth': ('today',   '사이트 · 오늘의 시장'),
    'hilo':    ('week52',  '사이트 · 주간 52주 신고가·신저가'),
    'leaders': ('theme',   '사이트 · 강세 업종·테마'),
    'rule':    ('rule',    '사이트 · 이번 주 시장 신호'),
}


# 폰 폭(430 CSS px)으로 찍으면 세로로 길어져 9:16 카드에서 폭을 다 못 쓴다.
#   **가로로 퍼지는 그림**(히트맵 같은 트리맵)은 조금 넓게 찍는다 — 비율이 카드에 맞는다.
#   2026-12-01 #43: 430px 히트맵이 1290×1700 이라 카드 폭의 69%만 썼다.
WIDE = {'heatmap': 760}


def grab(keys, out_dir: Path, mkt: str = 'KR') -> dict:
    """필요한 캡처만. 돌려주는 값 {쇼츠 키: 경로} — 못 찍은 키는 빠진다.

    폭이 다른 것은 따로 찍는다(Streamlit 은 뷰포트를 바꾸면 화면을 다시 그린다 —
    한 페이지에서 폭을 바꿔 가며 찍으면 요소 핸들이 떨어져 나간다).
    """
    if os.environ.get('SHORTS_NOSHOT'):
        return {}
    want = {}
    for k in keys:
        if k in CUT_SHOT:
            want[CUT_SHOT[k][0]] = k
    if not want:
        return {}
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    groups = {}
    for shot_key in want:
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
            if k in want and v and Path(v).exists():
                out[want[k]] = v
    missing = [k for k in want.values() if k not in out]
    if missing:
        print(f'::warning::캡처를 못 가져온 컷 {missing} — 그 컷만 직접 그린다', flush=True)
    print(f'  사이트 캡처 {len(out)}/{len(want)}장: {sorted(out)}', flush=True)
    return out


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
        p = shots.get(k)
        if not p:
            continue
        c['viz_drawn'] = c.get('viz')
        c['viz'] = dict(type='shot', path=str(p), caption=CUT_SHOT[k][1])
        n += 1
    return n
