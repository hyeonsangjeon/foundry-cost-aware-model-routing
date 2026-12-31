# 내 프롬프트 미리 확인하기

직접 쓴 과제를 모델에 보내기 전에 어떤 프롬프트가 어느 모델로 가는지, 비용이 얼마쯤 드는지 미리 볼 수 있습니다. [CLI](install.md)와 텍스트 편집기만 있으면 되고 Azure 계정은 필요 없습니다. 미리 보기는 모델을 호출하지 않습니다.

## 과제 하나로 시작하기

저장소 최상위 폴더에 아래 한 줄을 `sum.jsonl`로 저장합니다. JSONL은 한 줄에 JSON 객체를 하나씩 적는 형식입니다. 비밀값이나 민감한 정보는 넣지 말고 예제 데이터를 쓰세요.

```json
{"task_id":"sum","class":"generate","system_prompt":"숫자로만 답하세요.","user_prompt":"2 + 2 = ?","validation":{"type":"equals","value":"4"}}
```

다음 명령은 이 과제를 두 모델에 한 번씩 보낸다고 가정하고 비용을 추정합니다.

```bash
cost-router measure catalog --workload sum.jsonl \
  --candidates gpt-5.4-mini,gpt-5.4 --n 1 \
  --pricing samples/pricing/foundry-5series.yaml
```

출력에 `tasks=1  graded=1  ungraded=0`과 `pass if: output equals '4'`가 나오면 과제와 규칙을 제대로 읽은 것입니다. `graded=1`은 채점 규칙이 있는 과제가 하나라는 뜻이고, 답변이 통과했다는 표시는 아닙니다. 표에는 `gpt-5.4-mini`와 `gpt-5.4`를 한 번씩 호출할 때의 예상 비용이 나옵니다. 비용만 추정하는 단계라 둘 중 어느 모델도 선택하지 않습니다.

`measure catalog`가 예전 설정 방식을 쓴다는 안내도 함께 나옵니다. 이 명령은 프롬프트 전문과 규칙을 확인할 때만 씁니다. 실행 계획을 만들고 승인하는 일은 아래에서 다른 명령으로 합니다.

## 과제 추가하기

과제는 한 줄에 하나씩 추가합니다. `task_id`는 줄마다 달라야 하고, `user_prompt`를 바꾸면 `validation`도 거기에 맞게 고쳐야 합니다. 예상 토큰 수를 직접 정하려면 `tokens` 안에 `input`, `cached`, `output`, `reasoning`을 적습니다. 적지 않으면 기본 추정치를 씁니다.

| 검사 | 지정할 항목 |
| --- | --- |
| `equals`, `contains`, `not_contains` | 비교할 문자열을 `value`에 적습니다. `case_sensitive: true`일 때만 대소문자를 구분합니다. `equals`는 기본적으로 앞뒤 공백을 빼고 비교합니다. |
| `regex` | 정규식을 `pattern`에 적습니다. JSON에서는 `def\\s+solve`처럼 역슬래시를 두 번 씁니다. |
| `nonempty`, `json_valid` | 더 적을 항목이 없습니다. |
| `all`, `any` | `rules`에 규칙을 하나 이상 넣습니다. `all`은 모두 통과해야 하고, `any`는 하나만 통과해도 됩니다. |

예를 들어 아래 `validation`은 답에 함수 정의가 있고 `TODO`는 없는지 검사합니다.

```json
{"type":"all","rules":[{"type":"regex","pattern":"def\\s+solve"},{"type":"not_contains","value":"TODO"}]}
```

파일을 고친 뒤 미리 보기 명령을 다시 실행합니다. 없는 규칙을 썼거나 정규식이 잘못됐으면 파일을 읽을 때 오류가 납니다. 프롬프트나 규칙을 바꾸면 `workload_fingerprint`도 달라지고, 고치기 전과는 다른 과제 묶음으로 구분됩니다.

미리 보기에 규칙이 나온다고 해서 답변이 자동으로 채점되지는 않습니다. 모델이 쓴 코드를 평가하려면 [채점기가 있는 예제](workload-inventory.md)를 고르고, 직접 쓴 과제로 실행하려면 아래 순서대로 실행 계획을 준비합니다.

## Azure 실행 계획 준비하기

`cost-router config init`을 한 번 실행하면 `.foundry.local.yaml`이 만들어집니다. 예시 파일인 `foundry.example.yaml`은 그대로 두고 이 로컬 파일을 수정합니다. 자격 증명은 YAML에 넣지 마세요. 파일 경로는 계획 파일이 있는 폴더를 기준으로 적습니다.

| 설정 위치 | 지정할 내용 |
| --- | --- |
| `foundry`와 `arms` | 엔드포인트, 그리고 비교 전략(arm)마다 호출할 배포 이름. 특정 모델을 직접 호출할 수도 있고 라우터 배포를 적을 수도 있습니다. 라우터 배포로 보내면 프롬프트마다 다른 모델이 답할 수 있습니다. |
| `benchmark.workload` | 이 예제에서는 `sum.jsonl`, 실제 실험에서는 검토를 마친 프롬프트 파일 |
| `benchmark.rate_card` | 배포 모델별 요율표. 라우터를 쓰면 라우터가 입력 토큰에 붙이는 추가 요금도 넣어야 합니다. 예시는 `samples/pricing/rate-card-v2.example.yaml`에 있습니다. |
| `benchmark.repetitions`와 `benchmark.budget_usd` | 과제마다 비교 전략별로 반복할 횟수, 0보다 큰 지출 한도 |
| `benchmark.retry.max_retries` | HTTP `429`나 `5xx` 오류가 났을 때 다시 시도할 횟수. 시간 초과나 오답은 다시 시도하지 않습니다. 템플릿에는 `0`으로 적혀 있습니다. |

실행 계획은 `.foundry.local.yaml`에 적은 `arms`와 요율표를 씁니다. 미리 보기에서 지정한 두 후보나 [배포 모델 설정](fleet.md), [오프라인 실험 설정](experiments.md)은 자동으로 가져오지 않습니다.

```bash
cost-router benchmark plan --config .foundry.local.yaml
```

이 명령도 Azure에 접속하지 않습니다. 출력된 과제 파일과 배포 모델, 예산, 계획한 실행 건수가 의도한 대로인지 보고, 승인할 때 쓸 `plan_hash`를 적어 둡니다. 템플릿을 고치지 않았다면 `run_mode: smoke`이고 배포는 `model-router` 하나뿐이라 위의 두 모델을 직접 비교하지 않습니다. 의도와 다르면 파일을 고치고 다시 실행합니다.

## 검토하고 승인하기 {#browser-run-screen}

유료 비교 실험을 하려면 [Azure 설정](foundry-setup.md)과 [실행 계획](run-plan.md)이 먼저 준비돼 있어야 합니다. 예시 값을 모두 바꾼 뒤에만 `template: false`로 설정합니다. 승인하기 전에는 실행하려는 계획이 앞에서 검토한 계획과 같은지 확인합니다.

- 브라우저에서 승인하려면 `cost-router dashboard --live --config .foundry.local.yaml`로 [로컬 승인 화면](dashboard.md#approved-run)을 엽니다. 서버를 띄우는 것만으로는 실험이 실행되지 않습니다.
- 터미널에서 승인하려면 `run_mode: benchmark`로 계획을 준비한 다음 검토한 `sha256:…` 값을 `APPROVED_PLAN_HASH`에 넣고 아래 명령을 실행합니다. 이 명령은 **프롬프트를 실제로 전송하며 요금이 발생할 수 있습니다**.

```bash
cost-router benchmark run --config .foundry.local.yaml \
  --live --approve-plan "$APPROVED_PLAN_HASH"
```

??? info "코드 채점에 필요한 조건"
    CLI와 브라우저 모두 `run_mode: benchmark`이고 `benchmark.grader.kind`가 `exec-signals`일 때 코드를 채점합니다. 채점에는 과제 파일과 같은 폴더에 있는 `harness/grade.py`를 씁니다. `benchmarks/original-coding/`이 이런 구조입니다. 위에서 만든 한 줄짜리 예제에는 채점기가 없고, `smoke` 모드로 실행할 때도 채점하지 않습니다.

    벤치마크로 실행하려면 요율표를 고정하고 `benchmark.smoke_authorization_ceiling_usd: null`로 설정해야 합니다. 평가 방법과 사전등록한 계획도 필요합니다. 자세한 내용은 [측정 절차와 비교 기준](measurement-protocol.md)에 있습니다. 프롬프트, 배포 모델, 요율, 예산 중 하나라도 바꾸면 계획의 해시가 바뀌므로 다시 검토해야 합니다.

??? info "미리 보기의 다른 입력 방법"
    `--candidates` 대신 `--fleet samples/fleet/foundry-5series.fleet.yaml`을 쓰면 이 파일의 `ensemble`에 적힌 모델로 비용을 추정합니다. 반복 횟수는 `--n`으로 정합니다. `--budget-usd`를 붙이면 추정한 비용이 한도 안에 드는지도 나옵니다.

    `measure catalog`에서는 옵션으로 지정한 경로가 환경 변수 `FOUNDRY_FLEET_PATH`와 `FOUNDRY_PRICING_PATH`보다 우선합니다. 두 변수는 `COST_ROUTER_FLEET`과 `COST_ROUTER_PRICING`이라는 이름으로 써도 됩니다. 예전 형식의 요율표가 필요하면 `samples/pricing/your-tenant.example.yaml`을 복사해서 씁니다. 승인한 계획은 예전 명령인 `measure run --live`로 실행할 수 없습니다.

??? example "실행 기록 검증과 공유용 요약 만들기"
    `RUN_DIR`에는 실행 기록이 저장된 폴더를 넣습니다. 브라우저에서 실행했다면 `results/cockpit/<run-id>/`, CLI로 벤치마크를 실행했다면 `<artifacts.local_root>/run/<run-id>/`입니다.

    ```bash
    cost-router measure replay --run "$RUN_DIR"
    cost-router measure publish --run "$RUN_DIR"
    ```

    첫 번째 명령은 저장된 기록이 맞는지 검증하고, 문제가 없으면 `status: PASS`로 끝납니다. 답변이 정답인지는 여기서 알 수 없습니다. 일부만 실행된 기록도 통과할 수 있으니 끝까지 실행됐는지도 봐야 합니다. `publish`는 테넌트 요율을 가린 요약을 `results/published/` 아래에 JSON으로 저장합니다. 공유하기 전에 내용을 직접 검토하세요. 두 명령 모두 Azure를 호출하지 않습니다.

## Foundry API로 구현하기 {#foundry-api}

실행 계획 없이 프롬프트 하나만 보내 보려면 `first_call.py`를 실행할 때 `--prompt` 뒤에 프롬프트를 적습니다. 샘플은 이 문장만 `user` 메시지로 보내고, 위에서 만든 과제 파일은 읽지 않습니다. 그래서 시스템 프롬프트가 붙지 않고, 답을 `validation` 규칙으로 검사하지도 않습니다.

```python title="samples/foundry/first_call.py"
--8<-- "samples/foundry/first_call.py:call"
```

```bash
python samples/foundry/first_call.py --prompt "2 + 2 = ?"          # 연습용 서버로 무료 실행
python samples/foundry/first_call.py --prompt "2 + 2 = ?" --live   # 내 Azure 배포 호출 (요금 발생)
```

`--live`를 붙이지 않으면 내 컴퓨터에서 도는 연습용 서버가 대신 답합니다. 이 서버는 저장소에 있는 코딩 과제에만 코드를 돌려주고, 직접 쓴 프롬프트에는 늘 아래 문장으로 답합니다. 실제 모델의 답을 받으려면 `--live`를 붙입니다.

```text
This is an offline reply. Call Azure to ask a real model.
```

`--live`를 붙이면 프롬프트가 승인 단계 없이 바로 Azure로 전송되니, 과제 파일을 쓸 때와 마찬가지로 비밀값이나 민감한 정보는 넣지 마세요. 전체 코드는 [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)에 있고, 설치 방법과 `.env` 설정은 [Foundry API 샘플 코드](foundry-samples.md)에서 설명합니다.
