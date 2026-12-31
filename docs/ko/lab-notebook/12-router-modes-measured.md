# 12 네 경로의 비용과 통과율 비교하기 {#12}

[실험 11](11-router-modes-void.md)은 두 가지 이유로 무효가 됐습니다. 출력 한도가 작아 Quality의 답을
충분히 채점하지 못했고, Grok의 캐시된 입력에 적용할 요율이 없어 비용도 비교할 수 없었습니다. 그래서
출력 한도를 늘리고 빠진 요율을 채운 다음, 같은 날인 2026년 8월 6일에 같은 과제를 네 경로(Cost,
Balanced, Quality, 직접 호출)로 다시 보냈습니다. 경로마다 채점 커버리지가 90% 이상이어야 한다는 기준은
그대로 뒀습니다. 실험 12에서는 네 경로가 모두 이 기준을 넘었고, 모든 응답의 비용을 계산할 수
있었습니다. 비용은 Cost가 가장 낮았지만 시간 초과로 과제 하나를 놓쳤습니다.

## 답한 모델과 시간 초과 건수

[파이썬 과제 24개](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/tasks.jsonl)를
세 번씩 보내 경로마다 72번 시도했습니다. 세 번 중 두 번 이상 검사를 통과하면 그 과제를 통과한 것으로
셉니다. 예를 들어 `weekday-label`은 숫자를 받아 요일을 돌려주는 함수가 여러 개의 `if` 문 대신 표를
쓰도록 고치는 과제입니다. `model-router-cost`로 보냈더니 두 번은 Grok이 검사를 통과하는 코드를
돌려줬고 세 번째는 시간이 초과됐습니다. 두 번을 통과했으니 이 과제는 통과입니다.

아래 표의 모델은 응답에 적힌 이름으로 셌습니다. 시간이 초과된 요청은 응답이 없어서 어떤 모델이
맡았는지 알 수 없습니다.

| 경로 | 요청한 배포 | 응답한 모델과 건수 | 시간 초과 |
| --- | --- | --- | ---: |
| Cost | `model-router-cost` | `grok-4-1-fast-reasoning` 68건 | 4건 |
| Balanced | `model-router` | Grok 57건, `gpt-5.4` 9건, `gpt-5.5` 3건 | 3건 |
| Quality | `model-router-quality` | `gpt-5` 39건, `gpt-5.5` 29건 | 4건 |
| 직접 호출 | `gpt-5.6-sol` | `gpt-5.6-sol` 72건 | 0건 |

## 캐시 입력 요율 추가하고 출력 한도 늘리기 {#11}

먼저 캐시된 입력의 요율을 채웠습니다. 실험 11에서는 Grok이 답한 125건에 캐시된 입력이 있었는데
요율표에 그 요율이 없었습니다. 8월 6일에 실험 11을 마치고 Azure 소매 가격표를 조회해 보니 Grok에는
캐시 할인 항목이 따로 없었습니다. 그래서 `grok-4-1-fast.cached`에 일반 입력과 같은 100만 토큰당
$0.20을 적용했습니다. 실험 12에서도 Grok이 Cost의 68건 전부와 Balanced의 57건, 합쳐서 125건에
답했습니다. 이 응답의 비용은 모두 계산할 수 있었고, 비용을 계산하지 못한 시도의 비율은 실험 11의
43.4%에서 0%로 줄었습니다.

출력 한도도 늘렸습니다. 실험 11의 Quality에서는 모델이 한도를 추론에 다 써서 코드가 없는 답이 15건
나왔습니다. 실험 12에서는 `max_output_tokens`를 2,048에서 8,192로 올렸고, 도착한 답을 모두 채점할 수
있었습니다.

| 채점 커버리지 | 실험 11 (무효) | 실험 12 |
| --- | ---: | ---: |
| Quality | 57/72 (79.2%) | 68/72 (94.4%) |
| 네 경로 전체 | 261/288 (90.6%) | 277/288 (96.18%) |

두 가지 변경은 실험 12를 실행하기 전에 함께 사전등록했습니다. 채운 요율로 실험 11의 비용을 다시
계산하지는 않았고, 채점 커버리지를 낼 때는 시간 초과도 분모에 그대로 넣었습니다.

## 직접 호출과 비교한 비용과 통과율

비용은 한 테넌트에서 측정한 사용량과 실행 전에 정해 둔 요율로 계산했고, Azure 청구액은 아닙니다.
Grok이 답한 요청은 [답의 토큰 수가 기록에서 빠져 있어서](09-live-routing-proof.md#0) 계산한 비용이 실제보다 조금 낮습니다.
Cost는 $0.064867, 직접 호출은 $1.340535로 Cost가 95.2% 낮았습니다. 대신 통과한 과제는 하나 적었습니다.
통과율은 라우터의 세 모드가 각각 23/24(95.8%), 직접 호출이 24/24(100%)였습니다. 차이는
4.17퍼센트포인트로 허용 범위인 10퍼센트포인트 안에 들었고, 네 경로 모두 최소 통과율 60%를 넘었습니다.

Cost와 Balanced는 요금 구간이 겹칠 때 통행료를 계산하는 `toll-schedule`을 놓쳤습니다. Quality는
순서를 유지하면서 중복을 없애는 함수를 리팩터링하는 `dedupe-stable`을 놓쳤습니다. 어느 쪽이든 세 번 다
답이 제때 오지 않아서 놓친 것이라, 코드 품질은 비교하지 못했습니다.

네 경로의 비용과 통과한 과제당 비용은
[과제 24개를 네 경로로 보낸 결과](../manual/routing-measured-results.md)에 표와 차트로 정리했습니다.
[실측 데모](/foundry-cost-aware-model-routing/ko/demo/?view=measured)에서는 Azure를 호출하지 않고
실험 12의 기록을 볼 수 있습니다.

??? note "비용과 절감률, 비율을 계산한 방법"

    - 라우터를 거친 요청은 [v2 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)에
      따라 답한 모델의 요금에 입력 100만 토큰당 $0.14를 더해 계산했습니다. 직접 호출에는 이 요금이
      없습니다. Grok의 출력과 추론 요율은 100만 토큰당 $0.50입니다. `gpt-5.4`, `gpt-5.5`,
      `gpt-5.6-sol`은 입력 길이에 따라 요율이 다른데, 응답만 봐서는 어느 구간인지 알 수 없어 긴 입력에
      적용하는 높은 요율을 썼습니다. 그래서 입력이 짧은 요청은 실제보다 비용이 높게 계산됐을 수
      있습니다. 네 경로의 비용을 합하면 $3.269553이고 예산은 $20.00이었습니다.
    - Grok의 답이 실제로 몇 토큰이었는지는 기록에 없어서 알 수 없습니다. 답의 길이가 `gpt-5.6-sol`과
      비슷했다고 보면 Cost와 Balanced에 각각 $0.004 정도를 더해야 합니다. 그러면 Cost는 약 $0.069가
      되고, 직접 호출과의 비용 차이는 95.2%에서 94.8%로 줄어듭니다.
    - 비용은 `router-cost`($0.064867), `router-balanced`($0.305492), `direct-premium`($1.340535),
      `router-quality`($1.558659) 순으로 낮았습니다. 실험 12를 사전등록하면서 고쳐 적은 예상과 같은
      순서입니다. 통과한 과제당 비용은 같은 순서로 $0.00282, $0.01328, $0.05586, $0.06777입니다.
      Quality의 추론 토큰은 63,337개로 직접 호출의 17,170개보다 많아서, 두 경로의 비용 차이를 라우터
      추가 요금만으로는 설명할 수 없습니다.
    - 절감률은 비교 대상에 따라 두 가지입니다. 본문의 95.2%는 Cost를 직접 호출과 비교한 값입니다.
      [공개 집계 파일](/foundry-cost-aware-model-routing/assets/03d/published.json)의 `savings_pct=95.8`은
      비용을 모두 계산한 경로 중 가장 저렴한 Cost를 가장 비싼 Quality와 비교한 값입니다. 둘 다 센트
      단위로 반올림하기 전의 비용으로 계산했습니다. 라우터 세 모드의 통과율도 95.8%지만 절감률
      95.8%와는 관계없는 숫자입니다.
    - 비율마다 분모가 다릅니다. 공개 파일의 `grading`은 계획한 288번 중 채점한 277번의 비율이고,
      `coverage`는 채점한 277번 중 통과한 274번의 비율입니다. [통과율](../manual/glossary.md)은 경로마다
      과제 24개를 분모로 씁니다. 경로별 채점 커버리지는 Cost 68/72, Balanced 69/72, Quality 68/72,
      직접 호출 72/72입니다.

??? note "실험 12(실행 03D-2)에서 유지한 조건과 검증 방법"

    설정이 바뀌어서 [사전등록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)을
    다시 하고 실행 계획도 다시 승인받았습니다(`plan_hash sha256:d640dc07…91d2921e`). 2026년 8월 6일에
    실행했고 실행 번호는 `20260806T075344Z`입니다. 과제 24개와 네 경로, 세 번 반복, 테스트로 채점하는 방식,
    판정 기준, 예산은 실험 11과 같습니다. 288번 시도한 결과를 모두 기록했고(`partial=false`) 요청
    제한(HTTP 429)은 없었습니다.

    API 키 없이 Microsoft Entra ID로 인증하고 과제, 회차, 경로 순으로 호출했습니다. 생성 설정 중 계획에서
    가져온 것은 `max_output_tokens`뿐이고, 모델 API에 난수 시드는 보내지 않았습니다. 샘플링 온도는 서비스
    기본값을 썼고 기록에는 남지 않았습니다. 한 테넌트의 한 리전에서 한 번 측정한 결과입니다(`measured=true`,
    `evidence_tier=directional`).
    [과제 구성 설명](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)에
    인용한 평가 지침은 통계적으로 더 믿을 만한 결과를 얻으려면 프롬프트를 100개 이상 쓰라고 권합니다.
    같은 과제 24개를 반복해서 보낸 것이라 서로 다른 과제 288개를 푼 결과로 볼 수는 없습니다.

    답한 모델과 시간 초과 내역은 공개 파일의 `result.backends`와 `result.failures_detail`에 있습니다. 실행
    명세와 호출 기록, 답안은 로컬에 보관합니다. 저장한 기록으로
    `cost-router measure replay --run <run-directory>`를 실행하니 원래 요약과 바이트까지
    일치했습니다(`cost_mismatches: []`). [프롬프트 캐시 분석](../manual/prompt-cache-observed.md)은 실험이 끝난
    뒤 저장한 기록만 다시 읽어 정리한 것이라 실험 12의 사전등록에는 없는 항목입니다.

## 시간 초과 11건 확인하기 {#11-90}

클라이언트는 응답을 읽을 때 90초까지만 기다렸습니다. 시간 초과(HTTP 408) 11건은 모두 이 제한에 걸려
90.0~90.7초에 끝났습니다. 과제별로는 `toll-schedule`이 7건(그중 1건은 Quality), `dedupe-stable`이 3건,
`weekday-label`이 1건입니다. 답이 온 요청 중에서는 Grok이 81.8초로 가장 오래 걸렸고, 응답 시간의
99백분위는 74.8초였습니다. 직접 호출은 가장 늦은 답도 33.5초 안에 왔습니다.

실험 12를 마치고 쓴 [시간 제한 변경 제안서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)에는
출력 한도를 다시 줄이는 대신 읽기 제한을 두 배로 늘리자고 적었습니다. 한도를 줄이면 실험 11처럼 코드
없는 답이 나올 수 있기 때문입니다. 전체 제한 시간도 120초에서 240초로 늘리자고 했습니다. 다만 이 값은
계획에 기록만 할 뿐 클라이언트가 실제로 적용하지는 않습니다.

## Foundry API로 구현하기 {#foundry-api}

실험 12와 같은 비교를 과제 몇 개로 줄여서 해 보는 샘플입니다. 과제마다 아래 배포 네 개에 차례로 요청을
보내고, 돌아온 코드를 테스트로 채점해 통과한 과제 수와 비용을 표로 보여 줍니다.

```python title="samples/foundry/compare_routes.py"
--8<-- "samples/foundry/compare_routes.py:routes"
```

??? example "요청을 보내고 채점하는 코드"
    ```python title="samples/foundry/compare_routes.py"
    --8<-- "samples/foundry/compare_routes.py:loop"
    ```

```bash
# 연습용 서버로 무료 실행 (과제 두 개를 세 번씩)
python samples/foundry/compare_routes.py --tasks 2 --repeats 3

# 내 Azure 배포를 24번 호출 (요금 발생)
python samples/foundry/compare_routes.py --tasks 2 --repeats 3 --live
```

```text title="연습용 서버의 출력"
route            tasks passed  graded  cost       models that answered
router-cost      2/2           6/6     $0.002396  grok-4-1-fast-reasoning 6
router-balanced  2/2           6/6     $0.002396  grok-4-1-fast-reasoning 6
router-quality   2/2           6/6     $0.118838  gpt-5-2025-08-07 3, gpt-5.5-2026-04-24 3
direct-premium   2/2           6/6     $0.195720  gpt-5.6-sol 6

The answers and token counts come from the offline stand-in, not from Azure.
```

이 표는 실험 12의 결과가 아닙니다. 내 컴퓨터에서 도는 연습용 서버는 답한 모델의 이름만 실험 12에서
가져오고, 답과 토큰 수는 예시로 채웁니다. 그래서 여기 나온 비용이나 통과한 과제 수로 경로를 비교할 수는
없습니다.

`--tasks 24 --repeats 3`으로 실행하면 실험 12처럼 288번 시도합니다. 응답은 실험 12의 90초보다 긴
180초까지 기다립니다. 이 샘플은 예산을 제한하지 않고 호출 기록도 남기지 않습니다. 요금을 내고 비교할 때는
네 경로가 적힌 [`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml)을
복사해서 [실행 계획](../manual/run-plan.md)을 만들고, 승인을 받은 뒤에 실행하세요. 이 샘플의 전체 코드는
[`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py)에,
나머지 샘플은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에 있습니다.

[실험 13](13-router-modes-rate-card-gap.md)은 시간 제한 변경 제안서에 적은 대로 대기 시간을 늘리고, 사전등록과
계획 승인을 다시 거쳐 8월 14일에 실행했습니다.
