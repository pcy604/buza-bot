"""웹훅 원문은 이벤트 파일로만 읽는다 — 워크플로 env·run 에 옮겨 담지 않는다."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_workflows_do_not_copy_the_payload():
    bad = []
    for f in sorted((ROOT / '.github' / 'workflows').glob('*.yml')):
        for n, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
            if re.search(r'\$\{\{[^}]*(client_payload|toJSON\(\s*github(\.event)?\s*\))', line):
                bad.append(f'{f.name}:{n}')
    assert not bad, bad


@pytest.mark.parametrize('event,want', [
    ({'client_payload': {'update': {'message': {'text': '안녕'}}}}, {'update': {'message': {'text': '안녕'}}}),
    ({'client_payload': {'tick': True}}, {'tick': True}),
    ({'client_payload': {'market': True}}, {'market': True}),
    ({'client_payload': {}}, None),
    ({'client_payload': None}, None),
    ({'schedule': '7 15 * * *'}, None),
])
def test_payload_is_read_from_the_event_file(tmp_path, monkeypatch, event, want):
    import run
    p = tmp_path / 'event.json'
    p.write_text(json.dumps(event, ensure_ascii=False), encoding='utf-8')
    monkeypatch.setenv('GITHUB_EVENT_PATH', str(p))
    got = run._event_payload()
    assert (json.loads(got) if got else None) == want


def test_no_event_file_means_cron(monkeypatch):
    import run
    monkeypatch.delenv('GITHUB_EVENT_PATH', raising=False)
    assert run._event_payload() == ''
