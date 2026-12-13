# -*- coding: utf-8 -*-
"""상태 저장소(Supabase state_files) — **공개 키로 붙으면 멈추는지** (2026-12-13).

여기서 막는 사고
  BUZA_ALARM 의 표는 전부 **RLS on · 정책 없음** 이다 — service_role 만 통과한다.
  그런데 공개(anon·publishable) 키로 SELECT 를 하면 거부가 아니라 **200 + 빈 배열**이 온다.
  같은 표를 쓰는 stock-dashboard 가 정확히 그 함정에 빠졌다(11-23~12-13, `⬇️ 원장 내려받기 0/7개`
  를 찍으며 3주 내내 초록불. 드러난 건 push 의 42501 뿐).
  여기서 같은 일이 나면 pull 이 상태를 **빈 것으로 받아** 그대로 병합·push 해서
  관심종목·명령 기록을 덮는다. 그래서 요청을 보내기 전에 키의 역할부터 본다.
"""
import base64
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import state_store as S                      # noqa: E402


def _jwt(role: str) -> str:
    """옛 Supabase 키 모양 — 서명은 검사하지 않으므로 아무 값이나 둔다."""
    def b(d):
        return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
    return b({'alg': 'HS256', 'typ': 'JWT'}) + '.' + b({'iss': 'supabase', 'role': role}) + '.sig'


@pytest.mark.parametrize('key,want', [
    ('sb_secret_abc', 'service'),
    (_jwt('service_role'), 'service'),
    ('sb_publishable_abc', 'anon'),
    (_jwt('anon'), 'anon'),
    (_jwt('authenticated'), 'anon'),
    ('', 'unknown'),
    ('nonsense', 'unknown'),
    ('eyJ-but-not-a-jwt', 'unknown'),
])
def test_key_role_reads_the_role_without_a_network_call(key, want):
    assert S.key_role(key) == want


def test_connecting_with_a_public_key_raises_instead_of_returning_an_empty_state(monkeypatch):
    """공개 키면 _sb() 가 **예외**를 낸다 — 조용히 빈 상태를 돌려주지 않는다."""
    import config
    monkeypatch.setattr(config, 'SUPABASE_URL', 'https://x.supabase.co', raising=False)
    monkeypatch.setattr(config, 'SUPABASE_KEY', 'sb_publishable_abc', raising=False)
    with pytest.raises(RuntimeError, match='공개'):
        S._sb()
