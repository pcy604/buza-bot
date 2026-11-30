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

from . import sources as SRC
from . import speech as SP

# 컷 길이 — 목표는 35~45자다. 아래위 5자는 살아 있는 숫자(자리수·종목명)가 만드는 폭이라 허용하고,
# 그 밖으로 나가면 lint 가 막는다. 50자를 넘으면 한 컷이 9초를 넘어 숏츠 리듬이 깨진다.
MIN_CH, MAX_CH = 30, 50
AIM_LO, AIM_HI = 35, 45
OUTRO_MAX = 34
TOTAL_LO, TOTAL_HI = 33.0, 47.0

# 발행 전 금지어 — 개별 종목 매수·매도 권유(유사투자자문). 사실 기술은 허용.
BAN = re.compile(r'사세요|사야|사라|매수하세요|매수하라|매도하세요|팔아라|파세요|추천|담으|담아|'
                 r'들어가세요|지금이 기회|무조건|보장|확실히 오른|필수 매수')
# 글 문체(평서 종결)가 섞였는지 — 숏츠 대본에 있으면 기계 치환의 흔적이다
WRITTEN = re.compile(r'(했|이|았|었|였|진|난|없|있|린|졌|랐|렸|된)다[.!]')
_NUM = re.compile(r'[\d]+(?:[.,]\d+)*')
# 규칙·지표 **이름**에 든 숫자는 수치가 아니다 — '5주선'·'52주 신고가'·'거래대금 1위'.
#   이걸 세면 1문장 1숫자 검사가 이름 때문에 걸린다(2026-11-30).
_TERM = re.compile(r'(?:S&P|KOSPI|KOSDAQ|코스피|코스닥|나스닥|다우)\s*\d+'
                   r'|\d+\s*(?:주선|일선|주 신고가|주 신저가|주 고점|주 저점|주 평균|위|대|호)')


@dataclass
class Cut:
    key: str
    title: str
    say: str                      # 자막 = 음성 문장(같은 문장을 보여 준다 — 무음 시청이 많다)
    big: str = ''                 # 큰 숫자 하나
    big_label: str = ''
    big_tone: str = 'auto'        # auto(부호대로 색) | flat(등락이 아닌 값은 칠하지 않는다)
    note: str = ''               # 화면 보조 한 줄(출처·주도주)
    viz: dict = field(default_factory=dict)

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
def _fit(primary: str, extras: list) -> str:
    """주 문장 + 덧붙일 문장들 → 35~45자에 들어가게. 짧으면 더 붙이고, 넘치면 안 붙인다."""
    out = primary.strip()
    for e in extras:
        e = (e or '').strip()
        if not e or len(out) >= AIM_LO:
            if not e or len(out) + 1 + len(e) > AIM_HI:
                continue
        if len(out) + 1 + len(e) <= MAX_CH:
            out = out + ' ' + e
    return out


def _pct(v, nd=1) -> str:
    return '-' if v is None else f'{v:+.{nd}f}%'


def _ab(v, nd=1) -> str:
    """부호 없는 크기 — '4.9% 올랐습니다' 처럼 동사가 방향을 말할 때."""
    return '-' if v is None else f'{abs(v):.{nd}f}'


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


def _josa(w: str, a: str, b: str) -> str:
    """받침 여부로 조사 — '전선이' / '반도체가'.

    영문·숫자로 끝나는 이름은 **읽는 소리**로 판정한다('S&P500' → '에스앤피 오백' → 받침 있음 → 이).
    2026-11-30: 자막에 'S&P500가' 가 찍혔다.
    """
    w = SP.read(str(w)) if re.search(r'[A-Za-z0-9]$', str(w).strip()) else str(w)
    ch = (w.strip() or 'a')[-1]
    return a if ('가' <= ch <= '힣' and (ord(ch) - 0xAC00) % 28) else b


# ── 컷 ①  훅 ────────────────────────────────────────────────────────────────
_MOVE = {('up', '급등'): '급하게 올랐습니다', ('up', '상승'): '올랐습니다',
         ('down', '급락'): '급하게 빠졌습니다', ('down', '하락'): '내렸습니다'}


def cut_hook(fa: dict) -> Cut:
    lead, reg = fa['lead'], fa['regime']
    nm, d1 = lead.get('name', ''), lead.get('d1')
    itr = fa.get('intraday') or {}
    if reg == 'flat':
        # 보합일엔 지수가 '가장 큰 변화' 가 아니다 — 움직인 건 종목·업종이다
        rate = (fa['breadth'] or {}).get('rate')
        sec = (fa['sectors_up'] or [('', 0)])[0]
        p = f"{nm}는 오늘 {_ab(d1)}%로 제자리였습니다."
        # 시장 폭은 컷③ 의 큰 숫자다 — 여기 또 넣으면 같은 숫자를 두 번 말한다(2026-11-30 실측)
        ex = [f"그런데 {sec[0]}{_josa(sec[0], '이', '가')} {_ab(sec[1], 0)}% 혼자 뛰었습니다." if sec[0] else '',
              f"코스닥은 {_ab((fa.get('second') or {}).get('d1'))}%였습니다."
              if (fa.get('second') or {}).get('d1') is not None else '']
    else:
        p = f"{nm}{_josa(nm, '이', '가')} 오늘 {_ab(d1)}% {_MOVE.get((reg, fa['mag']), '움직였습니다')}."
        ex = []
        if itr and itr.get('dir') == 'down' and reg == 'up':
            ex.append(f"장중 {_ab(itr['pct'])}%까지 밀렸다가 끝에 더 올라갔습니다.")
        elif itr and itr.get('dir') == 'up' and reg == 'down':
            ex.append(f"장중 {_ab(itr['pct'])}%까지 올랐다가 결국 밀렸습니다.")
        sec2 = fa.get('second') or {}
        if sec2.get('d1') is not None:
            ex.append(f"{sec2.get('name')}도 {_ab(sec2['d1'])}% {'올랐습니다' if sec2['d1'] >= 0 else '내렸습니다'}.")
    _sp = [x for x in (lead.get('spark') or []) if x is not None][-60:]
    return Cut('hook', '오늘의 시장', _fit(p, ex),
               big=_pct(d1), big_label=f"{nm} {lead.get('close'):,.0f}" if lead.get('close') else nm,
               note=_note([f"거래대금 {fa['breadth']['turnover']}" if (fa['breadth'] or {}).get('turnover') else '',
                           f"52주 고점 대비 {lead.get('from_52w_high'):+.0f}%" if lead.get('from_52w_high') is not None else '']),
               viz=dict(type='spark', points=_sp, caption=f'최근 {len(_sp)}거래일 종가',
                        dir='up' if len(_sp) > 1 and _sp[-1] >= _sp[0] else 'down'))


# ── 컷 ②  왜 ────────────────────────────────────────────────────────────────
def cut_cause(fa: dict) -> Cut | None:
    """미국·반도체·환율 중 **움직임이 큰 1~2개**. 기사 숫자는 쓰지 않는다(출처만 화면에)."""
    ov, reg = fa['overseas'], fa['regime']
    sox, ndq, fx, vix = ov.get('sox') or {}, ov.get('ndq') or {}, ov.get('fx') or {}, ov.get('vix') or {}
    if sox.get('d1') is None and ndq.get('d1') is None:
        return None
    # 간밤 미국은 '먼저 움직인 쪽' 이다. 같은 방향이면 원인, 반대 방향이면 그렇다고 말한다.
    us = sox if (sox.get('d1') is not None and abs(sox.get('d1') or 0) >= abs(ndq.get('d1') or 0)) else ndq
    us_nm = {'필라델피아 반도체': '미국 반도체'}.get(us.get('name'), us.get('name'))
    same = (us.get('d1') or 0) >= 0 if reg != 'down' else (us.get('d1') or 0) < 0
    verb = '올랐습니다' if (us.get('d1') or 0) >= 0 else '빠졌습니다'
    p = f"간밤 {us_nm}{_josa(us_nm, '이', '가')} {_ab(us.get('d1'))}% {verb}."
    if not same and reg != 'flat':
        p = f"간밤 {us_nm}는 {_ab(us.get('d1'))}% {verb}, 방향이 달랐습니다."
    ex = []
    if fx.get('close') is not None and abs(fx.get('d1') or 0) >= 0.3:
        ex.append(f"환율도 {fx['close']:,.0f}원까지 "
                  + ('내려왔습니다.' if (fx.get('d1') or 0) < 0 else '올랐습니다.'))
    if vix.get('close') is not None and abs(vix.get('d1') or 0) >= 5:
        ex.append(f"공포지수는 {vix['close']:.0f}로 "
                  + ('내려앉았습니다.' if (vix.get('d1') or 0) < 0 else '튀어올랐습니다.'))
    if ndq is not us and ndq.get('d1') is not None:
        ex.append(f"나스닥은 {_ab(ndq['d1'])}% {'올랐습니다' if ndq['d1'] >= 0 else '내렸습니다'}.")
    items = [(({'필라델피아 반도체': '미국 반도체'}.get(x.get('name'), x.get('name'))), x.get('d1'))
             for x in (sox, ndq, ov.get('sp') or {}, fx) if x.get('d1') is not None]
    nw = (fa.get('news') or [{}])[0]
    return Cut('cause', '왜 올랐나' if reg == 'up' else '왜 내렸나' if reg == 'down' else '간밤 해외',
               _fit(p, ex), big=_pct(us.get('d1')), big_label=us_nm,
               note=(f"{nw['cause']} · 출처 {nw['source']}" if nw.get('cause') else
                     f"간밤 미국 {ov.get('date', '')} 마감"),
               viz=dict(type='bars', items=items, unit='%'))


# ── 컷 ③  국내 체감 ──────────────────────────────────────────────────────────
def cut_domestic(fa: dict) -> Cut | None:
    b, reg = fa['breadth'] or {}, fa['regime']
    lead_s = fa['sectors_up'] if reg != 'down' else fa['sectors_dn']
    ld = (fa.get('leaders') or [{}])[0]
    note = _note([f"{b['basis']} 기준" if b.get('basis') else '',
                  (f"거래대금 1위 {ld['name']} {_pct(ld.get('ret'))}" if ld.get('name') else '')])
    if b.get('rate') is None:
        # 미국 장 마감판 — 국내 내부 지표가 없다. '오늘 한국의 출발선' 으로 바꾼다.
        ks = (fa.get('kr_start') or {}).get('ks') or {}
        kq = (fa.get('kr_start') or {}).get('kq') or {}
        if ks.get('d1') is None:
            return None
        verb = '올랐습니다' if ks['d1'] >= 0 else '내렸습니다'
        p = f"코스피는 직전 거래일에 {_ab(ks['d1'])}% {verb}."
        ex = [f"52주 고점보다는 {_ab(ks.get('from_52w_high'), 0)}% 아래입니다."
              if ks.get('from_52w_high') is not None else '',
              f"코스닥은 {_ab(kq.get('d1'))}% {'올랐습니다' if (kq.get('d1') or 0) >= 0 else '내렸습니다'}."
              if kq.get('d1') is not None else '']
        return Cut('domestic', '한국 출발선', _fit(p, ex),
                   big=_pct(ks['d1']), big_label=f"코스피 {ks.get('close'):,.0f}" if ks.get('close') else '코스피',
                   note=f"직전 거래일 {ks.get('date', '')} 종가",
                   viz=dict(type='bars', unit='%', items=[(x.get('name'), x.get('d1')) for x in (ks, kq)
                                                          if x.get('d1') is not None]))
    rate = b['rate']
    if reg == 'up':
        p = f"시총 상위 종목 중 {rate:.0f}%가 올랐습니다."
    elif reg == 'down':
        p = f"시총 상위 종목 중 오른 건 {rate:.0f}%뿐입니다."
    else:
        p = f"오른 종목은 {rate:.0f}%로 반반이었습니다."
    ex = []
    if lead_s:
        n1 = lead_s[0][0]
        if len(lead_s) > 1:
            ex.append(f"{n1}과 {lead_s[1][0]}{_josa(lead_s[1][0], '이', '가')} 가장 "
                      + ('셌습니다.' if reg != 'down' else '많이 빠졌습니다.'))
        else:
            ex.append(f"{n1}{_josa(n1, '이', '가')} 가장 " + ('셌습니다.' if reg != 'down' else '많이 빠졌습니다.'))
    if b.get('new_high') is not None:
        ex.append(f"52주 신고가는 {b['new_high']}종목입니다.")
    return Cut('domestic', '국내 체감', _fit(p, ex),
               big=f"{rate:.0f}%", big_label=f"{b['universe']:,}종목 중 {b['up']:,}종 상승",
               big_tone='auto' if rate >= 50 else 'down', note=note,
               viz=dict(type='bars', items=[(n, v) for n, v in lead_s], unit='%'))


# ── 컷 ④  내 규칙 ────────────────────────────────────────────────────────────
def cut_rule(fa: dict) -> Cut:
    """plan_latest.json 의 **확정 판정**과 오늘 종가 거리를 같이 말한다.

    둘이 갈리는 날이 있다(2026-11-30: 확정은 코스피 5주선 아래, 오늘 종가는 +1.9% 위).
    확정만 말하면 화면과 어긋나고, 오늘만 말하면 규칙을 어기는 말이 된다.
    """
    g = fa['gate']
    rows, lbl = g.get('rows') or [], g.get('lbl') or '5주선'
    kr = next((r for r in rows if r['lab'] == '코스피'), {})
    kq = next((r for r in rows if r['lab'] == '코스닥'), {})
    on = [r['lab'] for r in rows if r['rule_ok']]
    # 오늘 종가가 확정 판정과 갈린 지수 — 2026-11-30 이 그 날이다(확정 아래 · 오늘 +1.9% 위).
    #   이 문장이 가장 할 말이 많은 사실이라 **주 문장과 길이를 맞춰 반드시 들어가게** 한다.
    flip = next((r for r in rows if r.get('live_on') and not r['rule_ok'] and r.get('live_gap') is not None), None)
    flip_s = (f"{flip['lab']}도 오늘 {lbl}을 {abs(flip['live_gap']):.1f}% 넘었습니다." if flip else '')
    if g['state'] == 'open':
        p = '제 규칙은 지금 신규 매수를 열어 두고 있습니다.'
        ex = [f"두 지수 모두 {lbl} 위입니다."]
    elif g['state'] == 'closed':
        p = '신규 매수는 지금 막혀 있습니다.' if flip else '제 규칙은 지금 신규 매수를 막고 있습니다.'
        ex = [flip_s, f"코스피가 금요일에 {lbl} 아래였습니다."]
    elif g['state'] == 'partial':
        p = f"{on[0]}만 신규 매수가 열려 있습니다."
        off = next((r for r in rows if not r['rule_ok']), {})
        ex = [flip_s, f"{off.get('lab', '')}는 금요일에 {lbl} 아래였습니다."]
    else:
        p = '이번 주 계획표가 없어 규칙 판정을 못 합니다.'
        ex = ['다음 계획표가 나오면 다시 판정합니다.']
    buys = len(((fa.get('plan') or {}).get('sleeves') or {}).get('KR', {}).get('buys') or [])
    return Cut('rule', '내 규칙', _fit(p, ex),
               big={'open': '매수 가능', 'closed': '매수 중지', 'partial': '부분 허용'}.get(g['state'], '판정 불가'),
               big_label=f"주봉 {lbl} · {g.get('basis') or g.get('made') or ''} 확정",
               big_tone='flat',      # 등락이 아니다 — 부호 색을 칠하면 뜻이 뒤집힌다(CLAUDE.md 표 규칙과 같은 이유)
               note=(f"이번 주 계획표 매수 후보 {buys}종" if buys else '') ,
               viz=dict(type='gauge', rows=[dict(lab=r['lab'], gap=r.get('live_gap'), ok=r['rule_ok'],
                                                 last=r.get('last'), ma=r.get('ma')) for r in rows], lbl=lbl))


def cut_outro(fa: dict) -> Cut:
    return Cut('outro', '', '규칙과 실제 원장은 매일 사이트에 그대로 공개합니다.',
               big='', big_label='', note='과거 데이터 기반 기록이며 투자 권유가 아닙니다',
               viz=dict(type='brand'))


# ── 조립 ────────────────────────────────────────────────────────────────────
def build(fa: dict | None = None, kind: str = 'kr', **kw) -> Script:
    fa = fa or SRC.facts(kind, **kw)
    cuts = [c for c in (cut_hook(fa), cut_cause(fa), cut_domestic(fa), cut_rule(fa)) if c]
    cuts.append(cut_outro(fa))
    lead = fa['lead']
    mk = '한국' if fa['kind'] == 'kr' else '미국'
    title = (f"{mk} 증시 {str(fa['date'])[5:].replace('-', '/')} — "
             f"{lead.get('name')} {_pct(lead.get('d1'))}, {fa['mag']}")
    return Script(kind=fa['kind'], date=fa['date'], regime=fa['regime'], cuts=cuts, title=title,
                  desc=f"{fa['date']} {mk} 장 마감 · 규칙 상태 {fa['gate']['head']}")


# ── 린트 ────────────────────────────────────────────────────────────────────
def lint(s: Script) -> list:
    """발행 전 검사 — 빈 목록이면 통과. 하나라도 나오면 사람이 보기 전에 고친다."""
    bad = []
    if not (4 <= len(s.cuts) <= 5):
        bad.append(f'컷 {len(s.cuts)}개 — 4~5컷이어야 한다')
    keys = [c.key for c in s.cuts]
    if keys[-1] != 'outro':
        bad.append('마지막 컷이 아웃트로가 아니다')
    if 'rule' not in keys:
        bad.append('내 규칙 컷이 없다 — 이 연재의 결론 블록이다')
    for i, c in enumerate(s.cuts, 1):
        tag = f'컷{i}({c.key})'
        n = len(c.say)
        if c.key == 'outro':
            if n > OUTRO_MAX:
                bad.append(f'{tag} {n}자 — 아웃트로는 {OUTRO_MAX}자 안')
        elif not (MIN_CH <= n <= MAX_CH):
            bad.append(f'{tag} {n}자 — {MIN_CH}~{MAX_CH}자를 벗어났다: {c.say}')
        if BAN.search(c.say):
            bad.append(f'{tag} 매수·매도 권유 표현: {BAN.search(c.say).group(0)}')
        if WRITTEN.search(c.say):
            bad.append(f'{tag} 글 문체가 섞였다(기계 치환 흔적): {WRITTEN.search(c.say).group(0)}')
        for sen in [x for x in re.split(r'(?<=[.?!])\s+', c.say) if x.strip()]:
            k = len(_NUM.findall(_TERM.sub('△', sen)))
            if k > 1:
                bad.append(f'{tag} 한 문장에 숫자 {k}개(1문장 1숫자): {sen}')
        if c.key != 'outro' and not c.big:
            bad.append(f'{tag} 큰 숫자가 없다 — 1카드 = 숫자 1개')
        if len(_NUM.findall(c.big)) > 1:
            bad.append(f'{tag} 큰 숫자가 2개 이상: {c.big}')
        bad += [f'{tag} 음성 — {x}' for x in SP.lint(c.spoken)]
    if not (TOTAL_LO <= s.sec <= TOTAL_HI):
        bad.append(f'전체 {s.sec:.1f}초 — {TOTAL_LO:.0f}~{TOTAL_HI:.0f}초를 벗어났다')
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
