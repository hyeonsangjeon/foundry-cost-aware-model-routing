# 01 저렴한 모델부터 시도하기

코딩 과제 100개에서 과제마다 가장 비싼 후보를 쓰는 대신, 검사를 모두 통과한 후보 중 가장 저렴한
모델을 골랐습니다. 대부분의 과제에서는 저렴한 후보부터 시도하다가 통과하면 거기서 멈췄습니다.
두 방식 모두 과제 100개를 통과했고, 그중 49개는 더 저렴한 모델로도 충분했습니다. 고른 모델의
비용만 더해 보면 $2.23에서 $1.66으로 25.5% 줄었습니다.

실제 모델은 호출하지 않았습니다. 모델 이름 다섯 개는 예제용이고, 미리 만든 검사 결과와 예시 요율로
비용과 통과율을 계산했습니다(`measured=false`).

## 과제 유형별로 고른 모델

과제 유형마다 어떤 모델을 후보로 둘지는 [라우팅 정책](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/policy/seed_policy.yaml)에
정해 뒀습니다. 표의 숫자는 라우터가 그 모델을 고른 과제 수입니다. 비교 기준은 유형마다 맨 오른쪽
열의 모델만 쓰는 방식입니다.

| 과제 유형 | 더 저렴한 후보를 고른 과제 | 가장 비싼 후보를 고른 과제 |
| --- | --- | --- |
| 코드 작성 (`generate`) | `mini-fast` 10개, `swift-coder` 7개 | `balanced-pro` 13개 |
| 테스트 작성 (`test`) | `mini-fast` 5개, `swift-coder` 4개 | `balanced-pro` 11개 |
| 검토 (`validate`) | `mini-fast` 4개, `balanced-pro` 6개 | `deep-reasoner` 8개 |
| 계획 수립 (`plan`) | `swift-coder` 1개, `balanced-pro` 2개 | `deep-reasoner` 12개 |
| 저장소 수정 (`repo_patch`) | `swift-coder` 2개, `balanced-pro` 2개, `deep-reasoner` 6개 | `premium-max` 7개 |

배수로 따지면 검토 과제 `t-0078`에서 비용 차이가 가장 컸습니다. 첫 후보인 `mini-fast`가 바로 통과해
예상 비용이 $0.000293이었습니다. 비교 기준인 `deep-reasoner`를 썼다면 24.1배인 $0.007059가
들었을 겁니다.

저장소를 수정하는 `t-0084`에서는 비용이 줄지 않았습니다. `swift-coder`와 `balanced-pro`는 컴파일에
실패했고 `deep-reasoner`는 테스트와 린트 검사를 통과하지 못했습니다. `premium-max`만 통과해서
비교 기준과 같은 모델을 골랐습니다.

!!! note "25.5%를 계산할 때 넣지 않은 비용"
    CLI는 과제마다 고른 모델 하나의 비용만 더합니다. 실패했거나 고르지 않은 후보까지 넣어
    [시도 254번의 비용을 모두 더하면](../manual/projection-results.md#accounting) $3.36으로, 과제마다
    가장 비싼 후보를 쓸 때보다 높습니다. 그래서 차액 $0.57을 실제로 아낀 돈으로 볼 수는 없습니다.
    통과율이 100%로 나온 것도 과제마다 가장 비싼 후보는 반드시 통과하도록 합성 데이터를 만들었기 때문입니다.

??? info "과제 100개의 선택과 비용 내역"
    ![모델별로 고른 과제 수는 mini-fast 19개, swift-coder 14개, balanced-pro 34개, deep-reasoner 26개, premium-max 7개](/foundry-cost-aware-model-routing/assets/gif/hero.gif)

    막대는 라우터가 각 모델을 고른 과제 수입니다. 매번 가장 비싼 후보를 쓰는 비교 기준에서는
    `balanced-pro`가 50개, `deep-reasoner`가 33개, `premium-max`가 17개를 맡습니다.

    과제 74개는 저렴한 후보부터 차례로 검사했는데, 19개가 첫 시도에 통과했고 55개는 한 번 이상 실패한
    뒤 통과했습니다. 나머지 26개에서는 후보를 모두 비교했습니다. 그중 18개는 통과한 모델이
    하나뿐이었고, 8개는 둘 이상이 통과해 정책에 먼저 적힌 모델을 골랐습니다.

    | 선택 방식 | 통과율 | 고른 모델의 비용 |
    | --- | ---: | ---: |
    | 가장 저렴한 후보만 사용 | 22% | $0.19 |
    | 가격이 중간인 후보만 사용 | 38% | $1.32 |
    | 가장 비싼 후보만 사용 | 100% | $2.23 |
    | 검사 결과를 보고 선택 | 100% | $1.66 |

    고른 모델의 비용을 위험도별로 나누면 위험도가 높은 과제 32개에 $1.23, 보통인 42개에 $0.37,
    낮은 26개에 $0.06이 들었습니다. 난이도별로는 어려운 22개가 $0.63, 보통인 41개가 $0.86,
    쉬운 37개가 $0.17입니다.

## 오프라인으로 재현하기

```bash
cost-router hero
cost-router route-once --synth --task-id t-0078
```

첫 명령은 과제 100개를 다시 계산해서 `experiments/hero.yaml`에 적은 기준과 비교합니다. 과제가
100개 이상이고 통과율(`coverage`)이 100%이며, 고른 모델의 비용이 20% 이상 줄어야 합니다.
하나라도 못 미치면 오류로 끝납니다. 두 번째 명령으로는 `t-0078` 하나의 선택 과정을 볼 수 있습니다.
선택 기록을 파일로 저장하고 검증하는 방법은 [라우팅 기록 검증하기](../manual/ledger.md)에 있습니다.

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 과제 하나를 저렴한 모델부터 차례로 맡기고, 돌아온 코드가 테스트를 통과하면 거기서 멈춥니다.
실험 01에서는 예제용 모델과 미리 만든 검사 결과를 썼지만, 여기서는 실제 모델을 후보로 쓰고 답이 올 때마다
테스트를 실행합니다. 기본 후보는 `gpt-5.4-nano`, `gpt-5.4-mini`, `gpt-5.4`입니다. 내 Azure 배포의 이름이
이와 다르면 `--candidates`에 저렴한 순서로 적습니다.

```python title="samples/foundry/try_in_order.py"
--8<-- "samples/foundry/try_in_order.py:loop"
```

```bash
python samples/foundry/try_in_order.py          # 연습용 서버로 무료 실행
python samples/foundry/try_in_order.py --live   # 내 Azure 배포 호출 (요금 발생)
```

```text
Offline replies. Nothing is sent to Azure (measured=false).

Making up to 3 calls, one after another.

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410

all attempts   $0.000493
```

`--live` 없이 실행하면 내 컴퓨터에서 도는 연습용 서버가 모델 대신 답합니다. 답과 토큰 수는 예시라서 위에
나온 비용도 실제 비용이 아닙니다. 전체 코드는
[`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py)에,
설치 방법과 다른 샘플은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에 있습니다.

[다음 실험에서는 과제 다섯 개를 첫 검사부터 최종 선택까지 하나씩 따라갑니다.](02-curated.md)
