# 과제별 후보와 설정

`mini-fast`는 테스트 작성에서 첫 번째 후보지만 저장소 수정에서는 후보에 들지 않습니다.
저장소 수정의 첫 번째 후보는 `swift-coder`이고, 이때만 `premium-max`도 후보에 오릅니다.
실험 01–08에 나오는 다섯 이름은 실제 배포명이 아니라 **가상 모델 이름**입니다(`measured=false`).

## 어떤 모델이 후보에 오르나요? { #candidates }

[기본 정책](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/policy/seed_policy.yaml)에
정한 순서대로 왼쪽부터 읽으세요. **굵은 글씨**는 [예제 다섯 건](../lab-notebook/02-curated.md)에서
해당 과제에 선택된 모델입니다. 같은 유형의 과제라고 늘 이 모델을 고르지는 않습니다.

| 과제 유형 | 후보 순서 | 예제 |
| --- | --- | --- |
| `plan` | `swift-coder` → **`balanced-pro`** → `deep-reasoner` | `t-0004` 커서 기반 페이지 나누기 설계 |
| `generate` | **`mini-fast`** → `swift-coder` → `balanced-pro` | `t-0001` `slugify` 구현 |
| `test` | `mini-fast` → `swift-coder` → **`balanced-pro`** | `t-0006` `merge_intervals` 테스트 작성 |
| `validate` | **`mini-fast`** → `balanced-pro` → `deep-reasoner` | `t-0005` 재시도 로직 검토 |
| `repo_patch` | `swift-coder` → **`balanced-pro`** → `deep-reasoner` → `premium-max` | `t-0003` `parse_duration` 수정 |

**모든 과제에 프리미엄 모델을 쓰는 기준선**은 행마다 맨 오른쪽 후보를 고릅니다.
테스트 작성은 `balanced-pro`, 계획 수립은 `deep-reasoner`입니다. 다섯 모델을 전부 쓰는 과제는 없습니다.

??? info "정책 파일의 숫자를 읽는 법"
    그림은 다섯 모델의 이름을 한눈에 보기 위한 것이지 과제 하나의 처리 순서나 단가표가 아닙니다.
    과제 유형별 실제 설정값은 아래 표에서 확인하세요.

    ![경량 모델 mini-fast부터 최상위 모델 premium-max까지 가상 모델 다섯 종류](/foundry-cost-aware-model-routing/assets/models-ladder.svg)

    아래 표는 위의 후보 순서대로 `prior_pass` / `prior_usd_resolved`를 짝지어 표시합니다.
    앞의 값은 합성 검사 결과를 만들 때 쓰는 통과 확률이고, 뒤의 값은 후보 순서를 정할 때
    쓰는 과제 한 건 해결당 예상 비용(달러)입니다. 실측 통과율이나 호출 단가가 아닙니다.

    | 과제 유형 | 첫 번째 | 두 번째 | 세 번째 | 네 번째 |
    | --- | --- | --- | --- | --- |
    | `plan` | 0.55 / 0.40 | 0.72 / 1.10 | 0.86 / 2.80 | — |
    | `generate` | 0.74 / 0.12 | 0.80 / 0.35 | 0.88 / 1.05 | — |
    | `test` | 0.68 / 0.15 | 0.79 / 0.38 | 0.86 / 1.00 | — |
    | `validate` | 0.71 / 0.14 | 0.85 / 0.95 | 0.90 / 2.50 | — |
    | `repo_patch` | 0.48 / 0.55 | 0.66 / 1.40 | 0.79 / 3.10 | 0.82 / 5.20 |

## 어떤 경우에 후보를 모두 검사하나요? { #selection }

라우터는 검사 결과를 보기 전에 두 가지 조건을 확인합니다. 과제 가치가 `budget.compare_min_value`
(기본값 `0.75`) 이상이고 후보 수가 `budget.min_compare_candidates`(기본값 `2`) 이상이면
**전체 비교**를 합니다. 하나라도 충족하지 못하면 **순서대로** 검사합니다.

실험 05와 06에서 `t-0003`을 처리하는 경로를 비교해 보세요. 두 실험 모두 패치 적용,
컴파일, 테스트, 린트 네 가지 검사를 통과해야 합니다. 여기서 `swift-coder`는 테스트만 실패합니다.

=== "전체 비교"

    기본 임계값을 쓰는 `ensemble.yaml`에서는 후보를 한꺼번에 검사합니다.
    `compare_select()`는 통과한 검사의 비율이 가장 높은 모델을 고릅니다.
    세 모델이 동점이라 정책에 먼저 나온 모델이 선택됩니다.

    ```text
    t-0003 ┬─ swift-coder    3/4
           ├─ balanced-pro   4/4  ← 선택
           ├─ deep-reasoner  4/4
           └─ premium-max    4/4
    ```

=== "순차 검사"

    `adaptive.yaml`은 임계값을 모든 과제의 가치보다 높은 `1.1`로 올립니다.
    `ordered_select()`는 검사가 실패할 때만 다음 후보로 넘어가고 처음 통과한 모델에서 멈춥니다.

    ```text
    t-0003 → swift-coder  3/4 → balanced-pro  4/4  ← 종료
    ```

두 방식 모두 선택한 모델을 `chosen`에 기록합니다. 통과한 모델이 하나도 없으면 점수가
가장 높은 후보를 기록하되 해당 시도의 `accepted`는 `false`로 남깁니다. 오프라인 비용 집계에는
전체 시도(`attempts`)가 아니라 선택한 모델만 포함합니다.

??? note "과제 유형과 가치는 어떻게 정하나요?"
    `src/router/classify.py`는 `class`나 `task_class`를 먼저 봅니다. 둘 다 없고 변경량이
    40줄 이상이면 `repo_patch`로 분류합니다. 그 밖에는 저장소 수정, 테스트, 검증, 계획 순으로
    키워드를 찾고 해당 사항이 없으면 `generate`로 분류합니다.

    `src/router/budget.py`는 숫자로 지정한 `value`가 있으면 그 값을 씁니다. 없으면 쉬움 0.25,
    보통 0.55, 어려움 0.85, 미지정 0.40에서 시작합니다. 변경량이 100~399줄이면 0.05,
    400줄 이상이면 0.15를 더합니다. 유형에 `repo_patch`가 명시돼 있으면 0.05를 더합니다.
    최종 값은 0과 1 사이로 제한합니다. 난이도가 보통이고 428줄을 수정하는 `t-0003`은
    **0.55 + 0.15 + 0.05 = 0.75**입니다.

### 한 번만 고른다면? { #model-router-one-pick-vs-observe-and-escalate }

`single_call`은 예산 설정을 바꾼 것이 아니라 별도의 비교 전략입니다.
`src/router/baseline.py`의 `single_call_pick()`은 과제 가치에 후보 수를 곱한 뒤
소수점 아래를 버립니다. 후보 번호는 0부터 세고 마지막 번호를 넘지 않도록 합니다.
`t-0003`에서는 `0.75 × 4 = 3`이므로 검사 전에 `premium-max`를 고릅니다. 재시도는 없습니다.

## 어떤 파일을 바꾸면 경로가 달라지나요? { #configuration }

[실험 설정 파일](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/experiments)은
모두 `samples/telemetry/mixed-coding-workload.sample.jsonl`을 읽습니다. `dataset.synth: true`면
과제 100건의 검사 결과를 생성하고 마지막 후보는 반드시 통과하도록 합니다.
`false`면 `dataset.signals` 파일에 있는 과제 ID만 대상으로 삼습니다.

| `experiments/` 안의 파일 | `samples/responses/` 안의 검사 결과 파일 또는 설정 | 순차 검사 / 전체 비교 |
| --- | --- | ---: |
| `hero.yaml`, `single-call.yaml` | `synth: true` | 74 / 26 |
| `curated.yaml` | `routing-signals.sample.json` | 4 / 1 |
| `limits.yaml` | `hard-tasks-signals.sample.json` | 0 / 6 |
| `ensemble.yaml` | `ensemble-fanout-signals.sample.json` | 0 / 6 |
| `adaptive.yaml` | `ensemble.yaml`과 같은 파일, 임계값 `1.1` | 6 / 0 |

건수는 단일 호출이 아니라 라우터가 선택한 경로를 집계한 값입니다. `limits.yaml`에서는
마지막 후보만 통과하지만, 여섯 과제 모두 순차 재시도가 아니라 **전체 비교**를 거칩니다.

- **후보 순서:** `policy`에 지정한 파일, 환경 변수 `COST_ROUTER_POLICY`, 기본 정책 순으로
  적용합니다. [후보를 줄인 정책](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml)은
  계획, 검증, 저장소 수정에서 `deep-reasoner`를 빼고 저장소 수정에서 `premium-max`도 뺍니다.
  `policy regression --synth`는 두 정책의 후보를 합쳐 검사 결과를 한 번만 만듭니다.
  따라서 후보를 빼도 새로 맨 끝에 온 모델이 자동으로 통과하지 않습니다.
- **단가:** `pricing`의 기본값은 `samples/pricing/illustrative.yaml`입니다. 예제에 적힌
  `cost_usd`를 그대로 쓰지 않고 토큰 수와 예시 단가로 비용을 다시 계산합니다.
- **실험 통과 조건:** [`expect` 설정](experiments.md)은 모델을 고르는 데 쓰지 않고 결과를
  검증할 때 씁니다. `limits.yaml`의 `max_delta_pct: 0.0`은 절감률이 0%를 넘으면,
  `single-call.yaml`의 `min_escalation_gain: 0.30`은 통과율 차이가 30퍼센트포인트에 못 미치면 실패합니다.

??? note "실제 응답을 만든 모델은 어디서 확인하나요?"
    가상 모델 이름과 실제 배포 모델은 일대일로 대응하지 않습니다.
    [실험 09](../lab-notebook/09-live-routing-proof.md)에서는 `model-router` 배포 하나를 호출했지만
    `response.model`에는 `gpt-5.4-2026-03-05`가 세 번, `grok-4-1-fast-reasoning`이 두 번
    기록됐습니다. 실제 선택을 관찰한 결과(`measured=true`)이지 기본 정책을 검증한 결과는 아닙니다.
    당시 비용 기록에는 라우터의 입력 토큰 추가 요금이 빠져 있습니다.

    ![Entra 인증으로 배포 하나를 호출하면 response.model에 선택된 백엔드가 표시됩니다](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)

## 선택 과정을 직접 확인하기

```bash
cost-router policy show
cost-router route-once --task-id t-0006
cost-router route-once --task-id t-0003
```

`mode`, `attempts`, `chosen`을 비교해 보세요. 두 과제 모두 `balanced-pro`를 선택하지만
후보 전체를 한꺼번에 검사한 과제는 두 번째뿐입니다.
[같은 패치를 네 방식으로 비교](head-to-head.md)하면 순차 검사로 바꿨을 때의 차이도 볼 수 있습니다.
