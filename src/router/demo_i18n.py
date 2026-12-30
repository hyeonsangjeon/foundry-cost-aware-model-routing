"""Per-locale string catalog for the two static demos (`/demo/` en,
`/ko/demo/` ko).

Root fix for the demo locale-branch bug: the build used to serve one
locale-neutral body to both demos, so English and Korean copy mixed. Every
reader-facing string now lives here with an explicit ``en`` and ``ko`` side;
``dashboard.py`` carries ``@@key@@`` markers that :func:`render_demo_prose`
resolves per locale, and the measured tab reads :func:`measured_payload`
through an injected ``window.__M_STR__``.

Completeness is enforced (:func:`validate`): every key needs a non-empty
en+ko, a *shared* key (identifier/command/code value) must be identical on
both sides, and a non-shared key must actually differ — so adding a string
with only one locale filled, or forgetting to translate one, fails the build
instead of silently leaking the wrong language into a demo."""
from __future__ import annotations

import re

_HANGUL = re.compile(r"[\uac00-\ud7a3]")

LOCALES = ("en", "ko")

# Keys whose value is a shared identifier/command/code token — intentionally
# identical across locales (ko == en).
SHARED_KEYS = {
    'k005', 'k023', 'k055', 'k100', 'k104', 'k115', 'k144', 'k145', 'k151',
    'k162', 'k208', 'k210', 'k215', 'k217', 'k219', 'k221',
}

DEMO_STRINGS = {
    'k000': {
        'en': 'Interactive demo | Foundry Routing Lab',
        'ko': '대화형 데모 | Foundry 라우팅 랩',
    },
    'k001': {
        'en': 'Foundry Routing Lab',
        'ko': 'Foundry 라우팅 랩',
    },
    'k002': {
        'en': 'Data source',
        'ko': '데이터 출처',
    },
    'k003': {
        'en': 'checking&#8230;',
        'ko': '확인 중&#8230;',
    },
    'k004': {
        'en': 'policy &mdash;',
        'ko': '정책 &mdash;',
    },
    'k005': {
        'en': 'cost-router / labels.measured=false',
        'ko': 'cost-router / labels.measured=false',
    },
    'k006': {
        'en': 'Offline replay',
        'ko': '오프라인 재생',
    },
    'k008': {
        'en': 'Experiment 12: measured results',
        'ko': '실험 12 실측 결과',
    },
    'k010': {
        'en': 'How does the router choose a model?',
        'ko': '라우터는 어떤 모델을 고를까요?',
    },
    'k011': {
        'en': 'Simulated tasks, models and prices. No model calls or charges.',
        'ko': '과제, 모델, 요금은 모두 가상입니다. 실제 모델 호출이나 과금은 없습니다.',
    },
    'k012': {
        'en': 'On this page',
        'ko': '이 페이지의 항목',
    },
    'k013': {
        'en': 'Selected models only',
        'ko': '선택한 모델 비용',
    },
    'k014': {
        'en': 'Run replay',
        'ko': '재생하기',
    },
    'k015': {
        'en': 'Full workload (100 tasks)',
        'ko': '전체 과제 100개',
    },
    'k016': {
        'en': 'Uncheck for 5 examples',
        'ko': '선택 해제 시 예시 5개',
    },
    'k017': {
        'en': 'Selected-only reduction',
        'ko': '선택 모델 기준 절감률',
    },
    'k018': {
        'en': 'Priciest per task',
        'ko': '과제별 최고가 후보',
    },
    'k019': {
        'en': 'Savings depend on the workload mix and assumed prices.',
        'ko': '예상 절감액은 과제 구성과 가정한 요금에 따라 달라집니다.',
    },
    'k020': {
        'en': 'Why this model?',
        'ko': '이 모델을 선택한 이유',
    },
    'k021': {
        'en': 'Reproduction passed',
        'ko': '재현 통과',
    },
    'k022': {
        'en': 'Offline replay',
        'ko': '오프라인 재생',
    },
    'k023': {
        'en': 'measured=false',
        'ko': 'measured=false',
    },
    'k024': {
        'en': 'Inspect all tasks',
        'ko': '모든 과제 살펴보기',
    },
    'k025': {
        'en': 'View methodology',
        'ko': '측정 방법 보기',
    },
    'k026': {
        'en': 'Star on GitHub ↗',
        'ko': 'GitHub에서 별표 주기 ↗',
    },
    'k027': {
        'en': 'Star on GitHub (opens the repository in a new tab)',
        'ko': 'GitHub에서 별표 주기 (새 탭에서 저장소 열기)',
    },
    'k031': {
        'en': 'Largest cost ratio on a passing task',
        'ko': '통과한 과제 중 비용 배수 차이가 가장 큰 사례',
    },
    'k033': {
        'en': 'Selected model',
        'ko': '선택한 모델',
    },
    'k034': {
        'en': 'priciest / selected',
        'ko': '최고가 모델 비용 / 선택 모델 비용',
    },
    'k035': {
        'en': 'Priciest candidate',
        'ko': '가장 비싼 후보',
    },
    'k036': {
        'en': 'This is one example, not the average. The ratio uses unrounded prices.',
        'ko': '평균이 아니라 과제 하나의 예시입니다. 배수는 반올림 전 비용으로 계산합니다.',
    },
    'k037': {
        'en': 'Try one task',
        'ko': '과제 하나 비교',
    },
    'k038': {
        'en': 'One problem, four routing strategies',
        'ko': '과제 하나로 네 가지 전략 비교하기',
    },
    'k039': {
        'en': 'Five examples separate from the 100-task replay',
        'ko': '전체 과제 100개와는 별개의 예시 5개',
    },
    'k040': {
        'en': 'Choose an example',
        'ko': '예시 선택',
    },
    'k047': {
        'en': 'This offline projection over synthetic data counts only the selected model for sequential routing, but all models for parallel calls. Time is estimated from tokens. Highlights compare passing strategies only.',
        'ko': '합성 데이터로 계산한 예측치입니다. 순차 시도는 선택된 모델만, 병렬 호출은 모든 모델의 비용을 더합니다. 시간은 토큰 수로 추정하며 통과한 전략끼리만 최저 비용과 최단 시간을 비교합니다.',
    },
    'k052': {
        'en': 'Live run panel &mdash; the only place paid calls happen',
        'ko': '라이브 실행 패널 &mdash; 유일하게 유료 호출이 일어나는 곳',
    },
    'k053': {
        'en': 'Measure it live ',
        'ko': '라이브로 측정',
    },
    'k054': {
        'en': 'This panel is served by ',
        'ko': '이 패널은',
    },
    'k055': {
        'en': 'cost-router dashboard --live',
        'ko': 'cost-router dashboard --live',
    },
    'k056': {
        'en': ' on your machine. It reads your\n      Foundry connection from the environment (',
        'ko': '이 당신의 머신에서 서빙한다. 환경에서 Foundry 연결을 읽어 (',
    },
    'k057': {
        'en': 'no credential fields here',
        'ko': '자격 증명 입력란은 여기 없다',
    },
    'k058': {
        'en': '), shows the exact prompts and a\n      dry-run cost, and only spends after ',
        'ko': '), 정확한 프롬프트와 드라이런 비용을 보여주고, 오직',
    },
    'k059': {
        'en': 'you',
        'ko': '당신',
    },
    'k060': {
        'en': ' click ',
        'ko': '이',
    },
    'k061': {
        'en': 'approve &amp; run',
        'ko': '승인 후 실행',
    },
    'k062': {
        'en': '. The public site never renders it.',
        'ko': '을 누른 뒤에만 비용을 쓴다. 공개 사이트는 이 패널을 절대 렌더하지 않는다.',
    },
    'k063': {
        'en': '1 &middot; Connection',
        'ko': '1. 연결',
    },
    'k064': {
        'en': 'loading status&#8230;',
        'ko': '상태 로딩&#8230;',
    },
    'k065': {
        'en': '2 &middot; Prompts &amp; dry-run (no calls yet)',
        'ko': '2. 프롬프트와 모의 실행 (아직 호출 없음)',
    },
    'k066': {
        'en': 'loading catalog&#8230;',
        'ko': '카탈로그 로딩&#8230;',
    },
    'k067': {
        'en': '3 &middot; Run gate &mdash; this button is the human approval',
        'ko': '3. 실행 승인 &mdash; 이 버튼을 누르면 실행을 승인합니다',
    },
    'k068': {
        'en': 'loading plan&#8230;',
        'ko': '플랜 로딩&#8230;',
    },
    'k069': {
        'en': 'Budget cap (USD)',
        'ko': '예산 상한 (USD)',
    },
    'k070': {
        'en': ' I approve running this exact plan',
        'ko': '이 플랜 그대로 실행하는 데 동의합니다',
    },
    'k071': {
        'en': 'approve &amp; run',
        'ko': '승인 후 실행',
    },
    'k072': {
        'en': 'The run halts at the plan-approval and budget gates until they are green.\n      ',
        'ko': '실행은 플랜 승인과 예산 게이트가 초록이 될 때까지 멈춘다.',
    },
    'k073': {
        'en': 'measured=true is only ever shown after completion + a clean snapshot replay',
        'ko': 'measured=true는 오직 완료 + 깨끗한 스냅샷 재생 이후에만 표시된다',
    },
    'k074': {
        'en': ', never at start.',
        'ko': ', 시작 시점엔 절대 아니다.',
    },
    'k075': {
        'en': '4 &middot; Live progress\n        ',
        'ko': '4. 실시간 진행 상황',
    },
    'k076': {
        'en': 'abort run',
        'ko': '실행 중단',
    },
    'k077': {
        'en': '5 &middot; Snapshot (re-read from disk &mdash; the replay is the check)',
        'ko': '5. 스냅샷 (디스크에서 다시 읽어 재생을 검증합니다)',
    },
    'k078': {
        'en': 'Pick your candidate set',
        'ko': '후보 모델 세트 고르기',
    },
    'k079': {
        'en': 'Candidate set &amp; role assignment ',
        'ko': '후보 모델 세트 &amp; 역할 지정',
    },
    'k080': {
        'en': 'These are the Foundry deployments registered in your candidate-set file. Choose which model\n      plays each role &mdash; the ',
        'ko': '당신의 후보 모델 세트 파일에 등록된 Foundry 배포들이다. 각 역할을 맡을 모델을 고르세요 &mdash;',
    },
    'k081': {
        'en': 'router (main)',
        'ko': '라우터(main)',
    },
    'k082': {
        'en': ', the ',
        'ko': ', ',
    },
    'k083': {
        'en': 'cheapest',
        'ko': '가장 싼',
    },
    'k084': {
        'en': ' floor, the ',
        'ko': '바닥,',
    },
    'k085': {
        'en': 'premium',
        'ko': '프리미엄',
    },
    'k086': {
        'en': ' ceiling, and the\n      ',
        'ko': '천장, 그리고 팬아웃하는',
    },
    'k087': {
        'en': 'ensemble',
        'ko': '앙상블',
    },
    'k088': {
        'en': ' that fans out. The exact command to run ',
        'ko': '. 당신이 고른',
    },
    'k089': {
        'en': 'your',
        'ko': '선택',
    },
    'k090': {
        'en': ' selection live is generated below.',
        'ko': '을 라이브로 실행할 정확한 명령이 아래에 생성된다.',
    },
    'k091': {
        'en': 'loading the candidate set&#8230;',
        'ko': '후보 모델 세트 로딩&#8230;',
    },
    'k092': {
        'en': 'Router (main)',
        'ko': '라우터(main)',
    },
    'k093': {
        'en': 'Cheapest floor',
        'ko': '가장 싼 바닥',
    },
    'k094': {
        'en': 'Premium ceiling',
        'ko': '프리미엄 천장',
    },
    'k095': {
        'en': 'Ensemble / fan-out',
        'ko': '앙상블 / 팬아웃',
    },
    'k096': {
        'en': 'Run selection (recorded)',
        'ko': '선택 실행(기록됨)',
    },
    'k097': {
        'en': 'Run your selection live (measured = true)',
        'ko': '당신의 선택을 라이브로 실행 (measured = true)',
    },
    'k098': {
        'en': 'Cost and pass rate',
        'ko': '비용과 통과율',
    },
    'k099': {
        'en': 'Compare strategies on this replay',
        'ko': '이번 재생에서 전략별 결과 비교',
    },
    'k100': {
        'en': 'all-mini',
        'ko': 'all-mini',
    },
    'k101': {
        'en': 'cheapest candidate for each task',
        'ko': '과제마다 가장 저렴한 후보만 사용',
    },
    'k102': {
        'en': 'pass rate &mdash;',
        'ko': '통과율 &mdash;',
    },
    'k103': {
        'en': 'No retries after failure',
        'ko': '실패해도 재시도하지 않음',
    },
    'k104': {
        'en': 'all-premium',
        'ko': 'all-premium',
    },
    'k105': {
        'en': 'priciest candidate for each task',
        'ko': '과제마다 가장 비싼 후보 사용',
    },
    'k106': {
        'en': 'pass rate &mdash;',
        'ko': '통과율 &mdash;',
    },
    'k107': {
        'en': 'Reference cost',
        'ko': '비용 비교 기준',
    },
    'k108': {
        'en': 'Routed',
        'ko': '라우팅 적용',
    },
    'k109': {
        'en': 'cheapest-first escalation or comparison',
        'ko': '저렴한 후보부터 순서대로 시도하거나 한꺼번에 비교',
    },
    'k111': {
        'en': 'pass rate &mdash;',
        'ko': '통과율 &mdash;',
    },
    'k112': {
        'en': 'Selected models only',
        'ko': '선택된 모델의 비용만 포함',
    },
    'k113': {
        'en': 'Five strategies: what each strategy costs and how many tasks it solves',
        'ko': '다섯 가지 전략의 비용과 과제 통과율',
    },
    'k114': {
        'en': 'run a replay&#8230;',
        'ko': '재생 실행&#8230;',
    },
    'k115': {
        'en': 'single-call',
        'ko': 'single-call',
    },
    'k116': {
        'en': ' chooses one model by task difficulty and never retries. The parallel strategy includes every candidate’s cost.',
        'ko': '은 난이도에 따라 모델을 하나만 고르고 재시도하지 않습니다. 병렬 호출은 모든 후보의 비용을 합산합니다.',
    },
    'k121': {
        'en': 'Offline experiment 07 &rarr;',
        'ko': '오프라인 실험 07 &rarr;',
    },
    'k123': {
        'en': 'Run a replay to compare strategies.',
        'ko': '재생하면 전략별 결과를 비교할 수 있습니다.',
    },
    'k124': {
        'en': 'Offline experiments',
        'ko': '오프라인 실험',
    },
    'k125': {
        'en': 'Reproduction checks, history and policy changes',
        'ko': '재현 검사, 실행 이력, 정책 변경',
    },
    'k126': {
        'en': 'Choose an offline experiment. Projected costs count only selected models. Extra parallel calls are shown separately.',
        'ko': '오프라인 실험을 고르세요. 예상 비용에는 선택한 모델만 포함하며 추가 병렬 호출 비용은 따로 표시합니다.',
    },
    'k129': {
        'en': 'loading experiments&#8230;',
        'ko': '실험 로딩&#8230;',
    },
    'k131': {
        'en': 'Offline experiment history',
        'ko': '오프라인 실험 이력',
    },
    'k132': {
        'en': 'The static demo shows one baseline per experiment with sample timestamps, not a log of measured calls.',
        'ko': '정적 데모의 시각은 예시이며 각 실험의 기준값을 보여 줍니다. 실제 호출 기록이 아닙니다.',
    },
    'k133': {
        'en': 'recorded',
        'ko': '기록됨',
    },
    'k134': {
        'en': 'experiment',
        'ko': '실험',
    },
    'k135': {
        'en': 'pass rate',
        'ko': '통과율',
    },
    'k136': {
        'en': 'selected cost',
        'ko': '선택 모델 비용',
    },
    'k137': {
        'en': 'projected saving',
        'ko': '예상 절감률',
    },
    'k138': {
        'en': 'extra candidate-call cost',
        'ko': '추가 후보 호출 비용',
    },
    'k139': {
        'en': 'parallel cost / selected',
        'ko': '병렬 호출 비용 / 선택 비용',
    },
    'k140': {
        'en': 'reproduction',
        'ko': '재현',
    },
    'k141': {
        'en': 'loading history&#8230;',
        'ko': '이력 로딩&#8230;',
    },
    'k142': {
        'en': 'What if we remove the most expensive models?',
        'ko': '가장 비싼 모델을 제외하면 어떻게 될까요?',
    },
    'k143': {
        'en': 'Replay the same 100 tasks with and without the two fallback models (',
        'ko': '기본 정책과 최상위 모델 두 개(',
    },
    'k144': {
        'en': 'deep-reasoner',
        'ko': 'deep-reasoner',
    },
    'k145': {
        'en': 'premium-max',
        'ko': 'premium-max',
    },
    'k146': {
        'en': ').',
        'ko': ')를 뺀 정책에 같은 과제 100개를 적용했습니다.',
    },
    'k147': {
        'en': 'seed policy',
        'ko': '기본 정책',
    },
    'k148': {
        'en': 'both models available',
        'ko': '두 모델 모두 사용 가능',
    },
    'k149': {
        'en': 'routed &mdash;',
        'ko': '라우팅 &mdash;',
    },
    'k150': {
        'en': 'All tasks pass',
        'ko': '모든 과제가 통과함',
    },
    'k151': {
        'en': 'cost-cut',
        'ko': 'cost-cut',
    },
    'k152': {
        'en': 'both models removed',
        'ko': '두 모델 모두 제외',
    },
    'k153': {
        'en': 'routed &mdash;',
        'ko': '라우팅 &mdash;',
    },
    'k154': {
        'en': 'One in three tasks no longer passes',
        'ko': '과제 세 개 중 하나는 더 이상 통과하지 못함',
    },
    'k155': {
        'en': 'Compare costs at the same pass rate.',
        'ko': '통과율이 같은 조건에서 비용을 비교하세요.',
    },
    'k156': {
        'en': 'The checks are the same under both policies.',
        'ko': '두 정책 모두 같은 검사 기준을 적용했습니다.',
    },
    'k159': {
        'en': 'Offline experiment 03 →',
        'ko': '오프라인 실험 03 →',
    },
    'k160': {
        'en': 'How much does calling every candidate cost?',
        'ko': '모든 후보를 호출하면 비용이 얼마나 늘어날까요?',
    },
    'k161': {
        'en': 'Raise the threshold ',
        'ko': '기준값 ',
    },
    'k162': {
        'en': 'compare_min_value',
        'ko': 'compare_min_value',
    },
    'k163': {
        'en': ' to compare candidates in parallel on fewer tasks. The six selections and the task pass rate stay the same.',
        'ko': '를 높이면 모든 후보를 비교하는 과제가 줄어듭니다. 여섯 과제에서 선택한 모델과 통과율은 그대로입니다.',
    },
    'k164': {
        'en': '&#9646; extra cost of parallel comparisons',
        'ko': '&#9646; 병렬 비교에 든 추가 비용',
    },
    'k165': {
        'en': ' (falls)',
        'ko': '(낮아짐)',
    },
    'k166': {
        'en': '&ndash;&ndash; task pass rate',
        'ko': '&ndash;&ndash; 과제 통과율',
    },
    'k167': {
        'en': ' (unchanged)',
        'ko': '(변화 없음)',
    },
    'k168': {
        'en': '&ndash;&ndash; projected saving on selected models',
        'ko': '&ndash;&ndash; 선택 모델 기준 예상 절감률',
    },
    'k169': {
        'en': ' (unchanged)',
        'ko': '(변화 없음)',
    },
    'k170': {
        'en': 'parallel comparisons',
        'ko': '전체 후보 비교 과제',
    },
    'k171': {
        'en': 'pass rate',
        'ko': '통과율',
    },
    'k172': {
        'en': 'projected saving',
        'ko': '예상 절감률',
    },
    'k173': {
        'en': 'extra parallel cost',
        'ko': '병렬 비교 추가 비용',
    },
    'k174': {
        'en': 'parallel total',
        'ko': '병렬 비교 총액',
    },
    'k175': {
        'en': 'all / selected',
        'ko': '전체 비용 / 선택 비용',
    },
    'k176': {
        'en': 'Zero parallel cost does not mean one attempt per task. Seven failed attempts still cost money. The projected saving counts only selected answers.',
        'ko': '병렬 비교 비용이 0이어도 순서대로 시도하다 실패한 일곱 건에는 비용이 듭니다. 예상 절감률은 선택한 답만 계산한 값입니다.',
    },
    'k177': {
        'en': 'Compare experiments 05 and 06.',
        'ko': '실험 05와 06을 비교합니다.',
    },
    'k180': {
        'en': 'Offline experiment 06 →',
        'ko': '오프라인 실험 06 →',
    },
    'k183': {
        'en': 'Tasks',
        'ko': '과제 수',
    },
    'k184': {
        'en': 'Task pass rate',
        'ko': '과제 통과율',
    },
    'k185': {
        'en': 'Sequential',
        'ko': '순차 시도',
    },
    'k186': {
        'en': 'Parallel',
        'ko': '병렬 비교',
    },
    'k187': {
        'en': 'Selected cost per task',
        'ko': '과제당 선택 모델 비용',
    },
    'k192': {
        'en': 'Model usage',
        'ko': '모델별 사용량',
    },
    'k193': {
        'en': 'Task types, costs and decision reasons',
        'ko': '과제 유형, 비용, 선택 이유',
    },
    'k194': {
        'en': 'Cost by task type: selected vs priciest',
        'ko': '과제 유형별 선택 모델과 최고가 모델 비용',
    },
    'k196': {
        'en': 'Tasks and cost by selected model',
        'ko': '선택 모델별 과제 수와 비용',
    },
    'k198': {
        'en': 'Routing mode',
        'ko': '라우팅 모드',
    },
    'k200': {
        'en': 'Reason',
        'ko': '이유',
    },
    'k202': {
        'en': 'How to read a routing trace',
        'ko': '라우팅 기록 읽는 법',
    },
    'k203': {
        'en': 'task',
        'ko': '과제',
    },
    'k204': {
        'en': ' &mdash; synthetic task id.',
        'ko': ' &mdash; 가상 과제의 식별자입니다.',
    },
    'k205': {
        'en': 'task type',
        'ko': '과제 유형',
    },
    'k206': {
        'en': ' &mdash; task type: plan, generate, test, validate or repo_patch.',
        'ko': ' &mdash; 과제 유형: plan(계획), generate(생성), test(테스트), validate(검증), repo_patch(저장소 수정).',
    },
    'k207': {
        'en': 'mode',
        'ko': '모드',
    },
    'k208': {
        'en': 'ordered',
        'ko': 'ordered',
    },
    'k209': {
        'en': ' tries candidates by cost until one passes. ',
        'ko': '는 비용이 낮은 후보부터 차례로 시도합니다. ',
    },
    'k210': {
        'en': 'compare',
        'ko': 'compare',
    },
    'k211': {
        'en': ' checks all candidates in parallel.',
        'ko': '는 모든 후보를 병렬로 비교합니다.',
    },
    'k212': {
        'en': 'chosen',
        'ko': '선택',
    },
    'k213': {
        'en': ' &mdash; the selected placeholder model.',
        'ko': ' &mdash; 선택한 가상 모델입니다.',
    },
    'k214': {
        'en': 'reason',
        'ko': '이유',
    },
    'k215': {
        'en': 'clean-first',
        'ko': 'clean-first',
    },
    'k216': {
        'en': ' first passed, ',
        'ko': ' 첫 시도에 통과, ',
    },
    'k217': {
        'en': 'escalated',
        'ko': 'escalated',
    },
    'k218': {
        'en': ' retried after failure, ',
        'ko': ' 실패 후 다음 모델로 재시도, ',
    },
    'k219': {
        'en': 'compared',
        'ko': 'compared',
    },
    'k220': {
        'en': ' only one passed in parallel, ',
        'ko': ' 병렬 비교에서 한 후보만 통과, ',
    },
    'k221': {
        'en': 'tie-broken',
        'ko': 'tie-broken',
    },
    'k222': {
        'en': ' settled by cost.',
        'ko': ' 동점일 때 비용으로 결정.',
    },
    'k223': {
        'en': 'cost',
        'ko': '비용',
    },
    'k224': {
        'en': 'projected cost of the selected model in USD.',
        'ko': '선택 모델의 예상 비용(미국 달러)입니다.',
    },
    'k225': {
        'en': 'Per-task routing trace',
        'ko': '과제별 라우팅 기록',
    },
    'k226': {
        'en': 'Select a task ID to see the checks',
        'ko': '과제 ID를 선택하면 검사 결과가 표시됩니다',
    },
    'k227': {
        'en': 'Task',
        'ko': '과제',
    },
    'k228': {
        'en': 'Task type',
        'ko': '과제 유형',
    },
    'k229': {
        'en': 'Mode',
        'ko': '모드',
    },
    'k230': {
        'en': 'Selected model',
        'ko': '선택 모델',
    },
    'k231': {
        'en': 'Reason',
        'ko': '이유',
    },
    'k232': {
        'en': 'Cost',
        'ko': '비용',
    },
    'k233': {
        'en': 'Models and policy',
        'ko': '모델과 정책',
    },
    'k234': {
        'en': 'Candidates by task type, lowest cost first',
        'ko': '과제 유형별 후보 모델을 낮은 비용순으로 보기',
    },
    'k235': {
        'en': 'loading&#8230;',
        'ko': '로딩&#8230;',
    },
    'k236': {
        'en': 'Model tiers and roles',
        'ko': '모델별 등급과 역할',
    },
    'k237': {
        'en': 'loading&#8230;',
        'ko': '로딩&#8230;',
    },
    'k238': {
        'en': 'These are fictional models. Prior pass rates and dollar amounts are inputs to the policy, not replay results.',
        'ko': '모두 가상의 모델입니다. 예상 통과율과 비용은 정책에 입력한 값으로 재생 결과와 다릅니다.',
    },
    'k239': {
        'en': 'Back to top',
        'ko': '맨 위로',
    },
    'armKeyTitle': {
        'en': 'What do the strategy IDs mean?',
        'ko': '전략 식별자 읽는 법',
    },
    'modelsCosts': {'en': 'Models and cost', 'ko': '모델과 비용'},
    'timeouts': {'en': 'Timeouts', 'ko': '시간 초과'},
    'limits': {'en': 'Limitations', 'ko': '해석의 한계'},
}

MEASURED = {
    'en': {
        'loading': 'Loading the recorded experiment…',
        'unavailable': 'The measured snapshot is unavailable. Showing the offline replay instead.',
        'eyebrow': 'Experiment 12 / Recorded {date} / Read only',
        'title': 'Which models answered the requests?',
        'armKey': '<code>router-cost</code> means Model Router in Cost mode, <code>router-balanced</code> in Balanced mode and <code>router-quality</code> in Quality mode. The baseline, <code>direct-premium</code>, means calling the premium model directly without routing.',
        'sub': 'One Microsoft Foundry run: 24 coding tasks, four strategies, three attempts each. This page reads the recorded results without making new model calls.',
        'lblCoverage': 'Graded: {graded}/{planned} attempts ({pct})',
        'lblTimeouts': 'Timeouts: {n}',
        'lblUnpriced': 'Unpriced calls:',
        'lblReplay': 'Replay verified',
        'lblSpend': 'Recorded cost: {spend} of a {cap} cap',
        'armsTitle': 'Requested deployments and the models that answered',
        'armsNote': 'A task passed if at least two of three attempts succeeded. Grading coverage counts attempts with a grade, not tasks passed. Model counts exclude timeouts.',
        'requested': 'Requested deployment',
        'selected': 'Answering model × replies',
        'cCost': 'Cost',
        'cPass': 'Tasks passed',
        'cPerPass': 'Cost/pass',
        'cCov': 'Graded',
        'cells': '{n} graded attempts',
        'head': 'In Cost mode the recorded cost was <b>{cheaper}% lower</b> than calling <code>gpt-5.6-sol</code> directly. The pass rate was lower too: <b>{qCost} vs {qPrem}</b>, a gap of {gap} percentage points.',
        'domH': 'Quality mode did not outperform the direct call.',
        'domP': 'It cost {qCostUsd} vs {premUsd} and passed {qQual} of tasks vs {premQual}.',
        'setupTitle': 'How the experiment ran',
        'setupNote': 'The sealed 03D snapshot (published.json) contains masked aggregates, not prompts, model responses or account identifiers.',
        'setEvidence': 'Verification',
        'setBackends': 'Model selection',
        'setWorkload': 'Workload',
        'setRun': 'Run conditions',
        'rosterEvidence': 'For each routed request, Foundry selected one model from its managed list before grading. There was no retry with a stronger model after a failed check. The direct request bypassed the router.',
        'workloadVal': 'curated-24: {tasks} tasks × {arms} strategies × {n} repeats = {cells} attempts',
        'runVal': 'Keyless Entra authentication. Requests ran sequentially by task, repeat, then strategy. Only max_output_tokens was set; temperature used the service default.',
        'backTitle': 'Share of replies by model',
        'backNote': 'Cost mode used grok-4-1-fast-reasoning for every graded reply. Quality mode used only gpt-5 and gpt-5.5. These are observations, not routing rules.',
        'toTitle': 'What happened to the {n} timeouts?',
        'toNote': 'All were HTTP 408 read timeouts on routed requests. A timeout produced no grade or known model, but still counted against the two successes needed to pass a task.',
        'toByArm': 'By strategy',
        'toByTask': 'By task',
        'toN': 'Timeouts',
        'limTitle': 'What this run cannot tell us',
        'limits': [
            '<b>Not a general benchmark.</b> One tenant, one region and 24 tasks give directional evidence only.',
            '<b>Not a model quality ranking.</b> Timeouts affected the pass rates. The snapshot shows aggregate backend counts, not which model answered each prompt.',
            '<b>Not a price quote or invoice.</b> Costs use recorded provider usage and fixed rates. Routed requests include the input markup plus the selected model’s rates.',
        ],
        'caveat': 'Source: published.json',
        'caveatLink': 'Read the experiment report ↗',
        'armLbl': {
            'router-cost': 'Cost mode',
            'router-balanced': 'Balanced mode',
            'direct-premium': 'Direct call',
            'router-quality': 'Quality mode',
        },
    },
    'ko': {
        'loading': '기록된 실험을 불러오는 중입니다…',
        'unavailable': '실측 결과를 불러올 수 없어 오프라인 재생 화면을 표시합니다.',
        'eyebrow': '실험 12 / {date} 측정 / 읽기 전용',
        'title': '어떤 모델이 실제로 응답했을까요?',
        'armKey': '<code>router-cost</code>는 Model Router의 Cost 모드, <code>router-balanced</code>는 Balanced 모드, <code>router-quality</code>는 Quality 모드입니다. 비교 기준인 <code>direct-premium</code>은 라우터를 거치지 않는 프리미엄 모델 직접 호출입니다.',
        'sub': 'Microsoft Foundry에서 코딩 과제 24개를 네 가지 전략으로 각각 세 번씩 시도한 한 차례의 실험입니다. 기록된 결과만 보여 주며 모델을 새로 호출하지 않습니다.',
        'lblCoverage': '채점한 시도: {graded}/{planned}회 ({pct})',
        'lblTimeouts': '시간 초과: {n}회',
        'lblUnpriced': '단가 미확인 호출 수:',
        'lblReplay': '재생 검증됨',
        'lblSpend': '기록된 비용: {spend} (한도 {cap})',
        'armsTitle': '요청한 배포와 실제로 답한 모델',
        'armsNote': '시도 세 번 중 두 번 이상 성공하면 과제 하나를 통과한 것으로 봅니다. 채점 비율은 전체 시도 중 채점한 비율로 과제 통과율과는 다릅니다. 시간 초과는 모델별 응답 횟수에서 제외했습니다.',
        'requested': '요청한 배포',
        'selected': '응답 모델 × 횟수',
        'cCost': '비용',
        'cPass': '통과 과제',
        'cPerPass': '통과당 비용',
        'cCov': '채점한 시도',
        'cells': '채점한 시도 {n}회',
        'head': 'Cost 모드는 <code>gpt-5.6-sol</code> 직접 호출보다 비용이 <b>{cheaper}% 낮았지만</b> 과제 통과율도 <b>{qCost}</b>로 직접 호출({qPrem})보다 {gap}퍼센트포인트 낮았습니다.',
        'domH': 'Quality 모드가 직접 호출보다 나은 결과를 내지는 못했습니다.',
        'domP': '비용은 {qCostUsd}로 직접 호출({premUsd})보다 높았고 과제 통과율은 {qQual}로 직접 호출({premQual})보다 낮았습니다.',
        'setupTitle': '실험 진행 방법',
        'setupNote': '실험 결과를 보존한 03D 스냅샷(published.json)은 집계값만 담고 있습니다. 프롬프트, 응답 내용, 계정 식별자는 공개하지 않습니다.',
        'setEvidence': '검증',
        'setBackends': '모델 선택',
        'setWorkload': '과제 구성',
        'setRun': '실행 조건',
        'rosterEvidence': '요청마다 Foundry가 관리하는 목록에서 모델 하나를 골랐습니다. 채점에 실패해도 상위 모델로 재시도하지 않았습니다. 직접 호출은 라우터를 거치지 않았습니다.',
        'workloadVal': 'curated-24: 과제 {tasks}개 × 전략 {arms}개 × {n}회 반복 = 시도 {cells}회',
        'runVal': '키 없이 Entra로 인증한 뒤 과제, 반복, 전략 순으로 요청했습니다. max_output_tokens만 설정하고 온도는 서비스 기본값을 썼습니다.',
        'backTitle': '각 모델이 응답한 비율',
        'backNote': '채점한 응답을 기준으로 Cost 모드는 모두 grok-4-1-fast-reasoning을, Quality 모드는 gpt-5와 gpt-5.5만 사용했습니다. 이번 실험의 관찰 결과로, 고정된 라우팅 규칙이 아닙니다.',
        'toTitle': '시간 초과 {n}회는 어떻게 집계했나요?',
        'toNote': '모두 라우터를 거친 요청에서 발생한 HTTP 408 읽기 시간 초과입니다. 채점할 응답이 없어 선택된 모델을 알 수 없습니다. 과제 통과 여부를 판단할 때에는 실패한 시도로 셉니다.',
        'toByArm': '전략별',
        'toByTask': '과제별',
        'toN': '시간 초과',
        'limTitle': '이번 실험으로 알 수 없는 점',
        'limits': [
            '<b>일반적인 성능을 보장하지 않습니다.</b> 한 테넌트와 한 리전에서 과제 24개로 확인한 경향입니다.',
            '<b>모델 품질 순위가 아닙니다.</b> 시간 초과가 통과율에 영향을 주었습니다. 집계값만으로는 각 요청에 어떤 모델이 응답했는지 알 수 없습니다.',
            '<b>견적이나 청구서가 아닙니다.</b> 기록된 사용량에 고정 단가를 적용했습니다. 라우터를 거친 요청에는 선택한 모델의 요금과 라우터 입력 할증료가 포함됩니다.',
        ],
        'caveat': '출처: published.json',
        'caveatLink': '실험 보고서 읽기 ↗',
        'armLbl': {
            'router-cost': 'Cost 모드',
            'router-balanced': 'Balanced 모드',
            'direct-premium': '직접 호출',
            'router-quality': 'Quality 모드',
        },
    },
}

EXPERIMENT_I18N = {
    'adaptive': {
        'title': {
            'en': 'Experiment 06: Try one model at a time',
            'ko': '실험 06: 모델을 하나씩 시도하기',
        },
        'summary': {
            'en': 'The same six tasks as experiment 05, without parallel calls. Each task ends up with the same model and pass result.',
            'ko': '실험 05의 과제 여섯 개를 병렬 호출 없이 실행했습니다. 각 과제에서 선택한 모델과 통과 여부는 그대로입니다.',
        },
    },
    'curated': {
        'title': {
            'en': 'Experiment 02: Inspect five decisions',
            'ko': '실험 02: 과제 다섯 개의 선택 과정 살펴보기',
        },
        'summary': {
            'en': 'Follow each choice using hand-written check results. To inspect the steps, uncheck the full workload above and run the replay.',
            'ko': '직접 작성한 검사 결과로 모델을 고릅니다. 위에서 전체 과제 선택을 해제하고 재생하면 선택 과정을 볼 수 있습니다.',
        },
    },
    'ensemble': {
        'title': {
            'en': 'Experiment 05: Compare all candidates',
            'ko': '실험 05: 모든 후보 비교하기',
        },
        'summary': {
            'en': 'Every candidate runs in parallel on all six tasks. The router keeps the cheapest passing answer, but every call adds to the cost.',
            'ko': '과제 여섯 개 모두에서 모든 후보를 병렬로 호출합니다. 통과한 후보 중 가장 저렴한 답만 선택하지만 각 호출에는 비용이 듭니다.',
        },
    },
    'hero': {
        'title': {
            'en': 'Experiment 01: Replay the full workload',
            'ko': '실험 01: 전체 과제 재생하기',
        },
        'summary': {
            'en': 'For 100 synthetic tasks, compare the selected models with the most expensive eligible model for each task.',
            'ko': '가상 과제 100개에서 선택한 모델과 각 과제에 쓸 수 있는 가장 비싼 모델을 비교합니다.',
        },
    },
    'limits': {
        'title': {
            'en': 'Experiment 04: When routing cannot save money',
            'ko': '실험 04: 라우팅으로 비용을 줄일 수 없는 경우',
        },
        'summary': {
            'en': 'Only the most expensive candidate passes each task. Even before adding the other parallel calls, there is no projected saving.',
            'ko': '각 과제에서 가장 비싼 후보만 통과합니다. 다른 병렬 호출의 비용을 더하기 전에도 예상 절감액은 0입니다.',
        },
    },
    'single-call': {
        'title': {
            'en': 'Experiment 07: One call or a second chance?',
            'ko': '실험 07: 단일 호출과 재시도 비교하기',
        },
        'summary': {
            'en': 'Choosing one model by difficulty passes fewer tasks than checking the answers and trying alternatives. Both strategies are simulations, not product measurements.',
            'ko': '난이도에 따라 모델을 하나만 고르면 답을 확인하고 다른 후보도 시도할 때보다 통과율이 낮습니다. 두 전략 모두 모의 실험이며 제품을 실측한 결과가 아닙니다.',
        },
    },
}


# ---------------------------------------------------------------------------
# Compare ("one problem, four strategies") payload — deterministic localization.
#
# ``router.arena`` builds this payload in English from structured facts (the
# approach, its models, the chosen model, pass/fail). Rather than translating the
# finished sentences, :func:`localize_compare` *rebuilds* label and detail from
# those same structured fields, so the English side is reproduced byte-for-byte
# and the Korean side cannot silently drift. Code identifiers — task ids, model
# names, function signatures, literals — are never translated.
# ---------------------------------------------------------------------------

# Authored synthetic problems (samples/prompts/curated-arena.sample.json). The
# English side must stay identical to the fixture; only the Korean is new.
ARENA_PROBLEMS: dict[str, dict[str, dict[str, str]]] = {
    't-0001': {
        'title': {
            'en': 'slugify(title)',
            'ko': 'slugify(title) 구현',
        },
        'prompt': {
            'en': 'Implement slugify(title: str) -> str: lowercase the text, strip surrounding whitespace, and collapse every run of non-alphanumeric characters into a single hyphen, leaving no leading or trailing hyphen. Example: "  Hello,  World! " -> "hello-world".',
            'ko': 'slugify(title: str) -> str를 구현하세요. 텍스트를 소문자로 바꾸고, 앞뒤 공백을 없애고, 영숫자가 아닌 문자가 이어지는 구간을 하이픈 하나로 합치되 맨 앞과 맨 뒤에는 하이픈이 남지 않아야 합니다. 예: "  Hello,  World! " -> "hello-world".',
        },
        'acceptance': {
            'en': 'Collapses repeated separators, trims edge hyphens, and returns an empty string for all-symbol input.',
            'ko': '구분자가 반복되면 하나로 합치고, 양끝 하이픈을 없애며, 기호만 있는 입력에는 빈 문자열을 돌려줍니다.',
        },
    },
    't-0003': {
        'title': {
            'en': 'Patch parse_duration to accept combined units',
            'ko': 'parse_duration이 복합 단위를 받도록 고치기',
        },
        'prompt': {
            'en': 'The repo\'s parse_duration(text: str) -> int helper returns None for combined values like "1h30m" or "2m30s". Patch it to sum consecutive <number><unit> segments (h/m/s) into total seconds, reject empty or malformed input, and keep the existing single-unit tests green.',
            'ko': '저장소의 parse_duration(text: str) -> int 헬퍼는 "1h30m"이나 "2m30s" 같은 복합 값에 None을 돌려줍니다. 연속된 <number><unit> 구간(h/m/s)을 초 단위로 합산하도록 고치고, 비어 있거나 형식이 잘못된 입력은 거부하며, 기존 단일 단위 테스트는 그대로 통과시키세요.',
        },
        'acceptance': {
            'en': '"1h30m" -> 5400, "45s" -> 45, "" and "10x" are rejected, and the existing single-unit tests still pass.',
            'ko': '"1h30m" -> 5400, "45s" -> 45이고, ""와 "10x"는 거부되며, 기존 단일 단위 테스트가 그대로 통과합니다.',
        },
    },
    't-0004': {
        'title': {
            'en': 'Plan cursor pagination for GET /orders',
            'ko': 'GET /orders에 커서 페이지네이션 설계하기',
        },
        'prompt': {
            'en': 'Draft a short implementation plan to add cursor-based pagination to the GET /orders endpoint: the request/response shape, what the opaque cursor encodes, the index/query changes, and how paging stays stable under concurrent inserts.',
            'ko': 'GET /orders에 커서 기반 페이지네이션을 추가하는 짧은 구현 계획을 쓰세요. 요청과 응답 형식, 불투명 커서에 담을 값, 인덱스와 쿼리 변경 사항, 동시에 항목을 추가해도 페이지 순서를 유지하는 방법을 포함하세요.',
        },
        'acceptance': {
            'en': "Names the cursor's fields, the stable ordering key, and the forward/backward paging contract.",
            'ko': '커서에 담기는 필드, 정렬을 고정하는 키, 앞뒤 페이징 계약을 명시합니다.',
        },
    },
    't-0005': {
        'title': {
            'en': 'Review a retry-backoff change',
            'ko': '재시도 백오프 변경 리뷰하기',
        },
        'prompt': {
            'en': "Review a diff that changes an HTTP client's retry loop from a fixed delay to exponential backoff. Decide whether it correctly caps at max_attempts, applies jitter, and stops on non-retryable status codes, and flag anything missing.",
            'ko': 'HTTP 클라이언트의 재시도 루프를 고정 지연에서 지수 백오프로 바꾸는 diff를 리뷰하세요. max_attempts에서 제대로 멈추는지, 지터를 적용하는지, 재시도하면 안 되는 상태 코드에서 중단하는지 판단하고 빠진 것을 지적합니다.',
        },
        'acceptance': {
            'en': 'Judges the max-attempts boundary, the jitter, and the retryable/non-retryable split.',
            'ko': '최대 시도 횟수의 경계값, 지터, 재시도 가능 여부를 확인합니다.',
        },
    },
    't-0006': {
        'title': {
            'en': 'Unit tests for merge_intervals',
            'ko': 'merge_intervals 단위 테스트 작성하기',
        },
        'prompt': {
            'en': 'Write unit tests for merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]], which merges overlapping and adjacent closed intervals. Cover overlap, adjacency (touching endpoints), a fully contained interval, unsorted input, a single interval, and empty input.',
            'ko': '겹치거나 맞닿은 닫힌 구간을 병합하는 merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]의 단위 테스트를 작성하세요. 겹침, 맞닿음(끝점이 같은 경우), 완전히 포함된 구간, 정렬되지 않은 입력, 구간 하나, 빈 입력을 다룹니다.',
        },
        'acceptance': {
            'en': 'Includes empty, single, unsorted, adjacency, and nested-containment cases.',
            'ko': '빈 입력, 구간 하나, 정렬되지 않은 입력, 맞닿음, 포함 관계 경우를 포함합니다.',
        },
    },
}

# ``_teaches`` verdicts from router.arena.
ARENA_TEACHES: dict[str, dict[str, str]] = {
    'easy · cheapest already passes': {
        'en': 'easy · cheapest already passes',
        'ko': '쉬움: 가장 저렴한 모델이 통과',
    },
    'cheapest fails · escalation recovers': {
        'en': 'cheapest fails · escalation recovers',
        'ko': '가장 저렴한 모델은 실패하고 다음 모델이 통과',
    },
    'mixed': {'en': 'mixed', 'ko': '혼합'},
}

# Task-class and difficulty values, shown as *labels* in the compare panel. The
# same raw values stay untranslated in the per-task routing trace, where they are
# read as identifiers and the legend spells them out.
ARENA_CLASSES: dict[str, dict[str, str]] = {
    'plan': {'en': 'plan', 'ko': '계획'},
    'generate': {'en': 'generate', 'ko': '생성'},
    'test': {'en': 'test', 'ko': '테스트'},
    'validate': {'en': 'validate', 'ko': '검증'},
    'repo_patch': {'en': 'repo_patch', 'ko': '저장소 패치'},
}
ARENA_DIFFICULTIES: dict[str, dict[str, str]] = {
    'easy': {'en': 'easy', 'ko': '쉬움'},
    'medium': {'en': 'medium', 'ko': '보통'},
    'hard': {'en': 'hard', 'ko': '어려움'},
    'unspecified': {'en': 'unspecified', 'ko': '미지정'},
}

ARENA_APPROACH_LABELS: dict[str, dict[str, str]] = {
    'cheapest': {'en': 'Cheapest model only', 'ko': '가장 싼 모델만'},
    'premium': {'en': 'Premium model only', 'ko': '프리미엄 모델만'},
    'ensemble': {'en': 'Every candidate (fan-out)', 'ko': '모든 후보 호출(팬아웃)'},
    'router': {
        'en': 'Cheapest-first, escalate on failure',
        'ko': '싼 모델 먼저, 실패하면 올리기',
    },
}

# Detail sentences, keyed by the structured case they describe. ``{model}``,
# ``{count}`` and ``{steps}`` are filled from the payload, never parsed out of
# prose. The English templates must reproduce router.arena verbatim.
ARENA_DETAILS: dict[str, dict[str, str]] = {
    'cheapest.pass': {
        'en': 'One call to the cheapest tier ({model}).',
        'ko': '가장 싼 티어({model})로 한 번 호출합니다.',
    },
    'cheapest.fail': {
        'en': 'One call to the cheapest tier ({model}). It does not pass the checks on this task.',
        'ko': '가장 싼 티어({model})로 한 번 호출합니다. 이 과제에서는 검사를 통과하지 못합니다.',
    },
    'premium': {
        'en': 'One call to the most expensive tier ({model}), with no attempt at a cheaper candidate first.',
        'ko': '가장 비싼 티어({model})로 한 번 호출하며, 더 싼 후보를 먼저 시도하지 않습니다.',
    },
    'ensemble': {
        'en': 'Calls all {count} candidates and keeps the best answer. It reaches the highest task pass rate but pays for every candidate, including the ones it discards \u2014 the extra candidate-call cost.',
        'ko': '후보 {count}개를 모두 호출하고 가장 좋은 답을 남깁니다. 과제 통과율은 가장 높지만 버리는 호출까지 후보 전부에 비용을 냅니다 \u2014 추가 후보 호출 비용입니다.',
    },
    'router.escalated': {
        'en': 'Tries the cheapest candidate first and escalates only after a failed check: {steps}. {model} passed, and only that call is billed.',
        'ko': '가장 싼 후보부터 시도하고 검사에 실패할 때만 올립니다: {steps}. {model}에서 통과했고 그 호출 하나만 청구됩니다.',
    },
    'router.first_try': {
        'en': 'Tries the cheapest candidate first and escalates only after a failed check: {steps}. The cheapest tier {model} passed on the first try.',
        'ko': '가장 싼 후보부터 시도하고 검사에 실패할 때만 올립니다: {steps}. 가장 싼 티어 {model}에서 첫 시도에 통과했습니다.',
    },
    'router.none': {
        'en': 'Tries the cheapest candidate first and escalates only after a failed check: {steps}. No candidate passed.',
        'ko': '가장 싼 후보부터 시도하고 검사에 실패할 때만 올립니다: {steps}. 통과한 후보가 없습니다.',
    },
}


def _detail_case(approach: dict) -> tuple[str, dict[str, object]]:
    """Return the ``ARENA_DETAILS`` key and fill-ins for one approach entry."""
    name = approach.get("approach")
    models = [str(m) for m in (approach.get("models") or [])]
    chosen = approach.get("chosen_model")
    passed = bool(approach.get("passed"))
    if name == "cheapest":
        return ("cheapest.pass" if passed else "cheapest.fail"), {"model": models[0] if models else "\u2014"}
    if name == "premium":
        return "premium", {"model": models[0] if models else "\u2014"}
    if name == "ensemble":
        return "ensemble", {"count": len(models)}
    if name == "router":
        steps = " \u2192 ".join(models) if models else "\u2014"
        if not passed:
            return "router.none", {"steps": steps}
        key = "router.escalated" if len(models) > 1 else "router.first_try"
        return key, {"steps": steps, "model": chosen or (models[-1] if models else "\u2014")}
    raise AssertionError(f"unknown arena approach {name!r}")


def _fill(template: str, values: dict) -> str:
    out = template
    for key, val in values.items():
        out = out.replace("{" + key + "}", str(val))
    return out


def localize_compare(payload: object, locale: str) -> object:
    """Rewrite the ``/compare`` payload's reader-facing prose into ``locale``.

    Rebuilds every label and detail from the payload's own structured fields, so
    applying ``en`` reproduces what :mod:`router.arena` wrote and applying ``ko``
    cannot drift out of sync with it. Task ids, model names, candidate lists,
    numbers and every ``labels`` flag are left exactly as they are.

    Raises when a task has no authored translation or an approach falls outside
    the known cases, so a new problem or a reworded strategy fails the build
    instead of leaking English into ``/ko/demo/``.
    """
    if locale not in LOCALES:
        raise ValueError(f"unknown demo locale {locale!r} (expected en or ko)")
    if not isinstance(payload, dict):
        return payload

    def _label(table: dict, value: str, what: str) -> str:
        entry = table.get(value)
        if not entry:
            raise AssertionError(f"compare payload has an untranslated {what}: {value!r}")
        return entry[locale]

    for arena in (payload.get("arenas") or {}).values():
        if not isinstance(arena, dict):
            continue
        tid = str(arena.get("task_id") or "")
        arena["class"] = _label(ARENA_CLASSES, str(arena.get("class") or ""), "task class")
        arena["difficulty"] = _label(
            ARENA_DIFFICULTIES, str(arena.get("difficulty") or ""), "difficulty"
        )
        problem = arena.get("problem")
        if isinstance(problem, dict):
            fields = ARENA_PROBLEMS.get(tid)
            if not fields:
                raise AssertionError(f"compare payload has an untranslated problem: {tid!r}")
            for field in ("title", "prompt", "acceptance"):
                if problem.get(field):
                    problem[field] = fields[field][locale]
        for approach in arena.get("approaches") or []:
            if not isinstance(approach, dict):
                continue
            approach["label"] = _label(
                ARENA_APPROACH_LABELS, str(approach.get("approach") or ""), "approach"
            )
            key, values = _detail_case(approach)
            approach["detail"] = _fill(ARENA_DETAILS[key][locale], values)

    for entry in payload.get("tasks") or []:
        if not isinstance(entry, dict):
            continue
        tid = str(entry.get("task_id") or "")
        entry["class"] = _label(ARENA_CLASSES, str(entry.get("class") or ""), "task class")
        entry["difficulty"] = _label(
            ARENA_DIFFICULTIES, str(entry.get("difficulty") or ""), "difficulty"
        )
        if entry.get("title"):
            fields = ARENA_PROBLEMS.get(tid)
            if not fields:
                raise AssertionError(f"compare payload has an untranslated problem: {tid!r}")
            entry["title"] = fields["title"][locale]
        if entry.get("teaches"):
            entry["teaches"] = _label(ARENA_TEACHES, str(entry["teaches"]), "teaches verdict")
    return payload


# ---------------------------------------------------------------------------
# Prose the browser builds at render time from a payload (so it cannot live in
# ``DEMO_STRINGS``, which only covers the static template). Injected once per
# locale as ``window.__D_STR__``; ``{name}`` placeholders are filled by the same
# ``mfmt`` helper the measured tab uses.
#
# ``checkLabels`` maps an experiment contract's raw check key to a reader label.
# The payload keeps the raw key untouched — the dashboard shows it as code next
# to the label — so nothing that consumes ``/experiments`` has to change.
# ---------------------------------------------------------------------------
DYNAMIC = {
    'en': {
        'healthOk': 'Offline data ready',
        'healthBad': 'Data check failed',
        'healthErr': 'Data unavailable',
        'policyVer': 'Policy v',
        'policyError': 'Could not load the routing policy. Reload to try again.',
        'priorPass': 'Prior pass rate',
        'reasoning': 'Reasoning:',
        'clsSaved': '{pct} saved',
        'cliffRouted': 'routed {usd}',
        'setMeta': '— {n} deployments · {source}',
        'setRunFailed': 'the candidate-set run failed',
        'setRunBtn': 'Run selection (recorded)',
        'setPicked': 'router picked: {mix}',
        'clsFooter': '{routed} selected vs {base} priciest / {n} tasks',
        'modelTasks': '{n} tasks / {usd}',
        'modeTasks': '{n} tasks',
        'swFanOut': '{n}/{total} parallel',
        'swThreshold': 'threshold {v}',
        'fullWorkload': 'Ready: 100 tasks',
        'sampleWorkload': 'Ready: 5 examples',
        'progRouting': 'Routing…',
        'progRouted': 'Routed {i}/{n}',
        'progDone': 'Replayed {n} tasks',
        'progError': 'Could not load the replay. Try again.',
        'covWarn': 'The task pass rate dropped. Fewer tasks passed, so the cost difference is not an equivalent saving.',
        'covPill': 'Pass rate ',
        'usageSplit': 'Cheap tiers carried the volume on <b>{cheapN}</b> tasks ({cheap}). The top tier, <b>{top}</b>, handled <b>{topN}</b>.',
        'takeaway': 'Task pass rates: cheapest only {mini}, priciest only {prem}, routed {mix}. Compare costs at the same pass rate.',
        'frontierAxis': 'task pass rate',
        'frontierZone': 'both-win zone',
        'frontierAria': 'Projected cost in dollars versus task pass rate for five strategies',
        'frontierMix': 'Routed',
        'frontierMini': 'Cheapest only',
        'frontierPremium': 'Priciest only',
        'frontierAll': 'All in parallel',
        'frontierSingle': 'Single call',
        'cliffDrop': 'task pass rate −{pts} percentage points',
        'cliffTake': 'The projected cost fell from {seed} to {cand}, but the pass rate fell by {pts} percentage points. That is dropped work, not savings.',
        'sweepAria': 'The extra cost of parallel comparisons falls to zero. The task pass rate and selected cost stay flat.',
        'sweepDrop': 'Extra parallel cost: {from} → {to}',
        'heroSub': 'With cheap-first routing or parallel comparison, {accepted} of {tasks} tasks passed. {topN} needed the top tier ({top}).',
        'allAttempts': 'Counting failures and discarded answers, all {n} attempts would cost {usd}.',
        'attemptsUnavailable': 'Some attempts lack a price. The total for all attempts is unavailable.',
        'attempt': 'Attempt {n}',
        'candidate': 'Parallel candidate',
        'selected': '✓ Passed and selected',
        'checks': {'applies': 'patch', 'compiles': 'build', 'tests_pass': 'tests', 'lint_pass': 'lint'},
        'failedChecks': 'Failed: {checks}',
        'reasons': {
            'clean-first': 'The cheapest candidate passed all four checks on the first try.',
            'escalated': 'The router tried models in order of price and stopped at the first one to pass every check.',
            'compared': 'The router checked all candidates in parallel. Only one passed every check.',
            'tie-broken': 'The router checked all candidates in parallel and chose the least expensive one that passed.',
        },
        'journeyVerdict': 'Reproduction passed',
        'journeyMeta': '{tasks} tasks / <code>measured=false</code>',
        'aUnitS': ' s',
        'aUnitMs': ' ms',
        'aPath': '{id} / {difficulty}. Try the cheapest candidate first, then move up only if a check fails.',
        'aRowCost': 'Cost',
        'aRowLatency': 'Time',
        'aPass': '✓ Passed',
        'aFail': '✗ Failed',
        'aWinCost': 'lowest',
        'aWinLatency': 'fastest',
        'aAcceptance': 'Pass criteria: ',
        'aVerdictEasy': 'The cheapest model passes on the first try. Running more models would add cost without changing the result.',
        'aVerdictRouter': 'The router stops at the first passing model.',
        'aVerdictRatio': ' Premium alone costs <b>{ratio}×</b> as much as the selected model.',
        'aVerdictEqual': ' It ends up selecting the premium model, so there is no projected saving.',
        'aVerdictEnsemble': ' Running all candidates costs <b>{usd}</b>.',
        'aVerdictLatency': ' Sequential attempts take longer than going straight to premium.',
        'aVerdictNone': 'No candidate passed all the checks in sequence.',
        'eUnavailable': 'Experiment results unavailable.',
        'hUnavailable': 'History unavailable.',
        'eKpiPass': 'task pass rate',
        'eKpiRouted': 'selected cost',
        'eKpiSaved': 'projected saving vs priciest',
        'eKpiTasks': 'tasks',
        'eKpiFanout': 'fan-out tasks',
        'eRepro': 'reproducible ✓',
        'eReproFail': 'reproduction FAILED',
        'eFanout': 'Parallel comparisons on {n} tasks: <b>{spend}</b> for all candidates vs <b>{winners}</b> for the models kept. That is <b>{extra}</b> extra, or {ratio}× the selected cost in total.',
        'hPass': 'PASS',
        'hFail': 'FAIL',
        'hEmpty': 'no recorded runs yet',
        'checkLabels': {
            'coverage': 'task pass rate',
            'savings': 'savings vs priciest per task',
            'tasks': 'tasks',
            'fanout_tax_ceiling': 'extra candidate-call cost limit',
            'savings_ceiling': 'savings ceiling',
            'escalation_gain': 'pass-rate gain from escalation',
        },
        'checkTerms': [['tax ', 'extra candidate calls ']],
    },
    'ko': {
        'healthOk': '오프라인 데이터 준비 완료',
        'healthBad': '데이터 확인 실패',
        'healthErr': '데이터를 불러올 수 없습니다',
        'policyVer': '정책 v',
        'policyError': '라우팅 정책을 불러오지 못했습니다. 페이지를 새로 고치세요.',
        'priorPass': '예상 통과율',
        'reasoning': '추론 수준:',
        'clsSaved': '{pct} 절감',
        'cliffRouted': '라우팅 {usd}',
        'setMeta': '— 배포 {n}개 / {source}',
        'setRunFailed': '후보 모델 세트 실행에 실패했습니다',
        'setRunBtn': '선택 실행(기록됨)',
        'setPicked': '라우터가 고른 모델: {mix}',
        'clsFooter': '선택 모델 {routed} / 최고가 모델 {base} / 과제 {n}개',
        'modelTasks': '과제 {n}개 / {usd}',
        'modeTasks': '과제 {n}개',
        'swFanOut': '{total}개 중 {n}개 병렬',
        'swThreshold': '임계값 {v}',
        'fullWorkload': '전체 과제 100개 재생 준비',
        'sampleWorkload': '예시 5개 재생 준비',
        'progRouting': '라우팅 중…',
        'progRouted': '라우팅 {i}/{n}',
        'progDone': '과제 {n}개 재생 완료',
        'progError': '재생 데이터를 불러오지 못했습니다. 다시 시도하세요.',
        'covWarn': '통과한 과제 수가 줄었습니다. 통과율이 달라졌으므로 비용 차이를 그대로 절감액으로 볼 수 없습니다.',
        'covPill': '통과율 ',
        'usageSplit': '저비용 모델({cheap})은 과제 <b>{cheapN}</b>개, 최상위 모델({top})은 <b>{topN}</b>개를 처리했습니다.',
        'takeaway': '과제 통과율은 최저가 모델만 쓸 때 {mini}, 최고가 모델만 쓸 때 {prem}, 라우팅을 적용할 때 {mix}입니다. 통과율이 같은 조건에서 비용을 비교하세요.',
        'frontierAxis': '과제 통과율',
        'frontierZone': '같은 통과율, 낮은 비용',
        'frontierAria': '다섯 가지 전략의 예상 비용(달러)과 과제 통과율 비교',
        'frontierMix': '라우팅 적용',
        'frontierMini': '최저가 모델만',
        'frontierPremium': '최고가 모델만',
        'frontierAll': '전체 병렬 호출',
        'frontierSingle': '단일 호출',
        'cliffDrop': '과제 통과율 −{pts}퍼센트포인트',
        'cliffTake': '예상 비용이 {seed}에서 {cand}로 줄었지만 통과율도 {pts}퍼센트포인트 낮아졌습니다. 과제를 덜 해결한 결과이므로 비용 절감으로 볼 수 없습니다.',
        'sweepAria': '병렬 비교에 든 추가 비용은 0으로 줄었고 과제 통과율과 선택한 답의 비용은 그대로입니다.',
        'sweepDrop': '병렬 비교 추가 비용 {from} → {to}',
        'heroSub': '저렴한 모델부터 시도하거나 모든 후보를 비교해 과제 {tasks}개 중 {accepted}개를 통과했습니다. 최상위 모델({top})이 필요했던 과제는 {topN}개입니다.',
        'allAttempts': '실패한 시도와 선택하지 않은 답까지 {n}번의 시도를 모두 더하면 {usd}입니다.',
        'attemptsUnavailable': '일부 시도의 가격이 없어 전체 비용을 계산할 수 없습니다.',
        'attempt': '{n}차 시도',
        'candidate': '병렬 비교 후보',
        'selected': '✓ 통과 후 선택',
        'checks': {'applies': '패치 적용', 'compiles': '빌드', 'tests_pass': '테스트', 'lint_pass': '린트'},
        'failedChecks': '실패 항목: {checks}',
        'reasons': {
            'clean-first': '가장 저렴한 후보가 첫 시도에 네 가지 검사를 모두 통과했습니다.',
            'escalated': '비용이 낮은 후보부터 순서대로 시도해 모든 검사를 처음 통과한 모델을 골랐습니다.',
            'compared': '모든 후보를 병렬로 비교했습니다. 모든 검사를 통과한 모델은 하나뿐입니다.',
            'tie-broken': '모든 후보를 병렬로 비교해 검사를 통과한 모델 중 가장 저렴한 모델을 골랐습니다.',
        },
        'journeyVerdict': '재현 통과',
        'journeyMeta': '과제 {tasks}개 / <code>measured=false</code>',
        'aUnitS': '초',
        'aUnitMs': 'ms',
        'aPath': '{id} / 난이도 {difficulty}. 가장 저렴한 후보부터 시도하고 검사를 통과하지 못할 때만 다음 모델을 시도합니다.',
        'aRowCost': '비용',
        'aRowLatency': '시간',
        'aPass': '✓ 통과',
        'aFail': '✗ 실패',
        'aWinCost': '최저',
        'aWinLatency': '최단',
        'aAcceptance': '통과 기준: ',
        'aVerdictEasy': '가장 저렴한 모델이 첫 시도에 통과했습니다. 다른 모델을 더 호출해도 결과는 같고 비용만 늘어납니다.',
        'aVerdictRouter': '라우터는 처음 통과한 모델에서 멈춥니다.',
        'aVerdictRatio': ' 프리미엄 모델만 쓰면 선택한 모델의 <b>{ratio}배</b>가 듭니다.',
        'aVerdictEqual': ' 결국 프리미엄 모델을 선택하므로 예상 절감액은 없습니다.',
        'aVerdictEnsemble': ' 모든 후보를 호출할 때의 예상 비용은 <b>{usd}</b>입니다.',
        'aVerdictLatency': ' 순서대로 시도하면 프리미엄 모델을 바로 호출할 때보다 오래 걸립니다.',
        'aVerdictNone': '순차 시도에서 모든 검사를 통과한 후보가 없습니다.',
        'eUnavailable': '실험 결과를 불러올 수 없습니다.',
        'hUnavailable': '실험 이력을 불러올 수 없습니다.',
        'eKpiPass': '과제 통과율',
        'eKpiRouted': '선택 모델 비용',
        'eKpiSaved': '최고가 모델 대비 예상 절감률',
        'eKpiTasks': '과제 수',
        'eKpiFanout': '팬아웃 과제',
        'eRepro': '재현 가능 ✓',
        'eReproFail': '재현 실패',
        'eFanout': '과제 {n}개에서 병렬로 비교했습니다. 모든 후보의 예상 비용은 <b>{spend}</b>이며 선택된 모델의 비용(<b>{winners}</b>)보다 <b>{extra}</b> 더 듭니다. 총비용은 선택된 모델 비용의 {ratio}배입니다.',
        'hPass': '통과',
        'hFail': '실패',
        'hEmpty': '기록된 실행이 아직 없습니다',
        'checkLabels': {
            'coverage': '통과율',
            'savings': '과제별 최고가 모델 대비 절감',
            'tasks': '과제 수',
            'fanout_tax_ceiling': '추가 후보 호출 비용 상한',
            'savings_ceiling': '절감 상한',
            'escalation_gain': '에스컬레이션으로 얻은 통과율',
        },
        'checkTerms': [
            ['tax ', '추가 후보 호출 비용 '],
            ['observe-then-escalate ', '에스컬레이션 '],
            ['percentage points', '퍼센트포인트'],
        ],
    },
}


def dynamic_payload(locale: str) -> dict:
    """Single-locale table for browser-built prose, injected as ``window.__D_STR__``."""
    if locale not in LOCALES:
        raise ValueError(f"unknown demo locale {locale!r} (expected en or ko)")
    return DYNAMIC[locale]


# ---------------------------------------------------------------------------
# Model-catalog prose from ``/policy``. The demo renders each tier's name, its
# reasoning level and its one-line role, so all three need a Korean side. Model
# ids are placeholder identifiers and stay as they are.
# ---------------------------------------------------------------------------
CATALOG_TIERS: dict[str, dict[str, str]] = {
    'Lightweight': {'en': 'Lightweight', 'ko': '경량'},
    'Efficient coder': {'en': 'Efficient coder', 'ko': '효율형 코더'},
    'Balanced': {'en': 'Balanced', 'ko': '균형형'},
    'Reasoning': {'en': 'Reasoning', 'ko': '추론형'},
    'Premium frontier': {'en': 'Premium frontier', 'ko': '프리미엄 최상위'},
}
CATALOG_REASONING: dict[str, dict[str, str]] = {
    'minimal': {'en': 'minimal', 'ko': '최소'},
    'light': {'en': 'light', 'ko': '가벼움'},
    'moderate': {'en': 'moderate', 'ko': '보통'},
    'high': {'en': 'high', 'ko': '높음'},
    'maximum': {'en': 'maximum', 'ko': '최대'},
}
CATALOG_ROLES: dict[str, dict[str, str]] = {
    'mini-fast': {
        'en': 'Cheapest, lowest-latency tier. Handles simple, high-volume work (short generation, quick validation) where deep reasoning is not needed.',
        'ko': '가장 저렴하고 응답이 빠릅니다. 짧은 생성이나 빠른 검증처럼 단순한 작업을 대량으로 처리합니다.',
    },
    'swift-coder': {
        'en': 'Low-cost, code-specialized tier. Good default for straightforward code generation and small edits before escalating to a pricier model.',
        'ko': '코드에 특화된 저비용 모델입니다. 간단한 코드 생성과 작은 수정을 먼저 맡깁니다.',
    },
    'balanced-pro': {
        'en': 'General-purpose mid tier. The everyday quality/cost trade-off used when the lightweight tier is not reliable enough.',
        'ko': '품질과 비용을 절충한 범용 모델입니다. 경량 모델의 결과가 충분하지 않을 때 사용합니다.',
    },
    'deep-reasoner': {
        'en': 'Higher-cost tier for deliberate, multi-step reasoning on hard planning or repository-patch tasks where correctness matters more than price.',
        'ko': '비용이 더 드는 티어로, 가격보다 정확성이 중요한 어려운 계획이나 저장소 패치 과제에서 여러 단계를 신중히 추론합니다.',
    },
    'premium-max': {
        'en': 'Maximum-capability ceiling and the most expensive tier. Reserved for the hardest tasks whose value clearly justifies the extra spend.',
        'ko': '가장 비싼 모델입니다. 추가 비용을 감수할 만큼 어려운 과제에만 배정합니다.',
    },
}


def localize_policy(payload: object, locale: str) -> object:
    """Translate the ``/policy`` catalog prose (tier, reasoning level, role).

    Model ids, class names, versions and every numeric prior are untouched. An
    unknown tier, level or model fails loudly so a catalog change cannot leak
    English into ``/ko/demo/``.
    """
    if locale not in LOCALES:
        raise ValueError(f"unknown demo locale {locale!r} (expected en or ko)")
    if not isinstance(payload, dict):
        return payload

    def _entry(entry: dict) -> None:
        model = str(entry.get("model") or "")
        for field, table, key in (
            ("tier", CATALOG_TIERS, str(entry.get("tier") or "")),
            ("reasoning", CATALOG_REASONING, str(entry.get("reasoning") or "")),
            ("role", CATALOG_ROLES, model),
        ):
            if not entry.get(field):
                continue
            pair = table.get(key)
            if not pair:
                raise AssertionError(
                    f"policy catalog has an untranslated {field}: {key!r} ({model})"
                )
            entry[field] = pair[locale]

    for entry in payload.get("catalog") or []:
        if isinstance(entry, dict):
            _entry(entry)
    # The same tier prose is repeated per class in the routing table.
    for candidates in (payload.get("classes") or {}).values():
        for entry in candidates or []:
            if isinstance(entry, dict):
                _entry(entry)
    return payload


def validate() -> None:
    """Fail loudly if the catalog is incomplete or a locale would leak.

    Enforced invariants (the build calls this before every render):
      * every ``DEMO_STRINGS`` entry has a non-empty ``en`` and ``ko``;
      * a ``SHARED_KEYS`` entry is identical on both sides (a shared identifier);
      * a non-shared entry actually differs (a forgotten translation is an error);
      * no ``en`` value carries Korean (English-demo purity);
      * ``MEASURED`` has both locales with matching keys, equal-length ``limits``
        and an ``armLbl`` for every arm; no ``en`` measured string has Korean;
      * every ``EXPERIMENT_I18N`` entry has en+ko title/summary, en Korean-free.
    """
    for key, pair in DEMO_STRINGS.items():
        en_v, ko_v = pair.get("en", ""), pair.get("ko", "")
        if not en_v or not ko_v:
            raise AssertionError(f"demo string {key!r} missing a locale (en/ko)")
        if _HANGUL.search(en_v):
            raise AssertionError(f"demo string {key!r} en side carries Korean")
        if key in SHARED_KEYS:
            if en_v != ko_v:
                raise AssertionError(f"shared demo string {key!r} differs across locales")
        elif en_v == ko_v:
            raise AssertionError(f"demo string {key!r} is untranslated (en == ko)")

    en_m, ko_m = MEASURED["en"], MEASURED["ko"]
    if set(en_m) != set(ko_m):
        raise AssertionError("MEASURED en/ko key sets differ")
    if len(en_m["limits"]) != len(ko_m["limits"]):
        raise AssertionError("MEASURED limits differ in length across locales")
    arms = set(en_m["armLbl"])
    if arms != set(ko_m["armLbl"]):
        raise AssertionError("MEASURED armLbl arms differ across locales")
    for locale in LOCALES:
        payload = MEASURED[locale]
        for mkey, val in payload.items():
            texts = val if isinstance(val, list) else (
                list(val.values()) if isinstance(val, dict) else [val])
            if locale == "en" and any(_HANGUL.search(t) for t in texts):
                raise AssertionError(f"MEASURED en.{mkey} carries Korean")

    for name, fields in EXPERIMENT_I18N.items():
        for field in ("title", "summary"):
            pair = fields.get(field, {})
            if not pair.get("en") or not pair.get("ko"):
                raise AssertionError(f"experiment {name!r} {field} missing a locale")
            if _HANGUL.search(pair["en"]):
                raise AssertionError(f"experiment {name!r} {field} en carries Korean")

    for table, what in (
        (ARENA_TEACHES, "teaches"),
        (ARENA_CLASSES, "class"),
        (ARENA_DIFFICULTIES, "difficulty"),
        (ARENA_APPROACH_LABELS, "approach label"),
        (ARENA_DETAILS, "approach detail"),
    ):
        for key, pair in table.items():
            if not pair.get("en") or not pair.get("ko"):
                raise AssertionError(f"arena {what} {key!r} missing a locale")
            if _HANGUL.search(pair["en"]):
                raise AssertionError(f"arena {what} {key!r} en carries Korean")
    for tid, fields in ARENA_PROBLEMS.items():
        for field in ("title", "prompt", "acceptance"):
            pair = fields.get(field, {})
            if not pair.get("en") or not pair.get("ko"):
                raise AssertionError(f"arena problem {tid!r} {field} missing a locale")
            if _HANGUL.search(pair["en"]):
                raise AssertionError(f"arena problem {tid!r} {field} en carries Korean")

    for table, what in (
        (CATALOG_TIERS, "catalog tier"),
        (CATALOG_REASONING, "catalog reasoning level"),
        (CATALOG_ROLES, "catalog role"),
    ):
        for key, pair in table.items():
            if not pair.get("en") or not pair.get("ko"):
                raise AssertionError(f"{what} {key!r} missing a locale")
            if _HANGUL.search(pair["en"]):
                raise AssertionError(f"{what} {key!r} en carries Korean")

    en_d, ko_d = DYNAMIC["en"], DYNAMIC["ko"]
    if set(en_d) != set(ko_d):
        raise AssertionError("DYNAMIC en/ko key sets differ")
    if set(en_d["checkLabels"]) != set(ko_d["checkLabels"]):
        raise AssertionError("DYNAMIC checkLabels keys differ across locales")
    for dkey, val in en_d.items():
        texts = (
            list(val.values()) if isinstance(val, dict)
            else ([t for pair in val for t in pair] if isinstance(val, list) else [val])
        )
        if any(_HANGUL.search(t) for t in texts):
            raise AssertionError(f"DYNAMIC en.{dkey} carries Korean")


def render_demo_prose(template: str, locale: str) -> str:
    """Resolve every ``@@key@@`` marker in ``template`` to ``locale``.

    Raises if the locale is unknown, a marker has no catalog entry, or any
    marker survives — so a stale template or a dropped key fails the build.
    """
    if locale not in LOCALES:
        raise ValueError(f"unknown demo locale {locale!r} (expected en or ko)")
    validate()
    out = template
    for key, pair in DEMO_STRINGS.items():
        out = out.replace("@@" + key + "@@", pair[locale])
    if "@@" in out:
        leftover = sorted(set(re.findall(r"@@(\w+)@@", out)))
        raise AssertionError(f"unresolved demo markers after render: {leftover}")
    return out


def measured_payload(locale: str) -> dict:
    """Single-locale measured-tab payload injected as ``window.__M_STR__``."""
    if locale not in LOCALES:
        raise ValueError(f"unknown demo locale {locale!r} (expected en or ko)")
    return MEASURED[locale]


def localize_experiments(payload: object, locale: str) -> object:
    """Rewrite experiment ``title``/``summary``/``metrics.title`` in an
    ``/experiments`` or ``/metrics/history`` payload to ``locale``.

    The catalog is the source of truth: an experiment carrying prose with no
    ``EXPERIMENT_I18N`` entry is left untouched, and the caller (the build)
    asserts the English demo JSON is Korean-free, so a missing translation
    fails the build rather than leaking Korean into ``/demo/``.
    """
    if locale not in LOCALES:
        raise ValueError(f"unknown demo locale {locale!r} (expected en or ko)")

    def _apply(entry: dict) -> None:
        name = entry.get("name") or entry.get("experiment")
        fields = EXPERIMENT_I18N.get(name)
        if not fields:
            return
        if "title" in entry and fields.get("title"):
            entry["title"] = fields["title"][locale]
        if "summary" in entry and fields.get("summary"):
            entry["summary"] = fields["summary"][locale]
        metrics = entry.get("metrics")
        if isinstance(metrics, dict) and "title" in metrics and fields.get("title"):
            metrics["title"] = fields["title"][locale]
        checks = entry.get("checks")
        if isinstance(checks, list):
            replacements = DYNAMIC[locale]["checkTerms"]
            for check in checks:
                if not isinstance(check, dict) or not isinstance(check.get("detail"), str):
                    continue
                detail = check["detail"]
                for source, replacement in replacements:
                    detail = detail.replace(source, replacement)
                check["detail"] = detail

    if isinstance(payload, dict):
        for coll in ("experiments", "history"):
            items = payload.get(coll)
            if isinstance(items, list):
                for entry in items:
                    if isinstance(entry, dict):
                        _apply(entry)
    return payload
