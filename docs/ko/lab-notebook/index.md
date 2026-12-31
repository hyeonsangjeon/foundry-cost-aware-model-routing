---
hide: [toc]
description: Azure AI Foundry에서 실측한 실험과 오프라인 예제로 계산한 실험을 번호별로 모았습니다. 실험마다 무엇을 실행했고 어떤 결과가 나왔는지 짧게 적었습니다.
---

# 전체 실험 13개 {#experiment-list}

코딩 과제를 어떤 모델에 맡길지 정하는 방법을 실험한 기록입니다. 실험 11부터 13까지는 Azure AI Foundry
Model Router의 세 모드(Cost, Balanced, Quality)와 `gpt-5.6-sol` 직접 호출, 이렇게 네 경로를 비교했습니다.

제목을 누르면 실험 노트가, 파일 이름을 누르면 같은 일을 Foundry API로 구현한 샘플 코드가 열립니다. 샘플을
설치하고 실행하는 방법은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에 있습니다.

비용과 통과율을 나란히 비교한 표는 따로 있습니다. 실험 12는
[과제 24개를 네 경로로 보낸 결과](../manual/routing-measured-results.md)에, 01부터 08까지는
[오프라인 결과](../manual/projection-results.md)에 정리했습니다.

<div class="lab-board" markdown>
<fieldset class="run-filters">
  <legend>근거별로 보기</legend>
  <input type="radio" id="all" name="evidence" checked><label for="all">전체 <b>13</b></label>
  <input type="radio" id="measured" name="evidence"><label for="measured">실측 <b>5</b></label>
  <input type="radio" id="offline" name="evidence"><label for="offline">오프라인 <b>8</b></label>
</fieldset>

<div class="runs runs-measured" markdown>

- **13** [대기 시간을 늘리고 다시 비교하기](13-router-modes-rate-card-gap.md) *비용 일부 누락*{.lab-alert} <small>응답을 더 오래 기다리도록 바꾸고 실험 12를 다시 했습니다. 시간 초과는 11건에서 1건으로 줄었지만, Balanced에서 `gpt-5.6-terra`가 답한 12건은 요율이 없어 비용을 계산하지 못했습니다. [`timeout_and_retry.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/timeout_and_retry.py){.run-code}</small>
- **12** [네 경로의 비용과 통과율 비교하기](12-router-modes-measured.md) *실측* <small>가장 저렴했던 Cost 경로는 과제 24개 중 23개를 통과했고, 받은 답 68건은 모두 Grok이 썼습니다. GPT를 직접 호출한 경로는 24개를 모두 통과했습니다. [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py){.run-code}</small>
- **11** [네 경로를 처음으로 비교하기](11-router-modes-void.md) *무효*{.lab-alert} <small>Quality의 답을 충분히 채점하지 못했습니다. 이와 별개로 288건 중 125건은 요율이 없어 비용을 계산할 수 없었습니다. [`output_limit.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/output_limit.py){.run-code}</small>
- **10** [저장한 호출 기록 검증하기](10-measured-ledger.md) *실측 기록 검증* <small>실험 09와 같은 과제 다섯 개를 네 가지 방식으로 호출한 기록을 원장 파일로 옮기고, Azure를 다시 호출하지 않은 채 검증했습니다. 다시 계산한 비용은 모두 기록과 같았지만 라우터 입력 요금은 빠져 있습니다. [`record_calls.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py){.run-code}</small>
- **09** [Model Router에 요청 다섯 개 보내기](09-live-routing-proof.md) *사용량만 실측* <small>과제 다섯 개를 배포 하나에 보냈더니 `gpt-5.4`가 세 개, Grok이 두 개에 답했습니다. 답이 맞는지는 채점하지 않았습니다. [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py){.run-code}</small>

</div>
<div class="runs runs-offline" markdown>

- **08** [비용과 대기 시간 함께 비교하기](08-arena.md) *오프라인* <small>코드 수정 과제 하나를 네 방식으로 비교했습니다. 통과한 방식 중에서는 저렴한 모델부터 순서대로 시도하는 쪽이 가장 저렴했지만 예상 대기 시간은 가장 길었습니다. [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py){.run-code}</small>
- **07** [한 번만 고르기와 검사 후 고르기 비교하기](07-model-router.md) *오프라인* <small>합성 과제 100개에서 모델을 미리 하나만 골랐을 때는 52개를 통과했고, 후보를 검사한 뒤 골랐을 때는 100개를 모두 통과했습니다. [`pick_once.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/pick_once.py){.run-code}</small>
- **06** [통과하면 바로 멈추기](06-fanout-dial.md) *오프라인* <small>실험 05의 여섯 과제를 다시 실행하면서, 통과한 후보가 나오면 바로 멈추게 했습니다. 시도는 20번에서 13번으로 줄었고 고른 모델은 모두 같았습니다. [`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py){.run-code}</small>
- **05** [후보를 모두 호출하고 비용 비교하기](05-ensemble-fanout.md) *오프라인* <small>여섯 과제에서 모든 후보를 비교했습니다. 후보를 전부 합친 비용은 고른 모델만 더했을 때의 3.74배였습니다. [`call_in_parallel.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/call_in_parallel.py){.run-code}</small>
- **04** [어려운 과제 여섯 개에 라우터 사용하기](04-no-free-lunch.md) *오프라인* <small>어려운 과제마다 가장 비싼 후보만 통과하도록 검사 결과를 정했습니다. 라우터도 매번 그 후보를 골라서 절감액이 없었습니다. [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py){.run-code}</small>
- **03** [비싼 모델 두 개를 빼고 다시 실행하기](03-coverage-cliff.md) *오프라인* <small>실험 01에서 후보만 줄이고 과제 100개를 다시 검사했습니다. 비용은 낮아졌지만 33개는 통과한 모델이 하나도 없었습니다. [`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py){.run-code}</small>
- **02** [과제 다섯 개의 선택 과정 따라가기](02-curated.md) *오프라인* <small>첫 후보가 바로 통과한 과제가 둘, 앞선 후보가 실패해 다음 후보로 넘어간 과제가 둘, 동점이 나온 과제가 하나입니다. 과제마다 그 모델을 고른 과정을 적었습니다. [`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py){.run-code}</small>
- **01** [저렴한 모델부터 시도하기](01-hero.md) *오프라인* <small>과제 유형마다 가장 비싼 후보만 쓰는 방식과 비교했습니다. 두 방식 모두 과제 100개를 통과했고, 고른 모델의 비용은 25.5% 낮았습니다. [`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py){.run-code}</small>

</div>
</div>

<span id="_2"></span>

## 실험을 비교하기 전에 알아 둘 점 {#method}

실측(`measured=true`)은 Azure AI Foundry를 실제로 호출한 기록입니다. 실험 09에서는 과제 다섯 개를
Model Router로 보냈고, 실험 10에서는 같은 과제를 네 가지 방식으로 호출해 저장해 둔 기록을 검증했습니다.
실험 11부터 13까지는 매번 코딩 과제 24개를 경로마다 세 번씩 보냈습니다. 한 환경에서 적은 과제로 얻은
결과라 경향만 볼 수 있습니다. 요율이 없는 응답은 비용을 0으로 치지 않고, 무효로 처리한 실험에서는
절감률을 내지 않습니다.

오프라인 예제(`measured=false`)는 예제용 모델 이름과 미리 정한 검사 결과로 계산합니다. 설정 목록은
`cost-router experiment list`로 볼 수 있습니다. 설정의 `expect`에 기준을 적어 두면 통과율이 너무 낮거나
절감률이 지나치게 높거나 추가 호출이 많을 때 실험이 실패로 끝납니다. 항목별 뜻은
[실험 설정 YAML](../manual/experiments.md)에 있습니다. 설치하지 않고 둘러보려면
[오프라인 데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)를 열면 됩니다.

실행 계획에 나오는 비교 전략(arm)은 같은 과제를 푸는 방식 하나를 가리킵니다. 실험 11부터 13까지의
노트에서는 경로라고 부릅니다. 통과율은 통과한 과제의 비율이고 채점 커버리지는 채점할 수 있었던 시도의
비율이라, 두 값은 분모가 다릅니다. 비율을 계산하는 방법은 [용어집](../manual/glossary.md)에, 비용과
절감률을 계산하는 방법은 [결과를 읽는 기준](../honesty.md)에 정리했습니다.
