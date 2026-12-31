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
        'ko': '모델 선택 데모 | Foundry 라우팅 랩',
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
        'en': 'How the router picks a model for each task',
        'ko': '과제마다 모델을 고르는 과정',
    },
    'k011': {
        'en': 'The tasks, models and rates are made up. The replay calls no models and costs nothing.',
        'ko': '과제와 모델, 요율은 모두 예제용입니다. 재생해도 모델을 호출하지 않고 요금도 나오지 않습니다.',
    },
    'k012': {
        'en': 'On this page',
        'ko': '이 페이지 목차',
    },
    'k013': {
        'en': 'Cost of selected models',
        'ko': '선택한 모델의 비용',
    },
    'k014': {
        'en': 'Run replay',
        'ko': '재생하기',
    },
    'k015': {
        'en': 'All 100 tasks',
        'ko': '전체 과제 100개',
    },
    'k016': {
        'en': 'Uncheck to replay 5 examples',
        'ko': '선택을 해제하면 예제 5개만 재생합니다',
    },
    'k017': {
        'en': 'Saving on selected models',
        'ko': '선택한 모델 기준 절감률',
    },
    'k018': {
        'en': 'Most expensive candidate per task',
        'ko': '과제마다 가장 비싼 후보를 쓸 때',
    },
    'k019': {
        'en': 'Savings depend on the workload mix and the rates we assumed.',
        'ko': '절감률은 과제 구성과 가정한 요율에 따라 달라집니다.',
    },
    'k020': {
        'en': 'Why this model was picked',
        'ko': '이 모델을 선택한 이유',
    },
    'k021': {
        'en': 'All passed',
        'ko': '모두 통과',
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
        'en': 'See all routing decisions',
        'ko': '과제별 선택 기록 보기',
    },
    'k025': {
        'en': 'Measurement protocol',
        'ko': '측정 절차 보기',
    },
    'k026': {
        'en': 'Star on GitHub ↗',
        'ko': 'GitHub에서 스타 누르기 ↗',
    },
    'k027': {
        'en': 'Star on GitHub (opens the repository in a new tab)',
        'ko': 'GitHub에서 스타 누르기 (새 탭에서 저장소가 열립니다)',
    },
    'k031': {
        'en': 'Largest cost ratio among passing tasks',
        'ko': '통과한 과제 중 비용 배수가 가장 큰 과제',
    },
    'k033': {
        'en': 'Selected model',
        'ko': '선택한 모델',
    },
    'k034': {
        'en': 'most expensive / selected',
        'ko': '가장 비싼 후보 / 선택한 모델',
    },
    'k035': {
        'en': 'Most expensive candidate',
        'ko': '가장 비싼 후보',
    },
    'k036': {
        'en': 'This is the largest ratio in the replay, and the average is smaller. It is calculated before rounding.',
        'ko': '재생한 과제 중 배수가 가장 큰 예라서 평균은 이보다 작습니다. 반올림하기 전 비용으로 계산했습니다.',
    },
    'k037': {
        'en': 'Try one task',
        'ko': '과제 하나 비교',
    },
    'k038': {
        'en': 'Comparing four approaches on one task',
        'ko': '과제 하나를 네 방식으로 비교하기',
    },
    'k039': {
        'en': 'Five examples, separate from the 100-task replay',
        'ko': '재생하는 과제 100개와는 별개인 예제 5개',
    },
    'k040': {
        'en': 'Choose an example',
        'ko': '예제 선택',
    },
    'k047': {
        'en': "This is an offline projection over synthetic data. Trying candidates in order counts only the selected model's cost, and calling every candidate counts them all. Times are estimated from token counts. The lowest cost and the fastest time are marked only among approaches that passed.",
        'ko': '합성 데이터로 오프라인에서 계산한 값입니다. 순서대로 시도할 때는 선택한 모델의 비용만, 모든 후보를 호출할 때는 전체 비용을 표시합니다. 시간은 토큰 수로 추정했습니다. 가장 저렴한 방식과 가장 빠른 방식은 통과한 방식 중에서만 표시합니다.',
    },
    'k052': {
        'en': 'The only panel that makes paid calls',
        'ko': '유료 호출은 이 패널에서만 합니다',
    },
    'k053': {
        'en': 'Measure your own Foundry deployments ',
        'ko': '내 Foundry 배포 측정하기 ',
    },
    'k054': {
        'en': 'You opened this panel with ',
        'ko': '이 화면은 ',
    },
    'k055': {
        'en': 'cost-router dashboard --live',
        'ko': 'cost-router dashboard --live',
    },
    'k056': {
        'en': ' on your own machine. It reads the Foundry connection from environment variables, so ',
        'ko': ' 명령으로 내 컴퓨터에서 연 것입니다. Foundry 연결 정보는 환경 변수에서 읽기 때문에 ',
    },
    'k057': {
        'en': 'there are no credential fields here',
        'ko': '자격 증명을 입력하는 칸이 없습니다',
    },
    'k058': {
        'en': '. Check the prompts and the dry-run cost first. ',
        'ko': '. 보낼 프롬프트와 모의 실행 비용을 먼저 확인하세요. ',
    },
    'k059': {
        'en': 'Nothing is billed before you approve',
        'ko': '승인하기 전에는 요금이 나오지 않습니다',
    },
    'k060': {
        'en': '. Paid calls start only after you tick the approval box and click ',
        'ko': '. 승인란에 체크하고 ',
    },
    'k061': {
        'en': 'approve &amp; run',
        'ko': '승인 후 실행',
    },
    'k062': {
        'en': '. The public site never shows this panel and never makes paid calls.',
        'ko': ' 버튼을 눌러야 유료 호출이 시작됩니다. 공개 사이트에는 이 화면이 나오지 않으며, 유료 호출도 하지 않습니다.',
    },
    'k063': {
        'en': '1. Connection',
        'ko': '1. 연결 상태',
    },
    'k064': {
        'en': 'Loading the connection status&#8230;',
        'ko': '연결 상태를 불러오는 중입니다&#8230;',
    },
    'k065': {
        'en': '2. Prompts &amp; dry-run cost (no calls made)',
        'ko': '2. 프롬프트와 모의 실행 비용 (호출 없음)',
    },
    'k066': {
        'en': 'Loading the prompts&#8230;',
        'ko': '프롬프트를 불러오는 중입니다&#8230;',
    },
    'k067': {
        'en': '3. Approve the paid run',
        'ko': '3. 유료 실행 승인',
    },
    'k068': {
        'en': 'Loading the run plan&#8230;',
        'ko': '실행 계획을 불러오는 중입니다&#8230;',
    },
    'k069': {
        'en': 'Budget cap (USD)',
        'ko': '예산 한도 (USD)',
    },
    'k070': {
        'en': ' I approve this exact plan and the paid calls in it',
        'ko': ' 위 계획 그대로 유료 호출하는 데 동의합니다',
    },
    'k071': {
        'en': 'approve &amp; run',
        'ko': '승인 후 실행',
    },
    'k072': {
        'en': "A run starts only after you approve the plan and its budget check passes. The limit is the budget in the plan above, and typing an amount here doesn't change it. ",
        'ko': '계획을 승인하고 예산 확인을 통과해야 실행이 시작됩니다. 지출 한도는 위 계획에 적힌 예산이고, 여기에 금액을 입력해도 바뀌지 않습니다. ',
    },
    'k073': {
        'en': 'A run starts as measured=false',
        'ko': '실행을 시작할 때는 measured=false입니다',
    },
    'k074': {
        'en': '. It changes to measured=true only after every call has finished and replaying the saved record gives the same result.',
        'ko': '. 모든 호출이 끝나고 저장한 기록을 재생한 결과가 일치해야 measured=true로 바뀝니다.',
    },
    'k075': {
        'en': '4. Progress ',
        'ko': '4. 진행 상황 ',
    },
    'k076': {
        'en': 'abort run',
        'ko': '실행 중단',
    },
    'k077': {
        'en': '5. Saved record (read back from disk and replayed)',
        'ko': '5. 저장한 기록 (디스크에서 다시 읽어 재생합니다)',
    },
    'k078': {
        'en': 'Candidate models',
        'ko': '후보 모델',
    },
    'k079': {
        'en': 'Assign models to roles ',
        'ko': '모델별 역할 정하기 ',
    },
    'k080': {
        'en': 'These Foundry deployments come from the file named above. Choose a model for each role. The ',
        'ko': '위에 적힌 파일에 들어 있는 Foundry 배포입니다. 역할마다 쓸 모델을 고르세요. ',
    },
    'k081': {
        'en': 'router',
        'ko': '라우터',
    },
    'k082': {
        'en': ', the ',
        'ko': ', ',
    },
    'k083': {
        'en': 'cheapest model',
        'ko': '가장 저렴한 모델',
    },
    'k084': {
        'en': ' and the ',
        'ko': ', ',
    },
    'k085': {
        'en': 'premium model',
        'ko': '프리미엄 모델',
    },
    'k086': {
        'en': ' take one each, and the ',
        'ko': '에는 하나씩, ',
    },
    'k087': {
        'en': 'parallel group',
        'ko': '동시 호출 후보',
    },
    'k088': {
        'en': ' needs at least one. The button shows ',
        'ko': '에는 하나 이상 고르면 됩니다. 버튼을 누르면 ',
    },
    'k089': {
        'en': 'a saved comparison',
        'ko': '저장해 둔 비교 기록',
    },
    'k090': {
        'en': " and the command for measuring your own selection. The saved numbers don't change when you pick other models.",
        'ko': '과 함께 고른 모델로 직접 측정하는 명령이 나옵니다. 기록의 숫자는 모델을 바꿔도 그대로입니다.',
    },
    'k091': {
        'en': 'Loading the deployment list&#8230;',
        'ko': '배포 목록을 불러오는 중입니다&#8230;',
    },
    'k092': {
        'en': 'Router',
        'ko': '라우터',
    },
    'k093': {
        'en': 'Cheapest model',
        'ko': '가장 저렴한 모델',
    },
    'k094': {
        'en': 'Premium model',
        'ko': '프리미엄 모델',
    },
    'k095': {
        'en': 'Parallel group (ensemble)',
        'ko': '동시 호출 후보 (ensemble)',
    },
    'k096': {
        'en': 'Show saved comparison',
        'ko': '저장한 비교 기록 보기',
    },
    'k097': {
        'en': 'Commands to measure your selection (paid, measured=true)',
        'ko': '고른 모델로 측정하는 명령 (유료, measured=true)',
    },
    'k098': {
        'en': 'Cost and pass rate',
        'ko': '비용과 통과율',
    },
    'k099': {
        'en': 'Five approaches on the same tasks',
        'ko': '같은 과제를 다섯 방식으로 비교',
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
        'en': 'No retry after a failure',
        'ko': '실패해도 다시 시도하지 않음',
    },
    'k104': {
        'en': 'all-premium',
        'ko': 'all-premium',
    },
    'k105': {
        'en': 'most expensive candidate for each task',
        'ko': '과제마다 가장 비싼 후보만 사용',
    },
    'k106': {
        'en': 'pass rate &mdash;',
        'ko': '통과율 &mdash;',
    },
    'k107': {
        'en': 'Cost baseline',
        'ko': '비용을 비교하는 기준',
    },
    'k108': {
        'en': 'Routed',
        'ko': '라우터 사용',
    },
    'k109': {
        'en': 'cheapest candidate first, or all candidates compared',
        'ko': '저렴한 후보부터 시도하거나 모두 비교',
    },
    'k111': {
        'en': 'pass rate &mdash;',
        'ko': '통과율 &mdash;',
    },
    'k112': {
        'en': 'Selected models only',
        'ko': '선택한 모델의 비용만 포함',
    },
    'k113': {
        'en': 'What each approach costs and how many tasks it solves',
        'ko': '방식별 비용과 과제 통과율',
    },
    'k114': {
        'en': 'Run the replay to see the chart.',
        'ko': '재생하면 그래프가 나옵니다.',
    },
    'k115': {
        'en': 'single-call',
        'ko': 'single-call',
    },
    'k116': {
        'en': " picks one model from the task's estimated difficulty and never retries. Calling every candidate counts all of their costs.",
        'ko': '은 예상 난이도를 보고 모델을 하나만 고르며, 실패해도 다시 시도하지 않습니다. 모든 후보를 호출하는 방식에는 후보 전체의 비용이 들어갑니다.',
    },
    'k121': {
        'en': 'Read experiment 07&nbsp;&rarr;',
        'ko': '실험 07 읽기&nbsp;&rarr;',
    },
    'k123': {
        'en': 'Run the replay to compare the approaches.',
        'ko': '재생하면 방식별 결과를 비교할 수 있습니다.',
    },
    'k124': {
        'en': 'Offline experiments',
        'ko': '오프라인 실험',
    },
    'k125': {
        'en': 'Results, run history and policy changes',
        'ko': '실험별 결과, 실행 이력, 정책 변경',
    },
    'k126': {
        'en': 'Choose an experiment. The projected cost counts only the selected models, and the extra cost of calling every candidate is listed separately.',
        'ko': '실험을 고르세요. 예상 비용에는 선택한 모델의 비용만 들어가고, 모든 후보를 호출하느라 더 든 비용은 따로 표시합니다.',
    },
    'k129': {
        'en': 'Loading the experiments&#8230;',
        'ko': '실험을 불러오는 중입니다&#8230;',
    },
    'k131': {
        'en': 'Offline experiment history',
        'ko': '오프라인 실험 이력',
    },
    'k132': {
        'en': 'The public demo has one sample row per experiment, and the timestamps are made up. None of the rows come from a real model call.',
        'ko': '공개 데모에는 실험마다 예시 기록이 하나씩 있고 시각도 예시입니다. 실제 모델을 호출한 기록은 없습니다.',
    },
    'k133': {
        'en': 'recorded at',
        'ko': '기록 시각',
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
        'ko': '선택한 모델 비용',
    },
    'k137': {
        'en': 'projected saving',
        'ko': '예상 절감률',
    },
    'k138': {
        'en': 'extra call cost',
        'ko': '추가 호출 비용',
    },
    'k139': {
        'en': 'all candidates / selected',
        'ko': '전체 후보 / 선택한 모델',
    },
    'k140': {
        'en': 'criteria',
        'ko': '통과 기준',
    },
    'k141': {
        'en': 'Loading the history&#8230;',
        'ko': '실험 이력을 불러오는 중입니다&#8230;',
    },
    'k142': {
        'en': 'Dropping the two most expensive models',
        'ko': '비싼 모델 두 개를 뺐을 때',
    },
    'k143': {
        'en': 'We replayed the same 100 tasks with the default policy and again without the two most expensive models (',
        'ko': '같은 과제 100개를 기본 정책과, 가장 비싼 모델 두 개(',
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
        'ko': ')를 뺀 정책으로 각각 재생했습니다.',
    },
    'k147': {
        'en': 'default policy',
        'ko': '기본 정책',
    },
    'k148': {
        'en': 'both models kept',
        'ko': '두 모델 모두 포함',
    },
    'k149': {
        'en': 'cost &mdash;',
        'ko': '비용 &mdash;',
    },
    'k150': {
        'en': 'All tasks passed',
        'ko': '모든 과제 통과',
    },
    'k151': {
        'en': 'cost-cut',
        'ko': 'cost-cut',
    },
    'k152': {
        'en': 'both models dropped',
        'ko': '두 모델 모두 제외',
    },
    'k153': {
        'en': 'cost &mdash;',
        'ko': '비용 &mdash;',
    },
    'k154': {
        'en': '33 of 100 tasks failed',
        'ko': '과제 100개 중 33개 실패',
    },
    'k155': {
        'en': 'Compare costs at the same pass rate.',
        'ko': '비용은 통과율이 같을 때 비교하세요.',
    },
    'k156': {
        'en': 'Both policies were tested with the same check results.',
        'ko': '두 정책에 같은 검사 결과를 적용했습니다.',
    },
    'k159': {
        'en': 'Read experiment 03&nbsp;→',
        'ko': '실험 03 읽기&nbsp;→',
    },
    'k160': {
        'en': 'What it costs to call every candidate',
        'ko': '후보를 모두 호출했을 때의 비용',
    },
    'k161': {
        'en': 'When you raise the threshold ',
        'ko': '기준값 ',
    },
    'k162': {
        'en': 'compare_min_value',
        'ko': 'compare_min_value',
    },
    'k163': {
        'en': ', fewer tasks call every candidate. The selected models and the pass rate stay the same on all six tasks.',
        'ko': '를 높이면 모든 후보를 호출하는 과제가 줄어듭니다. 과제 여섯 개에서 고른 모델과 통과율은 그대로입니다.',
    },
    'k164': {
        'en': '&#9646; extra call cost',
        'ko': '&#9646; 추가 호출 비용',
    },
    'k165': {
        'en': ' (falls)',
        'ko': '(줄어듦)',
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
        'ko': '&ndash;&ndash; 선택한 모델 기준 예상 절감률',
    },
    'k169': {
        'en': ' (unchanged)',
        'ko': '(변화 없음)',
    },
    'k170': {
        'en': 'tasks calling every candidate',
        'ko': '모든 후보를 호출한 과제',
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
        'en': 'extra call cost',
        'ko': '추가 호출 비용',
    },
    'k174': {
        'en': 'all candidates',
        'ko': '전체 후보 비용',
    },
    'k175': {
        'en': 'all candidates / selected',
        'ko': '전체 후보 / 선택한 모델',
    },
    'k176': {
        'en': 'At the highest threshold no task calls every candidate, but seven attempts still fail along the way and cost money. The projected saving counts only the selected answers.',
        'ko': '기준값을 가장 높이면 모든 후보를 호출하는 과제가 없습니다. 그래도 순서대로 시도하다 실패한 일곱 번에는 비용이 듭니다. 예상 절감률에는 선택한 답의 비용만 들어갑니다.',
    },
    'k177': {
        'en': 'Experiments 05 and 06 differ only in this threshold.',
        'ko': '실험 05와 06은 이 기준값만 다릅니다.',
    },
    'k180': {
        'en': 'Read experiment 06&nbsp;→',
        'ko': '실험 06 읽기&nbsp;→',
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
        'en': 'Tried in order',
        'ko': '순서대로 시도한 과제',
    },
    'k186': {
        'en': 'Compared all candidates',
        'ko': '모두 비교한 과제',
    },
    'k187': {
        'en': 'Selected model cost per task',
        'ko': '과제당 선택한 모델 비용',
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
        'en': 'Cost by task type, selected and most expensive',
        'ko': '과제 유형별 비용 (선택한 모델, 가장 비싼 후보)',
    },
    'k196': {
        'en': 'Tasks and cost by selected model',
        'ko': '선택한 모델별 과제 수와 비용',
    },
    'k198': {
        'en': 'Method',
        'ko': '시도 방법',
    },
    'k200': {
        'en': 'Reason',
        'ko': '선택 이유',
    },
    'k202': {
        'en': 'How to read a routing decision',
        'ko': '선택 기록 읽는 법',
    },
    'k203': {
        'en': 'task',
        'ko': '과제',
    },
    'k204': {
        'en': ': ID of the synthetic task.',
        'ko': ': 합성 과제의 ID입니다.',
    },
    'k205': {
        'en': 'task type',
        'ko': '과제 유형',
    },
    'k206': {
        'en': ': plan, generate, test, validate or repo_patch.',
        'ko': ': plan(계획 수립), generate(코드 작성), test(테스트 작성), validate(검토), repo_patch(저장소 수정)가 있습니다.',
    },
    'k207': {
        'en': 'method',
        'ko': '시도 방법',
    },
    'k208': {
        'en': 'ordered',
        'ko': 'ordered',
    },
    'k209': {
        'en': ' tries candidates from the cheapest up and stops at the first pass. ',
        'ko': '는 저렴한 후보부터 차례로 시도하고 통과하면 멈춥니다. ',
    },
    'k210': {
        'en': 'compare',
        'ko': 'compare',
    },
    'k211': {
        'en': ' runs every candidate and compares the results.',
        'ko': '는 모든 후보를 호출해 결과를 비교합니다.',
    },
    'k212': {
        'en': 'selected model',
        'ko': '선택한 모델',
    },
    'k213': {
        'en': ': the model the router picked. The names are made up.',
        'ko': ': 라우터가 고른 모델입니다. 이름은 예제용입니다.',
    },
    'k214': {
        'en': 'reason',
        'ko': '선택 이유',
    },
    'k215': {
        'en': 'clean-first',
        'ko': 'clean-first',
    },
    'k216': {
        'en': ' (passed on the first try), ',
        'ko': '(첫 시도에 통과), ',
    },
    'k217': {
        'en': 'escalated',
        'ko': 'escalated',
    },
    'k218': {
        'en': ' (passed after a cheaper one failed), ',
        'ko': '(앞 후보가 실패한 뒤 통과), ',
    },
    'k219': {
        'en': 'compared',
        'ko': 'compared',
    },
    'k220': {
        'en': ' (the only one that passed), ',
        'ko': '(비교한 후보 중 혼자 통과), ',
    },
    'k221': {
        'en': 'tie-broken',
        'ko': 'tie-broken',
    },
    'k222': {
        'en': ' (the cheapest of several that passed).',
        'ko': '(통과한 여러 후보 중 가장 저렴함)가 있습니다.',
    },
    'k223': {
        'en': 'cost',
        'ko': '비용',
    },
    'k224': {
        'en': 'projected cost of the selected model in US dollars.',
        'ko': '선택한 모델의 예상 비용(달러)입니다.',
    },
    'k225': {
        'en': 'Routing decisions by task',
        'ko': '과제별 선택 기록',
    },
    'k226': {
        'en': 'Select a task ID to see its checks',
        'ko': '과제 ID를 누르면 검사 결과가 나옵니다',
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
        'en': 'Method',
        'ko': '시도 방법',
    },
    'k230': {
        'en': 'Selected model',
        'ko': '선택한 모델',
    },
    'k231': {
        'en': 'Reason',
        'ko': '선택 이유',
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
        'en': 'Candidates by task type, cheapest first',
        'ko': '과제 유형별 후보 (저렴한 순서)',
    },
    'k235': {
        'en': 'Loading&#8230;',
        'ko': '불러오는 중입니다&#8230;',
    },
    'k236': {
        'en': 'Model tiers and roles',
        'ko': '모델별 등급과 역할',
    },
    'k237': {
        'en': 'Loading&#8230;',
        'ko': '불러오는 중입니다&#8230;',
    },
    'k238': {
        'en': 'The models are made up. Their expected pass rates and costs are values written into the policy, so they can differ from the replay results.',
        'ko': '모두 예제용 모델입니다. 예상 통과율과 비용은 정책에 적어 둔 값이라 재생 결과와 다를 수 있습니다.',
    },
    'k239': {
        'en': 'Back to top',
        'ko': '맨 위로',
    },
    'armKeyTitle': {
        'en': 'What the route IDs mean',
        'ko': '경로 ID의 뜻',
    },
    'modelsCosts': {'en': 'Models and cost', 'ko': '모델과 비용'},
    'timeouts': {'en': 'Timeouts', 'ko': '시간 초과'},
    'limits': {'en': 'Limitations', 'ko': '실험의 한계'},
}

MEASURED = {
    'en': {
        'loading': 'Loading the saved results…',
        'unavailable': "Couldn't load the measured results, so the offline replay is shown instead.",
        'eyebrow': 'Experiment 12 / Measured {date} / Read only',
        'title': 'Results for 24 tasks on four routes',
        'armKey': '<code>router-cost</code> is Model Router in Cost mode, <code>router-balanced</code> is Balanced mode and <code>router-quality</code> is Quality mode. <code>direct-premium</code> is the baseline, calling the premium model directly without the router.',
        'sub': 'We sent 24 coding tasks through four routes on Azure AI Foundry, three times each. This page only shows the saved results and makes no model calls.',
        'lblCoverage': 'Attempts graded: {graded}/{planned} ({pct})',
        'lblTimeouts': 'Timeouts: {n}',
        'lblUnpriced': 'Calls without a rate:',
        'lblReplay': 'Replay verified',
        'lblSpend': 'Calculated cost: {spend} (budget {cap})',
        'armsTitle': 'Requested deployments and the models that answered',
        'armsNote': "A task passes when at least two of its three attempts pass the checks. Grading coverage is the share of attempts that could be graded, so it isn't the same as the pass rate. The reply counts leave out timeouts.",
        'requested': 'Route and deployment',
        'selected': 'Models that answered',
        'cCost': 'Cost',
        'cPass': 'Tasks passed',
        'cPerPass': 'Cost per passed task',
        'cCov': 'Attempts graded',
        'cells': '{n} graded attempts',
        'head': 'The Cost route was <b>{cheaper}% cheaper</b> than calling <code>gpt-5.6-sol</code> directly. Its pass rate was also {gap} percentage points lower, <b>{qCost}</b> against {qPrem}.',
        'domH': 'The Quality route cost more than the direct calls and passed fewer tasks.',
        'domP': 'It cost {qCostUsd} against {premUsd}, and its pass rate was {qQual} against {premQual}.',
        'setupTitle': 'How we ran it',
        'setupNote': "The public file (published.json) has aggregates only. The prompts, the answers and the account details aren't in it.",
        'setEvidence': 'Verification',
        'setBackends': 'Model selection',
        'setWorkload': 'Workload',
        'setRun': 'Run conditions',
        'rosterEvidence': "For each request sent through the router, Foundry picked one model from its own list. A failed check didn't lead to another try with a stronger model. The direct calls skipped the router.",
        'workloadVal': 'curated-24: {tasks} tasks × {arms} routes × {n} repeats = {cells} attempts',
        'runVal': 'We signed in with Microsoft Entra ID, without an API key, and sent the requests one at a time in task, repeat, route order. The only generation setting we sent was max_output_tokens, so temperature stayed at the service default.',
        'backTitle': 'Share of replies by model',
        'backNote': 'Every graded reply on the Cost route came from grok-4-1-fast-reasoning, and the Quality route got replies only from gpt-5 and gpt-5.5. Another run can return a different mix.',
        'toTitle': 'How the {n} timeouts were counted',
        'toNote': "All of them were HTTP 408 read timeouts on requests sent through the router. Without a reply there was nothing to grade and no way to see which model had been picked. A timeout counts as an attempt that didn't pass.",
        'toByArm': 'By route',
        'toByTask': 'By task',
        'toN': 'Timeouts',
        'limTitle': 'Limitations of this run',
        'limits': [
            'This was <b>one run of 24 tasks</b> in one tenant and one region, so it only shows a direction.',
            "Timeouts lowered the pass rates, so they <b>can't be used to rank the models</b>. The public file gives totals per model and doesn't say which model answered each prompt.",
            "Costs are <b>recorded usage multiplied by fixed rates</b>, and we haven't checked them against an Azure invoice. Requests through the router include its input markup on top of the selected model's rates.",
        ],
        'caveat': 'Source: published.json',
        'caveatLink': 'Read the full results ↗',
        'armLbl': {
            'router-cost': 'Cost',
            'router-balanced': 'Balanced',
            'direct-premium': 'Direct',
            'router-quality': 'Quality',
        },
    },
    'ko': {
        'loading': '저장한 결과를 불러오는 중입니다…',
        'unavailable': '실측 결과를 불러오지 못해 오프라인 재생 화면을 표시합니다.',
        'eyebrow': '실험 12 / {date} 측정 / 읽기 전용',
        'title': '과제 24개를 네 경로로 보낸 결과',
        'armKey': '<code>router-cost</code>는 Model Router의 Cost 모드, <code>router-balanced</code>는 Balanced 모드, <code>router-quality</code>는 Quality 모드입니다. 비교 기준인 <code>direct-premium</code>은 라우터를 거치지 않은 프리미엄 모델 직접 호출입니다.',
        'sub': 'Azure AI Foundry에 코딩 과제 24개를 네 경로로 세 번씩 보냈습니다. 이 화면은 저장한 결과만 보여 주고 모델을 호출하지 않습니다.',
        'lblCoverage': '채점한 시도: {graded}/{planned}번 ({pct})',
        'lblTimeouts': '시간 초과: {n}건',
        'lblUnpriced': '요율이 없는 호출:',
        'lblReplay': '재생 검증 완료',
        'lblSpend': '계산한 비용: {spend} (예산 {cap})',
        'armsTitle': '요청한 배포와 실제로 답한 모델',
        'armsNote': '세 번 중 두 번 이상 검사를 통과하면 그 과제를 통과한 것으로 셉니다. 채점 커버리지는 전체 시도 중 채점한 비율이라 과제 통과율과 다릅니다. 답한 횟수에는 시간 초과를 넣지 않았습니다.',
        'requested': '경로와 배포',
        'selected': '답한 모델과 횟수',
        'cCost': '비용',
        'cPass': '통과한 과제',
        'cPerPass': '통과 과제당 비용',
        'cCov': '채점한 시도',
        'cells': '채점한 시도 {n}번',
        'head': 'Cost 경로는 <code>gpt-5.6-sol</code>을 직접 호출할 때보다 비용이 <b>{cheaper}% 낮았습니다</b>. 과제 통과율도 <b>{qCost}</b>로 직접 호출({qPrem})보다 {gap}퍼센트포인트 낮았습니다.',
        'domH': 'Quality 경로는 직접 호출보다 비용이 높았고 통과한 과제는 적었습니다.',
        'domP': 'Quality의 비용은 {qCostUsd}, 직접 호출은 {premUsd}였습니다. 과제 통과율은 각각 {qQual}와 {premQual}였습니다.',
        'setupTitle': '실험 방법',
        'setupNote': '공개한 파일(published.json)에는 집계한 값만 있습니다. 프롬프트와 답안 원문, 계정 정보는 들어 있지 않습니다.',
        'setEvidence': '검증',
        'setBackends': '모델 선택',
        'setWorkload': '과제 구성',
        'setRun': '실행 조건',
        'rosterEvidence': '라우터로 보낸 요청마다 Foundry가 자체 목록에서 모델을 하나씩 골랐습니다. 답이 검사를 통과하지 못해도 더 강한 모델로 다시 보내지 않았습니다. 직접 호출은 라우터를 거치지 않았습니다.',
        'workloadVal': 'curated-24: 과제 {tasks}개 × 경로 {arms}개 × {n}번 반복 = 시도 {cells}번',
        'runVal': 'API 키 없이 Microsoft Entra ID로 인증하고 과제, 회차, 경로 순으로 하나씩 요청했습니다. 생성 설정은 max_output_tokens만 보냈고 온도는 서비스 기본값을 썼습니다.',
        'backTitle': '모델별 응답 비율',
        'backNote': '채점한 응답 중 Cost 경로의 답은 모두 grok-4-1-fast-reasoning이 썼고, Quality 경로의 답은 gpt-5와 gpt-5.5가 썼습니다. 다시 실행하면 모델 구성이 달라질 수 있습니다.',
        'toTitle': '시간 초과 {n}건을 집계한 방법',
        'toNote': '모두 라우터를 거친 요청에서 나온 HTTP 408 읽기 시간 초과입니다. 응답이 없어서 채점할 수 없었고, 어떤 모델이 선택됐는지도 알 수 없습니다. 과제 통과 여부를 따질 때는 통과하지 못한 시도로 셉니다.',
        'toByArm': '경로별',
        'toByTask': '과제별',
        'toN': '시간 초과',
        'limTitle': '이 실험의 한계',
        'limits': [
            '한 테넌트의 한 리전에서 <b>과제 24개로 한 번 측정한 결과</b>라 경향만 볼 수 있습니다.',
            '시간 초과 때문에 통과율이 낮아져 <b>이 숫자로 모델의 순위를 매길 수는 없습니다</b>. 공개한 파일에는 모델별 합계만 있고, 요청마다 어떤 모델이 답했는지는 나오지 않습니다.',
            '비용은 <b>기록된 사용량에 고정 요율을 곱한 값</b>이고 Azure 청구서와 대조하지 않았습니다. 라우터를 거친 요청에는 선택된 모델의 요금에 라우터 입력 요금이 더해집니다.',
        ],
        'caveat': '출처: published.json',
        'caveatLink': '전체 결과 보기 ↗',
        'armLbl': {
            'router-cost': 'Cost',
            'router-balanced': 'Balanced',
            'direct-premium': '직접 호출',
            'router-quality': 'Quality',
        },
    },
}

EXPERIMENT_I18N = {
    'adaptive': {
        'title': {
            'en': 'Experiment 06: Stopping at the first pass',
            'ko': '실험 06: 통과하면 바로 멈추기',
        },
        'summary': {
            'en': 'We took the six tasks from experiment 05 and tried candidates in price order until one passed. Each task got the same model as in experiment 05, and all six passed.',
            'ko': '실험 05의 과제 여섯 개를 저렴한 후보부터 차례로 시도하고, 통과하면 거기서 멈췄습니다. 과제마다 고른 모델은 실험 05와 같고 여섯 개 모두 통과했습니다.',
        },
    },
    'curated': {
        'title': {
            'en': 'Experiment 02: Following five routing decisions',
            'ko': '실험 02: 과제 다섯 개의 선택 과정 따라가기',
        },
        'summary': {
            'en': 'We wrote the check results for these five tasks by hand. To follow each step, uncheck "All 100 tasks" at the top and run the replay.',
            'ko': '과제 다섯 개의 검사 결과를 직접 정해 뒀습니다. 위에서 전체 과제 100개의 선택을 해제하고 재생하면 모델을 고르는 과정을 따라갈 수 있습니다.',
        },
    },
    'ensemble': {
        'title': {
            'en': 'Experiment 05: What it costs to call every candidate',
            'ko': '실험 05: 후보를 모두 호출했을 때의 비용',
        },
        'summary': {
            'en': 'All six tasks call every candidate at once. The router keeps the cheapest answer that passes, and the answers it leaves out still cost money.',
            'ko': '과제 여섯 개 모두 후보를 한꺼번에 호출했습니다. 통과한 답 중 가장 저렴한 것을 고르지만, 고르지 않은 답에도 비용이 듭니다.',
        },
    },
    'hero': {
        'title': {
            'en': 'Experiment 01: Trying the cheapest model first',
            'ko': '실험 01: 저렴한 모델부터 시도하기',
        },
        'summary': {
            'en': 'On 100 synthetic tasks, this compares the models the router selected with using the most expensive candidate every time.',
            'ko': '합성 과제 100개에서 라우터가 고른 모델의 비용을 매번 가장 비싼 후보를 쓸 때와 비교했습니다.',
        },
    },
    'limits': {
        'title': {
            'en': 'Experiment 04: Six tasks where routing saved nothing',
            'ko': '실험 04: 비용이 전혀 줄지 않은 여섯 과제',
        },
        'summary': {
            'en': 'Only the most expensive candidate passes on each of these tasks, so the selected models cost the same as using it every time. The calls to the other candidates cost extra.',
            'ko': '과제마다 가장 비싼 후보만 통과하도록 검사 결과를 정했습니다. 그래서 선택한 모델의 비용이 처음부터 그 후보를 쓸 때와 같고, 다른 후보를 호출한 비용은 따로 더 듭니다.',
        },
    },
    'single-call': {
        'title': {
            'en': 'Experiment 07: Picking once versus checking first',
            'ko': '실험 07: 한 번만 고르기와 검사하고 고르기',
        },
        'summary': {
            'en': "Picking one model by estimated difficulty passes fewer tasks than checking each answer and trying another candidate when it fails. Both are offline simulations, so they don't measure a real product.",
            'ko': '예상 난이도만 보고 모델을 하나 고르면, 답을 검사하고 다른 후보도 시도할 때보다 통과하는 과제가 적습니다. 둘 다 오프라인 모의 실험이고 실제 제품을 측정한 결과는 아닙니다.',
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
            'ko': 'slugify(title) 구현하기',
        },
        'prompt': {
            'en': 'Implement slugify(title: str) -> str: lowercase the text, strip surrounding whitespace, and collapse every run of non-alphanumeric characters into a single hyphen, leaving no leading or trailing hyphen. Example: "  Hello,  World! " -> "hello-world".',
            'ko': 'slugify(title: str) -> str를 구현하세요. 텍스트를 소문자로 바꾸고 앞뒤 공백을 없애세요. 영문자나 숫자가 아닌 문자가 이어지면 하이픈 하나로 합치고, 맨 앞과 맨 뒤에는 하이픈을 남기지 마세요. 예: "  Hello,  World! " -> "hello-world".',
        },
        'acceptance': {
            'en': 'Collapses repeated separators, trims edge hyphens, and returns an empty string for all-symbol input.',
            'ko': '이어진 구분자를 하나로 합치고 양 끝의 하이픈을 없앱니다. 기호만 입력하면 빈 문자열을 반환합니다.',
        },
    },
    't-0003': {
        'title': {
            'en': 'Patch parse_duration to accept combined units',
            'ko': 'parse_duration이 여러 단위를 함께 받도록 고치기',
        },
        'prompt': {
            'en': 'The repo\'s parse_duration(text: str) -> int helper returns None for combined values like "1h30m" or "2m30s". Patch it to sum consecutive <number><unit> segments (h/m/s) into total seconds, reject empty or malformed input, and keep the existing single-unit tests green.',
            'ko': '저장소의 parse_duration(text: str) -> int 함수는 "1h30m"이나 "2m30s"처럼 단위가 여러 개인 값을 받으면 None을 반환합니다. 이어지는 <number><unit> 구간(h/m/s)을 모두 초로 바꿔 더하도록 고치세요. 빈 입력과 형식이 잘못된 입력은 거부하고, 단위가 하나인 기존 테스트는 계속 통과해야 합니다.',
        },
        'acceptance': {
            'en': '"1h30m" -> 5400, "45s" -> 45, "" and "10x" are rejected, and the existing single-unit tests still pass.',
            'ko': '"1h30m" -> 5400, "45s" -> 45를 반환하고 ""와 "10x"는 거부합니다. 단위가 하나인 기존 테스트도 통과합니다.',
        },
    },
    't-0004': {
        'title': {
            'en': 'Plan cursor pagination for GET /orders',
            'ko': 'GET /orders에 커서 페이지네이션 설계하기',
        },
        'prompt': {
            'en': 'Draft a short implementation plan to add cursor-based pagination to the GET /orders endpoint: the request/response shape, what the opaque cursor encodes, the index/query changes, and how paging stays stable under concurrent inserts.',
            'ko': 'GET /orders에 커서 기반 페이지네이션을 추가하는 구현 계획을 짧게 쓰세요. 요청과 응답 형식, 불투명 커서에 담을 값, 인덱스와 쿼리에서 바꿀 점, 조회하는 동안 항목이 추가돼도 페이지 순서를 유지하는 방법을 넣으세요.',
        },
        'acceptance': {
            'en': "Names the cursor's fields, the stable ordering key, and the forward/backward paging contract.",
            'ko': '커서에 담는 필드와 정렬 순서를 고정하는 키, 앞뒤로 페이지를 넘기는 규칙이 적혀 있습니다.',
        },
    },
    't-0005': {
        'title': {
            'en': 'Review a retry-backoff change',
            'ko': '재시도 백오프 변경 리뷰하기',
        },
        'prompt': {
            'en': "Review a diff that changes an HTTP client's retry loop from a fixed delay to exponential backoff. Decide whether it correctly caps at max_attempts, applies jitter, and stops on non-retryable status codes, and flag anything missing.",
            'ko': 'HTTP 클라이언트의 재시도 루프를 고정 지연에서 지수 백오프로 바꾸는 diff를 리뷰하세요. max_attempts에서 제대로 멈추는지, 지터를 적용하는지, 재시도하면 안 되는 상태 코드에서 중단하는지 확인하고 빠진 부분이 있으면 지적하세요.',
        },
        'acceptance': {
            'en': 'Judges the max-attempts boundary, the jitter, and the retryable/non-retryable split.',
            'ko': '최대 시도 횟수의 경계와 지터, 재시도할 상태 코드와 하지 않을 상태 코드의 구분을 확인합니다.',
        },
    },
    't-0006': {
        'title': {
            'en': 'Unit tests for merge_intervals',
            'ko': 'merge_intervals 단위 테스트 작성하기',
        },
        'prompt': {
            'en': 'Write unit tests for merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]], which merges overlapping and adjacent closed intervals. Cover overlap, adjacency (touching endpoints), a fully contained interval, unsorted input, a single interval, and empty input.',
            'ko': '겹치거나 맞닿은 닫힌 구간을 병합하는 merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]의 단위 테스트를 작성하세요. 겹치는 구간, 맞닿은 구간(끝점이 같은 경우), 다른 구간에 완전히 포함된 구간, 정렬되지 않은 입력, 구간 하나, 빈 입력을 모두 다루세요.',
        },
        'acceptance': {
            'en': 'Includes empty, single, unsorted, adjacency, and nested-containment cases.',
            'ko': '빈 입력, 구간 하나, 정렬되지 않은 입력, 맞닿은 구간, 포함된 구간을 모두 테스트합니다.',
        },
    },
}

# ``_teaches`` verdicts from router.arena.
ARENA_TEACHES: dict[str, dict[str, str]] = {
    'the cheapest model passes': {
        'en': 'the cheapest model passes',
        'ko': '쉬운 과제라 가장 저렴한 모델이 통과',
    },
    'the cheapest model fails, a later one passes': {
        'en': 'the cheapest model fails, a later one passes',
        'ko': '가장 저렴한 모델은 실패하고 다음 모델이 통과',
    },
    'mixed': {'en': 'mixed', 'ko': '혼합'},
}

# Task-class and difficulty values, shown as *labels* in the compare panel. The
# same raw values stay untranslated in the per-task routing trace, where they are
# read as identifiers and the legend spells them out.
ARENA_CLASSES: dict[str, dict[str, str]] = {
    'plan': {'en': 'plan', 'ko': '계획 수립'},
    'generate': {'en': 'generate', 'ko': '코드 작성'},
    'test': {'en': 'test', 'ko': '테스트 작성'},
    'validate': {'en': 'validate', 'ko': '검토'},
    'repo_patch': {'en': 'repo_patch', 'ko': '저장소 수정'},
}
ARENA_DIFFICULTIES: dict[str, dict[str, str]] = {
    'easy': {'en': 'easy', 'ko': '쉬움'},
    'medium': {'en': 'medium', 'ko': '보통'},
    'hard': {'en': 'hard', 'ko': '어려움'},
    'unspecified': {'en': 'unspecified', 'ko': '미지정'},
}

ARENA_APPROACH_LABELS: dict[str, dict[str, str]] = {
    'cheapest': {'en': 'Cheapest model only', 'ko': '가장 저렴한 모델만'},
    'premium': {'en': 'Premium model only', 'ko': '가장 비싼 모델만'},
    'ensemble': {'en': 'All candidates in parallel', 'ko': '모든 후보 동시 호출'},
    'router': {
        'en': 'Try in order',
        'ko': '순서대로 시도',
    },
}

# Detail sentences, keyed by the structured case they describe. ``{model}``,
# ``{count}`` and ``{steps}`` are filled from the payload, never parsed out of
# prose. The English templates must reproduce router.arena verbatim.
ARENA_DETAILS: dict[str, dict[str, str]] = {
    'cheapest.pass': {
        'en': 'Calls only the cheapest candidate, {model}.',
        'ko': '가장 저렴한 후보({model})를 한 번 호출합니다.',
    },
    'cheapest.fail': {
        'en': 'Calls only the cheapest candidate, {model}. It fails the checks on this task.',
        'ko': '가장 저렴한 후보({model})를 한 번 호출합니다. 이 과제에서는 검사를 통과하지 못합니다.',
    },
    'premium': {
        'en': 'Goes straight to the most expensive candidate, {model}.',
        'ko': '곧바로 가장 비싼 후보({model})를 호출합니다.',
    },
    'ensemble': {
        'en': 'Calls all {count} candidates at the same time. The task passes if any of them passes, and the cost includes every call.',
        'ko': '후보 {count}개를 한꺼번에 호출합니다. 하나라도 통과하면 과제를 통과한 것으로 보고, 비용에는 모든 호출을 넣습니다.',
    },
    'router.escalated': {
        'en': 'Tries the candidates in price order ({steps}) and stops when {model} passes. The cost shown counts only that call.',
        'ko': '저렴한 후보부터 차례로 시도하다가({steps}) {model}에서 통과해 멈춥니다. 비용에는 통과한 호출만 넣었습니다.',
    },
    'router.first_try': {
        'en': 'Tries the cheapest candidate, {model}, which passes on the first try.',
        'ko': '가장 저렴한 {model}부터 시도하고, 첫 시도에 통과합니다.',
    },
    'router.none': {
        'en': 'Tries the candidates in price order ({steps}), but none of them passes.',
        'ko': '저렴한 후보부터 차례로 시도했지만({steps}) 통과한 후보가 없습니다.',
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
        'healthOk': 'Offline data loaded',
        'healthBad': 'The data check failed',
        'healthErr': "Couldn't load the data",
        'policyVer': 'Policy v',
        'policyError': "Couldn't load the routing policy. Reload the page to try again.",
        'priorPass': 'Expected pass rate',
        'reasoning': 'Reasoning level:',
        'clsSaved': '{pct} saved',
        'cliffRouted': 'cost {usd}',
        'setMeta': '({n} deployments, {source})',
        'setRunFailed': "Couldn't load the saved comparison.",
        'setRunBtn': 'Show saved comparison',
        'setPicked': 'Models the router picked: {mix}',
        'clsFooter': 'selected {routed} / most expensive {base} / {n} tasks',
        'modelTasks': '{n} tasks / {usd}',
        'modeTasks': '{n} tasks',
        'swFanOut': '{n} of {total} tasks',
        'swThreshold': 'threshold {v}',
        'fullWorkload': '100 tasks selected',
        'sampleWorkload': '5 examples selected',
        'progRouting': 'Picking models…',
        'progRouted': '{i} of {n} tasks',
        'progDone': 'Replayed {n} tasks',
        'progError': "Couldn't load the replay. Try again.",
        'covWarn': "The task pass rate dropped below 100%. Some of the lower cost comes from tasks that failed, so don't read the difference as a saving.",
        'covPill': 'Pass rate ',
        'usageSplit': '<b>{cheapN}</b> tasks used the cheapest models ({cheap}) and <b>{topN}</b> used the most expensive one, <b>{top}</b>.',
        'takeaway': 'The pass rate is {mini} with only the cheapest candidate for each task, {prem} with only the most expensive one and {mix} with the router. Compare costs between approaches that have the same pass rate.',
        'frontierAxis': 'task pass rate',
        'frontierZone': 'same pass rate, lower cost',
        'frontierAria': 'Projected cost in dollars and task pass rate for five approaches',
        'frontierMix': 'Routed',
        'frontierMini': 'Cheapest only',
        'frontierPremium': 'Most expensive only',
        'frontierAll': 'Every candidate',
        'frontierSingle': 'Pick once',
        'cliffDrop': 'task pass rate down {pts} percentage points',
        'cliffTake': "The projected cost fell from {seed} to {cand}, but the pass rate also fell, by {pts} percentage points. Fewer tasks were solved, so we don't count the difference as a saving.",
        'sweepAria': 'Extra call cost at four thresholds, falling to zero. The task pass rate and the projected saving stay the same.',
        'sweepDrop': 'Extra call cost {from} → {to}',
        'heroSub': '{accepted} of {tasks} tasks passed. The router tried candidates from the cheapest up or compared them all, and it picked the most expensive model ({top}) for {topN} of them.',
        'allAttempts': 'With failed attempts and unused answers included, all {n} attempts would cost {usd}.',
        'attemptsUnavailable': "Some attempts have no rate, so the total for all attempts can't be calculated.",
        'attempt': 'Attempt {n}',
        'candidate': 'Candidate',
        'selected': '✓ Passed and selected',
        'checks': {'applies': 'patch', 'compiles': 'compile', 'tests_pass': 'tests', 'lint_pass': 'lint'},
        'failedChecks': 'Failed: {checks}',
        'reasons': {
            'clean-first': 'The cheapest candidate passed all four checks on the first try.',
            'escalated': 'The router tried candidates from the cheapest up and stopped at the first one that passed every check.',
            'compared': 'The router compared all candidates, and only one passed every check.',
            'tie-broken': 'The router compared all candidates. More than one passed, so it picked the cheapest of those.',
        },
        'journeyVerdict': 'All passed',
        'journeyMeta': '{tasks} tasks / <code>measured=false</code>',
        'aUnitS': ' s',
        'aUnitMs': ' ms',
        'aPath': '{id} / {difficulty}. These steps try the cheapest candidate first and move to the next one only when a check fails.',
        'aRowCost': 'Cost',
        'aRowLatency': 'Time',
        'aPass': '✓ Passed',
        'aFail': '✗ Failed',
        'aWinCost': 'lowest',
        'aWinLatency': 'fastest',
        'aAcceptance': 'Pass criteria: ',
        'aVerdictEasy': 'The cheapest model passes on the first try, so calling more models would only add cost.',
        'aVerdictRouter': 'Trying candidates in order, the router stops at the first model that passes.',
        'aVerdictRatio': ' The premium model alone costs <b>{ratio}×</b> as much as that model.',
        'aVerdictEqual': ' Here that is the premium model itself, so nothing is saved.',
        'aVerdictEnsemble': ' Calling every candidate costs <b>{usd}</b>.',
        'aVerdictLatency': ' Waiting for each attempt in turn takes longer than going straight to the premium model.',
        'aVerdictNone': 'None of the candidates passed every check.',
        'eUnavailable': "Couldn't load the experiment results.",
        'hUnavailable': "Couldn't load the history.",
        'eKpiPass': 'task pass rate',
        'eKpiRouted': 'cost of selected models',
        'eKpiSaved': 'projected saving vs most expensive candidates',
        'eKpiTasks': 'tasks',
        'eKpiFanout': 'tasks calling every candidate',
        'eRepro': 'criteria met ✓',
        'eReproFail': 'criteria NOT met',
        'eFanout': 'Tasks that called every candidate: {n}. Those calls cost <b>{spend}</b> in total. The selected answers make up <b>{winners}</b> of it and the extra calls <b>{extra}</b>, so the total is {ratio}× the selected cost.',
        'hPass': 'PASS',
        'hFail': 'FAIL',
        'hEmpty': 'No runs recorded.',
        'checkLabels': {
            'coverage': 'task pass rate',
            'savings': 'saving vs most expensive candidates',
            'tasks': 'tasks',
            'fanout_tax_ceiling': 'extra call cost limit',
            'savings_ceiling': 'maximum saving',
            'escalation_gain': 'pass rate gained by retrying',
        },
        'checkTerms': [
            ['tax ', 'extra call cost '],
            ['observe-then-escalate ', 'with retries '],
        ],
    },
    'ko': {
        'healthOk': '오프라인 데이터를 불러왔습니다',
        'healthBad': '데이터에 문제가 있습니다',
        'healthErr': '데이터를 불러오지 못했습니다',
        'policyVer': '정책 v',
        'policyError': '라우팅 정책을 불러오지 못했습니다. 페이지를 새로 고쳐 주세요.',
        'priorPass': '예상 통과율',
        'reasoning': '추론 수준:',
        'clsSaved': '{pct} 절감',
        'cliffRouted': '비용 {usd}',
        'setMeta': '(배포 {n}개, {source})',
        'setRunFailed': '저장한 비교 기록을 불러오지 못했습니다.',
        'setRunBtn': '저장한 비교 기록 보기',
        'setPicked': '라우터가 고른 모델: {mix}',
        'clsFooter': '선택한 모델 {routed} / 가장 비싼 후보 {base} / 과제 {n}개',
        'modelTasks': '과제 {n}개 / {usd}',
        'modeTasks': '과제 {n}개',
        'swFanOut': '과제 {total}개 중 {n}개',
        'swThreshold': '기준값 {v}',
        'fullWorkload': '과제 100개를 선택했습니다',
        'sampleWorkload': '예제 5개를 선택했습니다',
        'progRouting': '모델을 고르는 중입니다…',
        'progRouted': '과제 {n}개 중 {i}개',
        'progDone': '과제 {n}개를 재생했습니다',
        'progError': '재생할 데이터를 불러오지 못했습니다. 다시 시도해 주세요.',
        'covWarn': '통과하지 못한 과제가 있습니다. 비용이 줄어든 데에는 실패한 과제의 몫도 있어서 차이를 그대로 절감액으로 볼 수 없습니다.',
        'covPill': '통과율 ',
        'usageSplit': '저렴한 모델({cheap})을 고른 과제는 <b>{cheapN}</b>개, 가장 비싼 모델({top})을 고른 과제는 <b>{topN}</b>개입니다.',
        'takeaway': '과제 통과율은 과제마다 가장 저렴한 후보만 쓰면 {mini}, 가장 비싼 후보만 쓰면 {prem}, 라우터를 쓰면 {mix}입니다. 비용은 통과율이 같은 방식끼리 비교하세요.',
        'frontierAxis': '과제 통과율',
        'frontierZone': '같은 통과율, 낮은 비용',
        'frontierAria': '다섯 가지 방식의 예상 비용(달러)과 과제 통과율',
        'frontierMix': '라우터 사용',
        'frontierMini': '가장 저렴한 후보만',
        'frontierPremium': '가장 비싼 후보만',
        'frontierAll': '모든 후보 동시 호출',
        'frontierSingle': '한 번만 고르기',
        'cliffDrop': '과제 통과율 {pts}퍼센트포인트 하락',
        'cliffTake': '예상 비용은 {seed}에서 {cand}로 줄었지만 통과율도 {pts}퍼센트포인트 낮아졌습니다. 해결한 과제가 줄어든 결과라 절감액으로 보지 않습니다.',
        'sweepAria': '기준값 네 개에서 계산한 추가 호출 비용입니다. 기준값을 높이면 0까지 줄고, 과제 통과율과 예상 절감률은 그대로입니다.',
        'sweepDrop': '추가 호출 비용 {from} → {to}',
        'heroSub': '과제 {tasks}개 중 {accepted}개가 통과했습니다. 저렴한 후보부터 차례로 시도하거나 모든 후보를 비교했고, 가장 비싼 모델({top})을 고른 과제는 {topN}개입니다.',
        'allAttempts': '실패한 시도와 선택하지 않은 답까지 {n}번의 비용을 모두 더하면 {usd}입니다.',
        'attemptsUnavailable': '요율이 없는 시도가 있어 전체 비용을 계산하지 못했습니다.',
        'attempt': '{n}차 시도',
        'candidate': '후보',
        'selected': '✓ 통과해서 선택',
        'checks': {'applies': '패치 적용', 'compiles': '컴파일', 'tests_pass': '테스트', 'lint_pass': '린트'},
        'failedChecks': '실패한 검사: {checks}',
        'reasons': {
            'clean-first': '가장 저렴한 후보가 첫 시도에 네 가지 검사를 모두 통과했습니다.',
            'escalated': '저렴한 후보부터 차례로 시도해, 모든 검사를 처음 통과한 모델을 골랐습니다.',
            'compared': '모든 후보를 비교했습니다. 검사를 모두 통과한 모델은 하나뿐이었습니다.',
            'tie-broken': '모든 후보를 비교했습니다. 검사를 통과한 모델이 둘 이상이라 그중 가장 저렴한 모델을 골랐습니다.',
        },
        'journeyVerdict': '모두 통과',
        'journeyMeta': '과제 {tasks}개 / <code>measured=false</code>',
        'aUnitS': '초',
        'aUnitMs': 'ms',
        'aPath': '{id} / 난이도 {difficulty}. 저렴한 후보부터 시도하고, 검사에 실패할 때만 다음 후보로 넘어간 과정입니다.',
        'aRowCost': '비용',
        'aRowLatency': '시간',
        'aPass': '✓ 통과',
        'aFail': '✗ 실패',
        'aWinCost': '가장 저렴',
        'aWinLatency': '가장 빠름',
        'aAcceptance': '통과 기준: ',
        'aVerdictEasy': '가장 저렴한 모델이 첫 시도에 통과했습니다. 다른 모델을 더 호출하면 비용만 늘어납니다.',
        'aVerdictRouter': '순서대로 시도하면 처음 통과한 모델에서 멈춥니다.',
        'aVerdictRatio': ' 가장 비싼 모델만 쓰면 비용이 <b>{ratio}배</b>가 됩니다.',
        'aVerdictEqual': ' 여기서는 가장 비싼 후보까지 가서야 통과해 줄어든 비용이 없습니다.',
        'aVerdictEnsemble': ' 모든 후보를 동시에 호출하면 <b>{usd}</b>가 듭니다.',
        'aVerdictLatency': ' 대신 순서대로 시도하면 가장 비싼 모델만 호출할 때보다 오래 걸립니다.',
        'aVerdictNone': '후보를 모두 시도했지만 검사를 통과한 모델이 없습니다.',
        'eUnavailable': '실험 결과를 불러오지 못했습니다.',
        'hUnavailable': '실험 이력을 불러오지 못했습니다.',
        'eKpiPass': '과제 통과율',
        'eKpiRouted': '선택한 모델 비용',
        'eKpiSaved': '가장 비싼 후보 대비 예상 절감률',
        'eKpiTasks': '과제 수',
        'eKpiFanout': '모든 후보를 호출한 과제',
        'eRepro': '통과 기준 충족 ✓',
        'eReproFail': '통과 기준 미달',
        'eFanout': '모든 후보를 호출한 과제는 {n}개이고, 그 비용을 모두 더하면 <b>{spend}</b>입니다. 이 중 선택한 답이 <b>{winners}</b>, 추가 호출이 <b>{extra}</b>입니다. 전체 비용은 선택한 답의 {ratio}배입니다.',
        'hPass': '통과',
        'hFail': '실패',
        'hEmpty': '기록된 실행이 없습니다',
        'checkLabels': {
            'coverage': '과제 통과율',
            'savings': '가장 비싼 후보 대비 절감률',
            'tasks': '과제 수',
            'fanout_tax_ceiling': '추가 호출 비용 상한',
            'savings_ceiling': '절감률 상한',
            'escalation_gain': '재시도로 높아진 통과율',
        },
        'checkTerms': [
            ['tax ', '추가 호출 비용 '],
            ['observe-then-escalate ', '재시도 '],
            [' percentage points', '퍼센트포인트'],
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
    'Efficient coder': {'en': 'Efficient coder', 'ko': '코드 특화'},
    'Balanced': {'en': 'Balanced', 'ko': '균형형'},
    'Reasoning': {'en': 'Reasoning', 'ko': '추론형'},
    'Premium frontier': {'en': 'Premium frontier', 'ko': '프리미엄'},
}
CATALOG_REASONING: dict[str, dict[str, str]] = {
    'minimal': {'en': 'minimal', 'ko': '최소'},
    'light': {'en': 'light', 'ko': '낮음'},
    'moderate': {'en': 'moderate', 'ko': '보통'},
    'high': {'en': 'high', 'ko': '높음'},
    'maximum': {'en': 'maximum', 'ko': '최대'},
}
CATALOG_ROLES: dict[str, dict[str, str]] = {
    'mini-fast': {
        'en': "The cheapest model and the quickest to respond. It takes the simple, frequent work that doesn't need much reasoning, such as short code generation and quick validation.",
        'ko': '가장 저렴하고 응답이 빠릅니다. 짧은 코드 작성이나 간단한 검토처럼 추론이 많이 필요하지 않은 과제를 맡깁니다.',
    },
    'swift-coder': {
        'en': 'A low-cost model tuned for code. Straightforward code generation and small edits go here before a more expensive model is tried.',
        'ko': '코드 작업에 맞춘 저렴한 모델입니다. 간단한 코드 작성과 작은 수정은 더 비싼 모델보다 여기에 먼저 맡깁니다.',
    },
    'balanced-pro': {
        'en': "A general-purpose model in the middle of the price range, used when the lightweight model isn't reliable enough.",
        'ko': '비용이 중간 정도인 범용 모델입니다. 경량 모델로는 부족할 때 씁니다.',
    },
    'deep-reasoner': {
        'en': 'A more expensive model that reasons through several steps. It takes hard planning and repository patches, where a correct answer matters more than the price.',
        'ko': '비용이 더 드는 대신 여러 단계로 추론합니다. 비용보다 정확성이 중요한 계획 수립이나 저장소 수정 과제에 씁니다.',
    },
    'premium-max': {
        'en': 'The most capable and most expensive model, kept for the hardest tasks that are worth the extra cost.',
        'ko': '성능이 가장 높고 비용도 가장 많이 듭니다. 비용을 더 들일 만큼 어려운 과제에만 씁니다.',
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
