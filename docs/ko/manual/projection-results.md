# 오프라인 결과

실험 01에서 합성 과제 100개를 기본 정책으로 재생했더니 모두 통과했습니다. 과제마다 고른 모델의
비용만 더하면 $1.66으로, 과제마다 가장 비싼 후보를 쓸 때의 $2.23보다 25.5% 낮습니다. 그런데 실패했거나
고르지 않은 후보까지 넣어 시도 254번의 비용을 모두 더하면 $3.36으로, $2.23보다 높습니다. 그래서 아래
표에는 두 비용을 함께 적었습니다.

## 실험 01–08 { #results }

모델 이름과 요율은 예제용이고 실제 모델은 호출하지 않았습니다(`measured=false`). 같은 입력으로
실행하면 같은 값이 나옵니다. 각 행의 링크를 누르면 실험 기록을 볼 수 있습니다.

화살표 왼쪽이 비교 기준이고 오른쪽이 비교한 방식입니다. '가장 비싼 후보만'은 과제 유형마다 마지막
후보만 쓰는 방식입니다. 마지막 열은 오른쪽 방식에서 실패했거나 고르지 않은 시도까지 모두 더한 값이고,
고른 모델의 비용도 여기에 이미 들어 있습니다. 절감률은 반올림하기 전의 비용으로 계산했습니다.

| 비교한 방식 | 통과한 과제 | 고른 모델의 비용 | 전체 시도의 횟수와 비용 |
| --- | --- | --- | --- |
| [01 가장 비싼 후보만 → 기본 정책](../lab-notebook/01-hero.md) | 둘 다 100/100 | $2.23 → $1.66 (−25.5%) | 254번, $3.36 |
| [02 가장 비싼 후보만 → 기본 정책, 예제 5개](../lab-notebook/02-curated.md) | 둘 다 5/5 | $0.13 → $0.06 (−56.7%) | 11번, $0.21 |
| [03 기본 정책 → 후보를 줄인 정책](../lab-notebook/03-coverage-cliff.md) | 100/100 → **67/100** | $1.66 → $0.73 | 206번, $1.24 |
| [04 가장 비싼 후보만 → 모두 비교, 마지막 후보만 통과](../lab-notebook/04-no-free-lunch.md) | 둘 다 6/6 | $0.24 → $0.24 (0.0%) | 20번, $0.47 |
| [05 가장 비싼 후보만 → 모두 비교](../lab-notebook/05-ensemble-fanout.md) | 둘 다 6/6 | $0.25 → $0.13 (−47.0%) | 20번, $0.50 |
| [06 가장 비싼 후보만 → 순서대로 시도](../lab-notebook/06-fanout-dial.md) | 둘 다 6/6 | $0.25 → $0.13 (−47.0%) | 13번, $0.19 |
| [07 한 번만 고르기 → 기본 정책](../lab-notebook/07-model-router.md) | 100개 중 **52%** → 100% | $1.59 → $1.66 | 254번, $3.36 |
| [08 가장 비싼 후보만 → 순서대로 시도, `t-0003`](../lab-notebook/08-arena.md) | 둘 다 1/1 | $0.0820 → $0.0328 | 2번, $0.0395 |

실험 01–07의 통과율(`coverage`)은 통과한 과제 수를 집계한 과제 수로 나눈 값이고,
[채점 커버리지](glossary.md#denominators)와는 다릅니다. 실험 08에서는 과제 하나를
[네 방식](head-to-head.md)으로 비교했고 그중 세 방식이 통과했습니다. 과제가 하나뿐이라 과제 통과율이
75%라는 뜻은 아닙니다. 실험 08에 나오는 대기 시간도 실제로 재지 않고 계산한 예시입니다.

## 실험별 비용 차이 { #accounting }

- 실험 03에서는 `deep-reasoner`와 `premium-max`를 빼면서 일부 유형의 마지막 후보가 더 저렴한 모델로
  바뀌었고, 가장 비싼 후보만 쓸 때의 비용도 $2.23에서 $1.19로 낮아졌습니다. 비교 기준이 다르기 때문에
  후보를 줄인 정책의 절감률 38.9%와 기본 정책의 25.5%는 나란히 비교할 수 없습니다. 통과한 과제 수는
  그대로 비교할 수 있는데, 후보를 줄인 정책이 33개 적습니다.
- 실험 05와 06은 같은 과제 여섯 개를 썼고 고른 모델도 같았습니다. `balanced-pro`가 세 번,
  `swift-coder`가 두 번, `deep-reasoner`가 한 번입니다. 실험 05에서 전체 후보의 비용은 고른 모델
  비용의 3.74배(`0.496812 / 0.132801`)이고, 차이는 $0.364011입니다. 실험 06에는 후보를 모두 비교한
  과제가 없어서 `fanout.tax_ratio`가 `0`으로 나옵니다. 그래도 순서대로 시도하다 실패한 후보의 비용은
  전체 시도의 비용에 들어 있습니다.
- 실험 07에서 한 번만 고르는 방식은 검사 결과를 보기 전에 모델을 정했고, 과제 100개 중 52개를
  통과했습니다. 기본 정책은 74개를 순서대로 시도하고 26개는 후보를 모두 비교해서 전부 통과했습니다.
  통과율 차이 48퍼센트포인트는 똑같은 합성 검사 결과에 두 방식을 적용한 값이고, 제품끼리의 성능 차이가
  아닙니다.

??? example "과제 100개에서 모델별로 고른 횟수"
    모델을 고른 횟수라서 열마다 더하면 100이고, 시도한 횟수나 통과한 과제 수와는 다릅니다.

    | 예제 모델 | 기본 정책 | 한 번만 고르기 |
    | --- | ---: | ---: |
    | `mini-fast` | 19 | 31 |
    | `swift-coder` | 14 | 23 |
    | `balanced-pro` | 34 | 20 |
    | `deep-reasoner` | 26 | 19 |
    | `premium-max` | 7 | 7 |

    ![합성 과제 100개에서 다섯 방식의 비용과 통과율을 비교한 그래프. 가장 저렴한 후보만 쓰면 $0.19에 22개, 모든 후보를 동시에 호출하면 $4.23에 100개를 통과합니다.](/foundry-cost-aware-model-routing/assets/frontier.svg)

    그래프에 영어로 적힌 이름은 왼쪽부터 가장 저렴한 후보만(Cheapest candidate only), 한 번만
    고르기(Pick one model once), 기본 정책(Default policy), 가장 비싼 후보만(Most expensive only), 모든
    후보 동시 호출(Every candidate)입니다. 가장 저렴한 후보는 과제 유형마다 첫 번째로 적힌 모델입니다.
    기본 정책의 $1.66은 고른 모델의 비용이고, 모든 후보 동시 호출(`all_ensemble`)의 $4.23은 전체 후보의
    비용입니다. 기본 정책에서 전체 시도의 비용인 $3.36은 그래프에 없습니다.

??? example "표의 값을 오프라인에서 다시 계산하는 명령"
    기본 정책을 쓰려면 환경 변수 `COST_ROUTER_POLICY`를 설정하지 않은 상태에서 실행합니다. 이름이 있는
    실험 여섯 개는 `experiments/<name>.yaml`을 읽고, 실험 03과 08은 별도 명령을 씁니다.

    ```bash
    cost-router hero --json  # 01
    cost-router experiment run curated --json  # 02
    cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth  # 03
    cost-router experiment run limits --json  # 04
    cost-router experiment run ensemble --json  # 05
    cost-router experiment run adaptive --json  # 06
    cost-router experiment run single-call --json  # 07
    cost-router compare --task t-0003 --json  # 08
    ```

    `summary.total_cost_usd`는 과제마다 고른 모델 하나의 비용을 더한 값입니다. 통과한 후보가 없는
    과제에서도 후보 하나를 골라 그 비용을 더합니다. `summary.fanout`은 후보를 모두 비교한 과제만
    집계합니다.

    표의 마지막 열은 이 요약에 없어서 따로 계산했습니다. 순서대로 시도한 과제와 모두 비교한 과제의
    실행 기록에서 `attempts[].signals.cost_usd`를 전부 더한 뒤 반올림했습니다. 실험 01의 실행 기록은
    `cost-router replay --synth --json`으로 볼 수 있습니다. 실험 03은 후보를 줄인 정책만 따로 실행하지
    않고, `synthesize_shared_signals()`로 만든 검사 결과를 두 정책에 함께 썼습니다. 실험 08은 순서대로
    시도한 두 모델의 비용을 더했습니다.

기본 정책의 후보로 합성 검사 결과를 만들 때는 마지막 후보가 반드시 통과하게 합니다. 그래서 여기 나온
통과율로 실제 모델의 성능을 알 수는 없습니다. Foundry에서 어떤 모델이 답했고 그 답이 얼마나
통과했는지는 [과제 24개를 네 경로로 보낸 결과](routing-measured-results.md)에 있습니다.

## Foundry API로 구현하기 {#foundry-api}

`compare_approaches.py`는 과제 하나를 실험 08의 네 방식과 Model Router로 처리하고, 답으로 받은 코드를
테스트로 채점해 통과 여부와 비용을 비교합니다. 위 표의 예제용 모델 대신 실제 모델의 배포를 씁니다. 출력의
`all calls`는 위 표의 마지막 열처럼 실패했거나 쓰지 않은 답까지 모두 더한 비용입니다. 코드는
[실험 08 페이지](../lab-notebook/08-arena.md#foundry-api)에서 설명했습니다.

```bash
# 연습용 서버로 무료 실행
python samples/foundry/compare_approaches.py --task toll-schedule

# 내 Azure 배포를 최대 9번 호출 (요금 발생)
python samples/foundry/compare_approaches.py --task toll-schedule --live
```

```text title="연습용 서버의 출력"
approach         passed  all calls      wait  deployments called
cheapest only    no      $0.000216    0.12 s  gpt-5.4-nano
premium only     yes     $0.018442    0.21 s  gpt-5.4
all in parallel  yes     $0.019444    0.21 s  gpt-5.4-nano, gpt-5.4-mini, gpt-5.4
try in order     yes     $0.019444    0.46 s  gpt-5.4-nano, gpt-5.4-mini, gpt-5.4
Model Router     yes     $0.018476    0.21 s  model-router (gpt-5.4-2026-03-05 answered)

In parallel the wait is the slowest call. In order it is the sum of the calls.
The answers, token counts and waits come from the offline stand-in, not from Azure.
```

내 컴퓨터에서 도는 연습용 서버는 `toll-schedule` 같은 어려운 과제에서 `gpt-5.4-nano`와 `gpt-5.4-mini`가
틀리도록 만들어 뒀습니다. 그래서 순서대로 시도하면 세 배포를 모두 호출하고, 실패한 두 번의 비용만큼
`gpt-5.4`만 쓸 때보다 비용이 더 듭니다. 토큰 수와 대기 시간도 지어낸 값이라 이 출력으로 모델을 평가할 수는
없습니다.

전체 코드는
[`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py)에,
설치하고 내 배포를 연결하는 방법은 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
