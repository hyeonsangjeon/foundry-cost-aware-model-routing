# 03 모델 두 개를 빼자 33건이 실패했다

라우팅 정책에서 `deep-reasoner`와 `premium-max`를 빼고 [실험 01](01-hero.md)의 100건을 다시 검사했습니다.
선택한 모델의 비용은 **$1.66에서 $0.73으로** 줄었지만 통과율도 **100%에서 67%로** 떨어졌습니다.
비용을 낮추는 대신 과제의 3분의 1을 끝내지 못했습니다.

모델 이름은 합성 데이터에 쓰는 별칭입니다. 실제 모델을 호출하지 않고 두 정책에 똑같은 검사 결과와 예시 요율을 적용했습니다(`measured=false`).

## 어떤 과제에서 실패했을까?

검토 과제 `t-0010`에서 `mini-fast`와 `balanced-pro`는 모두 린트 검사에 실패했습니다.
기존 정책에서는 다음 후보인 `deep-reasoner`가 통과했습니다. [후보를 줄인 정책](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml)에서는 더 시도할 모델이 없었습니다.

| 과제 유형 | 남은 후보 순서 | 제외한 모델 | 새로 실패한 과제 |
| --- | --- | --- | ---: |
| 계획 수립 (`plan`) | `swift-coder` → `balanced-pro` | `deep-reasoner` | 15건 중 12건 |
| 검토 (`validate`) | `mini-fast` → `balanced-pro` | `deep-reasoner` | 18건 중 8건 |
| 저장소 수정 (`repo_patch`) | `swift-coder` → `balanced-pro` | `deep-reasoner`, `premium-max` | 17건 중 13건 |
| 코드 또는 테스트 작성 (`generate`, `test`) | `mini-fast` → `swift-coder` → `balanced-pro` | 없음 | 50건 중 0건 |

기존 정책에서는 이 중 26건을 `deep-reasoner`로, 7건을 `premium-max`로 통과했습니다.
새 정책에도 과제마다 후보가 둘 이상 남았지만 이 33건을 통과할 모델은 없었습니다.

!!! warning "절감률 38.9%가 25.5%보다 낫다고 볼 수 없는 이유"
    CLI는 **각 정책에 남은 후보 중 가장 비싼 모델**을 기준으로 절감률을 계산합니다.
    후보를 빼면서 기준 금액도 **$2.23에서 $1.19로** 바뀌었습니다. 비교 기준이 달라진 데다 통과율도 기존보다 **33퍼센트포인트** 낮습니다.

??? info "두 정책에 같은 검사 결과를 쓰는 이유"
    정책을 비교할 때 `--synth`를 붙이면 두 정책의 후보를 합쳐 검사 결과를 한 번만 만듭니다.
    과제 유형별로 합친 목록에서 가장 비싼 모델은 반드시 통과하도록 설정합니다.
    이 모델을 빼더라도 다음으로 비싼 모델까지 통과가 보장되지는 않습니다.
    두 정책을 따로 실행하면서 검사 결과를 새로 만들면 이 문제가 드러나지 않습니다.

    선택한 모델의 비용 합계는 반올림 전 각각 $1.659167과 $0.727969입니다.
    통과하지 못한 과제에서도 후보 하나를 골라 비용에 넣습니다. 따라서 `chosen`에 모델 이름이 있다고 해서 통과한 것은 아닙니다.
    새 정책에서 [206번의 시도를 모두 합치면](../manual/projection-results.md#results) $1.238727입니다.

## 오프라인으로 재현하기

```bash
cost-router policy validate --policy experiments/policies/cost-cut.yaml
cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth
```

첫 명령에서는 정책 파일이 유효하다고 나옵니다. 두 번째 명령은 통과율 하락을 보여 주지만 그 자체를 오류로 처리하지는 않습니다.
`signals=shared-synth`인지 확인하고 `coverage: 67.0%`를 기존의 100%와 비교해 보세요. 여기서 `coverage`는 [과제 통과율](../manual/glossary.md)입니다.

[다음 실험에서는 비싼 후보를 남겨 두고 모든 과제에서 그 모델만 통과하도록 설정합니다.](04-no-free-lunch.md)
