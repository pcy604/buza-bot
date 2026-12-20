"""2026-12-20 — 쇼츠 한 컷에 두 날짜 금지: 스냅샷 시장 폭·신고가가 다른 날이면 받지 않는다."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from social import sources as S  # noqa: E402


def _raw(snap):
    ik = dict(breadth_all=dict(up=500, down=400, flat=100), universe=1000,
              new_high_52w=dict(n=7))
    rec = dict(date='2026-12-18', facts=dict(internals_kr=ik, ctx={}))
    return dict(rec=rec, plan={}, flow={}, daily={}, snap=snap)


def _snap(asof, stale=False):
    return dict(asof=asof, internals_asof=asof, internals_stale=stale,
                breadth=dict(up=1, down=1, flat=1, n=3, rate=33.3, down_rate=33.3, flat_rate=33.3),
                hilo=dict(daily=dict(n=99)))


def test_같은_날이면_스냅샷을_쓴다():
    c = S.facts('kr', raw=_raw(_snap('2026-12-18')))
    assert c['breadth']['new_high'] == 99


def test_다른_날이면_리포트_값():
    c = S.facts('kr', raw=_raw(_snap('2026-12-17')))
    assert c['breadth']['new_high'] == 7


def test_낡음_표시면_리포트_값():
    c = S.facts('kr', raw=_raw(_snap('2026-12-18', stale=True)))
    assert c['breadth']['new_high'] == 7
