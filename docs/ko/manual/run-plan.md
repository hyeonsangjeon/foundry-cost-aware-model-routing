# 비용 승인 전에 실행 계획 검토하기

몇 개의 프롬프트를 어느 배포에 보내고, 얼마까지 지출할지 먼저 확인하세요.
`benchmark plan`은 **Azure에 접속하지 않고** 이 내용을 보여 줍니다.
계획을 출력했다고 실행을 승인한 것은 아닙니다.

## 예시 계획 미리보기

저장소 최상위 폴더에서 실행하세요. 자격 증명이나 로컬 설정 파일이 없어도 됩니다.

```bash
cost-router benchmark plan --config foundry.example.yaml
```

미리보기에서 다음 줄을 찾으세요.

```text
  live_ready        : no
  run_mode          : smoke
  arms              :
    - router-smoke  (model_router, provider=openai, deployment=model-router)
```

```text
    planned cells   : 3
    worst-case reservation : $0.10 (whole ceiling reserved before dispatch)
```

예시는 답변의 품질이 아니라 연결을 확인하는 계획입니다. `slugify` 작성, 저장소 정보를
JSON으로 요약, `parse_duration` 수정이라는 세 과제를 `model-router`에 한 번씩 보낼
예정입니다. **과제 3개 × 전략 1개 × 반복 1회 = 결과 3건**입니다. 출력에서 한 건을
`cell`이라고 부릅니다. 어떤 모델이 각 질문에 답할지는 아직 알 수 없습니다.

요청당 출력 한도는 256토큰이며 재시도하지 않습니다. $0.10은 **예상 비용이 아니라
승인할 지출 한도**입니다. 미리보기는 한도만 있어도 되지만 CLI로 실제 요청을
보내려면 `smoke` 모드에도 요율표가 필요합니다.

## 비교할 모델 정하기

[Foundry 접근을 준비한](foundry-setup.md) 뒤 `cost-router config init`을 한 번
실행하세요. 저장소의 예시가 아니라 `.foundry.local.yaml`을 편집합니다.
`--force`를 지정하지 않으면 기존 파일을 덮어쓰지 않습니다.

`arms`의 항목 하나가 같은 과제에 적용할 비교 전략 하나입니다.
[기존 역할 선택 도구](fleet.md)에서 고른 모델은 이 목록으로 복사되지 않습니다.
다음은 [실험 12](../lab-notebook/12-router-modes-measured.md)와 같은 비교에 쓸 수
있는 두 항목입니다. 배포 이름과 예시 버전은 직접 확인한 값으로 바꾸세요.

```yaml
arms:
  - id: router-cost
    kind: model_router
    provider: openai
    requested_model: model-router-cost
    deployment: model-router-cost
    expected:
      format: OpenAI
      name: model-router
      version: "2025-11-18"
      routing_mode: Cost
  - id: direct-premium
    kind: direct
    provider: openai
    requested_model: gpt-5.6-sol
    deployment: gpt-5.6-sol
    expected: {format: OpenAI, name: gpt-5.6-sol, version: "2026-07-09"}
```

| 확인할 내용 | 어디서 보나요? |
| --- | --- |
| 어떤 전략인가? | `id`와 `requested_model`을 각각 전략마다 다르게 지정하세요. `requested_model`은 호출 기록의 `candidate_model`이 됩니다. |
| Azure에 무엇을 요청하는가? | `deployment`가 실제 요청 대상입니다. `expected`는 배포 설정이 맞는지 대조하는 값이지 설정을 바꾸는 명령이 아닙니다. |
| 실제로 어떤 모델이 답했는가? | v2 기록의 `pricing.resolved_model`을 확인하세요. Cost 배포에서는 `grok-4-1-fast-reasoning`일 수 있습니다. 공급자가 모델을 밝히지 않으면 요청 이름이 대신 들어갈 수 있으므로 배포 이름만으로 실제 모델을 단정하지 마세요. |

## 로컬 설정 검토하기

답변을 채점하려면 `run_mode: benchmark`로 바꾸고 `benchmark` 아래의 값을
운영자와 함께 검토하세요.

| 필드 | 결정할 내용 |
| --- | --- |
| `workload`, `grader` | ID뿐 아니라 실제 프롬프트를 검토합니다. 코드 실행으로 채점하려면 `kind: exec-signals`를 지정하고 `benchmarks/original-coding/tasks.jsonl`처럼 같은 폴더에 `harness/grade.py`가 있는 파일을 씁니다. 그렇지 않으면 채점되지 않을 수 있습니다. |
| `repetitions`, `max_output_tokens`, `retry.max_retries` | 과제 수 × 전략 수 × 반복 횟수로 결과 건수를 계산합니다. 한 건당 1회에서 `1 + max_retries`회까지 호출할 수 있으므로 재시도 비용도 잡으세요. |
| `rate_card`, `budget_usd` | 실행일과 모델에 맞는 [v2 요율표](measurement-protocol.md#61-v1-vs-v2)를 확인하고 고정합니다. 예산은 양수로, `smoke_authorization_ceiling_usd`는 `null`로 설정합니다. |
| `estimand` | 비교 단위, 반복과 실패의 처리 방식, 분모, 통과당 비용과 짝지은 결과를 비교할 통계량을 정합니다. 분석 방법을 기록할 뿐 자동으로 검증하지 않습니다. |
| `preregistration` | 결과를 보기 전에 [판단 기준](measurement-protocol.md)을 Git에 커밋합니다. 문서의 `path`, Git `blob`, `commit`을 적습니다. |

YAML에 자격 증명을 넣지 말고 Microsoft Entra ID를 사용하세요. 실제 호출을 맡은
클라이언트는 환경 변수를 따로 읽습니다. 셸과 `.env`의 리소스, 인증 방식, API 버전이
계획과 같은지 확인하세요. 예시 값을 모두 바꾼 뒤 `template: false`로 설정하고
다시 미리 봅니다.

```bash
cost-router doctor --config .foundry.local.yaml
cost-router benchmark plan --config .foundry.local.yaml
```

`live_ready: yes`는 로그인 확인 결과가 아닙니다. `plan_hash`를 승인하기 전 예산,
저장 위치, 정보 보관 설정과 권한을 검토하세요. **CLI는 다음 요청을 시작하기 전에
가격을 계산할 수 있었던 금액의 누계를 확인합니다.** 이미 보낸 요청이나 단가를 모르는
호출의 비용이 더 있을 수 있습니다. 로컬 예산이 Azure 청구액의 상한을 보장하지는 않습니다.

??? note "계획의 해시가 달라지는 경우"
    `benchmark plan --json`은 `execution`, `sources`와 표시 설정을 보여 줍니다.
    `plan_hash`는 형식을 통일한 `execution`만 SHA-256으로 계산한 값입니다.
    모드, 배포 설정, 과제와 요율표 파일의 해시, 예산, 반복 횟수, 출력 한도, 재시도,
    제한 시간, 분석과 채점 방식, 사전등록, 난수 시드, 정보 보관 및 저장 설정이
    포함됩니다. 요율표의 주석만 바꿔도 해시가 달라질 수 있지만 표시 언어는 영향을 주지 않습니다.

    과제, 요율표, 사전등록 파일은 설정 파일 위치를 기준으로 찾습니다.
    여러 방식으로 지정할 수 있는 값은 CLI 옵션, YAML, 셸 환경 변수, 기본값 순으로
    적용합니다. 언어만 `--locale`, `COST_ROUTER_LOCALE`, `display.locale`, `en`
    순서입니다. 계획에는 HTTPS 주소의 `scheme://host[:port]`만 남고 자격 증명이
    포함된 URL은 거부합니다. 호스트, 리소스 ID, 배포 이름, 경로만으로도 환경을
    식별할 수 있으므로 공유 전 지우세요.

    읽기 제한 시간의 기본값은 90초입니다. `overall_timeout_seconds: 120`은 해시에
    들어가지만 **120초 후 실행을 중단하는 기능은 없습니다**. 과제, 반복 회차, 전략
    순서로 실행합니다. `random_seed`를 고정해도 Azure가 같은 답변을 보장하지 않습니다.

??? note "사전등록 문서의 어느 버전을 확인하나요?"
    미리보기에는 계획에 적힌 값만 보입니다. CLI는 유료 벤치마크 직전에 커밋 시각이
    실행보다 앞서는지, `git rev-parse <commit>:<repo-path>`가 지정한 `blob`과 같은지
    확인합니다. **현재 작업 폴더의 파일이 아니라 지정한 Git 객체**를 검사합니다.
    필수 값이나 Git 이력이 없거나 값이 다르면 실행하지 않습니다. 이력이 없다면 먼저
    복원하세요. 이력 누락만으로 문서가 변경됐다고 판단할 수는 없습니다.

## 지출을 명시적으로 승인받지 않았다면 여기서 멈추세요

`--live` 없이 벤치마크 모드의 `benchmark run`이나 `benchmark smoke`를 실행하면
미리보기만 표시하고 종료 코드 **2**로 끝납니다. 오프라인 점검에는 `benchmark plan`을
쓰세요. `measure run`의 비용 추정값으로 유료 실행을 승인할 수는 없습니다.

??? warning "유료 CLI 실행: 운영자가 승인한 경우에만"
    운영자가 검토한 `sha256:…` 값을 그대로 사용하세요. 미리 볼 때 `--budget-usd`나
    `--max-output-tokens`를 지정했다면 같은 값을 다시 지정하세요. 다음 명령은
    Azure에 프롬프트를 보내므로 비용이 발생할 수 있습니다.

    ```bash
    cost-router benchmark run --config .foundry.local.yaml \
      --live --approve-plan 'sha256:<reviewed-hash>'
    ```

    연결 시험은 그 계획을 따로 검토하고 승인한 다음 `benchmark smoke`로 실행하세요.
    해시가 없거나 맞지 않으면 CLI는 클라이언트를 만들기 전에 종료 코드 1로 멈춥니다.
    계획을 변경한 경우 다시 검토하고 새 승인을 받으세요.
    [로컬 브라우저 실행](dashboard.md#approved-run)도 계획 연결과 명시적인 승인이
    필요합니다. 세션 URL은 공유하지 마세요.

실행 후 `results/local/run/<run-id>` 또는 `results/local/smoke/<run-id>` 아래의
`manifest.json`에서 해시가 승인한 값과 일치하는지 확인하세요. 원본 응답은 비공개로
보관하고 [스냅샷을 재생한](ledger.md) 뒤 합계를 사용하세요.
