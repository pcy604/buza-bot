# -*- coding: utf-8 -*-
"""CRWV 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-23 (반영 공시 2026-11-12)
출처 코드
  ANNUAL = 10-K(2026-03-02 제출)
  EARN   = 10-Q 공시(2026-11-12)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-12'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-23'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-11-12)',
    'DECK': '10-Q 공시(2026-11-12)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'CRWV', 'name': 'CoreWeave, Inc.', 'exchange': 'Nasdaq',
           'sector': '클라우드·AI 인프라', 'cik': 1769628}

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
CARRIED_OVER = {'SHARES.note': '2026-11-30', 'TAM.estimates': '2026-11-30', 'TAM.note': '2026-11-30'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '마이크로소프트·오픈AI 등 대상 다년, 다각도 GPU 클라우드 인프라 제공',
    '독자 오케스트레이션 소프트웨어 CoreWeave Mission Control 운영',
    '머신러닝 개발 플랫폼 Weights & Biases 및 OpenPipe 보유'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2017,
    'listed': 2025,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': 'Michael Intrator, Brian Venturo, Brannin McBee',
    'timeline': [
        ('2017', 'CoreWeave, Inc. 설립'),
        ('2020', 'CoreWeave Cloud 플랫폼 공식 출시'),
        ('2025', 'Weights & Biases, Marimo, OpenPipe, Monolith AI 인수 완료', True),
        ('2025', '나스닥 시장 상장 (종목코드: CRWV)', True)
    ],
    'employees': [('As of December 31, 2025', 2189)],
    'employee_src': 'As of December 31, 2025 공식 집계',
    'chart_annotations': [
        (2025, 3, '1 +340% 변동'),
        (2026, 5, '2 -56% 변동')
    ],
    'note': '당사는 AI 전용 클라우드 플랫폼을 기반으로 급성장하여 FY2025 매출 $5.1B를 기록함. 데이터센터 가동 전력은 FY2023 70MW에서 FY2025 850MW 이상으로 확대되었으며 계약 잔고(RPO)는 $60.7B에 이름. 반면 인프라 투자와 설비 확장에 따라 FY2025 $1.2B의 순손실을 기록하는 등 대규모 자본 지출이 지속되는 국면임. 내부회계관리제도상 IT 일반통제 및 인력 부족 관련 중요취약점이 식별되어 개선 작업 진행 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2025.03→2025.06', "pct": '+340%', "range": '$37.08→$163.06', "reason": '엔비디아 지원 속 AI 수요 급증으로 대규모 투자가 부각됨.'},
    {"no": 2, "dir": 'down', "period": '2026.05→2026.11', "pct": '-56%', "range": '$109.53→$47.96', "reason": '신용 악화와 국채 금리 상승 등 AI 투자 우려로 주가 급락함'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {'ORCL': 'ORACLE CORP'},
    'ciks': {'ORCL': 1341439},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Michael N Intrator', 'role': 'CEO', 'since': 2017,
            'bio': '공동창업자이며 2017년 설립 이후 최고경영자, 사장 및 이사회 의장 재임 중. 이전 에너지 및 금융 시장 경력 보유.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Sachin Jain', 'COO', ''),
        ('Brannin McBee', 'Chief Development Officer', ''),
        ('Chen Goldberg', 'EVP · Product · Engineering', ''),
        ('Jeff Baker', 'Principal Accounting Officer', ''),
        ('Nitin Agrawal', 'CFO', '')
    ],
    'note': '공동창업자 3인(Michael Intrator, Brian Venturo, Brannin McBee)이 핵심 경영진으로 참여하며 복수의결권 구조를 통해 지배력을 집중함.',
    'rsu_note': '',
}

SHARES = {
    'note': '임직원 주식보상(RSU, RSA, 스톡옵션) 및 인프라 투자 목적의 자산 담보 부채·전환사채 조달에 따른 잠재적 주식 희석 위험 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Infrastructure Services', None, None), ('Managed Software Services', None, None), ('Application Software Services', None, None)],
    'detail': [
        ('Infrastructure Services',
         '고밀도 GPU 클러스터 및 가속 컴퓨팅 인프라 제공', None, 0),
        ('Managed Software Services',
         'CoreWeave Mission Control 및 오케스트레이션 솔루션 제공', None, 0),
        ('Application Software Services',
         'Weights & Biases 등 AI 모델 및 에이전트 개발 도구 제공', None, 0)
    ],
    'by_geo': [],
    'competitors': ['Amazon (AWS)', 'Google (Google Cloud Platform)', 'Microsoft (Azure)', 'Oracle'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$3.66B', '+168% YoY', 'up'),
        ('영업이익', '$207.0M', '+298% YoY', 'up'),
        ('순이익', '$-709.0M', '-545% YoY', 'dn'),
        ('영업현금흐름', '$2.98B', '+4792% YoY', 'up'),
        ('현금', '$4.12B', '+118% YoY', 'up')
    ],
    'facts': [
        ('분기 매출액', '고객사 수요 확대 기반 실적', '$3.66B'),
        ('분기 영업이익', '전년 동기 대비 흑자폭 확대', '$207.0M'),
        ('수주 잔고', '고객 계약 이행 잔여 의무', '$132.3B'),
        ('설비 투자액', '유형자산 취득 누적 금액', '$23.56B'),
        ('총 부채', '차입금 및 리스 부채 포함', '$87.46B'),
        ('현금성 자산', '보유 현금 및 현금성 자산', '$4.12B')
    ],
    'quotes': [
        ('경영진', '당사는 AI 혁신 기회를 지속 활용하고 시장 리더십을 유지하기 위해 인프라 및 시장 대응 역량에 대한 대규모 투자를 지속할 예정입니다.', 'We anticipate making significant investments for the foreseeable future, including in our infrastructure and go-to-market capabilities, to maintain our leadership and position us to continue to capitalize on the AI revolution.'),
        ('경영진', '당사 운영에는 지속적이고 성장하는 자본 지출이 필요하며, 비즈니스와 성장을 지원하기 위해 추가 자금이 계속 필요할 것입니다.', 'Our operations require substantial and growing capital expenditures, and we will require additional capital to fund our business and support our growth.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 3, 'growth_years': 3, 'competitors': 4, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티er': 'AI 모델 학습 및 추론에 특화된 고성능 클라우드 컴퓨팅 인프라를 제공하며 업계 내 독보적 입지 구축', '20%+ 성장 가능 연수': '3년 (2026 +156% · 2027 +107% · 과거 2023~2025 CAGR +373%) → 6점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 4곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점', '글로벌 탑티어': '10-K가 지목한 동급 경쟁사 1곳 중 시총 2위($31.1B) → 3점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 신시장 CAGR.'

INCOME_NOTE = '2023년 $229.0M에서 2025년 $5.1B로 급격한 매출 성장세 시현. 같은 기간 순손실은 $594.0M에서 $1.2B 규모인 $1,167.0M로 확대되며 수익성 악화 지속'
BALANCE_NOTE = '2023년 $217.0M였던 현금성 자산이 2024년 $1.4B($1,361.0M)를 거쳐 2025년 $3.1B($3,127.0M)로 대폭 확충되며 자본력 강화'
CASHFLOW = {
    'note': '영업활동현금흐름이 2023년 $1.8B($1,833.0M)에서 2024년 $2.7B($2,749.0M)를 거쳐 2025년 $3.1B($3,058.0M)로 매년 꾸준한 유입 증가세 기록',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'ai cloud infrastructure 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Yahoo Finance', 5946.84, 2035.0)
    ],
    'note': '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2027년 2월', 'DDTL 5.5 시설 월별 원금 상환 개시', '전력 및 고성능 서버 확충에 따른 부채 상환 능력 시험대', 'mid'),
    ('2027년 Q2', 'DDTL 4.0 파실리티 인출 한도 기한 마감', '대규모 데이터센터 인프라 구축 자금의 차질 없는 집행 여부 결정', 'high'),
    ('2028년 Q3', '수주잔고 중 약 36% 매출 전환 완료', '대형 고객사 장기 계약의 실제 실적 실현 및 현금 창출 확인', 'high'),
    ('2030년 Q2', '$2.0B 규모 2030 선순위 채권 만기', '차환 성공 여부 및 자본비용 감소 지속 가능성 확인', 'high'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $-0.57 (범위 $-0.78~$0.48) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $13.1B · EPS $-4.65 (애널리스트 25명)', 'high')
]
CHECKPOINT_NOTE = '미이행 계약잔고($132.3B)의 순조로운 매출 전환과 대규모 부채 시설(DDTL 4.0/5.0/5.5)의 성공적 상환 및 데이터센터 가동 여부가 투자 논리의 전부를 차지함.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': 'AI 클라우드 인프라', 'chain': ['반도체·부품 제조', '데이터센터 구축', 'AI 클라우드 플랫폼', '모델·에이전트 개발', '기업·연구소 고객'], 'position': 2, 'spans': [1, 2, 3], 'position_note': '고성능 GPU 클러스터와 AI 네이티브 소프트웨어를 결합한 수직계열화 플랫폼을 통해 고단가 다년 계약에서 가격 결정력을 확보함.', 'cycle': '생성형 AI 확산에 따른 고밀도 연산 인프라 수요 급증세 지속', 'drivers': ['전 세계 AI 모델 학습 및 추론 수요', '첨단 GPU 및 전력 인프라 수급', '대형 기술 기업의 장기 계약 규모']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': 'CoreWeave는 최첨단 GPU 인프라와 독자적 소프트웨어 플랫폼을 기반으로 AI 연구소 및 기업에 클라우드 컴퓨팅 서비스를 제공하여 수익을 창출한다. 2026년 Q3 매출이 전년 동기 대비 168% 급증한 $3.66B를 기록했으며 미이행 수주 잔고는 $132.3B에 달한다. 대규모 자본 지출과 차입 확대로 데이터센터 용량을 빠르게 늘리며 글로벌 AI 인프라 시장을 선도하고 있다.', 'must_happen': ['2028년 Q3까지 $132.3B 수주 잔고 중 36%의 정상적인 매출 전환 달성', '2027년 Q2까지 $8.5B 규모 DDTL 4.0 파실리티 인출 및 데이터센터 가동 완료', 'Meta 및 OpenAI와의 장기 계약 이행을 위한 전력 공급 및 데이터센터 인프라 안정성 확보'], 'breaks_if': ['전력 수급 차질 또는 데이터센터 인도 지연으로 인한 대형 고객사 계약 취소 발생', '이자 비용 급증 및 원금 상환 부담으로 인한 지속적인 순손실 확대 및 유동성 위기', 'NVIDIA GPU 등 핵심 부품 공급망 병목으로 인한 신규 클러스터 구축 스케줄 지연']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $5.1B(전년 대비 +167.9%), 영업이익 $-46.0M(OPM -0.9%), 순이익 $-1.2B.\n영업이익은 FY2025에 적자로 돌아섬.\n영업활동 현금흐름 $3.1B · 보유 현금 $3.1B.'
