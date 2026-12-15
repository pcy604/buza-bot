# -*- coding: utf-8 -*-
"""테스트가 **설정 없이** 돌게 만든다 (2026-11-30).

왜 필요했나
  `tests/` 37개 중 **14개가 import 단계에서 죽어 있었다.** 거의 전부 같은 이유다 —
  `db.py` 가 모듈을 읽는 순간 `create_client(config.SUPABASE_URL, …)` 를 부르는데
  환경변수가 없으면 `supabase_url is required` 로 터진다. 테스트가 DB 를 쓰든 안 쓰든
  `import bot` 한 줄에 전부 걸렸다.

  그래서 "기존 테스트 통과" 를 아무도 확인할 수 없는 상태였다(2026-11-30 차니 지적).

여기서 하는 일 — **가짜 값을 넣어 import 가 되게만 한다.**
  · 환경변수: 형식만 맞는 더미(실제로 접속하지 않는다. supabase 클라이언트 생성은 네트워크 I/O 가 없다)
  · 네트워크: `requests` 와 `urlopen` 을 막는다. 테스트가 실수로 밖에 나가면 **조용히 느려지는 대신
    바로 터지게** 한다. 진짜로 밖에 나가야 하는 테스트는 `@pytest.mark.net` 을 달고 `--net` 으로 켠다.
  · 상태 파일: 레포에 커밋된 운영 상태(job_state.json 등)를 테스트가 덮어쓰지 않게 tmp 로 돌린다.

⚠️ 이 파일은 **import 를 되게 할 뿐 테스트를 통과시키지 않는다.** 가짜 값으로 통과하는 단언이
   생기면 그건 테스트가 아니라 장식이다. 지금 걸러진 것이 있으면 그 테스트에서 직접 고칠 것.
   (`OWNER_CHAT` 은 일부러 더미를 안 넣는다 — test_owner.py 가 "config 기본값을 쓰는가" 를 보는
    테스트라, 더미를 깔면 그 검사가 가짜로 깨진다.)

스크립트형 테스트
  이 레포의 테스트 38개 중 **35개는 `def test_` 가 없는 스크립트**다(모듈 본문에 assert 를 쓰고
  `python tests/test_x.py` 로 돌리는 형태). pytest 는 그런 파일에서 **테스트를 0개 수집한다** —
  import 하면서 assert 가 돌 뿐이다. 그래서 2026-11-30 이전까지 `pytest tests` 가 실제로 센 것은
  `test_snap_card.py` 3개뿐이었고, 나머지 35개는 통과도 실패도 집계되지 않았다.
  → `collect_ignore` 로 기본 수집에서 빼고 `tests/test_scripts.py` 가 **각각 별도 프로세스로** 돌린다.
    원래 설계대로(독립 실행) 돌아가고, 서로 환경변수를 더럽히지 않으며, 결과가 한 건씩 집계된다.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# ── ① import 만 되게 하는 더미 설정 ─────────────────────────────────────────
#   config.py 가 os.environ.get 으로 읽으므로 **config 가 import 되기 전에** 넣어야 한다.
#   conftest 는 테스트 모듈보다 먼저 읽히므로 여기가 그 자리다.
_DUMMY = {
    'SUPABASE_URL': 'https://dummy.supabase.co',   # 형식만 유효하면 된다(생성 시 접속 안 함)
    'SUPABASE_KEY': 'dummy-anon-key-for-tests',
    'TELEGRAM_TOKEN': '0:TEST',
    'GEMINI_KEY': 'dummy-gemini-key',
    'YOUTUBE_API_KEY': 'dummy-youtube-key',
    'DART_KEY': 'dummy-dart-key',
    'USE_WEBHOOK': '',
    'SHOW_QUALITY': '',
}
for k, v in _DUMMY.items():
    os.environ.setdefault(k, v)        # 진짜 값이 이미 있으면 건드리지 않는다

import pytest  # noqa: E402


def pytest_addoption(parser):
    parser.addoption('--net', action='store_true', default=False,
                     help='바깥으로 나가는 테스트(@pytest.mark.net)도 돌린다')


def pytest_configure(config):
    config.addinivalue_line('markers', 'net: 실제 네트워크가 필요하다 (--net 으로만 실행)')


def pytest_collection_modifyitems(config, items):
    if config.getoption('--net'):
        return
    skip = pytest.mark.skip(reason='네트워크가 필요하다 — `pytest --net` 으로 실행')
    for item in items:
        if 'net' in item.keywords:
            item.add_marker(skip)


# ── ② 바깥으로 못 나가게 ───────────────────────────────────────────────────
class OutboundBlocked(RuntimeError):
    """테스트가 밖으로 나가려 했다. 가짜 응답을 주입하거나 @pytest.mark.net 을 달 것."""


@pytest.fixture(autouse=True)
def _no_network(request, monkeypatch):
    if 'net' in request.keywords:
        return
    import requests

    def blocked(*a, **kw):
        raise OutboundBlocked(f'테스트에서 바깥 호출: {a[:2]}')
    for name in ('get', 'post', 'put', 'patch', 'delete', 'head', 'request'):
        monkeypatch.setattr(requests, name, blocked, raising=False)
    monkeypatch.setattr(requests.Session, 'request', blocked, raising=False)
    import urllib.request
    monkeypatch.setattr(urllib.request, 'urlopen', blocked, raising=False)


# ── ③ 레포에 커밋된 운영 상태 파일을 테스트가 덮지 않게 ─────────────────────
_STATE = ('job_state.json', 'news_log.json', 'verify_log.json', 'quality_log.json',
          'earnings_state.json', 'ir_site_state.json', 'deck_quota.json', 'deck_refresh.json',
          # 2026-12-15 추가. 이 목록에 없어서 8일짜리 장애가 났다 — test_kr_watch 가 SEC 응답을
          #   가짜로 바꾸면서 ir.CIK_CACHE 는 안 바꿔, 가짜 1종짜리 표가 진짜 cik_map.json 에
          #   쓰이고 그대로 커밋됐다(0227919). 미국 /report 가 전부 "지원할 수 없어요" 가 됐다.
          'cik_map.json')


@pytest.fixture(autouse=True)
def _keep_repo_state():
    """테스트 전후로 상태 파일 내용을 그대로 되돌린다.

    여러 테스트가 `json.dump(..., open('job_state.json','w'))` 를 그대로 호출한다.
    한 번 돌리면 레포가 더럽혀지고, CI 자동커밋이 그걸 올린 적이 있다.
    """
    saved = {p: (ROOT / p).read_bytes() for p in _STATE if (ROOT / p).exists()}
    yield
    for p, b in saved.items():
        if (ROOT / p).read_bytes() != b:
            (ROOT / p).write_bytes(b)


# ── ④ 스크립트형 테스트는 기본 수집에서 빼고 tests/test_scripts.py 가 따로 돌린다 ──────
def is_script_style(path: Path) -> bool:
    """`def test_` 가 하나도 없는 테스트 파일 = 스크립트형(모듈 본문에 assert)."""
    try:
        return 'def test' not in path.read_text(encoding='utf-8')
    except Exception:
        return False


SCRIPT_TESTS = sorted(p.name for p in Path(__file__).parent.glob('test_*.py')
                      if is_script_style(p))
collect_ignore = list(SCRIPT_TESTS)
