"""12-23 — 웹훅 등록이 비면 워커가 스스로 다시 등록한다(가짜 텔레그램으로만 확인)."""
import json
import pathlib
import shutil
import subprocess

import pytest

SRC = pathlib.Path(__file__).parents[1] / 'webhook' / 'worker.js'
ENV = dict(TELEGRAM_TOKEN='T', WEBHOOK_SECRET='s', WORKER_URL='https://w.example')


@pytest.mark.skipif(not shutil.which('node'), reason='node 없음')
@pytest.mark.parametrize('env,info,want,posts', [
    (ENV, {'ok': True, 'result': {'url': ''}}, 'restored', 1),
    (ENV, {'ok': True, 'result': {'url': 'https://w.example'}}, 'ok', 0),
    (ENV, {'ok': True, 'result': {'url': 'https://other.example'}}, 'ok', 0),
    (ENV, {'ok': False}, 'unknown', 0),
    (ENV, None, 'unknown', 0),
    ({**ENV, 'WEBHOOK_AUTO': 'off'}, {'ok': True, 'result': {'url': ''}}, 'skip', 0),
    ({k: v for k, v in ENV.items() if k != 'WORKER_URL'}, {'ok': True, 'result': {'url': ''}}, 'skip', 0),
])
def test_only_an_empty_webhook_is_restored(tmp_path, env, info, want, posts):
    (tmp_path / 'w.mjs').write_text(SRC.read_text(encoding='utf-8'), encoding='utf-8')
    (tmp_path / 't.mjs').write_text(f'''
import {{ ensureWebhook }} from './w.mjs';
const posts = []; const info = {json.dumps(info)};
console.log = () => {{}};
globalThis.fetch = async (u, o) => {{
  if (u.endsWith('getWebhookInfo')) {{ if (!info) throw new Error('x'); return {{ json: async () => info }}; }}
  posts.push(JSON.parse(o.body)); return {{ json: async () => ({{ ok: true }}) }};
}};
const r = await ensureWebhook({json.dumps(env)});
process.stdout.write(JSON.stringify([r, posts]));''', encoding='utf-8')
    out = json.loads(subprocess.run(['node', str(tmp_path / 't.mjs')], capture_output=True, text=True, check=True).stdout)
    assert out[0] == want and len(out[1]) == posts
    if posts:
        assert out[1][0] == {'url': 'https://w.example', 'secret_token': 's', 'allowed_updates': ['message']}
        assert 'drop_pending_updates' not in out[1][0], '밀린 메시지를 버리지 않는다'
