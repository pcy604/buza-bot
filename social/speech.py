# -*- coding: utf-8 -*-
"""자막 문장 → 음성 문장. 숫자 읽기와 발음 사전만 한다 (2026-11-30).

왜 떼어 냈나
  `sihwang.say()` 는 두 가지를 섞어 하고 있었다.
    ① 숫자·영문 약어를 귀로 들리게 바꾸기      — 모든 음성에 필요하다
    ② `~했다.` → `~했습니다.` 기계 치환        — **글 문장을 억지로 말로 바꾸는 것**
  ②가 숏츠에서 '낭독 티'의 원인이었다(차니 2026-11-30). 숏츠 대본은 처음부터
  구어체로 쓰므로(`social/script.py`) ②가 필요 없다. 그래서 ①만 `read()` 로 떼어 내고
  ②는 글(스레드·네이버) 낭독용 `say()` 에만 남긴다.

  `sihwang.LEX` · `sihwang.say` · `sihwang.lint_say` 는 이 모듈로 옮겨졌고
  옛 이름으로도 계속 불린다(report_shorts 가 `from social.sihwang import LEX` 로 쓴다).
"""
import re

_DIG = '영일이삼사오육칠팔구'

# 2026-11-28 발음 사전 — 영문 약어·티커를 TTS 가 철자대로/영어식으로 읽어 'AI가 읽는 티'가 났다.
#   긴 것부터 바꾼다(S&P500 이 S&P 보다 먼저). 새 약어가 자막에 나오면 lint 가 잡는다 → 여기 추가.
LEX = [('S&P500', '에스앤피 오백'), ('S&P', '에스앤피'), ('KOSPI', '코스피'), ('KOSDAQ', '코스닥'),
       ('NASDAQ', '나스닥'), ('VIX', '빅스'), ('WTI', '더블유티아이'), ('PCE', '피씨이'), ('CPI', '씨피아이'),
       ('PPI', '피피아이'), ('FOMC', '에프오엠씨'), ('ETF', '이티에프'), ('AI', '에이아이'), ('RS', '알에스'),
       # 2026-12-04 — 미국 업종명에 자주 나오는 것들(IT서비스·EV·반도체 장비). 철자 읽기보다 자연스럽다.
       ('IT', '아이티'), ('EV', '이브이'), ('PC', '피씨'), ('OS', '오에스'), ('M&A', '엠앤에이'),
       ('MDD', '최대 낙폭'), ('CAGR', '연평균 수익률'), ('YoY', '전년 대비'), ('EPS', '이피에스'), ('PER', '퍼'),
       ('PBR', '피비알'), ('NVDA', '엔비디아'), ('TSLA', '테슬라'), ('AAPL', '애플'), ('MSFT', '마이크로소프트'),
       ('AMZN', '아마존'), ('GOOGL', '구글'), ('META', '메타'), ('SK하이닉스', '에스케이하이닉스'), ('LG', '엘지'),
       ('MU', '마이크론'), ('ORCL', '오라클'), ('AMD', '에이엠디'), ('LRCX', '램리서치'),
       # 한국 상장사의 영문 이름 — 2026-12-01 #35 에서 'LS ELECTRIC' 이 대본을 막았다.
       #   길이가 긴 것부터 둔다(치환은 위에서부터다 — 'LS' 가 먼저면 'LS ELECTRIC' 이 안 걸린다).
       ('LS ELECTRIC', '엘에스 일렉트릭'), ('POSCO', '포스코'), ('NAVER', '네이버'),
       ('HD현대', '에이치디현대'), ('HMM', '에이치엠엠'), ('SKC', '에스케이씨'),
       ('S-Oil', '에쓰오일'), ('KCC', '케이씨씨'), ('OCI', '오씨아이'), ('KT&G', '케이티앤지'),
       ('KT', '케이티'), ('KB', '케이비'), ('BNK', '비엔케이'), ('DGB', '디지비'), ('JB', '제이비'),
       ('CJ', '씨제이'), ('GS', '지에스'), ('DL', '디엘'), ('LX', '엘엑스'), ('LS', '엘에스'),
       ('SK', '에스케이'), ('HD', '에이치디'), ('F&F', '에프앤에프'), ('BGF', '비지에프'),
       ('5주선', '5 주선'), ('200일선', '200일 선'),   # 2026-11-30 '오주선' 으로 붙어 읽혔다
       ('$', ' 달러 '), ('&', ' 앤 '), ('·', ', '), ('→', ', 그리고 '), ('~', '에서 '), ('%p', '퍼센트포인트')]


def say_int(n: str) -> str:
    """한국어 수사. 만 이상은 조·억·만으로 끊는다.

    2026-11-28 '17,250' 을 TTS 가 '일만 칠천…'·'십칠 쉼표 이백오십'으로 읽었다.
    """
    try:
        v = int(n)
    except ValueError:
        return n
    if v >= 10000:
        out = []
        for unit, base in (('조', 10**12), ('억', 10**8), ('만', 10**4)):
            q_, v = divmod(v, base)
            if q_:
                out.append(say_int(str(q_)) + unit)
        if v:
            out.append(say_int(str(v)))
        return ' '.join(out)
    units = ['', '십', '백', '천']
    out, s = '', str(v)
    for i, c in enumerate(s):
        d, u = int(c), units[len(s) - 1 - i]
        if d == 0:
            continue
        out += ('' if (d == 1 and u) else _DIG[d]) + u
    return out or '영'


def say_date(t: str) -> str:
    """'2026-11-12' → '십일월 십이일'. 연도는 읽지 않는다(같은 해라 군더더기)."""
    p = t.split('-')
    return f'{say_int(p[-2])}월 {say_int(p[-1])}일'


def say_num(s: str) -> str:
    """'−10.73%' → '마이너스 십 점 칠삼 퍼센트'. 숫자를 그냥 넘기면 TTS 가 제멋대로 읽는다."""
    def rd(m):
        sign = '마이너스 ' if m.group(1) in ('-', '−') else ('플러스 ' if m.group(1) == '+' else '')
        whole, frac, unit = m.group(2).replace(',', ''), m.group(3), m.group(4)
        out = sign + say_int(whole)
        if frac:
            out += ' 점 ' + ''.join(_DIG[int(c)] for c in frac)
        # 소수 뒤 단위를 붙여 두면 '2.9조' 가 '이 점 구조'(한 단어)로 읽힌다(2026-11-30 실측).
        #   소수가 있을 때만 띄운다 — 정수는 '이십오조' 가 맞는 읽기다.
        return out + ((' ' if frac else '') + unit if unit else '')
    # 날짜는 숫자 변환에서 먼저 빼 둔다 — '11-19' 가 '십일 마이너스 십구' 로 읽히던 것(2026-11-23).
    #   자리표시는 본문에 나올 수 없는 기호로 감싼다. 공백으로 감싸면 '5일 32bp' 같은
    #   평범한 숫자까지 날짜로 되돌려져 더 크게 망가진다.
    keep = []
    MK = '␟'

    def hide(m):
        keep.append(m.group(0))
        # 자리표시에 숫자를 쓰면 아래 숫자 변환이 그것까지 한글로 바꿔 복원이 깨진다.
        return f'{MK}{chr(ord("A") + len(keep) - 1)}{MK}'
    s = re.sub(r'\d{4}-\d\d-\d\d|\d\d-\d\d', hide, s)
    # 공백은 단위 묶음 **안**에 둔다 — 밖에 두면 단위가 없을 때도 공백을 먹어
    #   '5 주선' 이 '오주선' 으로 붙어 읽혔다(2026-11-30 실측).
    s = re.sub(r'([-−+]?)(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?'
               r'(?:\s*(퍼센트포인트|퍼센트|조|억|만|원|배|종목|종))?', rd, s)
    s = re.sub(MK + r'([A-Z])' + MK, lambda m: say_date(keep[ord(m.group(1)) - ord('A')]), s)
    return s.replace('%', ' 퍼센트').replace('조원', '조 원').replace('bp', '베이시스포인트')


def _short_numbers(text: str, aggressive: bool = False) -> str:
    """귀로 듣는 숫자는 짧게 — %는 소수 1자리, 지수·가격(세 자리↑)은 정수, 1만억↑ 은 조·억.

    aggressive=True(숏츠) 는 **모든** 소수를 1자리로 줄이고 `.0` 은 떼어 낸다.
    2026-11-30 실측: 'VIX 23.81' 이 '이십삼 점 팔일' 로 읽혀 귀에 걸렸다(소수 2자리는 숏츠에서 불필요).
    """
    text = re.sub(r'(\d+\.\d{2,})(?=\s*%)', lambda m: f'{float(m.group(1)):.1f}', text)
    if aggressive:
        text = re.sub(r'\d+\.\d{2,}', lambda m: f'{float(m.group(0)):.1f}', text)
        text = re.sub(r'(\d)\.0(?!\d)', r'\1', text)
    text = re.sub(r'(\d{1,3}(?:,\d{3})+|\d{3,})\.\d+', r'\1', text)
    return re.sub(r'([\d,]+)억',
                  lambda m: (lambda v: f"{v // 10000}조 {v % 10000}억" if v >= 10000 and v % 10000
                             else (f"{v // 10000}조" if v >= 10000 else m.group(0)))(int(m.group(1).replace(',', ''))),
                  text)


# 알파벳 한 글자의 한국어 이름 — 사전에 없는 **대문자 약어·미국 티커**를 철자로 읽는다.
_AL = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',
               ['에이', '비', '씨', '디', '이', '에프', '지', '에이치', '아이', '제이', '케이', '엘', '엠',
                '엔', '오', '피', '큐', '알', '에스', '티', '유', '브이', '더블유', '엑스', '와이', '제트']))
_UP = re.compile(r'[A-Za-z]+')


def _spell(text: str) -> str:
    """남은 **대문자 5글자 이하** 덩어리를 한글 철자로. (NTSK → 엔티에스케이)

    2026-12-04 — 미국판은 종목 이름이 전부 티커다. 사전에 없다고 음성에서 빼 버리니
    컷④가 "업종 전체 6% 상승" 같은 군말만 남았다(#70). 한국 뉴스가 미국 티커를 읽는
    방식이 철자 읽기다. 소문자가 섞였거나 6글자 이상이면 회사 이름일 가능성이 커서
    손대지 않는다 — 그런 건 여전히 음성에서 빼고 화면에만 남긴다.
    """
    def one(m):
        w = m.group(0)
        #   사전 치환 뒤 남은 조각까지 잡아야 한다 — 'NTSK' 는 LEX 가 SK 를 먼저 바꿔
        #   'NT에스케이' 가 되므로 단어 경계로는 안 걸린다(2026-12-04 실측).
        if len(w) > 5 or not w.isupper():
            return w          # 회사 이름일 가능성 — 철자로 읽으면 더 나쁘다. 음성에서 뺀다.
        return ''.join(_AL.get(c, c) for c in w)
    return _UP.sub(one, text)


def read(text: str) -> str:
    """**숏츠용** — 숫자·약어만 읽히게 바꾼다. 종결어미는 손대지 않는다(대본이 이미 구어체다)."""
    for a, b in LEX:
        text = text.replace(a, b)
    return say_num(_short_numbers(_spell(text), aggressive=True))


# 글 문장(평서 종결)을 음성으로 돌릴 때만 쓰는 치환. 숏츠는 쓰지 않는다.
_POLITE = (('했다.', '했습니다.'), ('이다.', '입니다.'), ('았다.', '았습니다.'), ('었다.', '었습니다.'),
           ('린다.', '립니다.'), ('린다 ', '립니다 '), ('없다.', '없습니다.'), ('있다.', '있습니다.'),
           ('아니다.', '아닙니다.'), ('아래다.', '아래입니다.'), ('위다.', '위입니다.'), ('였다.', '였습니다.'),
           ('랐다.', '랐습니다.'), ('렸다.', '렸습니다.'), ('졌다.', '졌습니다.'), ('된다.', '됩니다.'),
           ('난다.', '납니다.'), ('진다.', '집니다.'))


def say(text: str) -> str:
    """**글(스레드·네이버) 낭독용** — 평서 종결을 높임말로 바꾸고 숫자를 한글로."""
    t = read(text)
    for a, b in _POLITE:
        t = t.replace(a, b)
    return t


def readable(name: str) -> bool:
    """이 이름을 **소리 내어 읽을 수 있나** (2026-12-01).

    종목 이름은 끝이 없다 — 'LS ELECTRIC'·'POSCO홀딩스'·'SK스퀘어'. 사전에 없는 영문이 남으면
    TTS 가 철자로 읽어 '에스 에스 일렉트릭' 같은 소리가 나고, `lint` 가 발행을 막는다.
    2026-12-01 #35: 그날 강세 업종 대장주가 'LS ELECTRIC' 이라 대본 린트가 걸렸고,
    쇼츠가 통째로 **옛 v2(150초·6컷)** 로 떨어졌다. 보는 사람은 다른 상품을 받았다.

    → 이제 말할 이름은 **먼저 여기로 물어본다.** 못 읽으면 음성에서 빼고 화면에만 남긴다
      (어차피 '나머지는 사이트에서' 가 이 제품의 설계다).
    """
    return not re.search(r'[A-Za-z]{2,}', read(str(name or '')))


def lint(t: str) -> list:
    """음성 문장 점검 — 빈 목록이면 통과. '기계 낭독' 신호를 기계로 잡는다."""
    bad = []
    left = sorted(set(re.findall(r'[A-Za-z]{2,}', t)))
    if left:
        bad.append(f'사전에 없는 영문 {left} → LEX 추가')
    for sen in re.split(r'(?<=[.?!])\s+', t):
        if len(sen) > 60:
            bad.append(f'문장 {len(sen)}자(60↑ — 숨이 찬다): {sen[:24]}…')
        if len(re.findall(r'(?:퍼센트|원|달러|포인트|배)', sen)) > 3:
            bad.append(f'한 문장에 수치 4개↑(귀로 못 따라간다): {sen[:24]}…')
    if re.search(r'점 [영일이삼사오육칠팔구]{2,}', t):
        bad.append('소수 둘째 자리까지 읽음 — 자막 단계에서 소수 1자리로')
    return bad


# 읽기 속도 — 숏츠 길이 계산에 쓴다. TTS 가 돌면 실제 wav 길이로 덮어쓴다.
SEC_PER_CHAR = 0.19      # 2026-11-30 edge/Gemini 한국어 구어체 실측 5.3자/초 근방
CUT_PAD = 0.45           # 말 끝나고 쉬는 시간


def est_sec(spoken: str) -> float:
    """말할 문장 → 예상 길이(초). 음성 서버가 막힌 곳에서도 컷 길이를 정할 수 있게."""
    return round(len(re.sub(r'\s+', '', spoken or '')) * SEC_PER_CHAR + CUT_PAD, 2)
