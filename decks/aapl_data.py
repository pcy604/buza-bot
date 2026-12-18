# -*- coding: utf-8 -*-
"""AAPL 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-18 (반영 공시 2026-11-03)
출처 코드
  ANNUAL = 10-K(2026-11-03 제출)
  EARN   = 10-K 공시(2026-11-03)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-03'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-18'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-K 공시(2026-11-03)',
    'DECK': '10-K 공시(2026-11-03)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'AAPL', 'name': 'Apple Inc.', 'exchange': 'Nasdaq',
           'sector': '소비자가전·소프트웨어·IT서비스', 'cik': 320193}

# 이 필드는 autogen.py를 다시 돌려도 덮어쓰지 않는다 — 사람이 확인·보정한 값을 지키는
# 장치. 검수하다가 "이 값은 이게 맞다"고 확정한 필드의 경로를 여기 추가하면 된다.
# (경로 형식: 'HISTORY.founded', 'LEADERSHIP.ceo.bio', 'TAM.estimates' …)
# 여기 없어도, 새로 뽑은 값이 비었는데 기존 값이 있으면 기존 값이 자동으로 유지된다.
LOCKED = ['HISTORY.founded', 'HISTORY.founders', 'HISTORY.listed', 'HISTORY.timeline', 'SEGMENTS.by_line', 'SEGMENTS.competitors', 'SEGMENTS.detail']

# 이번 재생성에서 **새로 뽑지 못해 옛 값을 그대로 쓴** 필드와, 그 값이 만들어진 날.
# 비어 있으면 이 파일의 모든 값이 이번 생성분이라는 뜻이다.
# 예전에는 이 정보가 콘솔에만 찍혀서, 파일은 BUILT_AT=오늘 인데 내용의 절반이
# 한 달 전 값인 상태를 아무도 알 수 없었다(러너 실행분은 로그도 안 본다).
# 완전히 새로 뽑고 싶으면: python decks/autogen.py TICKER --fresh
CARRIED_OVER = {'HISTORY.founded': 'LOCKED', 'HISTORY.founders': 'LOCKED', 'HISTORY.listed': 'LOCKED', 'HISTORY.listing_type': '2026-11-17', 'HISTORY.timeline': 'LOCKED', 'LEADERSHIP.ceo.since': '2026-11-17', 'SEGMENTS.competitors': 'LOCKED', 'SHARES.note': '2026-11-17', 'TAM.note': '2026-11-17'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    'iPhone 매출 비중 53.1%($254.1B) 기록.',
    '간접 유통 채널을 통한 매출 비중 60% 차지.',
    '독자 OS 기반 HW·SW·서비스 생태계 운영.'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 1976,
    'listed': 1980,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': '스티브 잡스·스티브 워즈니악·로널드 웨인',
    'timeline': [
        ('1976', '스티브 잡스·스티브 워즈니악·로널드 웨인이 애플 창업', True),
        ('1980', '나스닥 IPO(상장)', True),
        ('1984', '매킨토시(Macintosh) 출시 — 최초의 대중용 GUI 컴퓨터'),
        ('1997', '스티브 잡스 복귀(CEO 취임) — 파산 위기의 회사를 흑자로 전환', True),
        ('2001', '아이팟(iPod)·iTunes 출시 — 디지털 음악 시장 재편'),
        ('2007', '아이폰(iPhone) 출시', True),
        ('2008', 'App Store 출시 — 서드파티 앱 생태계·현 서비스 매출의 토대', True),
        ('2010', '아이패드(iPad) 출시'),
        ('2011', '팀 쿡 CEO 취임(스티브 잡스 별세)', True),
        ('2018', '시가총액 최초 $1조 달성(미국 최초)'),
        ('2024~25', 'EU DMA·미 DOJ 반독점 소송 등 규제 압력 본격화', True)
    ],
    'employees': [('FY2026 10-K (2026년 9월 26일)', 167000)],
    'employee_src': 'FY2026 10-K (2026년 9월 26일) 공식 집계',
    'chart_annotations': [
        (2018, 12, '1 +198% 변동'),
        (2008, 3, '2 -53% 변동')
    ],
    'note': 'FY2026 매출액 $478.8B(+15% YoY), 순이익 $132.2B 달성함. iPhone 18 Pro 등 프리미엄 라인업 호조로 iPhone 매출액이 $254.1B(+21% YoY)를 기록하며 실적 성장을 주도함. 생성형 AI(Siri AI) 및 인프라 구축 투자 확대로 R&D 비용이 $45.8B(+32% YoY)로 증가함. 미국 반독점 소송 및 EU DMA 규제 관련 과징금·사업 모델 변경 압박에 직면해 있음.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2018.12→2020.06', "pct": '+198%', "range": '$43.29→$129.04', "reason": '단일 계기 미확인 — 코로나19로 인한 실적 목표 미달과 아이폰 신제품 출시 및 퀄컴과의 법적 분쟁 종료 등 다양한 요인이 혼재됨'},
    {"no": 2, "dir": 'down', "period": '2008.03→2008.12', "pct": '-53%', "range": '$6.74→$3.19', "reason": '단일 계기 미확인 — 아이폰 출시 리스크, 버그 및 주가 오보 등 악재가 작용함.'}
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
    'ceo': {'name': 'Timothy D Cook', 'role': 'CEO', 'since': 2025,
            'bio': 'FY2026 연차보고서 서명 기준 최고경영자(CEO)임. 이전 상세 이력은 원문에 기재되지 않음.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Jennifer Newstead', 'SVP · GC · 이사회 서기', ''),
        ('Ben Borders', 'Principal Accounting Officer', ''),
        ('Kevan Parekh', 'SVP · CFO', ''),
        ("Deirdre O'brien", 'SVP', ''),
        ('Sabih Khan', 'COO', '')
    ],
    'note': 'Timothy D. Cook이 이사회 집행의장(Executive Chair)으로 이동하고 John Ternus가 신임 CEO로 서명함.',
    'rsu_note': '',
}

SHARES = {
    'note': '2022년 주식 계획 등에 따른 스톡옵션 및 제한적 주식단위(RSU) 발행으로 인한 잠재적 희석 요인 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Americas', 45298.6, 41.4), ('Europe', 29104.9, 26.6), ('Greater China', 18819.7, 17.2), ('Rest of Asia Pacific', 9081.6, 8.3), ('Japan', 7112.1, 6.5)],
    'detail': [
        ('Americas',
         '북미 및 남미 지역 고객 대상 하드웨어 제품 및 서비스 판매 담당함.', 45298.6, 0),
        ('Europe',
         '유럽 국가, 인도, 중동 및 아프리카 지역 대상 하드웨어 및 서비스 공급함.', 29104.9, 0),
        ('Greater China',
         '중국 본토, 홍콩, 대만 지역을 포함하며 iPhone 매출 비중이 상대적으로 높음.', 18819.7, 0),
        ('Rest of Asia Pacific',
         '호주, 뉴질랜드 및 타 아시아 국가를 포함하는 유통 및 판매 부문임.', 9081.6, 0),
        ('Japan',
         '일본 지역 고객 대상 하드웨어 및 서비스 판매 담당함.', 7112.1, 0)
    ],
    'by_geo': [],
    'competitors': ['삼성전자', '샤오미', 'Google(Pixel)', '화웨이'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'FY 2026',
    'kpis': [
        ('매출', '$109.42B', '+16% YoY', 'up'),
        ('영업이익', '$35.70B', '+27% YoY', 'up'),
        ('순이익', '$29.79B', '+27% YoY', 'up'),
        ('영업현금흐름', '$53.92B', '+80% YoY', 'up'),
        ('현금', '$36.30B', '+1% YoY', 'up')
    ],
    'facts': [
        ('연간 총매출', 'Pro 모델 및 서비스 호조 기반 매출', '$478.8B'),
        ('iPhone매출', 'Pro 모델 판매 호조에 따른 순매출', '$254.1B'),
        ('Services매출', '광고 및 클라우드 성장에 힘입은 매출', '$123.3B'),
        ('연간 순이익', '제품 믹스 개선으로 확대한 순이익', '$132.2B'),
        ('연구개발비', 'AI 및 기술 인프라 투자 확대 비용', '$45.8B'),
        ('자사주 매입', '주주환원 프로그램 실행 자사주 매입', '$85.8B'),
        ('영업 현금흐름', '사업 운영활동을 통한 현금 유출입', '$145.1B')
    ],
    'quotes': [
        ('경영진', '핵심 부품인 첨단 반도체, 메모리, 스토리지의 업계 전반적 수급 불균형으로 인해 공급 제약과 비용 상승을 겪고 있습니다.', 'The Company is experiencing supply constraints and rising costs driven by industry-wide supply-demand imbalances for key components, including advanced semiconductors, memory and storage.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 0, 'growth_years': 0, 'competitors': 0, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '동급 경쟁사(시총 0.05~20배) 매칭 0곳 — 순위 비교 불가로 0점', '20%+ 성장 가능 연수': '컨센서스·실적 어디서도 20%+ 성장 근거 없음 → 0점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 0곳 → 0점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 글로벌 탑티어, 성장 가능 연수, 신시장 CAGR.'

INCOME_NOTE = '2023년 매출액 $383.3B 및 순이익 $97.0B로 소폭 둔화되었으나 2026년 매출액 $478.8B, 순이익 $132.2B를 기록하며 강력한 외형 성장과 수익성 회복을 실현함. 2024년 순이익 $93.7B 저점 형성 이후 2025년 $112.0B, 2026년 $132.2B로 연쇄적 이익성장 가속화를 보임.'
BALANCE_NOTE = '보유 현금은 2022년 $23.6B에서 2023년 $30.0B로 증가한 후 2024년 $29.9B 수준을 유지함. 2025년 $35.9B, 2026년 $36.3B로 꾸준히 자산 유동성을 확대하며 재무 안정성을 견지함.'
CASHFLOW = {
    'note': '영업현금흐름은 2022년 $122.2B에서 2023년 $110.5B로 감소했으나 2024년 $118.3B를 거쳐 2026년 $145.1B로 대폭 증가함. 견고한 영업활동을 바탕으로 2026년 압도적인 현금 창출 능력을 증명함.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'consumer electronics 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Yahoo Finance', 1949.0, 2035.0)
    ],
    'note': '기관마다 시장 정의·방법론이 크게 달라 추정치 편차가 흔함 — 참고용. 서비스·웨어러블 등 비스마트폰 매출은 이 TAM에 안 잡힘(별도 시장).' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2027년 Q1', '2027년 주주총회 위임장 설명서 공시', '이사회 구성 및 임원 보수 체계 변동성 확인', 'mid'),
    ('2027년~', 'EU DMA 법안 준수 조사 결과 발표 및 행정조치', '전 세계 매출 최대 10% 벌금 위험 및 수수료 구조 근본적 변경', 'high'),
    ('대법원 판결시', 'Epic Games 반독점 소송 관련 미 대법원 최종 판결', '미국 내 앱스토어 외부링크 결제 수수료 징수 권한 확정 여부', 'high'),
    ('2028년 Q4', 'FASB ASU 2024-03 비용 세분화 공시 기준 채택', '원가 및 판관비 세항 분리 공시를 통한 원가 구조 투명화', 'mid'),
    ('2027년 1월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $2.92 (범위 $2.84~$3.18) 대비 실제치 확인', 'high'),
    ('FY2027', '연간 컨센서스 달성 여부', '매출 $528.7B · EPS $9.43 (애널리스트 40명)', 'high')
]
CHECKPOINT_NOTE = 'Epic Games 미 대법원 판결과 EU DMA 최종 처분 결과가 고마진 서비스 사업부 수익성의 지속 가능성을 결정짓는 핵심 변수임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '소비자 가전 및 IT 서비스', 'chain': ['부품·반도체 수급', '제품 설계·OS 개발', '외주 위탁 조립', '직·간접 유통 채널', '최종 소비자'], 'position': 1, 'spans': [1, 3], 'position_note': '독자 OS 기반 HW/SW 수직계열화로 강력한 가격 결정력을 확보하였으나 제조는 100% 외주에 의존함.', 'cycle': '메모리·선단 반도체 등 핵심 부품의 업계 전반 수급 불균형으로 인한 공급 제약 및 원가 상승 압력 지속 중임.', 'drivers': ['핵심 부품 수급 및 원가', '신제품 출시 주기 및 교체 수요']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': 'Apple은 FY2026 기준 $254.1B 규모의 iPhone 하드웨어 생태계와 $123.3B의 고마진 서비스 수익을 핵심 기반으로 사업을 영위함. 전 제품군에 Siri AI 중심 온디바이스 인공지능을 통합하며 하드웨어 교체 수요 증대를 모색하고 있음. 그러나 메모리 단가 상승 부담과 반독점 규제 당국의 인앱 수수료 제동이 영업이익률 확장을 제약하는 구조임.', 'must_happen': ['2027년 Q1까지 기존 주주환원 프로그램 잔여분 $14.0B 집행 완료', '2027년 연간 Services 매출액 $135.0B 이상 유지', '2027년 Q4 시점 메모리 가격 상승 압력에도 제품 마진율 38.0% 이상 방어'], 'breaks_if': ['미 대법원 상고심 판결로 미국 내 외부링크 결제 수수료 부과 완전 금지 확정', '메모리 및 스토리지 수급 불균형 장기화로 연간 제품 마진율 37.0% 미만 이탈', '미국 DOJ 반독점 소송 패소로 스마트폰 생태계 통제권 제한 명령 발효']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2026 매출 $478.8B(전년 대비 +15.1%), 영업이익 $158.1B(OPM 33.0%), 순이익 $132.2B.\n매출은 최근 3개 회계연도 연속 증가.\n영업활동 현금흐름 $145.1B · 보유 현금 $36.3B.'
