# 05 후보를 모두 호출했을 때의 비용

후보 모델을 모두 호출하고 그중 하나만 쓰면 비용이 얼마나 드는지 과제 여섯 개로 계산해 봤습니다.
검사를 통과한 모델이 여럿이면 그중 가장 저렴한 모델을 골랐습니다. 고른 모델의 비용만 더하면 $0.13인데,
고르지 않은 후보를 호출한 14번까지 더하면 전체 시도의 비용은 $0.50으로 늘어납니다. 반올림하기 전 값으로 3.74배입니다.

실제 모델은 호출하지 않았습니다. 다섯 모델의 이름은 예제용으로 지었고, 과제마다 여러 모델이 통과하도록
[검사 결과](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/ensemble-fanout-signals.sample.json)를
직접 작성했습니다. 비용은 예시 요율로 계산했습니다(`measured=false`).

## 테스트 작성 과제에서는 두 모델이 통과했습니다

`t-0032`는 테스트 코드를 작성하는 과제입니다. [실험 04](04-no-free-lunch.md)에서는 `balanced-pro`만 통과했지만,
실험 05에서는 `swift-coder`도 통과하도록 검사 결과를 바꿨습니다.

| `t-0032` 후보 | 검사 결과 | 예상 비용 |
| --- | --- | ---: |
| `mini-fast` | 컴파일과 테스트에 실패 | $0.000796 |
| `swift-coder` | 통과한 둘 중 더 저렴해서 **선택** | $0.002061 |
| `balanced-pro` | 통과했지만 `swift-coder`보다 비쌈 | $0.010589 |
| 세 후보 합계 | 이 중 하나만 사용 | $0.013446 |

`balanced-pro` 하나만 호출하면 `swift-coder` 비용의 5.14배가 들고, 세 후보를 모두 호출하면 6.52배가 듭니다.
더 저렴한 모델을 골랐는데도 전체 시도의 비용은 처음부터 `balanced-pro`만 쓸 때보다 높았습니다.

저장소를 수정하는 `t-0024`에서도 같은 규칙으로 모델을 골랐습니다. `swift-coder`와 `balanced-pro`는 테스트에
실패했습니다. `deep-reasoner`와 `premium-max`는 둘 다 통과해 동점이었고, 그중 저렴한 `deep-reasoner`를 골랐습니다.

!!! note "절감률 47.0%는 고른 모델의 비용만으로 계산한 값입니다"
    여섯 과제에 매번 가장 비싼 후보를 쓰면 $0.250728이 듭니다. 고른 모델의 비용은 $0.132801로 이보다 47.0% 낮습니다.
    하지만 나머지 후보의 비용 $0.364011까지 더한 전체 시도의 비용은 $0.496812로, 가장 비싼 후보만 쓸 때의 거의 두 배입니다.
    두 방식 모두 여섯 과제를 통과했습니다. 여러 모델을 호출해서 답이 더 좋아졌는지는 이 검사로 알 수 없습니다.

??? example "과제별로 고른 모델과 전체 시도의 비용"
    | 과제 | 고른 모델 | 고른 모델의 비용 | 전체 시도의 비용 | 차액 |
    | --- | --- | ---: | ---: | ---: |
    | `t-0003` 저장소 수정 | `balanced-pro` | $0.032793 | $0.179844 | $0.147051 |
    | `t-0007` 계획 수립 | `balanced-pro` | $0.029368 | $0.088090 | $0.058722 |
    | `t-0015` 검토 | `balanced-pro` | $0.004946 | $0.013976 | $0.009030 |
    | `t-0032` 테스트 작성 | `swift-coder` | $0.002061 | $0.013446 | $0.011385 |
    | `t-0024` 저장소 수정 | `deep-reasoner` | $0.061014 | $0.185132 | $0.124118 |
    | `t-0036` 코드 작성 | `swift-coder` | $0.002619 | $0.016324 | $0.013705 |

    ![과제 여섯 개에서 swift-coder를 두 번, balanced-pro를 세 번, deep-reasoner를 한 번 골랐습니다](/foundry-cost-aware-model-routing/assets/gif/ensemble.gif)

    그림에는 모델 다섯 개가 모두 나오지만 과제마다 후보는 세 개나 네 개입니다.
    [실험 01](01-hero.md)의 과제 100개로도 계산해 봤습니다. 매번 후보를 모두 호출하면(`all_ensemble`) $4.23,
    가장 비싼 후보만 쓰면 $2.23이고, 둘 다 100개를 전부 통과합니다.

## 오프라인으로 재현하기

```bash
cost-router experiment run ensemble --json
cost-router replay --signals samples/responses/ensemble-fanout-signals.sample.json
```

과제별 `cost_usd`에는 고른 모델의 비용만 들어가고, 후보를 모두 호출한 비용은 `summary.fanout`에 따로 나옵니다.
`fanout_usd`는 전체 후보의 비용, `winner_usd`는 고른 모델의 비용입니다. `fanout_usd`를 `winner_usd`로 나눈 값이
`tax_ratio`이고, 두 비용의 차이가 `ensemble_tax_usd`입니다. 이 [지표](../manual/metrics.md)는 후보를 모두 호출한
과제(`compare`)만 집계합니다. 실험 05에서는 여섯 과제가 모두 여기에 들어가서 `fanout_usd`가 전체 시도의 비용과 같습니다.

`experiments/ensemble.yaml`의 통과 기준은 과제 6개 이상, 통과율 100%, 고른 모델의 비용으로 계산한 절감률 40% 이상입니다.
과제마다 모델을 고르는 과정은 [데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)에서 볼 수 있습니다.

[다음 실험에서는 후보를 모두 호출하지 않고, 처음 통과한 모델에서 멈췄습니다.](06-fanout-dial.md)
