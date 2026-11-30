# -*- coding: utf-8 -*-
"""스크립트형 테스트 하위 프로세스에서 **바깥 호출을 막는다** (2026-11-30).

`tests/test_scripts.py` 가 각 스크립트를 별도 프로세스로 돌리는데, 그 프로세스에는
conftest 의 `_no_network` 픽스처가 걸리지 않는다(픽스처는 pytest 안에서만 산다).
파이썬이 시작할 때 자동으로 import 하는 `sitecustomize` 를 PYTHONPATH 로 끼워 넣어
같은 차단을 건다. 그래야 "테스트가 바깥에 안 나간다" 가 추측이 아니라 사실이 된다.

BUZA_TEST_ALLOW_NET=1 이면 걸지 않는다(`pytest --net`).
"""
import os

if os.environ.get('BUZA_TEST_NO_NET') == '1':
    import socket

    for _v in ('HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy'):
        os.environ.pop(_v, None)       # 프록시를 타고 나가는 길도 막는다

    class _Blocked(RuntimeError):
        pass

    _real = socket.socket.connect

    def _connect(self, address, *a, **kw):
        # ⚠️ localhost 를 통째로 허용하면 막은 게 아니다 — 이 컨테이너의 HTTPS 프록시가
        #    127.0.0.1 에 떠 있어서 모든 바깥 호출이 그리로 나간다(2026-11-30 실측:
        #    차단을 켰는데도 요청이 프록시까지 가서 403 을 받아 왔다).
        #    유닉스 소켓(파일 경로)만 통과시킨다.
        host = address[0] if isinstance(address, tuple) else address
        if isinstance(host, str) and host.startswith('/'):
            return _real(self, address, *a, **kw)
        raise _Blocked(f'테스트에서 바깥 호출: {address} — 가짜 응답을 넣거나 tests/test_scripts.py 의 NET 에 올릴 것')

    _real_gai = socket.getaddrinfo

    def _getaddrinfo(host, *a, **kw):
        # 이름 해석부터 막는다 — 안 그러면 DNS 실패('Name or service not known')가 먼저 나서
        # 왜 실패했는지가 안 보인다(2026-11-30 실측).
        if isinstance(host, str) and host not in ('localhost', '127.0.0.1', '::1'):
            raise _Blocked(f'테스트에서 바깥 호출: {host} — 가짜 응답을 넣거나 '
                           f'tests/test_scripts.py 의 NET 에 올릴 것')
        return _real_gai(host, *a, **kw)

    socket.getaddrinfo = _getaddrinfo
    socket.socket.connect = _connect
