# -*- coding: utf-8 -*-
"""DELL 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-28 (반영 공시 2026-12-08)
출처 코드
  ANNUAL = 10-K(2026-03-16 제출)
  EARN   = 10-Q 공시(2026-12-08)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-12-08'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-28'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-12-08)',
    'DECK': '10-Q 공시(2026-12-08)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'DELL', 'name': 'Dell Technologies Inc.', 'exchange': 'NYSE',
           'sector': 'IT인프라·AI서버·PC솔루션', 'cik': 1571996}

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
CARRIED_OVER = {'HISTORY.listing_type': '2026-11-27', 'LEADERSHIP.people': '2026-11-27', 'LEADERSHIP.rsu_note': '2026-11-27', 'SEGMENTS.competitors': '2026-11-27', 'TAM.note': '2026-11-27'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    'FY26 매출 $113.5B 기록, 서버·스토리지 ISG 매출 $60.8B 달성',
    '상업용·소비자 PC 사업(CSG)에서 매출 $51.0B 창출',
    '전 세계 170개국 이상에서 직접 영업 및 채널망 운영'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 1984,
    'listed': 2016,
    'listing_type': '직상장',
    'listing_date': '',
    'founders': 'Michael S. Dell',
    'timeline': [
        ('1984', 'Michael S. Dell이 Dell Inc. 설립', True),
        ('2016', 'EMC Corporation 인수 합병 완료', True),
        ('2023', 'Broadcom의 VMware 인수 후 파트너십 구조 변경 및 독립 리셀 종료'),
        ('2025', '보안 자회사 Secureworks를 Sophos에 매각 완료', True),
        ('2026', 'FY26 매출 $113.5B 달성 및 AI 서버 매출 $24.7B 기록')
    ],
    'employees': [('FY2026 10-K', 97000)],
    'employee_src': 'FY2026 10-K 공식 집계',
    'chart_annotations': [
        (2026, 1, '1 +277% 변동'),
        (2026, 9, '2 -39% 변동')
    ],
    'note': 'FY26 매출 $113.5B(+19% YoY), 영업이익 $8.1B(+31% YoY)를 기록하며 강한 실적 반등을 이룸.\nAI 최적화 서버 매출이 $24.7B(+166% YoY)로 급증하며 데이터·AI 인프라 중심의 사업 구조 전환이 가속화됨.\nSecureworks 매각 및 VMware 리셀 계약 종료 등 비핵심 사업 정리를 통해 핵심 인프라 사업 집중에 나섬.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2026.01→2026.06', "pct": '+277%', "range": '$114.44→$431.46', "reason": 'AI 가속화에 따른 실적 및 가이던스 상향, 대형 국방 계약 수주가 상승을 견인함.'},
    {"no": 2, "dir": 'down', "period": '2026.09→2026.11', "pct": '-39%', "range": '$537.95→$328.40', "reason": '단일 계기 미확인 — 바클레이즈의 투자의견 하향 및 고평가 우려 제기됨.'}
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
    'ceo': {'name': 'Michael S. Dell', 'role': 'CEO', 'since': 1984,
            'bio': '1984년 회사 설립 후 CEO 및 이사회 의장 역임 중. 2004년부터 2007년까지 일시적으로 CEO직에서 물러났으나 복귀 후 현재까지 그룹 전반의 전략적 경영 및 중장기 비전 수립을 총괄함.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('David W. Dorman', '이사', '센터뷰 캐피털 파트너'),
        ('Egon Durban', '이사', '실버레이크 공동 CEO'),
        ('David Grain', '이사', '그레인 매니지먼트 CEO'),
        ('William D. Green', '이사', '前 액센츄어 회장'),
        ('Ellen J. Kullman', '선임 독립이사', '카본 이사회 의장')
    ],
    'note': '창업자 Michael Dell과 Silver Lake가 Class A/B 의결권 주식을 통해 총 의결권의 91.7%를 지배하는 지배기업(Controlled Company) 구조임.',
    'rsu_note': '주식보상은 성과 조건에 따라 최고 수준 달성 시 가치가 산정됩니다. 구체적인 성과 목표(매출, 시총 등) 및 가중치, 기간에 대한 명시는 없습니다. 표준 시간 베스팅 외의 추가적인 성과 조건에 대한 구체적인 정보가 부족합니다.',
}

SHARES = {
    'note': 'Class A 및 Class B 주식이 Class C 보통주로 1:1 전환 가능한 구조이며, 주식보상 플랜에 따라 약 22.0M주의 미집행 옵션·RSU와 45.0M주의 추가 발행 가능 주식이 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Infrastructure Solutions Group (ISG)', 29446.2, 53.6), ('Client Solutions Group (CSG)', 24666.7, 44.9)],
    'detail': [
        ('Infrastructure Solutions Group (ISG)',
         'AI 최적화 서버, 전통 서버 및 네트워킹, 스토리지 솔루션을 개발 및 공급함.', 29446.2, 0),
        ('Client Solutions Group (CSG)',
         '상업용 및 소비자용 데스크톱, 노트북, 워크스테이션, 디스플레이 및 주변기기를 공급함.', 24666.7, 0)
    ],
    'by_geo': [],
    'competitors': ['HP Inc.', 'Lenovo Group Limited', 'Apple Inc.', 'Microsoft Corporation', 'Amazon Web Services, Inc.', 'Google Cloud', 'International Business Machines Corporation', 'Hewlett Packard Enterprise Company', 'NetApp, Inc.', 'Pure Storage, Inc.', 'Hitachi, Ltd.'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 FY2027',
    'kpis': [
        ('매출', '$54.94B', '+103% YoY', 'up'),
        ('영업이익', '$7.44B', '+251% YoY', 'up'),
        ('순이익', '$5.67B', '+266% YoY', 'up'),
        ('영업현금흐름', '$4.08B', '+46% YoY', 'up'),
        ('현금', '$13.55B', '+42% YoY', 'up')
    ],
    'facts': [
        ('총 매출', '인프라 솔루션 부문 성장에 따른 분기 순매출', '$54.9B'),
        ('순이익', '영업이익 대폭 확대에 따른 당기순이익', '$5.7B'),
        ('ISG 매출', 'AI 및 데이터센터 인프라 호조로 증가한 매출', '$42.0B'),
        ('AI서버 매출', '고성능 AI 모델 수주 급증 기반 서버 매출', '$22.0B'),
        ('CSG 매출', '상업용 기기 수요 중심으로 성장한 클라이언트 매출', '$12.9B'),
        ('영업활동CF', '매출 성장과 수익성 개선에 따른 영업현금흐름', '$4.5B'),
        ('자사주매입', '이사회 승인을 통해 추가된 자사주 매입 한도', '$25.0B')
    ],
    'quotes': [
        ('경영진', '우리의 비전은 가장 필수적인 기술 파트너가 되는 것입니다. 우리는 우리의 강점을 활용해 리더십 지위를 확장하고 새로운 성장을 포착하는 전략을 실행함으로써 이 비전을 실현하고자 합니다.', 'Our vision is to become the most essential technology partner. We intend to realize our vision by executing our strategy of leveraging our strengths to extend our leadership positions and capture new growth.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 0, 'growth_years': 2, 'competitors': 0, 'governance': 5, 'market_cagr': 23.8}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '동급 경쟁사(시총 0.05~20배) 매칭 0곳 — 순위 비교 불가로 0점', '20%+ 성장 가능 연수': '2년 (2027 +79% · 2028 +22%) → 4점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 0곳 → 0점', '지배구조 개편': '델라웨어에서 텍사스로 법인 이전 추진 → 5점', 'New Market CAGR': '시장조사기관 헤드라인 기준 시장 CAGR 23.8% → 12점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 글로벌 탑티어.'

INCOME_NOTE = '매출은 2024년 $88.4B까지 둔화된 후 반등하여 2026년 $113.5B로 사상 최대치를 기록함. 순이익 역시 2023년 $2.4B로 저점을 형성한 이후 꾸준히 회복세를 보이며 2026년 $5.9B를 달성함. PC 및 서버 수요 사이클에 따른 실적 변동성을 극복하고 외형 성장과 수익성 개선을 동시에 견인 중.'
BALANCE_NOTE = '보유 현금은 2022년 $9.5B에서 2025년 $3.6B까지 지속 감소세를 보이며 유동성 압박을 받았음. 그러나 2026년 호실적에 힘입어 현금성 자산이 $11.5B로 급증하며 재무 안전성을 대폭 확충함.'
CASHFLOW = {
    'note': '영업현금흐름은 2023년 $3.6B, 2025년 $4.5B로 급감하는 등 연도별 변동폭이 크게 나타남. 다만 2026년에는 $11.2B의 강력한 현금창출력을 회복하며 순이익($5.9B)을 대폭 상회하는 양질의 현금 유입을 달성함.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'IT infrastructure 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Coherent Market Insights', 465.0, 2033.0),
        ('IDC', 521.0, 2026.0),
        ("Dell'Oro Group", 80.0, 2030.0),
        ('SNS Insider', 936.6, 2035.0)
    ],
    'note': '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2027년 Q4', '핵심 부품 원가 인플레이션 및 공급 제약 지속 여부', '메모리 부품 가격 상승 지속 시 ISG 총마진율 압박으로 전체 수익성 저하 위험', 'high'),
    ('2027년 7월', 'DFS 자산 기반 파이낸싱 시설 차환 조치', '차환 실패 시 고객 맞춤형 금융 제공 제약으로 대형 AI 서버 수주 경쟁력 약화', 'mid'),
    ('2027년~', 'IRS 2018-2019 회계연도 이의신청(Appeals) 절차 최종 결과', '불리한 조정 확정 시 미인식 타당 세무 부채 유출로 현금 흐름 및 순이익 타격', 'mid'),
    ('2031년 6월', '$6.0B 신규 무담보 회전신용공여 만기 도래', '단기 사채 유동성 백스탑 차질 및 자금 조달 비용 증가 여부', 'mid'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $8.58 (범위 $8.40~$10.03) 대비 실제치 확인', 'high'),
    ('FY2027', '연간 컨센서스 달성 여부', '매출 $202.8B · EPS $29.87 (애널리스트 27명)', 'high')
]
CHECKPOINT_NOTE = 'AI 서버 중심의 강력한 매출 성장세 속에서 부품 인플레이션에 따른 마진 압박 제어 여부가 실적 방어의 핵심 요소임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': 'IT 인프라 및 컴퓨팅', 'chain': ['부품·반도체 조달', '서버·PC 제조', '채널·직접 유통', 'IT 솔루션 구축', '유지보수·금융'], 'position': 1, 'spans': [1, 2, 3, 4], 'position_note': '글로벌 대규모 공급망과 직접 영업망을 바탕으로 서버, 스토리지, PC 제품 제조 및 통합 IT 솔루션 공급을 주도함.', 'cycle': 'AI 서버 수요 증가로 수주 잔고가 확대되고 전통 서버 및 상업용 PC 교체 주기 회복이 지속되는 성장 국면임.', 'drivers': ['AI 전용 서버 투자 수요', '기업용 PC 교체 주기', '핵심 부품 수급 및 가격 변동']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': '델 테크놀로지스는 서버, 저장장치 등 기업용 인프라(ISG)와 PC, 모니터 등 클라이언트 기기(CSG)를 판매하여 수익을 창출함. 최근 AI 모델 학습 및 추론용 서버 수요가 급증하며 ISG 분기 매출이 $42.0B으로 크게 증가함. 파이낸싱 솔루션(DFS)과 대규모 자사주 매입을 결합하여 데이터 센터 전환 수요를 흡수하고 주주 가치를 제고함.', 'must_happen': ['AI 최적화 서버 중심의 ISG 부문 매출 성장세 유지', '부품 인플레이션 환경 속 Pricing 파워를 통한 총마진율 사수', '잉여현금흐름 기반의 지속적인 자사주 매입 및 주주 환원 이행'], 'breaks_if': ['AI 서버 백로그 소진 후 신규 수주 잔고 감소세 전환', '메모리 등 핵심 부품 원가 급등으로 ISG 영업마진율 하락', '상업용 PC(CSG) 수요 회복 지연으로 클라이언트 부문 역성장']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2026 매출 $113.5B(전년 대비 +18.8%), 영업이익 $8.1B(OPM 7.2%), 순이익 $5.9B.\n영업이익은 FY2020에 흑자로 전환됨.\n영업활동 현금흐름 $11.2B · 보유 현금 $11.5B.'
