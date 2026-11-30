# -*- coding: utf-8 -*-
"""스크립트형 테스트를 **각각 별도 프로세스로** 돌린다 (2026-11-30).

왜
  이 레포의 테스트 38개 중 35개는 `def test_` 가 없다. 모듈 본문에 assert 를 쓰고
  `python tests/test_x.py` 로 돌리는 형태다. pytest 는 그런 파일에서 **테스트를 0개 수집한다** —
  import 중에 assert 가 돌 뿐이라, 통과해도 집계되지 않고 실패하면 '수집 오류' 로만 보였다.
  실측(2026-11-30): `pytest tests` 가 실제로 센 것은 `test_snap_card.py` 3개뿐이었고
  나머지 35개는 통과도 실패도 세지 않았다. 14개는 import 단계에서 죽어 있었다.

  한 프로세스에서 같이 import 하면 서로 환경변수와 `sys.modules` 를 더럽힌다
  (예: test_owner.py 는 `os.environ.pop('OWNER_CHAT')` 뒤 config 기본값을 보는데,
   앞선 모듈이 이미 config 를 import 해 두면 값이 굳어 있다).
  → 설계대로 **따로 돌린다.** 격리가 완전하고, 파일마다 결과가 한 건씩 나온다.

느린 것·네트워크가 필요한 것
  `SLOW` 에 적은 파일은 `--net` 일 때만 돌린다. 기준은 "바깥 서버 없이는 의미가 없는 테스트".
  여기에 올려 두고 끝내지 말 것 — 가짜 응답으로 바꿀 수 있으면 바꾸는 쪽이 낫다.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import SCRIPT_TESTS

HERE = Path(__file__).parent
TIMEOUT = 180

# 바깥 서버가 있어야만 뜻이 있는 것들 — `pytest --net` 으로만 돈다.
#   여기 올려 두고 끝내지 말 것. 가짜 응답으로 바꿀 수 있으면 바꾸는 쪽이 낫다.
NET = set()


@pytest.mark.parametrize('name', SCRIPT_TESTS)
def test_script(name, request):
    net = request.config.getoption('--net')
    if name in NET and not net:
        pytest.skip('바깥 서버가 필요하다 — `pytest --net`')
    env = dict(os.environ)
    # 하위 프로세스에도 같은 차단을 건다 — 픽스처는 pytest 안에서만 산다(tests/_subproc/sitecustomize.py)
    env['BUZA_TEST_NO_NET'] = '0' if net else '1'
    env['PYTHONPATH'] = str(HERE / '_subproc') + os.pathsep + env.get('PYTHONPATH', '')
    r = subprocess.run([sys.executable, str(HERE / name)], env=env,
                       capture_output=True, text=True, timeout=TIMEOUT, cwd=str(HERE.parent))
    if r.returncode != 0:
        out = (r.stdout or '')[-2500:]
        err = (r.stderr or '')[-2500:]
        pytest.fail(f'{name} 실패(exit {r.returncode})\n--- stdout ---\n{out}\n--- stderr ---\n{err}')
