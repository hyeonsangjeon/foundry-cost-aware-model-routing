---
hide: [toc]
description: 실험 12에서 요청한 배포와 실제 응답 모델, 비용, 통과한 과제, 채점 커버리지와 시간 초과를 경로별로 비교합니다.
---

# 같은 24문제를 네 경로로 보낸 결과 {#_1}

**Cost는 $0.06에 23문제, GPT 직접 호출은 $1.34에 24문제를 통과했습니다.**
한 문제 차이는 시간 초과 때문에 생겼습니다. 2026년 8월 6일, 한 Azure AI Foundry 환경에서
실험 12를 실행한 뒤 사용량으로 계산한 금액입니다. 다음 실행의 가격을 보장하지 않습니다.

한 문제를 세 번씩, **경로마다 72번** 시도했습니다. 요청한 배포와 응답에 적힌 모델을 비교해 보세요.
시간을 넘긴 요청은 어떤 모델이 처리했는지 알 수 없습니다.

<!-- route-table -->

[실측 대시보드 열기 :material-arrow-right:](/foundry-cost-aware-model-routing/ko/demo/?view=measured){ .md-button .md-button--primary }
[공개 데이터 내려받기](/foundry-cost-aware-model-routing/assets/03d/published.json){ .md-button download="published.json" }

## 모드에 따라 무엇이 달라졌나 {#1-arm-cost-per-pass}

세 가지 Model Router 배포는 각각 요청마다 모델 하나를 골랐습니다. 직접 호출은 그 단계를
건너뛰었습니다. 채점에서 떨어졌다고 더 강한 모델에 다시 맡긴 실험은 아닙니다.

- **Cost**에서 모델을 확인한 응답 68건은 모두 `grok-4-1-fast-reasoning`이었습니다.
  반올림 전 금액으로 계산하면 **직접 호출보다 비용이 95.2% 낮았습니다.** 다음에도 같은 모델을 고른다는 뜻은 아닙니다.
- **Balanced**는 Grok과 GPT 두 종류를 섞어 썼습니다. [실험 13](../lab-notebook/13-router-modes-rate-card-gap.md)에서는 같은 배포에 요청했는데도 모델 구성이 달라졌고 12건은 가격을 매길 수 없었습니다.
- **Quality**에서는 GPT 계열만 답했습니다. 직접 호출보다 비용이 높았지만 더 많은 문제를 풀지는 못했습니다. 라우터를 거치면 모델 요금 외에 라우터 입력 요금이 붙습니다.

=== "비용"

    ![Cost $0.06, Balanced $0.31, 직접 호출 $1.34, Quality $1.56. 한 문제를 통과하는 데 든 비용도 Cost가 가장 낮았습니다.](/foundry-cost-aware-model-routing/assets/03d/arm-cost-comparison.svg)

=== "응답 모델"

    ![Cost는 Grok, Balanced는 Grok과 GPT, Quality는 GPT-5와 GPT-5.5, 직접 호출은 GPT-5.6-sol이 답했습니다.](/foundry-cost-aware-model-routing/assets/03d/backend-distribution.svg)

=== "비용과 통과율"

    ![라우터 세 모드는 모두 24문제 중 23개, 직접 호출은 24개를 통과했습니다. 세로축은 차이를 확대해서 보여 줍니다.](/foundry-cost-aware-model-routing/assets/03d/cost-vs-quality-scatter.svg)

## 23/24와 68/72는 왜 다를까? {#4-11}

**과제 통과율**은 세 번 중 두 번 이상 성공한 문제를 셉니다. **채점 커버리지**는 채점할 수 있는
답이 도착한 횟수를 셉니다. Cost에서는 `toll-schedule` 세 번, `weekday-label` 한 번이
시간을 넘겼습니다. 답 네 건을 못 받았지만 통과하지 못한 문제는 하나입니다.
**4.17퍼센트포인트** 차이만으로는 도착한 코드의 품질이 더 낮았다고 할 수 없습니다.

전체 288번 중 **277번**을 채점했습니다(96.18%). 그중 검사를 통과한 답은 **274/277**입니다.
공개 파일의 `result.coverage`는 이 세 번째 비율입니다. [용어집에서 분모 비교하기](glossary.md).

??? info "응답 시간과 문제당 비용, 시간 초과 11건"

    | 비교 전략 | 응답 시간 중앙값 | 통과한 문제당 비용 | 시간 초과 |
    | --- | ---: | ---: | ---: |
    | `router-cost` | 16.2초 | $0.0028 | 4 |
    | `router-balanced` | 12.4초 | $0.0133 | 3 |
    | `router-quality` | 12.0초 | $0.0678 | 4 |
    | `direct-premium` | 4.2초 | $0.0559 | 0 |

    시간 초과(HTTP 408)는 모두 라우터에서 나왔습니다. `toll-schedule` 7건,
    `dedupe-stable` 3건, `weekday-label` 1건입니다. 응답 읽기 한도는 90초였습니다.
    전체 한도 120초는 계획에만 기록했고 실제로 적용하지는 않았습니다. HTTP 429는 없었습니다.
    [제한 시간을 바꾼 근거](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md).

??? info "출처와 공개 기준, 비용 계산법"

    [실행 전에 정한 계획](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)에 따라
    네 경로 모두 채점 커버리지 90% 이상, 과제 통과율 60% 이상, 직접 호출 대비 통과율 하락
    10퍼센트포인트 이내의 기준을 지켰습니다. **예산 $20 중 산정한 비용은 $3.27**입니다.
    빠진 요율은 없습니다. 사용량에 `composite-rate-card-v2`를 적용한 값이지 청구서와 대조한 금액은 아닙니다.

    `measured=true`, `evidence_tier=directional`, `partial=false`입니다. 보관한 기록을
    재생해 같은 요약을 바이트 단위로 확인했습니다. 공개 자료에는 집계와 시간 초과 내역만
    담고 원본 프롬프트와 답변, 비공개 단가는 싣지 않았습니다. 위 표와 그래프 세 개는 이 자료에서 만들었습니다.

    공개 파일의 `savings_pct` **95.8%**는 직접 호출이 아니라 **Quality**와 Cost를
    비교한 값입니다. [절감률을 인용할 때의 기준](../honesty.md)을 확인하세요.

[무효였던 첫 실험에서 무엇을 고쳤는지](../lab-notebook/12-router-modes-measured.md),
[캐시 토큰에서 무엇을 발견했는지](prompt-cache-observed.md)도 읽어 보세요.
