# -*- coding: utf-8 -*-
"""히트맵만 폰 폭(398 CSS px·dsf 4)으로 분리 캡처하는가 (2026-12-18).

600px 캡처(report_album · social/auto)는 글로벌 마켓 3열·오늘의 시장 2×4 반응형
레이아웃을 의도한 폭이다. 뷰포트 전체를 폰 폭으로 바꾸면 히트맵 외 다른 컷이
깨지므로, `width` 캡처에서는 'heatmap' 키만 따로 찍고 나머지는 종전 그대로여야
한다. 실제 Streamlit 캡처 없이 `_page` 를 가짜로 바꿔 호출 인자만 검증한다.
"""
import os
import sys
import types
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from social import shot as SH  # noqa: E402


class _Loc:
    def count(self):
        return 1

    def nth(self, _i):
        return self

    def filter(self, **_kw):
        return self

    @property
    def first(self):
        return self

    @property
    def last(self):
        return self


class _Page:
    def locator(self, _sel):
        return _Loc()

    def screenshot(self, **_kw):
        pass

    def add_style_tag(self, **_kw):
        pass


class _Browser:
    def close(self):
        pass


def _install_fakes(monkeypatch, fail_phone_heatmap=False):
    """_page 호출 (url, size) 를 기록하고, 캡처 파일은 만들지 않는다."""
    calls = []
    state = {'failed': False}

    def fake_page(_pw, url, **size):
        size.pop('ready', None)
        calls.append((url, dict(size)))
        if (fail_phone_heatmap and size.get('width') == SH.HEATMAP_PHONE_WIDTH
                and not state['failed']):
            state['failed'] = True
            raise RuntimeError('폰 폭 페이지 실패(테스트)')
        return _Browser(), _Page()

    fake_pw = types.ModuleType('playwright.sync_api')
    fake_pw.sync_playwright = lambda: _Ctx()
    monkeypatch.setitem(sys.modules, 'playwright.sync_api', fake_pw)
    monkeypatch.setattr(SH, '_page', fake_page)
    monkeypatch.setattr(SH, 'read_facts', lambda _p: {})
    monkeypatch.setattr(SH, '_zoom', lambda _p: None)
    monkeypatch.setattr(SH, '_save', lambda _loc, out: out)
    monkeypatch.setattr(SH, '_clip_between',
                        lambda _p, _a, _z, _pad, out, width=1300: out)
    return calls


class _Ctx:
    def __enter__(self):
        return object()

    def __exit__(self, *_a):
        return False


def test_capture_size_unchanged_for_existing_calls():
    # 기존 호출 세 가지의 뷰포트는 종전 값 그대로여야 한다.
    assert SH._capture_size(width=600) == {'width': 600, 'height': 9000, 'dsf': 2}
    assert SH._capture_size(mobile=True) == {'width': 430, 'height': 9000,
                                             'mobile': True, 'dsf': 3}
    assert SH._capture_size() == {'width': 1300, 'height': 6000}
    # 폰 폭 히트맵 전용 조합만 새로 생긴다.
    assert SH._capture_size(mobile=True, width=398, dsf=4) == {
        'width': 398, 'height': 9000, 'dsf': 4, 'mobile': True}


def test_width600_splits_only_heatmap_kr_and_us(monkeypatch, tmp_path):
    for mkt, suffix in (('KR', ''), ('US', '?home=US')):
        calls = _install_fakes(monkeypatch)
        got = SH.shot_cards(['global', 'heatmap', 'today'], out_dir=tmp_path,
                            mkt=mkt, width=600)
        assert set(got) == {'global', 'heatmap', 'today'}
        assert len(calls) == 2, calls
        # ① 나머지 컷 — 종전 600px·dsf 2, 모바일 UA 없음
        assert calls[0][0].endswith(suffix)
        assert calls[0][1] == {'width': 600, 'height': 9000, 'dsf': 2}
        # ② 히트맵만 — 폰 폭 398·dsf 4·모바일 UA, 시장 주소는 동일하게 유지
        assert calls[1][0].endswith(suffix)
        assert calls[1][1] == {'width': 398, 'height': 9000, 'dsf': 4,
                               'mobile': True}
        # 파일명도 갈린다(600폭 card_w_* vs 폰 폭 card_m_heatmap.png)
        assert Path(got['global']).name == 'card_w_global.png'
        assert Path(got['heatmap']).name == 'card_m_heatmap.png'


def test_mobile_shorts_split_keeps_other_cards_at_430(monkeypatch, tmp_path):
    # 쇼츠 폰 폭 캡처(mobile)에서도 히트맵만 398·dsf 4 로 분리하고,
    # 나머지 카드는 종전 430·dsf 3 그대로다.
    calls = _install_fakes(monkeypatch)
    got = SH.shot_cards(['flow', 'heatmap'], mobile=True, out_dir=tmp_path)
    assert set(got) == {'flow', 'heatmap'}
    assert [c[1] for c in calls] == [
        {'width': 430, 'height': 9000, 'mobile': True, 'dsf': 3},
        {'width': 398, 'height': 9000, 'dsf': 4, 'mobile': True}]
    # 히트맵만 단독으로 찍으면 페이지 한 번으로 끝난다.
    calls = _install_fakes(monkeypatch)
    SH.shot_cards(['heatmap'], mobile=True, out_dir=tmp_path)
    assert [c[1] for c in calls] == [{'width': 398, 'height': 9000,
                                      'dsf': 4, 'mobile': True}]
    # 히트맵 없는 600px 캡처는 한 페이지 그대로다.
    calls = _install_fakes(monkeypatch)
    SH.shot_cards(['global', 'today'], out_dir=tmp_path, width=600)
    assert [c[1] for c in calls] == [{'width': 600, 'height': 9000, 'dsf': 2}]


def test_phone_heatmap_failure_falls_back_to_original_width(monkeypatch, tmp_path):
    calls = _install_fakes(monkeypatch, fail_phone_heatmap=True)
    got = SH.shot_cards(['global', 'heatmap'], out_dir=tmp_path, width=600)
    assert set(got) == {'global', 'heatmap'}   # 한 장도 빠지지 않는다
    assert [c[1]['width'] for c in calls] == [600, 398, 600]
    assert Path(got['heatmap']).name == 'card_w_heatmap.png'
