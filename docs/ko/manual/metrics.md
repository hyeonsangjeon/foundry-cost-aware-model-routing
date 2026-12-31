# 실험 지표 읽고 저장하기

[실험 05](../lab-notebook/05-ensemble-fanout.md)의 과제 6개에서 고른 모델의 비용만 더하면
$0.132801이고, 검사한 후보 20개의 비용을 모두 더하면 $0.496812입니다. 이 페이지에서는 같은 실험을
실행해 이력에 저장하고, 두 비용이 어느 필드에 들어가는지 찾아봅니다. 합성 데이터와 예시 요율로 계산한
값이라 Azure 청구액과는 관계가 없습니다.

## 실행 결과를 이력에 저장하기

저장소 최상위 폴더에서 아래 명령을 실행하면 `ensemble` 실험의 요약이 로컬 파일에 저장됩니다.
두 명령 모두 Azure에 접속하지 않습니다.

```bash
cost-router metrics emit ensemble --store results/local/metrics.jsonl
cost-router metrics history --store results/local/metrics.jsonl \
  --experiment ensemble --limit 1 --json
```

첫 번째 명령은 지표 15개를 출력합니다. 두 번째 명령은 저장된 이력에서 가장 최근 기록 한 건을 JSON
목록으로 출력합니다. 여기서 두 비용을 비교할 때 필요한 필드만 추리면 다음과 같습니다.

```json
{
  "accepted": 6,
  "baseline_usd": 0.250728,
  "coverage": 1.0,
  "delta_pct": 0.4703,
  "ensemble_tax_usd": 0.364011,
  "fanout_candidates": 20,
  "fanout_usd": 0.496812,
  "measured": false,
  "routed_usd": 0.132801,
  "source": "fixture",
  "tax_ratio": 3.741
}
```

## 고른 모델과 나머지 후보의 비용

`parse_duration`을 고치는 과제(`t-0003`)에는 후보가 네 개 있습니다. 실험 05의 검사 결과에서
`swift-coder`는 테스트에 실패하고 `balanced-pro`, `deep-reasoner`, `premium-max`는 통과합니다. 동점이면
정책에 적힌 순서를 따르므로 `balanced-pro`를 고릅니다. 답은 하나만 쓰지만 네 후보를 모두 검사했기
때문에 비용을 두 가지로 셉니다. 네 이름은 모두 예제용이고, 프로그램은 모델을 호출하지 않고 파일에
저장된 검사 결과(`source: fixture`)를 읽습니다.

| 값 | 필드 | 계산 방법 |
| --- | --- | --- |
| 과제 통과율 | `coverage` | `accepted / tasks`로 계산하고, 여기서는 6/6입니다. 채점 커버리지와는 다른 값입니다. |
| 고른 모델의 비용 | `routed_usd` | 과제마다 고른 모델 하나의 비용만 더합니다. 과제마다 가장 비싼 후보를 쓸 때의 $0.250728보다 47.03% 낮습니다(`delta_pct = 0.4703`). |
| 전체 후보의 비용 | `fanout_usd` | `compare` 모드에서 검사한 후보의 비용을 모두 더합니다. $0.496812로, 과제마다 가장 비싼 후보를 쓸 때보다도 비쌉니다. |
| 고르지 않은 후보의 비용 | `ensemble_tax_usd` | 같은 과제의 전체 후보 비용에서 고른 모델의 비용을 뺍니다. $0.496812 − $0.132801 = $0.364011입니다. |
| 비용 배수 | `tax_ratio` | 같은 과제의 전체 후보 비용을 고른 모델의 비용으로 나눕니다. 3.74배입니다. |

`fanout_usd`에는 고른 모델의 비용이 이미 들어 있어서 `routed_usd`와 더하면 같은 비용을 두 번 세게
됩니다. `compare` 모드로 처리한 과제와 순서대로 시도한 과제가 섞여 있을 때는 `routed_usd`에
`ensemble_tax_usd`만 더합니다. 그러면 비교하고 버린 후보의 비용까지 들어가지만, 순서대로 시도하다 실패한
후보의 비용은 들어가지 않습니다.

??? note "Python으로 같은 값 계산하기"
    `fanout_stats`는 과제별 기록에서 `mode`, `attempts`, `chosen`을 읽습니다. 이 함수가 돌려주는
    `winner_usd`는 이력의 `routed_usd`와 달리 `compare` 모드로 처리한 과제만 더한 값입니다. 그런
    과제가 없으면 `winner_usd`와 `tax_ratio`는 모두 0입니다.

    ```python
    from router.experiment import load_experiment, run_experiment
    from router.metrics import extract_experiment_metrics, fanout_stats

    result = run_experiment(load_experiment("ensemble"))
    stats = fanout_stats(result.report.traces)
    print(stats["winner_usd"], stats["fanout_usd"])  # 0.132801 0.496812
    metrics = extract_experiment_metrics(result)
    print(metrics.run_id, metrics.recorded_at)  # 38fb40ba53080601 None
    ```

## 이력에 섞인 기록 구분하기

`cost-router experiment run ensemble`이나 `cost-router hero`에
`--metrics-store results/local/metrics.jsonl`을 붙여도 이력이 한 줄씩 쌓입니다. `recorded_at`은 기록한
시각(UTC)입니다. `run_id`는 실험 이름과 주요 결과로 만들기 때문에 같은 결과가 다시 나오면
값도 같습니다. 그래서 `run_id`만으로는 실행을 구별하거나 선택 과정을 검증할 수 없습니다.

기록이 어디에서 왔는지는 `--json`으로 출력한 `source`, `measured`, `dimensions`에 나옵니다.
[Foundry 어댑터](foundry-live.md)도 같은 형식으로 `foundry-live` 행을 남기는데, 저장된 응답을 읽은
기록이라면 새로 실측한 결과가 아닙니다. 채점하지 않은 실행도 이력에는 `cov=0.0%`로 표시될 수 있으니
모두 실패한 것으로 읽으면 안 됩니다. 라우터 입력 요금도 빠져 있어서 이 행으로는 절감률을 계산할 수
없습니다.

??? note "서비스에 이력을 남기거나 외부로 지표 보내기"
    `JsonlMetricsStore.history()`는 오래된 기록부터 돌려주고, `latest_per_experiment()`는 실험마다
    마지막 기록만 돌려줍니다. 로컬 서비스의 이력을 파일로 저장하려면 `RouterService`에
    `metrics_store=JsonlMetricsStore("results/local/metrics.jsonl")`을 넘기면 됩니다.
    `GET /experiment?name=ensemble`은 오프라인 실험을 한 번 실행하고 이력에 기록합니다.
    `GET /experiments`는 목록만 보여 주고 기록을 남기지 않습니다.

    `ExperimentMetrics.to_metric_records()`는 지표를 Azure Monitor나 OpenTelemetry에서 쓰는 형식으로
    바꿉니다. 지표마다 `name`, `value`, `unit`, `timestamp`, `dimensions`가 있고, 예를 들어
    `router.ensemble.tax_usd`는 `0.364011` USD입니다. `record_experiment_metrics()`를 쓰면 이력을
    저장하면서 `FoundryMetricsEmitter`에도 지표를 넘길 수 있습니다.

    `--connection-string`이나 환경 변수 `AZURE_AI_FOUNDRY_CONNECTION_STRING`,
    `APPLICATIONINSIGHTS_CONNECTION_STRING`을 설정해도 `metrics emit`은 지표를 로컬에만 모읍니다.
    외부로 보내려면 `sink`를 따로 연결해야 합니다. 명령줄과 지표에는 비밀값을 넣지 말고, 식별 정보는
    지운 뒤에 보내야 합니다. 비용이 드는 전송은 켜기 전에 반드시 승인을 받습니다.

## Foundry API로 구현하기 {#foundry-api}

위에서 저장한 `ensemble` 행은 모델을 호출하지 않고 계산한 값입니다. 실제 모델에서 같은 지표를 구하려면
응답을 하나씩 채점하고, 비용을 계산해서 더해야 합니다. 아래 표의 샘플은 과제 하나를 보내서 이 값들을
출력합니다. 비용은 모두
[`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py)의
`cost_of`로 계산합니다.

| 이력의 필드 | 샘플 | 샘플 출력에서 볼 곳 |
| --- | --- | --- |
| `routed_usd`, `fanout_usd`, `ensemble_tax_usd` | [`call_in_parallel.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/call_in_parallel.py) | 차례로 `kept`, `all 3 calls`, 두 값의 차이 |
| `baseline_usd` | [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py) | `premium only` 행의 `all calls` |
| `coverage` | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) | `tasks passed` |

실험 05처럼 후보를 모두 호출하는 샘플은 이렇게 실행합니다. `--live`를 붙이지 않으면 내 컴퓨터에서 도는
연습용 서버가 Azure 대신 답합니다.

```bash
# 연습용 서버로 무료 실행 (비용은 지어낸 토큰 수로 계산한 예시)
python samples/foundry/call_in_parallel.py

# 내 Azure 배포를 3번 호출 (요금 발생)
python samples/foundry/call_in_parallel.py --live
```

샘플은 결과를 화면에 출력하기만 하고 이력에 행을 더하지는 않습니다. 실제 호출을 파일로 남기려면
호출마다 한 행씩 저장하는 [`record_calls.py`](ledger.md#foundry-api)를 쓰세요. 표에 나온 샘플의 코드와 출력은
[실험 05](../lab-notebook/05-ensemble-fanout.md#foundry-api),
[실험 08](../lab-notebook/08-arena.md#foundry-api),
[실험 12](../lab-notebook/12-router-modes-measured.md#foundry-api) 페이지에서 설명하고, 설치 방법은
[Foundry API 샘플 코드](foundry-samples.md)에 있습니다.

과제마다 어떤 모델을 왜 골랐는지는 합계에 나오지 않습니다. 그 과정은
[감사 원장을 재생](ledger.md)하면 볼 수 있습니다.
