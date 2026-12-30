# CLI로 모델 선택 과정 확인하기

라우터가 더 저렴한 모델을 두고 왜 다음 모델을 골랐는지 확인해 보세요. [CLI를 설치한 뒤](install.md) 저장소 최상위 폴더에서 기본 정책으로 실행합니다. 모델 API를 호출하지 않고 예제에 저장된 검사 결과를 읽습니다.

```bash
cost-router route-once --task-id t-0004
```

## 시도한 순서대로 읽기

JSON에 후보(`candidates`)는 세 개지만 실제로 검사 결과를 확인한 후보(`attempts`)는 두 개입니다.

| 후보 | 검사 결과 | 결정 |
| --- | --- | --- |
| `swift-coder` | `tests_pass: false` | 다음 후보로 넘어갑니다. |
| `balanced-pro` | 네 가지 검사 모두 통과 | 이 모델을 선택하고 멈춥니다. |
| `deep-reasoner` | 시도하지 않음 | 앞에서 이미 통과했습니다. |

`ordered` 방식에서는 변경 사항 적용, 컴파일, 테스트, 린트 검사 중 하나라도 실패하면 다음 모델을 시도합니다. 여기서는 **모의 검사 결과**를 쓸 뿐 CLI가 직접 코드를 컴파일하거나 테스트를 돌리지는 않습니다.

선택한 모델(`chosen`)은 `balanced-pro`이고, 첫 후보가 실패해 다음 모델로 넘어갔으므로 이유(`reason`)는 `escalated`입니다. `cost_usd`의 `0.014663`은 선택한 모델의 예상 비용이지 두 시도의 합계가 아닙니다. 선택한 후보의 `accepted`도 확인하세요. `no-clean-candidate`라면 모델 이름이 표시돼도 통과한 후보는 없습니다.

## 한 문제를 네 가지 방식으로 비교하기

```bash
cost-router compare --task t-0003
```

`1h30m`을 5,400초로 변환하는 문제입니다. `swift-coder`만 쓰면 실패합니다. `swift-coder`가 실패한 뒤 `balanced-pro`를 쓰는 방식이 **통과한 방식 중** 가장 저렴합니다($0.03). 예상 응답 시간은 `premium-max`만 쓸 때 더 짧습니다. 네 후보를 동시에 쓰는 방식의 예상 비용은 $0.18입니다.

순서대로 시도할 때는 선택한 모델의 비용만, 동시에 비교할 때는 모든 후보의 비용을 합산합니다. 시간은 토큰 수로 추정한 값입니다. [네 가지 방식의 차이](head-to-head.md)를 자세히 살펴보세요.

**다음 단계:** `cost-router replay`로 과제 5개의 결과를 보거나 [대시보드에서 선택 과정을 확인하세요](dashboard.md).

## 명령어 찾아보기

`cost-router --help`를 실행하거나 각 명령 뒤에 `--help`를 붙여 보세요. 아래 예제는 유료 호출 없이 실행할 수 있습니다.

| 명령 | 확인할 내용 |
| --- | --- |
| `cost-router replay --json` | 과제 5개의 선택 과정과 요약 |
| `cost-router replay --synth` | 과제 100개 전체에 대해 생성한 모의 검사 결과 |
| `cost-router evals --synth` | 통과율(`coverage`), 비용, 과제 유형과 선택 방식 및 이유별 건수 |
| `cost-router hero --json` | 요약, 대표 과제, 통과 기준. 하나라도 미달하면 종료 코드가 0이 아닙니다. |
| `cost-router compare --json` | 한 문제를 네 가지 방식으로 비교한 결과. 기본값은 `t-0003`이며 `--task t-0001`로 바꿀 수 있습니다. |
| `cost-router experiment list` | `curated`처럼 `experiment run`에 쓸 수 있는 실험 이름 |
| `cost-router experiment run ./experiments/hero.yaml` | 이름 대신 [YAML 파일](experiments.md)로 지정한 실험의 결과 |
| `cost-router serve` | 로컬 대시보드. `cost-router hero --serve`는 자동 재생 링크도 출력합니다. |
| `cost-router proxy --smoke` | 모의 응답으로 [OpenAI 호환 프록시](openai-proxy.md)를 점검한 결과 |

??? question "같은 과제인데 왜 다른 모델을 고르나요?"
    ```bash
    cost-router route-once --task-id t-0003
    cost-router route-once --task-id t-0003 --synth
    ```

    두 결과의 `mode: compare`는 네 가지 전략을 비교하는 `compare` 명령과 다릅니다. 후보마다 검사를 통과한 비율을 구해 점수가 가장 높은 모델을 선택하고, 동점이면 정책에서 앞선 모델을 고릅니다.

    저장된 검사 결과로는 `balanced-pro`가 선택됩니다. `--synth`로 결과를 생성하면 이 모델이 모의 테스트에서 실패해 `deep-reasoner`가 선택됩니다. 입력 데이터가 달라졌을 뿐 실제 배포는 쓰지 않았습니다. 두 결과 모두 `labels.measured=false`입니다.

??? example "입력 바꾸기와 정책 비교"
    `replay`, `route-once`, `evals`, `policy simulate`, `policy regression`은 `--workload`(JSONL), `--signals`(검사 결과 JSON), `--pricing`(요율표 YAML)을 받습니다. `--synth`를 쓰면 `--signals`를 읽는 대신 검사 결과를 생성합니다. 모두 생략하면 기본 예제와 예시 요율을 씁니다.

    ```bash
    cost-router policy show
    cost-router policy validate --policy src/policy/seed_policy.yaml
    cost-router policy diff --candidate samples/policy/candidate.example.yaml
    cost-router policy simulate --policy samples/policy/candidate.example.yaml --synth
    cost-router policy regression --candidate samples/policy/candidate.example.yaml --synth
    ```

    정책은 `--policy`, `COST_ROUTER_POLICY`, 기본 정책 순으로 적용합니다. `diff`와 `regression`은 그 대신 `--base`와 `--candidate`로 비교 대상을 지정합니다. 같은 모의 검사 결과로 비교하면 이 후보 정책은 예상 비용을 줄이는 대신 통과율이 100%에서 93%로 떨어집니다.

??? example "선택 기록 저장과 검증"
    ```bash
    cost-router replay --synth --ledger reports/routing.jsonl
    cost-router ledger replay --ledger reports/routing.jsonl
    cost-router ledger measured-replay --ledger samples/ledger/arena-measured.ledger.jsonl
    ```

    `hero`, `experiment run curated`, `route-once`에도 `--ledger`를 붙일 수 있습니다. 두 번째 명령은 저장한 결정과 재생 결과를 바이트 단위로 대조합니다. 마지막 명령은 새 호출 없이 별도의 [과거 Azure 호출 기록](ledger.md)을 검증합니다.

??? example "저장된 Azure 사용량과 배포 설정 확인"
    ```bash
    cost-router foundry status --json
    cost-router foundry live --json
    cost-router models list
    cost-router models show --fleet samples/fleet/foundry-5series.fleet.yaml
    ```

    `status`는 비밀값을 가립니다. 이름과 달리 `foundry live`는 `--live`를 붙이지 않으면 저장된 기록을 읽습니다(`provenance=recorded`, `measured=false`). `model_counts`에는 `gpt-5.4`가 3회, `grok-4-1-fast-reasoning`이 2회 나옵니다. 답변은 채점하지 않았고 비용에는 라우터의 입력 토큰 추가 요금이 빠져 있습니다. `--store runs.jsonl`을 붙여도 새로 측정하는 것이 아니라 요약만 저장합니다.

    `cost-router models select`로 선택 메뉴를 열거나 다음처럼 직접 역할을 정해 [배포 모델 배정 결과](fleet.md)를 미리 보세요.

    ```bash
    cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
      --premium gpt-5.4 --ensemble gpt-5.4-nano,gpt-5.4-mini,gpt-5.4
    cost-router foundry arena --fleet .foundry-fleet.local.yaml
    ```

    `select`가 저장한 `.foundry-fleet.local.yaml`을 읽으려면 `--fleet` 또는 `FOUNDRY_FLEET_PATH`로 경로를 지정하세요. 미리 보기의 종료 코드 `2`는 정상입니다. 기존 `foundry live`와 `foundry arena` 명령에 `--live`를 붙이면 실제 요금이 발생할 수 있습니다. 새 Azure 실험은 [실행 계획을 검토하고 승인하는 방식](run-plan.md)을 쓰세요.
