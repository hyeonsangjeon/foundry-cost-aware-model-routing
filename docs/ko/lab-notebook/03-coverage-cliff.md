# 03 비싼 모델 두 개를 빼고 다시 실행하기 {#03-33}

기본 라우팅 정책에서 `deep-reasoner`와 `premium-max`를 빼고 [실험 01](01-hero.md)의 과제 100개를 다시
검사했습니다. 고른 모델의 비용은 $1.66에서 $0.73으로 줄었지만 통과율도 100%에서 67%로 떨어졌습니다.
과제의 3분의 1을 끝내지 못한 셈입니다.

실험 01과 마찬가지로 실제 모델은 호출하지 않았고 모델 이름은 예제용입니다. 기본 정책과 후보를 줄인
정책에는 같은 검사 결과와 예시 요율을 썼습니다(`measured=false`).

## 후보를 줄인 뒤 실패한 과제

검토 과제 `t-0010`에서는 `mini-fast`와 `balanced-pro`가 모두 린트 검사에 실패했습니다. 기본 정책에는
다음 후보로 `deep-reasoner`가 있어서 통과했지만, [후보를 줄인 정책](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml)에는
더 시도할 모델이 없었습니다.

| 과제 유형 | 남은 후보 순서 | 뺀 모델 | 실패한 과제 |
| --- | --- | --- | ---: |
| 계획 수립 (`plan`) | `swift-coder` → `balanced-pro` | `deep-reasoner` | 15개 중 12개 |
| 검토 (`validate`) | `mini-fast` → `balanced-pro` | `deep-reasoner` | 18개 중 8개 |
| 저장소 수정 (`repo_patch`) | `swift-coder` → `balanced-pro` | `deep-reasoner`, `premium-max` | 17개 중 13개 |
| 코드 또는 테스트 작성 (`generate`, `test`) | `mini-fast` → `swift-coder` → `balanced-pro` | 없음 | 50개 중 0개 |

실패한 33개 중 26개는 기본 정책에서 `deep-reasoner`가, 7개는 `premium-max`가 통과한 과제입니다.
후보를 줄인 정책에도 유형마다 모델이 둘 이상 남아 있었지만 이 33개를 통과한 모델은 없었습니다.

!!! warning "비교 기준이 다른 절감률 38.9%와 25.5%"
    CLI에는 기본 정책의 절감률이 25.5%, 후보를 줄인 정책의 절감률이 38.9%로 나옵니다. 절감률은 각
    정책에서 과제 유형마다 가장 비싼 후보만 쓸 때의 비용을 기준으로 계산합니다. 비싼 모델을 빼면서 이 기준이
    $2.23에서 $1.19로 낮아졌기 때문에 두 숫자는 비교 기준이 다릅니다. 게다가 후보를 줄인 정책은 통과율이
    33퍼센트포인트 낮습니다.

??? info "두 정책에 같은 검사 결과 적용하기"
    정책을 비교할 때 `--synth`를 붙이면 두 정책의 후보를 합친 목록으로 검사 결과를 한 번만 만듭니다.
    이때 과제 유형마다 목록에서 가장 비싼 후보는 반드시 통과하도록 정합니다. 그 모델을 정책에서 빼면
    남은 모델이 통과한다는 보장이 없어서, 후보를 줄였을 때 생기는 실패가 그대로 드러납니다. 정책마다
    검사 결과를 따로 만들면 남은 후보 중 가장 비싼 모델이 무조건 통과하기 때문에 이 실패를 볼 수 없습니다.

    고른 모델의 비용을 반올림하지 않고 더하면 기본 정책이 $1.659167, 후보를 줄인 정책이 $0.727969입니다.
    통과한 후보가 없는 과제에서도 하나를 골라 비용에 넣습니다. 그래서 `chosen`에 모델 이름이 있다고 해서
    그 과제를 통과한 것은 아닙니다. 후보를 줄인 정책에서 [시도 206번의 비용을 모두 더하면](../manual/projection-results.md#results)
    $1.238727입니다.

## 오프라인으로 재현하기

```bash
cost-router policy validate --policy experiments/policies/cost-cut.yaml
cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth
```

첫 명령을 실행하면 정책 파일이 유효하다고 나옵니다. 두 번째 명령은 두 정책의 비용과 통과율을
비교하는데, 통과율이 떨어져도 오류로 끝나지는 않습니다. 출력의 `signals=shared-synth`는 두 정책에
같은 검사 결과를 썼다는 표시입니다. `coverage`는 [과제 통과율](../manual/glossary.md)이고, 후보를 줄인
정책은 `coverage: 67.0%`, 기본 정책은 100%로 나옵니다.

## Foundry API로 구현하기 {#foundry-api}

실험 01 페이지의 [`try_in_order.py`](01-hero.md#foundry-api)는 `--candidates`에 적은 후보만 호출합니다. 이
목록에서 비싼 모델을 빼면 실험 03을 과제 하나로 따라 해 볼 수 있습니다. 어려운 과제 `toll-schedule`을 내
컴퓨터에서 도는 연습용 서버로 실행해 보면, 저렴한 모델 두 개만 적었을 때는 통과하는 답이 없습니다. `gpt-5.4`까지
적으면 비용은 더 들지만 세 번째 답이 통과합니다. 이 과제는 실험 11부터 13까지 쓴 것이고 후보도 실제 모델이라, 위
표의 과제나 예제용 모델과는 관계가 없습니다.

```bash
# 연습용 서버로 무료 실행 (후보 두 개)
python samples/foundry/try_in_order.py --task toll-schedule \
  --candidates gpt-5.4-nano,gpt-5.4-mini

# 연습용 서버로 무료 실행 (기본 후보 세 개)
python samples/foundry/try_in_order.py --task toll-schedule

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/try_in_order.py --task toll-schedule --live
```

```text title="후보 두 개"
gpt-5.4-nano   failed  $0.000216
gpt-5.4-mini   failed  $0.000785

all attempts   $0.001001
```

```text title="후보 세 개"
gpt-5.4-nano   failed  $0.000216
gpt-5.4-mini   failed  $0.000785
gpt-5.4        passed  $0.018442

all attempts   $0.019444
```

연습용 서버는 어려운 과제에서 작은 모델 두 개가 늘 틀린 답을 하도록 만들어 뒀습니다. 토큰 수도 예시라서 이
출력으로 모델의 성능이나 비용을 판단할 수는 없습니다. 전체 코드는
[`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py)이고,
모델을 고르는 다른 방식은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에 모아 뒀습니다.

[다음 실험에서는 비싼 후보를 그대로 두고, 과제마다 가장 비싼 후보만 통과하게 했습니다.](04-no-free-lunch.md)
