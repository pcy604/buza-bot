# -*- coding: utf-8 -*-
"""WDAY 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-01 (반영 공시 2026-11-24)
출처 코드
  ANNUAL = 10-K(2026-03-06 제출)
  EARN   = 10-Q 공시(2026-11-24)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-24'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-01'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-11-24)',
    'DECK': '10-Q 공시(2026-11-24)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'WDAY', 'name': 'Workday, Inc.', 'exchange': 'Nasdaq',
           'sector': '기업용 클라우드 소프트웨어·AI', 'cik': 1327811}

# 이 필드는 autogen.py를 다시 돌려도 덮어쓰지 않는다 — 사람이 확인·보정한 값을 지키는
# 장치. 검수하다가 "이 값은 이게 맞다"고 확정한 필드의 경로를 여기 추가하면 된다.
# (경로 형식: 'HISTORY.founded', 'LEADERSHIP.ceo.bio', 'TAM.estimates' …)
# 여기 없어도, 새로 뽑은 값이 비었는데 기존 값이 있으면 기존 값이 자동으로 유지된다.
LOCKED = []

# 이번 재생성에서 **새로 뽑지 못해 옛 값을 그대로 쓴** 필드와, 그 값이 만들어진 날.
# 비어 있으면 이 파일의 모든 값이 이번 생성분이라는 뜻이다.
# 예전에는 이 정보가 콘솔에만 찍혀서, 파일은 BUILT_AT=오늘 인데 내용의 절반이
# 한 달 전 값인 상태를 아무도 알 수 없었다(러너 실행분은 로그도 안 본다).
# 완전히 새로 뽑고 싶으면: python decks/autogen.py TICKER --fresh
CARRIED_OVER = {'LEADERSHIP.ceo.bio': '2026-11-10', 'SHARES.note': '2026-11-10', 'TAM.estimates': '2026-11-10', 'TAM.note': '2026-11-10'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '11,500개 이상 조직 대상 인사·재무 클라우드 솔루션 제공',
    'Fortune 500 기업의 65% 이상을 고객으로 확보',
    '전 세계 7,500만 명 이상의 사용자를 계약 기반으로 유치'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2005,
    'listed': 2012,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': 'David Duffield, Aneel Bhusri',
    'timeline': [
        ('2005', '회사 설립'),
        ('2012', '나스닥 시장 상장', True),
        ('2025', 'Paradox 및 Sana 등 AI 기업 인수', True),
        ('2026', 'Aneel Bhusri CEO 취임', True)
    ],
    'employees': [('January 31, 2026', 21070)],
    'employee_src': 'January 31, 2026 공식 집계',
    'chart_annotations': [
        (2020, 3, '1 +84% 변동'),
        (2025, 10, '2 -49% 변동')
    ],
    'note': '인적자원관리 및 재무 관리 중심의 클라우드 플랫폼을 기반으로 안정적인 구독 매출 성장을 달성 중. 최근 생성형 AI 및 에이전틱 AI 역량 강화를 위해 Flowise, Paradox, Sana 등 관련 기업들을 공격적으로 인수함. 핵심 사업의 높은 갱신율과 기존 고객 기반 확장을 통해 견조한 실적을 유지하고 있으나, 거시경제 변동성에 따른 영업 주기 지연 요인 존재. 자사주 매입 프로그램과 구조조정 계획을 병행하여 비용 효율성 및 주주 환원 제고 추진 중.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2020.03→2020.08', "pct": '+84%', "range": '$130.22→$239.71', "reason": '단일 계기 미확인 — 클라우드 수요 및 기업 솔루션 관련 뉴스 혼재'},
    {"no": 2, "dir": 'down', "period": '2025.10→2026.04', "pct": '-49%', "range": '$239.92→$122.40', "reason": 'CEO 사임 및 구독 매출 가이던스 우려로 주가 급락함'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {'ORCL': 'ORACLE CORP', 'SAP': 'SAP SE', 'NOW': 'ServiceNow, Inc.'},
    'ciks': {'ORCL': 1341439, 'SAP': 1000184, 'NOW': 1373715},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Aneel Bhusri', 'role': 'CEO', 'since': 2026,
            'bio': '공동 창업자로서 Executive Chair를 거쳐 2026년 2월 CEO로 복귀함. 회사의 창업기부터 주식 의결권의 과반 이상을 동업자 David Duffield와 함께 보유하며 경영 및 이사회를 총괄해옴.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Mark S. Garfield', 'CAO', ''),
        ('Gerrit S Kazmaier', '사장 · Prod. · Tech.', ''),
        ('Zane Rowe', 'CFO', ''),
        ('Robert Enslin', '사장 · CCO', ''),
        ('Richard Harry Sauer', 'CLO · Secty', '')
    ],
    'note': '공동창업자 체제를 유지하며 경영진의 강력한 지배구조와 업계 전문성 확보',
    'rsu_note': '',
}

SHARES = {
    'note': '총 $3.0B 규모의 선순위 채권(Senior Notes, 만기 2027/2029/2032년)을 보유 중임. $1.0B 회전신용공여(Revolving Credit Facility) 한도를 보유하고 있으나 미인출 상태임. 별도 전환사채는 없으나 임직원 주식보상(RSU) 및 인수 관련 주식 교부에 따른 발행주식수 증가 요인이 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Subscription Services', 2502.1, 92.5), ('Professional Services', 202.9, 7.5)],
    'detail': [
        ('Subscription Services',
         '클라우드 애플리케이션 및 고객 지원 서비스 제공', 2502.1, 0),
        ('Professional Services',
         '배포, 최적화 및 교육 서비스 제공', 202.9, 0)
    ],
    'by_geo': [],
    'competitors': ['Anaplan, Inc.', 'ADP', 'Coupa Software Inc.', 'Dayforce, Inc.', 'Microsoft', 'NetSuite', 'Oracle Corporation', 'SAP SE', 'ServiceNow, Inc.', 'UKG Inc.'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2027',
    'kpis': [
        ('매출', '$2.71B', '+11% YoY', 'up'),
        ('영업이익', '$329.0M', '+27% YoY', 'up'),
        ('순이익', '$237.0M', '-6% YoY', 'dn'),
        ('영업현금흐름', '$696.0M', '+52% YoY', 'up'),
        ('현금', '$2.50B', '-4% YoY', 'dn')
    ],
    'facts': [
        ('총매출', '전년 동기 대비 증가', '$2.7B'),
        ('구독매출', '전년 동기 대비 13% 성장', '$2.5B'),
        ('영업이익', 'GAAP 기준', '$329.0M'),
        ('비GAAP영업', '비GAAP 기준', '$850.0M'),
        ('잔여잔고', '12개월 구독 매출 잔고', '$9.2B'),
        ('현금흐름', '영업활동 현금흐름', '$2.0B'),
        ('자사주매입', '3분기 취득 규모', '$750.0M')
    ],
    'quotes': [
        ('CEO', '우리는 핵심 인사, 재무, IT 영역에서 실행 가능한 결과를 도출하는 에이전틱 플랫폼으로 자리 잡았습니다.', 'Workday is a trusted agentic platform that operates at the core of human resources, finance, and information technology... delivering both AI that assists with work and agents that are capable of driving measurable outcomes for our customers.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 3, 'growth_years': 0, 'competitors': 10, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '10-K가 지목한 동급 경쟁사 3곳 중 시총 4위($42.3B) → 3점', '20%+ 성장 가능 연수': '컨센서스·실적 어디서도 20%+ 성장 근거 없음 → 0점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 10곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 성장 가능 연수, 신시장 CAGR.'

INCOME_NOTE = '2022년 $5.1B에서 2026년 $9.6B까지 매출의 지속적인 확대. 2023년 $367.0M의 순손실 기록 이후 2024년 $1.4B로 흑자 전환하며 수익성 개선. 2025년 $526.0M과 2026년 $693.0M의 순이익을 거두며 안정적 이익 창출 국면 진입.'
BALANCE_NOTE = '2023년 $1.9B로 정점을 찍었던 현금성 자산이 2024년 $2.0B를 거쳐 2026년 $1.5B 수준으로 조정. 부채 및 자본 구조 내에서 유동성 자산의 점진적 최적화 과정 진행.'
CASHFLOW = {
    'note': '2022년 $1.7B 규모의 영업현금흐름이 매년 증가하여 2026년 $2.9B에 도달. 견조한 본업 창출력을 바탕으로 한 현금 유입 지속.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'cloud software 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('EIN News', 396.7, 2030)
    ],
    'note': '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2027년 Q4', 'AI 제품 신규 ACV 성장세 유지', 'AI 솔루션의 지속적인 상용화 및 수익화 속도 검증', 'high'),
    ('2027년 Q4', 'FY 2027 구독 매출 가이던스 $9.95B 달성', '탑라인 성장 모멘텀 지속 여부 확인', 'high'),
    ('2027년 Q4', '비GAAP 영업이익률 31.5% 달성', '수익성 개선 및 마진 확장 추세 지속 여부 확인', 'mid'),
    ('2028년 Q1', '비GAAP 영업이익률 33% 목표 가동', '비용 통제 및 장기 마진 목표 이행 여부 점검', 'high'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $2.94 (범위 $2.71~$3.25) 대비 실제치 확인', 'high'),
    ('FY2027', '연간 컨센서스 달성 여부', '매출 $10.7B · EPS $11.16 (애널리스트 41명)', 'high')
]
CHECKPOINT_NOTE = 'AI 제품의 신규 ACV 고성장세와 마진 개선(비GAAP 영업이익률 33% 목표)의 이행 여부가 핵심 투자 논리임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '기업용 SaaS 플랫폼', 'chain': ['인프라·클라우드', 'SaaS 플랫폼', '시스템 통합·배포', '기업 고객'], 'position': 1, 'spans': [1, 2], 'position_note': '인적자원관리 및 재무 관리를 통합한 클라우드 플랫폼을 제공하여 높은 전환 비용을 통한 가격 결정력 확보', 'cycle': '최근 거시경제 불확실성으로 인한 구매 의사결정 지연 및 영업 주기 장기화 경험', 'drivers': ['기업용 소프트웨어 지출 예산', '인공지능(AI) 기술 도입 수요', '글로벌 고용 시장 동향']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': 'Workday는 기업의 핵심 인사 및 재무 관리를 클라우드로 전환하며 성장한 소프트웨어 기업으로, 최근 AI 기반 에이전트 기능을 결합해 업무 자동화 영역으로 확장하고 있습니다. 3분기 AI 제품이 약 $150.0M의 신규 ACV를 창출하며 전년 대비 3배 이상 성장세를 보이고 있습니다. 대형 고객 기반의 높은 구독 갱신율을 바탕으로 안정적인 현금 창출력을 유지하면서 마진 개선을 동시에 달성하고 있습니다.', 'must_happen': ['2027년 Q4 구독 매출 $9.95B 달성', '2028년 Q1 비GAAP 영업이익률 33% 가이드라인 제시', '2027년 Q4 AI 제품 신규 ACV 성장세 유지'], 'breaks_if': ['12개월 구독 매출 잔고(cRPO) 증가율의 2분기 연속 둔화', 'AI 제품군 신규 ACV 창출 규모의 역성장 전환', '총 구독 매출 성장률의 10% 미만 하락']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2026 매출 $9.6B(전년 대비 +13.1%), 영업이익 $721.0M(OPM 7.5%), 순이익 $693.0M.\n영업이익은 FY2024에 흑자로 전환됨.\n영업활동 현금흐름 $2.9B · 보유 현금 $1.5B.'
