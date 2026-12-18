# -*- coding: utf-8 -*-
"""원인 한 줄 가드 — LLM은 구절만, 숫자는 정본만 (2026-12-18).

막고 싶은 사고: LLM이 원인 구절에 날짜·수치·종목명을 지어 넣어 쇼츠 훅이
정본(스냅샷)과 어긋나는 것. 가드가 걸리면 그날 원인 줄은 생략된다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from social import cause_guard as CG          # noqa: E402
from social import sources as SRC             # noqa: E402

DAY = ['2026-12-17']
ART = dict(title='외국인 매수세에 코스피 상승 마감', source='연합뉴스',
           date='12-17 15:40')


def ok(phrase, art=ART, **kw):
    return CG.validate(phrase, art, report_days=DAY, index_dir='up', **kw) == []


def test_clean_phrase_passes():
    assert ok('외국인 매수세')


def test_numbers_percent_date_stock_rejected():
    art = dict(ART, title='삼성전자 3.2% 급등에 코스피 상승')
    bad = CG.validate('삼성전자 3.2% 급등', art, report_days=DAY,
                      index_dir='up', stock_names=['삼성전자'])
    assert any('숫자' in b for b in bad)
    assert any('종목명' in b for b in bad)
    # 숫자 없는 날짜 낱말도 날짜 주장이다
    art2 = dict(ART, title='어제 외국인 매수세에 코스피 상승')
    assert not ok('어제 외국인 매수세', art2)
    # 티커 모양은 막고 지표 약어는 허용한다
    art3 = dict(ART, title='NVDA 실적 기대에 코스피 상승')
    assert not ok('NVDA 실적 기대', art3)
    art4 = dict(ART, title='PCE 둔화 기대에 코스피 상승')
    assert ok('PCE 둔화 기대', art4)


def test_phrase_must_exist_in_title():
    assert not ok('기관 매수세')                    # 제목에 없는 구절 = 지어낸 원인


def test_article_date_and_source_required():
    assert not ok('외국인 매수세', dict(ART, date='12-16 15:40'))   # 어제 기사
    assert not ok('외국인 매수세', dict(ART, date=''))              # 날짜 확인 불가
    assert not ok('외국인 매수세', dict(ART, source=''))
    assert not ok('외국인 매수세', dict(ART, source='-'))


def test_direction_must_match_index():
    art = dict(title='금리 우려에 코스피 하락 마감', source='연합뉴스',
               date='12-17 15:40', dir='down')
    bad = CG.validate('금리 우려', art, report_days=DAY, index_dir='up')
    assert any('반대' in b for b in bad)
    # 보합일에는 원인 줄을 만들지 않는다
    assert CG.validate('외국인 매수세', ART, report_days=DAY, index_dir='')
    # 하락일 + 하락 원인은 통과
    assert CG.validate('금리 우려', art, report_days=DAY, index_dir='down') == []


def test_pick_accepts_guarded_llm_reply():
    arts = [ART, dict(title='금리 우려에 코스피 하락', source='한국경제',
                      date='12-17 09:10')]
    got = CG.pick('코스피 상승', arts, report_days=DAY, index_dir='up',
                  llm=lambda p: '{"cause": "외국인 매수세", "article": 1}')
    assert got['cause'] == '외국인 매수세' and got['source'] == '연합뉴스'
    assert got['dir'] == 'up'


def test_pick_omits_on_guard_failure_after_retry():
    calls = []

    def llm(prompt):
        calls.append(prompt)
        return '{"cause": "코스피 2.1% 상승", "article": 1}'   # 숫자 포함

    got = CG.pick('코스피 상승', [ART], report_days=DAY, index_dir='up', llm=llm)
    assert got is None                       # 그날 원인 줄 생략
    assert len(calls) == 2                   # 한 번 고쳐 받고 그래도 안 되면 비운다
    assert '숫자' in calls[1]                # 탈락 이유를 알려 준다


def test_pick_omits_on_llm_error_and_bad_shape():
    def boom(prompt):
        raise RuntimeError('quota')
    assert CG.pick('코스피 상승', [ART], report_days=DAY, index_dir='up',
                   llm=boom) is None
    assert CG.pick('코스피 상승', [ART], report_days=DAY, index_dir='up',
                   llm=lambda p: '외국인 매수세 때문입니다') is None
    assert CG.pick('코스피 상승', [ART], report_days=DAY, index_dir='up',
                   llm=lambda p: '{"cause": "", "article": 0}') is None
    assert CG.pick('코스피 상승', [], report_days=DAY, index_dir='up',
                   llm=lambda p: '{}') is None


def test_llm_gate_needs_real_key(monkeypatch):
    """운영 키가 있을 때만 LLM 경로. 더미 키·끄기 스위치에서는 정규식+가드."""
    f = {'why': [dict(title='외국인 매수세에 코스피 상승 마감', source='연합뉴스',
                      date='12-17 15:40')]}
    lead = dict(name='코스피', d1=1.2)
    monkeypatch.setattr(CG, 'gemini_llm',
                        lambda p: '{"cause": "외국인 매수세", "article": 1}')
    SRC._CAUSE_CACHE.clear()
    monkeypatch.setenv('GEMINI_KEY', 'dummy-gemini-key')
    monkeypatch.delenv('SHORTS_CAUSE_LLM', raising=False)
    out = SRC._cause_news(f, 'kr', '2026-12-17', lead, {}, {}, {})
    assert out and out[0]['cause'] == '외국인 매수세'      # 정규식 경로로도 통과
    monkeypatch.setenv('GEMINI_KEY', 'real-looking-key')
    out = SRC._cause_news(f, 'kr', '2026-12-17', lead, {}, {}, {})
    assert out and out[0]['cause'] == '외국인 매수세'      # LLM 경로
    # LLM이 숫자 구절을 내면 그날은 비운다 — 정규식으로 떨어지지 않는다
    SRC._CAUSE_CACHE.clear()
    monkeypatch.setattr(CG, 'gemini_llm',
                        lambda p: '{"cause": "코스피 1.2% 상승", "article": 1}')
    assert SRC._cause_news(f, 'kr', '2026-12-17', lead, {}, {}, {}) == []
    SRC._CAUSE_CACHE.clear()


def test_regex_path_also_guarded():
    """키 없는 경로(_news)도 같은 가드 — 숫자를 지워서 통과시키지 않는다."""
    f = {'why': [dict(title='외국인 매수세에 코스피 상승 마감', source='연합뉴스',
                      date='12-17 15:40')]}
    out = SRC._news(f, report_days=DAY, index_dir='up')
    assert out and out[0]['cause'] == '외국인 매수세' and out[0]['source'] == '연합뉴스'
    # 어제 기사면 빠진다
    f['why'][0]['date'] = '12-16 15:40'
    assert SRC._news(f, report_days=DAY, index_dir='up') == []
    # 방향이 반대면 빠진다
    f['why'][0]['date'] = '12-17 15:40'
    assert SRC._news(f, report_days=DAY, index_dir='down') == []
