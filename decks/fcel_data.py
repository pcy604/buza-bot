# -*- coding: utf-8 -*-
"""FCEL 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-25 (반영 공시 2026-12-17)
출처 코드
  ANNUAL = 10-K(2026-12-17 제출)
  EARN   = 10-K 공시(2026-12-17)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-12-17'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-25'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-K 공시(2026-12-17)',
    'DECK': '10-K 공시(2026-12-17)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'FCEL', 'name': 'FUELCELL ENERGY INC', 'exchange': 'Nasdaq',
           'sector': '연료전지·청정에너지설비', 'cik': 886128}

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
CARRIED_OVER = {'LEADERSHIP.ceo.bio': '2026-11-24', 'TAM.note': '2026-11-24'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '1.25MW 모듈형 탄산염 연료전지 제조·판매',
    'PPA 기반 전력·REC 판매 및 20년 장기서비스(LTSA)',
    'Fit Energy와 380MW급 구매계약 등 데이터센터 공략'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 1969,
    'listed': 1999,
    'listing_type': 'IPO',
    'listing_date': '1999-06-14',
    'founders': '',
    'timeline': [
        ('1969', 'Energy Research Corporation으로 설립'),
        ('1992', '나스닥 시장 보통주 상장(공모)'),
        ('2016', 'EMTEC(엑손모빌 기술법인)과 탄소포집 공동연구 착수'),
        ('2019', 'EMTEC 라이선스 및 탄소포집 공동개발협약(JDA) 체결'),
        ('2019', 'Jason B. Few 사장 겸 최고경영자 선임'),
        ('2024', '네덜란드 로테르담 탄소포집 파일럿용 모듈 수주($11.6M)'),
        ('2024', '글로벌 구조조정 발표 및 SOFC 발전 사업 중단'),
        ('2025', '인력 22%(122명) 감원 등 추가 구조조정 단행'),
        ('2026', 'Fit Energy와 최대 380MW 데이터센터 전력 공급계약 체결', True),
        ('2026', '토링턴 공장 연간 생산능력 500MW 확장 프로젝트 착수', True)
    ],
    'employees': [('2026년 10월 31일', 484)],
    'employee_src': '2026년 10월 31일 공식 집계',
    'chart_annotations': [
        (2019, 6, '1 +1294% 변동'),
        (2018, 12, '2 -97% 변동')
    ],
    'note': '1997년 이후 연간 흑자를 달성하지 못하며 FY2026 기준 총매출 $151.8M에 매출총손실 $(69.6)M, 제품 부문 원가 초과 및 자산 감액 $42.6M 발생함. 글로벌 구조조정을 통해 고체산화물(SOFC) 발전 사업을 중단하고 핵심 탄산염 플랫폼에 집중하는 중임. AI 데이터센터 및 대규모 분산발전 수요를 흡수하기 위해 코네티컷 토링턴 공장 생산능력을 기존 100MW에서 500MW로 확장 추진 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2019.06→2019.12', "pct": '+1294%', "range": '$5.40→$75.30', "reason": '단일 계기 미확인 — 신임 CEO 선임 및 탄소 포집 프로젝트 발표됨'},
    {"no": 2, "dir": 'down', "period": '2018.12→2019.06', "pct": '-97%', "range": '$198.00→$5.40', "reason": '단일 계기 미확인 — 구원자 없는 유동성 위기 심화 보도됨'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {'AMSC': 'AMERICAN SUPERCONDUCTOR CORP /DE/', 'ASPN': 'ASPEN AEROGELS INC', 'BLDP': 'Ballard Power Systems Inc.'},
    'ciks': {'AMSC': 880807, 'ASPN': 1145986, 'BLDP': 1453015},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Jason Few', 'role': 'CEO', 'since': 2019,
            'bio': '보유 71,648주(2025-12-30 기준)'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Shankar Achanta', 'EVP · Chf. Product · Tech Ofc.', ''),
        ('Amanda Justine Schreiber', '*EVP · GC · · Corp Secy', ''),
        ('Joshua Dolger', '법무총괄 · Corp Sec', ''),
        ('Michael S. Bishop', 'EVP · 재무담당 · CFO', '')
    ],
    'note': '2025~2026년에 걸쳐 CFO(Matthew Latino), 최고법률책임자(Amanda Schreiber), 최고제품기술책임자(Shankar Achanta) 등 C레벨 경영진이 대거 교체되어 사업 재편 및 내부통제 강화 추진 중임.',
    'rsu_note': '',
}

SHARES = {
    'note': '주당 $50의 누적 배당 및 0.0197주 전환권(주당 $50,760 전환가)을 가진 5% Series B 누적 전환 영구우선주가 발행되어 있으며, 청산우선금액은 주당 $1,000임.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Product', 18.0, 54.4), ('Generation', 8.2, 24.9), ('Advanced Technologies', 3.5, 10.7), ('Service agreements', 3.3, 10.0)],
    'detail': [
        ('Product',
         '연료전지 모듈(FuelCell Energy Block) 및 부품 판매, 프로젝트 설비 양도 사업', 18.0, 0),
        ('Generation',
         '자체 보유 발전소에서 PPA 및 전력 판매 요금제를 통해 전력·REC 판매', 8.2, 0),
        ('Advanced Technologies',
         '정부(DOE 등) 및 민간 파트너사(EMTEC 등) 수탁 첨단기술 연구개발 프로젝트', 3.5, 0),
        ('Service agreements',
         '판매 설비 및 PPA 프로젝트 대상 20년 장기 모듈 교체·운영관리(LTSA) 용역', 3.3, 0)
    ],
    'by_geo': [],
    'competitors': ['American Superconductor Corporation', 'Aspen Aerogels, Inc.', 'Ballard Power Systems Inc.', 'Blink Charging Co.', 'Broadwind, Inc.', 'ChargePoint Holdings, Inc.', 'Clean Energy Fuels Corp.', 'Energy Recovery, Inc.', 'Energy Vault Holdings, Inc.', 'Hyliion Holdings Corp.', 'Montauk Renewables, Inc.', 'NuScale Power Corporation', 'Plug Power Inc.', 'Shoals Technologies Group, Inc.', 'Stem, Inc.', 'Tigo Energy, Inc.', 'Vicor Corporation'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'FY 2026',
    'kpis': [
        ('매출', '$33.0M', '-29% YoY', 'dn'),
        ('영업이익', '$-46.7M', '+51% YoY', 'up'),
        ('순이익', '$-44.5M', '+51% YoY', 'up'),
        ('영업현금흐름', '$-33.9M', '+26% YoY', 'up'),
        ('현금', '$638.6M', '+130% YoY', 'up')
    ],
    'facts': [
        ('총 매출액', '전년 동기 대비 감소한 연간 매출 달성', '$151.8M'),
        ('제품 매출', 'GGE 및 CGN 모듈 교체 공급으로 증가', '$82.6M'),
        ('발전 매출', 'Groton 프로젝트 가동 중단 영향으로 감소', '$37.8M'),
        ('매출총손실', 'CEPA 평가손실 및 미배분 고정비 증가로 손실 확대', '$(69.6)M'),
        ('총 부채액', '원금 기준 연결 차입금 및 금융 부채 총액', '$179.9M'),
        ('서비스잔고', '장기 서비스 계약 기반 확정 수주잔고', '$258.4M')
    ],
    'quotes': [
        ('CEO', '우리의 목표는 단순히 증가하는 전력 수요에 참여하는 것이 아니라, 고객이 필요로 하는 장소, 규모 및 속도로 신뢰할 수 있는 전력을 제공하는 과제를 해결하는 것입니다.', 'Our objective is therefore not simply to participate in meeting increasing electricity demand, but to help address the challenge of delivering reliable power at the locations, scale and speed customers require.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 5, 'growth_years': 2, 'competitors': 17, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '10-K가 지목한 동급 경쟁사 3곳 중 시총 2위($0.5B) → 5점', '20%+ 성장 가능 연수': '2년 (2027 +37% · 2028 +83%) → 4점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 17곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 신시장 CAGR.'

INCOME_NOTE = '매출은 2022년 $130.5M에서 2024년 $112.1M까지 감소 후 2025년 $158.2M로 반등했으나 2026년 $151.8M로 소폭 둔화됨. 5개년 연속 순손실이 지속되며 2026년 -$196.9M로 손실 폭이 확대되는 등 구조적 수익성 개선 부재함.'
BALANCE_NOTE = '보유 현금은 2022년 $458.1M에서 지속 감소해 2024년 $148.1M까지 축소되었으나 2026년 $638.6M로 급증함. 영업적자 누적 환경에서 2025~2026년 유상증자 등 외부 조달을 통한 유동성 확보가 이뤄진 것으로 판단됨.'
CASHFLOW = {
    'note': '영업현금흐름은 2022년 -$112.2M에서 2024년 -$152.9M까지 유출 폭이 확대된 후 2026년 -$103.4M로 소폭 개선됨. 본업을 통한 현금 창출력 결여로 영업활동 적자가 지속되는 중임.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'fuel cell systems 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('IDTechEx', 11.0, 2037.0),
        ('SNS Insider', 6.4, 2035.0)
    ],
    'note': '국제에너지기구(IEA)에 따르면 AI 및 클라우드 연산 수요 급증으로 인해 글로벌 데이터센터 전력 수요가 2030년까지 약 945TWh로 2배 이상 확대될 것으로 전망됨.' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2026년 12월', 'Torrington 공장 연간 생산 능력 100MW 달성', '생산율 향상을 통한 단위당 제조 고정비 절감 및 마진 개선의 초기 지표임', 'high'),
    ('2026년 12월', 'EMTEC과의 탄소포집 공동개발계약(JDA) 조기 종료 여부 확정', 'ExxonMobil과의 기술 개발 연속성 및 탄소포집 사업화 파트너십 구조에 변화를 가져옴', 'high'),
    ('2027년 3월~', 'Groton 프로젝트 대출 기관과의 커버리지 비율 유예 연장 합의', '유예 실패 시 프로젝트 대출 기한이익 상실(Default) 및 조기 상환 리스크가 발생함', 'high'),
    ('2026년~', 'Fit Energy 380MW 공급 계약 및 Texas 75MW 용량예약의 확정 매출 전환', '데이터센터 온사이트 전력 수주가 실제 실적으로 집계되는지 검증 가능함', 'high'),
    ('2027년 3월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $-0.43 (범위 $-0.46~$-0.38) 대비 실제치 확인', 'high'),
    ('FY2027', '연간 컨센서스 달성 여부', '매출 $207.9M · EPS $-1.52 (애널리스트 4명)', 'high')
]
CHECKPOINT_NOTE = 'Torrington 공장의 500MW 캡파 확장 및 데이터센터향 용량예약계약의 실제 제품 인도 전환 여부가 고정비 배분 개선과 구조적 턴어라운드의 핵심 투자 논리임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '정치형 연료전지 발전설비', 'chain': ['원소재·부품조달', '연료전지스택제조', '시스템EPC조립', '발전운용·전력판매', '유지보수·LTSA'], 'position': 1, 'spans': [1, 2, 3, 4], 'position_note': '자체 특허 탄산염 연료전지 스택 및 모듈(FuelCell Energy Block) 직접 제조로 기술 차별화 및 수직계열화 구축, 밸런스오브플랜트(BOP)는 외주 조달하여 시스템 조립 및 직접 운영·유지보수까지 수행함', 'cycle': 'AI·데이터센터 급증으로 분산 전력 수요는 구조적 증가세이나, 청정에너지 투자 지연 및 고금리로 프로젝트 파이낸싱 비용 상승과 단기 수주 전환 지연 발생 중', 'drivers': ['AI 데이터센터 전력 수요', '정부 세제 혜택(미국 ITC·Section 45Q)', '천연가스 등 원료 가격 및 금리']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': 'FuelCell Energy는 1.25MW 모듈형 연료전지 시스템을 공급하고 장기 서비스 및 전력 판매로 수익을 창출하는 기업임. 최근 AI 데이터센터의 전력 수요 급증에 맞춰 Texas 75MW 용량예약계약 등 온사이트 전력 시장 진입을 추진하고 있음. 2026년 연간 $(69.6)M의 매출총손실을 기록한 만큼, Torrington 공장 가동률을 올려 고정비를 흡수하는 것이 수익성 회복의 핵심임.', 'must_happen': ['2026년 Q4 내 Torrington 공장 연간 생산율 100MW 달성 성공', '2027년 Q1 내 Groton 프로젝트 대출 기관 유예 연장 합의 완료', '2027년 Q4까지 Fit Energy 공급 계약 중 initial 30MW 제품 인도 완료'], 'breaks_if': ['Fit Energy 대상 380MW 공급 계약 해지 또는 이행 파기', 'Torrington 공장 500MW 증설 투자 계획 철회 공시 발생', 'Groton 프로젝트 대출 디폴트 발생으로 인한 채무 조기 상환 청구']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2026 매출 $151.8M(전년 대비 -4.0%), 영업이익 $-202.0M(OPM -133.0%), 순이익 $-196.9M.\n영업활동 현금흐름 $-103.4M · 보유 현금 $638.6M.'
