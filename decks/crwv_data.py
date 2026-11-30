# -*- coding: utf-8 -*-
"""CRWV 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-11-30 (반영 공시 2026-11-12)
출처 코드
  ANNUAL = 10-K(2026-03-02 제출)
  EARN   = 10-Q 공시(2026-11-12)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-12'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-11-30'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-11-12)',
    'DECK': '10-Q 공시(2026-11-12)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'CRWV', 'name': 'CoreWeave, Inc.', 'exchange': 'Nasdaq',
           'sector': 'AI 클라우드 인프라', 'cik': 1769628}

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
CARRIED_OVER = {'HISTORY.listing_type': '2026-11-09', 'SHARES.note': '2026-11-09', 'TAM.note': '2026-11-09'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '마이크로소프트·오픈에이아이·메타 등 주요 AI 기업 대상 멀티년 Take-or-Pay 계약 기반 AI 클라우드 인프라 제공',
    '누적 잔여계약금액(RPO) $60.7B 규모 확보 (2025년 12월 31일 기준)',
    '전 세계 43개 데이터센터 및 850MW 이상 활성 전력 용량 운용'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2017,
    'listed': 2025,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': 'Michael Intrator, Brian Venturo, Brannin McBee',
    'timeline': [
        ('2017', '회사 설립'),
        ('2020', 'CoreWeave 클라우드 플랫폼 정식 출시'),
        ('2025', 'Weights & Biases, Marimo, OpenPipe, Monolith AI 인수 완료')
    ],
    'employees': [('December 31, 2025', 2189)],
    'employee_src': 'December 31, 2025 공식 집계',
    'chart_annotations': [
        (2025, 3, '1 +340% 변동'),
        (2026, 5, '2 -60% 변동')
    ],
    'note': '급격한 외형 성장을 기록 중이며 2025년 매출 $5.1B를 달성했으나, 대규모 인프라 투자의 선행으로 2025년 $1.2B의 순손실을 기록함. 엔비디아 GB200/GB300 등 최신 하드웨어를 선제적으로 도입하며 AI 클라우드 시장 내 입지를 확대하는 중임. 데이터센터 전력 확보와 공급망 집중도가 높은 구조 속에서 대형 고객사 중심의 매출 집중 리스크를 관리하고 있음. 재무 보고와 관련하여 IT 일반 통제 및 인력 부족 등에 따른 중요한 취약점이 식별되어 개선 작업을 진행 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2025.03→2025.06', "pct": '+340%', "range": '$37.08→$163.06', "reason": 'OpenAI 등과의 대규모 클라우드 계약 및 AI 인프라 투자 확대 덕분'},
    {"no": 2, "dir": 'down', "period": '2026.05→2026.11', "pct": '-60%', "range": '$109.53→$44.15', "reason": '단일 계기 미확인 — AI 공포와 실적 호조 및 숏셀링 혼재'}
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
            'bio': '2017년 공동 창업자이며 현재 최고경영자(CEO), 사장, 이사회 의장을 겸임함. 이전 에너지 및 금융 시장 관련 기업 창업 및 운영 경력 보유.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Sachin Jain', 'COO', ''),
        ('Brannin McBee', 'Chief Development Officer', ''),
        ('Chen Goldberg', 'EVP · Product · Engineering', ''),
        ('Jeff Baker', 'Principal Accounting Officer', ''),
        ('Nitin Agrawal', 'CFO', '')
    ],
    'note': '공동 창업자 3인(Michael Intrator, Brian Venturo, Brannin McBee)이 핵심 경영진으로 참여하고 있으며 다중 등급 주식 구조를 통해 의결권이 집중됨.',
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
         '고밀도 GPU 및 고성능 컴퓨팅 인프라 자원을 다년 계약 또는 온디맨드 형태로 제공함.', None, 0),
        ('Managed Software Services',
         'CoreWeave Mission Control 및 고도화된 오케스트레이션 소프트웨어를 통한 클라우드 관리 서비스 제공함.', None, 0),
        ('Application Software Services',
         '인수 자회사 제품을 포함한 AI 모델 학습, 미세조정, 에이전트 개발용 개발자 도구 및 플랫폼 서비스 제공함.', None, 0)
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
        ('총 매출', '전년 동기 대비 증가', '$3.66B'),
        ('영업이익', '흑자 기조 유지', '$207.0M'),
        ('현금및현금성자산', '기말 잔액', '$4.12B'),
        ('유형자산', '순장부가액', '$56.78B'),
        ('총부채', '만기별 채무 합산', '$87.46B'),
        ('미실행계약잔고(RPO)', '향후 인식 예정 총액', '$132.3B'),
        ('당기순손실', '적자 폭 확대', '$709.0M')
    ],
    'quotes': [
        ('CEO', '당사는 AI 선구자들이 복잡한 AI 인프라를 대규모로 관리하는 데 필요한 자동화와 효율성을 제공하는 최신 클라우드 인프라 기술 기업입니다.', 'The Company is a modern cloud infrastructure technology company that offers the CoreWeave Cloud Platform that consists of proprietary software and cloud services that deliver the automation and efficiency needed to manage complex artificial intelligence ("AI") infrastructure at scale.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 3, 'growth_years': 3, 'competitors': 4, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '10-K가 지목한 동급 경쟁사 1곳 중 시총 2위($24.6B) → 3점', '20%+ 성장 가능 연수': '3년 (2026 +156% · 2027 +107% · 과거 2023~2025 CAGR +373%) → 6점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 4곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 신시장 CAGR.'

INCOME_NOTE = '2023년 $229.0M에서 2025년 $5,131.0M으로 폭발적인 매출 성장 달성. 같은 기간 순손실은 2023년 $-594.0M에서 2025년 $-1,167.0M로 확대되며 대규모 인프라 투자에 따른 마진 압박 심화.'
BALANCE_NOTE = '현금성 자산이 2023년 $217.0M에서 2025년 $3,127.0M로 급증하여 자본 유동성 대폭 개선. AI 인프라 확장을 위한 적극적인 자본 조달 반영.'
CASHFLOW = {
    'note': '영업활동현금흐름이 2023년 $1,833.0M에서 2025년 $3,058.0M로 꾸준히 우상향. 대규모 설비 투자 속에서도 본업의 현금 창출력 강화.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'AI cloud infrastructure 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Yahoo Finance', 5946.84, 2035.0)
    ],
    'note': '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2026년 Q4~', '데이터센터 전력 공급 및 구축 일정 준수 여부 확인', '약속된 MW 용량이 제때 가동되지 않을 경우 고객 계약 이행 지연 및 매출 인식 차질 발생', 'high'),
    ('2027년 Q2', 'DDTL 4.0 시설 인출 약정 기한 도래', '대규모 자금 조달 창구의 유지 및 유동성 확보 여부에 직접적 영향', 'high'),
    ('2028년 Q3~', 'RPO 잔고의 실제 매출 전환 속도 확인', '수주잔고가 계획대로 Top-line 성장으로 이어지는지 검증하는 척도', 'high'),
    ('2026년~', '재무보고 내부통제 중요 결함 시정 여부 확인', '재무제표 신뢰성 제고 및 공신력 회복의 필수 조건', 'mid'),
    ('2026년 11월', '분기 실적발표', 'EPS 컨센서스 $-0.60 (범위 $-0.78~$-0.21) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $13.1B · EPS $-4.74 (애널리스트 24명)', 'high')
]
CHECKPOINT_NOTE = '대규모 인프라 확장을 위한 전력 공급 일정 준수와 RPO의 매출 전환 속도가 핵심 투자논리의 성패를 가름함.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': 'AI 클라우드 인프라', 'chain': ['반도체·부품 제조', '데이터센터 구축', '클라우드 플랫폼', 'AI 모델 학습·추론', '기업·연구소 고객'], 'position': 2, 'spans': [1, 2, 3], 'position_note': '고밀도 GPU 인프라와 AI 전용 오케스트레이션 소프트웨어를 결합한 수직계열화 플랫폼을 통해 대규모 장기 계약 기반의 가격 결정력 확보', 'cycle': '생성형 AI 수요 급증으로 고성능 컴퓨팅 및 데이터센터 전력 용량에 대한 대규모 수주 증가세 지속', 'drivers': ['AI 모델 대형화 추세', '데이터센터 전력 공급 제약', '고성능 GPU 칩 수급']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': 'CoreWeave는 AI 모델 학습 및 추론에 필수적인 고성능 GPU 클라우드 인프라를 구축하고 임대하여 수익을 창출하는 기업이다. 대규모 고객사들과의 장기 계약을 기반으로 데이터센터와 전력 인프라에 공격적인 투자를 단행하며 급격한 외형 성장을 이뤄내고 있다. 다만 과도한 자본적 지출과 대규모 부채 부담을 안고 있어, 향후 수주잔고의 안정적 매출 전환과 차입금 상환 능력이 기업의 가치를 결정짓는 국면이다.', 'must_happen': ['2026년 Q4 데이터센터 전력 공급 마일스톤 달성', '2027년 Q2 DDTL 4.0 시설 활용 대규모 자금 집행 안정화', '2028년 Q3 RPO 36% 이상 계획대로 매출 인식'], 'breaks_if': ['핵심 고객사 수주 계약의 대규모 해지 또는 축소 발생', '데이터센터 전력 확보 및 구축 지연이 2개 분기 이상 지속', '부채 상환 압박으로 인한 유동성 위기 및 추가 자본조달 실패']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $5.1B(전년 대비 +167.9%), 영업이익 $-46.0M(OPM -0.9%), 순이익 $-1.2B.\n영업이익은 FY2025에 적자로 돌아섬.\n영업활동 현금흐름 $3.1B · 보유 현금 $3.1B.'
