# -*- coding: utf-8 -*-
"""쇼츠 전용 대본 — 글(스레드·블로그)과 **따로** 만든다 (2026-11-30).

왜 떼어 냈나
  지금까지 숏츠 음성은 글 문장을 `~했다 → ~했습니다` 로 기계 치환한 것이었다(`sihwang.say`).
  읽어 보면 티가 난다 — 글은 한 문단에 숫자가 4~5개고 종결이 평서체라, 바꿔도 '낭독' 이다.
  실측 2026-11-23: 글을 그대로 읽어 6컷 190초(3분 10초).
  → 숏츠는 **처음부터 말로** 쓴다. 글 생성(`social/sihwang.py`)은 그대로 두고 여기서 따로.

구성 (목표 35~45초 · 4~5컷 · 컷당 숫자 1개 + 메시지 1개)
  ① 훅        오늘 가장 큰 변화 하나
  ② 왜        미국·반도체·환율 중 1~2개 (+ 기사 원인 구절·출처는 화면에만)
  ③ 국내 체감  시장 폭 · 주도 업종 (주도주는 화면에)
  ④ 내 규칙    plan_latest.json 기준 신규 매수 허가/보류 — **사실만**
  ⑤ 아웃트로

문체
  구어체 브리핑. 한 문장에 숫자 하나. 컷당 35~45자.
  **권유 금지** — "무엇을 샀다/팔았다 + 어떤 규칙 때문에" 는 쓰고 "그러니 당신도" 는 쓰지 않는다
  (stock_screener/CLAUDE.md 2026-11-22 차니 결정). `lint()` 가 발행 전에 막는다.
"""
import re
from dataclasses import dataclass, field, asdict

from .card9 import HEAT_N as _HEAT_N
from . import josa as J
from . import sources as SRC
from . import speech as SP

# 컷 길이 — 2026-12-02 차니 5: **전체 25~28초**로 압축한다(#51 은 36.9초였다).
#   5컷이면 컷당 5~5.6초, 한국어 TTS 가 초당 6.5자쯤이니 **24~36자**다.
#   예전 목표(35~45자)는 컷당 7.4초라 37초가 나왔다 — 쇼츠에서 그건 느리다.
# 아래 한도는 **리듬** 기준이지 사실 기준이 아니다. 2026-12-04 #67 에서
#   '외국인은 6,854억원을 샀습니다.'(19자)가 20자 미달로 **영상을 통째로 막았다.**
#   완결된 한 문장이 한 글자 짧다고 그날 쇼츠를 못 내는 건 비용이 이득보다 크다.
MIN_CH, MAX_CH = 18, 32
# 마지막 문장 — 차니가 정한 문구. 바꾸려면 여기만 고친다.
#   2026-12-01: '종목' 은 막연하다. **거기 가면 무엇이 있는지**를 적는다 — 쇼츠에서 일부만
#   보여 준 것(히트맵 전체·특징주·수급)을 그대로 가리켜야 누를 이유가 된다.
#   2026-12-02: 25~28초로 줄이면서 CTA 도 짧게. 무엇이 있는지는 컷③④의 유입 배지
#   (card9 `.nudge`)가 화면으로 계속 말한다 — 말로 다 읊을 필요가 없다.
CTA = '대시보드 기능·기록은 프로필 링크에서 무료입니다.'
AIM_LO, AIM_HI = 24, 34
# 결론 컷(⑤)만 한도가 넓다 — **판정과 CTA 를 둘 다** 실어야 한다.
#   CTA 가 길이에 밀려 빠지면 쇼츠를 본 사람이 사이트로 올 길이 없다(유입 0).
RULE_MAX = 52
# 컷마다 한도가 다르다 — 그 컷이 **반드시 실어야 하는 것**이 다르기 때문이다.
#   hook    : 코스피·코스닥 둘 다(2026-12-01 차니 "코스닥은 왜 언급 없는데?")
#   leaders : 업종 + **종목 이름 하나**(2026-12-01 차니 "'전선'이 아니라 '가온전선 15.6%'")
#   rule    : 판정 + CTA. 둘 중 하나라도 빠지면 그 컷이 할 일을 못 한다.
#   한도를 하나로 두고 깎았더니 그때마다 이것들이 조용히 빠졌다.
#   hilo    : 수급 + 업종. 둘 다 실어야 하고, 업종이 빈 날엔 수급 둘째 주체가 들어간다.
#   hook 은 2026-12-05 부터 **재료 한 줄**을 더 싣는다(지수 둘 + 왜). 그래서 한도가 넓다.
#   leaders 40 — '…올랐습니다.(서술형) + 반대로 …하락.(명사형)' 두 문장이 들어갈 폭.
CUT_MAX = {'hook': 48, 'breadth': 42, 'hilo': 40, 'leaders': 40, 'rule': RULE_MAX}
HOOK_MAX = CUT_MAX['hook']      # 옛 이름 — 테스트가 가리킨다
# 컷 하나가 6.6~9.4초. 총 길이는 **컷 수에 비례**해서 잰다 — 4컷인데 5컷 기준으로
#   재면 멀쩡한 대본이 '너무 짧다' 로 막힌다(2026-12-01).
# 2026-12-18 — 상한 완화(차니 지시). 미국판 12-17 대본이 35.9초로 34초 상한에 걸려
#   발행이 통째로 막혔다. 원래 스펙(35~45초) 안의 길이라, 평균 컷 상한을 올려
#   5컷 총 40초까지 허용한다. 늘어남을 막는 울타리는 컷 하나의 천장(SEC_CUT_HI)이다.
SEC_LO, SEC_HI = 3.4, 7.6
# 컷④ 만 **종목을 둘** 부른다(오른 것 하나 · 내린 것 하나) — 다른 컷은 하나다.
#   이름 하나가 1.3초쯤 되니 그만큼 길어지는 게 정상이다. 2026-12-10 실측 7.7초(한국)·
#   8.8초(미국). 미국이 더 긴 것은 TTS 가 티커를 철자로 읽기 때문이다
#   ('AVAV' → '에이브이에이브이' 8음절). 그건 따로 볼 문제고, 여기서 끄지 않는다.
# 컷 하나의 **천장**. SEC_HI 는 평균이고, 평균을 컷마다 들이대면 모든 컷이 평균 이하여야
#   한다는 모순이 된다(실제로 훅·규칙 컷은 늘 6.5초였는데, 합계만 보느라 아무도 몰랐다).
#   천장은 평균의 1.3배로 둔다 — 2026-12-10 미국판 컷④ 8.8초 같은 '혼자 늘어짐'을 잡는 선.
SEC_CUT_HI = 9.2
# 컷④ 만 **종목을 둘** 부른다(오른 것 하나 · 내린 것 하나) — 다른 컷은 하나다.
#   이름 하나가 1.3초쯤 되니 합계에서도 그만큼은 봐준다. 측정값에 맞춘 수가 아니라
#   '이 컷은 이름을 하나 더 부른다' 는 내용의 모양에서 나온 수다.
SEC_EXTRA = {'leaders': 2.0}
# 2026-12-05 — 상한 29 → 30. 훅에 **재료 한 줄**이 들어왔고(약한 점 보완), 글로벌 훅인 날은
#   나스닥·코스피·코스닥 세 지수를 다 말한다(차니: "코스닥은 왜 언급 없는데?").
#   그 1초가 '숫자만 읊는 영상'과 '왜가 있는 영상'을 가른다.
# ⚠️ 2026-12-15 — 이 수는 **손으로 적어 두면 `lint` 와 조용히 어긋난다.** 실제로 어긋나 있었다:
#   `lint` 는 컷 수에 비례해 `SEC_HI * n + SEC_EXTRA` 를 보므로 5컷이면 34.0초까지 통과시키는데,
#   여기 적힌 30.0 은 문서·테스트·`render` 의 실제 길이 검사가 본다. 12-15 한국판(33.8초)은
#   린트를 통과하면서 이 상한은 넘긴 상태였다 — 아무도 몰랐다.
#   그래서 **같은 식에서 뽑는다.** 늘어남을 막는 진짜 울타리는 컷 하나의 천장(SEC_CUT_HI)이다.
TOTAL_LO = 23.0                        # 목표 하한(문서·테스트가 쓰는 값)
TOTAL_HI = SEC_HI * 5 + SEC_EXTRA['leaders']   # = 40.0 · `lint` 의 5컷 상한과 같은 수

# 발행 전 금지어 — 개별 종목 매수·매도 권유(유사투자자문). 사실 기술은 허용.
BAN = re.compile(r'사세요|사야|사라|매수하세요|매수하라|매도하세요|팔아라|파세요|추천|담으|담아|'
                 r'들어가세요|지금이 기회|무조건|보장|확실히 오른|필수 매수')
# 글 문체(평서 종결)가 섞였는지 — 숏츠 대본에 있으면 기계 치환의 흔적이다
WRITTEN = re.compile(r'(했|이|았|었|였|진|난|없|있|린|졌|랐|렸|된)다[.!]')
_NUM = re.compile(r'[\d]+(?:[.,]\d+)*')
# 규칙·지표 **이름**에 든 숫자는 수치가 아니다 — '5주선'·'52주 신고가'·'거래대금 1위'.
#   이걸 세면 1문장 1숫자 검사가 이름 때문에 걸린다(2026-11-30).
_TERM = re.compile(r'(?:S&P|KOSPI|KOSDAQ|코스피|코스닥|나스닥|다우)\s*\d+'
                   r'|\d+\s*(?:주선|일선|거래일|주 신고가|주 신저가|주 고점|주 저점|주 평균|위|대|호)')


@dataclass
class Cut:
    key: str
    title: str
    say: str                      # 자막 = 음성 문장(같은 문장을 보여 준다 — 무음 시청이 많다)
    big: str = ''                 # 큰 숫자 하나
    big_label: str = ''
    big_tone: str = 'auto'        # auto(부호대로 색) | flat(등락이 아닌 값은 칠하지 않는다)
    note: str = ''               # 화면 보조 한 줄(출처·주도주)
    duo: dict | None = None      # 큰 숫자를 둘 나란히(코스피·코스닥) — 사이트 글로벌 마켓처럼
    badge: list = field(default_factory=list)   # (폐기) 그림 위에 겹치던 훅 배지
    ix: list = field(default_factory=list)      # 제목 옆 지수 칩 [{name,pct,tone,spark}×2]
    viz: dict = field(default_factory=dict)
    big_xs: bool = False          # 큰 숫자 축소(차트 3개 페이지 공간 확보)
    big_side: bool = False        # 큰 숫자를 제목 오른쪽에 둔다(2페이지 — 차트 공간 확보)

    @property
    def spoken(self) -> str:
        return SP.read(self.say)

    @property
    def sec(self) -> float:
        return SP.est_sec(self.spoken)


@dataclass
class Script:
    kind: str
    date: str
    regime: str
    cuts: list
    xcheck: list = field(default_factory=list)   # 캡션↔쇼츠 숫자 대조(sources.cross_check)
    title: str = ''
    desc: str = ''

    @property
    def sec(self) -> float:
        return round(sum(c.sec for c in self.cuts), 2)

    def dump(self) -> dict:
        d = asdict(self)
        d['cuts'] = [dict(asdict(c), spoken=c.spoken, sec=c.sec) for c in self.cuts]
        d['sec'] = self.sec
        return d


# ── 문장 조립 ────────────────────────────────────────────────────────────────
def _han_jong(w: str) -> bool:
    """마지막 글자에 받침이 있나 — '재료는 X이었습니다/였습니다' 를 고르려고."""
    ch = (w or '').strip()[-1:]
    return bool(ch) and '가' <= ch <= '힣' and (ord(ch) - 0xAC00) % 28 != 0


def _fit(primary: str, extras: list, cap: int = None) -> str:
    """주 문장 + 덧붙일 문장들 → 한도 안에 들어가게. 짧으면 더 붙이고, 넘치면 안 붙인다.

    `cap` 은 그 컷의 글자 한도(없으면 MAX_CH). 훅은 코스피·코스닥을 **둘 다** 실어야 해서
    한도가 넓은데(HOOK_MAX), 여기서 MAX_CH 로 자르면 둘째 지수가 조용히 빠진다
    — 2026-12-02 템포 압축 때 실제로 그렇게 빠졌다.
    """
    cap = MAX_CH if cap is None else cap
    aim_hi = max(AIM_HI, cap - 2)
    out = primary.strip()
    for e in extras:
        e = (e or '').strip()
        if not e or len(out) >= AIM_LO:
            if not e or len(out) + 1 + len(e) > aim_hi:
                continue
        if len(out) + 1 + len(e) <= cap:
            out = out + ' ' + e
    return out


def _fit_sec(primary: str, extras: list, cap: int = None, limit: float = None) -> str:
    """글자 수 **와 초** 둘 다 맞춘다.

    2026-12-10 — 글자 수만 보던 탓에 미국판 컷④ 가 33자인데 8.8초였다. TTS 가 티커를
    철자로 읽기 때문이다('AVAV' → '에이브이에이브이' 8음절). 같은 33자라도 한국 이름은
    6.9초다. 자수는 시간의 대리값일 뿐이고, 늘어지는지 아닌지는 **초**가 말한다.
    넘치면 뒤 문장부터 버린다 — 버린 내용은 화면에 그대로 남는다(이 제품의 설계다).

    ⚠️ 2026-12-14 — **모든 컷이 이걸 쓴다.** 12-10 에 컷당 천장(`SEC_CUT_HI`)을 린트에
    넣으면서 정작 줄이는 쪽은 컷④ 에만 달았다. 검사만 있고 지킬 수단이 없는 규칙이었다.
    오늘 훅이 8.43초(천장 8.4초)가 되자 `render` 가 ScriptError 로 막아 **하루치 쇼츠가
    통째로 안 나갔다** — 0.03초 때문에. 천장을 올려 끄는 게 아니라(CLAUDE.md '실패를
    끄려고 기준을 낮추지 말 것), 컷마다 천장을 지킬 수 있게 한다.
    """
    limit = SEC_CUT_HI if limit is None else limit
    out = _fit(primary, extras, cap=cap)
    while SP.est_sec(SP.read(out)) > limit:
        sens = [x for x in re.split(r'(?<=[.?!])\s+', out) if x.strip()]
        if len(sens) < 2:
            break                       # 한 문장만 남으면 더 못 줄인다 — 그건 린트가 잡는다
        out = ' '.join(sens[:-1])
    return out


def _pct(v, nd=1) -> str:
    return '-' if v is None else f'{v:+.{nd}f}%'


def _ab(v, nd=1) -> str:
    """부호 없는 크기 — '4.9% 올랐습니다' 처럼 동사가 방향을 말할 때."""
    return '-' if v is None else f'{abs(v):.{nd}f}'


def _abp(v, nd=1) -> str:
    """'4.9% ' 또는 **빈 문자열** — 값이 없으면 숫자 자리를 아예 비운다.

    2026-12-10 실측: 미국판 훅이 "S&P500 -% 보합." 으로 나갔다(`_ab(None)` = '-').
    '-%' 는 화면에서도 틀렸고 음성은 '마이너스 퍼센트'로 읽는다. 없는 숫자는 말하지 않는다
    (CLAUDE.md '없는 데이터를 있는 척하지 않는다').
    """
    return '' if v is None else f'{abs(v):.{nd}f}% '


def _note(parts: list, limit: int = 46) -> str:
    """보조 줄 — 두 줄을 넘기지 않게. 넘치면 뒤쪽부터 버린다.

    2026-11-30: '… 모수 시총 1,000억+' 가 넘쳐 둘째 줄에 '억+' 두 글자만 남았다.
    """
    out = ''
    for x in [str(p or '').strip() for p in parts]:
        if not x:
            continue
        t = (out + ' · ' + x) if out else x
        if len(t) <= limit:
            out = t
    return out


def _and(ws: list) -> str:
    """['기관','개인'] → '기관과 개인'. (조사 판정은 `social/josa.py`)"""
    return J.and_list(ws)


def _josa(w: str, a: str, b: str) -> str:
    """받침 있으면 a, 없으면 b. **새 코드는 `josa.eun/i/eul/also` 를 쓴다.**

    여기 남겨 둔 이유: `social/sihwang.py` 가 이걸 import 해서 '이다/다' 같은
    조사 아닌 쌍에도 쓴다(`{head}이다`). 받침 판정 자체는 josa 와 한 곳이다.
    """
    return J._pick(w, a, b)


def _heat_note(hm: list, basis: str) -> str:
    """컷① 보조줄 — 사이트 히트맵 캡션과 같은 말(시총 상위 N종 · 업종 M묶음).

    ⚠️ **화면에 실제로 그려지는 수**를 센다. 'N종' 이 그린 칸 수와 다르면 #31 의 병이다.
    """
    from .card9 import HEAT_N, HEAT_SECTORS
    secs = {}
    for r in hm:
        if (r.get('mc') or 0) > 0 and r.get('ret') is not None:
            secs.setdefault(str(r.get('sec') or '기타'), []).append(r)
    if len(secs) < 2:                                  # 업종 정보가 없는 판 — 종목만 그린다
        return f"시총 상위 {min(len(hm), HEAT_N)}종" + (
            '' if str(basis).startswith('오늘') else f' · {basis}')
    big = sorted(secs.items(), key=lambda kv: -sum(x['mc'] for x in kv[1]))[:HEAT_SECTORS]
    n = sum(min(len(v), 12) for _, v in big)
    # 2026-12-02 차니 1-3: '오늘 등락' 은 뺀다 — 히트맵이 색으로 이미 말한다.
    #   다만 기준이 오늘이 아니면(미국 = 최근 1주) 그건 남긴다. 없으면 거짓이 된다.
    bs = '' if str(basis).startswith('오늘') else f' · {basis}'
    import os as _os
    _cap = _os.environ.get('SHORTS_HEAT_CAPTURE_N')
    if _cap:  # 대시보드 원본 캡처(300종)를 쓰는 판 — 캡션도 그림 기준을 따른다
        return f"시총 상위 {_cap}종 · 업종 {len(big)}묶음{bs}"
    return f"시총 상위 {n}종 · 업종 {len(big)}묶음{bs}"


def _driver(hm: list, d1) -> str:
    """지수를 끈 **업종** 한 마디 — 기사가 아니라 우리 히트맵에서 직접 뽑는다.

    ⭐ 2026-12-15 차니 (1p) "급락한 경우 그 이유를 간단히 서술하거나, 특징 업종을 간략히 요약"
    훅의 '왜' 는 여태 기사 제목(`sources._news`)뿐이었다. 기사는 **남이 쓴 글**이라
    12-14 에 `[특징주] AI 해킹 우려` 를 지수 재료로 읽는 사고가 났고, 고친 뒤에도
    '시장이 주어인 기사' 가 없는 날엔 훅이 숫자만 읊고 끝난다.
    히트맵은 우리 산출물이고 매일 있다 — 시총 가중으로 지수를 가장 많이 끈 업종을 센다.

    기여도 = Σ(시총 × 등락) / Σ(전체 시총). 지수 방향과 **같은 부호**인 업종 중 가장 큰 것.
    ⚠️ 숫자는 **일부러 말하지 않는다.** 업종 등락률은 컷③(강세·약세 업종)이 사이트 숫자로
       말한다. 여기서 우리가 따로 계산한 값을 읊으면 한 영상 안에 같은 업종의 등락률이
       둘이 되고, 숫자 대조(xcheck)가 잡을 수도 없다(출처가 다르니까).

    거르는 조건
      · 지수가 사실상 안 움직인 날(|d1| < 0.4)은 끈 업종이랄 게 없다.
      · 3종 미만 업종은 한 종목이 업종을 대변하게 된다 — 뺀다.
      · 전체 기여도 합의 30% 미만이면 '이 업종이 끌었다' 가 거짓이다(고르게 빠진 날).
    """
    if d1 is None or abs(d1) < 0.4:
        return ''
    secs = {}
    for r in hm:
        mc, ret = float(r.get('mc') or 0), r.get('ret')
        if mc > 0 and ret is not None:
            secs.setdefault(str(r.get('sec') or '').strip(), []).append((mc, float(ret)))
    secs.pop('', None)
    tot = sum(mc for v in secs.values() for mc, _ in v)
    if len(secs) < 2 or tot <= 0:
        return ''
    contrib = {k: sum(mc * ret for mc, ret in v) / tot for k, v in secs.items() if len(v) >= 3}
    if not contrib:
        return ''
    up = d1 >= 0
    same = {k: c for k, c in contrib.items() if (c >= 0) == up and abs(c) > 0}
    if not same:
        return ''
    name, c = max(same.items(), key=lambda kv: abs(kv[1]))
    if abs(c) < 0.30 * sum(abs(x) for x in contrib.values()):
        return ''
    if not SP.readable(name):
        return ''
    return f"{name}{J.i(name)} {'끌어올렸습니다' if up else '끌어내렸습니다'}."


# ── 컷 ①  훅 — 질문 + 업종 히트맵 ──────────────────────────────────────────
# 2026-12-02 차니: 훅에서 **질문형·구어체를 쓰지 않는다**('지금 사도 될까요?' 를 빼라).
#   사실을 먼저 놓고, 그 사실이 왜 이상한지는 다음 문장이 말한다.
#   2026-12-02 템포 — 반전이 아닌 날의 훅은 **명사형**이다(25~28초 압축). 날짜·지수 카드는
#   화면에 있고, 대비 숫자는 `card9` 의 훅 배지가 크게 박는다. 말은 짧을수록 센다.
_MOVE = {('up', '급등'): '급등', ('up', '상승'): '상승',
         ('down', '급락'): '급락', ('down', '하락'): '하락',
         ('flat', '보합'): '보합'}
# 양보절('…했는데도') — **regime 이 아니라 세기 낱말(mag)** 로 고른다.
#   2026-12-01 #34: 오늘 +1.1% 인데 컷③ 이 '급등했는데도' 라고 했다. regime 'up' 은 +0.7%
#   부터이고 '급등' 은 +2.0% 부터다(sources.FLAT_BAND·BIG_MOVE). 컷① 은 같은 날을
#   '올랐는데' 라고 불렀다 — 한 영상 안에서 같은 사실을 두 세기로 말한 셈이다.
_YIELD = {'급등': '급등했는데도', '상승': '올랐는데도', '급락': '급락했는데도',
          '하락': '내렸는데도', '보합': '보합인데도'}


def _tiny(v) -> str:
    """작은 등락의 방향 — '0.4% 보합' 만으로는 올랐는지 내렸는지 안 들린다(2026-12-24)."""
    return '보합' if not v else '강보합' if v > 0 else '약보합'


def _dirword(v) -> str:
    return _tiny(v) if abs(v or 0) < SRC.FLAT_BAND else '상승' if v > 0 else '하락'


def cut_hook(fa: dict) -> Cut:
    """0초부터 **사실**로 연다 — 인사·인트로 없음, 질문·구어체 없음.

    고르는 순서 (2026-12-01 차니: 단순 지수 나열 금지)
      ① **반전** — 지수와 체감이 갈린 날. "코스피는 1.1% 올랐습니다. 그런데 오른 종목은 44%뿐입니다."
         이게 가장 센 훅이다. 지수만 보는 사람과 계좌를 보는 사람의 간극이 이 영상의 주제다.
         ⚠️ 2026-12-02 차니: '지금 사도 될까요?'·'내 계좌는 왜 파랄까요?' 같은 **질문형은 금지**다.
         대시보드 공개 문구 규칙(규칙 명세 문체)과 같은 기준으로 간다.
      ② **글로벌** — 반전이 없고 간밤 미국이 크게 움직였으면 그 인과로 연다.
      ③ 그 밖 — 지수 + 체감 일치.
    화면은 사이트의 **업종 히트맵**. 3초 안에 "이 사람은 시장 전체를 숫자로 본다"가 전달돼야 한다.
    """
    lead, reg = fa['lead'], fa['regime']
    nm, d1 = lead.get('name', ''), lead.get('d1')
    b = fa['breadth'] or {}
    rate = b.get('rate')
    ov = (fa.get('overseas') or {}).get('ndq') or {}
    nd = ov.get('d1')
    # 체감 = 오른 종목 비율. 지수 방향과 갈리면 반전이다.
    flip = (rate is not None and d1 is not None
            and ((d1 >= 0) != (rate >= 50)) and abs(d1) >= 0.4)
    ex = []
    if flip:
        # 2026-12-01 차니: '왜 내 계좌는 파랄까요?' 는 뺀다 — 수사 말고 사실로 말한다.
        #   ⚠️ **두 문장으로** 나눈다. 한 문장에 숫자를 둘 넣으면 `lint` 가 막고(1문장 1숫자)
        #      쇼츠가 통째로 옛 v2 로 떨어진다(2026-12-01 #41 이 그랬다).
        up = d1 >= 0
        p = f"{nm}{J.eun(nm)} {_abp(d1)}{'올랐습니다' if up else '내렸습니다'}."
        ex.append(f"그런데 오른 종목은 {rate:.0f}%{'뿐입니다' if up else '나 됩니다'}.")
    elif (nd is not None and abs(nd) >= 1.5 and abs(d1 or 0) < 1.0
          and fa['kind'] == 'kr'):
        # ⚠️ '우리 지수가 조용한 날' 에만 쓴다. 이 조건이 없으면 급등일에도 나스닥 이야기로
        #    시작해 장세별 문장이 전부 같아진다(2026-12-01 테스트가 잡았다).
        #   2026-12-05 — 명사형으로(재료 한 줄이 들어오면서 훅이 3문장이 됐다. 보합일 30초).
        p = f"간밤 나스닥 {_abp(nd)}{'상승' if nd >= 0 else '하락'}."
        # 글로벌로 열어도 **우리 지수 서술**은 반드시 남는다 — 안 그러면 보합일도 상승일도
        #   같은 문장이 되고, 쇼츠가 '오늘' 을 말하지 않게 된다(2026-12-01 테스트가 잡았다).
        ex.append(f"{nm}{J.eun(nm)} 보합." if reg == 'flat' else
                  f"{nm} {_abp(d1)}{'상승' if (d1 or 0) >= 0 else '하락'}.")
    else:
        verb = _tiny(d1) if reg == 'flat' else _MOVE.get((reg, fa['mag']), '변동')
        p = f"{nm} {_abp(d1)}{verb}."
        # 상승 비율은 **컷②가 할 말**이다 — 여기서 쓰면 둘째 지수가 길이에 밀린다
    sec2 = fa.get('second') or {}
    #   둘째 지수(코스닥·나스닥)는 **빠지면 안 된다**(2026-12-01 차니: "코스닥은 왜 언급 없는데?").
    #   길이에 밀려 사라지지 않게 **맨 앞 후보**로 넣는다.
    if sec2.get('d1') is not None:
        # ⚠️ 조사를 박아 넣지 말 것(#31) — 방향이 갈리면 '도' 가 아니라 '은/는' 이다.
        same = (sec2['d1'] >= 0) == ((d1 or 0) >= 0)
        nm2 = sec2.get('name') or ''
        #   글로벌 훅에서는 우리 지수 서술이 먼저다 — 그래서 뒤에 붙인다.
        #   2026-12-02 템포 압축 — '올랐습니다'(5자) 대신 명사형 '상승'(2자).
        #   공개 문구 규칙(명사형·전문 용어)과도 맞는다.
        ex.append(f"{nm2}{J.also(nm2, same)} {_ab(sec2['d1'])}% {_dirword(sec2['d1'])}.")
    hm = fa.get('heatmap') or []
    # 첫 3초 훅 배지 (2026-12-02 차니 4) — **대비되는 두 숫자**를 그림 위에 겹쳐 박는다.
    #   지수는 올랐는데 오른 종목은 절반도 안 된다는 그 간극이 이 쇼츠의 주제다.
    #   체감(상승 비율)이 없는 날엔 둘째 지수를 쓴다 — 배지가 통째로 빠지면 훅이 다시 밋밋해진다.
    _t = lambda v: 'up' if (v or 0) > 0 else ('dn' if (v or 0) < 0 else 'flat')
    # 제목 옆 지수 칩 — 사이트 글로벌 마켓의 그 두 칸과 같은 숫자·같은 색.
    #   캡처를 줄여 넣으면 숫자가 20px 이 돼 못 읽는다(2026-12-05 실측) → 우리가 그린다.
    ix = []
    if d1 is not None:
        ix.append(dict(name=nm, pct=_pct(d1), tone=_t(d1), spark=lead.get('spark') or []))
    if sec2.get('d1') is not None:
        ix.append(dict(name=sec2.get('name') or '', pct=_pct(sec2['d1']),
                       tone=_t(sec2['d1']), spark=sec2.get('spark') or []))
    # ── '왜' 한 줄 (2026-12-05 차니 "약한 점 보완") — 숫자만 읊으면 끝까지 볼 이유가 없다.
    #   ⚠️ **방향이 맞을 때만** 말한다. 급락일에 "증안펀드 기대가 재료였습니다" 는 인과가 거꾸로다.
    #     기사 제목의 동사에서 뽑은 `dir` 로 거른다(sources._news).
    #   히트맵이 먼저다 — 우리 숫자고 매일 있다. 기사는 그 뒤(없는 날이 많다).
    _dv = _driver(hm, d1)
    if _dv:
        ex.append(_dv)
    _dir = 'up' if (d1 or 0) > 0 else ('down' if (d1 or 0) < 0 else '')
    _src = ''
    for _w in (fa.get('news') or [])[:1]:
        c = (_w.get('cause') or '').strip()
        if c and _w.get('dir') == _dir and SP.readable(c):
            #   2026-12-10 — **명사형**으로 줄였다('…이었습니다.' 7자 → '.' 1자).
            #   서술형이던 탓에 훅이 43자가 되어 미국판 전체가 33초, 린트 상한(32초)을 넘었고
            #   `render` 가 ScriptError 로 막혀 **쇼츠가 아예 안 나갈 뻔했다**(쪼개기 이전부터
            #   그랬다 — 그날 재료 문구가 길면 터지는 상태였다). 템포 압축 원칙(12-02)과도 같다.
            #   구절은 cause_guard 가드를 통과한 것만 여기 온다(숫자·날짜·종목명 없음,
            #   제목 실존, 기사 날짜 = 장 날짜, 방향 일치). 출처는 화면 보조줄에 적는다 —
            #   자막·음성은 같은 구절 하나를 쓰고, 출처까지 읽지는 않는다.
            ex.append(f"재료는 {c}.")
            _src = (_w.get('source') or '').strip()
    _say = _fit_sec(p, ex, cap=CUT_MAX['hook'])
    if '재료는 ' not in _say:
        _src = ''                       # 길이에 밀려 구절이 빠졌으면 출처만 남기지 않는다
    return Cut('hook', '오늘의 시장', _say, ix=ix,
               big=_pct(d1), big_label=f"{nm} {lead.get('close'):,.0f}" if lead.get('close') else nm,
               # 사이트 '글로벌 마켓' 의 코스피·코스닥 박스처럼 **둘을 나란히**(2026-12-01 차니 ⑥)
               duo=(dict(lab=sec2.get('name'), big=_pct(sec2.get('d1')),
                         sub=f"{sec2['close']:,.0f}" if sec2.get('close') else '')
                    if sec2.get('d1') is not None else None),
               note=_note([fa.get('basis_label') if not str(fa.get('basis_label') or '오늘').startswith('오늘') else '',
                           f"재료 출처 {_src}" if _src else '',
                           f"거래대금 {b['turnover']}" if b.get('turnover') else '']),
               viz=(dict(type='heat', rows=hm, h=660) if hm else _spark_viz(lead)))


def _spark_viz(lead: dict) -> dict:
    """히트맵이 없을 때의 대체 그림 — 60거래일 종가 선.

    ⚠️ 선 색은 **60거래일 방향**이고 큰 숫자는 **오늘 등락**이다. 둘이 갈리는 날
    (2026-11-27 미국판: 오늘 +1.6% 인데 선은 빨강) 설명이 없으면 색이 숫자를 뒤집는다.
    그래서 캡션에 기간 등락을 같이 적는다(2026-12-01).
    """
    pts = [x for x in (lead.get('spark') or []) if x is not None][-60:]
    cap = '최근 60거래일 종가'
    if len(pts) >= 5 and pts[0]:
        chg = (pts[-1] / pts[0] - 1) * 100
        cap = f'최근 {len(pts)}거래일 종가 · 기간 {chg:+.1f}%'
    return dict(type='spark', points=pts, caption=cap,
                dir='up' if len(pts) >= 2 and pts[-1] >= pts[0] else 'down')


# ── 컷 ②  시장 폭 — 최근 30거래일 상승 비율 막대 ────────────────────────────
def _flow_line(fa: dict) -> tuple:
    """오늘 수급 한 문장 + 화면 보조. 사이트 종합 탭 '수급' 카드와 같은 자리.

    `flow_today` = {'외국인': [억원, '+2.9조'], '기관': …, '개인': …}.
    음성은 **가장 큰 주체 하나만** 말한다 — 셋을 다 읽으면 지루하고 숫자가 세 개가 된다.
    """
    ft = fa.get('flow_today') or {}
    rows = [(k, v[0], v[1]) for k, v in ft.items() if isinstance(v, (list, tuple)) and v and v[0] is not None]
    if not rows:
        return '', '', ''
    rows.sort(key=lambda r: -abs(r[1]))
    who, amt, txt = rows[0]
    verb = '샀습니다' if amt >= 0 else '팔았습니다'
    say = f"{who}{J.eun(who)} {txt.lstrip('+-−')}원을 {verb}."
    screen = ' · '.join(f"{k} {v[1]}" for k, v in ft.items()
                        if k in ('외국인', '기관') and isinstance(v, (list, tuple)) and len(v) > 1)
    # 둘째 주체 — 업종 재료가 빈 날에 컷③이 한 문장(19자)으로 쪼그라들어 **대본 린트가
    #   영상을 통째로 막았다**(2026-12-04 #67). 늘 있는 예비 문장을 하나 들고 있는다.
    alt = ''
    if len(rows) > 1:
        w2, a2, t2 = rows[1]
        alt = f"{w2} {t2.lstrip('+-−')} {'순매수' if a2 >= 0 else '순매도'}."
    return say, screen, alt


def _vix_viz(fa: dict) -> dict:
    """미국판 ② 셋째 그림 — 투자자별 수급이 없는 자리에 변동성지수."""
    v = (fa.get('overseas') or {}).get('vix') or {}
    pts = [x for x in (v.get('spark') or []) if x is not None][-60:]
    return dict(type='vix', points=pts, last=v.get('close'), d1=v.get('d1')) if len(pts) >= 20 else dict(type='')


def cut_breadth(fa: dict) -> Cut | None:
    """② 시장 폭 — **상승 종목 비율 + 주간 52주 신고가·신저가** (2026-12-02 차니 ②).

    화면은 사이트의 그 두 카드다(한국만). 대본도 같은 주제여야 한다 —
    *오늘 몇 %가 올랐나* → *그게 추세인가*. 전에는 화면은 신고가인데 말은 수급이었다.

    ⚠️ 분모를 섞지 않는다(2026-11-23 ui_home 사고). breadth_hist 와 breadth_all 은 같은 계열이다.
    """
    b, reg = fa['breadth'] or {}, fa['regime']
    bh = fa.get('breadth_hist') or []
    if b.get('rate') is None:
        return cut_megacaps(fa)
    rate = b['rate']
    avg = (sum(r['up'] / max(r['up'] + r['down'] + r['flat'], 1) for r in bh) / len(bh) * 100
           if len(bh) >= 10 else None)
    # 하단 설명은 이 페이지 박스 숫자만 짚어 해석한다 (2026-12-17 차니).
    p = (f"오른 종목 {rate:.0f}%, 절반 {'위입니다' if rate > 50 else '아래입니다'}."
         if rate != 50 else "오른 종목 50%로 반반이었습니다.")
    rows = fa.get('hilo_weekly') or []
    # x축 통일 — 세 차트 공통 구간만 그린다. 가장 늦게 시작하는 자료(수급)와
    # 가장 먼저 끝나는 자료(주간 신고가 확정 주)가 구간을 정한다. 없는 구간은 채우지 않는다.
    bhw = fa.get('breadth_hist_w') or bh
    fh = fa.get('flow_hist') or []
    domain = None
    if bhw and rows and (fh or (fa.get('kind') == 'daily' and re.match(r'\d{4}-\d\d-\d\d', str(rows[0][0])))):     # 미국은 수급 자료가 없다
        starts = [str(bhw[0]['date'])[:10], str(rows[0][0])[:10]] + ([str(fh[0]['date'])[:10]] if fh else [])
        ends = [str(bhw[-1]['date'])[:10], str(rows[-1][0])[:10]] + ([str(fh[-1]['date'])[:10]] if fh else [])
        domain = (max(starts), min(ends))
        if domain[0] >= domain[1]:
            domain = None
    if domain:
        bhw = [r for r in bhw if domain[0] <= str(r['date'])[:10] <= domain[1]]
        rows = [r for r in rows if domain[0] <= str(r[0])[:10] <= domain[1]]
        fh = [r for r in fh if domain[0] <= str(r['date'])[:10] <= domain[1]]
    hl = fa.get('hilo') or {}
    nh, nl = (rows[-1][1], rows[-1][2]) if rows else (hl.get('nh'), hl.get('nl'))
    ex = []
    if nh is not None and nl is not None:
        # '주간 52주' 는 **화면 카드 제목이 그대로 말한다**('주간 52주 신고가 · 신저가').
        #   말에서 빼야 종목 수가 한도에 밀려 사라지지 않는다(2026-12-02).
        #  2026-12-16 #3 — 여기서는 '주간' 을 붙이지 않는다. 두 글자가 늘면 `_fit_sec` 한도에
        #  밀려 **종목 수가 통째로 사라진다**(실측). 주간이라는 사실은 화면 카드 제목
        #  ('주간 52주 신고가 · 신저가')과 아래 보조줄이 말한다 — 2026-12-02 와 같은 판단.
        ex.append(f"신고가 {nh}종으로 더 많습니다." if nh > nl
                  else f"신저가 {nl}종으로 더 많습니다." if nl > nh
                  else f"신고가·신저가 {nh}종으로 같습니다.")
    else:                       # 주간 자료가 없는 판 — 그래도 30자는 채운다(린트가 막는다)
        ex.append(f"내린 종목은 {b['down']:,}종입니다." if b.get('down') else
                  f"{b.get('universe', 0):,}종목을 셌습니다.")
    bl = fa.get('basis_label') or '오늘'
    return Cut('breadth', '시장 체력', _fit_sec(p, ex, cap=CUT_MAX['breadth']),
               big=f"{rate:.0f}%", big_label=(f"{b['universe']:,}종목 중 {b['up']:,}종 상승"
                          + ('' if str(bl).startswith('오늘') else f' · {bl}')),     # 오늘이 아닌 판은 기간을 적는다
               big_tone='up' if rate >= 50 else 'down',
               note='',
               big_side=True,
               viz=(dict(type='multi', items=[dict(type='b30', rows=bhw, domain=domain),
                                              dict(type='hilo', rows=rows, domain=domain),
                                              _vix_viz(fa) if fa.get('kind') == 'daily' else
                                              dict(type='flowchart', rows=fh, domain=domain)])
                    if len(bh) >= 10 and rows else
                    dict(type='b30', rows=bh) if len(bh) >= 10 else
                    dict(type='stack', up=b['up'], flat=b.get('flat') or 0, down=b['down'])))


def cut_megacaps(fa: dict) -> Cut | None:
    """미국판 ② — 시장을 끄는 대형주. `facts.us.megacaps`(구조화)."""
    mg = fa.get('us_megacaps') or []
    hl = fa.get('hilo') or {}
    if not mg:
        return None
    top = max(mg, key=lambda x: abs(x.get('d1') or 0))
    up_n = sum(1 for x in mg if (x.get('d1') or 0) >= 0)
    # 2026-12-02 템포 — 명사형. 긴 문장 둘을 넣으면 **종목 이름이 통째로 빠진다**
    #   (한도 32자에서 '대형주는 하나도 빠지지 않았습니다.' 19자 + 이름 17자 = 37자).
    if up_n == len(mg):
        p = '대형주 전원 상승입니다.'
    elif up_n == 0:
        p = '대형주 전원 하락입니다.'
    else:
        p = f"대형주 {up_n}종 상승입니다."
    ex = [f"{top['name']} {_ab(top['d1'])}% "
          f"{'상승' if (top.get('d1') or 0) >= 0 else '하락'}."]
    return Cut('breadth', '대형주', _fit_sec(p, ex),
               big=_pct(top.get('d1')), big_label=top['name'],
               note=_note([f"시총 상위 {len(mg)}종",
                           f"주간 신고가 {hl.get('nh')} · 신저가 {hl.get('nl')}" if hl.get('nh') is not None else '']),
               viz=dict(type='bars', unit='%', items=[(x['name'], x.get('d1')) for x in mg[:5]]))


# ── 컷 ③  추세 반전 — 주간 52주 신고가·신저가 ───────────────────────────────
def cut_hilo(fa: dict) -> Cut | None:
    """③ 수급과 업종 — 사이트 '오늘의 시장' 8칸의 **앞 네 칸**(시장 폭·수급·강세/약세 업종).

    컷 키는 `hilo` 그대로다(캡처 매핑·테스트가 이 키를 쓴다). 내용은 화면과 맞췄다 —
    2026-12-02 까지 화면은 수급·업종인데 말은 주간 신고가였다.
    """
    say, screen, alt = _flow_line(fa)
    # ⚠️ 2026-12-04 실물(#69) — 급락일에 `sectors_dn` 을 집어 놓고 "업종은 기타 전기장비가
    #   선두" 라고 말했다. 화면의 **약세 업종 1위(-11.1%)** 를 선두라고 부른 것이다.
    #   사실이 뒤집힌다. 강세/약세는 **부호로 판단**하고, 말도 부호에 맞춘다.
    ups = [x for x in (fa.get('sectors_up') or []) if (x[1] or 0) > 0]
    dns = [x for x in (fa.get('sectors_dn') or []) if (x[1] or 0) < 0]
    if not ups and not dns:
        _us = sorted(fa.get('us_sectors') or [], key=lambda x: -x[1])
        ups = [x for x in _us if (x[1] or 0) > 0][:3]
        dns = [x for x in _us if (x[1] or 0) < 0][-3:][::-1]
    secs = ups or dns          # 말할 주인공 — 오른 업종이 있으면 그쪽, 없으면 내린 쪽
    lead_up = bool(ups)
    lu = fa.get('limit_up') or {}
    if not say and not secs:
        return None
    ex = []
    # 하단 설명은 이 페이지 박스(업종·상승/하락 상위)만 말한다. 수급은 2페이지 얘기다.
    gn3 = fa.get('gainers') or []
    if secs and SP.readable(secs[0][0]):
        nm = secs[0][0]
        p = (f"{nm} {_ab(secs[0][1], 1)}%로 가장 셌습니다." if lead_up
             else f"{nm}{J.i(nm)} {_ab(secs[0][1], 1)}%로 가장 크게 내렸습니다.")    # '11.1%로 약했습니다' 는 오른 건지 내린 건지 안 들린다
        ls3 = fa.get('losers') or []
        if fa.get('regime') == 'down' and ls3 and SP.readable(ls3[0]['name']) and (ls3[0].get('ret') or 0) < 0:
            # 내린 날에 오른 업종·오른 종목만 말하면 하루가 뒤집힌다(컷④ 가 하락을 말하던 몫이 12-17 개편 뒤 비어 있었다)
            ex.append(f"{ls3[0]['name']}{J.eun(ls3[0]['name'])} {_ab(ls3[0]['ret'])}% 내렸습니다.")
        elif gn3 and SP.readable(gn3[0]['name']) and gn3[0].get('ret') is not None:
            ex.append(f"{gn3[0]['name']} {_ab(gn3[0]['ret'])}% 올랐습니다.")
    elif say:
        p = say
    elif secs and SP.readable(secs[0][0]):
        # 수급 카드가 없는 판(미국)에서는 **업종이 주어**다. 군말로 열지 않는다 —
        #   "오늘 돈이 몰린 업종이 뚜렷했습니다" 는 아무것도 말하지 않는다(2026-12-02 #59).
        #   등락률까지 붙인다 — 이름만으로는 얼마나 센지 모르고, 20자 하한에도 못 미친다.
        nm = secs[0][0]
        p = (f"업종은 {nm}{J.i(nm)} {_ab(secs[0][1], 0)}%로 가장 셌습니다." if lead_up
             else f"업종은 {nm}{J.i(nm)} {_ab(secs[0][1], 0)}% 내렸습니다.")
    else:
        p = '오늘 돈이 몰린 업종이 뚜렷했습니다.'
    other = dns if lead_up else ups      # 반대쪽도 부호로 고른다
    # ⚠️ 2026-12-10 — 컷④ 가 '상승 종목 vs 하락 종목' 으로 바뀌면서 **'반대로' 가 두 컷 연속**
    #   으로 나왔다(실측 미국판: 컷③ "반대로 자동차는 약세" / 컷④ "반대로 WOOF 24.3% 하락").
    #   숫자가 붙은 컷④ 쪽이 세다. 컷④ 가 대비를 말하는 날엔 여기선 강한 쪽만 말한다 —
    #   반대쪽 업종은 화면 카드(`sector` = '업종 등락' 의 약세 쪽)에 그대로 남는다.
    if other and SP.readable(other[0][0]) and not (fa.get('losers') or []):
        ex.append(f"반대로 {other[0][0]}{J.eun(other[0][0])} {'약세' if lead_up else '강세'}.")
    # alt(수급 둘째 주체)는 넣지 않는다 — 이 페이지 박스에 없는 얘기다 (2026-12-17). 업종이 비어 수급이 주 문장인 날만 예비로 쓴다.
    if not secs and alt:
        ex.append(alt)
    # 큰 숫자(상한가 N종)는 뺐다 — 박스에 종목을 하나씩 더 보여 주는 쪽이 낫다(2026-12-17 차니)
    return Cut('hilo', '업종과 종목', _fit_sec(p, ex, cap=CUT_MAX['hilo']),
               note='',
               viz=dict(type='secmovers', kind=fa.get('kind'),
                        up=ups, dn=dns, leads=fa.get('sector_leads') or [],
                        leads_dn=fa.get('sector_leads_dn') or [],
                        gainers=fa.get('gainers') or [], losers=fa.get('losers') or []))


# ── 컷 ④  주도 테마·종목 ────────────────────────────────────────────────────
def cut_leaders(fa: dict) -> Cut | None:
    """④ 가장 많이 움직인 종목 — **오른 종목과 내린 종목을 한 화면에.**

    사이트가 보여 주는 것을 그대로 싣는다(2026-12-01 차니): 업종은 '전선 7종 +10.0%',
    테마는 '양자암호 24/26종 +11.0%', 그리고 오늘 가장 많이 움직인 종목들.
    음성은 **양쪽 대장 1종씩만** 읽는다 — 나머지는 화면에만. 전부 읽어 주면 사이트에 올 이유가 없다.

    ⭐ 2026-12-10 차니와 확인 — 전날 이 컷을 '돈이 간 곳 / 돈이 빠진 곳' 두 페이지로 쪼갰다가
    되돌렸다. 쪼개 놓고 실측하니 ① 하락 페이지의 머리가 **약세 업종(−2.8%, 일반 교습 학원)**
    이었는데 그건 상승일엔 노이즈고, ② 약세 업종 카드는 컷③ 이 이미 쓴 것이라 **재탕**이었고,
    ③ 진짜 재료인 하락 **종목**(−25.1%)은 상승 상위(+41.2%) 옆에 나란히 둘 때 가장 세게 읽힌다.
    원래 버그는 '페이지가 없어서'가 아니라 `losers` 를 캡처 **네 번째** 재료로 둬서
    두 장에서 잘려 나간 것 — 순서 문제였다(`shots.CUT_SHOT`/`MIN_N`).

    ⚠️ 종목을 사라·팔라는 말은 넣지 않는다 — 무엇이 얼마나 움직였다는 **사실만**(CLAUDE.md 11-22).
    """
    th = fa.get('themes_full') or []
    sl = fa.get('sector_leads') or []
    gn = fa.get('gainers') or []
    #   하락장이면 약세 업종이 '돈이 간 곳' 이다. 다만 그게 비는 날이 있다 —
    #   그때 컷을 통째로 버리면 5컷이 4컷이 된다(2026-12-01 테스트가 잡았다). 반대쪽이라도 쓴다.
    secs = (fa['sectors_dn'] if fa['regime'] == 'down' else fa['sectors_up']) \
        or fa['sectors_up'] or fa['sectors_dn']
    if not secs and not (fa.get('us_sectors') or []):
        return None
    if not secs:
        secs = sorted(fa.get('us_sectors') or [], key=lambda x: -x[1])[:3]
    feat = fa.get('featured') or fa.get('leaders') or []
    lead_s = secs[0]
    nm_s = lead_s[0]
    # 업종 칩에 **종목 수**를 붙인다 — 사이트와 같은 말('전선 7종')
    by_n = {x['sector']: x.get('n') for x in sl}
    secs3 = [(n, v, by_n.get(n)) for n, v in secs]
    # 업종 이름조차 못 읽으면(영문 업종) 그 이름 없이 말한다 — 대본이 통째로 죽는 것보다 낫다
    # 업종 강약은 **컷③ 이 말했다** — 여기는 테마와 오늘 가장 많이 오른 종목이다(2026-12-02).
    #   ⚠️ **읽을 수 없는 이름은 음성에 넣지 않는다**(2026-12-01 #35) — 이름은 화면에 남는다.
    #   2026-12-10 — 말하는 순서를 바꿨다. 전에는 테마 문장이 머리였는데 이 컷의 요지가
    #   '오른 종목과 내린 종목' 으로 바뀌었으므로 **종목이 먼저**다. 테마는 길이가 남을 때만
    #   읽는다(화면 칩에는 늘 남는다) — 그래야 반대쪽 한 종목이 길이에 밀려 사라지지 않는다.
    # 설명은 **이 페이지에 있는 것만** 말한다(2026-12-17 차니) — 하락 종목은 3페이지에 있고
    #   이 페이지는 52주 신고가와 우리 필터 종목뿐이다.
    nh = fa.get('new_high_names') or []
    nh_n = fa.get('new_high_n') or len(nh)      # 이름은 6개까지만 받는다 — 개수는 따로 온 전체 수로(13종인데 '6종'이라 했다)
    avg = (fa.get('live') or {}).get('avg_ret_pct')
    pos = (((fa.get('live') or {}).get('sleeves') or {}).get('KR') or {}).get('positions') or []
    # 신고가 종목도 오늘은 내렸을 수 있다 — CSCO -0.3% 를 '올랐습니다' 라고 읽었다(2026-12-23). 오른 종목만 말한다.
    top = next((x for x in nh if (x.get('ret') or 0) > 0 and SP.readable(x['name'])), None)
    if top:
        p = f"{top['name']} {_ab(top['ret'])}% 올랐습니다."
    else:
        p = f"52주 신고가는 {nh_n}종입니다."
    if fa.get('kind') == 'daily':       # 미국판에 한국 실전 종목을 싣지 않는다(2026-12-24) — 대형주로 채운다
        mega = [dict(name=x['name'], ret=x['d1']) for x in fa.get('us_megacaps') or []]
        big = max(mega, key=lambda x: abs(x['ret']), default=None)
        if not nh and not mega:
            return None
        if not nh:
            p = f"대형주 {len(mega)}종 가운데 {sum(x['ret'] > 0 for x in mega)}종이 올랐습니다."
        ex = ([f"{big['name']}{J.eun(big['name'])} {_ab(big['ret'])}% {'올랐습니다' if big['ret'] > 0 else '내렸습니다'}."]
              if big and abs(big['ret']) >= 0.1 else ['나머지 신고가 종목은 화면에 있습니다.'])
        return Cut('leaders', '신고가와 대형주', _fit_sec(p, ex, cap=CUT_MAX['leaders']), big='', big_label='', big_xs=True, note='',
                   viz=dict(type='newhigh', kind='daily', new_high=nh, new_high_n=nh_n,
                            universe=(fa.get('breadth') or {}).get('universe'), megacaps=mega))
    ex = []  # 신고가 개수는 박스 제목에 있다 — 말로 반복하지 않는다
    if avg is not None:         # 부호를 떼고 '5.0%입니다' 라고 하면 손실이 수익으로 들린다
        ex.append(f"필터 평균은 {_ab(avg)}% {'수익' if avg >= 0 else '손실'}입니다.")
    if not nh:                  # 신고가 자료가 없는 날 — '0종입니다. 화면에 있습니다' 라고 말하지 않는다
        if avg is None or not pos:
            return None
        p, ex = f"필터 종목은 편입 뒤 평균 {_ab(avg)}% {'올랐습니다' if avg >= 0 else '내렸습니다'}.", []
    elif not ex:
        ex = ['신고가 종목은 화면에 있습니다.']
    # 보조줄(개수)은 **카드가 직접 센다**(`card9._leaders_note`) — 넘치면 재료를 덜어 내므로
    #   대본이 미리 셀 수가 없고, 따로 세면 또 어긋난다(2026-12-01 #31 의 병).
    # 큰 숫자는 **종목**이다 — 제목이 '가장 많이 움직인 종목' 인데 업종 등락률(+4.9% 정밀기기)을
    #   띄우면 제목과 숫자가 어긋난다(2026-12-10 실측). 종목이 없는 날만 업종으로 떨어진다.
    big_v, big_l = ((gn[0]['ret'], gn[0]['name']) if gn else (lead_s[1], nm_s))
    #   제목은 다른 컷과 **같은 꼴**이다 — 오늘의 시장 / 시장 폭 / 수급과 업종 / 돈의 방향 /
    #   내 규칙과 내일. 전부 4~8자 명사구다. 2026-12-10 에 '가장 많이 움직인 종목'(12자)으로
    #   달았다가 차니 지적 — 혼자 두 배 길어 제목 줄의 리듬이 깨졌다.
    return Cut('leaders', '신고가와 필터 종목',
               _fit_sec(p, ex, cap=CUT_MAX['leaders']),
               big='', big_label='', big_xs=True, note='',
               viz=dict(type='newhigh', kind=fa.get('kind'),
                        new_high=nh, new_high_n=nh_n,
                        universe=(fa.get('breadth') or {}).get('universe'),
                        positions=sorted((((fa.get('live') or {}).get('sleeves') or {}).get('KR') or {}).get('positions') or [],
                                         key=lambda x: -(x.get('ret_pct') or 0)),
                        avg_ret=(fa.get('live') or {}).get('avg_ret_pct'),
                        asof=(fa.get('live') or {}).get('asof')))


# ── 컷 ④  내 규칙 ────────────────────────────────────────────────────────────
# `rule_checks` 한 줄 — "코스피 금요일 종가가 5,058(5주선) 아래로 내려가면 … 지금 여유 +1.9%"
_CHECK = re.compile(r'^(\S+)\s*금요일 종가가\s*([\d,]+)')


def tomorrow_point(fa: dict) -> str:
    """**내일 볼 포인트 한 줄** (2026-12-01 차니 ④).

    규칙은 금요일 종가로 판정한다. 그러니 '내일 무엇을 보나' 는 늘 같은 모양이다 —
    *어느 지수가 어느 값을 지켜야 하는가*. 그 값은 대시보드가 계산한 `rule_checks` 에서 가져온다.

    ⚠️ `gate.rows[].ma` 를 쓰지 말 것. 그 필드는 이름이 `ma200` 이고 KR 에서는 **계획표를 만든
    날(지난 금요일)의 5주선**이다(5,173). `rule_checks` 의 5,058 은 **이번 주** 5주선이다.
    둘을 같은 화면에 올리면 또 숫자가 둘이 된다(2026-12-01 #31 의 병).
    """
    labs = {r['lab'] for r in (fa.get('gate') or {}).get('rows') or []}
    for line in fa.get('rule_checks') or []:
        m = _CHECK.match(str(line))
        if m and (not labs or m.group(1) in labs):
            return f"내일 볼 것 — {m.group(1)} 금요일 종가 {m.group(2)}"
    # 미국판은 `rule_checks`(한국 지수)가 맞지 않는다 — 그 판의 게이지 행으로 만든다.
    #   2026-12-01: 안 그러면 미국 영상이 '코스피 금요일 종가' 를 내일 볼 것으로 적는다.
    g = fa.get('gate') or {}
    r = next((x for x in (g.get('rows') or []) if x.get('last') is not None), None)
    if r:
        return f"내일 볼 것 — {r['lab']} 금요일 종가 {r['last']:,.0f} 대비 {g.get('lbl') or ''}"
    return ''


def creed_lines(fa: dict) -> list:
    """마지막 컷 밑줄 — **우리 원칙 한 줄 + 올해 수익률 한 줄** (2026-12-07 차니).

    왜 마지막 컷인가
      쇼츠를 끝까지 본 사람만 보는 자리다. 거기서 '이 사람들은 무슨 규칙으로 하나' 와
      '그래서 성적이 어떤가' 를 같이 보여 준다 — 2026-11-22 결정(실전 성과 전부 공개)의 집행.

    문구 규칙
      · 원칙은 **계획표의 실제 상수**(plan.rule)에서 만든다 — 손으로 쓴 숫자를 두면 규칙이 바뀔 때 거짓이 된다.
      · 손절은 **고점 대비**다(진입가 대비가 아니다 · CLAUDE.md).
      · 수익률은 **시간가중**(입금 시점·크기 제외)이고, 기준 구간을 같이 적는다.
      · 작년 스냅샷이 없으면 'YTD' 라 쓰지 않는다 — '기록 시작 이후' 로 적는다(basis='since').
      · 종목을 사라·팔라는 문구는 넣지 않는다. 사실만.
      데이터가 없으면 그 줄은 **빠진다**(없는 데이터를 있는 척하지 않는다).
    """
    out = []
    r = (fa.get('plan') or {}).get('rule') or {}
    bits = []
    if r.get('ma_weeks') and fa.get('kind') == 'kr':
        bits.append(f"지수 주봉 {int(r['ma_weeks'])}주선 위에서만 신규 매수")
    if r.get('stop'):
        bits.append(f"보유 고점 대비 −{r['stop'] * 100:.0f}% 손절")
    if r.get('slots'):
        bits.append(f"{int(r['slots'])}종 분산")
    if r.get('cap'):
        bits.append(f"한 종목 {r['cap'] * 100:.0f}% 상한")
    if bits:
        out.append(('원칙', ' · '.join(bits)))
    y = (fa.get('live') or {}).get('ytd') or {}
    if y.get('pct') is not None:
        lab = '올해 수익률' if y.get('basis') == 'ytd' else '기록 시작 이후'
        md = lambda d: str(d)[5:].replace('-', '/')
        out.append((lab, f"{y['pct']:+.1f}% · 시간가중(입금 제외) · {md(y.get('base_date'))}"
                        f" → {md(y.get('asof'))}"))
    return out


def _cut_us_place(fa: dict) -> Cut:
    """미국판 ⑤ — 미국은 실전 매매가 없다. '매수 중지' 가 아니라 200일선 위·아래라는 **참고 지표**만 말한다(2026-12-24)."""
    g = fa['gate']
    r = next(iter(g.get('rows') or []), None)
    if not r or r.get('last') is None or not r.get('ma'):
        return Cut('rule', '시장 위치와 내일', 'S&P500의 200일선 자료가 아직 없습니다. ' + CTA, big='자료 없음', big_label='S&P500 200일선',
                   big_tone='flat', note='', viz=dict(type='gauge', rows=[], lbl='200일선', stat={}, us=True))
    gap = (r['last'] / r['ma'] - 1) * 100
    where = '부근' if abs(gap) < 0.1 else '위' if gap > 0 else '아래'
    return Cut('rule', '시장 위치와 내일', f"{r['lab']}{J.eun(r['lab'])} 200일선 {where}입니다. {CTA}",
               big=f'200일선 {where}', big_label=f"{r['lab']} · {SRC.basis_label(r.get('date') or g.get('basis')).replace(' 확정', ' 기준')}", big_tone='flat',
               note=f"내일 볼 것 — {r['lab']} 200일선 {r['ma']:,.0f} · 참고 지표",
               viz=dict(type='gauge', rows=[dict(lab=r['lab'], gap=round(gap, 2), ok=gap > 0, last=r['last'])], lbl='200일선',
                        basis=r.get('date') or g.get('basis'), stat={}, us=True))


def cut_rule(fa: dict) -> Cut:
    """④ 결론 & 내일 — plan_latest 의 **확정 판정** + 오늘 위치 + 내일 분기점.

    음성은 **판정과 CTA 둘뿐**이다. 5주선 위치와 내일 분기점은 화면이 숫자로 보여 준다 —
    쇼츠에서 네 가지를 다 읽으면 마지막 컷이 10초를 넘고 CTA 가 묻힌다.
    """
    if fa.get('kind') == 'daily':
        return _cut_us_place(fa)
    g = fa['gate']
    rows, lbl = g.get('rows') or [], g.get('lbl') or '5주선'
    on = [r['lab'] for r in rows if r['rule_ok']]
    if g['state'] == 'open':
        p = '신규 매수가 열려 있습니다.'
    elif g['state'] == 'paused':
        p = '자동매매는 지금 신규 매수를 쉽니다.'
    elif g['state'] == 'closed':
        p = '신규 매수가 막혀 있습니다.'
    elif g['state'] == 'partial':
        p = f"{on[0]}만 열려 있습니다."
    else:
        p = '이번 주 계획표가 없어 판정을 못 합니다.'
    sl_key = 'US' if fa.get('kind') == 'daily' else 'KR'     # 미국판이 한국 후보 수를 적던 것
    buys = len(((fa.get('plan') or {}).get('sleeves') or {}).get(sl_key, {}).get('buys') or [])
    # 확정(금요일)과 오늘이 갈린 지수 — 이게 이 컷에서 가장 할 말이 많은 사실이다.
    #   게이지가 숫자로 보여 주지만 보조줄에도 한 번 적는다(2026-11-30 규약).
    flip = next((r for r in rows if r.get('live_on') and not r['rule_ok']
                 and r.get('live_gap') is not None), None)
    flip_s = f"{flip['lab']} 오늘 {lbl} {flip['live_gap']:+.1f}%" if flip else ''
    # CTA 는 **붙이는 것이 아니라 들어가 있는 것**이다 — _fit 에 맡기면 길이에 밀려 사라진다
    avg5 = (fa.get('live') or {}).get('avg_ret_pct')
    say = (p + ' ' + CTA).strip()  # 평균은 스탯 카드에 있다 — 말로 반복하지 않는다
    return Cut('rule', '내 규칙과 내일', say,
               big={'open': '매수 가능', 'closed': '매수 중지', 'paused': '매수 쉬는 중', 'partial': '일부만 허용'}.get(g['state'], '판정 불가'),
               #  2026-12-16 #4 — '금요일' 을 글자로 박아 두고 날짜만 갈아 끼우던 자리.
               #  12-14(월) 이 '금요일 종가 확정' 으로 나갔다. 요일은 SRC.basis_label 이 읽는다.
               big_label=((f"주봉 {lbl}(최근 5주 평균선) · {SRC.basis_label(_bs)}" if fa.get('kind') == 'kr'
                           else f"{lbl} · {SRC.basis_label(_bs)}")
                          if (_bs := (g.get('basis') or g.get('made') or ''))
                          else (f"주봉 {lbl} 기준 · 이번 주 계획표 없음" if fa.get('kind') == 'kr'
                                else f"{lbl} 기준 · 이번 주 계획표 없음")),
               big_tone='flat',      # 등락이 아니다 — 부호 색을 칠하면 뜻이 뒤집힌다
               note=_note([flip_s, tomorrow_point(fa),
                           f"매수 후보 {buys}종" if buys else ''], limit=52),
               viz=dict(type='gauge', rows=[dict(lab=r['lab'], gap=r.get('live_gap'), ok=r['rule_ok'],
                                                 last=r.get('last')) for r in rows],
                        paused=g['state'] == 'paused', lbl=lbl, basis=g.get('basis'), creed=creed_lines(fa),
                        stat=dict(avg_ret=(fa.get('live') or {}).get('avg_ret_pct'),
                                  ytd=(fa.get('live') or {}).get('ytd'),
                                  asof=(fa.get('live') or {}).get('asof'),
                                  since=(((fa.get('live') or {}).get('sleeves') or {}).get('KR') or {}).get('since'),
                                  n=(((fa.get('live') or {}).get('sleeves') or {}).get('KR') or {}).get('n'),
                                  win_n=(fa.get('live') or {}).get('win_n'),
                                  series=(fa.get('live') or {}).get('series'),
                                  cash_pct=((fa.get('live') or {}).get('cash_pct')
                                            if (fa.get('live') or {}).get('cash_pct') is not None
                                            else (fa.get('live') or {}).get('cash_weight_pct')),
                                  worst_peak=min([x['from_peak_pct'] for x in
                                                  ((((fa.get('live') or {}).get('sleeves') or {}).get('KR') or {}).get('positions') or [])
                                                  if x.get('from_peak_pct') is not None], default=None))))


# ── 조립 ────────────────────────────────────────────────────────────────────
def build(fa: dict | None = None, kind: str = 'kr', **kw) -> Script:
    fa = fa or SRC.facts(kind, **kw)
    # 사이트 종합 탭과 **같은 순서**(역피라미드) — 보고 온 사람이 사이트에서 같은 걸 본다.
    #   ① 오늘 시장 → ② 시장 폭 → ③ 업종 → ④ 수급 → ⑤ 내 규칙 + 사이트 안내
    # 4단 서사 (2026-12-01 차니) — 컷이 따로 놀지 않게 **인과로** 잇는다.
    #   ① 훅        지수 vs 체감 반전(또는 글로벌)   "왜 내 계좌는 파랄까?"
    #   ② 시장 체력  수급 + 시장 폭 30일            "외국인은 샀는데, 오른 종목은 44%"
    #   ③ 추세      주간 신고가 vs 신저가           "그래서 신저가가 367종"
    #   ④ 돈이 간 곳 강세 업종·테마 + 대장주 이름     "돈은 전선으로 — 가온전선 +15.6%"
    #   ⑤ 결론·내일  규칙 판정 + 내일 분기점 + CTA
    #   인트로·아웃트로 컷 없음 — 0초부터 질문, 마지막 문장이 CTA다(2026-11-30 차니).
    cuts = [c for c in (cut_hook(fa), cut_breadth(fa), cut_hilo(fa), cut_leaders(fa), cut_rule(fa)) if c]
    # ⚠️ 2026-12-01: 여기 `cut_flow(fa)` 로 메우는 줄이 있었는데 그 함수는 `efe0364`(쇼츠 3차)에서
    #   지워졌다 — 컷이 하나라도 빠지는 날이면 NameError 로 죽는다. 호출부만 남아 있었다.
    #   지금은 수급이 컷②에 들어가 있어 메울 재료가 따로 없다. 4컷은 `lint` 가 허용한다.
    if len(cuts) < 4:
        print(f'::warning::쇼츠 컷이 {len(cuts)}개뿐이다 — 재료가 빠졌는지 확인할 것', flush=True)
    lead = fa['lead']
    mk = '한국' if fa['kind'] == 'kr' else '미국'
    title = (f"{mk} 증시 {str(fa['date'])[5:].replace('-', '/')} — "
             f"{lead.get('name')} {_pct(lead.get('d1'))}, {fa['mag']}")
    return Script(kind=fa['kind'], date=fa['date'], regime=fa['regime'], cuts=cuts, xcheck=fa.get('xcheck') or [], title=title,
                  desc=f"{fa['date']} {mk} 장 마감" + (f" · 규칙 상태 {fa['gate']['head']}" if fa['kind'] == 'kr' else ''))


# ── 린트 ────────────────────────────────────────────────────────────────────
# ── 조사 검사 (2026-12-01 #31) ──────────────────────────────────────────────
# `X도 내렸습니다` 가 '올랐습니다' 뒤에 오면 틀린 문장이다(첨가 조사로 대조를 말했다).
_UP = re.compile(r'올랐|상승|급등|플러스|앞섰|올라|떴')
_DN = re.compile(r'내렸|하락|급락|마이너스|밀렸|내려|빠졌')
_ALSO = re.compile(r'([가-힣A-Za-z0-9&]+)도\s')


def _dir_of(sen: str) -> int:
    """문장의 방향 — +1 상승 · -1 하락 · 0 알 수 없음. 마지막에 나온 쪽이 그 문장의 결론이다."""
    u = max((m.start() for m in _UP.finditer(sen)), default=-1)
    d = max((m.start() for m in _DN.finditer(sen)), default=-1)
    return 0 if u == d else (1 if u > d else -1)


def josa_problems(say: str) -> list:
    """한 컷 자막의 조사 문제. 빈 목록이면 통과."""
    out = []
    sens = [x for x in re.split(r'(?<=[.?!])\s+', say) if x.strip()]
    prev = 0
    for sen in sens:
        cur = _dir_of(sen)
        m = _ALSO.search(sen)
        if m and prev and cur and prev != cur:
            w = m.group(1)
            out.append(f"'{w}도' 가 대조인데 첨가 조사다 → '{w}{J.eun(w)}': {sen}")
        if cur:
            prev = cur
    return out


def lint(s: Script) -> list:
    """발행 전 검사 — 빈 목록이면 통과. 하나라도 나오면 사람이 보기 전에 고친다."""
    bad = []
    if not (4 <= len(s.cuts) <= 5):
        bad.append(f'컷 {len(s.cuts)}개 — 4~5컷이어야 한다')
    # 컷이 없으면 아래 검사는 전부 마지막 컷을 본다 — 그냥 터지지 말고 문제로 적는다(2026-12-01)
    if s.cuts:
        if s.cuts[-1].key != 'rule':
            bad.append('마지막 컷이 내 규칙이 아니다 — 결론과 유입이 거기 있다')
        # 2026-12-02: CTA 를 줄이면서 '대시보드' 가 빠졌다 — 유입 경로를 가리키는 말이면 된다.
        if not re.search(r'대시보드|사이트|프로필 링크', s.cuts[-1].say):
            bad.append('마지막 컷에 사이트 안내가 없다 — 쇼츠만 보고 끝난다(유입 0)')
    for i, c in enumerate(s.cuts, 1):
        tag = f'컷{i}({c.key})'
        n = len(c.say)
        hi = CUT_MAX.get(c.key, MAX_CH)
        if not (MIN_CH <= n <= hi):
            bad.append(f'{tag} {n}자 — {MIN_CH}~{hi}자를 벗어났다: {c.say}')
        if BAN.search(c.say):
            bad.append(f'{tag} 매수·매도 권유 표현: {BAN.search(c.say).group(0)}')
        if WRITTEN.search(c.say):
            bad.append(f'{tag} 글 문체가 섞였다(기계 치환 흔적): {WRITTEN.search(c.say).group(0)}')
        bad += [f'{tag} 조사 — {x}' for x in josa_problems(c.say)]
        for sen in [x for x in re.split(r'(?<=[.?!])\s+', c.say) if x.strip()]:
            k = len(_NUM.findall(_TERM.sub('△', sen)))
            if k > 1:
                bad.append(f'{tag} 한 문장에 숫자 {k}개(1문장 1숫자): {sen}')
        if not c.big and (c.viz or {}).get('type') not in ('flowsec', 'movers', 'secmovers', 'newhigh'):
            # 컷3·4는 원래 박스 목록 레이아웃이라 큰 숫자가 없다(2026-12-15 원본 구조)
            bad.append(f'{tag} 큰 숫자가 없다 — 1카드 = 숫자 1개')
        if len(_NUM.findall(c.big)) > 1:
            bad.append(f'{tag} 큰 숫자가 2개 이상: {c.big}')
        bad += [f'{tag} 음성 — {x}' for x in SP.lint(c.spoken)]
    # 같은 묶음으로 나가는 카드뉴스 캡션과 숫자가 갈리면 막는다(2026-12-01 #31).
    #   반올림 차이('(경고)')는 막지 않고 적기만 한다 — 그걸로 발행을 멈추면 매일 멈춘다.
    bad += [f'숫자 대조 — {x}' for x in (s.xcheck or []) if '(경고)' not in x]
    for x in (s.xcheck or []):
        if '(경고)' in x:
            print(f'::warning::쇼츠 숫자 대조 — {x}')
    n = max(len(s.cuts), 1)
    lo = SEC_LO * n
    hi = SEC_HI * n + sum(SEC_EXTRA.get(c.key, 0.0) for c in s.cuts)
    if not (lo <= s.sec <= hi):
        bad.append(f'전체 {s.sec:.1f}초 — 컷 {len(s.cuts)}개면 {lo:.0f}~{hi:.0f}초여야 한다')
    #   합계만 보면 한 컷이 혼자 늘어져도 다른 컷이 짧아 가려진다 — 2026-12-10 에 컷④ 가
    #   8.8초였는데 합계로는 통과 직전이었다. 컷 단위로도 본다.
    for c in s.cuts:
        if c.sec > SEC_CUT_HI:
            bad.append(f'컷({c.key}) {c.sec:.1f}초 — 한 컷은 {SEC_CUT_HI:.1f}초를 넘지 않는다')
    return bad


def main(argv):
    import json
    import sys
    kind = next((a for a in argv if a in ('kr', 'daily')), 'kr')
    s = build(kind=kind)
    if '--json' in argv:
        print(json.dumps(s.dump(), ensure_ascii=False, indent=1))
        return 0
    print(f"{s.title}\n— {s.regime} · 컷 {len(s.cuts)} · {s.sec:.1f}초\n")
    for i, c in enumerate(s.cuts, 1):
        print(f"[{i}] {c.title or '아웃트로'}  «{c.big}» {c.big_label}")
        print(f"    자막({len(c.say)}자) {c.say}")
        print(f"    음성({c.sec:.1f}초) {c.spoken}")
        if c.note:
            print(f"    보조 {c.note}")
    pr = lint(s)
    print('\n린트:', '통과' if not pr else '')
    for x in pr:
        print('  ✗', x)
    return 1 if pr else 0


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
