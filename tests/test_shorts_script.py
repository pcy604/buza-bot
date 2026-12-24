# -*- coding: utf-8 -*-
"""쇼츠 대본 린트 — 2026-11-30 개편(social/script.py).

여기서 막고 싶은 사고
  ① **하락장 문구가 상승장에 나가는 것.** 옛 `sihwang.build_kr()` 에는 "간밤 미국 증시가 먼저
     무너졌다" 가 박혀 있었다. 11-30(코스피 +4.9%)에 돌렸으면 거짓 문장이 그대로 나갔다.
  ② **글 문장을 기계 치환해 읽는 것.** `~했다 → ~했습니다` 는 낭독 티가 난다. 대본은 처음부터 구어체다.
  ③ **매수·매도 권유.** 사실 기술은 공개하고 권유는 쓰지 않는다(CLAUDE.md 2026-11-22 차니 결정).
  ④ 한 문장에 숫자 여러 개 — 귀로 못 따라간다.
"""
import os
import sys

import re

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from social import script as SC          # noqa: E402
from social import sources as SRC        # noqa: E402
from social import speech as SP          # noqa: E402


def facts(d1=4.87, rate=81.0, gate='partial', kq=3.66, sox=4.69, live=(1.91, 7.03), intraday=None):
    """시장 상태 하나를 만든다 — 파일·네트워크 없이."""
    reg, mag = SRC.regime_of(d1)
    ok = {'open': (True, True), 'closed': (False, False), 'partial': (False, True)}[gate]
    rows = [dict(lab='코스피', last=4915.7, ma=5173.3, date='2026-11-27', rule_ok=ok[0],
                 live_on=live[0] > 0, live_gap=live[0]),
            dict(lab='코스닥', last=709.0, ma=684.6, date='2026-11-27', rule_ok=ok[1],
                 live_on=live[1] > 0, live_gap=live[1])]
    n_ok = sum(r['rule_ok'] for r in rows)
    return dict(
        kind='kr', date='2026-11-30', regime=reg, mag=mag,
        lead=dict(name='코스피', close=5155.03, d1=d1, from_52w_high=-43.4,
                  spark=[5000 + i * 2 for i in range(60)]),
        second=dict(name='코스닥', close=734.97, d1=kq),
        intraday=intraday,
        breadth=dict(up=int(1258 * rate / 100), down=1258 - int(1258 * rate / 100), flat=0,
                     universe=1258, rate=rate, new_high=13, new_low=4,
                     turnover='21.0조', basis='시총 1,000억+'),
        sectors_up=[('전선', 10.0), ('전자부품', 9.0), ('전력기기', 8.3)],
        sectors_dn=[('의료용품', -2.4), ('여행사', -1.8), ('유원지', -1.8)],
        themes_up=[('양자암호/양자컴퓨팅', 13.4)],
        megacaps=[dict(name='삼성전자', ret=4.9), dict(name='SK하이닉스', ret=8.2)],
        leaders=[dict(name='SK하이닉스', ret=8.2, tag='4.5조')],
        overseas=dict(sox=dict(name='필라델피아 반도체', close=9186.7, d1=sox),
                      ndq=dict(name='나스닥', close=24129.5, d1=2.31),
                      sp=dict(name='S&P500', close=7297.5, d1=1.6),
                      vix=dict(name='VIX', close=23.81, d1=-11.16),
                      fx=dict(name='원/달러', close=1333.21, d1=-0.73),
                      dow=dict(name='다우', close=50774.9, d1=1.18), date='2026-11-27'),
        flow_today={'외국인': (29000.0, '+2.9조')},
        foreign=dict(d20=-147270.0, date='2026-11-27'),
        credit=dict(v=249995.0, from_peak=-26.1, date='2026-11-25'),
        kr_start=dict(ks={}, kq={}),
        # facts.us.* — 미국판 컷 ②③④ 의 재료(2026-11-30 연결)
        us_sectors=[('기술', 2.8), ('경기소비재', 2.11), ('소재', 1.84),
                    ('유틸리티', 0.28), ('헬스케어', -0.4)],
        us_megacaps=[dict(name='엔비디아', sym='NVDA', d1=0.8), dict(name='테슬라', sym='TSLA', d1=5.2),
                     dict(name='애플', sym='AAPL', d1=0.83), dict(name='메타', sym='META', d1=-3.1)],
        us_assets=[('달러인덱스', 0.36), ('금', 3.75), ('WTI 유가', -0.72), ('구리', 5.03)],
        hy=dict(close=3.77, d1=0.0),
        hilo=dict(nh=84, nl=203, prev_nh=76, prev_nl=332),
        breadth_ctx=dict(today=84, avg=45, n=30),
        flow_today_kq={},
        # ── 사이트 시각 자료(2026-11-30 3차) — 컷 ①②③④ 가 이걸로 그린다
        heatmap=[dict(name=f'종목{i}', sec='반도체' if i % 3 else '금융',
                      mc=1000.0 / (i + 1), ret=round((7 - i) * 0.9, 1)) for i in range(40)],
        breadth_hist=[dict(date=f'2026-11-{d:02d}', up=400 + d * 20, down=800 - d * 20, flat=30)
                      for d in range(1, 31)],
        hilo_weekly=[(f'2026-W{w:02d}', 20 - w, 100 + w * 25) for w in range(1, 11)],
        featured=[dict(name='SK하이닉스', ret=8.2, tag='거래대금 1위'),
                  dict(name='삼성전기', ret=11.2, tag='거래대금 3위'),
                  dict(name='SK스퀘어', ret=11.9, tag='거래대금 5위')],
        themes_full=[dict(name='양자암호/양자컴퓨팅', ret=13.4, n=14, lead=['엑스게이트']),
                     dict(name='보안주', ret=12.2, n=18, lead=['아이씨티케이'])],
        gate=dict(rows=rows, head={2: '매수 가능', 0: '매수 중지'}.get(n_ok, '부분 허용'),
                  tone='g', state={2: 'open', 0: 'closed'}.get(n_ok, 'partial'),
                  n_ok=n_ok, n=2, made='2026-11-28', basis='2026-11-27',
                  live_on=[r['lab'] for r in rows if r['live_on']], flipped=False, lbl='5주선'),
        plan=dict(sleeves=dict(KR=dict(buys=[{}] * 6))),
        news=[dict(cause='증안펀드 기대', source='연합인포맥스')],
        rule_checks=[], ledger=None, summary='',
        new_high_names=[dict(name='엑스게이트', ret=12.0)],
        gainers=[dict(name='엑스게이트', ret=12.0 if d1>=0 else 3.0)], losers=[dict(name='하락종목', ret=-9.0 if d1>=0 else -18.0)],
        flow_hist=[dict(date=f'2026-11-{d:02d}', 외국인=d*100, 기관=-d*50, 개인=-d*50) for d in range(1,21)],
        live=dict(asof='2026-11-30', avg_ret_pct=7.4, win_n=1,
                  sleeves=dict(KR=dict(n=1, since='2026-11-03',
                                       positions=[dict(name='엑스게이트', ret_pct=12.0, from_peak_pct=-1.0, opened='2026-11-09')]))),
    )


CASES = {
    '급등·부분허용': facts(4.87, 81.0, 'partial', intraday=dict(pct=2.0, dir='down')),
    '상승·매수가능': facts(1.4, 62.0, 'open'),
    '보합·매수가능': facts(0.2, 51.0, 'open', kq=-0.1, sox=0.3),
    '하락·매수중지': facts(-1.8, 31.0, 'closed', kq=-2.2, sox=-2.4, live=(-3.1, -1.2)),
    '급락·매수중지': facts(-4.4, 8.0, 'closed', kq=-5.1, sox=-6.0, live=(-7.5, -6.2),
                      intraday=dict(pct=1.2, dir='up')),
}


@pytest.mark.parametrize('name', list(CASES))
def test_lint_passes_every_regime(name):
    """상승·보합·하락 어느 장이든 대본이 린트를 통과한다."""
    s = SC.build(CASES[name])
    assert SC.lint(s) == [], f'{name}: ' + ' | '.join(SC.lint(s))


@pytest.mark.parametrize('name', list(CASES))
def test_shape(name):
    """4~5컷 · 마지막은 '내 규칙 + 유입' · 35~45초 · 컷마다 큰 숫자 하나."""
    s = SC.build(CASES[name])
    assert 4 <= len(s.cuts) <= 5
    assert s.cuts[-1].key == 'rule', '마지막은 결론 컷이어야 한다'
    assert SC.TOTAL_LO <= s.sec <= SC.TOTAL_HI, f'{name} {s.sec:.1f}초'
    for c in s.cuts:
        # 컷마다 한도가 다르다 — 그 컷이 반드시 실어야 하는 것이 다르기 때문이다(SC.CUT_MAX).
        #   rule=판정+CTA · hook=지수 둘+재료 · hilo=수급+업종 · leaders=업종+종목 이름
        hi = SC.CUT_MAX.get(c.key, SC.MAX_CH)
        assert SC.MIN_CH <= len(c.say) <= hi, f'{name} {c.key} {len(c.say)}자: {c.say}'
        assert c.big or (c.viz or {}).get('type') in ('flowsec', 'movers', 'secmovers', 'newhigh'), f'{name} {c.key} 큰 숫자 없음'


@pytest.mark.parametrize('name', list(CASES))
def test_uses_the_site_materials_in_site_order(name):
    """사이트 종합 탭과 같은 순서 — 보고 온 사람이 사이트에서 같은 걸 본다(유입 설계)."""
    keys = [c.key for c in SC.build(CASES[name]).cuts]
    assert keys == ['hook', 'breadth', 'hilo', 'leaders', 'rule'], keys


@pytest.mark.parametrize('name', list(CASES))
def test_last_cut_sends_people_to_the_site(name):
    """2026-11-30 차니: '지금 쇼츠는 단순 뉴스 요약이라 대시보드로 유입이 안 된다.'

    마지막 말이 **사이트에 무엇이 더 있는지**여야 한다. 길이에 밀려 빠지면 린트가 막는다.
    """
    last = SC.build(CASES[name]).cuts[-1]
    # 2026-12-02 템포 압축으로 문구가 짧아졌다 — 검사하는 건 **유입 경로와 공짜라는 사실**이다.
    assert re.search(r'대시보드|프로필 링크', last.say) and '무료' in last.say, last.say
    assert not SC.BAN.search(last.say), '유입 문구가 권유로 넘어갔다'


def test_lint_catches_missing_cta():
    s = SC.build(CASES['급등·부분허용'])
    s.cuts[-1].say = '코스닥만 신규 매수가 열려 있습니다. 코스피는 금요일에 아래였습니다.'
    assert any('유입' in x for x in SC.lint(s))


@pytest.mark.parametrize('name', list(CASES))
def test_hook_opens_with_a_fact_not_a_question(name):
    """0초부터 **사실** — 인사·인트로 없음, 질문형·구어체 없음(2026-12-02 차니).

    "내 계좌는 왜 파랄까요?" 에 이어 "지금 사도 될까요?" 도 빼라는 지시를 받았다.
    대시보드 공개 문구 규칙(규칙 명세 문체 · 질문형 금지)과 같은 기준으로 간다.
    """
    cuts = SC.build(CASES[name]).cuts
    say = cuts[0].say
    assert cuts[0].key == 'hook' and '?' not in say, say
    assert not any(w in say for w in ('될까요', '할까요', '파랄까요', '하나요', '겠죠')), say
    assert '%' in say, f'첫 문장이 오늘 숫자를 말하지 않는다: {say}'
    assert cuts[0].viz['type'] == 'heat', '훅 화면이 히트맵이 아니다'


@pytest.mark.parametrize('name', list(CASES))
def test_every_cut_carries_a_site_visual(name):
    """컷마다 사이트 시각 자료가 하나씩 — 숫자만 띄우면 쇼츠가 아니다."""
    want = {'hook': 'heat', 'breadth': 'multi', 'hilo': 'secmovers', 'leaders': 'newhigh', 'rule': 'gauge'}
    for c in SC.build(CASES[name]).cuts:
        assert c.viz.get('type') == want[c.key], f'{c.key}: {c.viz.get("type")}'


def test_leaders_cut_speaks_only_one_or_two_names():
    """종목을 줄줄이 읽으면 지루하다 — 음성은 1~2개, 나머지는 화면에만(2026-11-30 차니)."""
    c = next(x for x in SC.build(CASES['급등·부분허용']).cuts if x.key == 'leaders')
    spoken_names = [n for n in ('SK하이닉스', '삼성전기', 'SK스퀘어') if n in c.say]
    assert spoken_names == [], f'특징주를 읽고 있다: {c.say}'
    assert len(c.viz.get('new_high') or []) + len(c.viz.get('positions') or []) >= 1, '화면에는 신고가·우리 종목이 있어야 한다'
    # '.' 을 세면 소수점('13.4%')까지 문장으로 센다(2026-12-01). 문장 끝만 센다.
    n = len([x for x in re.split(r'(?<=[.?!])\s+', c.say) if x.strip()])
    assert n <= 2, f'문장이 3개 이상이다({n}): {c.say}'


def test_weekly_highs_are_stated_in_the_breadth_cut():
    """오늘 급등했어도 신저가가 더 많으면 그 말을 해야 한다 — 한 방향만 보여 주면 과장이다.

    2026-12-02: 그 말은 컷②('시장 폭')로 옮겼다 — 그 컷의 화면이 상승 비율 + 주간 신고/신저다.
    """
    c = next(x for x in SC.build(CASES['급등·부분허용']).cuts if x.key == 'breadth')
    assert '신저가' in c.say and re.search(r'\d+종', c.say), c.say


def test_regime_wording_actually_differs():
    """상승장과 하락장이 **다른 문장**이어야 한다 — 하드코딩이면 같은 말이 나온다."""
    up = SC.build(CASES['급등·부분허용'])
    dn = SC.build(CASES['급락·매수중지'])
    assert up.cuts[0].say != dn.cuts[0].say
    assert '급등' in up.cuts[0].say and '급락' in dn.cuts[0].say
    assert up.cuts[1].say != dn.cuts[1].say                          # 시장 체력 서술이 다르다(4페이지는 신고가·필터만 말한다)
    # 상승장 대본에 하락 서술이 섞이면 안 된다
    joined = ' '.join(c.say for c in up.cuts)
    assert '무너졌' not in joined and '빠졌습니다' not in joined


def us_facts():
    """미국판 — `internals_us` 가 채워진 상태(2026-12-01 이후 리포트)."""
    fa = facts()
    fa.update(kind='daily', basis_label='최근 1주')
    fa['breadth'].update(basis='w1', basis_txt='최근 1주', turnover=None, new_high=109)
    fa['breadth_hist'] = [dict(date='2026-11-27', up=2440, down=157, flat=25)]   # 로그 시작 직후
    fa['hilo_weekly'] = [(f'2026-W{w:02d}', 100 + w, 200 - w) for w in range(1, 11)]
    fa['heatmap'] = [dict(name=f'T{i}', sec='기술' if i % 2 else '금융',
                          mc=500.0 / (i + 1), ret=round((6 - i) * 0.8, 1)) for i in range(60)]
    fa['sectors_up'] = [('소재', 8.1), ('기술', 7.7), ('경기소비재', 6.8)]
    fa['sectors_dn'] = [('에너지', 1.6), ('유틸리티', 2.3)]
    fa['themes_full'] = []                 # 미국엔 네이버 테마가 없다
    fa['featured'] = [dict(name='AXON', ret=24.9, tag='주간 상승률 1위'),
                      dict(name='SYM', ret=24.4, tag='주간 상승률 2위')]
    return fa


def test_us_and_kr_have_identical_cut_structure():
    """한·미 쇼츠가 **같은 컷·같은 그림**으로 나가는가 (2026-12-01 차니: 100% 똑같이).

    2026-10~11 내내 미국판 1~2컷이 다른 그림이었다 — `internals_us` 가 비어 있었기 때문이다.
    """
    kr = SC.build(CASES['급등·부분허용'])
    us = SC.build(us_facts())
    assert [c.key for c in kr.cuts] == [c.key for c in us.cuts] == \
        ['hook', 'breadth', 'hilo', 'leaders', 'rule'], ([c.key for c in us.cuts])
    assert [c.title for c in kr.cuts][:3] == [c.title for c in us.cuts][:3]
    # ④⑤ 는 제목이 다르다(2026-12-24) — 한국 실전 종목·매수 판정을 미국판에 싣지 않는다
    assert [c.title for c in us.cuts][3:] == ['신고가와 대형주', '시장 위치와 내일']
    assert [c.viz['type'] for c in kr.cuts] == ['heat', 'multi', 'secmovers', 'newhigh', 'gauge']
    # 컷2 만 다르다 — 미국은 30일 로그가 아직 짧아 분포 막대로 떨어진다(의도된 단계적 저하)
    assert [c.viz['type'] for c in us.cuts] == ['heat', 'stack', 'secmovers', 'newhigh', 'gauge']
    assert SC.lint(us) == [], ' | '.join(SC.lint(us))


def test_us_breadth_cut_does_not_claim_thirty_days_it_lacks():
    """막대가 1개인데 '최근 30거래일' 이라 적으면 거짓이다."""
    c = next(x for x in SC.build(us_facts()).cuts if x.key == 'breadth')
    assert '30거래일' not in c.say and '30거래일' not in c.note, (c.say, c.note)
    #   12-18 회색 보조 줄을 없앴다 — 그 대신 막대 1개로 '추이' 그림을 그리지 않는지를 본다(오늘 분포만).
    assert c.viz['type'] == 'stack', c.viz['type']


def test_us_labels_its_weekly_basis():
    """산출물 판 미국 수익률은 **주간**이다 — 화면에 그렇게 적혀야 한국(일간)과 안 섞인다."""
    cuts = SC.build(us_facts()).cuts
    assert '최근 1주' in cuts[0].note, cuts[0].note
    assert '최근 1주' in cuts[1].big_label, cuts[1].big_label


def test_us_breadth_cut_fills_when_log_is_long_enough():
    """로그가 30일 쌓이면 한국과 **완전히** 같아진다(막대 차트)."""
    fa = us_facts()
    fa['breadth_hist'] = [dict(date=f'2026-11-{d:02d}', up=1500 + d * 10, down=1000 - d * 10, flat=20)
                          for d in range(1, 31)]
    cuts = SC.build(fa).cuts
    assert [c.viz['type'] for c in cuts] == ['heat', 'multi', 'secmovers', 'newhigh', 'gauge']
    # 하단 설명은 박스 숫자(오른 종목 비율)를 짚어 해석한다 (2026-12-17)
    assert '절반' in next(c for c in cuts if c.key == 'breadth').say


def test_us_version_is_five_cuts_not_three():
    """미국판이 3컷 14초로 쪼그라들어 있던 것(narrative.sector 가 빈 문자열) — facts.us 로 복구."""
    fa = facts()
    fa['kind'] = 'daily'
    fa['breadth'] = dict(rate=None, up=0, down=0, flat=0, universe=0,
                         new_high=None, new_low=None, turnover=None, basis=None)
    fa['sectors_up'] = fa['sectors_dn'] = fa['themes_up'] = []
    fa['flow_today'] = {}
    s = SC.build(fa)
    assert len(s.cuts) == 5, [c.key for c in s.cuts]
    assert SC.lint(s) == [], ' | '.join(SC.lint(s))
    lead = next(c for c in s.cuts if c.key == 'leaders')
    assert lead.viz['type'] == 'newhigh', '미국 섹터(facts.us.sectors)가 안 붙었다'


def test_flat_day_does_not_claim_a_direction():
    s = SC.build(CASES['보합·매수가능'])
    assert '보합' in s.cuts[0].say or '제자리' in s.cuts[0].say
    assert '급하게' not in ' '.join(c.say for c in s.cuts)


def test_rule_cut_states_both_confirmed_and_today():
    """확정 판정(금요일)과 오늘 종가가 갈린 날 — 음성은 '상태 + 유입', **화면이 그 차이를 숫자로** 보여 준다.

    2026-11-30 이 그 날이다(확정은 5주선 아래, 오늘 종가는 +1.9% 위).
    """
    rule = next(c for c in SC.build(CASES['급등·부분허용']).cuts if c.key == 'rule')
    assert rule.big == '일부만 허용' and rule.big_tone == 'flat'   # 등락이 아니므로 색을 칠하지 않는다
    assert '1.9' in rule.note, f'확정과 오늘이 갈린 사실이 화면에서도 빠졌다: {rule.note}'
    gaps = [r['gap'] for r in rule.viz['rows']]
    assert 1.91 in gaps, gaps


def test_rule_cut_closed_and_open():
    assert next(c for c in SC.build(CASES['하락·매수중지']).cuts if c.key == 'rule').big == '매수 중지'
    assert next(c for c in SC.build(CASES['상승·매수가능']).cuts if c.key == 'rule').big == '매수 가능'


def test_no_recommendation_language():
    for name, fa in CASES.items():
        for c in SC.build(fa).cuts:
            assert not SC.BAN.search(c.say), f'{name} {c.key}: {c.say}'


def test_no_written_style_leaking_into_speech():
    """`~했다.` 가 남아 있으면 기계 치환을 하고 있다는 뜻이다."""
    for name, fa in CASES.items():
        for c in SC.build(fa).cuts:
            assert not SC.WRITTEN.search(c.say), f'{name} {c.key}: {c.say}'


def test_one_number_per_sentence():
    import re
    for name, fa in CASES.items():
        for c in SC.build(fa).cuts:
            for sen in [x for x in re.split(r'(?<=[.?!])\s+', c.say) if x.strip()]:
                k = len(SC._NUM.findall(SC._TERM.sub('△', sen)))
                assert k <= 1, f'{name} {c.key} 숫자 {k}개: {sen}'


# ── 린트가 실제로 잡는지(통과만 확인하면 린트가 비어 있어도 초록이다) ────────────────
def _broken(**kw):
    s = SC.build(CASES['급등·부분허용'])
    for k, v in kw.items():
        setattr(s.cuts[0], k, v)
    return SC.lint(s)


def test_lint_catches_recommendation():
    assert any('권유' in x for x in _broken(say='코스피가 올랐습니다. 지금 사세요, 무조건 오릅니다.'))


def test_lint_catches_written_style():
    assert any('글 문체' in x for x in _broken(say='코스피가 오늘 4.9% 올랐다. 코스닥도 3.7% 상승했다.'))


def test_lint_catches_two_numbers_in_one_sentence():
    assert any('1문장 1숫자' in x for x in
               _broken(say='코스피가 4.9% 오르고 코스닥이 3.7% 오른 하루였습니다. 폭도 넓었습니다.'))


def test_lint_catches_too_long_cut():
    assert any('벗어났다' in x for x in
               _broken(say='코스피가 오늘 4.9% 올랐습니다. ' + '아주 긴 문장을 덧붙여 봅니다. ' * 3))


def test_lint_catches_wrong_last_cut():
    s = SC.build(CASES['급등·부분허용'])
    s.cuts = s.cuts[:-1]                       # 결론 컷을 떼면
    assert any('내 규칙' in x for x in SC.lint(s))


def test_unknown_english_is_spelled_out_not_left_raw():
    """2026-12-04 — 사전에 없는 **대문자 약어·미국 티커**는 한글 철자로 읽는다.

    전엔 음성에서 통째로 뺐는데(그래서 미국판 컷④가 "업종 전체 6% 상승" 군말만 남았다),
    한국 뉴스가 미국 티커를 읽는 방식이 철자 읽기다. 다만 **회사 이름**(소문자 섞임·6글자
    이상)은 철자로 읽으면 더 나쁘므로 그대로 두고 린트가 잡는다.
    """
    assert SP.read('SOXL 흐름이 좋았습니다.').startswith('에스오엑스엘')
    assert SP.readable('NTSK') and SP.read('NTSK') == '엔티에스케이'
    assert not SP.readable('Advanced Micro Devices')
    assert any('LEX' in x for x in _broken(say='코스피가 4.9% 올랐습니다. Nvidia 흐름이 좋았습니다.'))


# ── 음성 변환 ────────────────────────────────────────────────────────────────
def test_read_does_not_do_polite_substitution():
    """숏츠용 read() 는 종결어미를 건드리지 않는다 — 대본이 이미 구어체다."""
    assert SP.read('코스피가 올랐다.') == '코스피가 올랐다.'
    assert SP.say('코스피가 올랐다.') == '코스피가 올랐습니다.'      # 글 낭독용은 그대로


def test_read_numbers_and_units():
    assert SP.read('4.9% 올랐습니다') == '사 점 구 퍼센트 올랐습니다'
    assert SP.read('외국인이 2.9조 샀습니다') == '외국인이 이 점 구 조 샀습니다'   # '구조' 로 붙으면 안 된다
    assert SP.read('5주선 위입니다').startswith('오 주선')             # '오주선' 으로 붙으면 안 된다
    assert '점 팔일' not in SP.read('VIX가 23.81입니다')               # 숏츠는 소수 1자리


def test_spoken_passes_speech_lint():
    for name, fa in CASES.items():
        for c in SC.build(fa).cuts:
            assert SP.lint(c.spoken) == [], f'{name} {c.key}: {SP.lint(c.spoken)}'


# ── 진짜 데이터(옆에 stock_screener 저장소가 있을 때만) ──────────────────────────
@pytest.mark.skipif(SRC.screener_dir() is None, reason='stock_screener 저장소가 없다')
@pytest.mark.parametrize('kind', ['kr', 'daily'])
def test_real_data(kind):
    s = SC.build(kind=kind)
    assert SC.lint(s) == [], ' | '.join(SC.lint(s))


def test_the_total_ceiling_matches_what_lint_actually_allows():
    """2026-12-15 — 두 울타리가 조용히 어긋나 있었다.

    `lint` 는 컷 수에 비례해 재고(SEC_HI×n + SEC_EXTRA), `TOTAL_HI` 는 손으로 적힌 수였다.
    5컷짜리 한국판이 린트를 통과하면서 TOTAL_HI 는 넘긴 날이 있었는데 아무도 몰랐다.
    둘은 같은 것을 재므로 같은 수여야 한다 — 한쪽만 고치면 다시 어긋난다.
    """
    assert SC.TOTAL_HI == SC.SEC_HI * 5 + SC.SEC_EXTRA['leaders']
    # 2026-12-18 — 미국판 12-17 대본 35.9초가 34초 상한에 막혀 발행이 안 됐다.
    #   원래 스펙(35~45초) 안이므로 5컷 상한은 최소 40초를 허용해야 한다.
    assert SC.TOTAL_HI >= 40.0


# ── 시장 폭 101% 가드 (2026-12-17) ───────────────────────────────────────────
def test_breadth_rate_over_100_is_recomputed_from_counts():
    """스냅샷 분모가 어긋나 up_pct=101.4 로 봉인된 실제 사고 재현."""
    snap_b = dict(up=1321, down=1186, flat=146, universe=1303,
                  up_pct=101.4, down_pct=91.0, flat_pct=11.2,
                  denom_txt='1,303종 전체(보합 포함)')
    br = SRC._breadth_rates(snap_b, up=727, dn=521, fl=47, uni=1295)
    assert br['rate'] == 56.1            # 727/1295 — 같은 컷 차트(56%)와 일치
    assert br['rate_fixed'] is True
    assert '1,295' in br['denom_txt']    # 틀린 분모 문구도 같이 버린다


def test_breadth_rate_consistent_snapshot_is_kept():
    snap_b = dict(up_pct=56.1, down_pct=40.2, flat_pct=3.6,
                  denom_txt='1,295종 전체(보합 포함)')
    br = SRC._breadth_rates(snap_b, up=727, dn=521, fl=47, uni=1295)
    assert br['rate'] == 56.1 and br['rate_fixed'] is False


def test_breadth_rate_without_counts_is_none_not_wrong():
    br = SRC._breadth_rates(dict(up_pct=101.4), up=0, dn=0, fl=0, uni=0)
    assert br['rate'] is None            # 컷②가 대형주 컷으로 떨어진다
