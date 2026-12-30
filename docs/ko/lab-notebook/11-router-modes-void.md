# 11 288번 시도하고도 왜 비교가 무효였을까?

처음으로 Model Router의 세 모드와 프리미엄 모델 직접 호출에 같은 파이썬 테스트를 적용했습니다.
결과는 **무효(VOID)**였습니다. Quality 모드에서는 15번이나 코드가 오지 않았고,
Cost 모드에서는 도착한 답 중 한 건도 비용을 계산할 수 없었습니다.
**둘 중 하나만으로도** 계획한 네 방식 비교는 성립하지 않습니다.

## 네 배포에 같은 과제를 보냈다

첫 과제 `span-gaps`는 `[2, 5, 9]`처럼 오름차순인 수열에서 이웃한 수의 차이 `[3, 4]`를 구하고,
값이 커지지 않는 구간이 있으면 오류를 내는 함수를 만드는 일이었습니다.
이 과제를 포함한 [파이썬 과제 24개](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)를
각 배포에 세 번씩 보냈습니다. 비교 전략(arm) 하나에 72번씩 시도한 셈입니다.
한 번의 시도를 기록한 단위가 **셀**입니다.

| 비교 전략 | 요청한 배포 | 응답에서 확인한 모델 | 채점 커버리지 | 과제 통과율 |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | 전부 `grok-4-1-fast-reasoning` | 69/72 (95.8%) | 23/24 (95.8%) |
| `router-balanced` | `model-router` | Grok, `gpt-5.4`, `gpt-5.5` | 68/72 (94.4%) | 23/24 (95.8%) |
| `router-quality` | `model-router-quality` | `gpt-5`, `gpt-5.5` | **57/72 (79.2%)** | 19/24 (79.2%) |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` | 67/72 (93.1%) | 22/24 (91.7%) |

Quality 행의 **79.2%** 두 개는 우연히 같은 값입니다.
**채점 커버리지**는 72번의 시도 중 실제로 채점한 횟수를 셉니다.
**통과율**은 과제 24개 중 세 번 시도해 두 번 이상 통과한 과제를 셉니다.
답이 오지 않은 시도는 통과로 치지 않지만, 한 번 놓쳐도 나머지 두 번을 통과하면 과제는 통과입니다.

## 첫 번째 이유: 전체 평균에 가려진 빈 답안

전체로 보면 **288건 중 261건(90.6%)**을 채점했습니다. 하지만
[실행 전에 정한 기준](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d-router-modes.md)은
평균이 아니라 **전략마다 채점 커버리지 90% 이상**이었습니다. Quality가 이 기준에 못 미쳤습니다.

채점하지 못한 27건 중 7건은 시간 초과였습니다. 나머지 **20건은 응답은 왔지만 코드가
한 줄도 없었습니다**. 출력 한도 2,048토큰을 추론에 다 썼습니다. `gpt-5` 9건과
`gpt-5.5` 6건은 모두 Quality에서 나왔고, 나머지 5건은 `gpt-5.6-sol` 직접 호출이었습니다.

출력 토큰이 0이라고 적힌 것과 본문이 빈 것은 다릅니다. Grok은 추론 토큰이 5,400개까지
기록된 경우에도 채점할 수 있는 코드를 돌려줬습니다. [실험 09](09-live-routing-proof.md)에서
본 것처럼 토큰 수만으로 판단하지 않고 답안 본문을 확인했습니다.

## 두 번째 이유: Grok 요율표에서 한 칸이 비었다

처음엔 요율표에 없는 Claude 모델 다섯 종을 걱정했습니다. 정작 Claude가 답한 건 한 건도
없었습니다. 대신 **Cost의 응답 69건 전부와 Balanced의 56건**을
`grok-4-1-fast-reasoning`이 처리했습니다. 이 125건에는 모두 캐시된 입력 토큰이 있었습니다.

[당시 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/samples/pricing/foundry-ext-router.yaml)에
Grok의 기본 요율은 있었습니다. 100만 토큰당 입력 $0.20, 출력 $0.50입니다.
비어 있던 칸은 **캐시된 입력 요율**(`cached: null`)이었습니다.
계산기는 이 항목을 무료로 간주하지 않고 해당 호출의 금액을 보류했습니다.

| 비교 전략 | 금액을 보류한 셀 | 계산한 금액(반올림) |
| --- | ---: | ---: |
| `router-cost` | 69/72 (95.8%) | — (금액을 산정한 응답 없음) |
| `router-balanced` | 56/72 (77.8%) | $0.259 (일부만 합산) |
| `router-quality` | 0/72 | $1.791 |
| `direct-premium` | 0/72 | $1.417 |

전부 채점했더라도 **288건 중 125건(43.4%)**의 금액을 몰라 비용 비교는 여전히 불가능했습니다.
예산은 $20.00이었고, 이 125건을 빼고 계산한 금액은 **$3.467533**입니다.
Azure 청구액이 아니며 절감률을 계산할 근거로 쓸 수 없습니다.

## 판정 기준 대신 무엇을 바꿨나

처음에는 비용이 `Cost ≤ Balanced ≤ Quality ≤ 프리미엄 직접 호출` 순이고,
통과율은 Quality가 직접 호출에 가장 가까울 거라고 예상했습니다. 실제로는 Quality의 비용이
직접 호출보다 높고 통과한 과제는 더 적었습니다. 답안 15건이 빠진 상황이라 모델 순위를
매기기보다 실행 조건부터 다시 볼 필요가 있었습니다.

틀린 예상과 90% 기준은 그대로 남겼습니다. [실험 12](12-router-modes-measured.md)에서는
Grok의 캐시된 입력에 어떤 요율을 적용할지 확인하고, 추론을 마친 뒤 코드를 쓸 수 있도록
출력 한도를 네 배로 늘렸습니다.

??? note "실행 03D의 승인 기록과 검증 방법"

    - **근거:** [사전등록 원본](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/benchmarks/original-coding/prereg-03d-router-modes.md),
      2026년 8월 6일 실행 `20260806T023822Z`, 요율표 해시 `54b21e48…c4c4b707`.
      이때 쓴 v2 요율표에는 라우터의 입력 토큰 추가 요금(100만 토큰당 $0.14)이 들어 있습니다.
      캐시 요율 누락은 [실험 10](10-measured-ledger.md)과는 다른 문제입니다.
    - **실행:** 운영자 승인과 실행 계획 해시 승인을 거쳐 API 키 없이 Microsoft Entra ID로
      유료 호출했습니다. `routing` 설정이 없는 배포는 기본값인 Balanced로 동작했습니다.
      과제마다 회차별로 네 전략을 늘 같은 순서로 실행했습니다. 모델 API에 난수 시드는
      보내지 않았습니다. 샘플링 온도는 서비스 기본값이라 별도로 기록하지 않았고,
      계획에서 가져온 생성 설정은 `max_output_tokens`뿐입니다.
    - **점검:** 288건 모두 결과를 기록했습니다(`partial=false`). 시간 초과(HTTP 408)는
      7건, 요청 제한(HTTP 429)은 0건입니다. 다른 모델이 아니라 정해진 테스트로 채점했습니다.
      절감률을 제시하려면 과제 통과율이 60% 이상이고 직접 호출과 비교한 통과율 하락 폭이
      10퍼센트포인트 이내여야 합니다. 보류한 금액은 0이 아닌 `cost_usd=null`입니다.
      Cost와 Balanced는 비용이 불완전해 절감률을 제시할 수 없습니다(`savings_claim_allowed=false`).
    - **범위:** `measured=true`, `evidence_tier=directional`. 한 테넌트의 한 리전에서 과제
      24개로 얻은 결과입니다. 실행 명세와 호출 기록, 답안 원문은 로컬에 보관합니다.
      답안은 원문 대신 `output_sha256`으로 식별합니다. 봉인한 파일이 있으면
      `cost-router measure replay --run <run-directory>`로 요약을 재생할 수 있습니다.
      원래 요약과 바이트까지 같았지만(`cost_mismatches: []`) 비교가 유효해지는 것은 아닙니다.
      [측정 절차](../manual/measurement-protocol.md)에서 확인 방법을 볼 수 있습니다.
