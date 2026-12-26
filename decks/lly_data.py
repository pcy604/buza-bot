# -*- coding: utf-8 -*-
"""LLY 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-26 (반영 공시 2026-10-29)
출처 코드
  ANNUAL = 10-K(2026-02-12 제출)
  EARN   = 10-Q 공시(2026-10-29)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-10-29'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-26'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-10-29)',
    'DECK': '10-Q 공시(2026-10-29)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'LLY', 'name': 'ELI LILLY & Co', 'exchange': 'NYSE',
           'sector': '의약품·바이오', 'cik': 59478}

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
CARRIED_OVER = {'LEADERSHIP.ceo.bio': '2026-12-04', 'SEGMENTS.competitors': '2026-12-04', 'SHARES.note': '2026-12-04'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '인간용 의약품 단일 부문에서 Mounjaro, Zepbound 등을 제조·판매함',
    '2025년 기준 Mounjaro와 Zepbound가 전체 매출의 56%를 차지함',
    '90여 개국에 제품을 판매하며 미국의 3대 도매상을 통해 유통됨'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 1901,
    'listed': 1984,
    'listing_type': '',
    'listing_date': '',
    'founders': 'Colonel Eli Lilly',
    'timeline': [
        ('1876', '콜로넬 엘라이 릴리가 인디애나폴리스에서 의약품 제조 사업 창업'),
        ('1901', '인디애나주 법인으로 공식 설립')
    ],
    'employees': [('FY2025 10-K', 50000)],
    'employee_src': 'FY2025 10-K 공식 집계',
    'chart_annotations': [
        (2022, 12, '1 +208% 변동'),
        (2007, 6, '2 -49% 변동')
    ],
    'note': '1901년 인디애나주에서 설립된 이후 인간용 의약품 개발 및 상용화에 주력해 옴. 최근 Mounjaro와 Zepbound 등 대사질환 치료제 판매 급증으로 2025년 매출 $65.179B, 순이익 $20.640B를 기록함. 대규모 제조 시설 확장과 파이프라인 투자를 지속하고 있음.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2022.12→2024.06', "pct": '+208%', "range": '$311.22→$960.02', "reason": 'R&D 혁신 성공과 체중감량 치료제 등 신약의 엄청난 수요 덕분.'},
    {"no": 2, "dir": 'down', "period": '2007.06→2008.12', "pct": '-49%', "range": '$57.35→$29.38', "reason": '단일 계기 미확인 — 지프렉사·바이에타 안전성 우려 및 인슐린 개발 부진 부각됨.'}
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
    'ceo': {'name': 'David A Ricks', 'role': 'CEO', 'since': 2017,
            'bio': '보유 555,278주(2026-11-03 기준)'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Patrik Jonsson', "EVP · 사장 · LLY Int'l", ''),
        ('Daniel Skovronsky', 'EVP · CS · PO · Pres. LRL', ''),
        ('Anat Hakim', 'EVP · GC · 이사회 서기', ''),
        ('Lucas Montarce', 'EVP · CFO', ''),
        ('Edgardo Hernandez', 'EVP · Pres. · Mfg. Operations', '')
    ],
    'note': '글로벌 사업 부문별 전문 경영인 체제를 구축하고 있음.',
    'rsu_note': '',
}

SHARES = {
    'note': '연차보고서에서 전환사채·워런트 등 별도 희석요인은 확인되지 않음',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Human Pharmaceutical Products', 244.0, 1.0)],
    'detail': [
        ('Human Pharmaceutical Products',
         '인간용 의약품의 발견, 개발, 제조 및 마케팅', 244.0, 0)
    ],
    'by_geo': [],
    'competitors': ['AbbVie Inc.', 'Amgen Inc.', 'AstraZeneca PLC', 'Bristol-Myers Squibb Company', 'Gilead Sciences Inc.', 'GlaxoSmithKline plc', 'Johnson & Johnson', 'Merck & Co., Inc.', 'Novartis AG', 'Pfizer Inc.', 'Roche Holding AG', 'Sanofi S.A.'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$24.40B', '+39% YoY', 'up'),
        ('순이익', '$6.45B', '+16% YoY', 'up'),
        ('영업현금흐름', '$5.33B', '+220% YoY', 'up'),
        ('현금', '$4.88B', '-50% YoY', 'dn')
    ],
    'facts': [
        ('총매출', '글로벌 수요 확대로 전년동기대비 39% 증가', '$24.4B'),
        ('순이익', '매출총이익 개선 반영 분기 순이익 달성', '$6.5B'),
        ('마운자로', '해외 및 미국 수요 급증으로 분기 매출 견인', '$10.7B'),
        ('젭바운드', '미국 비만 시장 중심 고성장 지속', '$5.4B'),
        ('연구개발비', '초기 및 후기 임상 파이프라인 투자 확대', '$4.2B'),
        ('IPR&D', 'AtaiBeckley 및 Curevo 인수로 무형자산 비용 처리', '$4.2B'),
        ('영업현금흐름', '9개월 누적 기준 현금창출능력 지속', '$27.4B'),
        ('총차입금', '대규모 M&A 및 생산시설 확충용 회사채 발행 잔액', '$49.5B')
    ],
    'quotes': [
        ('경영진', '우리의 목적은 돌봄과 발견을 결합해 전 세계 사람들의 삶을 개선하는 치료제를 만드는 데 있으며, 장기적인 성공은 혁신 신약을 지속적으로 연구하고 개발하는 역량에 달려 있습니다.', 'Our purpose is to unite caring with discovery to create medicines that make life better for people around the world. Our long-term success is significantly dependent on our ability to research and develop innovative medicines.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 0, 'growth_years': 2, 'competitors': 0, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '동급 경쟁사(시총 0.05~20배) 매칭 0곳 — 순위 비교 불가로 0점', '20%+ 성장 가능 연수': '2년 (2026 +41% · 과거 2023~2025 CAGR +38%) → 4점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 0곳 → 0점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 글로벌 탑티어, 신시장 CAGR.'

INCOME_NOTE = '2021년 $28.3B에서 2025년 $65.2B로 가파른 매출 성장 시현. 2023년 순이익은 $5.2B로 일시적 둔화되었으나 2025년 $20.6B로 급증하며 수익성 대폭 개선.'
BALANCE_NOTE = '현금성 자산은 2022년 $2.1B로 저점을 기록한 이후 꾸준히 유입되어 2025년 $7.3B 수준으로 확대. 자본 건전성과 유동성 지표의 점진적 강화 추세.'
CASHFLOW = {
    'note': '영업활동현금흐름은 2023년 $4.2B로 주춤했으나 2025년 $16.8B까지 대폭 확대. 핵심 제품군 판매 호조에 따른 현금 창출력 강화 확인.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'pharmaceuticals 시장',
    'estimates': [],  # ⚠️ 자동생성: 뉴스 검색에서도 명확한 시장규모 숫자를 못 찾음
    'note': '' or '',

}

CHECKPOINTS = [
    ('2026년 12월', 'Q4 주당 $1.73 분기 배당금 지급(총 $1.5B 규모)', 'M&A 지출 확대 국면에서도 주주환원 정책의 일관성 및 재무 안정성 입증 기준선', 'mid'),
    ('승인 결정시', '경구용 GLP-1 오르포글리프론(Foundayo) 미국·일본 당뇨 적응증 허가', '주사제 공급 병목 극복 및 환자 복약 편의성 제고를 통한 인크레틴 시장 지배력 확대', 'high'),
    ('2027년 12월', '메디케어 GLP-1 브릿지 프로그램 종료 및 장기 보험 적용 전환 협상', '미국 공공보험 내 비만 치료제 정규 등재 무산 시 가격 하방 압력 및 볼륨 성장 둔화', 'high'),
    ('2028년 1월~', '인플레이션 감축법(IRA) 정부 약가 인하 트룰리시티·버제니오 적용 개시', '성숙기 주력 품목의 약가 강제 인하로 기존 캐시카우 매출 및 이익 마진 훼손 우려', 'high'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $11.26 (범위 $10.82~$12.42) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $91.8B · EPS $35.63 (애널리스트 28명)', 'high')
]
CHECKPOINT_NOTE = '오르포글리프론(Foundayo)의 글로벌 적응증 확장 승인과 미국 메디케어 공공보험 정규 등재 여부가 중장기 인크레틴 지배력 유지의 핵심 축임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '제약·바이오', 'chain': ['기초 연구·발굴', '임상 개발', '의약품 제조', '마케팅·유통'], 'position': 3, 'spans': [0, 1, 2, 3], 'position_note': '전 세계 의약품 직접 제조 및 유통을 담당하며 매출을 창출함', 'cycle': '당뇨·비만 치료제 등 주요 제품군에 대한 높은 전 세계 수요가 지속되고 있음', 'drivers': ['R&D 파이프라인 성과', '특허 보호 기간', '글로벌 규제 기관 승인']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': '마운자로와 젭바운드를 필두로 한 인크레틴 포트폴리오가 전체 매출의 66%를 차지하며 성장을 견인하고 있습니다. 중국 NRDL 등재 및 미국 시장 약가 인하 압박 속에서도 처방 물량이 53% 급증하며 외형 성장을 지속하고 있습니다. 이제 막 출시된 경구용 제형 오르포글리프론의 적응증 확대와 대규모 생산설비 투자를 통해 주사제 생산 제약을 뚫어내려 하고 있습니다.', 'must_happen': ['경구용 인크레틴 오르포글리프론의 미국 및 일본 제2형 당뇨 치료제 품목 허가 획득', '2027년 말 메디케어 GLP-1 브릿지 프로그램 이후 정규 급여 체계 편입 합의 도출', '레타트루티드(Retatrutide) 비만 및 제2형 당뇨 3상 성공에 기반한 글로벌 규제 당국 신약 승인 신청'], 'breaks_if': ['마운자로 및 젭바운드 대상 ANDA 특허 침해 소송에서 제네릭 진입 방어 실패', '인크레틴 의약품 관련 위장관 장애 및 NAION 연루 집단소송에 따른 대규모 배상 판결', 'IRA 및 각국 정부의 약가 인하 정책 누적으로 분기 매출총이익률 80% 하회']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $65.2B(전년 대비 +44.7%), 순이익 $20.6B.\n순이익은 FY2018에 흑자로 전환됨.\n영업활동 현금흐름 $16.8B · 보유 현금 $7.3B.'
