# -*- coding: utf-8 -*-
"""티커→CIK 표가 조용히 쪼그라드는 것을 막는다 (2026-12-15).

사고: 2026-12-07~15, 8일간 미국 종목 `/report` 가 전부 "🚫 지원할 수 없어요" 였다.
  `tests/test_kr_watch.py` 가 SEC 응답만 가짜로 바꾸고 `ir.CIK_CACHE` 는 안 바꿔,
  TSLA 1종짜리 가짜 표가 **레포의 진짜 cik_map.json 에 쓰이고 커밋됐다**(0227919).
  `_cik_map()` 의 신선도 판정이 파일 mtime 이라, CI 체크아웃이 매번 mtime 을 '지금' 으로
  찍어 TTL(7일)이 **영영 만료되지 않았다** → 다시 받지 않았다.
  → resolve_ticker('AAPL') = (None, None) → probe 하드 차단 → 사용자에게 거절 메시지.

여기서 지키는 것 세 가지. 하나라도 빠지면 같은 사고가 다시 난다.
"""
import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ir  # noqa: E402

BIG = {f'T{i:04d}': {'cik': i, 'name': f'Co {i}'} for i in range(ir.CIK_MIN_ROWS + 10)}


def _fake_sec(payload, calls):
    class R:
        def json(self):
            calls.append(1)
            return payload

        def raise_for_status(self):
            pass

    return lambda *a, **k: R()


def test_repo_cik_map_is_not_truncated():
    """레포에 커밋된 표가 1만종대인가 — 이 단언이 있었으면 12-07 커밋이 막혔다."""
    m = json.loads((ROOT / 'cik_map.json').read_text(encoding='utf-8'))
    assert len(m) >= ir.CIK_MIN_ROWS, f'cik_map.json 이 {len(m)}종뿐 — 가짜가 덮였는지 확인할 것'
    for t, cik in [('AAPL', 320193), ('TSLA', 1318605), ('NVDA', 1045810)]:
        assert m.get(t, {}).get('cik') == cik, f'{t} 가 틀리다: {m.get(t)}'


def test_small_cache_is_refetched_even_when_mtime_is_fresh(tmp_path, monkeypatch):
    """핵심 재발 방지 — **갓 받은 것처럼 보이는** 작은 캐시를 믿지 않는다.

    날짜로는 못 거른다(CI 체크아웃이 mtime 을 '지금'으로 찍는다). 크기로 거른다.
    """
    p = tmp_path / 'cik_map.json'
    p.write_text(json.dumps({'TSLA': {'cik': 1318605, 'name': 'Tesla, Inc.'}}), encoding='utf-8')
    assert time.time() - p.stat().st_mtime < ir.CIK_TTL, '전제: mtime 은 신선하다'
    monkeypatch.setattr(ir, 'CIK_CACHE', p)

    calls = []
    payload = {str(i): {'ticker': t, 'cik_str': v['cik'], 'title': v['name']}
               for i, (t, v) in enumerate(BIG.items())}
    monkeypatch.setattr(ir.requests, 'get', _fake_sec(payload, calls))

    m = ir._cik_map()
    assert calls, '작은 캐시인데 SEC 를 다시 부르지 않았다 — 이게 8일 장애의 원인이다'
    assert len(m) == len(BIG)
    assert len(json.loads(p.read_text(encoding='utf-8'))) == len(BIG), '복구분이 저장돼야 한다'


def test_big_cache_is_trusted(tmp_path, monkeypatch):
    """반대 방향 — 멀쩡한 캐시까지 매번 다시 받으면 SEC 를 때린다."""
    p = tmp_path / 'cik_map.json'
    p.write_text(json.dumps(BIG), encoding='utf-8')
    monkeypatch.setattr(ir, 'CIK_CACHE', p)
    calls = []
    monkeypatch.setattr(ir.requests, 'get', _fake_sec({}, calls))
    assert len(ir._cik_map()) == len(BIG)
    assert not calls, '멀쩡한 캐시를 두고 SEC 를 불렀다'


def test_small_fetch_never_overwrites_cache(tmp_path, monkeypatch):
    """받아온 쪽이 작으면 **쓰지 않는다** — 멀쩡한 표를 가짜로 덮는 게 사고의 본체였다."""
    p = tmp_path / 'cik_map.json'
    p.write_text(json.dumps(BIG), encoding='utf-8')
    monkeypatch.setattr(ir, 'CIK_CACHE', p)
    import os
    os.utime(p, (0, 0))                      # 캐시를 만료시켜 fetch 경로로 보낸다

    calls = []
    monkeypatch.setattr(ir.requests, 'get', _fake_sec(
        {'0': {'ticker': 'TSLA', 'cik_str': 1318605, 'title': 'Tesla, Inc.'}}, calls))

    with pytest.raises(RuntimeError):
        ir._cik_map()
    assert len(json.loads(p.read_text(encoding='utf-8'))) == len(BIG), '작은 응답이 캐시를 덮었다'


def test_tests_do_not_write_the_real_cik_map():
    """테스트가 진짜 파일에 쓰지 못하게 conftest 가 지키고 있는가."""
    import conftest
    assert 'cik_map.json' in conftest._STATE
