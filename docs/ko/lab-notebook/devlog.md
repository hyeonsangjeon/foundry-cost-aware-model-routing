---
description: 모의 실험을 화면에 그리던 때부터 첫 Azure 호출과 사용량 재검증까지, 2026년 7월에 바꾼 내용을 정리했습니다.
---

# 모델 이름을 직접 확인하기까지 {#_1}

처음에는 그래프에 점 세 개를 찍었습니다. 그러다 “어느 모델이 어떤 문제를 풀었나?”라는 질문이
남았습니다. 문제를 직접 쓰고, Azure에 보내고, 응답을 다시 확인할 방법까지 만든 2026년 7월의 개발 일지입니다.

| 궁금한 것 | 당시 기록 |
| --- | --- |
| 실제로 Grok과 GPT가 번갈아 답했나? | [7월 22일, 첫 호출](#2026-07-22-foundry-model-router-measured-true) |
| 다시 돈을 내지 않고 결과를 확인할 수 있나? | [7월 27일, 사용량 검증](#2026-07-27-10) |
| 처음에는 모델을 어떻게 비교했나? | [7월 15일, 세 개의 점](#2026-07-15-2-pr-8) |

아래는 최신 기록부터 정리했습니다. **7월 22일 이전의 숫자는 모두 모의 실험**입니다.
그 뒤에도 실제 사용량, 저장한 응답을 재생한 결과, 예시 단가로 계산한 비용은 구분해서 읽어 주세요.
각 날짜의 세부 변경과 당시 테스트 기록은 [일지 원문](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/2e0eea42a359d312e3a2dd1b3c29a89ffbb960a4/docs/ko/lab-notebook/devlog.md)에 남아 있습니다.

## 7월 25–27일에 기록을 다시 확인하다

### 7월 27일 / 다섯 건을 다시 계산하다 {#2026-07-27-10}

처음 호출한 뒤 남은 건 JSONL 파일이었습니다. 나중에 금액 한 줄이 바뀌어도 알아챌 수 있을까요?
[실험 10](10-measured-ledger.md)에서는 실험 09의 기록으로 `samples/ledger/arena-measured.ledger.jsonl`을
만들었습니다. `scripts/build_measured_ledger_sample.py`가 같은 시각을 써서 매번 같은 파일을 만듭니다.
Azure에 새 요청을 보내지는 않았습니다.

```bash
cost-router ledger measured-replay --ledger samples/ledger/arena-measured.ledger.jsonl
```

다섯 건 모두 재생됐습니다. 비용만 바꾸면 `record_hash`가 맞지 않았고, 변경한 기록의 해시도
다시 계산하면 이번에는 `arms.router.calls[0].cost_usd`에서 사용량과 금액이 맞지 않았습니다.
**기록이 일치해도 처음 적용한 요율이 완전했다는 뜻은 아닙니다.**

### 7월 26일 / 원장에 단가도 남기다 {#2026-07-26}

지금 단가로 과거 실행을 다시 계산하면 당시 금액을 검증할 수 없습니다.
`MeasuredLedgerRecord`에 `pricing_snapshot`을 넣고, `MeasuredJsonlLedger`가
`previous_hash`로 앞줄과 연결하게 했습니다. `foundry arena --ledger`로 쓰면 저장 직후
형식과 비용을 검사합니다. 실측 기록과 오프라인 기록은 [서로 다른 원장](../manual/ledger.md)에 둡니다.

### 7월 25일 / 검사 결과에 출처를 붙이다 {#2026-07-25-routersignals}

네 실행 경로가 각각 신호의 출처를 추측하고 있었습니다. `router/signals.py`에
`SignalSource`를 두고 `SignalBundle`에 결과와 출처(`kind`)를 함께 담았습니다.
`assert_offline_ledger_kind`가 실측 신호를 만나면 오프라인 원장에 한 줄도 쓰기 전에 멈춥니다.

## 7월 22–24일에 실제 응답을 받다

### 7월 24일 / 모델 선택과 채점을 구분하다 {#2026-07-24-azure-foundry-router}

`foundry router`에 실제 모델 선택을 연결했습니다. `azure_router_choice_client`가 배포와 과제를
받아 모델명을 돌려줍니다. 기본 명령은 저장된 선택을 읽습니다. `--capture`는 `--live` 없이 쓰면
종료 코드 2로 끝나고 파일을 만들지 않습니다.

당시 예시 규칙은 $0.087030에 60%, 저장한 선택은 $0.127136에 100%였습니다.
실제 제품 이름이 모의 후보에 없으면 예시 규칙으로 채점합니다. **선택을 실제로 관측했더라도
이 두 비용과 통과율은 오프라인 계산**입니다(`measured=false`).

### 7월 23일 / 가짜 사용량을 실제 기록으로 교체하다 {#2026-07-23-azure-capture}

이전의 `model-router-usage.sample.json`은 사람이 쓴 토큰 수와 예시 모델명이었습니다.
`foundry live --capture <path>`로 만든 기록에는 실제 모델명과 토큰 수가 들어갑니다.
원본 출처는 `captured_from=live`여도 파일을 읽을 때는 `provenance=recorded`입니다.

재생 화면에 나온 $0.020334에는 라우터 입력 요금이 빠져 있습니다. 채점할 근거도 없어서
예전의 0% 대신 `coverage=null`로 표시했습니다. 0점과 미채점은 다릅니다.

### 7월 22일 / 한 배포에서 서로 다른 이름이 돌아오다 {#2026-07-22-foundry-model-router-measured-true}

`model-router` 하나에 프롬프트 다섯 개를 보냈습니다. 응답의 `model`을 읽어 보니
**`gpt-5.4`가 세 번, `grok-4-1-fast-reasoning`이 두 번**이었습니다.
두 번 실행했을 때 이 다섯 과제의 배정은 같았습니다. 다음에도 고정된다는 보장은 없습니다.

[실험 09의 과제별 기록](09-live-routing-proof.md)은 이 저장소에서 처음으로 `measured=true`입니다.
실제 사용량과 대기 시간은 받았지만 정답 여부는 채점하지 않았습니다.
처음 적용한 `illustrative.yaml`의 기본 요율도 실제 청구 단가가 아닙니다.

### 7월 22일 / 키가 없는 환경을 지원하다 {#2026-07-22-microsoft-entra-id}

키 인증을 끈 계정에서도 모델을 호출할 수 있도록 Microsoft Entra ID 인증을 붙였습니다.
`FoundryConfig`와 `AzureModelRouterClient`가 자격 증명을 선택하고,
`cost-router foundry status`에서 어떤 방식을 쓸지 확인합니다.
현재의 [Foundry 준비 절차](../manual/foundry-setup.md)에서 역할과 로그인 방법을 확인하세요.

## 7월 19–21일에 비교할 문제를 쓰다

### 7월 21일 / 숫자 앞에 문제를 보여 주다 {#2026-07-21}

난이도, 토큰 수, 비용만 봐서는 모델이 풀던 문제가 무엇인지 알 수 없었습니다.
`samples/prompts/curated-arena.sample.json`에 제목, 문제, 합격 기준을 썼습니다.
공개 벤치마크 점수가 아니라 **직접 만든 예제**입니다. 문장을 바꾼다고 미리 만든 검사 결과가
바뀌지는 않습니다. `t-0003`의 선택 비용도 $0.032793 그대로였습니다.

### 7월 21일 / 보낼 수 있는 입력을 따로 만들다 {#2026-07-21-live-sendable}

대시보드에 문장을 보여 주는 것과 배포로 보내는 건 다른 일입니다. 같은 다섯 과제에 프롬프트를
넣어 `samples/telemetry/curated-arena-live.sample.jsonl`로 만들었습니다.
저장한 응답을 읽는 경로와 모의 클라이언트가 다섯 요청을 받는 경로를 확인했습니다.
이날은 아직 Azure에 보낸 게 아닙니다. [입력 파일 고르기](../manual/workload-inventory.md)

### 7월 20일 / 한 문제를 네 방식으로 풀다 {#2026-07-20}

`cost-router compare --task t-0003`으로 최저가 고정, 최고가 고정, 전체 후보 비교,
순차 재시도를 나란히 놓았습니다. 첫 방식만 실패했습니다. 통과한 방식 중 순차 재시도는
선택 비용이 가장 낮았지만 예상 대기 시간은 가장 길었습니다.

병렬 호출은 가장 오래 걸리는 후보의 시간, 순차 호출은 각 후보의 시간을 더한 값입니다.
실제 시계로 잰 시간이 아닙니다. [실험 08에서 계산 따라가기](08-arena.md)

### 7월 19일 / 설정을 채워도 바뀌지 않던 이유 {#2026-07-19-env}

`.env`를 채워도 `credentialed: no`였습니다. 코드가 프로세스의 환경 변수만 읽고 있었기 때문입니다.
`load_dotenv_file()`로 `foundry status`와 `foundry live`가 `.env`도 읽게 했습니다.
이미 설정한 환경 변수가 우선이고, 다른 파일은 `--env-file`로 지정합니다. 설정값 자체는 출력하지 않습니다.

### 7월 19일 / 선택이 아니라 사용량을 읽다 {#2026-07-19-azure-foundry}

이전 방식은 모델을 누가 고를지만 바꿀 수 있었습니다. `src/router/foundry_live.py`에서
응답의 `model`과 `usage`를 받아 금액을 계산하도록 바꿨습니다. 당시 가상 응답으로 계산한
$0.156730과 오프라인 규칙으로 계산한 $0.087030이 달라져 사용량의 영향을 확인했습니다.
이때 쓰던 예시 파일은 7월 23일에 교체했습니다. [현재 어댑터 사용법](../manual/foundry-live.md)

## 7월 15–18일에 싼 선택의 한계를 보다

### 7월 18일 / 일곱 실험을 이어 읽다 {#2026-07-18-7}

앞의 두 실험에서는 채택한 답의 비용이 25.5%, 56.7% 줄었습니다. 그 뒤 다섯 실험에서는
통과율이 떨어지거나 추가 호출에 돈이 드는 경우를 살폈습니다. 이날 만든 글은 새 측정이 아니라
[오프라인 결과](../manual/projection-results.md)를 이어 읽기 위한 해설이었습니다.

### 7월 16일 / 한 번만 고르면 놓치는 것 {#2026-07-16-07}

합성 과제 100개에서 난이도로 한 번 고르면 52개, 검사 결과를 보고 고르면 100개가 통과했습니다.
채택한 답만 따지면 각각 $1.59와 $1.66입니다. 통과율 차이는 48퍼센트포인트였습니다. [실험 07](07-model-router.md)은
`min_escalation_gain: 0.30`으로 그 차이가 30퍼센트포인트 이상인지 확인했습니다.

당시 명령은 `experiment run model-router`였습니다. 지금은 `cost-router experiment run single-call`과
`experiments/single-call.yaml`을 사용합니다. 합성 규칙의 이름을 바꾼 것이지 Azure 배포 이름을
바꾼 건 아닙니다.

### 7월 16일 / 여러 후보를 부르는 문턱을 높이다 {#2026-07-16-06}

`compare_min_value`를 0에서 1.01까지 바꿔 보니 후보 전부를 부르는 과제가 여섯 개에서
하나도 남지 않았습니다. 전체 비교에 드는 추가 비용은 $0.364011에서 0으로 줄었지만
순서대로 시도하다 실패한 일곱 건에는 여전히 비용이 들었습니다. 선택한 모델과 통과율은 그대로였습니다. [실험 06](06-fanout-dial.md)의
`cost-router experiment run adaptive`는 기준값 1.1로 이 경우를 재현합니다.

### 7월 16일 / 선택하지 않은 답도 돈이 든다 {#2026-07-16-05-foundry}

`cost-router experiment run ensemble`에서 채택한 답만 더하면 $0.132801,
부른 후보를 다 더하면 $0.496812였습니다. [실험 05](05-ensemble-fanout.md)에서 본 3.74배는
**전체 비용을 채택한 답의 비용으로 나눈 값**입니다.
`src/router/metrics.py`에 이 수치를 남기고 [실행 이력](../manual/metrics.md)에서도 비교하도록 했습니다.

### 7월 16일 / 좋은 결과 옆에 반례를 두다 {#2026-07-16-3-readme}

README 첫 화면에 01–04의 질문과 결과를 나란히 뒀습니다. 비용이 줄어든 예제 옆에
통과율이 떨어진 예제와 절감이 전혀 없던 예제를 같이 보여 주고 싶었습니다.

### 7월 16일 / 빠진 33문제를 그래프로 그리다 {#2026-07-16-2-ab}

마지막 후보를 없앤 `cost-cut` 정책은 $1.66 대신 $0.73만 들었습니다. 하지만 통과율은
100%에서 67%가 됐습니다. `GET /regression`과 `regression.json`을 연결해
[실험 03](03-coverage-cliff.md)의 두 값을 한 화면에서 비교하게 했습니다.

### 7월 16일 / 절감률에 상한을 두다 {#2026-07-16-04}

어려운 여섯 문제에서 가장 비싼 후보만 통과하게 했습니다. `cost-router experiment run limits`의
선택 비용과 기준 비용은 각각 $0.236785였습니다. [실험 04](04-no-free-lunch.md)는
`max_delta_pct: 0.0`을 두어 이 예제에서 절감이 생기면 오히려 실패합니다.

### 7월 15일 / 배포 도구를 바꾸다 {#2026-07-15-3-ci-node-24}

Node 20 지원 종료 경고에 맞춰 GitHub Actions의 `checkout`을 v5, `setup-python`을 v6,
`upload-pages-artifact`와 `deploy-pages`를 v5로 올렸습니다. 계산 방법은 바꾸지 않았습니다.

### 7월 15일 / 세 개의 점으로 시작하다 {#2026-07-15-2-pr-8}

가로축에 비용을, 세로축에 통과율을 놓았습니다. 처음에는 싼 모델로 고정한 점,
비싼 모델로 고정한 점, 실패할 때만 다음 후보를 부르는 점 세 개뿐이었습니다.
마지막 점이 같은 통과율에서 더 왼쪽에 놓인 이유가 이후 실험의 출발점이 됐습니다.
[당시 변경](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/8)과
[지금의 오프라인 데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)를 비교해 보세요.

그다음에는 실제 코딩 문제에 도전했습니다. [같은 24문제를 세 번 돌린 이야기](story-arc.md)로 이어집니다.
