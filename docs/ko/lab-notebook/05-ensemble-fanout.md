# 05 고르지 않은 후보까지 합치면 얼마일까?

과제 여섯 건에서 각각 여러 모델이 통과하도록 설정하고 후보를 모두 비교했습니다.
최종 선택한 여섯 건의 비용은 **$0.13**입니다. 선택하지 않은 14번의 시도까지 더하면
**$0.50**으로, 선택한 모델만 합쳤을 때의 **3.74배**입니다.

다섯 모델의 이름은 합성 데이터에 쓰는 별칭입니다. 실제 모델을 호출하지 않고 [직접 작성한 검사 결과](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/ensemble-fanout-signals.sample.json)와 예시 요율로 계산했습니다(`measured=false`).

## 테스트 작성 과제에서 두 모델이 통과했다

[실험 04](04-no-free-lunch.md)의 `t-0032`에서는 `balanced-pro`만 통과했습니다.
이번에는 같은 과제에서 `swift-coder`도 통과하도록 검사 결과를 바꿨습니다.

| `t-0032` 후보 | 검사 결과 | 예상 비용 |
| --- | --- | ---: |
| `mini-fast` | 컴파일과 테스트에 실패 | $0.000796 |
| `swift-coder` | 통과한 둘 중 더 저렴해서 **선택** | $0.002061 |
| `balanced-pro` | 통과했지만 `swift-coder`보다 비쌈 | $0.010589 |
| 세 후보 합계 | 결과 하나를 선택 | **$0.013446** |

`balanced-pro` 하나만 쓰면 `swift-coder` 비용의 5.14배입니다. 그런데 세 후보를 비교하면 **6.52배**가 됩니다. 저렴한 모델을 골랐어도 그 모델을 찾는 과정까지 저렴했던 건 아닙니다.

저장소를 수정하는 `t-0024`에서는 같은 규칙으로 다른 모델을 골랐습니다. `swift-coder`와 `balanced-pro`가 테스트에 실패했습니다.
`deep-reasoner`와 `premium-max`가 동점이라 둘 중 더 저렴한 `deep-reasoner`를 선택했습니다.

!!! note "47.0% 줄었다는 건 어느 쪽 비용일까?"
    여섯 건 모두 처음부터 가장 비싼 모델을 쓰면 **$0.250728**입니다. 선택한 모델만 합치면 **$0.132801**로 47.0% 낮습니다.
    하지만 나머지 후보의 비용 **$0.364011**까지 합치면 **$0.496812**로 기준 금액의 거의 두 배입니다.
    두 방식 모두 여섯 건을 통과했습니다. 답변의 품질이 더 나아졌는지는 이 검사로 알 수 없습니다.

??? example "여섯 건에서 선택한 모델과 나머지 후보의 비용"
    | 과제 | 선택한 모델 | 선택 비용 | 전체 후보 | 차액 |
    | --- | --- | ---: | ---: | ---: |
    | `t-0003` 저장소 수정 | `balanced-pro` | $0.032793 | $0.179844 | $0.147051 |
    | `t-0007` 계획 수립 | `balanced-pro` | $0.029368 | $0.088090 | $0.058722 |
    | `t-0015` 검토 | `balanced-pro` | $0.004946 | $0.013976 | $0.009030 |
    | `t-0032` 테스트 작성 | `swift-coder` | $0.002061 | $0.013446 | $0.011385 |
    | `t-0024` 저장소 수정 | `deep-reasoner` | $0.061014 | $0.185132 | $0.124118 |
    | `t-0036` 코드 작성 | `swift-coder` | $0.002619 | $0.016324 | $0.013705 |

    ![여섯 건에서 swift-coder를 두 번, balanced-pro를 세 번, deep-reasoner를 한 번 선택](/foundry-cost-aware-model-routing/assets/gif/ensemble.gif)

    그림에는 실험에 쓰인 모델 다섯 개가 모두 나오지만 과제별 후보는 세 개 또는 네 개입니다.
    별도로 [실험 01의 100건](01-hero.md)에서 매번 모든 후보를 비교하면(`all_ensemble`) $4.23,
    가장 비싼 모델만 쓰면 $2.23입니다. 두 방식 모두 100건을 통과합니다.

## 오프라인으로 재현하기

```bash
cost-router experiment run ensemble --json
cost-router replay --signals samples/responses/ensemble-fanout-signals.sample.json
```

각 과제의 `cost_usd`에는 선택한 모델의 비용만 들어갑니다. `summary.fanout`에서
전체 후보 비용(`fanout_usd`)을 선택한 모델 비용(`winner_usd`)으로 나누면 배수(`tax_ratio`),
빼면 추가 비용(`ensemble_tax_usd`)입니다. 이 [팬아웃 지표](../manual/metrics.md)는 후보를 전부 비교한 과제(`compare`)만 집계합니다.
이번에는 여섯 건 모두 해당합니다.

`experiments/ensemble.yaml`의 통과 기준은 과제 6건 이상, 통과율 100%, **선택한 모델의** 비용 절감률 40% 이상입니다.
[데모에서 선택 과정을 살펴보세요.](/foundry-cost-aware-model-routing/ko/demo/?run=1)

[처음 통과한 후보에서 멈춰도 여섯 건의 선택이 그대로일까요?](06-fanout-dial.md)
