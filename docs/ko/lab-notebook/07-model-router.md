# 07 한 번만 고르기와 검사 후 고르기 비교하기 {#07}

[실험 01](01-hero.md)의 코딩 과제 100개로 모델을 고르는 두 방식을 비교했습니다. 하나는 난이도와 변경 규모 등으로 매긴
과제 점수만 보고 모델을 하나 고르고, 그 모델이 실패해도 거기서 끝냅니다. 다른 하나는 후보의 검사 결과를 본 다음에
모델을 정합니다. 통과율은 한 번만 고르는 방식이 52%, 검사하고 고르는 방식이 100%였습니다.

실제 모델을 호출하지 않은 모의 실험입니다. 모델 이름은 예제용이고 검사 결과도 합성 데이터입니다(`measured=false`).
한 번만 고르는 규칙은 비교하려고 직접 만든 것이고, 특정 제품을 평가하지는 않았습니다.

## 한 번만 골랐을 때 놓친 두 과제

아래 두 과제는 과제 점수가 0.55로 같고 후보도 같습니다. 한 번만 고르는 방식에서는 둘 다 세 후보 중 비용이 중간인
`swift-coder`를 골랐습니다.

| 과제 | 한 번만 고르기 (`single_call`) | 검사 후 고르기 (`mix`) |
| --- | --- | --- |
| `t-0002` 코드 작성 | `swift-coder`가 컴파일과 린트 검사에 실패하고 끝남 | `mini-fast`가 린트 검사에 실패하고 `swift-coder`도 실패한 뒤 **`balanced-pro`가 통과** |
| `t-0016` 테스트 작성 | `swift-coder`가 컴파일에 실패하고 끝남 | 첫 후보인 **`mini-fast`가 통과**해 `swift-coder`는 시도하지 않음 |

한 번만 고르는 방식은 과제 48개를 놓쳤습니다. 검사하고 고르는 방식에서는 그중 45개가 재시도 끝에 통과했고,
나머지 3개는 첫 후보가 바로 통과했습니다. `t-0016`을 비롯한 이 3개는 더 저렴한 모델로도 통과하는 과제인데,
한 번만 고르는 방식은 그보다 비싼 모델을 골라서 놓쳤습니다.

!!! note "고른 모델의 비용과 전체 시도의 비용"
    고른 모델의 비용은 한 번만 고르는 방식이 $1.59, 검사하고 고르는 방식이 $1.66입니다. 비용이 4.5% 더 드는 대신
    통과율이 48퍼센트포인트 높았습니다. 다만 $1.66에는 실패했거나 고르지 않은 시도의 비용이 빠져 있습니다.
    이것까지 더한 전체 시도 254번의 비용은 $3.36입니다. 통과율 100%도 과제 유형마다 마지막 후보가 반드시 통과하도록
    합성 데이터에 정해 뒀기 때문에 나온 값입니다.

??? info "과제 100개에서 모델별로 고른 횟수"
    `single_call`은 후보 `N`개를 저렴한 순서로 놓고 0부터 번호를 매긴 다음 `min(floor(value × N), N − 1)`번 후보를
    고릅니다. `value`는 난이도와 변경 규모, 과제 유형으로 정한 과제 점수입니다. `mix`는 과제 74개에서 후보를 저렴한
    순서로 시도했고, 나머지 26개에서는 후보를 모두 호출했습니다.

    | 예제 모델 | 한 번만 고른 횟수 | 그중 통과 | 검사하고 고른 횟수 (모두 통과) |
    | --- | ---: | ---: | ---: |
    | `mini-fast` | 31 | 12 | 19 |
    | `swift-coder` | 23 | 7 | 14 |
    | `balanced-pro` | 20 | 11 | 34 |
    | `deep-reasoner` | 19 | 15 | 26 |
    | `premium-max` | 7 | 7 | 7 |

    ![합성 과제 100개 중 한 번만 고르는 방식은 52개, 검사하고 고르는 방식은 100개를 통과했습니다](/foundry-cost-aware-model-routing/assets/gif/model-router.gif)

    가장 저렴한 후보만 쓰면 비용은 $0.19이고 통과율은 22%입니다. 가장 비싼 후보만 쓰면 $2.23,
    [후보를 모두 호출하면](05-ensemble-fanout.md) $4.23이 들고 통과율은 둘 다 100%입니다. 방식별 비용과 통과율은
    [데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)에서 나란히 볼 수 있습니다.

## 저장해 둔 선택으로 계산하기 {#실측-어댑터}

과제마다 고른 모델을 미리 적어 둔 목록이 있으면 그 선택으로도 비용과 통과율을 계산할 수 있습니다.
`cost-router foundry router --json`은 [예시 목록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/model-router-choices.sample.json)을
오프라인에서 읽습니다. 목록에는 `balanced-pro`가 두 번, `deep-reasoner`가 두 번, `premium-max`가 한 번 나옵니다.
[실험 02](02-curated.md)의 과제 다섯 개를 이 목록대로 계산하면 비용은 $0.127136이고 5개가 모두 통과합니다. 같은 과제에
한 번만 고르는 규칙을 쓰면 비용은 $0.087030으로 낮아지지만 3개만 통과합니다.

출력의 `labels.decisions=recorded`는 선택을 저장된 목록에서 가져왔다는 표시입니다. 비용과 통과율은 이때도 오프라인으로
계산한 값입니다. 목록에 모델 이름이 없거나 후보에 없는 이름이 적혀 있으면 한 번만 고르는 규칙을 대신 씁니다.
실제 배포에서 어떤 모델이 답했는지는 [실험 09](09-live-routing-proof.md)에 있습니다.

## 오프라인으로 재현하기

```bash
cost-router experiment run single-call --json
cost-router route-once --synth --task-id t-0002
```

두 방식의 비용과 통과율은 `summary.strategies`의 `single_call`과 `mix`에 나옵니다. `experiments/single-call.yaml`에는
통과 기준을 네 가지 적었습니다. 과제는 100개 이상, `mix`의 통과율은 100%여야 하고, 고른 모델의 비용은 가장 비싼
후보만 쓸 때보다 20% 이상 낮아야 합니다. `mix`의 통과율도 한 번만 고르는 방식보다 30퍼센트포인트 이상 높아야
합니다(`min_escalation_gain: 0.30`).

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 위의 `single_call`과 같은 계산식으로 실제 모델을 하나 골라 한 번만 호출합니다. 과제에 적어 둔 난이도만
보는 단순한 규칙이라, 프롬프트를 읽고 모델을 고르는 Azure의 Model Router와는 다릅니다.
Model Router를 호출하는 코드는 [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)에
있습니다.

```python title="samples/foundry/pick_once.py"
--8<-- "samples/foundry/pick_once.py:pick"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/pick_once.py --task toll-schedule \
  --candidates gpt-5.4-nano,gpt-5.4-mini

# 내 Azure 배포를 한 번 호출 (요금 발생)
python samples/foundry/pick_once.py --task toll-schedule \
  --candidates gpt-5.4-nano,gpt-5.4-mini --live
```

```text title="연습용 서버의 출력"
difficulty: hard
value:      0.85
picked:     gpt-5.4-mini from gpt-5.4-nano, gpt-5.4-mini

answered:   gpt-5.4-mini
result:     failed, and there is no second attempt
cost:       $0.000785
```

과제 점수 0.85에 후보 수 2를 곱하면 1.7이고, 소수점 아래를 버리면 1입니다. 후보 번호는 0부터 매기므로 1번은 두
번째 후보인 `gpt-5.4-mini`입니다. 이 모델의 답은 테스트에 실패했지만, 샘플은 다른 모델을 시도하지 않고 거기서
끝납니다. 틀린 코드는 내 컴퓨터에서 도는 연습용 서버가 일부러 보낸 것이고 비용도 지어낸 토큰 수로 계산했습니다.
그래서 실제 `gpt-5.4-mini`의 성능이나 비용은 이 출력으로 알 수 없습니다. 전체 코드는
[`pick_once.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/pick_once.py)이고,
모델을 고르는 다른 방식은 [Foundry API 샘플 코드](../manual/foundry-samples.md#approaches)에 있습니다.

재시도를 하면 통과율은 올라가지만 기다리는 시간도 늘어납니다.
[다음 실험에서는 과제 하나로 비용과 대기 시간을 함께 비교했습니다.](08-arena.md)
