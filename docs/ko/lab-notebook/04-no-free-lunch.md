# 04 비용이 전혀 줄지 않은 여섯 과제

어려운 과제 여섯 개를 골라, 과제마다 가장 비싼 후보만 통과하도록 검사 결과를 정했습니다. 라우터는
여섯 과제를 모두 통과했지만 고른 모델의 비용은 $0.24로, 처음부터 가장 비싼 후보를 썼을 때와 같았습니다.
이 조건에서 절감액이 나온다면 계산이 잘못된 것입니다.

모델 이름은 예제용이고 실제 모델은 호출하지 않았습니다(`measured=false`). [검사 결과](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/hard-tasks-signals.sample.json)도
직접 정한 값이라, 어려운 과제에 실제로 어떤 모델이 필요한지는 이 실험으로 알 수 없습니다.

## 과제마다 통과한 모델

난이도와 변경 규모 등으로 매긴 과제 점수가 0.75 이상이면, 라우터는 처음 통과한 후보에서 멈추지 않고
후보를 모두 검사합니다(`compare`). 여섯 과제는 점수가 0.85 이상이라 모두 이렇게 검사했습니다. 가장 비싼
후보를 뺀 나머지는 전부 테스트에 실패했고, 그중 가장 저렴한 후보는 컴파일에도 실패했습니다.

| 과제 | 검사에 실패한 모델 | 유일하게 통과한 모델 | 고른 모델의 비용 |
| --- | --- | --- | ---: |
| `t-0007` 계획 수립 | `swift-coder`, `balanced-pro` | `deep-reasoner` | $0.052828 |
| `t-0036` 코드 작성 | `mini-fast`, `swift-coder` | `balanced-pro` | $0.012747 |
| `t-0032` 테스트 작성 | `mini-fast`, `swift-coder` | `balanced-pro` | $0.010589 |
| `t-0015` 검토 | `mini-fast`, `balanced-pro` | `deep-reasoner` | $0.008658 |
| `t-0024` 저장소 수정 | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.083925 |
| `t-0029` 저장소 수정 | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.068038 |

가장 비싼 후보가 어떤 모델인지는 과제 유형에 따라 다릅니다. 코드나 테스트를 작성하는 과제에서는
`balanced-pro`가 가장 비싼 후보라 통과했습니다. 저장소를 수정하는 두 과제에서는 `balanced-pro`가 두 번째
후보라 실패했고, 그보다 비싼 `deep-reasoner`도 실패했습니다.

!!! note "절감률을 계산할 때 넣지 않은 비용"
    여섯 과제에서 고른 모델의 비용은 $0.236785입니다. 처음부터 가장 비싼 후보를 쓰는 방식과 같은 모델을
    골랐기 때문에 절감률은 0.0%입니다. 그런데 라우터는 고르지 않은 후보도 14번 검사했습니다. 이것까지
    넣어 시도 20번의 비용을 모두 더하면 $0.466504입니다.

??? example "가장 저렴한 후보만 쓸 때의 결과"
    ![가장 저렴한 후보만 쓰면 여섯 과제가 모두 실패합니다. 라우터가 고른 모델의 비용은 가장 비싼 후보만 쓸 때와 같습니다](/foundry-cost-aware-model-routing/assets/gif/limits.gif)

    과제마다 가장 저렴한 후보만 쓰면 비용은 $0.020124로 낮아지지만 한 과제도 통과하지 못합니다.
    비싼 후보를 뺀 [실험 03](03-coverage-cliff.md)과 달리 실험 04에는 그 후보가 남아 있었고, 여섯 과제 모두
    그 후보만 통과했습니다.

## 오프라인으로 재현하기

```bash
cost-router experiment run limits
cost-router replay --signals samples/responses/hard-tasks-signals.sample.json
```

`experiments/limits.yaml`에는 과제 6개 이상, 통과율 100%를 기준으로 적었습니다. 절감률은 하한(`min_delta_pct`)과
상한(`max_delta_pct`)을 둘 다 0.0으로 뒀습니다. 입력이나 계산 방식이 바뀌어 절감률이 0%를 넘으면
`savings_ceiling` 검사에서 실패합니다.

[다음 실험에서는 여러 후보가 통과하도록 검사 결과를 바꾸고, 후보를 모두 호출했을 때의 비용을 계산했습니다.](05-ensemble-fanout.md)
