# 13 대기 시간을 늘리고 다시 비교하기

[실험 12](12-router-modes-measured.md)에서는 288번 시도한 것 중 11건이 시간 초과로 끝났습니다.
실험 13에서는 응답을 읽을 때 기다리는 시간을 90초에서 180초로 늘리고 같은 과제를 다시 보냈습니다.
시간 초과는 1건으로 줄었고 네 경로 모두 과제 24개를 통과했습니다. 다만 Balanced 응답 중 12건은
요율표에 없는 `gpt-5.6-terra`가 답해서 비용을 계산하지 못했습니다.

## 통과율과 비용

파이썬 과제 24개를 네 경로로 세 번씩, 모두 288번 시도했습니다. 세 번 중 두 번 이상 검사를
통과하면 그 과제를 통과한 것으로 셉니다.

시간 초과 1건은 `align-frames`에서 나왔습니다. 두 데이터 흐름에서 시각이 같은 항목끼리 짝을 짓는
과제입니다. `model-router-cost`로 보낸 첫 요청이 180.0968초 만에 시간 초과로 끝났고, 나머지
두 번은 `grok-4-1-fast-reasoning`이 답해 모두 통과했습니다. 그래서 과제 통과율은 네 경로 모두
24/24(100%)입니다. 채점 커버리지는 시도 횟수로 세므로 287/288(99.65%)입니다.

| 경로 | 요청한 배포 | 응답한 모델과 건수 | 채점 커버리지 | 계산한 비용 |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` 71건 | 71/72 (98.6%) | $0.075117 |
| `router-balanced` | `model-router` | `gpt-5.6-sol` 60건, `gpt-5.6-terra` 12건 | 72/72 (100%) | $1.327674 (60건만 합산) |
| `router-quality` | `model-router-quality` | `gpt-5.6-sol` 72건 | 72/72 (100%) | $1.405974 |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` 72건 | 72/72 (100%) | $1.387830 |

Balanced는 72건을 모두 채점했지만 비용은 60건만 계산할 수 있었습니다. 나머지 **12건(16.7%)의
비용을 모르기 때문에** Balanced의 절감률이나 통과한 과제당 비용은 내지 않았습니다. 네 경로를 합한
$4.196595에도 이 12건은 빠져 있습니다. 예산은 $20.00이었습니다. 비용은 모두 사용량에 요율을 곱한
값이고 Azure 청구서와 대조하지는 않았습니다. Cost의 비용은
[Grok이 쓴 답의 토큰 수가 기록에서 빠져 있어서](09-live-routing-proof.md#0) 실제보다 조금 낮습니다.

## Balanced에서 답한 모델 비교하기 {#balanced}

8월 6일에 진행한 실험 12에서는 Balanced 응답 69건 중 57건을 Grok이 썼고, 나머지 12건은 `gpt-5.4`와
`gpt-5.5`가 썼습니다. 8일 뒤 실험 13에서는 같은 배포로 72건을 보냈는데 모두 GPT-5.6 계열이 답했고
Grok 응답은 한 건도 없었습니다.

프롬프트와 배포, 호출 순서, 요율표는 두 실험이 같습니다. 계획에 적은 `random_seed`도 같지만 이 값은
모델 API로 보내지 않습니다. 더 오래 기다리면 늦게 오는 응답까지 받을 수 있습니다. 그렇다고 Foundry가
왜 다른 모델을 골랐는지 설명되지는 않고, 기록에도 이유는 나오지 않습니다.

비용도 모드 이름만 보고는 예상하기 어려웠습니다. 실험 12에서 Balanced의 비용은 $0.305492였는데,
실험 13에서는 계산할 수 있던 60건만 더해도 $1.327674였습니다. 12건이 빠진 금액이라 두 실험의
총비용이 얼마나 차이 나는지는 계산할 수 없습니다.

## 빠진 모델을 새 요율표에 추가하기 {#_2}

처음에는 Azure가 `terra`를 팔지 않는 줄 알았습니다. 다시 찾아보니 공개 요율은 실험 13보다 44일 앞선
2026년 7월 1일부터 적용되고 있었습니다. 우리가 요율표를 만들면서 라우터 후보 목록과 직접 호출할
프리미엄 모델만 보고 `gpt-5.6-sol`만 적은 것이 원인이었습니다. 같은 계열의 `gpt-5.6-terra`와
`gpt-5.6-luna`는 빠졌습니다. 직접 배포하지 않은 모델도 라우터를 거치면 답할 수 있습니다.

실험 13에 쓴 [8월 5일 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)는
결과를 재생할 때 필요해서 고치지 않았습니다. 대신 [8월 15일 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router-2026-08-15.yaml)를
따로 만들어 빠진 모델을 일곱 행으로 추가했습니다. 원래 있던 23개 행의 근거인 요금 항목 61개도
다시 대조했고 모두 일치했습니다.

요율이 빠졌는지는 두 번 확인합니다.

| 시점 | 확인하는 방법 |
| --- | --- |
| 호출 전 | [테스트](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/tests/test_deployed_set_coverage.py)가 저장해 둔 [배포 목록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/tenant-deployments-2026-08-15.yaml)과 요율표를 대조합니다. |
| 응답을 받은 뒤 | 답한 모델의 요율이 없으면 `composite_cost`가 비용을 비워 둡니다(`cost_usd=null`). `terra`처럼 직접 배포하지 않은 모델은 이 단계에서야 드러납니다. |

??? note "새 요율표에 추가한 모델과 제외한 모델"

    계정의 배포 목록과 모델 이름을 하나씩 대조하니 다섯 개가 더 빠져 있었습니다. 요율표에는
    DeepSeek V3.1과 V3.2가 있었지만 실제로 배포한 모델은 `DeepSeek-V4-Pro`였습니다.
    `Kimi-K2.6`, `Mistral-Large-3`, `Cohere-command-a-plus-05-2026`, `Phi-4-reasoning`도
    없었습니다. 실험 13에서 비용을 계산하지 못한 12건과는 관계없는 모델입니다.

    `text-embedding-3-large`는 일부러 넣지 않았습니다. 해당 리전에 GlobalStandard 요금 항목이 없고,
    임베딩 모델은 출력 토큰이 없어서 입력과 출력 요율을 모두 적는 요율표 형식에 맞지 않습니다.
    제외한 이유는 배포 목록에 적어 뒀습니다.

    요율표는 [#104](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/104)에서,
    배포 목록을 대조하는 테스트는 [#105](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/105)에서
    추가했습니다. `python -m pytest -q tests/test_deployed_set_coverage.py`로 오프라인에서 실행할 수 있습니다.

??? note "사전등록한 예상과 실제 결과"

    [사전등록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d3-router-modes.md)에는
    비용을 계산하지 못하는 호출이 없을 것으로 적었지만 실제로는 12건이 나왔습니다. 계산한 비용은
    Cost, Balanced, 직접 호출, Quality 순으로 낮아 예상한 순서와 같았습니다. 다만 Balanced의 비용이
    일부 빠져 있어서 전체 순위로 확정하지는 않았습니다. 실행 요약의 Balanced 항목에는
    `cost_complete=false`, `savings_claim_allowed=false`가 남아 있습니다.

    8월 15일 요율표로 12건을 계산하면 $0.0356982(2.69%)이고, 이를 더한 Balanced의 비용은
    $1.3633722입니다. 실험 13의 계획에 없던 요율로 계산한 참고값이라 저장한 결과에는 반영하지 않았습니다.

    실행 요약의 `savings_pct` 94.7%는 비용을 모두 계산한 경로 중 Cost와 Quality를 비교한 값입니다.
    실험 12의 95.2%는 Cost와 직접 호출을, 95.8%는 Cost와 Quality를 비교했으니 숫자를 나란히 놓을 때는
    [비교 대상](../manual/glossary.md)을 먼저 맞춰 봐야 합니다.

??? note "실험 13(실행 03D-3)의 시간 제한 설정과 검증 방법"

    - [시간 제한 변경 제안서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)에
      따라 운영자의 로컬 설정에서 읽기 제한을 90초에서 180초로, 전체 제한을 120초에서 240초로 바꿨습니다.
      설정한 읽기 제한이 실제 통신에 적용되도록 [#101](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/101)에서
      클라이언트도 고쳤습니다. 전체 제한은 기록만 하고 실행을 끊지는 않습니다. 저장소의 기본값은 90초와
      120초 그대로입니다. 실험 12의 설정은 클라이언트의 원래 기본값과 같아서 그 결과에는 영향이 없습니다.
    - 계획이 바뀌어 새로 승인받았습니다. 사전등록 커밋 `454c8159`가 2026년 8월 14일 실행
      `20260814T141510Z`보다 먼저 만들어졌고, `plan_hash sha256:33821119…6b0b50`은 실행 명세와
      일치합니다. 키 없이 Microsoft Entra ID로 인증하고 과제, 회차, 경로 순으로 호출했습니다.
      생성 설정 중 계획에서 가져온 것은 `max_output_tokens=8192`뿐입니다. 샘플링 온도는 서비스
      기본값을 썼고 기록에는 남지 않았습니다.
    - 전체 채점 커버리지는 실험 12의 96.18%에서 99.65%(287/288)로 올랐습니다. 시간 초과(HTTP 408)는
      1건, 요청 제한(HTTP 429)은 0건입니다. 채점 커버리지가 90%보다 낮은 경로는 없었고 예산이나 재시도
      한도에 걸려 무효가 되지도 않았습니다. 실험 12에서 4.17퍼센트포인트였던 통과율 차이가 없어졌으니
      시간 초과가 그 차이를 만들었다는 설명과 맞습니다. 다만 답한 모델도 달라져서 대기 시간의 영향만
      따로 잰 실험은 아닙니다.
    - 한 테넌트의 한 리전에서 한 번 측정했습니다(`measured=true`, `evidence_tier=directional`).
      로컬에 저장한 호출 기록과 요율표로 `cost-router measure replay --run <run-directory>`를 실행하면
      원래 요약과 바이트까지 일치합니다. 답안 원문은 공개하지 않고 검증용 `output_sha256`만 남겼습니다.

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 응답을 얼마나 기다릴지 정하고, 실패한 요청 중 어떤 것을 다시 보낼지 고릅니다. 대기 시간은
[실험 09 페이지의 코드](09-live-routing-proof.md#foundry-api)처럼 클라이언트를 만들 때 정합니다. 기본값은
실험 13과 같은 180초이고 `--read-timeout`으로 바꿉니다. 요청 제한(HTTP 429)이나 서버 오류(5xx)를 받으면
잠시 기다렸다가 다시 보냅니다. 시간이 초과된 요청은 Azure가 계속 처리해서 요금이 나올 수도 있으므로 다시
보내지 않습니다. 실험에서도 이렇게 했습니다.

```python title="samples/foundry/timeout_and_retry.py"
--8<-- "samples/foundry/timeout_and_retry.py:retry"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/timeout_and_retry.py

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/timeout_and_retry.py --live --read-timeout 180
```

```text title="연습용 서버의 출력"
Offline replies. Nothing is sent to Azure (measured=false).

Making 1 call to offline-busy, with up to 4 retries.
HTTP 429, sending it again in 0.5 s
offline-busy answered in 0.2 s

Making 1 call to offline-slow, with up to 4 retries.
No answer within the read timeout. It may still be billed, so we don't resend it.
```

두 오류는 내 컴퓨터에서 도는 연습용 서버가 일부러 낸 것이고 실험 13의 기록은 아닙니다. 실험 13에서는
HTTP 429가 한 건도 없었습니다.

비용을 계산하는 샘플은 답한 모델이 요율표에 없으면 0 대신 `unknown`을 출력합니다. 아래 명령은 실험 13에
쓴 8월 5일 요율표로 `gpt-5.6-terra`가 보낸 답 하나의 비용을 계산합니다. 실험 13에서는 라우터가 이 모델을
골랐지만, 연습용 서버의 라우터는 고르지 않습니다. 그래서 `--direct`로 호출할 모델을 직접 지정했습니다.

??? example "요율이 없으면 비용을 비워 두는 코드"
    ```python title="samples/foundry/calculate_cost.py"
    --8<-- "samples/foundry/calculate_cost.py:price"
    ```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/calculate_cost.py --direct gpt-5.6-terra \
  --card samples/pricing/foundry-ext-router.yaml

# 내 Azure의 라우터 배포 호출 (요금 발생)
python samples/foundry/calculate_cost.py --live
```

```text title="연습용 서버의 출력"
Offline replies. Nothing is sent to Azure (measured=false).

answered: gpt-5.6-terra
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
cost:     unknown, because the card is missing a rate for gpt-5.6-terra
```

토큰 수는 예시지만, 비용을 계산하지 못한 이유는 실험 13의 12건과 같습니다. `--card`를 빼면 `terra`의
요율이 있는 8월 15일 요율표를 써서 비용이 나옵니다. 전체 코드는
[`timeout_and_retry.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/timeout_and_retry.py)와
[`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py)에
있고, 설치 방법은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에서 볼 수 있습니다.

실험 13을 마친 뒤에는 같은 프롬프트를 반복할 때 답한 모델과 캐시 기록이 달라지는지도 확인했습니다.
새로 호출하지 않고 저장해 둔 기록을 다시 읽어 [프롬프트 캐시 분석](../manual/prompt-cache-observed.md)에 정리했습니다.
