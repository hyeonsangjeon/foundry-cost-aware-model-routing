# 06 일곱 번 덜 시도해도 선택은 같았다

[실험 05](05-ensemble-fanout.md)에서 설정 하나만 바꿨습니다. 모든 후보를 비교하는 대신 저렴한 순서대로 검사하다가
처음 통과한 후보에서 멈췄습니다. **시도는 20번에서 13번으로** 줄었지만 여섯 과제에서 고른 모델은 각각 이전과 같았습니다.

합성 데이터에 쓰는 모델 별칭과 검사 결과, 예시 요율은 그대로 뒀습니다. 실제 모델은 호출하지 않았습니다(`measured=false`).

## 어떤 후보를 건너뛰었을까?

후보가 둘 이상이고 과제 점수가 `compare_min_value` 이상이면 모든 후보를 비교합니다.
이 기준을 **0.75에서 1.10으로** 높였습니다. 과제 점수는 최대 1.00이므로 이제 모든 과제에서 처음 통과한 후보를 고릅니다.

| 과제 번호와 점수 | 시도한 순서와 최종 선택 | 건너뛴 후보 |
| --- | --- | --- |
| `t-0003` (0.75) | `swift-coder` → **`balanced-pro`** | `deep-reasoner`, `premium-max` |
| `t-0007` (0.85) | `swift-coder` → **`balanced-pro`** | `deep-reasoner` |
| `t-0015` (0.85) | `mini-fast` → **`balanced-pro`** | `deep-reasoner` |
| `t-0032` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0036` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0024` (1.00) | `swift-coder` → `balanced-pro` → **`deep-reasoner`** | `premium-max` |

왜 선택이 같았을까요? 후보를 전부 비교할 때도 동점이면 통과한 모델 중 가장 저렴한 쪽을 골랐습니다.
저렴한 순서대로 검사하면 바로 그 모델이 처음으로 통과합니다. 그래도 `t-0024`에서는 **세 번** 시도해야 했습니다.

!!! note "비교 비용이 0이어도 재시도 비용은 남습니다"
    후보를 전부 비교하는 데 드는 추가 비용은 **$0.364011에서 $0으로** 줄었습니다.
    여섯 건 모두 통과했고, 선택한 모델의 비용도 **$0.132801**로 여전히 기준 금액 $0.250728보다 47.0% 낮습니다.
    하지만 순서대로 검사하다 실패한 일곱 번에 $0.054893이 더 듭니다. 13번의 시도를 전부 합치면 **$0.187694**입니다.

??? info "전체 비교가 6건에서 5건, 1건, 0건으로 줄어드는 지점"
    과제 점수는 난이도와 변경한 코드의 규모, 과제 유형으로 정합니다.
    아래는 [데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)에서 비교하는 네 가지 기준값입니다.
    표의 금액과 배수는 후보를 전부 비교한 과제(`compare`)만 집계한 값입니다.

    | 기준값 | 전체 비교 건수 | 선택한 모델만 (`winner_usd`) | 전체 후보 | 추가 비용 | 배수 |
    | ---: | ---: | ---: | ---: | ---: | ---: |
    | 0.00 | 6 | $0.132801 | $0.496812 | $0.364011 | 3.74배 |
    | 0.76 | 5 | $0.100008 | $0.316968 | $0.216960 | 3.17배 |
    | 0.86 | 1 | $0.061014 | $0.185132 | $0.124118 | 3.03배 |
    | 1.01 | 0 | $0 | $0 | $0 | — |

    첫 행은 실험 05의 0.75와, 마지막 행은 실험 06의 1.10과 결과가 같습니다. 전체 비교가 없으면 `winner_usd`는 0입니다. CLI는 0으로 나누는 대신 `tax_ratio`를 0으로 표시합니다. 여섯 건에서 선택한 모델의 비용은 여전히 `total_cost_usd`에 들어갑니다.

    ![기준값을 올려 전체 비교를 꺼도 최종 선택은 달라지지 않는 모습](/foundry-cost-aware-model-routing/assets/gif/adaptive.gif)

## 오프라인으로 재현하기

```bash
cost-router experiment run adaptive --json
```

`experiments/adaptive.yaml`의 통과 기준은 과제 6건 이상, 통과율 100%, 선택한 모델의 비용 절감률 40% 이상입니다.
여기에 `max_tax_ratio: 0.01`을 설정했습니다. 한 건이라도 모든 후보를 비교하면 이 [상한](../manual/experiments.md)을 넘습니다.

??? example "두 실험에서 시도 횟수와 비용을 직접 더해 보기"
    ```bash
    python - <<'PY'
    from router.experiment import load_experiment, run_experiment

    for name in ("ensemble", "adaptive"):
        traces = run_experiment(load_experiment(name)).report.traces
        costs = [a["signals"]["cost_usd"] for t in traces for a in t["attempts"]]
        print(name, len(costs), round(sum(costs), 6))
    PY
    ```

[다음 실험에서는 검사 결과를 보기 전에 모델을 한 번만 고르면 어떻게 되는지 알아봅니다.](07-model-router.md)
