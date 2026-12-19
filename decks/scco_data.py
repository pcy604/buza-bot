# -*- coding: utf-8 -*-
"""SCCO 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-19 (반영 공시 2026-10-30)
출처 코드
  ANNUAL = 10-K(2026-02-27 제출)
  EARN   = 10-Q 공시(2026-10-30)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-10-30'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-19'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-10-30)',
    'DECK': '10-Q 공시(2026-10-30)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'SCCO', 'name': 'SOUTHERN COPPER CORP/', 'exchange': 'NYSE',
           'sector': '구리 채굴·정련 및 부산물 생산', 'cik': 1001838}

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
CARRIED_OVER = {'LEADERSHIP.ceo.bio': '2026-11-18', 'SHARES.note': '2026-11-18', 'TAM.estimates': '2026-11-18', 'TAM.note': '2026-11-18'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '세계 최대 수준의 구리 매장량 보유',
    '페루·메시코 노천 및 지하 광산 운용',
    '2025년 구리 2,108.2M lb 생산'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 1952,
    'listed': 1996,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': '',
    'timeline': [
        ('1952', '델라웨어주 법인 설립'),
        ('1960', '페루 구리 채굴 및 생산 운용 개시'),
        ('1996', '뉴욕증권거래소(NYSE) 및 리마증권거래소 상장', True),
        ('2005', 'Grupo Mexico 산하 Minera Mexico 지분 99.998% 인수', True),
        ('2007', '페루 Ilo 제련소 현대화 완료 및 메히코 Taxco 광산 파업 발생'),
        ('2018', '페루 Michiquillay 구리 프로젝트 인수 및 Toquepala 제2선광장 가동', True),
        ('2019', '페루 Tia Maria 프로젝트 건설 허가 획득'),
        ('2024', '메히코 Buenavista 아연 선광장 시가동 및 페루 노조 단체협약 연장 완료'),
        ('2025', 'Tia Maria 프로젝트 공정률 24% 달성 및 주요 토공 작업 진행', True)
    ],
    'employees': [('FY2025 10-K', 16617)],
    'employee_src': 'FY2025 10-K 공식 집계',
    'chart_annotations': [
        (2025, 8, '1 +131% 변동'),
        (2008, 5, '2 -63% 변동')
    ],
    'note': '1952년 설립 후 1960년부터 페루에서 구리 채굴 사업을 본격 운용함. 2005년 모회사 Grupo Mexico로부터 Minera Mexico 지분 99.998%를 인수하여 메히코 내 대규모 노천 및 지하 광산 자산을 확보함. 2025년 연간 2,108.2M lb의 구리를 생산하며 대규모 매장량 기반의 최저 수준 현금 원가 경쟁력을 유지 중임. 중장기적으로 Tia Maria, Los Chancas, Michiquillay 등 신규 광산 개발 프로젝트를 통해 생산 능력 확대를 추진 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2025.08→2026.02', "pct": '+131%', "range": '$91.61→$211.46', "reason": '단일 계기 미확인 — AI발 구리 수요 폭증 전망 및 구리 가격 급등 수혜가 반영됨.'},
    {"no": 2, "dir": 'down', "period": '2008.05→2008.11', "pct": '-63%', "range": '$34.00→$12.73', "reason": '단일 계기 미확인 — 이 구간 관련 뉴스 검색 결과 없음'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {},
    'ciks': {},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Lerdo de Tejada Leonardo Contreras', 'role': 'CEO', 'since': 2004,
            'bio': '서던 코퍼 코퍼레이션의 최고경영자로서 회사의 광산 운영 및 경영을 총괄함.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('German Larrea Mota Velasco', 'Chairman OF THE Board', '')
    ],
    'note': '지분 88.9%를 보유한 모회사 Grupo Mexico(Americas Mining Corporation)가 이사회 구성 및 주요 경영 의사결정을 통제함.',
    'rsu_note': '',
}

SHARES = {
    'note': '연차보고서에서 전환사채·워런트 등 별도 희석요인은 확인되지 않음',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Peruvian operations', None, None), ('Mexican open-pit operations', None, None), ('Mexican underground mining operations', None, None)],
    'detail': [
        ('Peruvian operations',
         'Toquepala 및 Cuajone 노천광산, Ilo 제련소·정련소, 전용 철도 및 항만 시설 통합 운용함.', None, 0),
        ('Mexican open-pit operations',
         'La Caridad 및 Buenavista 노천광산, 제련소, 정련소, 동선(rod) 공장 운용함.', None, 0),
        ('Mexican underground mining operations',
         'IMMSA 유닛 산하 5개 지하광산(Charcas, San Martin, Santa Barbara 등) 및 아연 정련소 운용함.', None, 0)
    ],
    'by_geo': [],
    'competitors': [],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$4.70B', '+39% YoY', 'up'),
        ('영업이익', '$2.82B', '+59% YoY', 'up'),
        ('순이익', '$621.4M', '+30% YoY', 'up'),
        ('영업현금흐름', '$2.22B', '+43% YoY', 'up'),
        ('현금', '$4.82B', '+22% YoY', 'up')
    ],
    'facts': [
        ('분기 매출액', '구리 및 부산물 가격 호조에 따른 증가', '$4,696.6M'),
        ('영업이익', '매출 성장과 효율적 원가 관리로 대폭 증가', '$2,815.1M'),
        ('지분 순이익', '2분기 연속 역대 최고 실적 기록 달성', '$1,801.8M'),
        ('구리 생산량', 'Toquepala 및 Cuajone 광산 품위 하락 반영', '512.3M lbs'),
        ('부산물전 원가', '연료 및 전력비 상승 영향 반영 원가', '$2.46/lb'),
        ('순 현금원가', '몰리브덴 및 은 매출 공제 후 유효 원가', '$0.09/lb'),
        ('누적 자본지출', 'Tia Maria 및 멕시코 확장 사업 집행액', '$1,380.5M')
    ],
    'quotes': [
        
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 0, 'growth_years': 1, 'competitors': 0, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '동급 경쟁사(시총 0.05~20배) 매칭 0곳 — 순위 비교 불가로 0점', '20%+ 성장 가능 연수': '1년 (2026 +30%) → 2점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 0곳 → 0점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 글로벌 탑티어, 신시장 CAGR.'

INCOME_NOTE = '매출액은 2021년 $10.9B에서 2023년 $9.9B까지 축소된 후 2024년 $11.4B, 2025년 $13.4B로 반등하며 가파른 성장세를 시현함. 순이익 역시 2023년 $2.4B로 저점을 형성한 이후 2025년 $4.3B까지 확대되며 우수한 수익성 회복을 입증함.'
BALANCE_NOTE = '현금 자산은 2021년 $3.0B에서 2023년 $1.2B까지 감소했으나 2024년 $3.3B, 2025년 $4.3B로 대폭 확충됨. 순이익 호조에 힘입어 현금 유동성이 급증하며 재무 안정성이 대폭 강화됨.'
CASHFLOW = {
    'note': '영업현금흐름은 2022년 $2.8B로 차질을 겪은 후 2023년 $3.6B, 2024년 $4.4B, 2025년 $4.8B로 연이어 증가함. 수직 통합 운영 체제 기반의 우수한 현금 창출 능력을 지속 입증함.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'copper mining 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Fortune Business Insights', 747.53, 2034)
    ],
    'note': '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2027년 Q1', 'El Pilar 프로젝트 본격 착공', '멕시코 내 연 36,000톤 구리 음극재 생산 능력 추가 확보 여부 확인', 'mid'),
    ('2028년 Q2', 'Tia Maria 프로젝트 상업 생산 개시', '연 120,000톤 SX-EW 구리 양산으로 중장기 출하량 증대 실현', 'high'),
    ('2031년~', 'Los Chancas 프로젝트 상업 가동', '불법 광부 점유 이슈 해결 및 연 130,000톤 구리 생산 체제 구축', 'mid'),
    ('2032년~', 'Michiquillay 광산 상업 생산 전환', '$2.5B 대규모 투자 집행을 통한 연 225,000톤 구리 공급 추가', 'high'),
    ('2027년 1월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $1.89 (범위 $1.62~$2.05) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $17.4B · EPS $7.89 (애널리스트 13명)', 'high')
]
CHECKPOINT_NOTE = 'Tia Maria 프로젝트의 2028년 상반기 성공적 가동 여부가 외형 확장 및 벨류에이션 재평가의 핵심 요인임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '구리 광산 및 제련업', 'chain': ['탐사·개발', '채굴·선광', '제련', '정련·가공', '최종 수요처'], 'position': 1, 'spans': [0, 1, 2, 3], 'position_note': '채굴부터 제련, 정련 및 동선(rod) 가공까지 완결형 수직계열화를 이뤄 원가 경쟁력과 수량 유연성 확보함.', 'cycle': '2025년 구리 가격은 최고치를 경신하는 상승세를 나타냈으나 글로벌 경기 변동 및 중국 수요 변동성에 직면함.', 'drivers': ['글로벌 구리·부산물(몰리브덴·아연·은) 시장 가격', '전력·연료·용수 등 주요 광산 운영 원가', '채굴 광석 품위 및 정광 회수율']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': 'Southern Copper는 페루와 멕시코의 대규모 노천 광산에서 구리를 생산하고 몰리브덴과 은 등 부산물 판매로 원가를 상쇄하는 기업임. 2026년 Q3 부산물 공제 후 순 현금원가가 $0.09/lb 수준에 불과하여 글로벌 최상위 수준의 원가 경쟁력을 유지하고 있음. 향후 10년간 $21.0B 이상의 설비투자를 집행하여 연간 구리 생산량을 대폭 늘리는 대형 확장 사이클에 진입함.', 'must_happen': ['2026년 연간 구리 생산량 가이던스 918,000톤 달성', '2028년 Q2 Tia Maria 프로젝트의 차질 없는 상업 생산 개시', '부산물 매출 호조를 통한 순 현금원가 $0.50/lb 이하 지속 유지'], 'breaks_if': ['페루 내 사회적 갈등 재발로 Tia Maria 등 핵심 사업 인허가 취소', '원광 품위 하락 및 인플레이션으로 부산물전 현금원가 2분기 연속 $3.00/lb 초과', 'Los Chancas 광산 부지 불법 점유 장기화로 2031년 가동 일정 무산']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $13.4B(전년 대비 +17.4%), 영업이익 $7.0B(OPM 52.2%), 순이익 $4.3B.\n매출은 최근 2개 회계연도 연속 증가.\n영업활동 현금흐름 $4.8B · 보유 현금 $4.3B.'
