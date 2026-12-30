# 13 모든 과제를 통과했지만 12건의 비용은 빠졌다

응답을 기다리는 시간을 90초에서 180초로 늘렸더니 **시간 초과가 11건에서 1건**으로
줄었습니다. 예상 밖의 일은 따로 있었습니다. **Balanced 요청 12건**에 답한 모델이
`gpt-5.6-terra`였는데, 승인받은 요율표에 이 모델이 없었습니다.

## 한 번 늦어도 과제는 통과할 수 있다

`align-frames`는 두 데이터 흐름에서 시각이 같은 항목끼리 짝을 짓는 과제입니다.
`model-router-cost`로 보낸 첫 요청은 180.0968초 만에 시간 초과로 끝났습니다.
나머지 두 번은 `grok-4-1-fast-reasoning`이 답했고 모두 테스트를 통과했습니다.
세 번 중 두 번이면 과제는 통과입니다.

[실험 12](12-router-modes-measured.md)와 같은 파이썬 과제 24개를 네 전략으로 세 번씩,
총 288번 시도했습니다. **과제 통과율은 네 전략 모두 24/24(100%)**였습니다.
반면 채점 커버리지는 시도 횟수를 기준으로 세므로 287/288(99.65%)입니다.

| 비교 전략 | 요청한 배포 | 응답에서 확인한 모델과 건수 | 채점 커버리지 | 계산한 금액 |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` 71건 | 71/72 (98.6%) | $0.075117 |
| `router-balanced` | `model-router` | `gpt-5.6-sol` 60건, **`gpt-5.6-terra` 12건** | 72/72 (100%) | **$1.327674 일부만 합산** |
| `router-quality` | `model-router-quality` | `gpt-5.6-sol` 72건 | 72/72 (100%) | $1.405974 |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` 72건 | 72/72 (100%) | $1.387830 |

Balanced는 답안 72건을 모두 채점했지만 금액은 60건만 계산했습니다.
나머지 **12/72건(16.7%)은 무료가 아니라 금액 미상**입니다. 다른 세 전략과 달리
Balanced는 비용이 불완전해 절감률이나 과제 통과당 비용을 비교할 수 없습니다.
예산은 $20.00이었고 **$4.196595**는 이 12건을 뺀 합계입니다. Azure 청구액이 아닙니다.

## 같은 배포에 보냈는데 답한 모델이 바뀌었다

8일 전 같은 Balanced 배포에서 받은 응답 69건 중 57건은 Grok이,
나머지 12건은 `gpt-5.4`와 `gpt-5.5`가 처리했습니다. 이번에는 Grok이 답한 요청이
**한 건도 없었습니다**. 전부 GPT-5.6 계열이었습니다.

프롬프트와 요청한 배포, 호출 순서, 요율표는 그대로였습니다. 계획에 적은 `random_seed`도
같았지만 이 값은 모델 API로 보내지 않았습니다. 더 오래 기다리면 그만큼 늦게 온 응답도
받을 수 있습니다. 그렇다고 Foundry가 왜 다른 모델을 골랐는지까지 알 수는 없습니다.

그래서 모드 이름만으로 비용을 예상하기 어렵습니다. 실험 12에서 Balanced의 합계는
$0.305492였습니다. 이번에는 **금액을 계산할 수 있던 60건만** 합쳐도 $1.327674입니다.
두 숫자를 그대로 비교해 총비용이 얼마나 늘었는지 계산할 수는 없습니다.

## 빠진 곳은 Azure가 아니라 우리 요율표였다

처음에는 Azure에서 `terra`를 판매하지 않는다고 생각했습니다. 확인해 보니 공개 요율은
이 실행보다 44일 앞선 **2026년 7월 1일**부터 유효했습니다. 요율표를 만들 때 라우터
후보 목록과 직접 호출할 프리미엄 모델만 확인한 게 문제였습니다. `gpt-5.6-sol`은
적었지만 같은 계열의 `gpt-5.6-terra`와 `gpt-5.6-luna`는 빠졌습니다.
우리가 `terra`를 따로 배포하지 않아도 라우터를 거쳐 응답이 올 수 있었습니다.

이전 실행을 재생할 수 있도록 [승인 당시 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)는
그대로 뒀습니다. [8월 15일자 새 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router-2026-08-15.yaml)에
일곱 행을 추가했습니다. 기존 23개 행의 근거인 **요금 항목 61개**를 다시 대조하니
모두 일치했습니다. 바꾼 것은 단가가 아니라 모델 목록이었습니다.

| 언제 알 수 있나 | 지금은 어떻게 확인하나 |
| --- | --- |
| 호출 전 | [배포 목록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/tenant-deployments-2026-08-15.yaml)과 요율표를 [테스트](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/tests/test_deployed_set_coverage.py)로 대조합니다. |
| 응답을 받은 뒤 | 목록 밖의 모델이 답했는데 요율이 없으면 `composite_cost`가 금액을 보류합니다(`cost_usd=null`). `terra`처럼 직접 배포하지 않은 모델은 이 단계에서야 누락을 알 수 있습니다. |

??? note "추가로 찾은 모델 다섯 종과 일부러 제외한 한 종"

    요율표에는 DeepSeek V3.1과 V3.2가 있었지만 계정에 배포한 모델은
    `DeepSeek-V4-Pro`였습니다. 이름을 정확히 대조하니 `Kimi-K2.6`, `Mistral-Large-3`,
    `Cohere-command-a-plus-05-2026`, `Phi-4-reasoning`도 빠져 있었습니다.
    이 다섯 모델은 이번에 금액이 빠진 12건에 답한 모델은 아닙니다.

    `text-embedding-3-large`는 의도적으로 제외했습니다. 해당 리전에 GlobalStandard
    요금 항목이 없고, 임베딩 모델은 출력 토큰이 없어 입력과 출력을 모두 요구하는
    요율표 형식에 맞지 않습니다. 제외한 이유를 배포 목록에 남겼습니다.
    [#104](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/104)에서
    새 요율표를, [#105](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/105)에서
    배포 목록 대조 테스트를 추가했습니다. `python -m pytest -q tests/test_deployed_set_coverage.py`로
    오프라인에서 확인할 수 있습니다.

??? note "어디까지가 이번 실행의 숫자인가"

    [사전등록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d3-router-modes.md)에는
    금액을 계산하지 못할 호출이 없을 거라고 적었습니다. 예상이 틀렸습니다.
    계산한 금액만 놓고 보면 Cost, Balanced, 직접 호출, Quality 순으로 예상과 같지만
    전체 비용 순위를 확정할 수 없습니다. Balanced는 `cost_complete=false`,
    `savings_claim_allowed=false`입니다.

    나중에 만든 요율표를 12건에 적용해 보면 $0.0356982(2.69%)가 더해져 $1.3633722가
    됩니다. 이는 **승인된 계획 밖에서 계산해 본 참고값**이지 이번 실행의 Balanced 총액이
    아닙니다. 봉인한 결과는 바꾸지 않았습니다.

    실행 요약의 `savings_pct` 94.7%는 이번에 **비용을 모두 계산한 전략 중 Cost와 Quality**를
    비교한 값입니다. Balanced는 포함하지 않습니다. 실험 12의 95.2%(Cost와 직접 호출)나
    95.8%(Cost와 Quality)를 갱신한 숫자도 아닙니다. [비교 기준](../manual/glossary.md)을 참고하세요.

??? note "실행 03D-3에 실제 적용된 시간 제한과 검증 방법"

    - [시간 제한 변경 제안서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)에
      따라 운영자 로컬 설정에서 읽기 제한을 90초에서 180초로, 전체 제한을 120초에서
      240초로 바꿨습니다. [#101](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/101)에서
      설정한 읽기 제한이 실제 통신에 적용되도록 고쳤습니다. 전체 제한은 기록만 했고
      **전체 경과 시간을 강제로 제한하지는 않았습니다**. 저장소 기본값은 여전히 90초와
      120초입니다. 실험 12의 설정은 기존 클라이언트 기본값과 같아 그 결과는 바뀌지 않습니다.
    - 계획이 달라져 새로 승인받았습니다. 사전등록 커밋 `454c8159`는 2026년 8월 14일 실행
      `20260814T141510Z`보다 앞서고 `plan_hash sha256:33821119…6b0b50`은 실행 명세와
      일치합니다. 키 없이 Microsoft Entra ID로 인증하고 과제마다 회차별로 네 전략을 같은
      순서로 호출했습니다. 계획에서 가져온 생성 설정은 `max_output_tokens=8192`뿐입니다.
      샘플링 온도는 서비스 기본값이라 기록하지 않았습니다.
    - **전체 채점 커버리지는 96.18%에서 99.65%(287/288)**로 올랐습니다. 시간 초과(HTTP 408)는
      한 건, 요청 제한(HTTP 429)은 없었습니다. 채점 커버리지가 90% 미만인 전략은 없었고,
      예산이나 재시도 한도 때문에 실행이 무효가 되지도 않았습니다. 실험 12의 통과율 격차
      4.17퍼센트포인트가 사라져 당시 시간 초과의 영향을 뒷받침합니다. 다만 답한 모델도
      달라졌으므로 지연 시간의 영향만 따로 잰 것은 아닙니다.
    - `measured=true`, `evidence_tier=directional`. 한 테넌트의 한 리전에서 한 번 측정한
      결과입니다. 로컬에 봉인한 호출 기록과 요율표로 `cost-router measure replay --run <run-directory>`를
      실행해 원래 요약과 바이트까지 일치하는지 확인했습니다. 검증에 쓸 `output_sha256`은
      남기고 답안 원문은 공개하지 않았습니다.

Balanced를 보니 한 가지가 더 궁금해졌습니다. [같은 프롬프트를 반복하면 답한 모델과
캐시 기록은 어떻게 달라질까요?](../manual/prompt-cache-observed.md)
새로 호출하지 않고 실행이 끝난 뒤 기존 기록을 다시 살펴봤습니다.
