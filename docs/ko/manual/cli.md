# CLI로 모델 선택 과정 확인하기

라우터는 저렴한 모델이 검사에 실패하면 다음 모델을 시도합니다. [CLI를 설치한](install.md) 뒤 저장소 최상위 폴더에서 아래 명령을 실행하면 과제 하나에서 이 과정이 어떻게 진행되는지 JSON으로 나옵니다. 예제에 저장된 검사 결과를 읽기 때문에 모델 API는 호출하지 않습니다. 이 페이지의 다른 명령도 `--live`를 붙이지 않으면 유료 호출을 하지 않습니다. `cost-router proxy`만 예외인데, 환경 변수에 클라우드 키가 있으면 `--live` 없이도 유료 모델을 호출할 수 있습니다.

```bash
cost-router route-once --task-id t-0004
```

## 출력 읽기

기본 정책을 그대로 쓰면 JSON에 후보(`candidates`)가 세 개 나오지만 실제로 시도한 기록(`attempts`)은 두 개입니다.

| 후보 | 검사 결과 | 결정 |
| --- | --- | --- |
| `swift-coder` | `tests_pass: false` | 다음 후보로 넘어갑니다. |
| `balanced-pro` | 네 가지 검사 모두 통과 | 이 모델을 선택하고 멈춥니다. |
| `deep-reasoner` | 시도하지 않음 | 앞의 후보가 통과해서 여기까지 오지 않습니다. |

JSON에 나오는 `ordered`는 후보를 순서대로 시도하는 방식입니다. 변경 사항 적용, 컴파일, 테스트, 린트 네 가지를 검사하고 하나라도 실패하면 다음 모델로 넘어갑니다. 여기에 나온 검사 결과는 예제용으로 미리 만든 값입니다. CLI가 실제로 코드를 컴파일하거나 테스트를 돌리지는 않습니다.

`chosen`에는 선택한 모델인 `balanced-pro`가 나옵니다. `reason`이 `escalated`인 것은 첫 후보가 실패해서 다음 모델로 넘어갔기 때문입니다. `cost_usd`의 `0.014663`은 `balanced-pro`의 예상 비용이고, 실패한 `swift-coder`의 비용은 들어 있지 않습니다.

통과한 후보가 하나도 없어도 `chosen`에는 모델 이름이 나옵니다. 이때 `reason`은 `no-clean-candidate`입니다. 모델 이름만 보고 통과했다고 생각하기 쉬우니 선택한 후보의 `accepted`도 함께 봐야 합니다.

## 과제 하나를 네 방식으로 비교하기

```bash
cost-router compare --task t-0003
```

`1h30m`을 5,400초로 바꾸도록 함수를 고치는 과제입니다. `swift-coder`만 쓰는 방식은 검사에 실패합니다. 통과한 방식 중에서는 `swift-coder`가 실패한 뒤 `balanced-pro`를 쓰는 방식이 $0.03으로 가장 저렴합니다. 예상 응답 시간은 `premium-max`만 쓰는 방식이 이보다 짧습니다. 네 후보를 동시에 호출하는 방식의 예상 비용은 $0.18입니다.

순서대로 시도하는 방식에서는 고른 모델의 비용만 세고, 동시에 호출하는 방식에서는 모든 후보의 비용을 더합니다. 응답 시간은 토큰 수로 추정한 값입니다. 방식별로 계산한 과정은 [과제 하나를 네 방식으로 비교하기](head-to-head.md)에 자세히 적었습니다.

`cost-router replay`를 실행하면 과제 5개의 결과가 한꺼번에 나옵니다. 터미널 대신 화면에서 보려면 [대시보드](dashboard.md)를 띄우면 됩니다.

## 명령어 목록

`cost-router --help`를 실행하면 전체 명령이 나오고, 각 명령 뒤에 `--help`를 붙이면 그 명령의 옵션이 나옵니다.

| 명령 | 볼 수 있는 내용 |
| --- | --- |
| `cost-router replay --json` | 과제 5개의 선택 과정(JSON). 요약은 텍스트로 출력할 때만 나옵니다. |
| `cost-router replay --synth` | 과제 100개 전체의 선택 과정과 요약. 검사 결과는 자동으로 생성합니다. |
| `cost-router evals --synth` | 통과율(`coverage`)과 비용, 그리고 과제 유형별, 선택 방식별, 이유별 건수 |
| `cost-router hero --json` | 요약과 통과 기준별 결과, 그리고 통과한 과제 중 절감률이 가장 큰 과제 하나. 기준에 하나라도 못 미치면 종료 코드가 0이 아닙니다. |
| `cost-router compare --json` | 과제 하나를 네 방식으로 비교한 결과. 기본 과제는 `t-0003`이고 `--task t-0001`처럼 바꿀 수 있습니다. |
| `cost-router experiment list` | `curated`처럼 `experiment run` 뒤에 붙일 수 있는 실험 이름 |
| `cost-router experiment run ./experiments/hero.yaml` | 이름 대신 [YAML 파일](experiments.md) 경로로 지정한 실험의 결과 |
| `cost-router serve` | 로컬 대시보드. `cost-router hero --serve`로 띄우면 자동으로 재생되는 주소도 나옵니다. |
| `cost-router proxy --smoke` | 모의 응답으로 [OpenAI 호환 프록시](openai-proxy.md)를 점검한 결과 |

??? info "같은 과제에서 다른 모델을 고르는 경우"
    ```bash
    cost-router route-once --task-id t-0003
    cost-router route-once --task-id t-0003 --synth
    ```

    첫 번째 명령은 저장된 검사 결과를 읽어 `balanced-pro`를 고릅니다. 두 번째 명령은 `--synth`로 생성한 검사 결과를 쓰는데, 여기서는 `balanced-pro`가 테스트에 실패해서 `deep-reasoner`를 고릅니다. 검사 결과가 달라서 선택도 달라진 것이고, 두 명령 모두 실제 배포는 쓰지 않습니다(`labels.measured=false`).

    두 결과에 나오는 `mode: compare`는 모든 후보를 검사한 뒤 하나를 고르는 방식입니다. 위에서 네 방식을 비교한 `compare` 명령과는 이름만 같습니다. 후보마다 통과한 검사의 비율을 점수로 매겨 가장 높은 모델을 고르고, 점수가 같으면 정책에서 순서가 앞선 모델을 고릅니다.

??? example "입력 바꾸기와 정책 비교"
    `replay`, `route-once`, `evals`, `policy simulate`, `policy regression`에는 `--workload`(JSONL), `--signals`(검사 결과 JSON), `--pricing`(요율표 YAML)으로 다른 입력 파일을 지정할 수 있습니다. `--synth`를 붙이면 `--signals` 파일을 읽지 않고 검사 결과를 생성합니다. 아무것도 지정하지 않으면 기본 예제와 예시 요율을 씁니다.

    ```bash
    cost-router policy show
    cost-router policy validate --policy src/policy/seed_policy.yaml
    cost-router policy diff --candidate samples/policy/candidate.example.yaml
    cost-router policy simulate --policy samples/policy/candidate.example.yaml --synth
    cost-router policy regression --candidate samples/policy/candidate.example.yaml --synth
    ```

    정책은 `--policy`로 지정한 파일, `COST_ROUTER_POLICY`, 기본 정책 순으로 찾습니다. `diff`와 `regression`에는 `--policy` 대신 `--base`와 `--candidate`로 비교할 정책을 지정합니다. 마지막 명령은 두 정책에 같은 모의 검사 결과를 적용합니다. 후보 정책은 기본 정책보다 예상 비용이 낮지만 통과율이 100%에서 93%로 떨어집니다.

??? example "선택 기록 저장과 검증"
    ```bash
    cost-router replay --synth --ledger reports/routing.jsonl
    cost-router ledger replay --ledger reports/routing.jsonl
    cost-router ledger measured-replay --ledger samples/ledger/arena-measured.ledger.jsonl
    ```

    첫 번째 명령은 선택 과정을 재생하면서 파일에 저장합니다. 두 번째 명령은 그 기록을 다시 재생해서 저장한 결정과 바이트까지 같은지 대조합니다. `--ledger`는 `hero`, `experiment run curated`, `route-once`에도 붙일 수 있습니다. 세 번째 명령은 저장소에 들어 있는 [Azure 호출 기록](ledger.md)을 검증합니다. 이때도 Azure에는 접속하지 않습니다.

??? example "저장된 Azure 사용량과 배포 설정 확인"
    ```bash
    cost-router foundry status --json
    cost-router foundry live --json
    cost-router models list
    cost-router models show --fleet samples/fleet/foundry-5series.fleet.yaml
    ```

    `status`는 Foundry 연결 설정을 보여 주고 비밀값은 가립니다. `foundry live`는 이름과 달리 `--live`를 붙이지 않으면 저장된 기록을 읽습니다(`provenance=recorded`, `measured=false`). 이 기록의 `model_counts`에는 `gpt-5.4`가 3회, `grok-4-1-fast-reasoning`이 2회 나옵니다. 답변은 채점하지 않았고, 비용에는 라우터가 입력 토큰에 붙이는 추가 요금이 빠져 있습니다. `--store runs.jsonl`은 이 요약을 파일에 저장할 뿐 다시 측정하지 않습니다.

    `cost-router models select`만 실행하면 메뉴에서 역할별 모델을 고를 수 있습니다. 다음처럼 옵션으로 직접 지정해도 됩니다. 두 번째 명령은 [역할마다 어느 배포를 쓰는지](fleet.md) 미리 보여 줍니다.

    ```bash
    cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
      --premium gpt-5.4 --ensemble gpt-5.4-nano,gpt-5.4-mini,gpt-5.4
    cost-router foundry arena --fleet .foundry-fleet.local.yaml
    ```

    `select`는 고른 결과를 `.foundry-fleet.local.yaml`에 저장합니다. 이 파일을 쓰려면 `--fleet`이나 `FOUNDRY_FLEET_PATH`로 경로를 지정해야 합니다. 미리 보기는 종료 코드 `2`로 끝나는 것이 정상입니다. `foundry live`와 `foundry arena`에 `--live`를 붙이면 예산 한도나 승인 단계 없이 Azure를 바로 호출하므로 요금이 발생할 수 있습니다. Azure에서 직접 실험하려면 이 명령 대신 [실행 계획을 검토하고 승인하는 방식](run-plan.md)을 씁니다.

## Foundry API로 구현하기 {#foundry-api}

CLI 명령이 하는 일을 직접 코드로 짤 때는 아래 샘플을 참고하면 됩니다. 파일 이름을 누르면 GitHub에서 전체 코드가 열립니다.

| CLI 명령 | 샘플 | 샘플이 하는 일 |
| --- | --- | --- |
| `cost-router route-once` | [`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py) | 과제 점수에 따라 후보를 순서대로 시도하거나(`ordered`) 모두 호출합니다(`compare`). |
| `cost-router compare`, `cost-router foundry arena` | [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py) | 과제 하나를 다섯 방식으로 처리해 비용과 대기 시간을 비교합니다. 두 명령에 나오는 방식이 모두 들어 있습니다. |
| `cost-router foundry live` | [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py) | Model Router에 요청을 하나 보내고 답한 모델과 토큰 수를 출력합니다. |
| `cost-router doctor --check-identity` | [`check_access.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/check_access.py) | 프롬프트를 보내지 않고 로그인과 접근 권한을 확인합니다. 리소스 ID를 넘기면 배포마다 라우팅 모드도 보여 줍니다. |
| `cost-router benchmark plan`, `cost-router benchmark run` | [`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml), [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) | YAML 파일은 라우터의 세 모드와 직접 호출을 비교하는 실행 계획의 예시이고, 두 명령에 `--config`로 넘깁니다. Python 샘플도 이 네 경로로 요청을 보내지만, 예산 한도가 없고 결과도 저장하지 않습니다. |
| `cost-router ledger measured-replay` | [`record_calls.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py) | 호출을 파일에 저장하고, 그 파일의 해시와 비용을 다시 계산해 검증합니다. |
| `cost-router proxy` | [`local_then_foundry.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/local_then_foundry.yaml) | `--preset`으로 넘기는 설정 파일입니다. 리소스 주소와 키를 환경 변수에 넣어 두면, 로컬 모델이 답하지 못한 요청이 `--live` 없이도 Foundry 배포로 가고 요금이 나옵니다. |

Python 샘플은 `--live`를 붙일 때만 Azure를 호출합니다. 붙이지 않으면 내 컴퓨터에서 도는 연습용 서버가 대신 답하므로 무료입니다. 설치 방법과 나머지 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
