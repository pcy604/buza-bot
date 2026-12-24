# -*- coding: utf-8 -*-
"""분기 영업현금흐름 — 10-Q 는 현금흐름을 '연초부터 누적'으로만 싣는다(2026-12-24).

예전 quarterly_series 는 약 90일짜리 값만 골라서 1분기(누적=분기)만 살아남았고,
KPI 타일은 '가장 최근 값'을 집어 3분기 리포트에 1분기 숫자를 실었다
(QLYS 3분기: 리포트 $95.3M -13% / 회사 발표 $101.8M +13%). 네트워크 없이 돈다.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'decks'))
sys.path.insert(0, str(ROOT))
import autogen as A  # noqa: E402
import sources as S  # noqa: E402

CFO = 'NetCashProvidedByUsedInOperatingActivities'
REV = 'RevenueFromContractWithCustomerExcludingAssessedTax'
CAPEX = 'PaymentsToAcquirePropertyPlantAndEquipment'


def _p(start, end, val, filed=None, form='10-Q'):
    return {'start': start, 'end': end, 'val': val, 'filed': filed or end, 'form': form}


def _ytd(year, q1, h1, m9, fy=None):
    out = [_p(f'{year}-01-01', f'{year}-03-31', q1), _p(f'{year}-01-01', f'{year}-06-30', h1),
           _p(f'{year}-01-01', f'{year}-09-30', m9)]
    if fy is not None:
        out.append(_p(f'{year}-01-01', f'{year}-12-31', fy, form='10-K'))
    return out


def _quarters(year, vals):
    spans = (('01-01', '03-31'), ('04-01', '06-30'), ('07-01', '09-30'))
    return [_p(f'{year}-{s}', f'{year}-{e}', v) for (s, e), v in zip(spans, vals)]


@pytest.fixture
def facts(monkeypatch):
    def install(**tags):
        monkeypatch.setattr(S, '_taxonomy_facts',
                            lambda cik, ttl_h=24: {t: {'units': {'USD': p}} for t, p in tags.items()})
    return install


def test_every_quarter_is_derived_from_ytd(facts):
    facts(**{CFO: _ytd(2025, 100, 130, 220, 300)})
    assert S.quarterly_series(1, ['cfo'])['cfo'] == {
        '2025-03-31': 100, '2025-06-30': 30, '2025-09-30': 90, '2025-12-31': 80}


def test_capex_is_derived_too(facts):
    facts(**{CAPEX: _ytd(2025, 5, 12, 20)})
    assert S.quarterly_series(1, ['capex'])['capex']['2025-09-30'] == 8


def test_directly_reported_quarter_wins(facts):
    facts(**{CFO: _ytd(2025, 100, 130, 220) + [_p('2025-07-01', '2025-09-30', 91)]})
    assert S.quarterly_series(1, ['cfo'])['cfo']['2025-09-30'] == 91


def test_missing_half_year_leaves_a_gap(facts):
    """반기 누적이 없으면 3분기를 만들지 않는다 — 6개월치를 한 분기로 싣느니 비운다."""
    facts(**{CFO: [p for p in _ytd(2025, 100, 130, 220) if p['end'] != '2025-06-30']})
    assert S.quarterly_series(1, ['cfo'])['cfo'] == {'2025-03-31': 100}


def test_latest_filing_of_each_ytd_is_used(facts):
    facts(**{CFO: _ytd(2025, 100, 130, 220) + [
        _p('2025-01-01', '2025-06-30', 140, filed='2025-08-20')]})
    q = S.quarterly_series(1, ['cfo'])['cfo']
    assert (q['2025-06-30'], q['2025-09-30']) == (40, 80)


def test_53_week_fiscal_year(facts):
    facts(**{CFO: [_p('2025-09-28', '2025-12-27', 50), _p('2025-09-28', '2026-03-28', 80),
                   _p('2025-09-28', '2026-06-27', 105),
                   _p('2025-09-28', '2026-10-03', 145, form='10-K')]})
    assert list(S.quarterly_series(1, ['cfo'])['cfo'].values()) == [50, 30, 25, 40]


def test_revenue_still_has_no_derived_q4(facts):
    """매출·이익의 4분기 역산은 quarterly_filled 담당 — 여기서 채우면 그쪽과 겹친다."""
    facts(**{REV: _quarters(2025, (10, 11, 12)) + [
        _p('2025-01-01', '2025-09-30', 33), _p('2025-01-01', '2025-12-31', 50, form='10-K')]})
    assert sorted(S.quarterly_series(1, ['revenue'])['revenue']) == [
        '2025-03-31', '2025-06-30', '2025-09-30']


def _kpi(label):
    raw = {'qtr_series': S.quarterly_series(1, ['revenue', 'netinc', 'cfo'], limit=8)}
    return next((r for r in A._kpi_rows(raw) if r[0] == label), None)


def test_kpi_tile_shows_the_reported_quarter(facts):
    facts(**{REV: _quarters(2025, (1e8, 1e8, 1e8)) + _quarters(2026, (1.1e8, 1.1e8, 1.1e8)),
             CFO: _ytd(2025, 109e6, 143e6, 233e6, 300e6) + _ytd(2026, 95e6, 130e6, 232e6)})
    assert _kpi('영업현금흐름') == ('영업현금흐름', '$102.0M', '+13% YoY', 'up')


def test_kpi_tile_is_dropped_rather_than_showing_another_quarter(facts):
    facts(**{REV: _quarters(2026, (1e8, 1e8, 1e8)), CFO: _ytd(2026, 95e6, 130e6, 232e6)[:1]})
    assert _kpi('영업현금흐름') is None


def test_kpi_cash_flow_uses_same_quarter_as_revenue_after_10k(facts):
    """10-K 직후엔 매출 타일이 아직 3분기다 — 현금흐름만 4분기로 앞서가면 안 된다."""
    facts(**{REV: _quarters(2025, (1e8, 1e8, 1e8)), CFO: _ytd(2025, 100e6, 130e6, 220e6, 300e6)})
    assert _kpi('영업현금흐름')[1] == '$90.0M'


def test_stale_revenue_tag_does_not_drag_cash_flow_back(facts):
    """매출 태그를 갈아탄 회사(LITE·PFE)는 매출 계열이 옛 분기에서 끊긴다 — 순이익 분기를 따른다."""
    facts(**{REV: _quarters(2025, (1e8,)), 'NetIncomeLoss': _quarters(2026, (1e7, 1e7, 1e7)),
             CFO: _ytd(2025, 50e6, 80e6, 120e6) + _ytd(2026, 95e6, 130e6, 232e6)})
    assert _kpi('영업현금흐름')[1] == '$102.0M'
