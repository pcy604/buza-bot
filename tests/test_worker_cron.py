# -*- coding: utf-8 -*-
"""webhook/worker.js 정시 작업 — 일주일을 5분씩 돌려 무엇이 언제 깨워지는지 본다(네트워크 없음, fetch 를 가로챈다)."""
import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
JS = r"""
import fs from 'node:fs';
const src = fs.readFileSync(process.argv[1], 'utf8');
const w = (await import('data:text/javascript;base64,' + Buffer.from(src).toString('base64'))).default;
let now, out = [];
globalThis.fetch = async (url, o) => { out.push([now.toISOString().slice(0, 16), url, JSON.parse(o.body)]); return { ok: true }; };
const env = { GH_TOKEN: 'x', GH_REPO: 'o/bot', DASH_REPO: 'o/dash' };
for (let t = Date.UTC(2026, 11, 21); t < Date.UTC(2026, 11, 28); t += 300000) {      // 월 00:00 ~ 일 24:00 UTC
  now = new Date(t); await w.scheduled({ scheduledTime: t }, env, {});
}
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def week():
    node = shutil.which("node")
    if not node:
        pytest.skip("node 없음")
    r = subprocess.run([node, "--input-type=module", "-e", JS, str(ROOT / "webhook" / "worker.js")],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def _wf(week, name):
    return [t for t, u, b in week if u.endswith(f"/o/dash/actions/workflows/{name}/dispatches")]


def test_plan_once_a_week_after_rs(week):
    assert _wf(week, "live-plan.yml") == ["2026-12-26T09:25"]                          # KST 토 18:25, 한 번만
    assert _wf(week, "rs-refresh.yml") == ["2026-12-25T21:40", "2026-12-26T03:10"]     # KST 토 06:40·12:10


def test_order_bot_check_right_after_the_open(week):
    assert _wf(week, "live-heartbeat.yml") == [f"2026-12-{d}T00:25" for d in range(21, 26)]   # KST 평일 09:25


def test_site_heal_every_15_min(week):
    t = _wf(week, "site-heal.yml")
    assert len(t) == 7 * 24 * 4 and {x[-2:] for x in t} == {"05", "20", "35", "50"}


def test_existing_jobs_unchanged(week):
    assert _wf(week, "market-report.yml").count("2026-12-21T06:45") == 1
    kinds = Counter(b["inputs"]["kind"] for _, u, b in week if u.endswith("market-report.yml/dispatches"))
    assert kinds == {"kr": 20, "daily": 5}
    bot = Counter(b["event_type"] for _, u, b in week if u.endswith("/o/bot/dispatches"))
    assert bot == {"market": 45, "tick": 28}
