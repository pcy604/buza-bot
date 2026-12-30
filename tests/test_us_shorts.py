"""미국 시황 쇼츠 — 2026-12-23 판에서 나온 결함이 다시 나가지 않는지."""
import pytest

from social import script as SC
from social import shots as SH
from social import sources as SRC


def _rec(**ik):
    return dict(kind='daily', date='2026-12-23', facts=dict(
        indices=[dict(name='S&P500', d1=0.8, close=7378.4), dict(name='나스닥', d1=1.1, close=25029.0)],
        internals_us=dict(dict(basis='d1', asof='2026-12-23'), **ik)))


def test_stale_us_report_makes_no_video():
    assert SRC.us_stale(_rec()) == ''
    assert SRC.us_stale(_rec(basis='w1'))
    assert SRC.us_stale(_rec(asof='2026-12-22'))
    r = _rec(); r['facts']['indices'][1]['d1'] = None
    assert '전날 종가' in SRC.us_stale(r)
    assert SRC.us_stale(dict(_rec(basis='w1'), kind='kr')) == ''


@pytest.mark.parametrize('kind', ['kr', 'daily'])
def test_a_falling_new_high_is_never_read_as_a_gain(kind):
    fa = dict(kind=kind, regime='up', sectors_up=[('기술', 1.0)], sectors_dn=[], gainers=[], new_high_names=[dict(name='CSCO', ret=-0.3), dict(name='AAPL', ret=1.3)], new_high_n=2,
              breadth={}, plan={}, gate=dict(rows=[]), us_megacaps=[dict(name='NVDA', d1=4.4)])
    c = SC.cut_leaders(fa)
    assert 'CSCO' not in c.say and 'AAPL 1.3% 올랐습니다' in c.say, c.say


def test_small_moves_say_their_direction():
    assert SC._dirword(0.1) == '강보합' and SC._dirword(-0.1) == '약보합'
    assert SC._dirword(0) == '보합' and SC._dirword(1.1) == '상승' and SC._dirword(-1.1) == '하락'


def test_screen_from_another_edition_is_not_mixed_in():
    fa = dict(sectors_up=[('반도체', 3.0)], gainers=[dict(name='AAA', ret=9.0)])
    assert SH.other_day(fa, dict(sector_up=('비철금속', 6.1)))
    assert not SH.other_day(fa, dict(sector_up=('반도체', 3.1), gainer=('AAA', 9.1)))
    assert not SH.other_day(fa, {})


def test_a_tiny_gap_is_not_drawn_as_a_full_bar():
    import re
    from social import card9 as C9
    w = lambda g: float(re.search(r'width:([\d.]+)%', C9._gauge([dict(lab='S&P500', gap=g, ok=False, last=7378)], '200일선', us=True))[1])
    assert w(-0.1) < 5 and w(-5.0) > 40


def test_us_rule_scene_never_talks_about_buying():
    row = dict(lab='S&P500', last=7378.44, ma=7385.37, date='2026-12-23')
    c = SC.cut_rule(dict(kind='daily', gate=dict(rows=[row], basis='2026-12-23')))
    text = ' '.join([c.say, c.note, c.big, c.big_label])
    assert '부근' in c.say and '7,385' in c.note and not any(w in text for w in ('매수', '중지', '코스피')), text


def test_same_edition_is_kept_when_a_misc_sector_leads():
    """12-29·12-30 한국판 — 화면 1위 '기타 전기장비' 는 대본용 업종에서 빠진 것일 뿐 같은 판이다."""
    fa = dict(sectors_up=[('엔터(음반)', 8.1)], sector_top='기타 전기장비', gainers=[dict(name='강원에너지', ret=30.0)])
    seen = dict(sector_up=('기타 전기장비', 9.7), gainer=('강원에너지', 30.0))
    assert not SH.other_day(fa, seen)
    assert SH.reconcile(fa, seen)['sectors_up'][0] == ('엔터(음반)', 8.1)
    assert SH.other_day(fa, dict(sector_up=('비철금속', 6.1)))


def test_a_number_inside_a_sector_name_is_not_a_figure():
    count = lambda s: len(SC._NUM.findall(SC._TERM.sub('△', s)))
    assert count('2차전지 6.4%로 가장 셌습니다.') == 1
    assert count('2차전지 6.4%, 반도체 3.1% 올랐습니다.') == 2
