# -*- coding: utf-8 -*-
"""쇼츠 컷 배분 — 같은 주제를 두 번 보여 주지 않는지, 미국판에 한국 카드가 안 섞이는지 (2026-12-13).

여기서 막는 사고
  ① **'52주 신고가' 3중복.** `week52`(주간 신고가·신저가 막대)와 `newhigh`(오늘 신고가 목록)는
     다른 캡처지만 보는 사람에겐 둘 다 '52주 신고가' 다. 겹침을 카드 **이름**으로만 세던 때는
     `trend_kr`·`trend_us` 캡처가 빠진 날 컷②가 그 둘을 나란히 집었고, 거기에 컷④·컷⑤가
     `newhigh` 를 예비로 또 빌려 한 영상에 세 번 나왔다(2026-12-04 #70).
     캡처가 다 붙는 날엔 안 터져서 '가끔 나는 결함' 으로 보였다 — 그래서 **빠진 날**을 같이 돌린다.
  ② **예비를 먼저 오는 컷이 가져가던 것.** 예비는 빈자리를 메우는 용도인데, 제 카드가 3장인
     `leaders` 가 순서가 빠르다는 이유로 집어 갔다. 제 카드가 2장도 안 되는 컷에만 준다.
  ③ **미국판에 한국 카드.** 2026-12-02 #66 에서 미국판 컷③에 한국 장마감 카드가 들어갔다.
     `MKT_KEY` 가 바뀌어도 한국 전용 키가 미국판에 남지 않는지 본다.

`plan()` 은 파일 없이 **캡처 성공한 키 집합**만으로 정해진다 — 그래서 여기서 바로 잡을 수 있다.
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from social import shots as S                      # noqa: E402

KR = {'bigcap', 'breadth', 'flow', 'heatmap', 'losers', 'newhigh', 'rule',
      'sector_strong', 'sector_weak', 'theme', 'trend_kr', 'week52'}
US = {'bigcap', 'breadth', 'heatmap', 'losers', 'newhigh', 'rule',
      'sector_strong', 'sector_weak', 'theme', 'trend_us', 'turnover_us', 'week52'}

# 한국에만 있는 캡처 키 — 미국판에 하나라도 보이면 #66 재발이다.
KR_ONLY = {'flow', 'trend_kr', 'ix_kr', 'ix_kq'}

# (이름, 캡처 성공 집합, 시장) — 캡처가 **빠진 날**이 결함이 나던 날이다.
CASES = [
    ('KR 전부', KR, 'KR'),
    ('KR trend 누락', KR - {'trend_kr'}, 'KR'),
    ('KR trend·flow 누락', KR - {'trend_kr', 'flow'}, 'KR'),
    ('US 전부', US, 'US'),
    ('US trend 누락', US - {'trend_us'}, 'US'),
    ('US trend·turnover 누락', US - {'trend_us', 'turnover_us'}, 'US'),
]


def _plan(have, mkt, regime=''):
    return S.plan(set(have), set(S.CUT_SHOT), mkt, regime)


def _topics(keys):
    return [S.TOPIC.get(k, k) for k in keys]


@pytest.mark.parametrize('name,have,mkt', CASES)
@pytest.mark.parametrize('regime', ['', 'down'])
def test_한_컷_안에_같은_주제가_두_장_들어가지_않는다(name, have, mkt, regime):
    for cut, keys in _plan(have, mkt, regime).items():
        t = _topics(keys)
        assert len(t) == len(set(t)), f'{name} · 컷 {cut} 에 같은 주제가 둘: {keys}'


@pytest.mark.parametrize('name,have,mkt', CASES)
@pytest.mark.parametrize('regime', ['', 'down'])
def test_같은_주제가_세_컷_이상에_걸리지_않는다(name, have, mkt, regime):
    """'52주 신고가' 가 세 번 나오면 "전체는 사이트에" 가 거짓말처럼 보인다."""
    where = {}
    for cut, keys in _plan(have, mkt, regime).items():
        for t in _topics(keys):
            where.setdefault(t, []).append(cut)
    bad = {t: c for t, c in where.items() if len(c) > 2}
    assert not bad, f'{name} · 세 컷 이상에 걸린 주제: {bad}'


@pytest.mark.parametrize('name,have,mkt', CASES)
def test_제_카드가_넉넉한_컷은_예비를_빌리지_않는다(name, have, mkt):
    """예비는 빈자리를 메우는 것 — 먼저 오는 컷의 몫이 아니다."""
    used = set()
    for cut, keys in _plan(have, mkt).items():
        fresh = [k for k in keys if S.TOPIC.get(k, k) not in used]
        spare = [k for k in keys if k not in fresh]
        assert not (spare and len(fresh) >= 2), \
            f'{name} · 컷 {cut} 은 제 카드가 {len(fresh)}장인데 예비 {spare} 까지 빌렸다'
        used.update(S.TOPIC.get(k, k) for k in fresh)


@pytest.mark.parametrize('name,have,mkt', [c for c in CASES if c[2] == 'US'])
@pytest.mark.parametrize('regime', ['', 'down'])
def test_미국판에_한국_전용_카드가_섞이지_않는다(name, have, mkt, regime):
    for cut, keys in _plan(have | KR_ONLY, mkt, regime).items():
        bad = KR_ONLY & set(keys)
        assert not bad, f'{name} · 미국판 컷 {cut} 에 한국 카드 {bad}'


@pytest.mark.parametrize('name,have,mkt', CASES)
def test_규칙_컷이_빈손으로_남지_않는다(name, have, mkt):
    """2026-12-04 #68 — 겹침을 막았더니 컷⑤가 규칙 카드 한 장만 남아 아래가 하얗게 비었다."""
    keys = _plan(have, mkt).get('rule') or []
    assert len(keys) >= 2, f'{name} · 컷⑤(rule)가 {keys} 뿐이다 — 아래가 빈다'


@pytest.mark.parametrize('name,have,mkt', [c for c in CASES if '전부' in c[0]])
@pytest.mark.parametrize('regime', ['', 'down'])
def test_캡처가_다_붙는_날은_겹침이_하나도_없다(name, have, mkt, regime):
    """2026-12-13 — ①②를 넣고도 '52주 신고가' 가 컷②와 컷⑤에 남았다. 원인은 산수다.

    쓸 수 있는 주제가 10개인데 컷들이 원하는 자리는 11개(컷② 3 + 컷③ 3 + 컷④ 3 + 컷⑤ 2)라,
    앞 컷이 세 장을 다 채우면 뒤 컷은 **반드시** 겹치는 예비를 빌린다. 어느 한 컷이 2장만
    가지면 10 = 10 이 되어 겹침이 0 이 된다 — 그래서 `plan()` 은 이미 2장을 쥔 컷이
    '이 주제를 놓치면 2장을 못 채우는 뒤 컷' 이 있을 때 세 장째를 양보한다.

    캡처가 **빠진 날**은 주제 수가 자리 수보다 적어 겹침 1개가 산수로 불가피하다
    (그 경우는 위 '세 컷 이상' 테스트가 상한을 지킨다). 캡처가 다 붙는 날 — 즉 평상시 —
    은 겹칠 이유가 없다.

    `heatmap` 은 예외다: 컷①(훅)과 컷②(히트맵)이 **일부러** 같은 그림을 쓴다.
    """
    where = {}
    for cut, keys in _plan(have, mkt, regime).items():
        for t in _topics(keys):
            where.setdefault(t, []).append(cut)
    bad = {t: c for t, c in where.items() if len(c) > 1 and t != 'heatmap'}
    assert not bad, f'{name} · 같은 주제가 두 컷에: {bad}'
