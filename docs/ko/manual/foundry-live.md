# 저장된 Model Router 응답 읽기

프롬프트 5개를 모두 `model-router`라는 배포에 보냈습니다. **실제로 답한 모델은
무엇일까요?** 기존 `foundry live` 명령은 기본적으로 저장된 응답을 읽습니다.
이름에 `live`가 있어도 `--live` 옵션을 붙이지 않으면 요청을 보내지 않습니다.

## 과제 5개의 응답을 오프라인에서 재생하기

저장소 최상위 폴더에서 다음 명령을 실행하세요.

```bash
cost-router foundry live --json
```

기존 설정 방식의 지원 종료 안내는 표준 오류로 나옵니다. 표준 출력에 나온 JSON에서
출처와 모델별 건수를 보여 주는 필드만 추렸습니다.

```json
{
  "coverage": null,
  "labels": {
    "coverage_basis": "ungraded",
    "coverage_measured": false,
    "measured": false,
    "provenance": "recorded",
    "spend_source": "provider-usage"
  },
  "model_counts": {
    "gpt-5.4": 3,
    "grok-4-1-fast-reasoning": 2
  }
}
```

`provider-usage`는 토큰 수의 출처가 공급자라는 뜻입니다. `recorded`와
`measured: false`는 **이번 실행**에서 한 일을 알려 줍니다.
2026년 7월 20일에 저장한 `samples/responses/model-router-usage.sample.json`을
읽었을 뿐 새로 실측한 것은 아닙니다. `coverage`가 `null`이면 채점하지 않았다는 뜻입니다.

## 과제별로 답한 모델 찾기

요청한 배포 이름은 `resource.router_deployment`에 있습니다. 응답의 모델과 토큰 수는
`outcomes`에서 과제 ID로 찾습니다.

| 과제 | 요청 내용 | `model-router` 응답에 기록된 모델 |
| --- | --- | --- |
| `t-0001` | `slugify` 작성 | `grok-4-1-fast-reasoning` |
| `t-0003` | `parse_duration` 수정 | `gpt-5.4` |
| `t-0004` | `GET /orders`의 커서 기반 페이지 나누기 설계 | `gpt-5.4` |
| `t-0005` | 재시도 로직 검토 | `gpt-5.4` |
| `t-0006` | `merge_intervals` 테스트 작성 | `grok-4-1-fast-reasoning` |

`t-0003`에서 공급자가 보고한 사용량은 **입력 72개**(캐시 0개), **출력 140개**,
**추론 8개**입니다. `input`에는 캐시 토큰이 들어 있고 `output`에는 추론 토큰이
빠져 있습니다. `samples/telemetry/curated-arena-live.sample.jsonl`에 있는 예상 토큰
수와 바꿔 쓰면 안 됩니다.

[네 전략을 비교한 원장](ledger.md)에는 같은 과제를 **다른 시각에 실행한 결과**가
들어 있습니다. 그때 `t-0003`의 라우터 호출은 출력 109개, 추론 9개를 썼습니다.
기록을 대조할 때는 과제 ID뿐 아니라 저장 시각도 맞춰 보세요.

## 기존 명령으로 어디까지 알 수 있을까?

| `--live` 없이 실행할 명령 | 확인할 수 있는 내용 |
| --- | --- |
| `cost-router foundry router` | 모델을 선택한 기록만 재생합니다. 비용과 통과율은 추정값입니다. |
| `cost-router foundry live` | 응답에 담긴 모델과 사용량을 읽습니다. 다른 파일은 `--recorded <file>`로 지정합니다. |
| `cost-router foundry arena` | [네 가지 역할](fleet.md)을 미리 보여 주고 종료 코드 2로 끝납니다. 비교 보고서를 재생하지 않습니다. |

기존 `--pricing` 옵션은 라우터 입력 토큰 추가 요금이 없는 v1 요율표를 씁니다.
**출력에 표시된 라우터 금액을 전체 비용으로 발표하거나 절감률 계산에 쓰면 안 됩니다.**
새 비교에는 [v2 요율표](measurement-protocol.md#61-v1-vs-v2)를 사용하세요.

??? note "같은 날 다른 시각에 네 전략으로 호출한 기록"
    `samples/responses/foundry-arena-measured.json`은 2026년 7월 20일 16:33(UTC)에
    저장했습니다. 위의 라우터 단독 기록은 같은 날 23:22(UTC)에 저장했습니다.
    네 전략의 출력 한도는 3,000토큰이었습니다. 라우터가 선택한 모델별 건수는 같아도
    토큰 수는 다릅니다. 아래 금액은 과제 5개의 합계이며 시간은 평균입니다.

    | 과제당 요청 대상 | 당시 단가로 계산한 비용 | 평균 지연 시간 |
    | --- | ---: | ---: |
    | `gpt-5.4-nano` | $0.001191 | 9,078.7 ms |
    | `gpt-5.4` | $0.015368 | 4,112.1 ms |
    | nano, mini, `gpt-5.4` 동시 호출 | $0.022046 | 8,325.4 ms |
    | `model-router` | 일부 요금 누락 | 12,182.4 ms |

    어느 전략도 답변을 채점하지 않았습니다. 동시에 호출한 경우 세 건의 비용을
    모두 합산하고 목록의 마지막 모델인 `gpt-5.4`의 답변을 남겼습니다.

??? note "어댑터가 사용량과 채점 결과를 처리하는 방법"
    `AzureModelRouterClient`는 Chat Completions의 `model`에 배포 이름을 넣어
    보냅니다. 응답을 저장할 때는 모델 이름 끝의 `-YYYY-MM-DD`를 뗍니다.
    `RecordedRouterClient`는 이렇게 저장된 결과를 읽습니다.

    Python의 `measured_router_summary`는 응답이 하나 이상 있고 전부 실시간 호출에서
    왔을 때만 `measured: true`를 표시합니다. `model_aliases`로 모델 이름을
    요율표나 실행 신호의 키와 연결합니다. `grader`를 넘기면 답변을 채점합니다.
    채점기 없이 일치하는 오프라인 검사 기록이 있으면 `offline-projection`, 없으면
    `ungraded`입니다. `--synth`는 검사 기록을 바꾸는 옵션이지 과금을 막는 옵션이 아닙니다.

    `--store results/local/metrics.jsonl`은 [지표 이력](metrics.md)에 요약을 추가합니다.
    이력에는 채점하지 않은 결과도 `cov=0.0%`로 표시될 수 있으므로 원본 기록을 보관하세요.

## 기존 연동에 키 없이 인증하기 {#1-bis-microsoft-entra-idkeyless}

위의 재생 절차에는 로그인이 필요 없습니다. 실제 호출을 하는 기존 연동을 유지한다면
[Foundry 준비 절차](foundry-setup.md)에 따라 `AZURE_AI_FOUNDRY_AUTH=entra`를 설정하고
API 키 대신 Microsoft Entra ID를 사용하세요. `cost-router foundry status`는 로컬
설정을 읽을 뿐 접근 권한을 확인하지 않습니다.

??? note "환경 변수와 공개 전 확인할 정보"
    어댑터는 `.env` 또는 `--env-file <path>`로 지정한 파일을 읽습니다.
    셸에서 내보낸 값이 우선합니다. `AZURE_AI_FOUNDRY_ENDPOINT`,
    `AZURE_AI_FOUNDRY_MODEL_ROUTER`, `AZURE_AI_FOUNDRY_API_VERSION`을 사용하세요.
    기존 이름은 각각 `AZURE_OPENAI_ENDPOINT`, `AZURE_MODEL_ROUTER_DEPLOYMENT`,
    `AZURE_OPENAI_API_VERSION`입니다. `AZURE_AI_FOUNDRY_TOKEN_SCOPE`의 기본값은
    `https://cognitiveservices.azure.com/.default`입니다.

    상태 출력을 공유하기 전에는 비밀값, 호스트 이름, 리소스와 배포 식별자를 제거하세요.
    가려진 설정에서도 호스트와 키 또는 연결 문자열의 마지막 네 글자가 보일 수 있습니다.

??? warning "비용을 명시적으로 승인받은 경우에만 기존 방식으로 새 응답 저장하기"
    기존 명령은 `--approve-plan`을 요구하지 않습니다. 프롬프트, 배포, 지출에 대해
    운영자에게 먼저 명시적인 승인을 받으세요. 첫 번째 명령은 Azure에 프롬프트 5개를
    보내므로 비용이 발생합니다. 두 번째는 방금 저장한 파일을 오프라인에서 읽습니다.
    공개 예시를 덮어쓰지 않도록 새 경로를 지정하세요.

    ```bash
    cost-router foundry live --live \
      --workload samples/telemetry/curated-arena-live.sample.jsonl \
      --capture results/local/router-usage.json
    cost-router foundry live --recorded results/local/router-usage.json
    ```

    `--live` 없이 `--capture`를 쓰면 아무것도 저장하지 않고 종료 코드 2로 끝납니다.
    새 파일은 `captured_from: live`라고 표시하지만 각 항목의 출처는 `recorded`입니다.
    계정과 리소스 그룹을 식별할 수 있는 정보가 들어가므로 비공개로 보관하세요.

새 실측을 준비할 때는 기존 명령 대신 [실행 계획과 예산을 먼저 검토하세요](run-plan.md).
