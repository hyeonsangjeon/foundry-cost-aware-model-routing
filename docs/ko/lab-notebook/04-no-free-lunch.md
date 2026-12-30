# 04 가장 비싼 모델만 통과하면 얼마나 아낄까?

어려운 과제 여섯 건을 골라 각각 가장 비싼 후보만 통과하도록 설정했습니다.
라우터는 **6건 모두 통과**했지만 선택한 모델의 비용은 처음부터 가장 비싼 모델을 골랐을 때와 같은 **$0.24**였습니다.
여기서는 오히려 절감액이 나오면 실험에 문제가 있는 겁니다.

모델 이름은 합성 데이터에 쓰는 별칭입니다. 실제 모델을 호출하지 않고 [검사 결과](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/hard-tasks-signals.sample.json)를 직접 정했습니다(`measured=false`).
어려운 과제에 실제로 어떤 모델이 필요한지 측정한 결과는 아닙니다.

## 과제에 따라 가장 비싼 모델도 달랐다

여섯 건 모두 과제 점수가 0.85 이상으로 전체 비교 기준인 0.75를 넘었습니다.
처음 통과한 후보에서 멈추는 대신 후보를 **모두 검사**했습니다(`compare`).
더 저렴한 후보는 전부 테스트에 실패했고, 가장 저렴한 후보는 컴파일에도 실패했습니다.

| 과제 | 검사에 실패한 모델 | 유일하게 통과한 모델 | 선택 비용 |
| --- | --- | --- | ---: |
| `t-0007` 계획 수립 | `swift-coder`, `balanced-pro` | `deep-reasoner` | $0.052828 |
| `t-0036` 코드 작성 | `mini-fast`, `swift-coder` | `balanced-pro` | $0.012747 |
| `t-0032` 테스트 작성 | `mini-fast`, `swift-coder` | `balanced-pro` | $0.010589 |
| `t-0015` 검토 | `mini-fast`, `balanced-pro` | `deep-reasoner` | $0.008658 |
| `t-0024` 저장소 수정 | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.083925 |
| `t-0029` 저장소 수정 | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.068038 |

코드나 테스트를 작성할 때 `balanced-pro`는 가장 비싼 후보였습니다. 하지만 저장소를 수정하는 두 건에서는 두 번째 후보였고,
그보다 비싼 `deep-reasoner`조차 통과하지 못했습니다.

!!! note "선택한 모델의 비용 절감률은 0.0%"
    여섯 건에서 선택한 모델의 비용은 **$0.236785**입니다. 하지만 **20번의 시도**를 모두 합치면 $0.466504입니다.
    두 방식 모두 같은 모델을 골랐지만 라우터는 선택하지 않은 후보도 14번 더 검사했습니다.

??? example "가장 저렴한 모델만 골랐다면?"
    ![가장 저렴한 후보만 쓰면 여섯 건 모두 실패하고, 라우터와 가장 비싼 후보를 쓰는 방식의 선택 비용은 같음](/foundry-cost-aware-model-routing/assets/gif/limits.gif)

    과제마다 가장 저렴한 후보만 고르면 비용은 $0.020124지만 한 건도 통과하지 못합니다. [실험 03](03-coverage-cliff.md)과 달리 여기서는 비싼 후보를 남겨 두었고, 매번 그 후보가 필요했습니다.

## 오프라인으로 재현하기

```bash
cost-router experiment run limits
cost-router replay --signals samples/responses/hard-tasks-signals.sample.json
```

`experiments/limits.yaml`의 통과 기준은 과제 6건 이상, 통과율 100%입니다.
절감률 하한(`min_delta_pct`)과 상한(`max_delta_pct`)은 모두 **0.0**입니다.
입력이나 계산 방식이 바뀌어 절감률이 0%를 넘으면 `savings_ceiling` 검사에서 실패합니다.

[다음 실험에서는 여러 모델이 통과할 때 후보를 전부 비교하는 비용을 계산합니다.](05-ensemble-fanout.md)
