# -*- coding: utf-8 -*-
"""ABCL 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-16 (반영 공시 2026-11-09)
출처 코드
  ANNUAL = 10-K(2026-02-24 제출)
  EARN   = 10-Q 공시(2026-11-09)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-09'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-16'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-11-09)',
    'DECK': '10-Q 공시(2026-11-09)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'ABCL', 'name': 'AbCellera Biologics Inc.', 'exchange': 'Nasdaq',
           'sector': '항체치료제 개발·플랫폼', 'cik': 1703057}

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
CARRIED_OVER = {'HISTORY.founded': '2026-11-12', 'HISTORY.listing_type': '2026-11-12', 'LEADERSHIP.ceo.since': '2026-11-12'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    'ABCL635·575 등 자체 항체 파이프라인 임상 개발',
    '104개 파트너십 수주 및 19개 임상 진입 분자 배출',
    '약 $700.0M 유동성으로 임상 및 GMP 생산 수행'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2012,
    'listed': 2020,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': 'Carl Hansen',
    'timeline': [
        ('2013년', 'UBC와 미세유체 세포 배양 및 항체 스크리닝 특허 독점 라이선스 계약 체결'),
        ('2017년', 'Lineage 인수 통해 면역 시퀀싱 및 데이터 분석 기술 확보'),
        ('2020년', 'COVID-19 치료용 항체 발굴 및 캐나다 정부 자금 수령'),
        ('2020년', 'Trianni 및 Dualogics(OrthoMab) 플랫폼 인수'),
        ('2021년', 'TetraGenetics 인수 통해 GPCR 및 이온채널 타깃 역량 강화'),
        ('2023년', '캐나다 정부 자금 확보 및 자체 파이프라인 개발 전략 전환', True),
        ('2025년', '자체 항체 ABCL635·ABCL575 임상 진입 및 GMP 임상 생산시설 완공', True)
    ],
    'employees': [('2025년 12월 31일', 562)],
    'employee_src': '2025년 12월 31일 공식 집계',
    'chart_annotations': [
        (2026, 3, '1 +290% 변동'),
        (2021, 1, '2 -71% 변동')
    ],
    'note': '약 15년간 $1.0B 이상을 투자하여 표적 발굴부터 임상 생산까지 수직계열화된 항체 플랫폼을 구축함. 2023년부터 파트너십 중심에서 자체 파이프라인 개발로 전략을 전환하여 2025년 ABCL635 및 ABCL575의 임상 진입을 달성함. 104개 파트너 프로그램 중 19개 분자가 임상에 진입하여 장기 로열티 자산을 확보함. 2025년 말 기준 약 $700.0M의 유동성을 바탕으로 향후 3년 이상의 운용 자금을 확보함.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2026.03→2026.09', "pct": '+290%', "range": '$3.52→$13.74', "reason": 'ABCL635 임상 2상 긍정적 결과 발표 및 버텍스 파트너십 기대감'},
    {"no": 2, "dir": 'down', "period": '2021.01→2021.07', "pct": '-71%', "range": '$52.83→$15.17', "reason": '단일 계기 미확인 — 생산 시설 확장 및 호실적 발표만 확인됨'}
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
    'ceo': {'name': 'Carl L. G. Hansen', 'role': 'CEO', 'since': 2012,
            'bio': 'UBC 교수 출신으로 AbCellera의 미세유체학 및 항체 발굴 기술 개발을 주도함. 회사의 기술 플랫폼 구축 및 자체 파이프라인 전환 전략을 총괄함.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Andrew Booth', 'CFO', ''),
        ('Tryn Stimart', 'CLO', ''),
        ('Veronique Lecault', 'CTO', '')
    ],
    'note': '창업자, 경영진 및 임직원이 회사 지분의 상당 부분을 보유하여 주주와 이해관계가 일치됨.',
    'rsu_note': '',
}

SHARES = {
    'note': '임직원 주식보상(옵션 및 RSU) 및 향후 추가 자금 조달 시 주식/전환사채 발행에 따른 희석 가능성 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('항체 의약품 발굴 및 개발', None, None)],
    'detail': [
        ('항체 의약품 발굴 및 개발',
         '수직계열화된 플랫폼을 활용한 자체 임상 파이프라인 개발 및 파트너십 연구 수행', None, 0)
    ],
    'by_geo': [],
    'competitors': ['Astellas Pharma Inc.', 'Bayer AG', 'Regeneron Pharmaceuticals', 'Sanofi', 'Lilly', 'AbbVie Inc.', 'Pfizer Inc.', 'Kyowa Kirin Co., Ltd.', 'Apogee Therapeutics, Inc.', 'Bristol-Myers Squibb Company'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$10.6M', '+19% YoY', 'up'),
        ('영업이익', '$-53.3M', '+30% YoY', 'up'),
        ('순이익', '$-40.8M', '+29% YoY', 'up'),
        ('영업현금흐름', '$-33.5M', '-190% YoY', 'dn'),
        ('현금', '$163.8M', '+97% YoY', 'up')
    ],
    'facts': [
        ('총 매출액', '연구 수수료 유입 기반 분기 매출', '$10.6M'),
        ('분기 순손실', '전년 동기 대비 손실 규모 축소', '$40.8M'),
        ('현금성자산', '현금 및 단기 유가증권 보유액', '$764.4M'),
        ('연구개발비', '자체 파이프라인 임상 집행 비용', '$43.5M'),
        ('공모 순유입', '보통주 및 사전펀딩 워런트 발행액', '$188.8M'),
        ('파트너선급금', 'Jazz 및 Vertex 계약 수령액', '$84.0M')
    ],
    'quotes': [
        ('경영진', '대규모 플랫폼 투자가 마무리됨에 따라 투자 현금 유출이 줄어들고, 역량 구축에서 자체 파이프라인 실행으로 자본 배치를 전환할 것입니다.', 'With the completion of these large platform investments, we expect a reduction in investing cash outflows, shifting our capital allocation from building capabilities to using them as we execute our strategy of building on our internal pipeline.'),
        ('경영진', '보유 현금, 유가증권 및 정부 지원금을 바탕으로 향후 최소 36개월 이상의 운전자금과 자본 지출을 충당할 수 있을 것으로 믿습니다.', 'We believe that our available liquidity from existing total cash balances, marketable securities, and government contributions, will be sufficient to meet our working capital and capital expenditures over at least the next 36 months.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 0, 'growth_years': 1, 'competitors': 10, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '동급 경쟁사(시총 0.05~20배) 매칭 0곳 — 순위 비교 불가로 0점', '20%+ 성장 가능 연수': '1년 (과거 2023~2025 CAGR +41%) → 2점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 10곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 글로벌 탑티어, 신시장 CAGR.'

INCOME_NOTE = '매출은 2022년 $485.4M 정점 기록 후 코로나19 관련 수혜 감소로 2024년 $28.8M까지 급감했으나 2025년 $75.1M로 반등함. 순이익은 2021년 $153.5M, 2022년 $158.5M 흑자에서 2023년 -$146.4M로 적자 전환한 뒤 2025년 -$146.4M까지 대규모 손실 지속 중. 자체 파이프라인 R&D 투자 확대와 상용화 매출 공백으로 마진 악화 심화됨.'
BALANCE_NOTE = '현금성 자산은 2021년 $476.1M, 2022년 $386.5M 수준에서 지속적인 현금 소진으로 2025년 $128.5M까지 축소됨. 연간 $140M 이상의 순손실이 누적되며 자기자본 감소 압력이 가중되는 추세임.'
CASHFLOW = {
    'note': '영업현금흐름은 2021년 $244.6M, 2022년 $277.4M 유입에서 2023년 -$43.9M로 음전함. 이후 유출 폭이 확대되어 2024년 -$108.6M, 2025년 -$131.3M를 기록하며 본업을 통한 자체 유동성 창출력 훼손 상태 지속 중.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'antibody therapeutics 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('MarketsandMarkets', 597.1, 2035.0),
        ('BioSpace', 919.06, 2033.0)
    ],
    'note': '2025년 세계 치료용 항체 시장 규모는 약 $300.0B이며 2030년까지 $500.0B 이상으로 성장 예상됨(5개년 연평균 성장률 10% 이상).' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2027년~', 'ABCL635 폐경기 VMS 3상/후기 임상 진입', '핵심 리드 파이프라인의 상업화 가능성 입증 및 3상 진입으로 기업가치 재평가 계기 제공', 'high'),
    ('2027년~', 'ABCL635 암 치료 관련 VMS 적응증 임상 개시', '동일 물질의 적응증 확장을 통한 시장 기회 증대 여부 확인', 'mid'),
    ('2027년~', 'ABCL992·ABCL385·ABCL646 IND 제출', '자체 파이프라인 지속 진입으로 다각화된 임상 바이오텍 전환 검증', 'high'),
    ('2027년 2월', 'Beedie JV 파트너 대출금 $38.3M 만기 회수', '유동성 확보 및 JV 관련 금융 리스크 해소 확인', 'mid'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $-0.15 (범위 $-0.20~$-0.12) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $31.5M · EPS $-0.61 (애널리스트 11명)', 'high')
]
CHECKPOINT_NOTE = 'ABCL635의 2027년 후기 임상 진입과 파이프라인 확장 성공 여부가 동사 기업가치 재평가의 핵심 축을 형성함.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '항체 치료제', 'chain': ['표적 발굴', '항체 발굴', '전임상 개발', '임상 개발', '상업화'], 'position': 1, 'spans': [0, 1, 2, 3], 'position_note': '표적 선정부터 항체 발굴, 전임상, 임상 시료 생산까지 수직계열화하여 신약 개발 속도와 지적재산권을 직접 통제함.', 'cycle': '', 'drivers': ['바이오의약품 R&D 투자', '임상 시험 성공률', '신규 타깃(GPCR 등) 발굴']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': 'AbCellera는 파트너십 중심 항체 발견 모델에서 자체 항체 파이프라인을 직접 개발하는 모델로 전환 중임. 2026년 Q3 기준 $764.4M의 현금 자산을 보유하고 있으며 리드 물질 ABCL635의 임상 2상 성공으로 상업화 기반을 마련함. 2027년부터 후기 임상 진입 및 신규 IND 제출을 통해 임상 단계 약물 개발사로서의 가치를 입증할 계획임.', 'must_happen': ['2027년 ABCL635의 폐경기 VMS 적응증 대상 후기/3상 임상 진입 성공', '2027년 차세대 반감기 연장 물질 ABCL992의 IND 제출 완료', 'Jazz 및 Vertex 파트너십을 통한 12개월 내 $34.7M 이상의 수수료 매출 인식'], 'breaks_if': ['ABCL635 후기 임상 진입 지연 또는 추가 브릿지 시험 요구에 따른 일정 차질', 'R&D 비용 급증으로 36개월 유동성 가이던스가 훼손되어 추가 주식 희석 발생', '파트너 주도 임상 파이프라인의 파트너 이탈 또는 2분기 연속 개발 중단']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $75.1M(전년 대비 +160.6%), 영업이익 $-217.1M(OPM -289.0%), 순이익 $-146.4M.\n영업이익은 FY2023에 적자로 돌아섬.\n영업활동 현금흐름 $-131.3M · 보유 현금 $128.5M.'
