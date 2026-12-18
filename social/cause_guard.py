# -*- coding: utf-8 -*-
"""원인 한 줄 가드 — LLM은 원인 구절만, 숫자는 정본만 (2026-12-18).

왜 이 구조인가
  쇼츠 훅의 '재료는 X.' 한 줄은 그날 지수가 왜 움직였는지를 말한다. LLM에게
  문장을 통째로 맡기면 날짜·수치·종목명을 그럴듯하게 지어낼 수 있고, 쇼츠는
  틀린 숫자 하나가 품질 전체를 무너뜨린다. 그래서 역할을 나눈다.

    LLM   : 당일 기사 제목 목록에서 **원인 구절 1개**(15자 내외)와 근거 기사
            번호만 고른다. 재료 연결만 시킨다.
    가드  : 구절을 기계 검사한다. 하나라도 걸리면 그날 원인 줄은 **생략**한다
            (빈칸이 틀린 이유보다 낫다 — market_why.py 와 같은 원칙).
    정본  : 화면·자막·음성의 숫자는 기존처럼 스냅샷 필드에서만 온다.

  검사는 LLM 후보뿐 아니라 기존 정규식 추출(`sources._news`)에도 똑같이 건다.
  추출기가 숫자를 지워서 통과시키는 일(세탁)을 막기 위해서다 — 숫자가 든
  구절은 지워서 쓰는 게 아니라 버린다.

검사 목록 (`validate` 가 문제 목록을 돌려준다. 빈 목록 = 통과)
  ① 숫자·퍼센트·날짜 표현이 구절에 있으면 폐기
  ② 종목명이 구절에 있으면 폐기 (그날 정본에 오른 종목 이름 + 티커 모양)
  ③ 구절이 근거 기사 제목에 **글자 그대로** 없으면 폐기 (지어낸 원인 차단)
  ④ 기사 날짜가 리포트 장 날짜와 다르면 폐기 (날짜를 못 읽어도 폐기)
  ⑤ 출처가 없으면 폐기 (출처 표기 필수)
  ⑥ 방향이 지수와 반대면 폐기 (상승일에 하락 원인 구절 등)
"""
import json
import os
import re

# 구절 길이 — 15자 내외가 목표, 상한은 기존 추출 정규식(26자)과 맞춘다.
MIN_CH, MAX_CH = 3, 26

# ① 숫자·퍼센트·날짜. 아라비아 숫자 하나라도 있으면 폐기라 날짜 숫자도 같이 걸린다.
#   숫자 없는 날짜 낱말(오늘·어제·내일·간밤)도 날짜 주장이라 같이 막는다.
_NUM = re.compile(r'\d|%|퍼센트|bp\b|포인트', re.I)
_DATE_WORD = re.compile(r'오늘|어제|내일|간밤|전일|당일|금일|작일|이번\s*주|지난\s*주|'
                        r'[월화수목금토일]요일')
# ② 티커 모양(대문자 2~5자). 지표·기관 약어는 원인이 될 수 있어 허용한다.
_TICKER = re.compile(r'\b[A-Z]{2,5}\b')
_TICKER_OK = {'PCE', 'CPI', 'PPI', 'FOMC', 'FED', 'GDP', 'AI', 'IT', 'ECB', 'BOJ',
              'OPEC', 'IMF', 'SEC', 'ETF', 'IPO', 'M&A', 'S&P', 'KOSPI', 'KOSDAQ'}
# ⑥ 방향 낱말 — stock-dashboard market_why.py 의 _UPW/_DNW 와 같은 목록.
_UPW = ('급등', '상승', '강세', '랠리', '반등', '치솟', '↑')
_DNW = ('급락', '하락', '약세', '폭락', '추락', '↓')


def _norm(s) -> str:
    return re.sub(r'\s+', ' ', str(s or '')).strip()


def _article_day(article: dict) -> str | None:
    """기사 날짜 → 'MM-DD'. market_why 가 주는 '12-16 22:11' 과 ISO 둘 다 읽는다.

    못 읽으면 None — 날짜를 확인할 수 없는 기사는 재료가 되지 않는다(④).
    """
    d = str((article or {}).get('date') or '').strip()
    m = re.match(r'\d{4}-(\d{2}-\d{2})', d) or re.match(r'(\d{2}-\d{2})\b', d)
    return m.group(1) if m else None


def validate(phrase, article: dict, *, report_days, index_dir: str,
             stock_names=()) -> list:
    """원인 구절 후보 검사. 통과하면 [], 아니면 문제 목록(전부 한국어 한 줄씩).

    report_days: 허용하는 기사 날짜들 'YYYY-MM-DD' 목록. 한국판은 장 날짜 하나,
      미국판은 장 날짜와 그 다음 날(KST 아침 기사) 둘이다 — 호출 쪽이 정한다.
    index_dir: 'up' | 'down' | '' (보합이면 원인 줄을 만들지 않는다).
    stock_names: 그날 정본에 오른 종목 이름들. 구절에 섞이면 폐기한다.
    """
    bad = []
    p = _norm(phrase)
    art = article or {}
    title = _norm(art.get('title'))
    if not (MIN_CH <= len(p) <= MAX_CH):
        bad.append(f'구절 길이 {len(p)}자 (허용 {MIN_CH}~{MAX_CH}자)')
    if _NUM.search(p):
        bad.append('숫자·퍼센트 포함')
    if _DATE_WORD.search(p):
        bad.append('날짜 표현 포함')
    for nm in stock_names or ():
        nm = _norm(nm)
        if len(nm) >= 2 and nm in p:
            bad.append(f'종목명 포함: {nm}')
            break
    tick = [t for t in _TICKER.findall(p) if t not in _TICKER_OK]
    if tick:
        bad.append(f'종목 티커로 보이는 표기: {tick[0]}')
    if p and title and p not in title:
        bad.append('구절이 기사 제목에 없음')
    if not title:
        bad.append('기사 제목 없음')
    if not _norm(art.get('source')) or _norm(art.get('source')) == '-':
        bad.append('출처 없음')
    day = _article_day(art)
    allowed = {str(d)[5:10] for d in (report_days or []) if len(str(d)) >= 10}
    if day is None:
        bad.append('기사 날짜를 확인할 수 없음')
    elif allowed and day not in allowed:
        bad.append(f'기사 날짜 {day} ≠ 리포트 장 날짜 {sorted(allowed)}')
    if index_dir not in ('up', 'down'):
        bad.append('지수 방향이 없어 원인 줄을 만들지 않음')
    else:
        # 기사에 방향이 적혀 있으면(추출 경로) 그것부터, 구절·제목의 방향 낱말도 본다.
        adir = str(art.get('dir') or '')
        if adir in ('up', 'down') and adir != index_dir:
            bad.append('기사 방향이 지수와 반대')
        up = any(w in p for w in _UPW)
        dn = any(w in p for w in _DNW)
        if index_dir == 'up' and dn and not up:
            bad.append('상승일에 하락 원인 구절')
        if index_dir == 'down' and up and not dn:
            bad.append('하락일에 상승 원인 구절')
    return bad


# ── LLM 후보 받기 ────────────────────────────────────────────────────────────
PROMPT = """아래 기사 제목들에서 오늘 시장이 움직인 **원인 구절 하나**만 고른다.

규칙:
- 답은 JSON 한 줄만: {{"cause": "원인 구절", "article": 근거 기사 번호}}
- cause 는 기사 제목에 **글자 그대로 있는 표현**을 그대로 베낀다. 새로 지어내지 않는다.
- cause 는 15자 내외. 숫자·퍼센트·날짜·종목명을 넣지 않는다.
- 지수 방향과 반대 방향의 원인은 고르지 않는다.
- 마땅한 원인이 없으면 {{"cause": "", "article": 0}} 으로 답한다.

[확정 사실 — 방향만]
{facts}

[기사 제목]
{heads}
답:"""


def build_prompt(facts_line: str, articles: list) -> str:
    heads = '\n'.join(
        f"[{i}] {a.get('title', '')} ({a.get('source', '')} · {a.get('date', '')})"
        for i, a in enumerate(articles, 1))
    return PROMPT.format(facts=facts_line, heads=heads)


def parse_reply(text) -> tuple | None:
    """LLM 답 → (구절, 기사 번호 1부터). 모양이 다르면 None(= 그날 생략)."""
    t = str(text or '').strip()
    t = re.sub(r'^```(?:json)?|```$', '', t, flags=re.M).strip()
    m = re.search(r'\{.*\}', t, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None
    cause = _norm(d.get('cause'))
    try:
        n = int(d.get('article') or 0)
    except (TypeError, ValueError):
        return None
    if not cause or n < 1:
        return None
    return cause, n


def pick(facts_line: str, articles: list, *, report_days, index_dir: str,
         stock_names=(), llm) -> dict | None:
    """LLM에게 구절을 받아 가드를 통과한 것만 돌려준다. 실패하면 None(원인 줄 생략).

    검사에 걸리면 문제를 알려 주고 한 번만 고쳐 받는다(market_report.explain_move
    와 같은 방식). 그래도 안 되면 그날은 비운다 — 정규식 추출로 떨어지지 않는다.
    llm: 프롬프트 문자열 → 답 문자열. 테스트는 가짜 함수를, 운영은 gemini_llm 을 넣는다.
    """
    arts = [a for a in (articles or []) if _norm(a.get('title'))]
    if not arts or index_dir not in ('up', 'down'):
        return None
    prompt = build_prompt(facts_line, arts)
    for _attempt in (1, 2):
        try:
            reply = llm(prompt)
        except Exception as e:
            print(f'  [원인 한 줄] LLM 실패, 생략: {type(e).__name__}')
            return None
        got = parse_reply(reply)
        if not got:
            print('  [원인 한 줄] 답 모양이 달라 생략')
            return None
        cause, n = got
        if n > len(arts):
            bad = [f'없는 기사 번호 {n}']
        else:
            bad = validate(cause, arts[n - 1], report_days=report_days,
                           index_dir=index_dir, stock_names=stock_names)
        if not bad:
            a = arts[n - 1]
            return dict(cause=cause, source=_norm(a.get('source')),
                        dir=index_dir, title=_norm(a.get('title')),
                        date=str(a.get('date') or ''))
        print(f'  [원인 한 줄] 가드 탈락: {bad}')
        prompt += '\n[직전 답의 문제 — 고쳐서 다시]\n' + '\n'.join(f'- {b}' for b in bad)
    return None


def gemini_llm(prompt: str) -> str:
    """운영용 LLM 호출 — voice.py 와 같은 키·모델 설정(config)을 쓴다.

    키가 없으면 예외를 낸다. 호출 쪽(sources)이 키 유무로 이 경로를 켤지 정한다.
    """
    import config
    if not config.GEMINI_KEY:
        raise RuntimeError('GEMINI_KEY 없음')
    from google import genai
    cl = genai.Client(api_key=config.GEMINI_KEY)
    model = os.environ.get('SHORTS_CAUSE_MODEL') or config.GEMINI_MODEL
    r = cl.models.generate_content(model=model, contents=prompt)
    return r.text or ''
