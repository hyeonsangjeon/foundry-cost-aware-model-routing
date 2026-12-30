# 실험 지표 읽고 저장하기

[실험 05](../lab-notebook/05-ensemble-fanout.md)에서 채택한 답변 6개만 계산하면
**$0.132801**이지만, 검토한 후보 20개를 모두 합치면 **$0.496812**입니다.
두 금액이 왜 다른지 실행 이력에서 확인해 보세요. 합성 데이터와 예시 단가로
계산한 값이라 실제 Azure 청구액은 아닙니다.

## 한 번 실행하고 이력에서 찾기

저장소 최상위 폴더에서 `ensemble` 실험을 실행하고 요약을 로컬 파일에 남깁니다.
두 명령 모두 Azure에 접속하지 않습니다.

```bash
cost-router metrics emit ensemble --store results/local/metrics.jsonl
cost-router metrics history --store results/local/metrics.jsonl \
  --experiment ensemble --limit 1 --json
```

첫 번째 명령은 지표 15개를 출력합니다. 두 번째 명령은 가장 최근 실행 한 건을
목록으로 돌려줍니다. 그중 이번 비교에 필요한 필드만 추렸습니다.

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

## 답변 하나를 골랐는데 왜 네 개 값을 낼까?

`parse_duration`을 고치는 과제(`t-0003`)의 검사 기록을 보면 `swift-coder`는
테스트에 실패했고 `balanced-pro`, `deep-reasoner`, `premium-max`는 통과했습니다.
동점일 때는 정책에 적힌 순서를 따르므로 `balanced-pro`를 채택합니다.
네 이름은 모두 가상의 모델입니다. 프로그램은 모델을 호출하는 대신
파일에 저장된 검사 결과(`source: fixture`)를 읽습니다.

| 궁금한 점 | 필드 | 계산에 포함하는 값 |
| --- | --- | --- |
| 몇 과제를 통과했나? | `coverage` | `accepted / tasks` = 6/6입니다. 여기서는 과제 통과율이며 채점 커버리지가 아닙니다. |
| 채택한 답변만 계산하면? | `routed_usd` | 과제마다 한 개씩 셉니다. 매번 프리미엄 모델을 쓴 경우($0.250728)보다 47.03% 저렴합니다(`delta_pct = 0.4703`). |
| 후보를 전부 생성한다면? | `fanout_usd` | `compare` 모드에서 검토한 답변을 모두 셉니다. 이때는 $0.496812로 프리미엄 모델만 쓸 때보다 **더 비쌉니다**. |
| 채택하지 않은 답변에 든 비용은? | `ensemble_tax_usd` | 같은 과제에서 전체 후보 비용과 채택한 답변 비용의 차이입니다. $0.496812 − $0.132801 = $0.364011입니다. |
| 전체 후보 비용이 몇 배인가? | `tax_ratio` | 같은 과제에서 전체 후보 비용을 채택한 답변 비용으로 나누면 3.74배입니다. |

**`routed_usd`와 `fanout_usd`를 더하지 마세요.** 채택한 답변을 두 번 세게 됩니다.
후보가 하나인 과제와 여러 개인 과제가 섞여 있다면 `routed_usd`에
채택하지 않은 답변 비용(`ensemble_tax_usd`)만 더하면 됩니다.

??? note "Python에서 계산 과정 확인하기"
    `fanout_stats`는 과제별 기록에서 `mode`, `attempts`, `chosen`을 읽습니다.
    이 함수가 돌려주는 `winner_usd`는 이력의 `routed_usd`와 달리 `compare` 모드의
    과제만 집계합니다. 그런 과제가 없으면 `winner_usd`와 `tax_ratio`가 모두 0입니다.

    ```python
    from router.experiment import load_experiment, run_experiment
    from router.metrics import extract_experiment_metrics, fanout_stats

    result = run_experiment(load_experiment("ensemble"))
    stats = fanout_stats(result.report.traces)
    print(stats["winner_usd"], stats["fanout_usd"])  # 0.132801 0.496812
    metrics = extract_experiment_metrics(result)
    print(metrics.run_id, metrics.recorded_at)  # 38fb40ba53080601 None
    ```

## 이력을 비교할 때는 출처부터 확인하기

`cost-router experiment run ensemble`이나 `cost-router hero`에
`--metrics-store results/local/metrics.jsonl`을 붙여도 이력이 한 줄씩 쌓입니다.
`recorded_at`은 기록한 시각(UTC)입니다. 같은 실험에서 주요 결과가 같으면
`run_id`도 같을 수 있습니다. 이 값만으로는 실행을 구별하거나 선택 과정을 검증할 수 없습니다.

`--json`으로 `source`, `measured`, `dimensions`를 확인하세요.
[기존 어댑터](foundry-live.md)도 같은 형식으로 `foundry-live` 행을 남깁니다.
저장된 응답을 읽었다면 **새로 실측한 결과가 아닙니다**. 이력에 `cov=0.0%`로
표시돼도 전부 실패한 게 아니라 채점하지 않은 경우가 있습니다.
라우터 입력 요금도 빠져 있어 이 행으로 절감률을 계산할 수 없습니다.

??? note "서비스에 이력을 남기거나 외부로 지표 보내기"
    `JsonlMetricsStore.history()`는 오래된 기록부터, `latest_per_experiment()`는
    실험마다 마지막 기록만 돌려줍니다. 로컬 서비스에서 파일로 저장하려면
    `RouterService`에 `metrics_store=JsonlMetricsStore("results/local/metrics.jsonl")`을
    넘기세요. `GET /experiment?name=ensemble`은 오프라인 실험을 한 번 실행해
    기록하고, `GET /experiments`는 새 기록을 남기지 않고 목록만 보여줍니다.

    `ExperimentMetrics.to_metric_records()`는 `name`, `value`, `unit`,
    `timestamp`, `dimensions`를 갖춘 Azure Monitor 또는 OpenTelemetry 형식으로
    지표를 만듭니다. 예를 들어 `router.ensemble.tax_usd`는 `0.364011` USD입니다.
    `record_experiment_metrics()`로 이력을 저장하면서 `FoundryMetricsEmitter`에
    지표를 넘길 수도 있습니다.

    `--connection-string`, `AZURE_AI_FOUNDRY_CONNECTION_STRING` 또는
    `APPLICATIONINSIGHTS_CONNECTION_STRING`을 설정해도 `metrics emit`은
    로컬에서만 지표를 수집합니다. 외부 전송은 별도로 연결한 `sink`가 담당합니다.
    명령줄과 지표에 비밀값을 넣지 마세요. 식별 정보는 지우고 비용이 드는 전송은
    반드시 사전 승인을 받으세요.

합계가 아니라 특정 답변을 채택한 과정을 확인하려면 [감사 원장을 재생해 보세요](ledger.md).
