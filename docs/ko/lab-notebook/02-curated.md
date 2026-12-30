# 02 왜 같은 모델을 세 번 골랐을까?

이번에는 과제를 다섯 건으로 줄이고 후보별 통과 여부를 직접 정했습니다. 두 건은 첫 후보인 `mini-fast`가 통과했습니다.
나머지 세 건에서는 모두 `balanced-pro`를 골랐지만 이유가 달랐습니다. 두 건은 앞선 후보가 실패했고, 한 건은 여러 후보가 동점이었습니다.

모델 이름은 합성 데이터에 쓰는 별칭입니다. 실제 모델을 호출하지 않고 [미리 작성한 검사 결과](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/routing-signals.sample.json)를 읽었습니다(`measured=false`).
과제 설명은 예시를 구분하기 위한 것으로, 코드를 생성하거나 채점하지는 않았습니다.

## 다섯 건의 선택을 따라가 보니

| 과제 | 검사 결과 | 선택한 모델 | 선택 비용 |
| --- | --- | --- | ---: |
| `t-0001` `slugify` 함수 작성 | 첫 후보가 모든 검사를 통과했습니다. | `mini-fast` | $0.000487 |
| `t-0003` `parse_duration` 수정 | `swift-coder`는 컴파일과 테스트에 실패했고 나머지 세 후보는 동점이었습니다. | `balanced-pro` | $0.032793 |
| `t-0004` `GET /orders` 페이지 나누기 설계 | `swift-coder`가 테스트에 실패하고 다음 후보가 통과했습니다. | `balanced-pro` | $0.014663 |
| `t-0005` 재시도 간격 변경 검토 | 첫 후보가 모든 검사를 통과했습니다. | `mini-fast` | $0.000215 |
| `t-0006` `merge_intervals` 테스트 작성 | `mini-fast`와 `swift-coder`가 모두 테스트에 실패하고 세 번째 후보가 통과했습니다. | `balanced-pro` | $0.006880 |

왜 `t-0003`만 네 후보를 모두 비교했을까요? 이 과제의 점수가 [비교 기준](../manual/concept.md)인 0.75에 도달했기 때문입니다.
`balanced-pro`, `deep-reasoner`, `premium-max`가 모두 통과해 정책에 적힌 순서대로 셋 중 가장 저렴한 `balanced-pro`를 골랐습니다.
다른 네 건은 처음 통과한 후보에서 멈췄습니다.

!!! note "다섯 건 모두 통과했지만 합산 방식에 따라 비용이 달라집니다"
    선택한 모델만 합치면 **$0.055038**로, 매번 가장 비싼 모델을 고를 때의 $0.127136보다 **56.7%** 낮습니다.
    11번의 시도를 모두 합치면 **$0.206954**입니다. [실험 01](01-hero.md)과는 과제 수와 구성, 검사 결과가 모두 달라서
    어느 한 가지 때문에 절감률이 커졌다고 볼 수는 없습니다.

??? example "비용 차이가 가장 컸던 과제는?"
    ![다섯 건 중 두 건은 첫 시도에 통과했고 두 건은 재시도 후 통과했으며 한 건은 동점](/foundry-cost-aware-model-routing/assets/gif/curated.gif)

    **배수**로 보면 `t-0005`에서 차이가 가장 컸습니다. `deep-reasoner`의 비용은 $0.005121로 `mini-fast`의 23.8배였습니다. **금액**으로는 `t-0003`이 가장 컸습니다. 전체 차액 $0.072098 중 $0.049188은 `premium-max` 대신 `balanced-pro`를 골라 생긴 차이입니다.

## 오프라인으로 재현하기

```bash
cost-router experiment run curated
cost-router replay --json
```

`experiments/curated.yaml`의 통과 기준은 과제 3건 이상, 통과율 100%, 선택한 모델의 비용 절감률 30% 이상입니다.
두 번째 명령의 출력에서 시도한 후보(`attempts`)와 최종 선택(`chosen`)을 대조해 보세요.
`reason`에는 첫 통과(`clean-first`), 재시도(`escalated`), 동점 처리(`tie-broken`)가 표시됩니다.
`--synth`를 붙이면 같은 과제 번호에도 다른 검사 결과가 생성됩니다.

[저렴한 모델이 자주 통과한다면 비싼 후보를 아예 빼도 될까요?](03-coverage-cliff.md)
