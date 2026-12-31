# 저장된 Model Router 응답 읽기

2026년 7월 20일에 프롬프트 5개를 모두 `model-router` 배포로 보내고, 응답에 적힌 모델과 토큰 사용량을 저장해
뒀습니다. `foundry live`는 이 기록을 읽어 어떤 모델이 답했는지 보여 주는 명령입니다. 이름에 `live`가 들어 있지만
`--live` 옵션을 붙이지 않으면 Azure에 요청을 보내지 않습니다.

## 과제 5개의 응답을 오프라인에서 재생하기

저장소 최상위 폴더에서 다음 명령을 실행합니다.

```bash
cost-router foundry live --json
```

환경 변수로 설정하는 이전 방식 대신 실행 계획을 쓰라는 안내가 표준 오류로 함께 나옵니다. 아래는 표준 출력으로 나온
JSON에서 출처와 채점 여부, 모델별 건수만 추린 것입니다.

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

`provider-usage`는 Azure가 응답에 적어 보낸 토큰 수를 썼다는 뜻입니다. `recorded`와 `measured: false`는 이 명령이
Azure를 호출하지 않고 `samples/responses/model-router-usage.sample.json`에 저장된 기록을 읽었다는 표시입니다.
답은 채점하지 않아서 `coverage`가 `null`로 나옵니다.

## 과제별로 답한 모델 찾기

저장된 파일에서 요청한 배포의 이름은 `resource.router_deployment`에 있습니다. 답한 모델과 토큰 수는 `outcomes`에
과제 ID별로 들어 있습니다.

| 과제 | 요청한 일 | `model-router` 응답에 적힌 모델 |
| --- | --- | --- |
| `t-0001` | `slugify` 작성 | `grok-4-1-fast-reasoning` |
| `t-0003` | `parse_duration` 수정 | `gpt-5.4` |
| `t-0004` | `GET /orders`의 커서 기반 페이지 나누기 설계 | `gpt-5.4` |
| `t-0005` | 재시도 로직 검토 | `gpt-5.4` |
| `t-0006` | `merge_intervals` 테스트 작성 | `grok-4-1-fast-reasoning` |

이 기록에서 `t-0003`은 입력 토큰 72개(캐시 0개), 출력 토큰 140개, 추론 토큰 8개를 썼습니다. `input`에는 캐시된
토큰도 들어 있고, `output`에는 추론 토큰이 빠져 있습니다. `samples/telemetry/curated-arena-live.sample.jsonl`에
적힌 토큰 수는 예상값이라 이 사용량 대신 쓰면 안 됩니다.

[네 전략을 비교한 원장](ledger.md)에는 같은 날 같은 과제를 따로 실행한 결과가 들어 있습니다. 그 실행에서는
`t-0003`의 라우터 호출이 출력 토큰 109개, 추론 토큰 9개를 썼습니다. 같은 과제인데도 두 실행의 토큰 수가
다르므로, 기록을 대조하려면 과제 ID와 함께 저장 시각도 맞춰야 합니다.

## 명령별로 알 수 있는 내용

| `--live` 없이 실행할 명령 | 보여 주는 내용 |
| --- | --- |
| `cost-router foundry router` | 저장해 둔 모델 선택만 재생합니다. 비용과 통과율은 오프라인으로 계산한 예상값입니다. |
| `cost-router foundry live` | 저장된 응답에서 답한 모델과 사용량을 읽습니다. 다른 파일을 읽으려면 `--recorded <file>`로 지정합니다. |
| `cost-router foundry arena` | [네 가지 역할](fleet.md)에 어떤 모델이 배정됐는지 보여 주고 종료 코드 2로 끝납니다. 저장된 비교 보고서를 재생하지는 않습니다. |

이 명령들의 `--pricing` 옵션은 v1 요율표를 읽습니다. v1 요율표에는 라우터를 거칠 때 입력 토큰에 붙는 추가 요금이
없어서, 저장된 응답으로 계산한 라우터 비용은 일부가 빠진 값입니다. 이 값을 전체 비용으로 발표하거나 절감률
계산에 **쓰면 안 됩니다**. 비용을 비교할 실험에는 추가 요금까지 계산하는
[v2 요율표](measurement-protocol.md#61-v1-vs-v2)를 씁니다.

??? note "같은 날 네 전략으로 호출한 기록"
    `samples/responses/foundry-arena-measured.json`은 2026년 7월 20일 16:33(UTC)에 저장한 기록입니다.
    위에서 재생한 라우터 단독 기록은 같은 날 23:22(UTC)에 저장했습니다. 네 전략의 출력 한도는 모두
    3,000토큰이었습니다. 라우터가 고른 모델별 건수는 두 기록이 같지만 토큰 수는 다릅니다.
    아래 비용은 과제 5개를 합한 값이고 응답 시간은 평균입니다.

    | 과제마다 요청한 대상 | 공개 요율로 계산한 비용 | 평균 응답 시간 |
    | --- | ---: | ---: |
    | `gpt-5.4-nano` | $0.001191 | 9,078.7 ms |
    | `gpt-5.4` | $0.015368 | 4,112.1 ms |
    | nano, mini, `gpt-5.4` 동시 호출 | $0.022046 | 8,325.4 ms |
    | `model-router` | 추가 요금이 빠져 싣지 않음 | 12,182.4 ms |

    네 전략 모두 답을 채점하지 않았습니다. 세 모델을 동시에 호출한 전략에서는 세 건의 비용을 모두 더하고,
    목록의 마지막 모델인 `gpt-5.4`의 답을 남겼습니다.

??? note "어댑터가 사용량과 채점 여부를 표시하는 방법"
    `foundry live`의 어댑터는 실제 호출과 재생에 서로 다른 클라이언트를 씁니다. 실제 호출은
    `AzureModelRouterClient`가 맡아 Chat Completions 요청의 `model`에 배포 이름을 넣어 보냅니다. 응답은 모델 이름
    끝의 `-YYYY-MM-DD`를 떼고 저장하며, 이렇게 저장한 결과는 `RecordedRouterClient`가 읽습니다.

    Python의 `measured_router_summary`는 응답이 하나 이상 있고 모두 실제 호출로 받은 것일 때만
    `measured: true`로 표시합니다. 응답에 적힌 모델 이름이 요율표나 검사 결과의 이름과 다르면 `model_aliases`로
    이어 줍니다. `grader`를 넘기면 답을 채점합니다. 채점기 없이 실행했는데 답한 모델의 오프라인 검사 결과가
    있으면 `offline-projection`, 없으면 `ungraded`로 표시합니다. `--synth`는 검사 결과를 어디에서 가져올지
    정하는 옵션이라, `--live`와 함께 쓰면 비용은 그대로 발생합니다.

    `--store results/local/metrics.jsonl`을 붙이면 [지표 이력](metrics.md)에 요약이 추가됩니다. 이력에는
    채점하지 않은 결과도 `cov=0.0%`로 표시될 수 있으므로 원본 기록을 따로 보관해야 합니다.

## 실제 호출에 키 없이 인증하기 {#1-bis-microsoft-entra-idkeyless}

위에서 설명한 재생에는 로그인이 필요 없습니다. 이 어댑터로 실제 호출을 하는 프로그램을 계속 쓴다면
[Foundry 준비 절차](foundry-setup.md)에 따라 `AZURE_AI_FOUNDRY_AUTH=entra`를 설정하고, API 키 대신
Microsoft Entra ID로 인증합니다. `cost-router foundry status`는 로컬 설정만 읽으므로 접근 권한이 있는지는
알려 주지 않습니다.

??? note "환경 변수와 공유하기 전에 지울 정보"
    어댑터는 `.env`나 `--env-file <path>`로 지정한 파일을 읽습니다. 셸에 이미 설정해 둔 환경 변수가 있으면
    그 값이 우선합니다. 변수 이름은 `AZURE_AI_FOUNDRY_ENDPOINT`, `AZURE_AI_FOUNDRY_MODEL_ROUTER`,
    `AZURE_AI_FOUNDRY_API_VERSION`입니다. Azure OpenAI용 이름인 `AZURE_OPENAI_ENDPOINT`,
    `AZURE_MODEL_ROUTER_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`도 각각 같은 설정으로 읽습니다.
    `AZURE_AI_FOUNDRY_TOKEN_SCOPE`의 기본값은 `https://cognitiveservices.azure.com/.default`입니다.

    상태 출력을 공유하기 전에는 비밀값, 호스트 이름, 리소스와 배포 식별자를 지우세요. 값을 가려서 출력해도
    호스트는 보이고, 키나 연결 문자열은 마지막 네 글자가 남습니다.

??? warning "비용을 승인받은 뒤 새 응답 저장하기"
    `foundry live`는 `--approve-plan`을 요구하지 않습니다. 실행 계획을 승인하지 않아도 `--live`를 붙이면 유료
    호출이 나가므로, 어떤 프롬프트를 어느 배포로 보내고 비용을 얼마나 쓸지 운영자에게 먼저 승인받으세요. 첫 번째
    명령은 Azure에 프롬프트 5개를 보내므로 비용이 발생합니다. 두 번째 명령은 첫 번째 명령이 저장한 파일을
    오프라인에서 읽습니다. 저장소의 공개 예시를 덮어쓰지 않도록 `--capture`에는 다른 경로를 지정하세요.

    ```bash
    cost-router foundry live --live \
      --workload samples/telemetry/curated-arena-live.sample.jsonl \
      --capture results/local/router-usage.json
    cost-router foundry live --recorded results/local/router-usage.json
    ```

    `--live` 없이 `--capture`를 쓰면 아무것도 저장하지 않고 종료 코드 2로 끝납니다. 저장된 파일에는
    `captured_from: live`가 적히지만 각 항목의 출처는 `recorded`입니다. 계정과 리소스 그룹을 식별할 수 있는
    정보가 들어가므로 비공개로 보관하세요.

## Foundry API로 구현하기 {#foundry-api}

아래 코드는 응답의 `usage`에서 `input`, `cached`, `output`, `reasoning`을 계산합니다. GPT 모델은
`completion_tokens`에 추론 토큰까지 넣어 알려 주므로, 여기서 추론 토큰을 뺀 값이 `output`입니다. 위의
`t-0003`은 `completion_tokens` 148개에서 추론 토큰 8개를 빼서 140개가 나왔습니다. 요율표에는 출력과 추론의
요율이 따로 있어서, 빼지 않으면 추론 토큰의 비용을 두 번 더하게 됩니다. [Grok은 추론 토큰을 따로
알려 주므로](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/partner-models/grok/capabilities/reasoning)
빼지 않습니다.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:tokens"
```

```bash
python samples/foundry/first_call.py --task clamp-reading          # 연습용 서버로 무료 실행
python samples/foundry/first_call.py --task clamp-reading --live   # 내 Azure 배포 호출 (요금 발생)
```

```text
requested: model-router
answered:  gpt-5.4-2026-03-05
tokens:    {'input': 172, 'cached': 0, 'output': 93, 'reasoning': 640}
```

`tokens`의 네 숫자가 위의 코드로 계산한 값입니다. 내 컴퓨터에서 도는 연습용 서버가 지어낸 토큰 수라서 실제
사용량과는 관계가 없습니다.

이 페이지에서 재생한 파일에는 Grok이 답한 두 건의 `output`이 0으로 적혀 있습니다. 이 파일을 저장한 예전
어댑터가 Grok의 응답에서도 추론 토큰을 뺐기 때문입니다. 자세한 내용은
[실험 09](../lab-notebook/09-live-routing-proof.md#0)에 있습니다.

전체 코드는 [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py)와
[`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)에
있고, 설치 방법은 [Foundry API 샘플 코드](foundry-samples.md)에서 설명합니다.

새로 측정하려면 `foundry live --live`나 이 샘플 대신
[실행 계획을 만들고 예산을 검토하는 절차](run-plan.md)를 따릅니다.
