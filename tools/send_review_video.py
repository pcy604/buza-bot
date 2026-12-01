# -*- coding: utf-8 -*-
"""검사판 쇼츠를 소유자에게 보낸다 — **못 보냈으면 0 이 아닌 값으로 끝난다** (2026-12-01).

왜 생겼나
  album-preview 워크플로에 이런 줄이 있었다:

      python -c "... RS.send_video(config.OWNER_CHAT, ...)" && echo '영상 발송'

  `send_video` 는 실패해도 **예외를 내지 않고 False 를 돌려줄 뿐**이라, OWNER_CHAT 이
  비어 있어도 파이썬은 0 으로 끝나고 `&& echo '영상 발송'` 이 찍혔다. 보낸 적 없는 것을
  보냈다고 적는 로그는 없느니만 못하다 — 사람이 그걸 믿고 확인을 건너뛴다.

지금
  ① 받는 사람이 없으면 ::error 를 찍고 2
  ② 파일이 없거나 비었으면 3
  ③ send_video 가 False 면 4
  성공했을 때만 '영상 발송' 을 찍는다.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # tools/ 에서 돌려도 config 를 찾게


def main(argv) -> int:
    mp4 = Path(argv[1] if len(argv) > 1 else '/tmp/review/shorts.mp4')
    cap = argv[2] if len(argv) > 2 else '쇼츠 검사판 · 발행 아님'
    import config
    chat = os.environ.get('OWNER_CHAT', '').strip() or str(getattr(config, 'OWNER_CHAT', '') or '')
    if not chat:
        print('::error::OWNER_CHAT 이 비어 있다 — 영상을 보낼 곳이 없다. '
              'GitHub 저장소 Settings → Secrets and variables → Actions 에 OWNER_CHAT 을 넣을 것'
              '(2026-11-30 에 config.py 하드코딩을 뺐고, 그 뒤로 비어 있었다). '
              '영상 자체는 review-shorts 브랜치에 올라가 있다.')
        return 2
    if not mp4.exists() or mp4.stat().st_size < 1024:
        print(f'::error::영상이 없다: {mp4} ({mp4.stat().st_size if mp4.exists() else "없음"} 바이트)')
        return 3
    import report_shorts as RS
    if not RS.send_video(chat, mp4, cap):
        print('::error::텔레그램 발송 실패 — 토큰·chat_id 를 확인할 것')
        return 4
    print(f'영상 발송 · {mp4.stat().st_size / 1e6:.1f}MB')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
