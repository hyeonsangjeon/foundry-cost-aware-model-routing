# 과제별 후보와 설정

오프라인 실험에서는 과제 유형마다 어떤 모델을 어떤 순서로 시도할지 정해 둡니다. 테스트를 작성하는
과제는 `mini-fast`부터 시도하지만, 저장소를 수정하는 과제는 `swift-coder`부터 시도하고 `mini-fast`는
후보에 없습니다. `premium-max`는 저장소를 수정할 때만 후보에 들어갑니다. 실험 01–08에 나오는 모델
이름 다섯 개는 모두 예제용이고 실제 배포 이름이 아닙니다(`measured=false`).

## 과제 유형별 후보 { #candidates }

후보 순서는 [기본 정책](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/policy/seed_policy.yaml)에
적혀 있고, 표에서는 왼쪽 모델부터 시도합니다. **굵은 글씨**는 [예제 다섯 개](../lab-notebook/02-curated.md)를
실행했을 때 라우터가 고른 모델입니다. 유형이 같아도 과제에 따라 다른 모델을 고를 수 있습니다.

| 과제 유형 | 후보 순서 | 예제 |
| --- | --- | --- |
| 계획 수립 (`plan`) | `swift-coder` → **`balanced-pro`** → `deep-reasoner` | `t-0004` 커서 기반 페이지 나누기 설계 |
| 코드 작성 (`generate`) | **`mini-fast`** → `swift-coder` → `balanced-pro` | `t-0001` `slugify` 구현 |
| 테스트 작성 (`test`) | `mini-fast` → `swift-coder` → **`balanced-pro`** | `t-0006` `merge_intervals` 테스트 작성 |
| 검토 (`validate`) | **`mini-fast`** → `balanced-pro` → `deep-reasoner` | `t-0005` 재시도 로직 검토 |
| 저장소 수정 (`repo_patch`) | `swift-coder` → **`balanced-pro`** → `deep-reasoner` → `premium-max` | `t-0003` `parse_duration` 수정 |

비교 기준인 '가장 비싼 후보만'은 행마다 맨 오른쪽 후보를 쓰는 방식입니다. 가장 비싼 후보는 유형마다
달라서 테스트 작성에서는 `balanced-pro`, 계획 수립에서는 `deep-reasoner`입니다. 다섯 모델이 모두
후보로 들어가는 유형은 없습니다.

??? info "정책 파일의 숫자를 읽는 법"
    그림은 예제 모델 다섯 개를 저렴한 순서로 늘어놓은 것입니다. 과제 유형마다 이 중 세 개나 네 개만
    후보로 쓰고, 그림에 적힌 금액은 요율이 아닙니다. 유형별로 설정한 값은 그림 아래 표에 있습니다.

    ![예제 모델 다섯 개를 경량 모델 mini-fast부터 최상위 모델 premium-max까지 저렴한 순서로 놓은 그림](/foundry-cost-aware-model-routing/assets/models-ladder.svg)

    후보 순서는 위의 표와 같고, 칸마다 `prior_pass` / `prior_usd_resolved`를 적었습니다. 앞의 값은
    검사 결과를 자동으로 만들 때 쓰는 통과 확률입니다. 뒤의 값은 과제 하나를 해결하는 데 드는
    비용(달러)이고, 후보 순서를 정할 때 씁니다. 둘 다 가정한 값이라 실측한 통과율이나 호출 한 번의
    비용으로 읽으면 안 됩니다.

    | 과제 유형 | 첫 번째 | 두 번째 | 세 번째 | 네 번째 |
    | --- | --- | --- | --- | --- |
    | `plan` | 0.55 / 0.40 | 0.72 / 1.10 | 0.86 / 2.80 | — |
    | `generate` | 0.74 / 0.12 | 0.80 / 0.35 | 0.88 / 1.05 | — |
    | `test` | 0.68 / 0.15 | 0.79 / 0.38 | 0.86 / 1.00 | — |
    | `validate` | 0.71 / 0.14 | 0.85 / 0.95 | 0.90 / 2.50 | — |
    | `repo_patch` | 0.48 / 0.55 | 0.66 / 1.40 | 0.79 / 3.10 | 0.82 / 5.20 |

## 후보를 모두 비교하는 조건 { #selection }

라우터는 검사 결과를 읽기 전에 과제 점수와 후보 수부터 따집니다. 과제 점수는 난이도와 변경량,
과제 유형으로 매긴 값이고 계산 규칙은 아래에 적었습니다. 이 점수가 `budget.compare_min_value`(기본값
`0.75`) 이상이고 후보 수가 `budget.min_compare_candidates`(기본값 `2`) 이상이면 후보를 모두 검사해
비교합니다. 둘 중 하나라도 모자라면 순서대로 시도하다가 처음 통과한 후보에서 멈춥니다. 두 기준값은
실험 설정 파일에서 바꿀 수 있습니다.

실험 05와 06은 같은 검사 결과를 쓰고 과제 점수의 기준값만 다릅니다. 아래는 두 실험에서 `t-0003`을
처리한 과정입니다. 패치 적용, 컴파일, 테스트, 린트를 모두 통과해야 하는데, 이 검사 결과에서
`swift-coder`는 테스트에만 실패합니다.

=== "모두 비교"

    실험 05의 `ensemble.yaml`에서는 기본값을 그대로 쓰기 때문에 후보를 한꺼번에 검사합니다.
    `compare_select()`는 통과한 검사의 비율이 가장 높은 모델을 고릅니다. 여기서는 세 모델이
    동점이라 그중 정책에 먼저 나오는 `balanced-pro`를 고릅니다.

    ```text
    t-0003 ┬─ swift-coder    3/4
           ├─ balanced-pro   4/4  ← 선택
           ├─ deep-reasoner  4/4
           └─ premium-max    4/4
    ```

=== "순서대로 시도"

    실험 06의 `adaptive.yaml`에서는 기준값을 `1.1`로 올립니다. 과제 점수는 1을 넘지 않기 때문에
    모든 과제를 순서대로 시도합니다. `ordered_select()`는 검사에 실패할 때만 다음 후보로 넘어가고,
    처음 통과한 모델에서 멈춥니다.

    ```text
    t-0003 → swift-coder  3/4 → balanced-pro  4/4  ← 종료
    ```

어느 쪽이든 고른 모델은 `chosen`에 남습니다. 통과한 모델이 하나도 없으면 통과한 검사의 비율이 가장
높은 후보를 `chosen`에 적고, 그 시도의 `accepted`는 `false`로 둡니다. 오프라인 비용에는 고른 모델의
비용만 넣고, `attempts`에 있는 나머지 시도의 비용은 더하지 않습니다.

??? note "과제 유형과 과제 점수를 정하는 규칙"
    유형은 `src/router/classify.py`에서 정합니다. 과제에 `class`나 `task_class`가 있으면 그 값을 쓰고,
    둘 다 없으면 변경량을 봅니다. 40줄 이상이면 `repo_patch`로 분류합니다. 그보다 적으면 저장소 수정,
    테스트 작성, 검토, 계획 수립 순으로 키워드를 찾고, 맞는 키워드가 없으면 `generate`로 분류합니다.

    과제 점수는 `src/router/budget.py`에서 계산합니다. 과제에 숫자로 지정한 `value`가 있으면 그 값을
    씁니다. 없으면 난이도에 따라 쉬움 0.25, 보통 0.55, 어려움 0.85, 미지정 0.40에서 시작합니다.
    변경량이 100~399줄이면 0.05를, 400줄 이상이면 0.15를 더합니다. 유형이 `repo_patch`로 적혀 있으면
    여기에 0.05를 더하고, 마지막에 0과 1 사이로 맞춥니다. `t-0003`은 난이도가 보통이고 428줄을
    수정하는 과제라서 0.55 + 0.15 + 0.05 = 0.75입니다.

### 한 번만 고르는 방식 { #model-router-one-pick-vs-observe-and-escalate }

`single_call`은 위의 설정과 관계없이 비교용으로 따로 계산하는 방식입니다. 검사 결과를 보기 전에 후보를
하나 고르고, 실패해도 다시 시도하지 않습니다. `src/router/baseline.py`의 `single_call_pick()`은 과제
점수에 후보 수를 곱하고 소수점 아래를 버려 후보 번호를 정합니다. 번호는 0부터 세고 마지막 후보의
번호를 넘지 않습니다. `t-0003`에서는 `0.75 × 4 = 3`이므로 `premium-max`를 고릅니다.

## 실험 설정 파일 { #configuration }

[실험 설정 파일](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/experiments)은
모두 `samples/telemetry/mixed-coding-workload.sample.jsonl`에서 과제를 읽습니다. `dataset.synth: true`면
과제 100개의 검사 결과를 자동으로 만들고, 마지막 후보는 반드시 통과하게 합니다. `false`면
`dataset.signals`에 지정한 파일에 검사 결과가 있는 과제만 실행합니다.

| `experiments/`에 있는 파일 | `samples/responses/`에 있는 검사 결과 파일 또는 설정 | 순서대로 시도 / 모두 비교 |
| --- | --- | ---: |
| `hero.yaml`, `single-call.yaml` | `synth: true` | 74 / 26 |
| `curated.yaml` | `routing-signals.sample.json` | 4 / 1 |
| `limits.yaml` | `hard-tasks-signals.sample.json` | 0 / 6 |
| `ensemble.yaml` | `ensemble-fanout-signals.sample.json` | 0 / 6 |
| `adaptive.yaml` | `ensemble.yaml`과 같은 파일, 기준값 `1.1` | 6 / 0 |

마지막 열은 라우터가 두 방식으로 처리한 과제 수이고, 한 번만 고르는 방식은 여기에 들어가지 않습니다.
`limits.yaml`은 마지막 후보만 통과하게 만든 실험입니다. 이때도 여섯 과제의 점수가 모두 기준값을 넘기
때문에 순서대로 시도하지 않고 후보를 모두 비교합니다.

- 후보 순서는 정책 파일에서 바꿉니다. `policy`에 지정한 파일을 가장 먼저 쓰고, 없으면 환경 변수
  `COST_ROUTER_POLICY`에 적힌 파일을, 그것도 없으면 기본 정책을 씁니다.
  [후보를 줄인 정책](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml)에서는
  계획 수립, 검토, 저장소 수정의 후보에서 `deep-reasoner`를 뺐고, 저장소 수정에서는 `premium-max`도 뺐습니다.
  `policy regression --synth`는 두 정책의 후보를 합쳐 검사 결과를 한 번만 만듭니다. 그래서 후보를
  뺐을 때 맨 끝에 남은 모델이 자동으로 통과하지는 않습니다.
- 요율은 `pricing`에서 지정하고, 기본값은 `samples/pricing/illustrative.yaml`입니다. 검사 결과 파일에
  `cost_usd`가 적혀 있어도 그 값은 쓰지 않고, 토큰 수와 예시 요율로 비용을 다시 계산합니다.
- 실험의 통과 조건은 [`expect` 설정](experiments.md)에 적습니다. 결과를 검증할 때만 쓰고 모델을 고를
  때는 쓰지 않습니다. 예를 들어 `limits.yaml`은 `max_delta_pct: 0.0`이라서 절감률이 0%를 넘으면
  실패하고, `single-call.yaml`은 `min_escalation_gain: 0.30`이라서 통과율 차이가 30퍼센트포인트에
  못 미치면 실패합니다.

??? note "실제로 답한 모델의 이름이 나오는 곳"
    예제용 이름에 해당하는 실제 모델은 없습니다. Foundry로 보낸 요청에 어떤 모델이 답했는지는 응답의
    `response.model`에 적혀 있습니다. [실험 09](../lab-notebook/09-live-routing-proof.md)에서는
    `model-router` 배포 하나만 호출했는데 `gpt-5.4-2026-03-05`가 세 번, `grok-4-1-fast-reasoning`이
    두 번 답했습니다(`measured=true`). Foundry가 고른 결과라서 이 저장소의 기본 정책을 검증한 것은
    아닙니다. 실험 09의 비용 기록에는 라우터가 입력 토큰에 붙이는 요금이 빠져 있습니다.

    ![Entra 인증으로 배포 하나를 호출하면 답한 모델의 이름이 response.model에 표시됩니다](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)

## CLI로 선택 과정 보기

```bash
cost-router policy show
cost-router route-once --task-id t-0006
cost-router route-once --task-id t-0003
```

두 과제의 출력에서 `mode`, `attempts`, `chosen`을 비교하면 차이가 보입니다. 둘 다 `balanced-pro`를
고르지만 과정이 다릅니다. `t-0006`은 후보 세 개를 하나씩 시도해 마지막 후보가 통과했고, `t-0003`은
후보 네 개를 한꺼번에 비교했습니다. `t-0003`을 순서대로 시도했을 때의 비용과 시간은
[과제 하나를 네 방식으로 비교하기](head-to-head.md)에 있습니다.

## Foundry API로 구현하기 {#foundry-api}

`choose_approach.py`는 [후보를 모두 비교하는 조건](#selection)을 실제 모델의 배포에 그대로 적용한
샘플입니다. 오프라인 라우터와 같은 함수로 과제 점수를 계산하고, 점수가 `0.75` 이상이면서 후보가 둘
이상이면 후보를 모두 호출합니다. `--task`에는 실험 11–13에 쓴 과제 24개 중 하나를 적습니다. 이
과제들에는 변경량과 `class`가 적혀 있지 않아서 난이도만으로 점수가 정해지고, 어려운 과제만 기준값을
넘습니다.

```python title="samples/foundry/choose_approach.py"
--8<-- "samples/foundry/choose_approach.py:choose"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/choose_approach.py --task braid-channels
python samples/foundry/choose_approach.py --task toll-schedule

# 내 Azure 배포를 3번 호출 (요금 발생)
python samples/foundry/choose_approach.py --task toll-schedule --live
```

```text title="braid-channels"
value:     0.55 (medium)
threshold: 0.75

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept

all 2 calls    $0.000493
```

```text title="toll-schedule"
value:     0.85 (hard)
threshold: 0.75

gpt-5.4-nano   failed  $0.000216
gpt-5.4-mini   failed  $0.000785
gpt-5.4        passed  $0.018442  kept

all 3 calls    $0.019444
```

난이도가 보통인 `braid-channels`에서는 샘플이 배포를 하나씩 호출하다가 두 번째 답이 통과하자 멈췄습니다.
어려운 과제인 `toll-schedule`에서는 세 배포를 한꺼번에 호출했습니다. 통과한 답이 여럿이면 오프라인 라우터는
정책에 먼저 나온 후보를 고르지만, 샘플은 비용을 계산해서 가장 저렴한 답을 고르고 `kept`로 표시합니다. 답과
토큰 수는 내 컴퓨터에서 도는 연습용 서버가 만든 예시라서, 통과 여부와 비용은 실제 결과가 아닙니다.

샘플은 과제 유형을 보지 않고 모든 과제에 `--candidates`의 목록을 씁니다. 유형마다 다른 후보를 쓰려면
실행할 때마다 이 목록을 바꿉니다. 실험 설정 파일의 `budget.compare_min_value`에 적는 기준값은
`--threshold`로 지정합니다. 전체 코드는 GitHub의
[`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py)에서,
모델을 고르는 다른 방법은 [Foundry API 샘플 코드](foundry-samples.md#approaches)에서 볼 수 있습니다.
