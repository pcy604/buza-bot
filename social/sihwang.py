# -*- coding: utf-8 -*-
"""시황 **글** 생성기 — 스레드·네이버용. 쇼츠 대본은 여기서 만들지 않는다 (2026-11-30 개편).

  python -m social.sihwang kr            # 한국 장 마감판 (KST 15:50)
  python -m social.sihwang daily         # 미국 장 마감판 (KST 06:30)
  python -m social.sihwang kr --print    # 파일로 안 쓰고 화면에만

무엇을 만드나
  ① 훅 후보 3개  — 절댓값이 가장 큰 사실부터. 승인 때 사람이 고른다
  ② 카드 배열    — 1카드 = 1문단 = 1포토카드. card/capture/text/say
  ③ 숫자 블록    — numbers
  ④ 고정 블록    — takeaway · caveat · cta · tags
  ⑤ **쇼츠 대본** — `social/script.py` 가 따로 만든 4~5컷(`doc['shorts']`). 글 문장을 치환한 것이
     아니라 처음부터 구어체로 쓴 대사다. 영상은 `python -m social.render` 가 만든다.

2026-11-30 에 고친 것
  · **하락장 문구 하드코딩 제거.** "간밤 미국 증시가 먼저 무너졌다" · "하락의 중심은…" ·
    "전 종목이 하락한 것은 아니다" 가 박혀 있었다. 11-30 은 코스피 +4.9% · 상승 1,024종인데
    그대로 돌리면 전부 거짓 문장이 나간다. 이제 `sources.regime_of()` 로 상승·하락·보합을 가른다.
  · 원천을 `social/sources.py` 한 곳으로(market_report + plan_latest + kr_flow). 저장소 경로도
    환경마다 다른 이름을 다 찾는다(`stock_screener` · `stock-dashboard` · `dash`).
  · 숫자 읽기·발음 사전은 `social/speech.py` 로. `LEX`·`say`·`lint_say` 는 옛 이름으로도 쓸 수 있다.

문체
  stock_screener/CLAUDE.md 공개 문구 규칙 — 평서 종결(~했다)·명사형·전문 용어. 구어체·질문형 금지.
  (**쇼츠 대본만 구어체다** — 2026-11-30 차니 지시. 글·사이트 문구는 그대로 평서체.)
"""
import json
import sys
from datetime import date
from pathlib import Path

from . import script as SC
from . import sources as SRC
from .script import _josa
from .speech import LEX, lint as lint_say, read, say, say_num as _say_num   # noqa: F401 (옛 이름 유지)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'content'
DASH = 'https://stock-dashboard-dmfvhcig7brge7utl7et5r.streamlit.app/'


def card(key, capture, text, guess='', big='', big_label='', short='', big_tone='auto'):
    """카드 하나 = 글 한 문단 = 포토카드 한 장.

    text  — 글(스레드·네이버)과 포토카드 자막. 길어도 된다.
    short — 포토카드 한 줄 요약. **쇼츠 대본은 여기가 아니라 `social/script.py` 다**(2026-11-30).
            옛 숏츠 경로(`social/frame.py`)가 아직 이 값을 읽으므로 비워 두지 않는다.
    big/big_label — 카드 위에 크게 띄울 숫자 한 개.
    big_tone — 'auto'(부호대로 초록/빨강) | 'flat'(중립).
            **등락이 아닌 숫자에 색을 칠하면 뜻이 뒤집힌다.** 실측 2026-11-24:
            '매수 재개까지 +8.8%' 가 초록으로 나왔는데 이건 이익이 아니라 거리다.
    """
    sh = short or text
    _sv = say(text)
    return dict(card=key, capture=capture, text=text, say=_sv, say_lint=lint_say(_sv), guess=guess,
                big=big, big_label=big_label, big_tone=big_tone,
                short=sh, short_say=say(sh))


def _pct(v, nd=1):
    return '-' if v is None else f'{v:+.{nd}f}%'


# 쇼츠와 같은 서사 순서. 없는 카드는 건너뛰고, 목록에 없는 카드는 뒤에 그대로 둔다.
STORY = ('global', 'global_risk', 'breadth', 'flow', 'heatmap', 'theme', 'rule')


def _in_story_order(cards: list) -> list:
    """카드를 **이야기 순서**로 — 지수 → 수급 → 돈이 간 종목 → 규칙 (2026-12-01).

    `card()` 의 둘째 인자(capture)가 열쇠다. 목록에 없는 키는 순서를 건드리지 않고 뒤에 붙인다 —
    나중에 카드가 하나 늘었을 때 조용히 사라지면 안 된다.
    """
    rank = {k: i for i, k in enumerate(STORY)}
    known = [c for c in cards if c.get('capture') in rank]
    rest = [c for c in cards if c.get('capture') not in rank]
    return sorted(known, key=lambda c: rank[c['capture']]) + rest


def rule_state(fa: dict | None = None) -> dict:
    """내 규칙이 지금 무엇을 하고 있나 — 모든 콘텐츠의 마지막 블록. 사실만 쓴다."""
    fa = fa or SRC.facts('kr')
    g = fa['gate']
    return dict(head=g['head'], state=g['state'], rows=g['rows'], lbl=g.get('lbl') or '5주선',
                basis=g.get('basis') or g.get('made'),
                gate_lines=[x for x in fa.get('rule_checks') or [] if '5주선' in x and '매수' in x],
                buys=len(((fa.get('plan') or {}).get('sleeves') or {}).get('KR', {}).get('buys') or []))


# ── 한국 장 마감판 ────────────────────────────────────────────────────────────
def build_kr(fa: dict | None = None):
    fa = fa or SRC.facts('kr')
    reg, mag, d = fa['regime'], fa['mag'], fa['date']
    ks, kq = fa['lead'], fa['second']
    ov = fa['overseas']
    sox, vix, ndq, fx = ov.get('sox') or {}, ov.get('vix') or {}, ov.get('ndq') or {}, ov.get('fx') or {}
    b = fa['breadth']
    rs = rule_state(fa)
    cards, numbers, hooks = [], [], []
    UP = reg == 'up'

    # ① 글로벌 — 원인이 밖에 있으면 밖부터. 방향은 그날 숫자로 정한다(하드코딩 금지)
    if sox.get('d1') is not None:
        us_up = sox['d1'] >= 0
        lead_in = ('간밤 미국 증시가 먼저 올랐다.' if us_up else '간밤 미국 증시가 먼저 무너졌다.')
        tail = ('이 흐름의 연장선에 있다.' if us_up == UP else '간밤 미국과 방향이 갈렸다.')
        t = (f"{lead_in} 필라델피아 반도체 {_pct(sox['d1'])}, 나스닥 {_pct(ndq.get('d1'))}. "
             + (f"변동성지수 VIX는 {vix.get('close')}로 하루 {abs(vix.get('d1') or 0):.1f}% "
                f"{'올랐다' if (vix.get('d1') or 0) >= 0 else '내렸다'}. " if vix.get('close') is not None else '')
             + (f"원/달러는 {fx.get('close'):,.0f}원이다. " if fx.get('close') is not None else '')
             + f"코스피 {_pct(ks.get('d1'))}, 코스닥 {_pct(kq.get('d1'))}는 {tail}")
        cards.append(card('글로벌 마켓', 'global', t,
                          big=_pct(sox['d1']), big_label='필라델피아 반도체',
                          short=('간밤 미국이 먼저 올랐다. 반도체가 가장 크게 움직였다.' if us_up
                                 else '간밤 미국이 먼저 무너졌다. 반도체가 가장 크게 빠졌다.')))
        numbers += [f"필라델피아 반도체 {sox.get('close'):,.0f} · {_pct(sox['d1'])} · 5일 {_pct(sox.get('d5'))}"]
        if vix.get('close') is not None:
            numbers.append(f"VIX {vix.get('close')} · {_pct(vix.get('d1'))} · 5일 {_pct(vix.get('d5'))}")
        hooks.append(f"코스피 {_pct(ks.get('d1'))}는 결과였다. 간밤 필라델피아 반도체가 "
                     f"{abs(sox['d1']):.1f}% {'올랐다' if us_up else '빠졌다'}.")

    # ② 시장 폭 — 지수보다 체감에 가깝다
    rate = b.get('rate') or 0
    head = ('지수보다 넓은 것은 폭이다.' if rate >= 60 else
            '지수보다 무거운 것은 폭이다.' if rate <= 40 else '지수와 폭이 갈렸다.')
    #  2026-12-16 #5 — 분모는 **전 종목(보합 포함)** 하나다. 보합 수를 같이 적어, 상승과
    #  하락을 더해 100 이 안 되는 까닭이 화면에 보이게 한다(전에는 하락을 '100-상승' 으로
    #  빼서 만들어 보합 46종이 하락으로 둔갑했다).
    #  #3 — 신고가는 **종가 기준**이 머릿수다. 장중에만 찍고 밀린 종목은 따로 적는다
    #  (12-16 '신고가 9종' 에 안랩 -10.9% · 라온시큐어 -13.4% 가 섞여 있었다).
    _dn = b.get('down_rate')
    _rev = b.get('new_high_reversed')
    t = (f"{head} {b.get('basis', '시총 상위')} {b['universe']:,}종목 가운데 "
         f"상승 {b['up']:,}종, 하락 {b['down']:,}종, 보합 {b.get('flat') or 0:,}종으로 상승 비율은 {rate:.0f}%"
         + ('다. ' if rate >= 50 else '에 그쳤다. ')
         + (f"하락 비율은 {_dn:.0f}%다. " if _dn is not None else '')
         + f"종가 기준 52주 신고가는 {b.get('new_high')}종, 신저가는 {b.get('new_low')}종이다. "
         + (f"장중에 신고가를 찍고 밀린 종목이 {_rev}종 더 있다. " if _rev else '')
         + (f"거래대금은 {b['turnover']}원이었다." if b.get('turnover') else ''))
    cards.append(card('오른 종목 비율', 'breadth', t,
                      big=f"{rate:.0f}%", big_label=f"{b['universe']:,}종목 중 {b['up']:,}종 상승",
                      big_tone='auto' if rate >= 50 else 'down',
                      short=f"{b['universe']:,}종목 중 {b['up']:,}종이 올랐다. 신고가는 {b.get('new_high')}종이다."))
    _denom = b.get('denom_txt') or f"{b['universe']:,}종 전체(보합 포함)"
    numbers += [f"시장 폭 상승 {b['up']:,} / 하락 {b['down']:,} / 보합 {b.get('flat') or 0:,} ({_denom})"
                f" · 상승 {rate:.0f}%"
                + (f" · 하락 {b['down_rate']:.0f}%" if b.get('down_rate') is not None else ''),
                f"코스피 {ks.get('close'):,.0f} · {_pct(ks.get('d1'))} · 52주 고점 대비 {_pct(ks.get('from_52w_high'))}"]
    hooks.append(f"{b['universe']:,}개 종목 중 오른 건 {b['up']:,}개다. 52주 신고가는 {b.get('new_high')}개다.")

    # ③ 히트맵 — 무엇이 끌고 갔나 / 끌어내렸나
    mega = fa['megacaps']
    secs = fa['sectors_up'] if UP else fa['sectors_dn']
    mg = ', '.join(f"{m['name']} {_pct(m.get('ret'))}" for m in mega[:3])
    sw = ', '.join(f"{n} {_pct(v)}" for n, v in secs)
    if mg:
        t = ((f"{'상승' if UP else '하락'}의 중심은 시가총액 상위주다. " if reg != 'flat'
              else '시가총액 상위주의 움직임은 다음과 같다. ') + mg + '. '
             + (f"업종 단위로는 {sw}의 {'상승폭' if UP else '낙폭'}이 가장 크다. " if sw else '')
             + '히트맵에서 면적이 큰 칸이 같은 방향으로 움직였다.')
        cards.append(card('업종 히트맵', 'heatmap', t,
                          big=_pct(mega[0].get('ret')), big_label=mega[0]['name'],
                          short=(f"{'끌고 간' if UP else '끌어내린'} 것은 시총 상위주다. "
                                 f"{mega[0]['name']}가 가장 {'무거웠다' if not UP else '셌다'}."),
                          guess=('미국 반도체의 등락이 국내 후방 산업에서 증폭되어 반영된 형태다.'
                                 if sox.get('d1') is not None else '')))

    # ④ 반대쪽 — 그날 방향의 **반대**를 반드시 보여 준다(한 방향만 보여 주면 과장이 된다)
    bits = []
    if UP:
        if fa['sectors_dn']:
            bits.append('약세 업종은 ' + ', '.join(f"{n} {_pct(v)}" for n, v in fa['sectors_dn']) + '이다')
        if b.get('new_low'):
            bits.append(f"52주 신저가는 {b['new_low']}종이 나왔다")
    else:
        if fa['themes_up']:
            bits.append('강세 테마는 ' + ', '.join(f"{n} {_pct(v)}" for n, v in fa['themes_up']) + '이다')
        if fa['leaders']:
            bits.append('거래대금 상위는 ' + ', '.join(f"{x['name']} {_pct(x.get('ret'))}" for x in fa['leaders'][:2]) + '이다')
    if bits:
        t = (f"전 종목이 {'상승' if UP else '하락'}한 것은 아니다. " + '. '.join(bits) + '. '
             '다만 이 종목들은 분석 대상이 아니며 아래 규칙에도 해당하지 않는다.')
        _b = (fa['sectors_dn'] or [(None, None)])[0] if UP else (fa['themes_up'] or [(None, None)])[0]
        # 제목이 내용을 따라가야 한다 — 이 카드는 **그날 방향의 반대쪽**이다.
        #   상승일엔 약세 업종, 하락일엔 강세 테마가 들어간다. 2026-12-01 까지 제목이
        #   '강세 테마·특징주' 로 박혀 있어, 상승일엔 약세 업종 밑에 그 제목이 붙었다.
        cards.append(card('약세 업종' if UP else '강세 테마·특징주', 'theme', t,
                          big=_pct(_b[1]) if _b[1] is not None else '', big_label=_b[0] or '',
                          short=(f"반대쪽도 있다. {_b[0]} {_pct(_b[1])}." if _b[0] else '반대쪽도 있다.'),
                          guess=('지수가 크게 움직인 날에도 반대 방향 종목이 남는다는 것은 자금이 시장 전체가 아니라 '
                                 '좁은 범위에서 이동했다는 신호에 가깝다.')))

    # ⑤ 수급
    ft, cr = fa['flow_today'], fa['credit']
    if ft or cr.get('v'):
        who = sorted(ft.items(), key=lambda kv: -abs(kv[1][0])) if ft else []
        signs = {v[0] >= 0 for _, v in who} if who else set()
        t = ('수급은 방향이 갈렸다. ' if len(signs) > 1 else '수급은 방향이 일치했다. ') if who else '수급은 다음과 같다. '
        if who:
            t += '코스피에서 ' + ', '.join(f"{k} {v[1]}" for k, v in who) + '이다. '
            numbers.append('코스피 수급 ' + ' · '.join(f"{k} {v[1]}" for k, v in who))
        if fa['foreign'].get('d20') is not None:
            t += f"외국인 20일 누적은 {fa['foreign']['d20'] / 1e4:+,.1f}조원({fa['foreign'].get('date')}까지)이다. "
        if cr.get('v'):
            t += f"신용융자 잔고는 {cr['v'] / 1e4:,.1f}조원으로 고점 대비 {cr.get('from_peak', 0):+.1f}%다."
            numbers.append(f"신용융자 잔고 {cr['v'] / 1e4:,.1f}조 · 고점 대비 {cr.get('from_peak', 0):+.1f}%")
        big_who = who[0] if who else None
        cards.append(card('수급', 'flow', t,
                          big=(big_who[1][1] if big_who else (f"{cr['v'] / 1e4:,.1f}조" if cr.get('v') else '')),
                          big_label=(f"코스피 {big_who[0]} 순매수" if big_who else '신용융자 잔고'),
                          short=(f"코스피에서 {big_who[0]}이 {big_who[1][1]} 움직였다." if big_who
                                 else '수급은 한 방향이었다.'),
                          guess='빌려서 산 물량의 정리가 진행 중인 구간이다.' if (cr.get('from_peak') or 0) < -10 else ''))

    # ⑥ 내 규칙 — 이 연재의 전부
    fixed = ', '.join(f"{r['lab']} {'위' if r['rule_ok'] else '아래'}" for r in rs['rows'])
    live = ', '.join(f"{r['lab']} {r['live_gap']:+.1f}%" for r in rs['rows'] if r.get('live_gap') is not None)
    #  2026-12-16 #4 — `{basis} 확정` 이 12-14(월) 에도 '확정' 이라고 적혔다.
    #  규칙이 금요일 종가로 판정하는 것과, 계획표가 **실제로 어느 날 종가로 만들어졌는지**는
    #  다른 사실이다. 요일을 읽어 적는다(SC.SRC.basis_label).
    t = (f"규칙 기준 현재 상태는 {rs['head']}{_josa(rs['head'], '이다', '다')}. "
         f"판정은 지난 금요일 주봉 {rs['lbl']} 종가로 하며, 확정 기준으로 {fixed}다"
         f"({SRC.basis_label(rs['basis'])}). ")
    if live:
        same = all(bool(r.get('live_on')) == bool(r['rule_ok']) for r in rs['rows'] if r.get('live_on') is not None)
        t += (f"오늘 종가 기준으로는 {rs['lbl']} 대비 {live}로, 확정 판정과 "
              f"{'같은 자리다' if same else '다른 자리다'}. ")
    if rs['buys']:
        t += f"이번 주 계획표의 매수 후보는 {rs['buys']}종이다."
    tp = SC.tomorrow_point(fa)
    if tp:
        t += f" {tp.replace('내일 볼 것 — ', '내일 볼 것은 ')}이다."
    cards.append(card('내 규칙과 내일', 'rule', t.strip(),
                      big=rs['head'], big_label=f"주봉 {rs['lbl']} · {SRC.basis_label(rs['basis'])}",
                      big_tone='flat',      # 등락이 아니다 — 색을 칠하면 뜻이 뒤집힌다
                      short=f"규칙 상태는 {rs['head']}{_josa(rs['head'], '이다', '다')}. 판정은 금요일 종가로 한다."))
    numbers += rs['gate_lines'][:1]
    hooks.append(f"코스피가 {_pct(ks.get('d1'))} 움직였다. 그런데 내 규칙의 상태는 {rs['head']} 그대로다.")

    # ── 서사 순서를 쇼츠와 맞춘다 (2026-12-01 차니: 지수 → 수급 → 돈이 간 종목 → 규칙)
    #   옛 순서는 글로벌 → 시장 폭 → 업종 → 약세 → 수급 → 규칙 이었다. 수급이 업종 뒤에 오면
    #   "누가 샀길래 그 업종이 올랐나" 라는 인과가 끊긴다. 텍스트와 영상이 같은 이야기를 해야 한다.
    cards = _in_story_order(cards)
    sc = SC.build(fa)
    return dict(
        slug=f'sihwang_{d}', kind='kr', date=d, regime=reg,
        hook=hooks[0] if hooks else '',
        hook_candidates=hooks,
        cards=cards,
        core=[c['text'] for c in cards],
        numbers=numbers,
        shorts=sc.dump(), shorts_lint=SC.lint(sc),
        takeaway='규칙이 옳았다는 뜻이 아니다. 판단 기준을 미리 고정해 두면 당일에 새로 내릴 결정이 남지 않는다는 뜻이다.',
        caveat=('이 조건은 상승 전환 초기에도 똑같이 매수를 막는다. 급락 후 V자 반등 국면에서는 회복 구간을 놓친다. '
                '백테스트 기준 2019년 7월부터 2021년 7월까지 이 규칙의 연 수익률은 3.7%, 같은 기간 코스피는 24.8%였다. '
                '낙폭을 줄이는 장치와 반등을 포기하는 장치가 같다는 점은 이 규칙의 설계상 비용이다.'),
        cta='오늘 수치의 원본 화면',
        cta_url=DASH,
        images=[],
        tags=['코스피', '코스닥', '시황', '주식', 'stock_studian'],
    )


# ── 미국 장 마감판 ────────────────────────────────────────────────────────────
def build_daily(fa: dict | None = None):
    fa = fa or SRC.facts('daily')
    d, reg = fa['date'], fa['regime']
    ov = fa['overseas']
    sp, ndq, dow = ov.get('sp') or {}, ov.get('ndq') or {}, ov.get('dow') or {}
    sox, vix, fx = ov.get('sox') or {}, ov.get('vix') or {}, ov.get('fx') or {}
    ks = (fa.get('kr_start') or {}).get('ks') or {}
    kq = (fa.get('kr_start') or {}).get('kq') or {}
    rs = rule_state(fa)
    cards, numbers = [], []

    t = (f"간밤 미국 증시는 S&P500 {_pct(sp.get('d1'))}, 나스닥 {_pct(ndq.get('d1'))}, "
         f"다우 {_pct(dow.get('d1'))}로 마감했다. "
         + (f"필라델피아 반도체는 {_pct(sox.get('d1'))}로 "
            f"{'상승폭' if (sox.get('d1') or 0) >= 0 else '낙폭'}이 가장 깊다." if sox.get('d1') is not None else ''))
    cards.append(card('글로벌 마켓', 'global', t, big=_pct(sp.get('d1')), big_label='S&P500',
                      short=f"간밤 미국은 S&P500 {_pct(sp.get('d1'))}, 나스닥 {_pct(ndq.get('d1'))}로 마감했다."))
    numbers += [f"S&P500 {sp.get('close'):,.0f} · {_pct(sp.get('d1'))} · 52주 고점 대비 {_pct(sp.get('from_52w_high'))}",
                f"나스닥 {ndq.get('close'):,.0f} · {_pct(ndq.get('d1'))}"]
    if sox.get('close') is not None:
        numbers.append(f"필라델피아 반도체 {sox.get('close'):,.0f} · {_pct(sox.get('d1'))} · 5일 {_pct(sox.get('d5'))}")

    t = (f"위험 지표를 같이 본다. 변동성지수 VIX {vix.get('close')}, 하루 {_pct(vix.get('d1'))}. "
         + (f"원/달러는 {fx.get('close'):,.2f}원이다." if fx.get('close') is not None else ''))
    cards.append(card('위험 지표', 'global_risk', t, big=str(vix.get('close') or ''), big_label='VIX',
                      big_tone='flat', short=f"VIX는 {vix.get('close')}, 하루 {_pct(vix.get('d1'))}다."))
    numbers.append(f"VIX {vix.get('close')} · {_pct(vix.get('d1'))} · 5일 {_pct(vix.get('d5'))}")

    # ── 시장 폭 · 돈이 간 곳 — 한국판과 **같은 서사**를 미국에도 (2026-12-01 차니 ⑤).
    #   2026-12-01 까지 미국 텍스트는 글로벌·위험지표·규칙 셋뿐이라 한국의 절반이었다.
    #   재료(`facts.us.sectors`·`internals_us`)는 이미 있는데 안 쓰고 있었다.
    b = fa.get('breadth') or {}
    hl = fa.get('hilo') or {}
    if b.get('rate') is not None:
        t = (f"지수보다 넓은 것은 폭이다. 시총 상위 {b.get('universe'):,}종목 가운데 "
             f"상승 {b.get('up'):,}종, 하락 {b.get('down'):,}종으로 상승 비율은 {b['rate']:.0f}%다."
             + (f" 주간 52주 신고가는 {hl.get('nh')}종, 신저가는 {hl.get('nl')}종이다."
                if hl.get('nh') is not None else ''))
        cards.append(card('오른 종목 비율', 'breadth', t, big=f"{b['rate']:.0f}%",
                          big_label=f"{b.get('universe'):,}종목 중 {b.get('up'):,}종 상승",
                          big_tone='up' if b['rate'] >= 50 else 'down',
                          short=f"상승 비율은 {b['rate']:.0f}%다."))
        numbers.append(f"상승 비율 {b['rate']:.0f}% · {b.get('up'):,}/{b.get('universe'):,}종")
    us_sec = sorted(fa.get('us_sectors') or [], key=lambda x: -x[1])[:3]
    mg = [x for x in (fa.get('us_megacaps') or []) if x.get('d1') is not None]
    if us_sec:
        top = max(mg, key=lambda x: x['d1']) if mg else None
        t = (f"돈이 간 곳은 업종으로 드러난다. "
             + ', '.join(f"{n} {_pct(v)}" for n, v in us_sec) + '의 상승폭이 가장 크다.'
             + (f" 대형주 가운데는 {top['name']} {_pct(top['d1'])}가 가장 셌다." if top else ''))
        cards.append(card('돈이 간 곳', 'heatmap', t, big=_pct(us_sec[0][1]), big_label=us_sec[0][0],
                          short=f"돈은 {us_sec[0][0]}으로 갔다. {_pct(us_sec[0][1])}."))
        numbers.append('강세 업종 ' + ' · '.join(f"{n} {_pct(v)}" for n, v in us_sec))

    if ks.get('close') is not None:
        t = (f"오늘 한국 장의 출발선이다. 직전 거래일 코스피 {ks.get('close'):,.0f}({_pct(ks.get('d1'))}), "
             f"코스닥 {kq.get('close'):,.0f}({_pct(kq.get('d1'))}). "
             f"52주 고점 대비로는 각각 {_pct(ks.get('from_52w_high'))}, {_pct(kq.get('from_52w_high'))} 자리다.")
        cards.append(card('한국 출발선', 'breadth', t, big=_pct(ks.get('d1')), big_label='코스피 직전 거래일',
                          short=f"코스피는 직전 거래일 {_pct(ks.get('d1'))}로 마감했다."))

    fixed = ', '.join(f"{r['lab']} {'위' if r['rule_ok'] else '아래'}" for r in rs['rows'])
    t = (f"규칙 기준 오늘 매수 가능 여부는 {rs['head']}{_josa(rs['head'], '이다', '다')}. "
         f"판정은 지난 금요일 주봉 {rs['lbl']} 종가로 하며, 확정 기준으로 {fixed}다({SRC.basis_label(rs['basis'])}). "
         + ' '.join(x.rstrip('.') + '.' for x in rs['gate_lines'][:2]))
    tp = SC.tomorrow_point(fa)
    if tp:
        t += f" {tp.replace('내일 볼 것 — ', '내일 볼 것은 ')}이다."
    cards.append(card('내 규칙과 내일', 'rule', t.strip(), big=rs['head'],
                      big_label=f"주봉 {rs['lbl']} · {rs['basis']} 확정", big_tone='flat',
                      short=f"규칙 상태는 {rs['head']}{_josa(rs['head'], '이다', '다')}."))
    numbers += rs['gate_lines'][:2]

    hooks = [f"간밤 필라델피아 반도체 {_pct(sox.get('d1'))}, VIX {_pct(vix.get('d1'))}. 오늘 한국 장이 받는다.",
             f"나스닥 {_pct(ndq.get('d1'))}. 코스피는 52주 고점에서 {_pct(ks.get('from_52w_high'))} 자리에 있다."]
    cards = _in_story_order(cards)      # 한국판과 같은 이야기 순서
    sc = SC.build(fa)
    return dict(
        slug=f'sihwang_us_{d}', kind='daily', date=d, regime=reg,
        hook=hooks[0], hook_candidates=hooks, cards=cards,
        core=[c['text'] for c in cards], numbers=numbers,
        shorts=sc.dump(), shorts_lint=SC.lint(sc),
        takeaway='밤사이 숫자는 오늘 한국 장의 출발선이다. 방향을 맞히는 용도가 아니라 규칙이 열리는지 닫히는지를 보는 용도다.',
        caveat='간밤 미국 등락이 한국 장의 당일 방향을 결정하지는 않는다. 상관은 구간마다 크게 달라진다.',
        cta='오늘 수치의 원본 화면', cta_url=DASH, images=[],
        tags=['나스닥', 'S&P500', '증시', '시황', 'stock_studian'])


def main(argv):
    kind = (argv[0] if argv and not argv[0].startswith('-') else 'kr').lower()
    doc = build_kr() if kind == 'kr' else build_daily()
    if '--print' in argv:
        print(json.dumps(doc, ensure_ascii=False, indent=1))
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{doc['slug']}.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
    if '--path-only' in argv:          # 배치 파일이 받아 쓰는 모드 — 경로 한 줄만
        print(p)
        return 0
    print(f"{p}  · 카드 {len(doc['cards'])}장 · 훅 후보 {len(doc['hook_candidates'])}개 "
          f"· 쇼츠 {len(doc['shorts']['cuts'])}컷 {doc['shorts']['sec']:.0f}초 ({doc['regime']})")
    for i, h in enumerate(doc['hook_candidates'], 1):
        print(f'  [{i}] {h}')
    for x in doc['shorts_lint']:
        print('  ⚠️ 쇼츠 대본:', x)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
