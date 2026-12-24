# -*- coding: utf-8 -*-
"""PFE 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-15 (반영 공시 2026-11-03)
출처 코드
  ANNUAL = 10-K(2026-02-26 제출)
  EARN   = 10-Q 공시(2026-11-03)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-03'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-15'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-11-03)',
    'DECK': '10-Q 공시(2026-11-03)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'PFE', 'name': 'PFIZER INC', 'exchange': 'NYSE',
           'sector': '글로벌 바이오제약', 'cik': 78003}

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
CARRIED_OVER = {'HISTORY.founded': '2026-11-21', 'HISTORY.founders': '2026-11-21', 'SHARES.note': '2026-11-21'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    'Eliquis·Vyndaqel 등 블록버스터 전문의약품 공급',
    '상위 12개 품목이 2025년 전체 매출의 65% 창출',
    '2025년 기준 미국 외 글로벌 매출 비중 41% 기록'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 1849,
    'listed': 2026,
    'listing_type': '',
    'listing_date': '2026-12-15',
    'founders': 'Charles Pfizer, Charles F. Erhart',
    'timeline': [
        ('1942', '델라웨어주 법인 설립 완료'),
        ('2020', '특허만료 사업부 Upjohn 분사 후 Mylan과 합병해 Viatris 출범'),
        ('2020', '코로나19 mRNA 백신 Comirnaty 미국 FDA 긴급사용승인 획득', True),
        ('2023', 'ADC 항암제 개발사 Seagen 인수 완료', True),
        ('2025', '비만·대사질환 신약 개발사 Metsera 인수 완료', True),
        ('2025', '미국 정부와 약가 인하 및 Section 232 관세 유예 자발적 합의 체결'),
        ('2025', '바이오텍 R&D 서비스 플랫폼 Pfizer Ignite 사업 철수 결정')
    ],
    'employees': [('December 31, 2025', 75000)],
    'employee_src': 'December 31, 2025 공식 집계',
    'chart_annotations': [
        
    ],
    'note': '코로나19 백신·치료제 특수 소멸로 2025년 총매출은 전년 대비 2% 감소한 $62.6B, 영업현금흐름은 8% 감소한 $11.7B를 기록함. 2026년부터 2030년까지 주요 특허 만료에 따른 매출 잠식 가속화에 직면하여 파이프라인 방어가 핵심 과제로 대두됨. 이에 대응해 Seagen 및 Metsera 인수로 항암·비만 파이프라인을 강화하고 전사 비용 절감 및 제조 최적화 프로그램을 실행 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {'ABBV': 'AbbVie Inc.', 'AMGN': 'AMGEN INC', 'AZN': 'ASTRAZENECA PLC'},
    'ciks': {'ABBV': 1551152, 'AMGN': 318154, 'AZN': 901832},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Albert Bourla', 'role': 'CEO', 'since': 2019,
            'bio': '2019년 1월 CEO 취임 후 2020년 1월부터 이사회 의장 겸임 중임. 2018년 최고운영책임자(COO)를 역임했으며 이전 화이자 이노베이티브 헬스 그룹 대표 및 백신·항암제 사업부 총괄을 역임함.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Jennifer B. Damico', 'SVP · Controller', '')
    ],
    'note': '2024~2025년에 걸쳐 R&D 총괄 CSO, 전략혁신책임자(CSIO), 글로벌 공급망 총괄(CSQO) 등 핵심 임원진을 재편하여 파이프라인 및 생산성 혁신을 추진 중임.',
    'rsu_note': '',
}

SHARES = {
    'note': '연차보고서에서 전환사채·워런트 등 별도 희석요인은 확인되지 않음',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Biopharma', 22638.0, 100.0)],
    'detail': [
        ('Biopharma',
         '전문의약품의 발견·개발·제조·마케팅·판매 및 유통을 담당하는 핵심 유일 보고 부문임', 22638.0, 0)
    ],
    'by_geo': [],
    'competitors': ['AbbVie', 'Amgen', 'AstraZeneca', 'Bristol-Myers Squibb', 'Eli Lilly', 'GSK', 'Johnson & Johnson', 'Merck & Co.', 'Novartis', 'Novo Nordisk', 'Roche', 'Sanofi'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$22.64B', '-6% YoY', 'dn'),
        ('순이익', '$3.24B', '-8% YoY', 'dn'),
        ('영업현금흐름', '$5.38B', '+17% YoY', 'up'),
        ('현금', '$1.82B', '+36% YoY', 'up')
    ],
    'facts': [
        ('총매출액', '전년 동기 대비 보합 수준 유지', '$16.6B'),
        ('순이익', 'GAAP 기준 당기순이익', '$3.24B'),
        ('조정EPS', '비GAAP 희석 주당순이익', '$0.87'),
        ('엘리퀴스', '미국 가격 상승 및 글로벌 수요 증가', '$2.52B'),
        ('빈다켈', '미국 시장 확장 및 글로벌 진단 확대', '$1.77B'),
        ('패드셉', '1선 방광암 점유율 확대 및 신규 출시 효과', '$720.0M'),
        ('비용절감', '구조재편 프로그램 총 예상 절감액', '$6.7B'),
        ('자산손상', '임상 실패 등에 따른 무형자산 손상차손', '$4.33B')
    ],
    'quotes': [
        ('CEO', '코로나19 제품을 제외하면 총매출이 사업적으로 7% 성장해 핵심 신약 사업의 견조한 성장 모멘텀을 증명했습니다.', 'Excluding contributions from Comirnaty and Paxlovid, Total revenues increased 7% operationally.'),
        ('CFO', '기술과 프로세스 단순화를 통해 2029년까지 추가로 $1.0B의 비용을 절감하는 구조재편 프로그램을 진행 중입니다.', 'We announced $1.0 billion of additional anticipated net cost savings associated with this program driven by further productivity enhancements from technology and simplification efforts.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 3, 'growth_years': 0, 'competitors': 12, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '10-K가 지목한 동급 경쟁사 3곳 중 시총 4위($152.3B) → 3점', '20%+ 성장 가능 연수': '컨센서스·실적 어디서도 20%+ 성장 근거 없음 → 0점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 12곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 성장 가능 연수, 신시장 CAGR.'

INCOME_NOTE = '2021년 $81.3B에서 2022년 $101.2B로 정점을 찍은 매출이 2023년 $59.6B로 급감한 후 2024년 $63.6B, 2025년 $62.6B로 정체 국면. 순이익 역시 2022년 $31.4B에서 2023년 $2.2B로 폭락한 뒤 2024년 $8.1B, 2025년 $7.8B로 팬데믹 이전 수준을 하회하며 마진 축소 심화.'
BALANCE_NOTE = '보유 현금성 자산이 2021년 $1.9B, 2022년 $0.4B, 2023년 $2.9B, 2024년 $1.0B, 2025년 $1.1B를 기록하며 큰 폭의 변동성을 노출. 유동성 관리가 불안정한 흐름.'
CASHFLOW = {
    'note': '영업현금흐름이 2021년 $32.9B에서 2022년 $29.3B로 줄어든 데 이어 2023년 $8.7B까지 급감. 이후 2024년 $12.7B, 2025년 $11.7B로 소폭 회복했으나 과거 특수기 대비 현금 창출력 대폭 저하.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'biopharmaceuticals 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Market Research Future', 747.53, 2035)
    ],
    'note': '' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2026년 12월', '비코로나 신약 부문 연간 매출 성장률 7% 달성 여부', '코로나19 관련 제품 매출 감소를 상쇄할 독자적 신약 성장성 검증', 'high'),
    ('2027년 1월', 'HHS 340B 시범 프로그램 시작 및 주요 제품 영향', 'Eliquis, Ibrance 등 주요 품목의 미국 내 약가 인하 및 수익성 훼손 여부 확인', 'high'),
    ('2027년~', '제조 최적화 2단계 프로그램 통해 $1.5B 추가 절감 이행', '매출원가율 하락 및 장기 영업이익률 개선 논리 입증', 'mid'),
    ('2029년 1월', '미국 정부 섹션 232 관세 0% 유예기간 종료', '수입 의약품 관세 부과 재개 시 원가 부담 증가 위험 점검', 'mid'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $0.68 (범위 $0.61~$0.83) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $63.1B · EPS $3.05 (애널리스트 23명)', 'high')
]
CHECKPOINT_NOTE = '비코로나 신약 라인업의 매출 성장 지속과 약가 규제 위험 관리가 투자 논리의 핵심임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '바이오의약품', 'chain': ['후보물질 발굴', '임상 및 개발', '규제 승인', '의약품 제조', '유통 및 판매'], 'position': 3, 'spans': [0, 1, 2, 3, 4], 'position_note': '전 세계 36개 자체 제조시설 및 유통망을 통해 특허 의약품 생산과 상업 공급을 내재화하여 글로벌 공급 통제력을 확보함.', 'cycle': '팬데믹 종식에 따른 코로나19 제품군 수요 급감 이후 엔데믹형 계절 수요 국면으로 진입함.', 'drivers': ['주요국 약가 인하 정책(미국 IRA 등)', '블록버스터 특허 만료 주기', '백신 및 비만·항암제 임상 성공 여부']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': '화이자는 코로나19 관련 제품의 매출 급감 속에서 Eliquis, Padcev, Vyndaqel 등 비코로나 신약 라인업을 통해 성장축을 이동하고 있다. 2026년 Q3 코로나19 제품 제외 매출이 7% 증가하며 핵심 사업의 실적 반등 기반을 마련했다. 약가 인하 압박에 대응해 2029년까지 $6.7B 규모의 구조적 비용 절감을 추진 중이다.', 'must_happen': ['2026년 Q4 비코로나 제품 매출 성장률 7% 이상 유지', '2026년 Q4 비용 재편 프로그램 연간 $600.0M 절감목표 달성', '2027년 Q1 Metsera 인수를 통한 GLP-1 파이프라인 임상 3상 진입'], 'breaks_if': ['2027년 IRA 약가 협상 및 340B 적용으로 Eliquis 매출 10% 이상 감소', 'Padcev 및 Vyndaqel 글로벌 매출 성장률 2분기 연속 한 자릿수 둔화', '비용 절감 이행 차질로 비GAAP 영업이익률 전년 대비 하락']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $62.6B(전년 대비 -1.6%), 순이익 $7.8B.\n영업활동 현금흐름 $11.7B · 보유 현금 $1.1B.'
