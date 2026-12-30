# 내 프롬프트 미리 확인하기

과제 하나를 작성하고 **모델에 요청을 보내기 전에** 프롬프트와 후보 모델, 예상 비용을 확인해 보세요. [CLI](install.md)와 텍스트 편집기만 있으면 됩니다. 미리 보기에는 Azure 계정이 필요 없습니다.

## 과제 하나로 시작하기

저장소 최상위 폴더에 아래 한 줄을 `sum.jsonl`로 저장하세요. JSONL 파일은 한 줄에 완전한 JSON 객체 하나를 넣습니다. 민감한 정보 대신 예제 데이터를 쓰세요.

```json
{"task_id":"sum","class":"generate","system_prompt":"숫자로만 답하세요.","user_prompt":"2 + 2 = ?","validation":{"type":"equals","value":"4"}}
```

두 모델에 같은 과제를 한 번씩 보낸다고 가정하고 비용을 추정합니다.

```bash
cost-router measure catalog --workload sum.jsonl \
  --candidates gpt-5.4-mini,gpt-5.4 --n 1 \
  --pricing samples/pricing/foundry-5series.yaml
```

`tasks=1  graded=1  ungraded=0`과 `pass if: output equals '4'`를 확인하세요. 여기서 `graded=1`은 답변이 통과했다는 뜻이 아니라 **규칙을 지정한 과제가 하나**라는 뜻입니다. 표에는 `gpt-5.4-mini`와 `gpt-5.4`를 한 번씩 호출할 때의 예상 비용이 나옵니다. 아직 모델을 호출하거나 선택하지 않았습니다.

`measure catalog`가 이전 설정 방식을 쓴다는 안내가 나옵니다. 프롬프트 전문과 규칙을 확인하는 명령일 뿐 실행 계획을 만들거나 승인하지는 않습니다.

## 과제 추가하기

각 줄의 `task_id`가 겹치지 않도록 정하세요. `user_prompt`를 바꿀 때는 그에 맞게 `validation`도 수정하세요. 예상 토큰 수는 `tokens` 안에 `input`, `cached`, `output`, `reasoning`으로 지정할 수 있습니다. 생략하면 기본 추정치를 씁니다.

| 검사 | 지정할 항목 |
| --- | --- |
| `equals`, `contains`, `not_contains` | 비교할 문자열 `value`. `case_sensitive: true`일 때만 대소문자를 구분합니다. `equals`는 기본적으로 앞뒤 공백을 제거합니다. |
| `regex` | 정규식 `pattern`. JSON에서는 `def\\s+solve`처럼 씁니다. |
| `nonempty`, `json_valid` | 추가 항목이 없습니다. |
| `all`, `any` | `rules`에 규칙을 하나 이상 넣습니다. 각각 모두 통과하거나 하나 이상 통과해야 합니다. |

예를 들어 아래 `validation`은 함수 정의가 있고 `TODO`가 없는지 검사합니다.

```json
{"type":"all","rules":[{"type":"regex","pattern":"def\\s+solve"},{"type":"not_contains","value":"TODO"}]}
```

미리 보기 명령을 다시 실행하세요. 알 수 없는 규칙이나 잘못된 정규식은 파일을 읽을 때 오류가 납니다. 프롬프트나 규칙을 바꾸면 `workload_fingerprint`도 달라져 다른 과제 묶음으로 구분됩니다.

**다음 단계:** 코드를 평가하려면 [채점기가 있는 예제](workload-inventory.md)를 고르거나 아래에서 실행 계획을 준비하세요. 미리 보기에 규칙이 나타난다고 해서 답변이 자동으로 채점되지는 않습니다.

## Azure 실행 계획 준비하기

`cost-router config init`을 한 번 실행해 `.foundry.local.yaml`을 만드세요. `foundry.example.yaml`이 아니라 이 로컬 파일을 수정합니다. 자격 증명은 YAML에 넣지 마세요. 파일 경로는 계획 파일이 있는 폴더를 기준으로 지정합니다.

| 설정 위치 | 지정할 내용 |
| --- | --- |
| `foundry`와 `arms` | 엔드포인트와 호출할 배포 이름. 특정 모델을 직접 호출할 수도 있고, 라우터 배포에 요청해 프롬프트마다 다른 모델이 답하도록 할 수도 있습니다. |
| `benchmark.workload` | 이 예제에서는 `sum.jsonl`, 실제 실험에서는 검토를 마친 프롬프트 파일 |
| `benchmark.rate_card` | 배포 모델별 요율표. 라우터를 쓰면 입력 토큰 추가 요금도 포함하세요. 예시는 `samples/pricing/rate-card-v2.example.yaml`입니다. |
| `benchmark.repetitions`와 `benchmark.budget_usd` | 과제와 비교 방식별 반복 횟수, 0보다 큰 지출 한도 |
| `benchmark.retry.max_retries` | HTTP `429` 또는 `5xx` 오류일 때의 재시도 횟수. 시간 초과나 오답은 재시도하지 않습니다. 템플릿에서는 `0`입니다. |

실행 계획은 자체 `arms`와 요율표를 읽습니다. 미리 보기에서 지정한 두 후보나 [배포 모델 설정](fleet.md), [오프라인 실험 설정](experiments.md)을 자동으로 가져오지 않습니다.

```bash
cost-router benchmark plan --config .foundry.local.yaml
```

여기까지는 오프라인입니다. 과제 파일, 배포 모델, 예산, 계획한 실행 건수, `plan_hash`를 확인하세요. 처음 생성한 템플릿은 `run_mode: smoke`이고 `model-router` 배포 하나만 지정돼 있습니다. 위의 두 모델을 직접 비교하는 설정이 **아닙니다**. 의도와 다르면 수정한 뒤 다시 확인하세요.

## 검토하고 승인하기 {#browser-run-screen}

유료 비교 실험을 하려면 먼저 [Azure 설정](foundry-setup.md)과 [실행 계획](run-plan.md)을 준비하세요. 예시 값을 모두 바꾼 뒤에만 `template: false`로 설정하세요. 비용을 지출할 계획과 검토한 계획이 같은지 확인합니다.

- **브라우저:** `cost-router dashboard --live --config .foundry.local.yaml`로 [로컬 승인 화면](dashboard.md#approved-run)을 여세요. 서버를 시작하는 것만으로는 실험이 실행되지 않습니다.
- **터미널:** 벤치마크를 준비했다면 검토한 `sha256:…` 값을 `APPROVED_PLAN_HASH`에 지정하세요. 다음 명령은 **프롬프트를 전송하며 요금이 발생할 수 있습니다**.

```bash
cost-router benchmark run --config .foundry.local.yaml \
  --live --approve-plan "$APPROVED_PLAN_HASH"
```

??? info "코드 채점에 필요한 조건"
    CLI와 브라우저 모두 `run_mode: benchmark`이고 `benchmark.grader.kind`가 `exec-signals`일 때 과제 파일이 있는 폴더의 `harness/grade.py`로 코드를 채점합니다. `benchmarks/original-coding/`이 이런 구조입니다. 위의 한 줄 예제에는 채점기가 없고 `smoke` 모드에서도 채점하지 않습니다.

    벤치마크에는 고정 요율표, `benchmark.smoke_authorization_ceiling_usd: null`, 평가 방법, 사전등록한 계획이 필요합니다. 자세한 내용은 [측정 절차](measurement-protocol.md)를 확인하세요. 프롬프트, 배포 모델, 요율, 예산을 바꾸면 계획의 해시가 바뀌므로 다시 검토해야 합니다.

??? info "미리 보기의 다른 입력 방법"
    `--candidates` 대신 `--fleet samples/fleet/foundry-5series.fleet.yaml`을 쓰면 `ensemble`에 지정된 모델의 비용을 추정합니다. `--n`으로 반복 횟수를 지정하고 `--budget-usd`로 한도와 추정액을 비교할 수 있습니다.

    `measure catalog`에서는 직접 지정한 경로가 `FOUNDRY_FLEET_PATH`와 `FOUNDRY_PRICING_PATH`보다 우선합니다. 각각 `COST_ROUTER_FLEET`과 `COST_ROUTER_PRICING`으로도 지정할 수 있습니다. 이전 형식의 요율표가 필요하면 `samples/pricing/your-tenant.example.yaml`을 복사하세요. 기존 `measure run --live`로는 승인한 계획을 실행할 수 없습니다.

??? example "실행 기록 검증과 공유용 요약 만들기"
    `RUN_DIR`에 실제 저장 폴더를 지정하세요. 브라우저에서 실행했다면 `results/cockpit/<run-id>/`, CLI로 벤치마크를 실행했다면 `<artifacts.local_root>/run/<run-id>/`입니다.

    ```bash
    cost-router measure replay --run "$RUN_DIR"
    cost-router measure publish --run "$RUN_DIR"
    ```

    `status: PASS`가 나오는지와 일부만 실행된 기록인지 확인하세요. 검증 대상은 답변의 정답 여부가 아니라 저장된 기록입니다. `publish`는 테넌트 요율을 가리고 `results/published/` 아래에 JSON을 저장합니다. 공유하기 전에 내용을 검토하세요. 두 명령 모두 Azure를 호출하지 않습니다.
