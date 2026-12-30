---
hide: [toc]
description: 실험 13개를 Foundry 실측과 오프라인 예제로 나눠 사용한 모델, 선택 방식, 결과와 한계를 확인합니다.
---

# 전체 실험 13개 {#experiment-list}

질문을 누르면 실험 노트가 열립니다. 숫자를 나란히 보려면
[Foundry 실측 비교표](../manual/routing-measured-results.md)나 [오프라인 결과표](../manual/projection-results.md)를 보세요.

<div class="lab-board" markdown>
<fieldset class="run-filters">
  <legend>근거별로 보기</legend>
  <input type="radio" id="all" name="evidence" checked><label for="all">전체 <b>13</b></label>
  <input type="radio" id="measured" name="evidence"><label for="measured">실측 <b>5</b></label>
  <input type="radio" id="offline" name="evidence"><label for="offline">오프라인 <b>8</b></label>
</fieldset>

<div class="runs runs-measured" markdown>

- **13** [대기 시간을 늘리면 어떻게 될까?](13-router-modes-rate-card-gap.md) *일부 가격 누락*{.lab-alert} <small>시간 초과가 11건에서 1건으로 줄었습니다. Balanced에서 `gpt-5.6-terra`가 답한 12건은 가격을 매길 수 없었습니다.</small>
- **12** [24문제를 가장 싸게 푼 경로는?](12-router-modes-measured.md) *실측* <small>Cost에서 받은 답 68건은 모두 Grok이 썼습니다. 통과한 과제는 23개, GPT 직접 호출은 24개였습니다.</small>
- **11** [돈을 쓰고도 왜 결과를 버렸을까?](11-router-modes-void.md) *무효*{.lab-alert} <small>Quality는 채점 기준에 못 미쳤고, 별도로 전체 288건 중 125건의 가격이 빠졌습니다.</small>
- **10** [Azure를 다시 부르지 않고 검증할 수 있을까?](10-measured-ledger.md) *실측 기록 검증* <small>09의 다섯 기록이 그대로인지 확인했습니다. 가격이 정확하다는 뜻은 아닙니다.</small>
- **09** [한 배포 뒤에서 실제로 누가 답했을까?](09-live-routing-proof.md) *사용량 실측* <small>`gpt-5.4`가 세 번, Grok이 두 번 답했습니다. 정답 여부는 채점하지 않았습니다.</small>

</div>
<div class="runs runs-offline" markdown>

- **08** [가장 오래 기다린 경로는?](08-arena.md) *오프라인* <small>순서대로 재시도한 경로가 통과한 답 중 가장 저렴했지만 예상 대기 시간은 가장 길었습니다.</small>
- **07** [먼저 고를까, 검사하고 고를까?](07-model-router.md) *오프라인* <small>합성 과제 100개에서 모델을 미리 하나만 고르면 52개, 후보를 검사한 뒤 고르면 100개를 통과했습니다.</small>
- **06** [후보를 덜 시도해도 될까?](06-fanout-dial.md) *오프라인* <small>처음 통과한 후보에서 멈추자 시도가 20번에서 13번으로 줄었습니다. 여섯 과제 모두 선택은 같았습니다.</small>
- **05** [후보를 전부 비교하면 얼마일까?](05-ensemble-fanout.md) *오프라인* <small>모든 후보의 비용은 채택한 답만 계산했을 때의 3.74배였습니다.</small>
- **04** [한 푼도 아낄 수 없는 경우는?](04-no-free-lunch.md) *오프라인* <small>어려운 여섯 문제는 가장 비싼 후보만 통과했습니다.</small>
- **03** [비싼 후보를 아예 빼면?](03-coverage-cliff.md) *오프라인* <small>마지막 후보를 빼자 100문제 중 33개는 통과할 답이 없어졌습니다.</small>
- **02** [왜 이 모델에서 멈췄을까?](02-curated.md) *오프라인* <small>첫 시도에 통과한 경우, 다시 시도한 경우, 동점을 가린 경우를 다섯 과제에서 따라갑니다.</small>
- **01** [모든 문제에 가장 비싼 모델이 필요할까?](01-hero.md) *오프라인* <small>싼 후보부터 시작해 100문제를 모두 풀고 채택한 답의 비용을 25.5% 줄였습니다.</small>

</div>
</div>

<span id="_2"></span>

## 비교할 때 확인할 것 {#method}

**Foundry 실측**(`measured=true`)은 한 환경에서 관측한 기록입니다. 09에서 프롬프트 다섯 개를 보내고
10에서 같은 기록을 검증했습니다. 11부터 13까지는 매번 코딩 과제 24개를 경로별로 세 번씩 실행했습니다.
경향만 보여 주는 작은 표본입니다. 빠진 가격은 0원이 아니고, 무효인 실험으로는 절감률을 주장할 수 없습니다.

**오프라인 예제**(`measured=false`)는 예시 모델과 고정된 검사 결과를 씁니다.
`cost-router experiment list`로 설정 목록을 확인하세요. `expect`는 통과율이 너무 낮거나
절감률이 비정상적으로 높거나 추가 호출이 과하면 실패로 판정할 수 있습니다.
[판정 기준 읽기](../manual/experiments.md) 또는 [오프라인 데모 열기](/foundry-cost-aware-model-routing/ko/demo/?run=1).

**같은 기준으로 비교하세요.** 비교 전략(arm)은 같은 문제를 푸는 한 가지 방식입니다.
통과율은 과제를, 채점 커버리지는 시도 횟수를 셉니다.
비율을 인용하기 전에는 [용어집](../manual/glossary.md)과 [비용 계산 기준](../honesty.md)을 확인하세요.
