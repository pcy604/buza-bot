
## 프로젝트 스킬 (2026-11-06)
`.claude/skills/` 에 외부 스킬 13개 — 목록·사용 시점·원본은 `.claude/skills/README.md`. 특히 완료 보고 전 `verification-before-completion`, 버그엔 `systematic-debugging` 을 먼저 따른다.

## 테스트 (2026-11-30)

`python -m pytest tests -q` — **전부 통과해야 한다**(2026-12-22 313건 · 푸시마다 `tests` 워크플로가 3.11 로 돌린다). 설정·네트워크 없이 돈다.

- **테스트 38개 중 35개는 "스크립트형"** 이다 — `def test_` 가 없고 모듈 본문에 assert 를 쓴다.
  pytest 는 그런 파일에서 **테스트를 0개 수집한다.** 2026-11-30 이전까지 `pytest tests` 가 실제로
  센 것은 `test_snap_card.py` 3건뿐이었고, 14개는 import 단계에서 죽어 있었는데 아무도 몰랐다.
  → `tests/test_scripts.py` 가 각 스크립트를 **별도 프로세스로** 돌려 한 건씩 집계한다.
  새 테스트는 `def test_` 로 쓰는 쪽이 낫다(실패 지점이 바로 보인다). 스크립트형으로 써도 자동으로 돈다.
- **`tests/conftest.py` 가 더미 환경변수를 깐다**(SUPABASE_URL 등). `db.py` 가 import 시점에
  `create_client` 를 부르기 때문에, DB 를 안 쓰는 테스트도 이게 없으면 `import bot` 한 줄에 죽는다.
  ⚠️ 더미는 **import 를 되게 할 뿐이다.** 가짜 값으로 통과하는 단언이 생기면 그건 장식이다.
  `OWNER_CHAT` 은 일부러 더미를 안 넣는다(test_owner.py 가 config 기본값을 보는 테스트다).
- **바깥 호출은 막혀 있다.** pytest 안에서는 conftest 픽스처가, 하위 프로세스에서는
  `tests/_subproc/sitecustomize.py` 가 막는다(프록시 환경변수까지 지운다 — 이 컨테이너의
  HTTPS 프록시가 127.0.0.1 에 떠 있어 localhost 를 허용하면 막은 게 아니었다).
  진짜 네트워크가 필요하면 `tests/test_scripts.py` 의 `NET` 에 올리고 `pytest --net` 으로 돌린다.
  **거기 올려 두고 끝내지 말 것** — 가짜 응답으로 바꿀 수 있으면 바꾼다.
- 실패를 끄려고 단언을 낮추지 말 것. 2026-11-30 `test_nudge.py` 실패는 테스트가 아니라
  **코드가 틀린 것**이었다(bot.USAGE['/report'] 가 webhook/worker.js 와 어긋남).
