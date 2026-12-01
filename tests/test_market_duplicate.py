# -*- coding: utf-8 -*-
"""같은 시황이 두 번 가지 않는가 (2026-12-02 — 차니 "뭐이리 많이 와?").

2026-12-01 21:15 과 21:20 두 실행이 **같은 미국 시황을 각각** 보냈다.
사진 4장짜리 카드뉴스가 두 번, 8장이 갔다.

원인은 '언제 찍느냐' 하나다. 보냈다는 표시(user_prefs)는 실행이 **끝날 때** 원격에 올라가는데,
카드뉴스 캡처가 6분 걸려 5분 간격의 다음 실행이 **옛 상태를 받아** 또 보냈다.
→ 표시는 **보내기 전에**, 그리고 캡처보다 **먼저** 찍어야 한다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import market            # noqa: E402
import prefs             # noqa: E402

REC = dict(kind='daily', date='2026-12-01', generated='2026-12-01 21:10',
           markdown='# 미국 장 마감\n본문', facts={'narrative': {'text': 'x'}})


def _stub(monkey_order: list):
    """market 의 바깥 호출을 전부 가짜로 — 무슨 순서로 불렸는지만 적는다."""
    market.fetch = lambda timeout=20: {'latest_daily': REC}
    market._album = lambda rec: (monkey_order.append('capture'), ['a.png'] * 4)[1]
    market._send_album = lambda c, r, p: (monkey_order.append('send'), True)[1]
    market._send_one = lambda c, r, d='': (monkey_order.append('send'), True)[1]


def test_the_claim_is_written_before_the_slow_capture():
    """캡처(6분)보다 **먼저** 찍어야 한다 — 중복은 바로 그 사이에 난다."""
    order = []
    _stub(order)
    seen = []
    market._claim = lambda c, k, d: (order.append('claim'), seen.append((c, k, d)), True)[2]
    market.subscribers = lambda: [9]
    prefs._set(9, tz='Asia/Seoul', market_sent_daily=None)
    market._due = lambda rec, p, now=None: bool(rec)
    assert market.deliver() == 1
    assert order[:3] == ['claim', 'capture', 'send'], order
    assert seen == [(9, 'daily', '2026-12-01')]


def test_a_claim_already_taken_stops_the_second_send():
    """다른 실행이 이미 찍었으면 보내지 않는다 — 이게 없어서 8장이 갔다."""
    order = []
    _stub(order)
    market._claim = lambda c, k, d: (order.append('claim'), False)[1]
    market.subscribers = lambda: [9]
    prefs._set(9, tz='Asia/Seoul', market_sent_daily=None)
    market._due = lambda rec, p, now=None: bool(rec)
    assert market.deliver() == 0
    assert order == ['claim'], f'찍힌 뒤에도 뭔가 했다: {order}'


def test_a_failed_send_gives_the_claim_back():
    """못 보냈는데 '보냄'으로 두면 그날은 영영 안 간다 — 되돌린다."""
    order = []
    _stub(order)
    market._send_album = lambda c, r, p: False
    market._send_one = lambda c, r, d='': False
    market._claim = lambda c, k, d: True
    back = []
    market._release = lambda c, k, prev: back.append((c, k, prev))
    market.subscribers = lambda: [9]
    prefs._set(9, tz='Asia/Seoul', market_sent_daily='2026-11-28')
    market._due = lambda rec, p, now=None: bool(rec)
    assert market.deliver() == 0
    assert back == [(9, 'daily', '2026-11-28')], back


def test_local_mark_is_written_even_when_the_remote_is_unreachable():
    """원격을 못 읽어 _claim 이 통과해도 로컬에는 찍어야 한다.

    안 찍으면 매 실행이 다시 보낸다 — 고치려던 것보다 나쁜 사고다(한 번 그렇게 짰다).
    """
    _stub([])
    market._claim = lambda c, k, d: True        # 원격 실패 → 막지 않고 통과
    market.subscribers = lambda: [9]
    prefs._set(9, tz='Asia/Seoul', market_sent_daily=None)
    market._due = lambda rec, p, now=None: bool(rec)
    assert market.deliver() == 1
    assert prefs.get(9).get('market_sent_daily') == '2026-12-01'
