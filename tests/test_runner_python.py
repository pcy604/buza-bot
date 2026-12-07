# -*- coding: utf-8 -*-
"""러너 파이썬으로도 **문법이 통하는지** (2026-12-07).

여기서 막는 사고
  `social/card9.py` 에 `f"<b{' class=\'w\'' if … else ''}>"` 가 있었다. f-string 식 안의
  역슬래시는 **3.12 부터만** 되는 문법(PEP 701)이고, Actions 러너는 3.11 이다.
  그래서 러너에서는 card9 가 통째로 SyntaxError 였고 **쇼츠가 매일 조용히 실패했다** —
  시황 글은 정상 발송돼서 더 안 보였다(12-07 미국판: '시황 발송 1건' 바로 위에
  `::error::쇼츠 v3 실패: SyntaxError`).

  개발 컨테이너는 3.13 이라 로컬 테스트는 전부 통과했다. 그래서 **버전을 맞춰** 검사한다.
  워크플로의 `python-version` 을 읽어서 쓰므로, 러너를 올리면 이 검사도 따라 올라간다.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def runner_version() -> str:
    """run.yml 이 러너에 깔라고 적은 파이썬 버전."""
    y = (ROOT / '.github/workflows/run.yml').read_text(encoding='utf-8')
    m = re.search(r"python-version:\s*'([0-9]+\.[0-9]+)'", y)
    assert m, 'run.yml 에서 python-version 을 못 찾았다 — 이 검사가 무엇을 기준 삼을지 모른다'
    return m.group(1)


def test_the_whole_repo_compiles_on_the_version_the_runner_uses():
    ver = runner_version()
    exe = shutil.which(f'python{ver}')
    if not exe:
        pytest.skip(f'python{ver} 이 이 환경에 없다 — 러너 기준 검사를 건너뛴다'
                    f'(현재 {sys.version_info.major}.{sys.version_info.minor})')
    r = subprocess.run([exe, '-m', 'compileall', '-q', '.',
                        '-x', r'(\.venv|__pycache__|\.git|node_modules)'],
                       cwd=ROOT, capture_output=True, text=True, timeout=300)
    out = (r.stdout + r.stderr).strip()
    assert not out, f'러너 파이썬 {ver} 에서 문법이 안 통하는 파일이 있다:\n{out}'
