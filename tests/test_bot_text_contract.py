# -*- coding: utf-8 -*-
"""봇이 두 곳에서 말한다 — 같은 명령에 같은 말을 하는지 (2026-12-13).

사용자가 `/report` 를 누르면 **누가 답하느냐에 따라 다른 글**을 봤다.

- `webhook/worker.js` — Cloudflare 워커. 인자 없이 누른 명령은 여기서 **바로** 답장
  모드 안내를 보내고 GitHub 은 깨우지 않는다(빠른 길).
- `bot.py` — 실제 봇. 그 밖의 경우 사용법을 보낸다.

두 표가 어긋나도 **아무도 모른다.** 테스트가 하나도 없었다 — `webhook/` 은 2026-12-13
까지 tests 에서 한 번도 열리지 않았다. 실제로 어긋나 있던 것 둘:

  ① `/report` 사용법 — 워커는 '심층 리포트 … 한국은 /dashboard 삼성전자',
     bot.py 는 '종목 분석 카드 … 사전 계산 안 된 종목은 16장 리포트'.
  ② `/report` 접수 문구 — 워커만 '**12장** 리포트 준비 시작했어요' 인데
     bot.py 는 모든 자리에서 16장이고, 실제로 오는 것도 16장이다.

(2026-11-30 에도 같은 종류의 어긋남이 있었다 — 그때는 `test_nudge.py` 가 우연히 잡았다.
CLAUDE.md: "실패는 테스트가 아니라 **코드가 틀린 것**이었다".)

규칙: 워커는 bot.py 의 **부분집합**이어도 된다(새 명령을 워커에 다 실어야 하는 건 아니다).
다만 **워커가 말하는 명령은 bot.py 와 똑같이 말해야 한다.**
"""
import json
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

WORKER = os.path.join(ROOT, 'webhook', 'worker.js')


def _js_table(name: str) -> dict:
    """worker.js 의 `const <name> = { … };` 를 읽는다.

    JS 를 돌리지 않는다(node 가 없는 환경에서도 돌아야 한다). 표가 **리터럴**이라
    중괄호까지 잘라 JSON 으로 읽으면 된다 — 리터럴이 아니게 되면 여기서 바로 깨진다.
    """
    src = open(WORKER, encoding='utf-8').read()
    m = re.search(r'^const %s = \{$(.*?)^\};$' % re.escape(name), src, re.S | re.M)
    assert m, f'worker.js 에서 const {name} = {{ … }} 를 못 찾았다 — 표가 리터럴이 아니게 됐나?'
    body = re.sub(r'^\s*//.*$', '', m.group(1), flags=re.M)      # 주석 줄 제거
    body = re.sub(r',(\s*)$', r'\1', body.strip())               # 마지막 쉼표
    body = re.sub(r"'((?:[^'\\]|\\.)*)'", lambda g: json.dumps(g.group(1)
                                                               .replace('\\n', '\n')
                                                               .replace("\\'", "'")), body)
    return json.loads('{' + body + '}')


@pytest.fixture(scope='module')
def bot():
    import bot as B
    return B


def test_워커의_사용법_문구가_botpy_와_같다(bot):
    js = _js_table('USAGE')
    assert js, 'worker.js USAGE 가 비었다'
    for cmd, (txt, ph) in js.items():
        assert cmd in bot.USAGE, f'worker.js 에만 있는 명령 {cmd} — bot.py 가 모르는 명령을 안내한다'
        want_txt, want_ph = bot.USAGE[cmd]
        assert txt == want_txt, (
            f'{cmd} 사용법이 어긋난다.\n  worker.js: {txt!r}\n  bot.py   : {want_txt!r}')
        assert ph == want_ph, f'{cmd} 입력칸 예시가 어긋난다: {ph!r} vs {want_ph!r}'


def test_워커의_영문_사용법도_botpy_와_같다(bot):
    for cmd, txt in _js_table('USAGE_EN').items():
        assert cmd in bot.USAGE_EN, f'worker.js(영문)에만 있는 명령 {cmd}'
        assert txt == bot.USAGE_EN[cmd], (
            f'{cmd}(영문)가 어긋난다.\n  worker.js: {txt!r}\n  bot.py   : {bot.USAGE_EN[cmd]!r}')


def test_접수_문구의_리포트_장수가_실제와_같다(bot):
    """'12장 준비 시작' 이라고 해 놓고 16장을 보내면 그 자체로 거짓말이다."""
    ack = _js_table('ACK')['/report']
    n = re.search(r'(\d+)장', ack)
    assert n, f'접수 문구에 장수가 없다: {ack!r}'
    said = {m for m in re.findall(r'(\d+)장', bot.WELCOME + bot.USAGE['/report'][0])}
    assert said, 'bot.py 가 리포트 장수를 말하지 않는다 — 이 테스트의 전제가 깨졌다'
    assert n.group(1) in said, (
        f"worker.js 는 {n.group(1)}장이라는데 bot.py 는 {sorted(said)}장이라고 한다")


def test_빠른_시작에_적힌_명령은_전부_봇이_아는_명령이다(bot):
    """WELCOME 맨 위 4줄은 처음 보는 사람이 읽는 전부다 — 없는 명령이 있으면 안 된다."""
    head = bot.WELCOME.split('<b>전체 명령어</b>')[0]
    # `</b>` 같은 닫는 태그는 명령이 아니다 — 앞 글자가 `<` 면 뺀다
    cmds = {c for c in re.findall(r'(?:^|[^<\w])/([a-z]+)', head)}
    known = {c.lstrip('/') for c in bot.USAGE} | {
        c.lstrip('/') for c in re.findall(r"'(/[a-z]+)'", open(
            os.path.join(ROOT, 'bot.py'), encoding='utf-8').read())}
    missing = sorted(cmds - known)
    assert not missing, f'WELCOME 이 안내하는데 bot.py 에 없는 명령: {missing}'
