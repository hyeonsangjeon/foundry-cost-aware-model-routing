# 12 두 가지를 고치니 비용을 비교할 수 있었다

모델이 추론을 마치고 코드까지 쓸 수 있게 출력 한도를 늘렸습니다. Grok의 캐시된 입력에
적용할 요율도 정했습니다. [실험 11](11-router-modes-void.md)에서 넘지 못한
**채점 커버리지 90% 기준**은 그대로 뒀습니다. 이번에는 네 전략이 모두 통과했고,
금액을 계산하지 못한 호출도 없었습니다. 비용은 Cost 모드가 가장 낮았지만
시간 초과로 한 문제를 놓쳤습니다.

## 두 번은 답이 왔고 한 번은 늦었다

`weekday-label`은 여러 개의 `if` 문 대신 표에서 숫자에 맞는 요일을 찾도록 코드를
바꾸는 과제입니다. `model-router-cost`에 요청했더니 두 번은 Grok이 테스트를 통과하는
코드를 돌려줬고, 세 번째는 시간이 초과됐습니다. **그래도 과제는 통과입니다.**
세 번 중 두 번 이상 통과하면 되기 때문입니다.

[파이썬 과제 24개](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/tasks.jsonl)를
세 번씩 보내 전략당 **총 72번** 시도했습니다. 모델 이름은 응답에서 확인한 것만 셌습니다.
시간이 초과돼 응답이 없으면 어떤 모델이 맡았을지 추정하지 않았습니다.

| 비교 전략 | 요청한 배포 | 응답에서 확인한 모델과 건수 | 시간 초과 |
| --- | --- | --- | ---: |
| Cost | `model-router-cost` | `grok-4-1-fast-reasoning` 68건 | 4건 |
| Balanced | `model-router` | Grok 57건, `gpt-5.4` 9건, `gpt-5.5` 3건 | 3건 |
| Quality | `model-router-quality` | `gpt-5` 39건, `gpt-5.5` 29건 | 4건 |
| 프리미엄 직접 호출 | `gpt-5.6-sol` | `gpt-5.6-sol` 72건 | 0건 |

## 지난번에 막혔던 두 문제를 어떻게 풀었나

**캐시된 입력에도 요율을 정했습니다.** 실험 11에서는 Grok 응답 125건에 캐시된 입력이
있었지만 적용할 요율이 없었습니다. 8월 6일 Azure 소매 가격표를 조회해 보니 Grok의
캐시 할인 항목이 따로 없었습니다. 그래서 `grok-4-1-fast.cached`에 0이 아니라 일반 입력과
같은 **100만 토큰당 $0.20**을 적용했습니다. 이번에도 Cost의 응답은 전부 Grok에서 왔습니다.
Cost와 Balanced를 합친 Grok 응답 125건 모두 금액을 계산할 수 있었고, 전체에서 금액을
보류한 비율은 **43.4%에서 0%**로 떨어졌습니다.

**추론 뒤에 코드를 쓸 여유를 줬습니다.** `max_output_tokens`를 **2,048에서 8,192**로
늘렸습니다. 지난번에는 Quality 응답 15건이 추론만 하다 한도를 다 썼습니다.
이번에는 도착한 답을 전부 채점할 수 있었습니다.

| 채점 커버리지 | 실험 11 (무효) | 실험 12 |
| --- | ---: | ---: |
| Quality만 | 57/72 (79.2%) | **68/72 (94.4%)** |
| 네 전략 전체 | 261/288 (90.6%) | **277/288 (96.18%)** |

두 변경 사항은 새 실행 전에 함께 등록했습니다. 지난번 비용을 소급해서 다시 계산하거나
시간 초과 건을 분모에서 빼지 않았습니다.

## 비용을 줄인 대신 무엇을 놓쳤나

한 테넌트에서 측정한 사용량에 미리 정한 요율을 곱했습니다. **Cost가 $0.064867,
프리미엄 직접 호출이 $1.340535**로 Cost가 **95.2% 낮았습니다**. Azure 청구액은 아닙니다.
대신 한 문제 차이가 났습니다. 세 라우터 모드의 과제 통과율은
각각 **23/24(95.8%)**, 직접 호출은 **24/24(100%)**였습니다.
차이는 4.17퍼센트포인트로 허용한 10퍼센트포인트 이내였고, 네 전략 모두 최소 통과율
60%를 넘었습니다.

Cost와 Balanced는 요금 적용 구간이 겹칠 때 통행료를 계산하는 `toll-schedule`을
놓쳤습니다. Quality는 순서를 유지하면서 중복을 제거하도록 코드를 고치는
`dedupe-stable`을 놓쳤습니다. 세 경우 모두 **세 번 다 시간이 초과됐습니다**.
답을 제때 받지 못해서 생긴 차이지, 오지 않은 코드의 품질을 평가한 결과가 아닙니다.

네 전략의 비용과 과제 하나를 통과하는 데 든 비용은 [결과표와 차트](../manual/routing-measured-results.md)에서
볼 수 있습니다. [실측 데모](/foundry-cost-aware-model-routing/ko/demo/?view=measured)에서도
Azure를 호출하지 않고 이 실행을 살펴볼 수 있습니다.

??? note "요율과 비교 대상, 서로 다른 세 가지 분모"

    - **요율.** [v2 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)는
      라우터를 거치면 백엔드 요금에 입력 100만 토큰당 $0.14를 더합니다. 직접 호출에는
      이 요금이 없습니다. Grok의 출력과 추론은 100만 토큰당 $0.50입니다. `gpt-5.4`,
      `gpt-5.5`, `gpt-5.6-sol`은 응답에서 요금 구간을 알 수 없어 긴 입력에 적용하는
      높은 요율을 썼습니다. 짧은 입력의 비용은 실제보다 높게 계산될 수 있습니다.
      예산은 $20.00이었고 네 전략의 비용을 합하면 **$3.269553**입니다.
    - **비용 순서.** 새로 예상한 대로 `router-cost`($0.064867), `router-balanced`($0.305492),
      `direct-premium`($1.340535), `router-quality`($1.558659) 순이었습니다. Quality의 추론 토큰은
      63,337개로 직접 호출의 17,170개보다 많았습니다. 라우터 추가 요금만으로는
      차이를 설명할 수 없습니다. 통과한 과제 하나당 비용은 같은 순서로 $0.00282,
      $0.01328, $0.05586, $0.06777입니다.
    - **비교 대상.** [공개 집계 파일](/foundry-cost-aware-model-routing/assets/03d/published.json)의
      `savings_pct=95.8`은 비용을 모두 계산한 전략 중 가장 저렴한 **Cost와 가장 비싼
      Quality**의 비교입니다. 위 95.2%는 **Cost와 프리미엄 직접 호출**을 센트 단위로
      반올림하기 전에 비교한 값입니다.
    - **분모.** `grading`은 계획한 288건 중 채점한 277건을 셉니다. `coverage`는
      **채점한 277건 중 통과한 274건**을 셉니다. 둘 다 전략별 과제 24개를 분모로 삼는
      [통과율](../manual/glossary.md)과 다릅니다. 채점 커버리지는 Cost, Balanced,
      Quality, 직접 호출 순서로 68/72, 69/72, 68/72, 72/72였습니다.

??? note "실행 03D-2에서 유지한 조건과 검증 방법"

    [새 사전등록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)을
    마치고 2026년 8월 6일 실행 `20260806T075344Z`의 계획을 다시 승인받았습니다
    (`plan_hash sha256:d640dc07…91d2921e`). 과제 24개, 네 전략, 세 번의 반복,
    테스트를 통한 채점 방식과 판정 기준, 예산은 그대로였습니다.
    288건을 모두 기록했고(`partial=false`) 요청 제한(HTTP 429)은 없었습니다.

    API 키 없이 Microsoft Entra ID로 인증하고 과제마다 회차별로 네 전략을 같은 순서로
    호출했습니다. 계획에서 가져온 생성 설정은 `max_output_tokens`뿐입니다. 모델 API에
    난수 시드를 보내지 않았고 서비스 기본값인 샘플링 온도는 기록하지 않았습니다.
    한 테넌트의 한 리전에서 한 번 얻은 실측값입니다(`measured=true`, `evidence_tier=directional`).
    [과제 구성 설명](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)에서
    인용한 평가 지침은 통계적으로 더 신뢰할 만한 결과를 얻으려면 프롬프트 100개 이상을
    권합니다. 24문제를 반복해서 보낸 것이 288개의 다른 문제를 푼 것과 같지는 않습니다.

    공개 파일의 `result.backends`와 `result.failures_detail`에서 모델과 시간 초과 내역을
    확인할 수 있습니다. 실행 명세와 호출 기록, 답안은 로컬에 보관합니다. 봉인한 파일로
    `cost-router measure replay --run <run-directory>`를 실행하면 원래 요약과 바이트까지
    일치했습니다(`cost_mismatches: []`). 나중에 따로 살펴본 [프롬프트 캐시](../manual/prompt-cache-observed.md)는
    새 호출 없이 진행한 사후 분석으로, 이번 사전등록에는 없던 항목입니다.

## 더 기다리면 답이 올까?

시간 초과(HTTP 408) 11건은 모두 읽기 제한에 걸리는 **90.0~90.7초**에 끝났습니다.
`toll-schedule` 7건(Quality 1건 포함), `dedupe-stable` 3건, `weekday-label` 1건입니다.
응답이 온 경우 가장 오래 걸린 것은 Grok의 81.8초였고, 응답 시간의 99백분위는
74.8초였습니다. 직접 호출은 가장 늦어도 33.5초 안에 답이 왔습니다.

[시간 제한 변경 제안서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)에는
출력 한도를 다시 줄이는 대신 응답을 기다리는 시간을 두 배로 늘리자고 적었습니다.
전체 제한 시간 설정도 120초에서 240초로 늘리자는 안이었지만, 클라이언트는 전체
경과 시간에 별도 제한을 적용하지 않았습니다.
[실험 13](13-router-modes-rate-card-gap.md)에서 이 제안을 새 계획으로 검증했습니다.
