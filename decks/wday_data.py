# -*- coding: utf-8 -*-
"""WDAY 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-24 (반영 공시 2026-11-24)
출처 코드
  ANNUAL = 10-K(2026-03-06 제출)
  EARN   = 10-Q 공시(2026-11-24)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-24'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-24'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-11-24)',
    'DECK': '10-Q 공시(2026-11-24)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'WDAY', 'name': 'Workday, Inc.', 'exchange': 'Nasdaq',
           'sector': '기업용 클라우드 소프트웨어·AI 플랫폼', 'cik': 1327811}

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
CARRIED_OVER = {'SHARES.note': '2026-12-01', 'TAM.note': '2026-12-01'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    'Fortune 500의 65% 이상을 포함한 11,500개 이상 조직에 HCM 및 재무 클라우드 솔루션 제공',
    '7,500만 명 이상의 계약 사용자 기반 보유',
    '구독 기반 라이선스 및 전문 서비스를 통한 수익 창출'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2005,
    'listed': 2012,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': 'David Duffield, Aneel Bhusri',
    'timeline': [
        ('2005', 'David Duffield와 Aneel Bhusri가 Workday 창업', True),
        ('2012', '나스닥 시장 상장 (종목코드: WDAY)', True),
        ('2018', 'Adaptive Insights 인수 완료'),
        ('2025', 'Paradox 및 Sana Labs 인수', True),
        ('2026', 'Aneel Bhusri CEO 복귀 및 Workday GO 파트너 네트워크 론칭', True)
    ],
    'employees': [('January 31, 2026', 21070)],
    'employee_src': 'January 31, 2026 공식 집계',
    'chart_annotations': [
        (2020, 3, '1 +84% 변동'),
        (2025, 10, '2 -49% 변동')
    ],
    'note': '클라우드 기반 인적자원관리(HCM) 개척 이후 재무 관리, 지출 관리, 기획 영역으로 포트폴리오를 다각화함. 최근 피플 테크놀로지, 생성형 AI 및 에이전트 기술 강화를 위해 Paradox, Sana 등 핵심 기업 M&A를 단행함. 대규모 자사주 매입과 지속적인 R&D 투자를 병행하며 구독 매출 고성장을 유지 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2020.03→2020.08', "pct": '+84%', "range": '$130.22→$239.71', "reason": '클라우드 애플리케이션의 강한 수요로 인한 매출 급증 때문임'},
    {"no": 2, "dir": 'down', "period": '2025.10→2026.04', "pct": '-49%', "range": '$239.92→$122.40', "reason": '구독 매출 가이드라인 우려로 주가 하락, AI 차별 소송 등 복합 요인'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {'ORCL': 'ORACLE CORP', 'SAP': 'SAP SE', 'ADP': 'AUTOMATIC DATA PROCESSING INC'},
    'ciks': {'ORCL': 1341439, 'SAP': 1000184, 'ADP': 8670},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Aneel Bhusri', 'role': 'CEO', 'since': 2026,
            'bio': '공동창업자이며 2026년 2월 CEO로 복귀함. 과거 이사회 의장 및 CEO 역임.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Mark S. Garfield', 'CAO', ''),
        ('Gerrit S Kazmaier', '사장 · Prod. · Tech.', ''),
        ('Zane Rowe', 'CFO', ''),
        ('Robert Enslin', '사장 · CCO', ''),
        ('Richard Harry Sauer', 'CLO · Secty', '')
    ],
    'note': '공동창업자인 David Duffield와 Aneel Bhusri가 강력한 차등의결권 구조를 통해 지배구조 핵심 유지 중.',
    'rsu_note': '',
}

SHARES = {
    'note': '총 $3.0B 규모의 선순위 채권(Senior Notes, 만기 2027/2029/2032년)을 보유 중임. $1.0B 회전신용공여(Revolving Credit Facility) 한도를 보유하고 있으나 미인출 상태임. 별도 전환사채는 없으나 임직원 주식보상(RSU) 및 인수 관련 주식 교부에 따른 발행주식수 증가 요인이 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Subscription Services', 24.9, 0.92), ('Professional Services', 2.2, 0.08)],
    'detail': [
        ('Subscription Services',
         '클라우드 기반 HCM, 재무 관리, 지출 관리 및 기획 애플리케이션 구독 서비스 제공', 24.9, 0),
        ('Professional Services',
         '클라우드 솔루션 구축, 최적화 및 교육 관련 컨설팅 서비스 제공', 2.2, 0)
    ],
    'by_geo': [],
    'competitors': ['Oracle Corporation', 'SAP SE', 'Anaplan, Inc.', 'Automatic Data Processing, Inc.', 'Coupa Software Inc.', 'Dayforce, Inc.', 'Microsoft Corporation', 'NetSuite', 'ServiceNow, Inc.', 'UKG Inc.'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2027',
    'kpis': [
        ('매출', '$2.71B', '+11% YoY', 'up'),
        ('영업이익', '$329.0M', '+27% YoY', 'up'),
        ('순이익', '$237.0M', '-6% YoY', 'dn'),
        ('영업현금흐름', '$735.0M', '+25% YoY', 'up'),
        ('현금', '$2.50B', '-4% YoY', 'dn')
    ],
    'facts': [
        ('총매출', '전년 동기 대비 증가', '$2.705B'),
        ('구독매출', '전년 동기 대비 13% 성장', '$2.532B'),
        ('GAAP영업이익', '전년 동기 대비 27% 증가', '$329.0M'),
        ('비GAAP영업이익', '전년 동기 대비 23% 증가', '$850.0M'),
        ('잔여배당의무', '전년 동기 대비 6% 증가', '$27.548B'),
        ('12개월cRPO', '전년 동기 대비 12% 증가', '$9.216B'),
        ('자사주매입', '380만 주 매입에 소요된 금액', '$750.0M'),
        ('현금및유가증권', '기말 보유 잔액', '$5.643B')
    ],
    'quotes': [
        ('CEO', '우리는 핵심 인사, 재무, IT 업무의 중심에서 작동하는 신뢰받는 에이전틱 플랫폼입니다.', 'Workday is a trusted agentic platform that operates at the core of human resources, finance, and information technology.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 3, 'growth_years': 0, 'competitors': 10, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '10-K가 지목한 동급 경쟁사 3곳 중 시총 4위($38.7B) → 3점', '20%+ 성장 가능 연수': '컨센서스·실적 어디서도 20%+ 성장 근거 없음 → 0점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 10곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 성장 가능 연수, 신시장 CAGR.'

INCOME_NOTE = '2022년 $5.1B에서 2026년 $9.6B까지 외형 성장이 지속된 반면, 순이익은 2023년 -$367.0M 적자 전환 이후 2026년 $693.0M으로 변동성 노출. 매출 확대 대비 수익성 개선 속도는 완만한 추세.'
BALANCE_NOTE = '현금성 자산은 2023년 $1.9B로 정점을 기록한 뒤 2026년 $1.5B 수준으로 축소. 자본 확충 및 투자 집행에 따른 유동성 변동 확인.'
CASHFLOW = {
    'note': '영업현금흐름은 2022년 $1.7B에서 2026년 $2.9B로 꾸준한 우상향 곡선 형성. 본업의 현금 창출력 강화.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'cloud software 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Yahoo Finance', 5946.84, 2035.0)
    ],
    'note': '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2027년 Q4', '2027년 회계연도 구독 매출 가이던스 $9.958B 달성 여부', '연간 매출 성장 모멘텀 유지 및 경영진 가이던스 신뢰도 가름', 'high'),
    ('2027년 Q4', '비GAAP 영업이익률 31.5% 가이던스 부합 여부', '마진 개선 추세 지속성 및 비용 효율화 성과 평가', 'high'),
    ('2027년 Q4', 'AI 제품 신규 ACV 기여도 지속 확대 여부', 'AI 상용화 속도와 신규 수익원 창출력 검증', 'high'),
    ('2027년 Q4', '조기 갱신 정상화에 따른 12개월 cRPO 성장세 유지 여부', '기저 효과 소멸 후 계약 잔고의 실질적인 유기적 성장 속도 확인', 'mid'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $2.93 (범위 $2.71~$3.25) 대비 실제치 확인', 'high'),
    ('FY2027', '연간 컨센서스 달성 여부', '매출 $10.7B · EPS $11.16 (애널리스트 41명)', 'high')
]
CHECKPOINT_NOTE = 'AI 제품의 신규 ACV 기여도와 12개월 cRPO 성장세가 핵심이며, 이것이 무너지면 AI 모멘텀과 중기 구독 매출 성장 논리가 훼손됨.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '기업용 클라우드 애플리케이션', 'chain': ['클라우드 인프라', 'AI 플랫폼·데이터', 'HCM·재무 솔루션', '파트너 에코시스템', '글로벌 기업 고객'], 'position': 2, 'spans': [1, 2, 3], 'position_note': '인적자원(HR) 및 재무 데이터의 중앙 집중화와 AI 에이전트 통합을 통해 높은 전환 비용과 가격 결정력 확보', 'cycle': '', 'drivers': ['기업 IT 예산', '클라우드 전환율', 'AI 솔루션 수요']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': '워크데이는 인사와 재무 관리를 클라우드로 전환시킨 기업이며, 최근에는 AI를 결합한 에이전틱 플랫폼으로 진화하고 있습니다. 고객의 핵심 업무를 장기간 락인하는 구독 비즈니스 모델로 안정적인 현금을 창출하고 있습니다. 현재는 AI 기반 신제품 판매 가속화와 마진 개선을 동시에 증명하고 있는 국면입니다.', 'must_happen': ['2027년 회계연도 구독 매출 $9.958B 달성', '비GAAP 영업이익률 31.5% 기록', 'AI 제품군의 신규 ACV 전년 대비 지속 성장'], 'breaks_if': ['12개월 cRPO 성장률의 2분기 연속 하락', 'AI 제품 신규 ACV 기여도의 정체 또는 역성장', '총 해지율 상승으로 인한 구독 매출 가이던스 하향']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2026 매출 $9.6B(전년 대비 +13.1%), 영업이익 $721.0M(OPM 7.5%), 순이익 $693.0M.\n영업이익은 FY2024에 흑자로 전환됨.\n영업활동 현금흐름 $2.9B · 보유 현금 $1.5B.'
