#!/usr/bin/env bash
# apt 설치 — 미러 하나가 느리다고 무인 실행이 뻗지 않게 (2026-12-01).
#
# 왜 생겼나
#   album-preview #32 가 `playwright install --with-deps chromium` 안에서
#   `fonts-ipafont-gothic` 을 받다가 apt 미러 타임아웃으로 죽었다. 쇼츠를 만드는 데
#   일본어 폰트는 필요 없다 — **없어도 되는 것 하나에 매일 발행이 걸리면 안 된다.**
#
# 하는 일
#   ① 짧은 타임아웃으로 3번까지 다시 시도(1회 실패가 대부분 일시적이다)
#   ② 2번째부터는 Azure 미러 대신 archive.ubuntu.com 으로 바꿔 본다
#   ③ 그래도 안 되면 **0 으로 끝낸다**(호출부가 없으면 없는 대로 가게). 쓴 쪽에서
#      정말 필요한 것은 설치됐는지 직접 확인할 것 — `need()` 가 그 용도다.
set -u
PKGS="$*"
[ -z "$PKGS" ] && exit 0
OPTS='-o Acquire::Retries=3 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20'
for try in 1 2 3; do
  if [ "$try" -eq 2 ]; then
    echo "  apt 미러를 archive.ubuntu.com 으로 바꿔 다시 시도"
    sudo sed -i 's|http://azure.archive.ubuntu.com|http://archive.ubuntu.com|g' \
      /etc/apt/sources.list /etc/apt/sources.list.d/*.sources 2>/dev/null || true
  fi
  # shellcheck disable=SC2086
  if sudo apt-get update -y -q $OPTS >/dev/null 2>&1 \
     && sudo apt-get install -y -q --no-install-recommends $OPTS $PKGS >/dev/null 2>&1; then
    echo "  apt ok: $PKGS"
    exit 0
  fi
  echo "::warning::apt 설치 $try 번째 실패: $PKGS"
  sleep $((try * 5))
done
echo "::warning::apt 설치 포기: $PKGS — 호출부가 꼭 필요하면 직접 멈출 것"
exit 0
