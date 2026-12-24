# -*- coding: utf-8 -*-
"""IONQ 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-19 (반영 공시 2026-11-05)
출처 코드
  ANNUAL = 10-K(2026-02-25 제출)
  EARN   = 10-Q 공시(2026-11-05)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-11-05'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-19'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-11-05)',
    'DECK': '10-Q 공시(2026-11-05)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'IONQ', 'name': 'IonQ, Inc.', 'exchange': 'NYSE',
           'sector': '양자컴퓨팅·플랫폼', 'cik': 1824920}

# 이 필드는 autogen.py를 다시 돌려도 덮어쓰지 않는다 — 사람이 확인·보정한 값을 지키는
# 장치. 검수하다가 "이 값은 이게 맞다"고 확정한 필드의 경로를 여기 추가하면 된다.
# (경로 형식: 'HISTORY.founded', 'LEADERSHIP.ceo.bio', 'TAM.estimates' …)
# 여기 없어도, 새로 뽑은 값이 비었는데 기존 값이 있으면 기존 값이 자동으로 유지된다.
LOCKED = ['LEADERSHIP.ceo.bio', 'LEADERSHIP.ceo.name', 'LEADERSHIP.rsu_note', 'TAM.estimates', 'TAM.label']

# 이번 재생성에서 **새로 뽑지 못해 옛 값을 그대로 쓴** 필드와, 그 값이 만들어진 날.
# 비어 있으면 이 파일의 모든 값이 이번 생성분이라는 뜻이다.
# 예전에는 이 정보가 콘솔에만 찍혀서, 파일은 BUILT_AT=오늘 인데 내용의 절반이
# 한 달 전 값인 상태를 아무도 알 수 없었다(러너 실행분은 로그도 안 본다).
# 완전히 새로 뽑고 싶으면: python decks/autogen.py TICKER --fresh
CARRIED_OVER = {'HISTORY.founders': '2026-11-18', 'LEADERSHIP.ceo.bio': 'LOCKED', 'LEADERSHIP.ceo.name': 'LOCKED', 'LEADERSHIP.ceo.since': '2026-11-18', 'LEADERSHIP.rsu_note': 'LOCKED', 'TAM.estimates': 'LOCKED', 'TAM.label': 'LOCKED'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '트랩트이온 양자컴퓨터 제조 및 QCaaS 제공',
    '온프레미스 전용 양자컴퓨팅 시스템 판매',
    'Capella 인수를 통한 SAR 위성 데이터 제공'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2015,
    'listed': 2021,
    'listing_type': 'SPAC합병',
    'listing_date': '2021-10-04',
    'founders': 'Chris Monroe, Jungsang Kim',
    'timeline': [
        ('2015', '전신 Legacy IonQ 델라웨어주 설립'),
        ('2020', '스팩 기업 dMY Technology Group III 설립'),
        ('2021', 'dMY와 De-SPAC 합병 완료 및 사명 IonQ로 변경 상장', True),
        ('2025', '2큐비트 게이트 충실도 99.99% 달성 및 Oxford Ionics 인수', True),
        ('2026', 'Skyloom 인수 및 SkyWater Technologies 인수 계약 발표')
    ],
    'employees': [('December 31, 2025', 1132)],
    'employee_src': 'December 31, 2025 공식 집계',
    'chart_annotations': [
        (2024, 6, '1 +580% 변동'),
        (2021, 12, '2 -74% 변동')
    ],
    'note': '트랩트이온 하드웨어 고도화 및 기술 검증 단계에 위치하며, 2025년 누적 결손금 $1,194.1M 및 당해 순손실 $510.4M을 기록함. 2025년 2큐비트 게이트 충실도 99.99%를 달성함. Oxford Ionics, Lightsynq, Capella Space 인수 및 SkyWater 파운드리 인수 추진을 통해 양자 풀스택 플랫폼 확장에 주력 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2024.06→2024.12', "pct": '+580%', "range": '$7.03→$47.77', "reason": '단일 계기 미확인 — 큐비텍 인수 및 수익화 전략 부각 등 복합 요인 반영됨'},
    {"no": 2, "dir": 'down', "period": '2021.12→2022.06', "pct": '-74%', "range": '$16.70→$4.39', "reason": '단일 계기 미확인 — 기술 성과 및 파트너십 등 긍정적 소식만 보도됨.'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {'RGTI': 'Rigetti Computing, Inc.', 'XNDU': 'Xanadu Quantum Technologies Ltd', 'QNT': 'Quantinuum Inc.'},
    'ciks': {'RGTI': 1838359, 'XNDU': 2097163, 'QNT': 2110105},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Niccolo M. de Masi', 'role': 'CEO', 'since': 2019,
            'bio': '기술 기업 경영 경력을 보유하며 회사 성장을 총괄함.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Inder M Singh', 'CFO · COO', ''),
        ('Paul T Dacier', 'CAO · CLO · 이사회 서기', ''),
        ('Scott Francis Millard', 'CBO', ''),
        ('Rima Alameddine', 'CRO', ''),
        ('Dean P. Acosta', 'CCA · GRO', '')
    ],
    'note': '2025년 중 최고경영진 및 이사회 구성원의 중대한 교체(turnover)가 발생함.',
    'rsu_note': 'CEO 2025년 LTI(장기성과보상) $27.0M(3년 PSU, 2025~2027 성과기간)의 실제 베스팅 조건: 매출 목표 달성도(가중치 90%) + "Algorithmic Qubits"(양자컴퓨팅 기술 성능 지표) 목표 달성도(가중치 10%) — 3년 후 목표 대비 0~200% 범위로 지급. 정확한 3년 매출 목표액 자체는 경쟁상 민감정보로 위임장에 비공개(금액 없음, 찾다 만 게 아니라 원래 공개 안 함). 참고: 이와 별개인 2025년 연간 보너스의 매출 목표는 중간값 $85M·상단 $95M로 공시됨. 주가는 조건이 아니라 목표 주식수 산정에만 쓰임($27M÷당시 주가). 별도로 연간 보너스도 현금 50%·주식 50% 지급.',
}

SHARES = {
    'note': '주당 $11.50에 행사 가능한 상장 공모 워런트(IONQ WS) 잔여 및 SkyWater 인수 등 M&A 대가 지급에 따른 신주 발행 희석 요인 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('양자 컴퓨팅 및 플랫폼 서비스', None, None)],
    'detail': [
        ('양자 컴퓨팅 및 플랫폼 서비스',
         '양자 컴퓨터 하드웨어 판매, 클라우드 기반 QCaaS, 전문 컨설팅 서비스 및 SAR 위성 데이터 서비스 제공', None, 0)
    ],
    'by_geo': [],
    'competitors': ['Google', 'IBM', 'Rigetti Computing', 'PsiQuantum', 'Xanadu', 'Quantinuum Ltd.', 'Alpine Quantum Technologies GmbH', 'D-Wave computing', 'QuEra', 'Amazon', 'Intel', 'Microsoft'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$173.8M', '+336% YoY', 'up'),
        ('영업이익', '$-433.1M', '-157% YoY', 'dn'),
        ('순이익', '$564.0M', '+153% YoY', 'up'),
        ('영업현금흐름', '$-315.5M', '-156% YoY', 'dn'),
        ('현금', '$209.5M', '-39% YoY', 'dn')
    ],
    'facts': [
        ('매출액', '전년 동기 대비 336% 성장', '$173.8M'),
        ('플랫폼매출', '양자 하드웨어 및 서비스 매출', '$90.3M'),
        ('파운드리매출', 'SkyWater 인수 후 신규 편입된 외부 파운드리 실적', '$83.5M'),
        ('영업손실', 'R&D 및 감가상각 확대에 따른 영업적자 지속', '-$433.1M'),
        ('당기순이익', '워런트 평가익 및 법인세 감면 반영 순이익', '$563.1M'),
        ('수주잔고', '미이행 잔여 계약 기반 향후 인식 예상액', '$1,168.0M'),
        ('유동성자산', '현금·현금성자산 및 단기·장기 유가증권 합계', '$1,662.4M'),
        ('증자조달액', '10월 주식 및 워런트 공모를 통한 순조달 자금', '$1,990.0M')
    ],
    'quotes': [
        ('경영진', '현재 수준보다 훨씬 많은 안정적 큐비트와 고충실도 달성을 위한 기술 마일스톤에 집중함에 따라 당분간 상당한 손실이 지속될 것으로 예상합니다.', 'We expect to continue to incur significant losses for the foreseeable future as we prioritize reaching the technical milestones necessary to achieve an increasingly higher number of stable qubits and higher levels of fidelity than presently exist.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 5, 'growth_years': 3, 'competitors': 12, 'governance': 0, 'market_cagr': 41.8}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '10-K가 지목한 동급 경쟁사 3곳 중 시총 2위($17.0B) → 5점', '20%+ 성장 가능 연수': '3년 (2026 +293% · 2027 +71% · 과거 2023~2025 CAGR +143%) → 6점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 12곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '시장조사기관 헤드라인 기준 시장 CAGR 41.8% → 21점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함.'

INCOME_NOTE = '매출액은 2021년 $2.1M에서 2025년 $130.0M로 가파르게 확대되며 외형 성장세 지속. 반면 순손실은 2021년 -$106.2M에서 2025년 -$512.1M까지 확대되어 R&D 및 사업 확장에 따른 적자 폭 심화.'
BALANCE_NOTE = '현금성 자산은 2021년 $399.0M에서 2023년 $35.7M까지 감소했으나, 자본 조달 등을 통해 2025년 $1.0B 수준으로 대폭 확충됨. 대규모 유동성 확보를 통해 지속적인 현금 유출 상황 속에서도 단기 완충 여력 마련.'
CASHFLOW = {
    'note': '영업현금흐름은 2021년 -$26.5M에서 2025년 -$283.2M로 적자 유출 규모가 매년 확대되는 추세. 상용화 단계 진입을 위한 운영 비용 증가로 자체 현금 창출력 부재 지속.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': '양자컴퓨팅(2035년 기준)',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Market Research Future', 14.19, 27.04),
        ('Precedence Research', 19.44, 29.73),
        ('Insightace Analytics', 40.45, 36.0),
        ('Market.us', 50.4, 37.0)
    ],
    'note': '외부 컨설팅사 2025년 보고서 기준 양자 기술에 정부 및 민간 투자 $50.0B 이상 집행되었으며 향후 10년간 최대 $2,000.0B의 경제적 가치 창출 추정' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2026년 Q4', '연간 매출 가이던스($505.0M~$515.0M) 상단 달성 여부', '단기 탑라인 성장세와 인수 법인 실적 결합력 입증 확인', 'high'),
    ('2027년 Q1~', '2027년 생산 용량 완판된 Superion 256 시스템 정상 인도 개시', '6세대 256큐비트 상업화 성공 여부 및 장기 하드웨어 매출 성패 결정', 'high'),
    ('2027년~', 'SkyWater 파운드리를 통한 자체 양자 칩 제조 내재화 및 수율 안정화', '외부 팹 의존도 축소와 원가 절감을 통한 하드웨어 마진 턴어라운드 판단', 'high'),
    ('2027년~', 'DARPA QBI Stage C(최대 $300.0M) 잔여 단계 집행 및 RPO 반영', '미 정부 방위 계약 기반의 안정적 캐시카우 및 양자 우위 기술 공인 확보', 'mid'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $-0.40 (범위 $-0.59~$-0.21) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $510.4M · EPS $-2.22 (애널리스트 7명)', 'high')
]
CHECKPOINT_NOTE = '완판된 차세대 Superion 256의 차질 없는 인도와 SkyWater 파운드리 내재화를 통한 막대한 현금 연소율(분기 영업손실 -$433.1M) 통제가 상업화 성공의 핵심 잣대임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '양자 컴퓨팅 플랫폼', 'chain': ['원소·광학부품', 'QPU·칩 설계제조', '시스템 조립·통합', '양자 클라우드(QCaaS)', '엔드유저 응용개발'], 'position': 2, 'spans': [1, 2, 3], 'position_note': '이온트랩 QPU 제조부터 시스템 조립, 자체 및 주요 퍼블릭 클라우드 인프라 제공까지 수직계열화 구축함.', 'cycle': '상용화 초기 단계로 지속적인 연구개발 및 선제적 설비 투자가 진행 중인 국면임.', 'drivers': ['각국 정부 국방·연구개발 예산', '양자 우위 달성 속도', '클라우드 인프라 파트너십']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': '이온큐는 이온트랩 양자컴퓨터 판매와 최근 인수한 SkyWater 파운드리 및 위성 인프라를 결합해 풀스택 양자 생태계를 구축하고 있습니다. 분기 매출 $173.8M을 기록하며 외형은 급성장했으나 분기 영업손실 -$433.1M을 기록할 만큼 인프라 통합과 연구개발에 따른 막대한 현금 소진이 지속되고 있습니다. 회사는 10월 조달한 $1,990.0M의 풍부한 실탄을 바탕으로 버티며, 2027년 생산 용량이 완판된 Superion 256 시스템 출하를 통해 고마진 하드웨어 및 보안 구독 모델로의 체질 개선을 노리고 있습니다.', 'must_happen': ['2026년 연간 매출 가이던스 상단($515.0M) 초과 달성', '2027년 완판된 Superion 256 사전 계약분의 취소 없는 정상 납품 및 매출 전환', 'SkyWater 파운드리 부문의 분기 적자폭 축소 및 자체 칩 제조 수율 궤도 안착'], 'breaks_if': ['Superion 256 하드웨어 납기 지연 또는 큐비트 충실도 미달에 따른 계약 해지 발생', '분기 영업손실 -$400.0M 이상 지속 및 파운드리 고정비 부담으로 인한 현금 고갈 속도 가속화', '미이행 수주잔고(RPO $1,168.0M)의 신규 유입 정체 및 2분기 연속 감소세 전환']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $130.0M(전년 대비 +201.9%), 영업이익 $-633.7M(OPM -487.4%), 순이익 $-512.1M.\n매출은 최근 5개 회계연도 연속 증가.\n영업활동 현금흐름 $-283.2M · 보유 현금 $1.0B.'
