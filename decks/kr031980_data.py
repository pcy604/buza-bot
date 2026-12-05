# -*- coding: utf-8 -*-
"""피에스케이홀딩스 (031980.KQ) — autogen_kr.py 자동 초안.

⚠️ 아래 항목은 **아직 사람이 채워야 한다**(자동으로는 지어낼 수 없는 것들):
     COMPANY['sector'] · BUSINESS · HISTORY['timeline'] · SEGMENTS · TAM ·
     LEADERSHIP['ceo']['bio'] · PEERS · CANSLIM_N
   check.py 가 '(확인 필요)'와 빈 값을 발행 차단 사유로 잡는다.

숫자는 전부 DART·Yahoo 원본에서 결정론으로 왔다(LLM 0콜):
   재무 = DART 재무제표 API · 최근실적 = None 영업(잠정)실적 공정공시
   가격·컨센서스 = Yahoo Finance
"""
AS_OF = '2026-12-05'          # 반영한 최신 공시일(표지 라벨)
BUILT_AT = '2026-12-05'       # 초안 생성일(신선도 게이트·차트 기준연도)

SRC = {
    'PR': 'DART 정기보고서 분기 재무(2026 3Q)',
    'DECK': 'DART 사업보고서',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {
    'ticker': '031980.KQ',
    'name': '피에스케이홀딩스',
    'legal_name': '피에스케이홀딩스(주)',
    'exchange': 'KOSDAQ',
    'sector': '반도체 패키징 장비',
    'cik': '00208444',
}

LOCKED = []

# 표지 '- ' 짧은 줄 2~3개 — 이 회사에만 해당하는 구체 사실(2026-10-23 개정, 뻔한 줄은 deck_pages 가 거른다).
BUSINESS = [
    '반도체 패키징 Descum·Reflow 장비 제조함',
    '반도체 공정장비 매출 비중 88.6% 차지함',
]

HISTORY = {
    'founded': 1990,
    'listed': 1997,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': '',
    'timeline': [
    (
        '1990년',
        '피에스케이홀딩스 설립',
        True,
    ),
    (
        '1997년',
        '코스닥시장 주권 상장',
        True,
    ),
    (
        '2019년',
        '존속법인 피에스케이홀딩스와 신설법인 피에스케이로 인적분할',
        True,
    ),
    (
        '2020년',
        '평택 소재 비상장 피에스케이홀딩스 합병',
        True,
    ),
],
    'employees': [],
    'employee_src': '',
    'chart_annotations': [],
    'note': 'AI 산업 성장에 따른 HBM 수요 증가 및 첨단 패키징 도입 가속화로 후공정 장비 수요가 확충되는 국면임. Descum 및 Fluxless Reflow 장비 등 독자 기술을 기반으로 해외 매출 비중을 지속 확대 중임. 2024년 매출 2,155억원과 영업이익 885억원을 기록한 후 2025년에도 매출 2,078억원으로 높은 실적 수준을 유지함.',
}

PRICE_MOVES = []

LEADERSHIP = {
    'ceo': {'name': '박경수', 'role': '대표이사',
             'since': None, 'bio': ''},
    # DART 임원·주요주주 소유상황보고에 이름이 오른 사람들 — 직위는 원문 그대로.
    'people': [
    (
        '이동희',
        '상무이사',
        '',
    ),
],
    'note': '대표이사 공시 원문: 박경수',
    'rsu_note': '',
}

SHARES = {'note': '', 'dilution': [], 'src': SRC['PR']}

SEGMENTS = {
    'by_line': [
    (
        '반도체 공정장비 류',
        None,
        88.6,
    ),
    (
        '기타 부품 및 용역수수료',
        None,
        11.4,
    ),
],
    'detail': [
    (
        '반도체 공정장비 류',
        'Descum, Reflow 등 반도체 패키징 장비',
        None,
        0,
    ),
    (
        '기타 부품 및 용역수수료',
        '반도체 장비 부속 부품 및 기술 서비스',
        None,
        0,
    ),
],
    'by_geo': [],
    'competitors': [],
    'note': '', 'src': SRC['DECK'],
}

RESULTS = {
    'period': '2026 3Q',
    'kpis': [
    (
        '매출',
        '830억원',
        '-8% YoY',
        'dn',
    ),
    (
        '영업이익',
        '350억원',
        '-15% YoY',
        'dn',
    ),
    (
        '순이익',
        '439억원',
        '+13% YoY',
        'up',
    ),
],
    'facts': [
    (
        '매출',
        '직전 분기 대비 +75.5%',
        '830억원',
    ),
    (
        '영업이익',
        '직전 분기 대비 +153.8%',
        '350억원',
    ),
    (
        '순이익',
        '직전 분기 대비 +79.8%',
        '439억원',
    ),
],
    # 한국은 어닝콜 전문이 무료 공개되지 않는다 — 경영진 발언 인용은 비워 둔다.
    'quotes': [],
    'src': SRC['PR'],
    'url': '',
}

# C·A는 canslim.py가 render 시점에 재무로 직접 계산 — N만 여기서 채운다.
CANSLIM_N = {}
CANSLIM_N_DETAIL = {}
CANSLIM_NOTE = ''

INCOME_NOTE = '매출은 FY2022 728억원에서 FY2024 2,155억원으로 크게 성장한 후 FY2025 2,078억원을 기록함. 영업이익은 FY2022 169억원에서 FY2024 885억원까지 늘어난 뒤 FY2025 734억원으로 견조한 수익성을 보임.'
BALANCE_NOTE = '자본총계는 FY2022 2,822억원에서 지속 증가하여 FY2025 5,064억원에 이름. 현금은 FY2022 463억원에서 FY2025 1,828억원으로 꾸준히 늘어나 우수한 재무 구조를 형성함.'
CASHFLOW = {'note': '분기 영업현금흐름은 2025년 12월 260억원에서 2026년 3월 -20억원으로 잠시 둔화했으나 2026년 6월 294억원으로 반등함. 2026년 9월에도 246억원의 유입을 기록하며 양호한 흐름을 지속함.', 'src': 'DART 재무제표 API'}

# estimates는 **항상 빈 배열**로 둔다. 시장조사기관 수치는 사업보고서에 금액으로
# 실리는 일이 드물고, 없는 걸 채우면 지어낸 값이 된다 — note에 원문 서술만 남긴다.
TAM = {'label': '글로벌 어셈블리 및 패키징 장비 시장', 'estimates': [],
       'note': 'SEMI 자료 기준 글로벌 어셈블리 및 패키징 장비 시장은 2023년 $4.0B에서 2027년 $7.0B 규모로 성장할 전망임.',
       'src': 'DART 사업보고서'}

CHECKPOINTS = [
    (
        'FY2026',
        '연간 컨센서스 달성 여부',
        '매출 2,712억원 · EPS 6,410원 (애널리스트 4명)',
        'high',
    ),
    (
        '상시',
        '목표주가 괴리 해소 여부',
        '현재 140,800원 → 목표 242,500원 (+72%)',
        'mid',
    ),
]
CHECKPOINT_NOTE = ''
# 위 체크포인트는 실적 공시가 아니라 **애널리스트 컨센서스**에서 유도했다.
CHECKPOINT_SRC = 'Yahoo Finance 애널리스트 컨센서스'

PEERS = {'names': {}, 'ciks': {}}

SITE = 'https://www.pskholding.com'

SUMMARY = 'FY2025 매출 2,078억원(전년 대비 -3.6%), 영업이익 734억원(OPM 35.3%), 순이익 917억원.\n영업이익은 FY2021에 흑자로 돌아섬.\n최근 분기 영업활동 현금흐름 246억원 · 보유 현금 1,822억원.'
