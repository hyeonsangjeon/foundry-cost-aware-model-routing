---
hide: [toc]
description: 실험 12에서 코딩 과제 24개를 네 경로로 보낸 결과입니다. 경로마다 요청한 배포와 답한 모델, 비용, 통과한 과제, 채점 커버리지, 시간 초과를 비교했습니다.
---

# 과제 24개를 네 경로로 보낸 결과 {#_1}

2026년 8월 6일 실험 12에서 코딩 과제 24개를 Model Router의 세 모드(Cost, Balanced, Quality)와
GPT 직접 호출로 보내 비교했습니다. Cost는 $0.06에 과제 23개를, 직접 호출은 $1.34에 24개를
통과했습니다. 과제 하나 차이는 시간 초과 때문에 생겼습니다. 비용은 사용량에 요율을 곱해 계산했고,
Azure 청구서와 대조하지는 않았습니다. 한 Azure AI Foundry 환경에서 한 번 실행한 결과라서, 다시
실행하면 답하는 모델도 비용도 달라질 수 있습니다.

과제 하나를 세 번씩 보내서 경로마다 72번 시도했습니다. 표에는 요청한 배포와 실제로 답한 모델이 함께
나옵니다. 시간이 초과된 요청은 응답이 없어서 어떤 모델이 맡았는지 알 수 없습니다.

<!-- route-table -->

[실측 대시보드 열기 :material-arrow-right:](/foundry-cost-aware-model-routing/ko/demo/?view=measured){ .md-button .md-button--primary }
[공개 데이터 내려받기](/foundry-cost-aware-model-routing/assets/03d/published.json){ .md-button download="published.json" }

## 경로마다 답한 모델과 비용 {#1-arm-cost-per-pass}

Model Router 배포 세 개는 요청마다 모델을 하나씩 골랐고, 직접 호출에는 이 단계가 없었습니다.
검사를 통과하지 못한 답을 더 강한 모델에 다시 맡기지는 않았습니다.

- Cost에서는 응답 68건을 모두 `grok-4-1-fast-reasoning`이 보냈습니다. 비용은 직접 호출보다 95.2%
  낮았는데, 반올림하기 전의 값으로 계산한 비율입니다. [Grok이 쓴 답의 토큰이 기록에서 빠져 있어](../lab-notebook/09-live-routing-proof.md#0),
  Cost와 Balanced에 실제로 든 비용은 표에 나온 값보다 조금 높습니다.
- Balanced에서는 Grok과 GPT 모델 두 종류가 나눠 답했습니다. [실험 13](../lab-notebook/13-router-modes-rate-card-gap.md)에서는 같은 배포로 보냈는데도 답한 모델이 달라졌고, 12건은 요율이 없어 비용을 계산하지 못했습니다.
- Quality에서는 GPT 계열만 답했습니다. 비용은 직접 호출보다 높았는데 통과한 과제는 하나 적었습니다. 라우터를 거친 요청에는 답한 모델의 요금에 라우터의 입력 토큰 추가 요금이 붙습니다.

=== "비용"

    ![Cost $0.06, Balanced $0.31, 직접 호출 $1.34, Quality $1.56. 통과한 과제당 비용도 Cost가 가장 낮았습니다.](/foundry-cost-aware-model-routing/assets/03d/arm-cost-comparison.svg)

=== "응답 모델"

    ![Cost에서는 Grok, Balanced에서는 Grok과 GPT, Quality에서는 GPT-5와 GPT-5.5, 직접 호출에서는 GPT-5.6-sol이 답했습니다.](/foundry-cost-aware-model-routing/assets/03d/backend-distribution.svg)

=== "비용과 통과율"

    ![라우터의 세 모드는 과제 24개 중 23개, 직접 호출은 24개를 통과했습니다. 차이가 보이도록 세로축을 확대했습니다.](/foundry-cost-aware-model-routing/assets/03d/cost-vs-quality-scatter.svg)

## 통과율과 채점 커버리지의 차이 {#4-11}

Cost의 통과율은 23/24이고 채점 커버리지는 68/72입니다. 통과율은 세 번 중 두 번 이상 검사를 통과한
과제를 세고, 채점 커버리지는 채점할 답이 도착한 시도를 셉니다. Cost에서는 `toll-schedule` 세 번과
`weekday-label` 한 번이 시간 초과로 끝나 답 네 건을 받지 못했습니다. 그런데 `weekday-label`은 나머지
두 번을 통과했기 때문에, 놓친 과제는 `toll-schedule` 하나입니다. 직접 호출과의 통과율 차이는
4.17퍼센트포인트인데, 이것만 보고 도착한 코드의 품질이 낮았다고 할 수는 없습니다.

네 경로를 합치면 288번 중 277번(96.18%)을 채점했고, 채점한 답 중 274건이 검사를 통과했습니다.
공개 파일의 `result.coverage`에는 이 274/277이 들어 있습니다. 세 비율의 분모가 어떻게 다른지는
[용어집](glossary.md)에 정리했습니다.

??? info "응답 시간과 통과한 과제당 비용, 시간 초과 11건"

    | 경로 | 응답 시간 중앙값 | 통과한 과제당 비용 | 시간 초과 |
    | --- | ---: | ---: | ---: |
    | `router-cost` | 16.2초 | $0.0028 | 4 |
    | `router-balanced` | 12.4초 | $0.0133 | 3 |
    | `router-quality` | 12.0초 | $0.0678 | 4 |
    | `direct-premium` | 4.2초 | $0.0559 | 0 |

    클라이언트는 응답을 읽을 때 90초까지만 기다렸습니다. 이 제한에 걸린 11건(HTTP 408)은 모두
    라우터를 거친 요청이고, 과제별로는 `toll-schedule` 7건, `dedupe-stable` 3건, `weekday-label`
    1건입니다. 계획에는 전체 제한 120초도 적었지만 기록만 하고 적용하지는 않았습니다. 요청
    제한(HTTP 429)은 없었습니다. 실험 13에서 읽기 제한을 늘린 근거는
    [시간 제한 변경 제안서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)에 있습니다.

??? info "사전등록한 기준과 비용 계산, 공개 범위"

    실행 전에 [사전등록 문서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)에
    기준을 적어 뒀습니다. 경로마다 채점 커버리지는 90% 이상, 과제 통과율은 60% 이상이어야 하고, 통과율이
    직접 호출보다 10퍼센트포인트 넘게 낮아서는 안 됩니다. 네 경로 모두 이 기준을 충족했습니다. 요율이 빠진
    모델은 없었고, `composite-rate-card-v2`의 요율로 계산한 비용의 합계는 $3.27로 예산 $20 안에
    들었습니다.

    계획한 288번의 결과를 모두 기록한 실측이지만(`measured=true`, `partial=false`), 한 환경에서 과제
    24개만 실행해서 경향만 볼 수 있습니다(`evidence_tier=directional`). 저장한 기록을 재생하니 원래 요약과
    바이트까지 일치했습니다. 공개 파일에는 집계와 시간 초과 내역만 담고 원본 프롬프트와 답변, 요율은
    싣지 않았습니다. 이 페이지의 경로별 표와 차트 세 개는 공개 파일로 만들었습니다.

    공개 파일의 `savings_pct` 95.8%는 Cost를 Quality와 비교한 절감률입니다. 위에 적은 95.2%는 직접
    호출과 비교한 값입니다. 라우터 세 모드의 통과율(23/24)도 95.8%지만 절감률과는 관계가 없습니다.
    절감률을 인용할 때 함께 적을 내용은 [결과를 읽는 기준](../honesty.md)에 정리했습니다.

## Foundry API로 구현하기 {#foundry-api}

네 경로로 요청을 보내고 통과한 과제를 세는 코드입니다. 실험 12와 같은 순서로 과제 하나를 네 경로에
한 번씩 보내고, 정한 횟수만큼 되풀이한 뒤 다음 과제로 넘어갑니다. 시도한 횟수의 절반을 넘게 통과해야 그
과제를 통과한 것으로 셉니다. 세 번 보냈다면 두 번은 통과해야 하고, 시간이 초과된 시도는 통과로 세지 않습니다.

```python title="samples/foundry/compare_routes.py"
--8<-- "samples/foundry/compare_routes.py:loop"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/compare_routes.py --tasks 2 --repeats 3
```

이 명령을 실행하면 내 컴퓨터에서 도는 연습용 서버가 Azure 대신 답합니다. 이 서버는 어느 경로로 보내든 정답
코드를 돌려주고 토큰 수도 지어냅니다. 그래서 아래에 나온 통과한 과제 수와 비용은 **실험 12의 결과가 아닙니다**.

```text title="연습용 서버의 출력"
route            tasks passed  graded  cost       models that answered
router-cost      2/2           6/6     $0.002396  grok-4-1-fast-reasoning 6
router-balanced  2/2           6/6     $0.002396  grok-4-1-fast-reasoning 6
router-quality   2/2           6/6     $0.118838  gpt-5-2025-08-07 3, gpt-5.5-2026-04-24 3
direct-premium   2/2           6/6     $0.195720  gpt-5.6-sol 6

The answers and token counts come from the offline stand-in, not from Azure.
```

`tasks passed`는 위에서 설명한 통과율이고 `graded`는 채점 커버리지입니다. 요율이 없는 응답이 하나라도
있으면 `cost`에는 일부만 더한 값 대신 `no rate`가 나옵니다.

이 샘플에는 예산 한도가 없고 결과도 저장하지 않으므로, 유료로 비교할 때는 [실행 계획](run-plan.md)을 먼저
검토하고 `cost-router benchmark run`을 씁니다. 전체 코드는 GitHub의
[`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py)에
있고, 설치 방법과 다른 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에 모아 뒀습니다.

실험 11이 무효가 된 뒤 무엇을 고쳤는지는 [실험 12의 기록](../lab-notebook/12-router-modes-measured.md)에,
저장한 응답에서 캐시된 토큰을 따로 살펴본 결과는 [프롬프트 캐시 분석](prompt-cache-observed.md)에 있습니다.
