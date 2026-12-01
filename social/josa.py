# -*- coding: utf-8 -*-
"""한국어 조사 — 받침과 **문맥**으로 고른다 (2026-12-01).

왜 따로 뺐나
  `script.py` 가 받침만 보는 `_josa` 하나로 버티고 조사 중 일부는 문장에 박아 넣고 있었다.
  #31 실물 영상에서 이게 터졌다:

    "코스피 1.1% 올랐는데, **코스닥도** 0.3% 내렸습니다."

  코스피는 올랐고 코스닥은 내렸다 — 대조다. `도`(첨가)가 아니라 `은`(대조)이 맞다.
  받침만 보는 함수로는 절대 못 잡는다. **방향이 같은지**를 봐야 하는 문제다.

여기서 고르는 것
  ① 받침: 은/는 · 이/가 · 을/를 · 과/와 · 으로/로 · 아/야
  ② 문맥: `also()` — 같은 방향이면 `도`, 반대 방향이면 `은/는`

영문·숫자로 끝나는 이름
  **읽는 소리**로 판정한다. 'S&P500' → '에스앤피 오백' → 받침 없음 → `는`.
  (2026-11-30 자막에 'S&P500가' 가 찍혔다. 'S&P500' 글자 그대로면 '0' 이 마지막이라 판정 불가다.)
"""
import re

_HAN = re.compile(r'[가-힣]')


def _tail(w: str) -> int | None:
    """마지막 한글 음절의 종성 코드. 한글이 없으면 None(판정 불가).

    받침 있음 → 1~27, 없음 → 0. 'ㄹ' 받침은 8 이다(`로`/`으로` 예외에 쓴다).
    """
    from . import speech as SP
    w = str(w or '').strip()
    if w and not _HAN.search(w[-1]):
        w = SP.read(w)                      # 'S&P500' → '에스앤피 오백'
    m = None
    for ch in reversed(w):
        if '가' <= ch <= '힣':
            m = (ord(ch) - 0xAC00) % 28
            break
    return m


def _pick(w: str, has: str, no: str) -> str:
    t = _tail(w)
    return no if t is None else (has if t else no)


def eun(w: str) -> str:
    """주제·대조 — '코스닥은' / '코스피는'."""
    return _pick(w, '은', '는')


def i(w: str) -> str:
    """주격 — '전선이' / '반도체가'."""
    return _pick(w, '이', '가')


def eul(w: str) -> str:
    """목적격 — '5주선을' / '고점을'... '저가를'."""
    return _pick(w, '을', '를')


def gwa(w: str) -> str:
    """접속 — '기관과' / '개인와'→'개인과'? 아니다: 받침 없으면 '와'."""
    return _pick(w, '과', '와')


def ro(w: str) -> str:
    """방향·수단 — 'ㄹ 받침'은 '로' 다('은행으로' vs '서울로')."""
    t = _tail(w)
    return '로' if t in (None, 0, 8) else '으로'


def also(w: str, same_dir: bool) -> str:
    """**첨가냐 대조냐** — `도` 는 같은 방향일 때만 쓴다.

      코스피 상승 + 코스닥 상승 → "코스닥도 올랐습니다"   (첨가)
      코스피 상승 + 코스닥 하락 → "코스닥은 내렸습니다"   (대조)

    #31 영상의 "코스피 1.1% 올랐는데, 코스닥도 내렸습니다" 가 이 함수가 없어서 나왔다.
    """
    return '도' if same_dir else eun(w)


def and_list(ws: list) -> str:
    """['기관','개인'] → '기관과 개인'."""
    ws = [str(x) for x in ws if str(x or '').strip()]
    if not ws:
        return ''
    out = ws[0]
    for x, y in zip(ws, ws[1:]):
        out += gwa(x) + ' ' + y
    return out
