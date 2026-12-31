# 06 통과하면 바로 멈추기

[실험 05](05-ensemble-fanout.md)에서는 후보를 모두 호출한 뒤에 하나를 골랐습니다. 실험 06에서는 설정 하나를 바꿔
저렴한 후보부터 순서대로 시도하고, 검사를 통과하면 바로 멈추게 했습니다. 시도는 20번에서 13번으로 줄었고
고른 모델은 여섯 과제 모두 실험 05와 같았습니다.

실험 05와 마찬가지로 실제 모델은 호출하지 않았습니다. 예제용 모델 이름과 미리 만든 검사 결과, 예시 요율도
그대로 썼습니다(`measured=false`).

## 시도하지 않은 후보

라우터는 후보가 둘 이상이고 과제 점수가 기준값(`compare_min_value`) 이상이면 후보를 모두 호출합니다.
과제 점수는 난이도와 변경 규모, 과제 유형으로 정하며 1.00을 넘지 않습니다. 실험 06에서는 기준값을
0.75에서 1.10으로 올려, 여섯 과제 모두 후보를 순서대로 시도하게 했습니다.

| 과제와 점수 | 시도한 순서와 최종 선택 | 시도하지 않은 후보 |
| --- | --- | --- |
| `t-0003` (0.75) | `swift-coder` → **`balanced-pro`** | `deep-reasoner`, `premium-max` |
| `t-0007` (0.85) | `swift-coder` → **`balanced-pro`** | `deep-reasoner` |
| `t-0015` (0.85) | `mini-fast` → **`balanced-pro`** | `deep-reasoner` |
| `t-0032` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0036` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0024` (1.00) | `swift-coder` → `balanced-pro` → **`deep-reasoner`** | `premium-max` |

실험 05에서는 통과한 모델 중 가장 저렴한 모델을 골랐습니다. 저렴한 순서로 시도해도 그 모델이 가장 먼저
통과해서 고른 모델은 달라지지 않았습니다. `t-0024`에서는 앞의 두 모델이 실패해 세 번째에 통과했습니다.

!!! note "실패한 시도 일곱 번의 비용"
    여섯 과제를 모두 통과했고, 고른 모델의 비용은 실험 05와 같은 $0.132801이었습니다. 매번 가장 비싼 후보를 쓸 때의
    $0.250728보다 47.0% 낮습니다. 후보를 모두 호출하느라 든 추가 비용은 실험 05에서 $0.364011, 실험 06에서
    $0이었습니다. 다만 순서대로 시도하다 실패한 일곱 번은 이 추가 비용에 들어 있지 않습니다. 고른 모델의 비용에
    이 일곱 번의 비용 $0.054893을 더하면, 13번을 모두 합친 전체 시도의 비용은 $0.187694입니다.

??? info "기준값에 따라 후보를 모두 호출한 과제 수"
    [데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)에서 비교하는 기준값 네 개의 결과입니다.
    비용과 배수는 후보를 모두 호출한 과제(`compare`)만 계산했습니다.

    | 기준값 | 모두 호출한 과제 수 | 고른 모델의 비용 (`winner_usd`) | 전체 후보의 비용 | 추가 비용 | 배수 |
    | ---: | ---: | ---: | ---: | ---: | ---: |
    | 0.00 | 6 | $0.132801 | $0.496812 | $0.364011 | 3.74배 |
    | 0.76 | 5 | $0.100008 | $0.316968 | $0.216960 | 3.17배 |
    | 0.86 | 1 | $0.061014 | $0.185132 | $0.124118 | 3.03배 |
    | 1.01 | 0 | $0 | $0 | $0 | — |

    첫 행은 기준값이 0.75인 실험 05와, 마지막 행은 1.10인 실험 06과 결과가 같습니다. 마지막 행처럼 후보를
    모두 호출한 과제가 없으면 `winner_usd`가 0이라 배수를 계산할 수 없어서, CLI는 `tax_ratio`를 0으로 표시합니다.
    여섯 과제에서 고른 모델의 비용은 이때도 `total_cost_usd`에 들어갑니다.

    ![기준값을 올려 후보를 모두 호출하지 않게 해도 고른 모델은 그대로입니다](/foundry-cost-aware-model-routing/assets/gif/adaptive.gif)

## 오프라인으로 재현하기

```bash
cost-router experiment run adaptive --json
```

`experiments/adaptive.yaml`의 통과 기준은 실험 05와 똑같이 과제 6개 이상, 통과율 100%, 고른 모델의 비용으로
계산한 절감률 40% 이상이고, 여기에 `max_tax_ratio: 0.01`을 더했습니다. 한 과제라도 후보를 모두 호출하면 배수가 이
[상한](../manual/experiments.md)을 넘어 실패합니다.

??? example "두 실험의 시도 횟수와 비용을 직접 더하는 코드"
    ```bash
    python - <<'PY'
    from router.experiment import load_experiment, run_experiment

    for name in ("ensemble", "adaptive"):
        traces = run_experiment(load_experiment(name)).report.traces
        costs = [a["signals"]["cost_usd"] for t in traces for a in t["attempts"]]
        print(name, len(costs), round(sum(costs), 6))
    PY
    ```

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 과제 점수를 보고 호출하는 방법을 정합니다. 점수가 기준값보다 낮으면 실제 모델 세 개를 저렴한 순서로
[하나씩 시도](01-hero.md#foundry-api)하다가 통과하면 멈춥니다. 기준값 이상이면 셋을
[동시에 호출](05-ensemble-fanout.md#foundry-api)합니다. 기준값은 `--threshold`로 정하며, 위에서 바꾼
`compare_min_value`와 같은 설정입니다. 기본값은 실험 05와 같은 0.75입니다.

```python title="samples/foundry/choose_approach.py"
--8<-- "samples/foundry/choose_approach.py:choose"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/choose_approach.py
python samples/foundry/choose_approach.py --threshold 0.5

# 내 Azure 배포를 최대 3번 호출 (요금 발생)
python samples/foundry/choose_approach.py --live
```

```text title="기준값 0.75"
value:     0.55 (medium)
threshold: 0.75

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept

all 2 calls    $0.000493
```

```text title="기준값 0.5"
value:     0.55 (medium)
threshold: 0.5

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept
gpt-5.4        passed  $0.016692

all 3 calls    $0.017185
```

두 번 모두 같은 과제를 보냈습니다. 난이도가 보통이라 점수는 0.55입니다. 기준값이 0.75일 때는 두 번째 모델에서
멈췄고, 0.5로 낮추자 `gpt-5.4`까지 호출했습니다. 두 번 다 `gpt-5.4-mini`의 답을 골랐으니 비용만 늘어난 셈입니다.
이 비용은 내 컴퓨터에서 도는 연습용 서버가 지어낸 토큰 수로 계산한 예시입니다. 전체 코드는 GitHub의
[`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py)에서,
설치 방법과 다른 샘플은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에서 볼 수 있습니다.

[다음 실험에서는 검사 결과를 보기 전에 모델을 한 번만 고르면 통과율이 어떻게 달라지는지 비교했습니다.](07-model-router.md)
