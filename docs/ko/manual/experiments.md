# YAML로 모델 선택 규칙 시험하기

어떤 과제를 쓰고 모델을 어떻게 고를지 YAML 파일에 적으면 그대로 모의 실험을 돌릴 수 있습니다. 먼저 저장소에 들어 있는 예제 두 개를 실행해 봅니다. 둘 다 같은 과제 6개를 쓰는데, `ensemble`은 모든 후보를 비교하고 `adaptive`는 처음 통과한 모델에서 멈춥니다. [CLI를 설치한](install.md) 뒤 저장소 최상위 폴더에서 실행합니다. 저장된 검사 결과와 예시 요율로 계산하므로 실제 모델은 호출하지 않습니다.

```bash
cost-router experiment run ensemble
cost-router experiment run adaptive
```

## 선택한 이유 비교하기

두 실험 모두 `reproducibility  PASS`가 나오고 과제 6개의 통과율이 100%면 정상입니다. `t-0032`에서는 둘 다 `swift-coder`를 고르지만 고른 이유가 다릅니다.

| 실험 | `t-0032`의 선택 과정 |
| --- | --- |
| `ensemble` | 세 후보를 모두 비교합니다. `swift-coder`와 `balanced-pro`가 둘 다 통과해서 정책에서 순서가 앞선 `swift-coder`를 고릅니다(`tie-broken`). |
| `adaptive` | `mini-fast`가 컴파일과 테스트에 실패합니다. 다음 후보인 `swift-coder`가 통과하면 거기서 멈춥니다(`escalated`). |

두 요약에는 비용이 똑같이 $0.13으로 나옵니다. 고른 모델의 비용만 더한 값이기 때문입니다. `--json`을 붙이면 `summary.fanout`에서 모든 후보를 비교하는 데 드는 비용을 볼 수 있습니다. `ensemble`은 과제 6개에서 모두 20번 시도하고, 전부 더하면 약 $0.50으로 고른 모델 비용의 3.74배입니다. `adaptive`는 여러 후보를 동시에 비교하지 않지만, 순서대로 시도하다 실패한 호출에는 비용이 듭니다.

## 기준값 하나 바꿔 보기

아래 내용을 저장소 최상위 폴더에 `one-at-a-time.yaml`로 저장합니다. `signals` 파일에는 전체 과제 100개 중 6개의 검사 결과가 들어 있습니다.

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

`adaptive`와 마찬가지로 `reproducibility  PASS`가 나오고 `t-0032`의 이유는 `escalated`입니다. 라우터는 후보가 둘 이상이고 과제 점수가 기준값 이상일 때만 모든 후보를 비교합니다. 과제 점수는 난이도와 변경 규모 등으로 매기고 0부터 1까지라서, 기준값을 `1.1`로 두면 항상 순서대로 시도합니다. `budget`은 지출 한도처럼 보이지만 여기서는 모델을 고르는 방식을 정하는 항목입니다.

이 파일에서 `compare_min_value`만 `0`으로 바꿔 다시 실행하면 `FAIL`이 나오고 종료 코드는 `1`이 됩니다. 모든 과제에서 후보를 전부 비교하게 되어 비용 비율이 `max_tax_ratio`를 넘기 때문입니다. `expect`에는 실험 전체의 결과를 평가할 기준을 적습니다. 이 기준에 못 미쳤다고 과제를 다시 시도하지는 않습니다.

기준값을 그 사이로 두면 결과가 어떻게 달라지는지는 [기준값 네 개를 비교한 표](../lab-notebook/06-fanout-dial.md)에 있습니다. 다른 예제는 [실험 보드](../lab-notebook/index.md)에서 고를 수 있습니다.

## YAML 항목별 설명

경로는 YAML 파일의 위치와 관계없이 저장소 최상위 폴더를 기준으로 적습니다. 절대 경로를 써도 됩니다. `experiments/` 안에 넣은 파일은 `cost-router experiment list`에 나오고, 확장자를 뺀 파일 이름으로 실행할 수 있습니다. 다른 곳에 둔 파일은 위처럼 경로를 직접 적어 실행합니다.

| 항목 | 의미 |
| --- | --- |
| `name`, `title`, `summary` | 실험 이름, 화면에 표시할 제목과 설명. 이름을 생략하면 확장자를 뺀 파일 이름을 씁니다. |
| `dataset.workload` | 과제 JSONL 파일. 생략하면 기본 과제 100개를 읽습니다. |
| `dataset.signals` | 과제별 후보의 검사 결과를 담은 JSON 파일. 생략하면 기본 예제 5개를 씁니다. |
| `dataset.synth` | `true`면 `signals`를 읽지 않고 모든 과제의 검사 결과를 생성합니다. 여러 번 실행해도 같은 결과가 나옵니다. `signals: null`만 적어서는 생성되지 않습니다. |
| `policy` | 과제 유형별 후보 순서를 정한 정책 파일. 생략하면 `COST_ROUTER_POLICY`에 지정한 파일을 쓰고, 그것도 없으면 `src/policy/seed_policy.yaml`을 씁니다. |
| `pricing` | 요율표. 기본값은 `samples/pricing/illustrative.yaml`입니다. 실제 요율을 넣어도 결과는 모의 실험의 예상 비용입니다. |
| `budget.compare_min_value` | 모든 후보를 비교할 최소 과제 점수(기본값 `0.75`) |
| `budget.min_compare_candidates` | 비교하는 데 필요한 최소 후보 수(기본값 `2`) |
| `spotlight` | 결과에 따로 보여 줄 과제. 과제 ID를 적거나 `none`으로 숨깁니다. `auto`는 가장 비싼 후보의 비용이 고른 모델의 몇 배인지 계산해서, 통과한 과제 중 그 배수가 가장 큰 과제를 보여 줍니다. |

??? info "expect에 통과 기준 지정하기"
    비율은 소수로 적습니다. 20%라면 `0.20`입니다. 절감률은 과제마다 가장 비싼 후보를 쓰는 방식을 비교 기준으로 계산합니다.

    | 항목 | 검사 기준 |
    | --- | --- |
    | `min_tasks` | 평가할 최소 과제 수 |
    | `min_coverage` | 최소 과제 통과율 |
    | `min_delta_pct` | 고른 모델의 비용이 비교 기준보다 최소 얼마나 낮아야 하는지 |
    | `max_delta_pct` | 허용할 최대 절감률. `limits.yaml`에서는 `0`입니다. |
    | `max_tax_ratio` | 모든 후보를 비교한 과제에서, 후보 전체의 비용을 고른 모델의 비용으로 나눈 값의 상한. 비교한 과제가 없으면 이 값은 0입니다. |
    | `min_escalation_gain` | 모델을 한 번만 고르는 방식(`single_call`)보다 통과율이 최소 얼마나 높아야 하는지. `0.30`은 30퍼센트포인트입니다. |

    과제 100개로 실험하려면 [`experiments/hero.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/hero.yaml)을 `experiments/my-workload.yaml`로 복사하고 `name`과 입력값을 바꾼 뒤 `cost-router experiment run my-workload`를 실행합니다. `--json`을 붙이면 기준별 결과가 `checks`에 나옵니다.

??? info "과제마다 모델을 한 번만 고른 결과 평가하기"
    [실험 07](../lab-notebook/07-model-router.md)에서는 과제 점수를 보고 모델 하나를 미리 고릅니다. `cost-router foundry router --json`은 이 방식의 결과를 저장된 선택 예시 5개와 비교합니다. 출력에 `decisions=recorded`라고 나오지만, 저장소에 들어 있는 예시는 설명용으로 만든 값입니다. 예를 들어 `t-0003`의 `premium-max`는 Azure Model Router가 실제로 고른 모델이 아닙니다.

    Azure에서 실제로 수집한 파일에는 `labels.captured_from=live`가 표시됩니다. 이런 파일을 쓰더라도 선택 기록이 없는 과제나 정책에 없는 모델이 나온 과제에서는 과제 점수로 고른 모델로 통과 여부와 비용을 계산합니다.

    코드에서 직접 연동하려면 환경 변수 `AZURE_AI_FOUNDRY_ENDPOINT`와 `AZURE_AI_FOUNDRY_MODEL_ROUTER`를 설정하고 `router.foundry_router.FoundryModelRouter`의 `from_env`에 `client` 함수를 넘깁니다. 생성자는 환경 변수를 읽지 않습니다. 두 환경 변수는 `AZURE_OPENAI_ENDPOINT`와 `AZURE_MODEL_ROUTER_DEPLOYMENT`라는 이름으로 써도 됩니다. 키로 인증할 때는 `AZURE_AI_FOUNDRY_API_KEY`나 `AZURE_OPENAI_API_KEY`에서 키를 읽습니다.

    실제 클라이언트를 연결하면 요금이 발생할 수 있습니다. 이때도 모델 선택만 실제 결과로 바뀌고, 비용과 통과율은 모의 실험으로 계산합니다(`measured=false`). 실제 사용량이 필요하면 [실행 계획](run-plan.md)을 준비해서 측정합니다.

## Foundry API로 구현하기 {#foundry-api}

`choose_approach.py`도 위의 모의 실험처럼 과제 점수를 보고 후보를 순서대로 시도할지, 모두 호출할지 정합니다. 기준값은 YAML의 `budget.compare_min_value` 대신 `--threshold`로, 후보와 순서는 `policy` 파일 대신 `--candidates`로 지정합니다. 후보로는 실제 모델의 배포를 적습니다. 샘플은 저장된 검사 결과를 읽지 않고, 답으로 받은 코드를 그 과제의 테스트로 채점합니다.

```python title="samples/foundry/choose_approach.py"
--8<-- "samples/foundry/choose_approach.py:choose"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/choose_approach.py --threshold 1.1   # 순서대로 시도
python samples/foundry/choose_approach.py --threshold 0     # 모두 호출

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/choose_approach.py --threshold 1.1 \
  --candidates gpt-5.4-mini,gpt-5.4 --live
```

```text title="--threshold 1.1"
value:     0.55 (medium)
threshold: 1.1

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept

all 2 calls    $0.000493
```

```text title="--threshold 0"
value:     0.55 (medium)
threshold: 0.0

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept
gpt-5.4        passed  $0.016692

all 3 calls    $0.017185
```

이 과제의 점수는 `0.55`입니다. 기준값이 `1.1`이면 점수가 기준에 못 미쳐서 순서대로 시도하고, 두 번째 후보가 통과하면 멈춥니다. 기준값이 `0`이면 세 후보를 모두 호출하고, 통과한 답 중 가장 저렴한 것을 골라 `kept`로 표시합니다.

통과 여부와 토큰 수는 내 컴퓨터에서 도는 연습용 서버가 만든 예시입니다. 그 토큰 수로 계산한 비용도 실제 결과가 아닙니다. 전체 코드는 [`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py)이고, 설치 방법과 다른 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
