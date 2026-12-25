# -*- coding: utf-8 -*-
"""2026-12-18 쇼츠 6개 항목 얼라인 — 삭제·배지 이동·5페이지 재구성 회귀 방지."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from social import card9 as C9          # noqa: E402
from social import script as SC         # noqa: E402


def _cut(viz, **kw):
    return dict(key=kw.pop('key', 'x'), title='제목', say='설명입니다.', big='',
                big_label='', big_tone='flat', note='', viz=viz, **kw)


def test_page2_no_50_line_label_and_no_grey_note():
    rows = [dict(date=f'2026-11-{d:02d}', up=600, down=600, flat=50) for d in range(1, 21)]
    hilo = [(f'2026-11-{d:02d}', 30, 20) for d in range(1, 21, 7)]
    flow = [dict(date=f'2026-11-{d:02d}', 외국인=100, 기관=-50) for d in range(1, 21)]
    viz = dict(type='multi', items=[dict(type='b30', rows=rows, domain=('2026-11-01', '2026-11-20')),
                                    dict(type='hilo', rows=hilo, domain=('2026-11-01', '2026-11-20')),
                                    dict(type='flowchart', rows=flow, domain=('2026-11-01', '2026-11-20'))])
    h = C9.html(_cut(viz, key='breadth'), 2, 5, '2026-12-18')
    assert '50% 선' not in h
    assert 'stroke-dasharray' in h                      # 점선 자체는 유지
    assert '11-20 기준' in h                            # 기준일은 차트 제목으로
    assert '@stock_studian' not in h                    # 공통 배지 삭제


def test_page3_page4_no_arrows():
    viz3 = dict(type='secmovers', kind='kr', up=[('보험', 7.0)], dn=[('영화', -4.2)],
                leads=[], leads_dn=[],
                gainers=[dict(name='자화전자', ret=29.8)], losers=[dict(name='퓨쳐켐', ret=-15.6)])
    h3 = C9.html(_cut(viz3, key='hilo'), 3, 5, '2026-12-18')
    assert '상승 상위' in h3 and '하락 상위' in h3
    assert '↗' not in h3 and '↘' not in h3
    viz4 = dict(type='newhigh', kind='kr', universe=1295,
                new_high=[dict(name='안랩', ret=25.7)], positions=[])
    h4 = C9.html(_cut(viz4, key='leaders'), 4, 5, '2026-12-18')
    assert '52주 신고가 1종' in h4 and '↗' not in h4


def test_page5_record_morebox_and_handle_once():
    viz = dict(type='gauge', lbl='5주선', basis='2026-12-15',
               rows=[dict(lab='코스피', gap=2.1, ok=False, last=5064),
                     dict(lab='코스닥', gap=5.7, ok=True, last=708)],
               stat=dict(avg_ret=7.4, asof='2026-12-08', since='2026-11-03', n=10,
                         win_n=5, worst_peak=-14.6, series=None, cash_pct=None))
    h = C9.html(_cut(viz, key='rule'), 5, 5, '2026-12-18')
    assert '자동매매 기록' in h and '2026-12-08 기준' in h
    assert 'STOCK STUDIAN에서 더 보기' in h
    for f in ('히트맵 · 시장 체력', '종목 발굴 · 분석', '내 포트폴리오', 'BUZA ALARM BOT'):
        assert f in h
    assert h.count('@stock_studian') == 1
    assert '현금 비중' not in h and '벤치마크 대비' not in h   # 없는 데이터는 칸도 없다


def test_cta_say_matches_page5():
    assert '프로필 링크' in SC.CTA and '무료' in SC.CTA


def test_page5_headline_is_the_account_return_not_the_open_positions_average():
    """2026-12-25 — 지금 든 종목 평균(+1.5%)이 '자동매매 기록' 큰 숫자로 나갔다. 계좌 성적은 -1.8%였다."""
    st = dict(avg_ret=1.49, asof='2026-12-24', since='2026-11-03', n=9, win_n=4,
              ytd=dict(pct=-1.77, basis='since', base_date='2026-12-07', asof='2026-12-24', points=4))
    h = C9._statcard(st)
    assert "statbig dn'>-1.8%" in h and '기록 시작 이후 계좌 수익률' in h and '2026-12-07 → 2026-12-24' in h
    assert '지금 든 종목 평균 +1.5%' in h and '2026-11-03' not in h
    assert '판 종목 제외' in C9._statcard(dict(st, ytd=None))
