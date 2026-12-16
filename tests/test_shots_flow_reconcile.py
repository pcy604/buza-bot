# -*- coding: utf-8 -*-
"""컷③ 수급이 **한 출처**로만 말하는지 · 컷⑤ 칩이 요일을 거짓말하지 않는지 (2026-12-16 차니 ②④).

실물 쇼츠에서 잡힌 것 — 한 장 안에서 카드는 `기관 +1,444억`(화면), 아래 캡션은
`기관 +2,154억`(스냅샷) 이라고 말했다. `reconcile` 이 **외국인만** 화면 값으로 덮었기
때문이다. 그리고 컷⑤ 는 `칩 = 금요일(12-15) 판정` 이라고 나갔다 — 12-15 는 화요일이다.
"""
from social import card9 as C9
from social import shots as SH


def _fa(**kw):
    """재료 — 스냅샷(마감 확정치)에서 온 수급. 기타는 나머지 셋의 잔차다."""
    fg, inst, retl = -9_320.0, 2_154.0, -2_066.0
    return dict(flow_today={'외국인': [fg, '-9,320억'], '기관': [inst, '+2,154억'],
                            '개인': [retl, '-2,066억'],
                            '기타': [-(fg + inst + retl), '+9,232억']}, **kw)


def _seen(**kw):
    """화면에서 읽은 값 — 아직 장중 잠정치인 사이트."""
    return dict(flow_fgn=('외국인', -8_617.0), flow_inst=('기관', 1_444.0),
                flow_retl=('개인', 37.0), **kw)


def test_every_investor_moves_together_so_one_card_has_one_source():
    ft = SH.reconcile(_fa(), _seen())['flow_today']
    assert ft['외국인'][0] == -8_617.0
    assert ft['기관'][0] == 1_444.0, '외국인만 덮으면 카드와 캡션이 서로 다른 말을 한다'
    assert ft['개인'][0] == 37.0


def test_the_residual_is_dropped_rather_than_left_not_adding_up():
    """기타는 `-(개인+외국인+기관)`. 다른 주체가 바뀌면 그대로 둘 수 없다."""
    ft = SH.reconcile(_fa(), _seen())['flow_today']
    assert '기타' not in ft, '잔차가 남으면 네 주체의 합이 0 이 아니게 된다'


def test_nothing_is_dropped_when_the_screen_already_agrees():
    """사이트가 마감 확정치를 보면 바뀔 것이 없다 — 그때는 기타가 살아 있어야 한다."""
    same = dict(flow_fgn=('외국인', -9_320.0), flow_inst=('기관', 2_154.0),
                flow_retl=('개인', -2_066.0))
    ft = SH.reconcile(_fa(), same)['flow_today']
    assert ft['기타'][0] == 9_232.0
    assert ft['외국인'][0] == -9_320.0


def test_an_investor_the_screen_does_not_show_is_removed_not_kept_stale():
    ft = SH.reconcile(_fa(), dict(flow_fgn=('외국인', -8_617.0)))['flow_today']
    assert '기관' not in ft and '개인' not in ft and '기타' not in ft


def test_the_chip_says_the_real_weekday_not_always_friday():
    assert C9._basis_chip('2026-12-15') == '12-15(화) 종가', '12-15 는 화요일이다'
    assert C9._basis_chip('2026-12-14') == '12-14(월) 종가'


def test_a_friday_basis_is_still_called_friday():
    assert C9._basis_chip('2026-12-11') == '금요일(12-11)'
