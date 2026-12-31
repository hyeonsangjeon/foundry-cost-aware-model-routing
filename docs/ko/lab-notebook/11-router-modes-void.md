# 11 네 경로를 처음으로 비교하기 {#11}

Model Router의 세 모드인 Cost, Balanced, Quality를 `gpt-5.6-sol` 직접 호출과 처음으로 비교한
실험입니다. 2026년 8월 6일에 같은 파이썬 과제를 네 경로로 보냈고, 결과는 **무효(VOID)**로
처리했습니다. Quality에서는 코드가 없는 답이 15건 나왔고, Cost에서는 받은 답 69건의 비용을 하나도
계산할 수 없었습니다. 두 문제는 원인이 서로 다르고, 하나만 있었어도 비교는 무효였습니다.

## 네 배포로 보낸 과제와 채점 결과

[파이썬 과제 24개](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)를
배포마다 세 번씩 보냈습니다. 경로마다 72번, 모두 288번 시도했습니다. 첫 과제 `span-gaps`는
`[2, 5, 9]`처럼 점점 커지는 수열을 받아 이웃한 수의 차이 `[3, 4]`를 돌려주는 함수를 작성하는
과제입니다. 값이 커지지 않는 곳이 있으면 오류를 내야 합니다. 사전등록 문서에서는 경로를 비교
전략(arm), 시도 한 번을 셀(cell)이라고 부릅니다.

| 경로 | 요청한 배포 | 응답한 모델 | 채점 커버리지 | 과제 통과율 |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | 모두 `grok-4-1-fast-reasoning` | 69/72 (95.8%) | 23/24 (95.8%) |
| `router-balanced` | `model-router` | Grok, `gpt-5.4`, `gpt-5.5` | 68/72 (94.4%) | 23/24 (95.8%) |
| `router-quality` | `model-router-quality` | `gpt-5`, `gpt-5.5` | **57/72 (79.2%)** | 19/24 (79.2%) |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` | 67/72 (93.1%) | 22/24 (91.7%) |

채점 커버리지는 72번 시도한 것 중 실제로 채점한 비율이고, 통과율은 과제 24개 중 통과한 비율입니다.
세 번 중 두 번 이상 검사를 통과하면 그 과제를 통과한 것으로 셉니다. 답이 오지 않은 시도는 통과로
치지 않지만, 한 번을 놓쳐도 나머지 두 번을 통과하면 과제는 통과입니다. Cost와 Quality 행에서
두 비율이 똑같이 나온 것은 우연입니다.

## Quality의 채점 커버리지 확인하기 {#quality-15}

실행하기 전에 [사전등록 문서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d-router-modes.md)에
경로마다 채점 커버리지가 90% 이상이어야 한다고 적어 뒀습니다. 네 경로를 합치면 288번 중
261번(90.6%)을 채점했지만, Quality만 따로 보면 79.2%로 이 기준에 못 미쳤습니다.

채점하지 못한 27번 중 7번은 시간 초과였습니다. 나머지 20번은 응답이 왔지만 코드가 한 줄도
없었습니다. 모델이 출력 한도 2,048토큰을 추론에 다 썼기 때문입니다. 이 20건 가운데 15건이 Quality에서
나왔는데 `gpt-5`가 9건, `gpt-5.5`가 6건이었습니다. 나머지 5건은 `gpt-5.6-sol` 직접 호출에서
나왔습니다.

답이 비었는지는 토큰 수로 판단하지 않고 본문을 열어 확인했습니다.
[실험 09](09-live-routing-proof.md)에서 Grok의 출력 토큰이 0으로 기록됐는데도 본문에는 코드가
있었기 때문입니다. 실험 11에서도 Grok은 추론 토큰을 5,400개까지 쓰고도 채점할 수 있는 코드를
돌려줬습니다.

## 요율표에서 빠진 캐시 입력 요율 확인하기 {#grok}

요율표에는 Claude 모델 다섯 종의 요율도 없었지만, Claude가 답한 요청은 한 건도 없었습니다. 비용을 계산하지 못한 답은 모두 Grok에서 나왔습니다. Cost의 답 69건
전부와 Balanced의 답 56건을 `grok-4-1-fast-reasoning`이 보냈고, 이 125건에는 모두 캐시된 입력
토큰이 있었습니다.

[실험 11에 쓴 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/samples/pricing/foundry-ext-router.yaml)에는
Grok의 요율이 100만 토큰당 입력 $0.20, 출력 $0.50으로 적혀 있었지만, 캐시된 입력의 요율은
`cached: null`로 비어 있었습니다. 요율이 없는 토큰이 하나라도 있으면 그 응답의 비용은 계산하지
않도록 해 뒀기 때문에 125건 모두 비용이 나오지 않았습니다.

| 경로 | 비용을 계산하지 못한 시도 | 계산한 비용(반올림) |
| --- | ---: | ---: |
| `router-cost` | 69/72 (95.8%) | 계산한 응답 없음 |
| `router-balanced` | 56/72 (77.8%) | $0.259 (일부만 합산) |
| `router-quality` | 0/72 | $1.791 |
| `direct-premium` | 0/72 | $1.417 |

288번 중 125번(43.4%)의 비용을 알 수 없었으니, 답을 모두 채점했더라도 네 경로의 비용은 비교할 수
없었습니다. 이 125건을 뺀 비용의 합계는 $3.467533이고 예산은 $20.00이었습니다. 사용량에 요율을 곱한
값이라 Azure 청구액은 아니고, 빠진 응답이 있어서 절감률을 계산하는 데도 쓸 수 없습니다.

## 실행 전 예상과 실험 12에서 바꾼 설정 {#12}

실행 전에는 비용이 `Cost ≤ Balanced ≤ Quality ≤ 프리미엄 직접 호출` 순서이고, 통과율은 Quality가
직접 호출에 가장 가까울 거라고 예상했습니다. 실제로는 Quality의 비용이 직접 호출보다 높았고 통과한
과제도 더 적었습니다. 하지만 Quality의 답 15건에 코드가 없었으니, 이 결과로 모델의 순위를 매기지
않고 실행 설정부터 다시 봤습니다.

틀린 예상은 기록에 그대로 남겼고 90% 기준도 바꾸지 않았습니다. 같은 날 이어서 실행한
[실험 12](12-router-modes-measured.md)에서는 Grok의 캐시된 입력에 적용할 요율을 정하고, 추론을 마친
뒤에도 코드를 쓸 수 있게 출력 한도를 네 배로 늘렸습니다.

??? note "실험 11(실행 03D)의 승인 기록과 검증 방법"

    - [사전등록 원본](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/benchmarks/original-coding/prereg-03d-router-modes.md)에
      따라 2026년 8월 6일에 실행했습니다. 실행 번호는 `20260806T023822Z`, 요율표 해시는
      `54b21e48…c4c4b707`입니다. [실험 10](10-measured-ledger.md)에서 빠졌던 라우터의 입력 토큰 추가
      요금(100만 토큰당 $0.14)은 이 v2 요율표에 들어 있습니다. 실험 11에서 빠진 것은 캐시된 입력의
      요율입니다.
    - 운영자가 실행을 승인하고 실행 계획의 해시도 따로 승인한 뒤에 유료 호출을 시작했습니다. API 키
      없이 Microsoft Entra ID로 인증했습니다. `model-router` 배포에는 `routing` 설정이 없어서 기본값인
      Balanced로 동작했습니다. 호출은 과제, 회차, 경로 순으로 했고 네 경로의 순서는 늘 같았습니다.
      생성 설정 중 계획에서 가져온 것은 `max_output_tokens`뿐이고, 모델 API에 난수 시드는 보내지
      않았습니다. 샘플링 온도는 서비스 기본값을 썼고 기록에는 남지 않았습니다.
    - 288번 시도한 결과를 모두 기록했습니다(`partial=false`). 시간 초과(HTTP 408)는 7건, 요청
      제한(HTTP 429)은 0건입니다. 채점은 정해진 테스트로 했고 다른 모델에 맡기지 않았습니다.
      절감률을 내려면 과제 통과율이 60% 이상이어야 하고, 직접 호출보다 낮더라도 차이가
      10퍼센트포인트 이내여야 합니다. 비용을 계산하지 못한 응답은 `cost_usd=null`로 남겼습니다. Cost와
      Balanced에는 이런 응답이 있어서 절감률을 낼 수 없습니다(`savings_claim_allowed=false`).
    - 한 테넌트의 한 리전에서 과제 24개로 얻은 결과입니다(`measured=true`, `evidence_tier=directional`).
      실행 명세와 호출 기록, 답안 원문은 로컬에 보관합니다. 답안은 공개하지 않고, 어느 답안인지
      구분할 수 있게 `output_sha256`만 남겼습니다. 저장한 기록으로
      `cost-router measure replay --run <run-directory>`를 실행하니 원래 요약과 바이트까지
      일치했습니다(`cost_mismatches: []`). 계산이 맞는지 확인하는 절차라서 무효라는 판정은 바뀌지
      않습니다. 검증하는 방법은 [측정 절차와 비교 기준](../manual/measurement-protocol.md)에 있습니다.

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 같은 과제를 출력 한도만 바꿔 두 번 보냅니다. 첫 번째 한도는 실험 11에서 쓴 2,048토큰이고,
두 번째는 실험 12에서 늘린 8,192토큰입니다. Quality에서 답한 GPT 모델은 추론에 쓴 토큰도 이 한도에
들어갑니다. 그래서 추론하다가 한도가 차면 코드 없이 답이 끝나고, `finish_reason`이 `length`로 나옵니다.
실험 11에서는 `finish_reason`을 저장하지 않아서 본문을 열어 보고 빈 답을 찾았습니다.

```python title="samples/foundry/output_limit.py"
--8<-- "samples/foundry/output_limit.py:limit"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/output_limit.py

# 내 Quality 배포를 두 번 호출 (요금 발생)
python samples/foundry/output_limit.py --live
```

```text title="연습용 서버의 출력"
limit 2048
  finish_reason: length
  reasoning:     2048 tokens
  code to grade: no
limit 8192
  finish_reason: stop
  reasoning:     640 tokens
  code to grade: yes

The answers and token counts come from the offline stand-in, not from Azure.
```

내 컴퓨터에서 도는 연습용 서버는 한도가 2,048토큰이면 늘 빈 답을 보내도록 만들어 뒀습니다. 그래서 이
출력은 실험 11의 결과가 아닙니다. 실험 11에서는 Quality의 답 72건 중 57건에 코드가 있었으니, `--live`로
실행하면 두 번 모두 코드를 받을 수도 있습니다. 전체 코드는
[`output_limit.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/output_limit.py)이고,
내 배포로 실행하는 방법은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에 있습니다.
