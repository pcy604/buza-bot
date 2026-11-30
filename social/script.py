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


def _and(ws: list) -> str:
    """['기관','개인'] → '기관과 개인'."""
    if not ws:
        return ''
    out = ws[0]
    for x, y in zip(ws, ws[1:]):
        out += ('과 ' if _josa(x, '이', '가') == '이' else '와 ') + y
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


# ── 컷 ②  시장 폭 (ui_home._breadth_box) ───────────────────────────────────
def cut_breadth(fa: dict) -> Cut | None:
    """사이트 '시장 폭' 카드 그대로 — 상승/보합/하락 분포와 비율.

    ⚠️ **분모를 섞지 않는다.** 같은 화면에 분모가 셋이던 사고가 있었다
    (2026-11-23 ui_home: Yahoo 시총 1,000억+ · 네이버 전 종목 · ctx 30일 평균).
    이 컷은 `internals_kr.breadth_all` **한 기준만** 쓰고 모수를 보조줄에 적는다.
    """
    b, reg = fa['breadth'] or {}, fa['regime']
    hl = fa.get('hilo') or {}
    if b.get('rate') is None:
        return cut_megacaps(fa)                    # 미국판 — 국내 내부 지표가 없다
    rate = b['rate']
    if reg == 'up':
        p = f"시총 상위 중 {rate:.0f}%가 올랐습니다."
    elif reg == 'down':
        p = f"시총 상위 중 오른 건 {rate:.0f}%뿐입니다."
    else:
        p = f"오른 종목은 {rate:.0f}%로 반반이었습니다."
    ex = []
    if hl.get('nh') is not None:
        ex.append(f"이번 주 신고가는 {hl['nh']}종{'뿐입니다' if (hl.get('nl') or 0) > hl['nh'] else '입니다'}.")
    if b.get('turnover'):
        ex.append(f"거래대금은 {b['turnover']}원이었습니다.")
    return Cut('breadth', '시장 폭', _fit(p, ex),
               big=f"{rate:.0f}%", big_label=f"{b['universe']:,}종목 중 {b['up']:,}종 상승",
               big_tone='up' if rate >= 50 else 'down',     # 비율엔 부호가 없다 — 뜻으로 칠한다
               note=_note([f"{b['basis']} 기준" if b.get('basis') else '',
                           f"신고가 {hl.get('nh')} · 신저가 {hl.get('nl')}" if hl.get('nh') is not None else '']),
               viz=dict(type='stack', up=b['up'], flat=b.get('flat') or 0, down=b['down']))


def cut_megacaps(fa: dict) -> Cut | None:
    """미국판 ② — 시장을 끄는 대형주. `facts.us.megacaps`(구조화)."""
    mg = fa.get('us_megacaps') or []
    hl = fa.get('hilo') or {}
    if not mg:
        return None
    top = max(mg, key=lambda x: abs(x.get('d1') or 0))
    up_n = sum(1 for x in mg if (x.get('d1') or 0) >= 0)
    # '10종 중 10종' 처럼 한 문장에 숫자를 둘 넣지 않는다 — 귀로 못 따라간다
    if up_n == len(mg):
        p = '대형주는 하나도 빠지지 않았습니다.'
    elif up_n == 0:
        p = '대형주는 전부 내렸습니다.'
    else:
        p = f"대형주는 {up_n}종이 올랐습니다."
    ex = [f"{top['name']}{_josa(top['name'], '이', '가')} {_ab(top['d1'])}% "
          f"{'올랐습니다' if (top.get('d1') or 0) >= 0 else '내렸습니다'}."]
    if hl.get('nl') is not None and hl.get('nh') is not None:
        ex.append(f"이번 주 신저가는 {hl['nl']}종입니다." if hl['nl'] > hl['nh']
                  else f"이번 주 신고가는 {hl['nh']}종입니다.")
    return Cut('breadth', '대형주', _fit(p, ex),
               big=_pct(top.get('d1')), big_label=top['name'],
               note=_note([f"시총 상위 {len(mg)}종",
                           f"주간 신고가 {hl.get('nh')} · 신저가 {hl.get('nl')}" if hl.get('nh') is not None else '']),
               viz=dict(type='bars', unit='%', items=[(x['name'], x.get('d1')) for x in mg[:5]]))


# ── 컷 ③  업종 (ui_home 히트맵 · facts.us.sectors) ──────────────────────────
def cut_sector(fa: dict) -> Cut | None:
    """사이트 '업종 히트맵' 자리. 한국 = internals_kr.sectors · 미국 = facts.us.sectors.

    2026-11-30 — 미국판이 3컷 14초로 쪼그라들어 있던 원인이 여기다.
    `narrative.sector` 가 미국판에선 **빈 문자열**인데 거기서 정규식으로 뽑고 있었다.
    구조화된 `facts.us.sectors`(XLK 등 11개 섹터 ETF)를 그대로 쓴다.
    """
    kr = bool(fa['sectors_up'] or fa['sectors_dn'])
    ups = fa['sectors_up'] if kr else sorted(fa.get('us_sectors') or [], key=lambda x: -x[1])[:3]
    dns = fa['sectors_dn'] if kr else sorted(fa.get('us_sectors') or [], key=lambda x: x[1])[:2]
    if not ups and not dns:
        return None
    lead = ups[0] if (fa['regime'] != 'down' and ups) else (dns[0] if dns else ups[0])
    other = (dns[0] if lead in ups else (ups[0] if ups else None))
    p = (f"업종은 {lead[0]}{_josa(lead[0], '이', '가')} {_ab(lead[1], 0)}% "
         f"{'올라' if lead[1] >= 0 else '내려'} 가장 컸습니다.")
    ex = []
    if other and (other[1] >= 0) != (lead[1] >= 0):
        ex.append(f"반대로 {other[0]}{_josa(other[0], '은', '는')} {_ab(other[1], 0)}% "
                  f"{'올랐습니다' if other[1] >= 0 else '내렸습니다'}.")
    elif len(ups) > 1:
        ex.append(f"{ups[1][0]}도 뒤를 이었습니다.")
    if kr and fa['themes_up']:
        ex.append(f"테마는 {fa['themes_up'][0][0]}{_josa(fa['themes_up'][0][0], '이', '가')} 앞섰습니다.")
    items = [x for x in ups] + [x for x in dns if x not in ups]
    return Cut('sector', '업종', _fit(p, ex), big=_pct(lead[1]), big_label=lead[0],
               note=_note(['시총가중 · 한국 업종' if kr else '미국 11개 섹터 ETF',
                           f"강세 {len(ups)} · 약세 {len(dns)}"]),
               viz=dict(type='bars', unit='%', items=items[:5]))


# ── 컷 ④  수급 (ui_home.flow_box) ───────────────────────────────────────────
def cut_flow(fa: dict) -> Cut | None:
    """사이트 '수급 — 투자자별 매매' 카드. 한국 = 외국인·기관·개인 + 신용잔고.

    미국판에는 투자자별 수급이 없다 → 같은 자리에 **돈의 방향**(달러·금·유가·구리 + 하이일드).
    숫자는 전부 `facts.ctx.flow` · `facts.us.assets` 구조화 필드다(문자열 파싱 아님).
    """
    ft, cr = fa['flow_today'], fa['credit']
    if ft:
        who = sorted(ft.items(), key=lambda kv: -abs(kv[1][0]))
        big_who, v = who[0], who[0][1][0]
        opp = [k for k, (x, _) in who if (x >= 0) != (v >= 0)]
        p = (f"{big_who[0]}{_josa(big_who[0], '이', '가')} {big_who[1][1].lstrip('+-')}를 "
             f"{'샀습니다' if v >= 0 else '팔았습니다'}.")
        ex = []
        if opp:
            ex.append(f"{_and(opp)}{_josa(opp[-1], '은', '는')} 반대였습니다.")
        if cr.get('v'):
            ex.append(f"신용잔고는 {cr['v'] / 1e4:,.1f}조입니다.")
        return Cut('flow', '수급', _fit(p, ex), big=big_who[1][1], big_label=f"코스피 {big_who[0]} 순매수",
                   note=_note([f"신용잔고 고점 대비 {cr.get('from_peak', 0):+.0f}%" if cr.get('v') else '',
                               f"외국인 20일 누적 {fa['foreign']['d20'] / 1e4:+,.1f}조"
                               if (fa.get('foreign') or {}).get('d20') is not None else '']),
                   viz=dict(type='flow', items=[(k, x[0], x[1]) for k, x in who]))
    assets = fa.get('us_assets') or []
    if not assets:
        return None
    top = max(assets, key=lambda x: abs(x[1]))
    hy = fa.get('hy') or {}
    p = (f"{top[0]}{_josa(top[0], '이', '가')} {_ab(top[1])}% "
         f"{'올라' if top[1] >= 0 else '내려'} 가장 크게 움직였습니다.")
    ex = [f"하이일드 스프레드는 {hy['close']:.1f}%입니다." if hy.get('close') is not None else '']
    return Cut('flow', '돈의 방향', _fit(p, [x for x in ex if x]),
               big=_pct(top[1]), big_label=top[0],
               note=_note(['달러·금·유가·구리', f"하이일드 {hy.get('close')}%" if hy.get('close') else '']),
               viz=dict(type='bars', unit='%', items=assets[:5]))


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
    # 유입 — 쇼츠의 마지막 말은 '사이트에 무엇이 더 있나' 여야 한다. 2026-11-30 차니:
    #   "지금 쇼츠는 단순 뉴스 요약이라 대시보드로 유입이 안 된다."
    #   종목 권유는 금지(CLAUDE.md 11-22)이므로 **무엇이 있는지 사실만** 말한다.
    #   길이에 밀려 빠지면 안 되므로 **맨 앞 후보**로 넣는다. 확정/오늘이 갈린 사실은
    #   화면(게이지 + 보조줄)이 숫자로 보여 준다 — 음성은 '규칙 상태 + 어디서 보나' 둘만.
    ex.insert(0, f"매수 후보 {buys}종은 사이트에 있습니다." if buys else '오늘 숫자 원본은 사이트에 있습니다.')
    return Cut('rule', '내 규칙', _fit(p, ex),
               big={'open': '매수 가능', 'closed': '매수 중지', 'partial': '부분 허용'}.get(g['state'], '판정 불가'),
               big_label=f"주봉 {lbl} · {g.get('basis') or g.get('made') or ''} 확정",
               big_tone='flat',      # 등락이 아니다 — 부호 색을 칠하면 뜻이 뒤집힌다(CLAUDE.md 표 규칙과 같은 이유)
               note=_note([flip_s.rstrip('.') if flip_s else '',
                           f"매수 후보 {buys}종" if buys else '']),
               viz=dict(type='gauge', rows=[dict(lab=r['lab'], gap=r.get('live_gap'), ok=r['rule_ok'],
                                                 last=r.get('last'), ma=r.get('ma')) for r in rows], lbl=lbl))


# ── 조립 ────────────────────────────────────────────────────────────────────
def build(fa: dict | None = None, kind: str = 'kr', **kw) -> Script:
    fa = fa or SRC.facts(kind, **kw)
    # 사이트 종합 탭과 **같은 순서**(역피라미드) — 보고 온 사람이 사이트에서 같은 걸 본다.
    #   ① 오늘 시장 → ② 시장 폭 → ③ 업종 → ④ 수급 → ⑤ 내 규칙 + 사이트 안내
    cuts = [c for c in (cut_hook(fa), cut_breadth(fa), cut_sector(fa), cut_flow(fa), cut_rule(fa)) if c]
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
    if keys[-1] != 'rule':
        bad.append('마지막 컷이 내 규칙이 아니다 — 결론과 유입이 거기 있다')
    if '사이트' not in s.cuts[-1].say:
        bad.append('마지막 컷에 사이트 안내가 없다 — 쇼츠만 보고 끝난다(유입 0)')
    for i, c in enumerate(s.cuts, 1):
        tag = f'컷{i}({c.key})'
        n = len(c.say)
        if not (MIN_CH <= n <= MAX_CH):
            bad.append(f'{tag} {n}자 — {MIN_CH}~{MAX_CH}자를 벗어났다: {c.say}')
        if BAN.search(c.say):
            bad.append(f'{tag} 매수·매도 권유 표현: {BAN.search(c.say).group(0)}')
        if WRITTEN.search(c.say):
            bad.append(f'{tag} 글 문체가 섞였다(기계 치환 흔적): {WRITTEN.search(c.say).group(0)}')
        for sen in [x for x in re.split(r'(?<=[.?!])\s+', c.say) if x.strip()]:
            k = len(_NUM.findall(_TERM.sub('△', sen)))
            if k > 1:
                bad.append(f'{tag} 한 문장에 숫자 {k}개(1문장 1숫자): {sen}')
        if not c.big:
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
