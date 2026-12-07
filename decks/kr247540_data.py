# -*- coding: utf-8 -*-
"""에코프로비엠 (247540.KQ) — autogen_kr.py 자동 초안.

⚠️ 아래 항목은 **아직 사람이 채워야 한다**(자동으로는 지어낼 수 없는 것들):
     COMPANY['sector'] · BUSINESS · HISTORY['timeline'] · SEGMENTS · TAM ·
     LEADERSHIP['ceo']['bio'] · PEERS · CANSLIM_N
   check.py 가 '(확인 필요)'와 빈 값을 발행 차단 사유로 잡는다.

숫자는 전부 DART·Yahoo 원본에서 결정론으로 왔다(LLM 0콜):
   재무 = DART 재무제표 API · 최근실적 = 2026-11-05 영업(잠정)실적 공정공시
   가격·컨센서스 = Yahoo Finance
"""
AS_OF = '2026-11-05'          # 반영한 최신 공시일(표지 라벨)
BUILT_AT = '2026-12-07'       # 초안 생성일(신선도 게이트·차트 기준연도)

SRC = {
    'PR': '영업(잠정)실적 공정공시(2026-11-05)',
    'DECK': 'DART 사업보고서',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {
    'ticker': '247540.KQ',
    'name': '에코프로비엠',
    'legal_name': '(주)에코프로비엠',
    'exchange': 'KOSDAQ',
    'sector': '(확인 필요)',
    'cik': '01160363',
}

LOCKED = []

# 표지 '- ' 짧은 줄 2~3개 — 이 회사에만 해당하는 구체 사실(2026-10-23 개정, 뻔한 줄은 deck_pages 가 거른다).
BUSINESS = []

HISTORY = {
    'founded': 2016,
    'listed': None,
    'listing_type': '',
    'listing_date': '',
    'founders': '',
    'timeline': [],
    'employees': [],
    'employee_src': '',
    'chart_annotations': [],
    'note': '',
}

PRICE_MOVES = []

LEADERSHIP = {
    'ceo': {'name': '최문호', 'role': '대표이사',
             'since': None, 'bio': ''},
    # DART 임원·주요주주 소유상황보고에 이름이 오른 사람들 — 직위는 원문 그대로.
    'people': [
    (
        '김장우',
        '부사장',
        '',
    ),
    (
        '조병일',
        '전문가(상무대우)',
        '',
    ),
    (
        '방한민',
        '부사장',
        '',
    ),
    (
        '최윤영',
        '부사장',
        '',
    ),
    (
        '연창교',
        '부사장',
        '',
    ),
    (
        '백순길',
        '부사장',
        '',
    ),
],
    'note': '대표이사 공시 원문: 각자 대표이사 최문호, 김장우',
    'rsu_note': '',
}

SHARES = {'note': '', 'dilution': [], 'src': SRC['PR']}

SEGMENTS = {
    'by_line': [],
    'detail': [],
    'by_geo': [],
    'competitors': [],
    'note': '', 'src': SRC['DECK'],
}

RESULTS = {
    'period': '2026 3Q',
    'kpis': [
    (
        '매출',
        '5,579억원',
        '-11% YoY',
        'dn',
    ),
    (
        '영업이익',
        '120억원',
        '-76% YoY',
        'dn',
    ),
    (
        '세전이익',
        '-240억원',
        '적자전환',
        'dn',
    ),
    (
        '순이익',
        '-18억원',
        '적자전환',
        'dn',
    ),
],
    'facts': [
    (
        '매출',
        '직전 분기 대비 -3.3%',
        '5,579억원',
    ),
    (
        '영업이익',
        '직전 분기 대비 -33.3%',
        '120억원',
    ),
    (
        '세전이익',
        '적자전환',
        '-240억원',
    ),
    (
        '순이익',
        '적자전환',
        '-18억원',
    ),
],
    # 한국은 어닝콜 전문이 무료 공개되지 않는다 — 경영진 발언 인용은 비워 둔다.
    'quotes': [],
    'src': SRC['PR'],
    'url': 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261105900114',
}

# C·A는 canslim.py가 render 시점에 재무로 직접 계산 — N만 여기서 채운다.
CANSLIM_N = {}
CANSLIM_N_DETAIL = {}
CANSLIM_NOTE = ''

INCOME_NOTE = ''
BALANCE_NOTE = ''
CASHFLOW = {'note': '', 'src': 'DART 재무제표 API'}

# estimates는 **항상 빈 배열**로 둔다. 시장조사기관 수치는 사업보고서에 금액으로
# 실리는 일이 드물고, 없는 걸 채우면 지어낸 값이 된다 — note에 원문 서술만 남긴다.
TAM = {'label': '', 'estimates': [],
       'note': '',
       'src': ''}

CHECKPOINTS = [
    (
        'FY2026',
        '연간 컨센서스 달성 여부',
        '매출 23,224억원 · EPS -238원 (애널리스트 15명)',
        'high',
    ),
    (
        '상시',
        '목표주가 괴리 해소 여부',
        '현재 87,100원 → 목표 133,277원 (+53%)',
        'mid',
    ),
]
CHECKPOINT_NOTE = ''
# 위 체크포인트는 실적 공시가 아니라 **애널리스트 컨센서스**에서 유도했다.
CHECKPOINT_SRC = 'Yahoo Finance 애널리스트 컨센서스'

PEERS = {'names': {}, 'ciks': {}}

SITE = 'https://www.ecoprobm.co.kr'

SUMMARY = 'FY2025 매출 25,316억원(전년 대비 -8.5%), 영업이익 1,433억원(OPM 5.7%), 순이익 916억원.\n영업이익은 FY2025에 흑자로 돌아섬.\n최근 분기 영업활동 현금흐름 627억원 · 보유 현금 3,248억원.'
