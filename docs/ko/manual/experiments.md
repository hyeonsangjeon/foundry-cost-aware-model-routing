# YAML로 모델 선택 규칙 시험하기

같은 과제 6개로 모든 후보를 비교할 때와 처음 통과한 모델에서 멈출 때의 차이를 살펴보세요. [CLI 설치](install.md) 후 저장소 최상위 폴더에서 실행합니다. 실제 모델을 호출하지 않고 저장된 검사 결과와 예시 요율을 씁니다.

```bash
cost-router experiment run ensemble
cost-router experiment run adaptive
```

## 선택한 이유 비교하기

두 실험 모두 `reproducibility  PASS`가 나오고 과제 6개의 통과율이 100%면 정상입니다. `t-0032`에서는 둘 다 `swift-coder`를 선택하지만 이유는 다릅니다.

| 실험 | `t-0032`의 선택 과정 |
| --- | --- |
| `ensemble` | 세 후보를 모두 비교합니다. `swift-coder`와 `balanced-pro`가 모두 통과해 정책에서 앞선 `swift-coder`를 고릅니다(`tie-broken`). |
| `adaptive` | `mini-fast`가 컴파일과 테스트에서 실패합니다. 다음 후보인 `swift-coder`가 통과하면 멈춥니다(`escalated`). |

두 요약에 표시된 $0.13은 **선택한 모델만** 합산한 비용입니다. `--json`을 붙여 `summary.fanout`을 확인해 보세요. `ensemble`에서 과제 6개에 걸쳐 시도한 20건의 예상 비용은 약 $0.50으로 선택한 모델 비용의 3.74배입니다. `adaptive`에서는 여러 후보를 동시에 비교하지 않습니다. 순서대로 재시도하는 비용까지 사라진다는 뜻은 아닙니다.

## 기준값 하나 바꿔 보기

저장소 최상위 폴더에 아래 내용을 `one-at-a-time.yaml`로 저장하세요. `signals` 파일에는 전체 과제 100개 중 6개의 검사 결과가 있습니다.

```yaml
name: one-at-a-time
dataset:
  workload: samples/telemetry/mixed-coding-workload.sample.jsonl
  signals: samples/responses/ensemble-fanout-signals.sample.json
  synth: false
budget:
  compare_min_value: 1.1
  min_compare_candidates: 2
spotlight: t-0032
expect:
  min_tasks: 6
  min_coverage: 1.0
  min_delta_pct: 0.40
  max_tax_ratio: 0.01
```

```bash
cost-router experiment run ./one-at-a-time.yaml
```

후보가 둘 이상이고 과제 점수가 기준값 이상일 때만 모든 후보를 비교합니다. 점수 범위가 0부터 1까지라서 `1.1`로 설정하면 항상 순서대로 시도합니다. 여기서 `budget`은 지출 한도가 아니라 **모델 선택 방식**을 정합니다.

이제 `compare_min_value`만 `0`으로 바꾸고 다시 실행하세요. 모든 후보를 비교하는 비용의 비율이 `max_tax_ratio`를 넘어 `FAIL`이 나오고 종료 코드는 `1`이 됩니다. `expect`는 실험 결과를 평가하는 기준이지 개별 과제의 재시도 조건이 아닙니다.

**다음 단계:** [중간 기준값을 썼을 때의 변화](../lab-notebook/06-fanout-dial.md)를 살펴보거나 [실험 보드](../lab-notebook/index.md)에서 다른 예제를 골라 보세요.

## YAML 항목별 설명

경로는 YAML 파일이 아닌 저장소 최상위 폴더 기준으로 쓰거나 절대 경로를 지정하세요. `cost-router experiment list`는 `experiments/` 안의 파일을 찾습니다. 확장자를 뺀 파일 이름으로 실행하거나 위처럼 경로를 직접 지정하세요.

| 항목 | 의미 |
| --- | --- |
| `name`, `title`, `summary` | 실험 이름과 화면에 표시할 제목 및 설명. 이름을 생략하면 확장자를 뺀 파일 이름을 씁니다. |
| `dataset.workload` | 과제 JSONL 파일. 생략하면 기본 과제 100개를 읽습니다. |
| `dataset.signals` | 과제별 후보의 검사 결과 JSON 파일. 생략하면 기본 예제 5개를 씁니다. |
| `dataset.synth` | `true`면 `signals`를 무시하고 모든 과제에 대해 매번 같은 검사 결과를 생성합니다. `signals: null`만으로는 생성하지 않습니다. |
| `policy` | 과제 유형별 후보 순서. 생략하면 `COST_ROUTER_POLICY`를 따르고, 설정하지 않았다면 `src/policy/seed_policy.yaml`을 씁니다. |
| `pricing` | 요율표. 기본값은 `samples/pricing/illustrative.yaml`입니다. 실제 요율을 넣어도 모의 실험이 실측으로 바뀌지 않습니다. |
| `budget.compare_min_value` | 모든 후보를 비교할 최소 과제 점수(기본값 `0.75`) |
| `budget.min_compare_candidates` | 비교에 필요한 최소 후보 수(기본값 `2`) |
| `spotlight` | 특정 과제 ID를 지정하거나 `none`으로 숨깁니다. `auto`는 통과한 과제 중 최고가 모델 비용을 선택한 모델 비용으로 나눈 값이 가장 큰 과제를 보여 줍니다. |

??? info "expect에 통과 기준 지정하기"
    비율은 20%라면 `0.20`으로 적습니다. 비교 기준은 과제마다 가장 비싼 모델을 선택하는 방식입니다.

    | 항목 | 검사 기준 |
    | --- | --- |
    | `min_tasks` | 최소 평가 과제 수 |
    | `min_coverage` | 최소 과제 통과율 |
    | `min_delta_pct` | 비교 기준 대비 선택한 모델 비용의 최소 절감률 |
    | `max_delta_pct` | 허용할 최대 절감률. `limits.yaml`에서는 `0`입니다. |
    | `max_tax_ratio` | 동시에 비교한 과제에서 전체 후보 비용을 선택한 모델 비용으로 나눈 비율의 상한. 동시 비교가 없으면 비율은 0입니다. |
    | `min_escalation_gain` | 한 번만 선택하는 방식(`single_call`)보다 통과율이 얼마나 높아야 하는지 지정합니다. `0.30`은 30%포인트입니다. |

    과제 100개로 실험하려면 [`experiments/hero.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/hero.yaml)을 `experiments/my-workload.yaml`로 복사한 뒤 `name`과 입력값을 바꾸고 `cost-router experiment run my-workload`를 실행하세요. `--json`을 붙이면 `checks`에서 기준별 결과를 볼 수 있습니다.

??? info "과제마다 한 번만 모델을 선택한 결과 평가하기"
    [실험 07](../lab-notebook/07-model-router.md)은 과제 난이도로 모델 하나를 미리 고릅니다. `cost-router foundry router --json`은 이 방식과 저장된 선택 예시 5개를 비교합니다. `decisions=recorded`라고 표시되지만, `t-0003`의 `premium-max` 같은 기본 예시는 Azure Model Router가 실제로 선택한 모델을 보여 주는 기록이 아닙니다.

    Azure에서 실제로 수집한 파일에는 `labels.captured_from=live`가 표시됩니다. 이때도 선택 기록이 없거나 정책에 없는 모델이 나오면 난이도로 모델을 골라 점수를 계산합니다.

    직접 연동할 때 `router.foundry_router.FoundryModelRouter`에는 `client` 함수와 `AZURE_AI_FOUNDRY_ENDPOINT`, `AZURE_AI_FOUNDRY_MODEL_ROUTER`가 필요합니다. 각각 `AZURE_OPENAI_ENDPOINT`, `AZURE_MODEL_ROUTER_DEPLOYMENT`로도 지정할 수 있습니다. 키 인증을 쓸 때는 환경 변수 `AZURE_AI_FOUNDRY_API_KEY` 또는 `AZURE_OPENAI_API_KEY`를 읽습니다.

    실제 클라이언트를 연결하면 요금이 발생할 수 있습니다. 모델 선택만 실제 결과로 바꿔도 비용과 통과율은 여전히 모의 실험 결과입니다(`measured=false`). 실제 사용량을 확인하려면 [실측 실행 계획](run-plan.md)을 준비하세요.
