# 09 한 곳에 보냈는데 두 모델이 답했다

[실험 08](08-arena.md)에서 모의로 돌렸던 라우터 대신 Azure AI Foundry의 Model Router에
코딩 과제 다섯 개를 보냈습니다. **세 개는 GPT-5.4가, 두 개는 Grok이 답했습니다.**
이 계정에는 Grok을 따로 배포한 적이 없었습니다.

## 어떤 모델이 어떤 일을 했을까?

요청의 `model`은 **우리가 호출한 배포**이고, 응답의 `response.model`은
**실제로 답한 모델**입니다. [다섯 과제](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/telemetry/curated-arena-live.sample.jsonl)를
한 번씩 보내고 응답이 돌아오기까지 걸린 시간을 쟀습니다.

| 과제 | 요청한 배포 | 응답에 적힌 모델 | 걸린 시간 |
| --- | --- | --- | ---: |
| `t-0001` “Hello, World!”를 `hello-world`로 바꾸는 함수 작성 | `model-router` | `grok-4-1-fast-reasoning` | 11.11초 |
| `t-0003` `parse_duration`이 `1h30m`도 읽도록 수정 | `model-router` | `gpt-5.4-2026-03-05` | 6.72초 |
| `t-0004` `GET /orders`의 커서 기반 페이지 나누기 설계 | `model-router` | `gpt-5.4-2026-03-05` | 12.19초 |
| `t-0005` HTTP 재시도 로직 변경 검토 | `model-router` | `gpt-5.4-2026-03-05` | 7.10초 |
| `t-0006` `merge_intervals` 단위 테스트 작성 | `model-router` | `grok-4-1-fast-reasoning` | 10.84초 |

Grok은 `re`를 쓴 `slugify` 함수와 `unittest` 테스트 코드를 돌려줬습니다.
패치와 설계, 코드 검토는 GPT-5.4가 맡았습니다. 두 번 따로 실행해 보니 과제마다
답한 모델은 같았지만 토큰 수와 응답 시간은 달랐습니다.

[오프라인 실험](index.md#method)으로는 알 수 없던 사실이 하나 드러났습니다.
앱이 **과제당 한 번**만 요청해도 우리가 직접 배포하지 않은 모델이 답할 수 있었습니다.
Foundry가 왜 그 모델을 골랐는지는 응답에 나오지 않습니다. 답을 채점하지도 않았으니
어느 모델이 더 정확했는지도 알 수 없습니다.

<figure markdown="span">
  ![키 없이 model-router를 호출하면 응답의 response.model에 GPT-5.4 또는 Grok이 찍힌다.](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)
  <figcaption>직접 호출용으로 배포해 둔 모델은 GPT-5.4와 mini, nano였습니다. 이번 다섯 요청을 이 세 모델에 나눠 보내 답을 고른 것은 아닙니다.</figcaption>
</figure>

## 출력 토큰은 0인데 코드가 왔다

Grok의 두 응답은 모두 `finish_reason=stop`으로 끝났고 본문에 코드가 있었습니다.
[실측 어댑터](../manual/foundry-live.md)는 추론 토큰을 따로 세고,
`output`에는 `max(completion_tokens - reasoning_tokens, 0)`을 기록합니다.
**이 칸이 0이라고 해서 답이 비었다는 뜻은 아닙니다.** 채점하려면 본문을 봐야 합니다.

당시 비용 계산에서는 **라우터의 입력 토큰 추가 요금**도 빠졌습니다. 토큰 수는
참고할 수 있지만 금액을 비교하거나 절감률을 계산하는 데 쓸 수는 없습니다.

??? note "과제별 토큰 수와 당시 금액에서 빠진 항목"

    위에서 응답 시간을 잰 실행의 기록입니다. 당시 [예시 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/illustrative.yaml)로는
    백엔드의 토큰 비용만 계산했습니다. 아래 금액은 Azure 청구액이 아니며
    합산하지 않고 당시 기록으로만 남깁니다.

    | 과제 | 유형 | 입력 | 출력 | 추론 | 추가 요금이 빠진 금액 |
    | --- | --- | ---: | ---: | ---: | ---: |
    | `t-0001` | `generate` | 54 | 0 | 1,078 | $0.004326 |
    | `t-0003` | `repo_patch` | 72 | 541 | 10 | $0.002276 |
    | `t-0004` | `plan` | 50 | 1,032 | 158 | $0.004810 |
    | `t-0005` | `validate` | 53 | 543 | 76 | $0.002529 |
    | `t-0006` | `test` | 59 | 0 | 1,293 | $0.005187 |

    측정 당시 적용할 수 있는 추가 요율을 남겨 두지 않아 소급 계산하지 않았습니다.
    [요금 정정 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)에
    따라 원본은 보존하되 옛 샘플의 `_note`에 있는 비용 비교도 인용하지 않습니다.
    이후 도입한 `composite-rate-card-v2`는 두 요금을 모두 계산합니다.
    모델을 직접 호출할 때는 라우터 추가 요금이 없습니다.

??? note "호출 환경과 측정 범위"

    이 저장소의 첫 실측입니다. `measured=true`, `provenance=live`,
    `selection=azure-model-router`, `spend_source=provider-usage`로 기록했습니다.
    모델과 토큰 사용량, 경과 시간은 실측했고, `coverage_measured=false`는 **미채점**이라는
    뜻입니다. 한 테넌트에서 과제 다섯 개로 확인한 결과라 방향만 보여 줍니다(`evidence_tier=directional`).

    `model-router` 버전은 `2025-11-18`입니다. 키 인증을 끄고(`disableLocalAuth=true`)
    Microsoft Entra ID로 호출했습니다. `az login`으로 로그인한 계정에는
    Cognitive Services OpenAI User 역할을 부여했고 토큰 범위는
    `https://cognitiveservices.azure.com/.default`였습니다.

    GPT-5.4 응답 ID는 `chatcmpl-`로 시작했고 Grok은 UUID 형식이었습니다.
    모델을 구분한 근거는 ID 형식이 아니라 `response.model`입니다.
    [Foundry 설정 방법](../manual/foundry-setup.md)과 [개발 로그](devlog.md)에서 당시 구성을 볼 수 있습니다.

## 호출 없이 모델별 건수 확인하기 { #_4 }

CLI가 설치된 저장소에서 [저장된 사용량 샘플](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/model-router-usage.sample.json)을
재생합니다. 명령 이름은 `foundry live`지만 `--live` 옵션을 붙이지 않으면 Azure에 요청을 보내지 않습니다.

```bash
cost-router foundry live --recorded samples/responses/model-router-usage.sample.json \
  --workload samples/telemetry/curated-arena-live.sample.jsonl --json
```

`model_counts`에서 `gpt-5.4` 3건과 `grok-4-1-fast-reasoning` 2건을 확인할 수 있습니다.
이 샘플은 모델 이름에서 날짜를 뺐고 **별도로 실행해 저장한 기록**이라 위 표와 토큰 수가
다릅니다. 재생 결과에는 `provenance=recorded`, `measured=false`가 찍힙니다.
금액을 비교에 쓸 수 없는 이유는 `router_cost_disclosure`에 나옵니다.

같은 과제를 [네 가지 방식으로 호출한 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json)도
남겼습니다. [실험 10](10-measured-ledger.md)에서는 이 기록을 오프라인에서 한 건씩 검증합니다.
