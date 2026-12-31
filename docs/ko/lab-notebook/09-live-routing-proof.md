# 09 Model Router에 요청 다섯 개 보내기 {#09-model-router}

[실험 08](08-arena.md)까지는 모두 오프라인 모의 실험이었습니다. 2026년 7월 20일 실험 09에서는 처음으로 Azure AI Foundry의
Model Router에 코딩 과제 다섯 개를 보냈습니다. 세 개에는 GPT-5.4가, 두 개에는 Grok이 답했습니다.
Grok은 실험에 쓴 계정에 배포하지 않은 모델이었습니다.

답한 모델과 토큰 사용량, 응답 시간은 기록했지만 답이 맞는지는 채점하지 않았습니다. 그래서 두 모델 중
어느 쪽이 더 정확했는지는 알 수 없습니다.

## 과제별로 답한 모델

[과제 다섯 개](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/telemetry/curated-arena-live.sample.jsonl)를
한 번씩 보내고 응답이 돌아올 때까지 걸린 시간을 쟀습니다. 요청의 `model`에는 호출할 배포의 이름을 적습니다.
실제로 답한 모델의 이름은 응답의 `response.model`에 나옵니다.

| 과제 | 요청한 배포 | 응답에 적힌 모델 | 응답 시간 |
| --- | --- | --- | ---: |
| `t-0001` “Hello, World!”를 `hello-world`로 바꾸는 함수 작성 | `model-router` | `grok-4-1-fast-reasoning` | 11.11초 |
| `t-0003` `parse_duration`이 `1h30m`도 읽도록 수정 | `model-router` | `gpt-5.4-2026-03-05` | 6.72초 |
| `t-0004` `GET /orders`의 커서 기반 페이지 나누기 설계 | `model-router` | `gpt-5.4-2026-03-05` | 12.19초 |
| `t-0005` HTTP 재시도 로직 변경 검토 | `model-router` | `gpt-5.4-2026-03-05` | 7.10초 |
| `t-0006` `merge_intervals` 단위 테스트 작성 | `model-router` | `grok-4-1-fast-reasoning` | 10.84초 |

Grok은 `re`를 쓴 `slugify` 함수와 `unittest` 테스트 코드를 돌려줬습니다. 코드 수정과 설계, 검토 과제에는
GPT-5.4가 답했습니다. 같은 과제를 따로 한 번 더 보냈을 때도 과제마다 답한 모델은 같았고, 토큰 수와
응답 시간은 달랐습니다.

어떤 모델이 답할지는 Foundry가 정했습니다. 왜 그 모델을 골랐는지는 응답에 나오지 않습니다. 직접 배포하지 않은
모델도 답할 수 있다는 것은 예제 모델만 쓰는 [오프라인 실험](index.md#method)으로는 알 수 없었습니다.

<figure markdown="span">
  ![키 없이 model-router를 호출하면 응답의 response.model에 GPT-5.4나 Grok이 적혀 있습니다.](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)
  <figcaption>직접 호출하려고 배포해 둔 모델은 GPT-5.4와 mini, nano였습니다. 위의 다섯 요청은 모두 model-router로 보냈고, 이 세 배포를 직접 호출하지는 않았습니다.</figcaption>
</figure>

## 출력 토큰 0과 빠진 라우터 요금

Grok의 두 응답은 모두 `finish_reason=stop`으로 끝났고 본문에 코드도 있었는데, 출력 토큰은 0으로 기록됐습니다.
GPT 모델은 추론 토큰을 `completion_tokens`에 넣어 알려 주지만 [Grok은 따로 알려 줍니다](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/partner-models/grok/capabilities/reasoning).
그런데 실험 09부터 13까지 토큰 수를 기록한 [실측 어댑터](../manual/foundry-live.md)는 어떤 모델이든
`completion_tokens`에서 추론 토큰을 뺐습니다. Grok의 답에서는 뺀 값이 0보다 작아져 0으로 기록됐고, 답의 토큰
수는 기록에 남지 않았습니다. 어댑터는 실험 13이 끝난 뒤에 고쳤지만 저장된 기록은 그대로 뒀습니다. 그래서 이
기록에서 답이 비었는지 알아보려면 토큰 수 대신 본문을 봐야 합니다.

토큰 수는 참고할 수 있지만, 비용은 다른 방식과 비교하거나 절감률을 계산하는 데 쓸 수 없습니다. 비용을 계산할 때
쓴 요율표에 라우터의 입력 토큰 추가 요금이 없었기 때문입니다.

??? note "과제별 토큰 수와 추가 요금이 빠진 비용"

    위 표와 같은 실행의 기록입니다. 비용은 [예시 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/illustrative.yaml)의
    기본 요율로 계산한 값이라 Azure 청구액과는 다릅니다. 기록으로만 남기고 합계는 내지 않았습니다.

    | 과제 | 유형 | 입력 | 출력 | 추론 | 추가 요금이 빠진 비용 |
    | --- | --- | ---: | ---: | ---: | ---: |
    | `t-0001` | `generate` | 54 | 0 | 1,078 | $0.004326 |
    | `t-0003` | `repo_patch` | 72 | 541 | 10 | $0.002276 |
    | `t-0004` | `plan` | 50 | 1,032 | 158 | $0.004810 |
    | `t-0005` | `validate` | 53 | 543 | 76 | $0.002529 |
    | `t-0006` | `test` | 59 | 0 | 1,293 | $0.005187 |

    요청을 보낸 날에 적용되던 추가 요율을 저장해 두지 않아서 빠진 요금은 채우지 못했습니다. 원본은 고치지 않고
    7월 29일에 [요금 정정 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)을
    따로 남겼습니다. 같은 과제를 네 가지 방식으로 호출한 기록 파일의 `_note`에도 비용을 비교한 설명이 있는데, 정정 기록에
    따라 이 비교는 인용하지 않습니다. 실험 11부터는 `composite-rate-card-v2` 방식으로 계산해서 모델 요금과 라우터 추가
    요금이 모두 들어갑니다. 모델을 직접 호출할 때는 라우터 추가 요금이 붙지 않습니다.

??? note "호출 환경과 측정 범위"

    기록에는 `measured=true`, `provenance=live`, `selection=azure-model-router`, `spend_source=provider-usage`가
    남아 있습니다. 모델 이름과 토큰 사용량, 응답 시간을 실제 호출에서 얻었다는 표시입니다. `coverage_measured=false`는
    채점하지 않았다는 뜻입니다. 한 테넌트에서 과제 다섯 개만 보낸 결과라 경향만 볼 수 있습니다(`evidence_tier=directional`).

    `model-router`의 버전은 `2025-11-18`이었습니다. 키 인증은 꺼 두고(`disableLocalAuth=true`) Microsoft Entra ID로
    호출했습니다. `az login`으로 로그인한 계정에 Cognitive Services OpenAI User 역할을 부여했고, 토큰 범위로는
    `https://cognitiveservices.azure.com/.default`를 썼습니다.

    응답 ID는 GPT-5.4가 `chatcmpl-`로 시작했고 Grok은 UUID 형식이었습니다. 답한 모델은 ID 형식으로 짐작하지 않고
    `response.model`로 구분했습니다. 계정과 배포를 준비하는 방법은 [Foundry 접근 준비하기](../manual/foundry-setup.md)에,
    이 실험을 준비하면서 남긴 작업 기록은 [개발 일지](devlog.md)에 있습니다.

## 저장한 기록에서 모델별 건수 보기 { #_4 }

모델별 건수는 Azure를 호출하지 않고도 다시 볼 수 있습니다. CLI를 설치하고 저장소 최상위 폴더에서
[사용량 기록 파일](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/model-router-usage.sample.json)을
재생하면 됩니다. 명령 이름은 `foundry live`지만 `--live` 옵션을 붙이지 않으면 요청을 보내지 않습니다.

```bash
cost-router foundry live --recorded samples/responses/model-router-usage.sample.json \
  --workload samples/telemetry/curated-arena-live.sample.jsonl --json
```

출력의 `model_counts`에 `gpt-5.4` 3건과 `grok-4-1-fast-reasoning` 2건이 나옵니다. 이 파일은 위 표와는 따로 실행해서
저장한 기록이라 토큰 수가 다르고, 모델 이름에 날짜가 없습니다. 저장한 응답을 읽은 결과이므로
`provenance=recorded`, `measured=false`로 표시됩니다. 비용을 비교에 쓸 수 없는 이유는 `router_cost_disclosure`에 나옵니다.

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 실험 09처럼 Microsoft Entra ID로 로그인해서 Model Router에 요청을 하나 보냅니다. 로그인과 요청은 아래
두 함수가 맡고, `first_call.py`가 이 함수들을 불러 실행합니다. 대기 시간과 출력 한도, `max_retries=0`은 실험 09를
마친 뒤에 정한 설정입니다. `max_retries=0`으로 두면 SDK가 요청을 자동으로 다시 보내지 않습니다.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:connect"


--8<-- "samples/foundry/foundry_client.py:ask"
```

```bash
python samples/foundry/first_call.py          # 연습용 서버로 무료 실행
python samples/foundry/first_call.py --live   # 내 Azure 배포 호출 (요금 발생)
```

```text title="연습용 서버의 출력"
Offline replies. Nothing is sent to Azure (measured=false).

requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
```

Grok이 답했다고 나오지만 내 컴퓨터에서 도는 연습용 서버가 만든 예시이고, 실험 09의 결과는 아닙니다. 내 프롬프트에
어떤 모델이 답하는지 보려면 `--live`와 함께 `--prompt "..."`를 붙입니다. 전체 코드는
[`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py)와
[`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)에
있고, `--live`로 실행하기 전에 준비할 것은 [Foundry API 샘플 코드](../manual/foundry-samples.md#live)에 정리했습니다.

7월 20일에는 위의 다섯 요청과 별도로, 같은 과제를 [네 가지 방식으로 호출한 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json)도
남겼습니다. [실험 10](10-measured-ledger.md)에서는 이 기록을 오프라인에서 한 건씩 검증했습니다.
