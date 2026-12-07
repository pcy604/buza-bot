# -*- coding: utf-8 -*-
"""브랜드 이름 한 곳 (2026-12-07 차니 — "봇 사용자명 변경하는게 나을 듯").

왜 한 곳인가
  이 문자열이 두 저장소 10곳에 손으로 박혀 있었다 — 바꾸는 날 하나라도 빠뜨리면 죽은 링크가
  사이트·설명서·카드에 남는다. 여기 한 줄만 고치면 전부 따라온다.

⚠️ 봇 사용자명(@handle)은 **바꿀 수 없다.**
  텔레그램 공식 문서(core.telegram.org/bots/features): "Unlike the bot's name, the username
  cannot be changed later – so choose it carefully." BotFather 에 /setname(표시 이름)은 있어도
  /setusername 은 없다. 2026-12-07 에 확인했다.

  그래서 이름을 바꾸려면 **새 봇을 만드는 수밖에 없다**(/newbot). 그 대가가 크다:
    · 토큰이 새로 난다 — 배포 비밀값(TELEGRAM_TOKEN)을 갈아야 한다.
    · **기존 구독자에게 먼저 말을 걸 수 없다.** 텔레그램은 사용자가 /start 로 봇을 먼저
      열어야 봇이 메시지를 보낼 수 있다. chat_id 를 그대로 옮겨도 소용없다 —
      **구독자 전원이 새 봇을 직접 열어야 한다.**
    · 옛 봇을 /deletebot 으로 지우면 그 이름은 즉시 풀려 누구나 가져간다. 지우지 말고
      "새 봇으로 옮겼습니다 → @새이름" 만 답하는 안내 봇으로 남겨 두는 편이 안전하다.

  → 구독자가 적을 때(지금)만 쌀 수 있는 공사다. 결정은 차니가 한다.
     표시 이름은 이미 STOCK STUDIAN 이고, 사람들은 @이름을 타이핑하지 않고 링크를 누른다.
     옮기기로 하면: ① /newbot 으로 새 이름 확보 ② HANDLE 과 stock-dashboard `brand.HANDLE`
     을 같은 값으로 ③ TELEGRAM_TOKEN 교체 ④ 옛 봇을 안내 봇으로 전환.
"""

HANDLE = 'buza_alarm_bot'            # ← 새 봇을 만든 날 여기와 stock-dashboard/brand.py 를 같이
NAME = 'STOCK STUDIAN'               # 표시 이름(BotFather /setname) — 2026-12-07 변경 완료
AT = f'@{HANDLE}'
URL = f'https://t.me/{HANDLE}'
UA = f'stock-studian-bot/1.0 (contact via Telegram {AT}) requests/python'
