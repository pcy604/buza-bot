# -*- coding: utf-8 -*-
"""브랜드 이름 한 곳 (2026-12-07 차니 — "봇 사용자명 변경하는게 나을 듯").

왜 한 곳인가
  표시 이름은 BotFather 에서 STOCK STUDIAN 으로 바꿨는데 **사용자명(@handle)** 은 아직 옛
  이름이다. 그 문자열이 두 저장소 10곳에 손으로 박혀 있었다 — 바꾸는 날 하나라도 빠뜨리면
  죽은 링크가 사이트·설명서·카드에 남는다. 여기 한 줄만 고치면 전부 따라온다.

바꾸는 절차 (차니가 직접 — BotFather 는 사람만 쓸 수 있다)
  ① 텔레그램에서 @BotFather → /setusername → 이 봇 선택 → 새 사용자명 입력.
     사용자명은 **전 세계에서 유일**해야 하고 반드시 `bot` 으로 끝난다.
  ② 아래 HANDLE 을 그 이름으로 바꾸고, stock-dashboard `tg_link.BOT` 도 같은 값으로.
  ③ ⚠️ 옛 사용자명은 **즉시 풀려 누구나 가져갈 수 있다.** 이미 뿌린 링크(설명서 PDF·SNS·
     명함)는 그 순간부터 남의 봇으로 갈 수 있다. 바꾸고 나면 옛 이름을 **여분 봇으로 선점**해
     두는 편이 안전하다(BotFather 에서 새 봇을 만들어 옛 이름을 붙여 둔다).
  ④ 토큰·chat_id 는 바뀌지 않는다 — 봇은 그대로고 이름표만 바뀐다. 기존 구독자도 그대로다.
"""

HANDLE = 'buza_alarm_bot'            # ← BotFather 에서 바꾼 뒤 여기와 tg_link.BOT 을 같이 고친다
NAME = 'STOCK STUDIAN'               # 표시 이름(BotFather /setname) — 2026-12-07 변경 완료
AT = f'@{HANDLE}'
URL = f'https://t.me/{HANDLE}'
UA = f'stock-studian-bot/1.0 (contact via Telegram {AT}) requests/python'
