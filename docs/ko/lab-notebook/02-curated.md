# 02 과제 다섯 개의 선택 과정 따라가기

[실험 01](01-hero.md)의 과제 중 다섯 개만 남기고, 어떤 후보가 검사를 통과할지 직접 정했습니다.
두 과제는 첫 후보인 `mini-fast`가 바로 통과했습니다. 나머지 세 과제에서는 모두 `balanced-pro`를
골랐는데 이유가 달랐습니다. 그중 둘은 앞선 후보가 실패한 뒤 `balanced-pro`가 통과했고, 나머지 하나는
통과한 후보가 셋이라 가장 저렴한 모델을 골랐습니다.

모델 이름은 예제용이고 실제 모델은 호출하지 않았습니다. 라우터는 [미리 적어 둔 검사 결과](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/routing-signals.sample.json)를
읽고 모델을 골랐습니다(`measured=false`). 과제 설명도 예제를 구분하려고 붙인 것이라, 코드를 만들거나
채점하지는 않았습니다.

## 과제별 검사 결과와 고른 모델

| 과제 | 검사 결과 | 고른 모델 | 고른 모델의 비용 |
| --- | --- | --- | ---: |
| `t-0001` `slugify` 함수 작성 | 첫 후보가 모든 검사를 통과했습니다. | `mini-fast` | $0.000487 |
| `t-0003` `parse_duration` 수정 | `swift-coder`는 컴파일과 테스트에 실패했고, 나머지 세 후보는 모두 통과해 동점이었습니다. | `balanced-pro` | $0.032793 |
| `t-0004` `GET /orders` 페이지 나누기 설계 | `swift-coder`가 테스트에 실패하고 다음 후보가 통과했습니다. | `balanced-pro` | $0.014663 |
| `t-0005` 재시도 간격 변경 검토 | 첫 후보가 모든 검사를 통과했습니다. | `mini-fast` | $0.000215 |
| `t-0006` `merge_intervals` 테스트 작성 | `mini-fast`와 `swift-coder`가 테스트에 실패하고 세 번째 후보가 통과했습니다. | `balanced-pro` | $0.006880 |

후보 네 개를 모두 비교한 과제는 `t-0003`뿐입니다. 라우터는 난이도와 변경 규모 등으로 과제마다 점수를
매기고, 0.75 이상이면 [후보를 모두 비교](../manual/concept.md)합니다. `t-0003`의 점수는 0.75였습니다.
`balanced-pro`, `deep-reasoner`, `premium-max`가 통과해 동점이었고, 동점일 때의 규칙대로 정책에 먼저 적힌
`balanced-pro`를 골랐습니다. 셋 중 가장 저렴한 모델이기도 합니다. 다른 네 과제에서는 처음 통과한 후보에서
멈췄습니다.

!!! note "고른 모델의 비용과 전체 시도의 비용"
    과제마다 가장 비싼 후보를 쓰면 $0.127136이 듭니다. 고른 모델의 비용만 더하면 $0.055038로 그보다
    56.7% 낮지만, 시도 11번의 비용을 전부 더하면 $0.206954로 그보다 높습니다. 절감률은
    [실험 01](01-hero.md)보다 크지만 과제 수와 구성, 검사 결과가 모두 달라서 그중 무엇 때문인지는 알 수 없습니다.

??? example "가장 비싼 후보와 비용 차이가 컸던 과제"
    ![과제 다섯 개 중 두 개는 첫 후보가 바로 통과했고, 두 개는 앞선 후보가 실패한 뒤에 통과했습니다. 나머지 하나는 동점이었습니다](/foundry-cost-aware-model-routing/assets/gif/curated.gif)

    배수로는 `t-0005`의 차이가 가장 컸습니다. `deep-reasoner`의 비용은 $0.005121로 `mini-fast`의
    23.8배입니다. 금액으로는 `t-0003`이 가장 컸습니다. 전체 차액 $0.072098 중 $0.049188이 이 과제에서
    `premium-max` 대신 `balanced-pro`를 고르면서 생겼습니다.

## 오프라인으로 재현하기

```bash
cost-router experiment run curated
cost-router replay --json
```

첫 명령은 `experiments/curated.yaml`에 적은 기준으로 결과를 검사합니다. 과제가 3개 이상이고 통과율이
100%이며, 고른 모델의 비용이 30% 이상 줄어야 합니다. 두 번째 명령을 실행하면 과제마다 시도한
후보(`attempts`)와 최종 선택(`chosen`)이 나옵니다. 고른 이유는 `reason`에 있습니다. 첫 후보가 통과했으면
`clean-first`, 앞선 후보가 실패한 뒤 통과했으면 `escalated`, 동점이었으면 `tie-broken`입니다. `--synth`를 붙이면
검사 결과를 따로 만들기 때문에, 과제 번호가 같아도 위 표와 다른 모델을 고르기도 합니다.

## Foundry API로 구현하기 {#foundry-api}

실험 02에서는 어떤 후보가 통과할지 직접 정했지만, 모델을 실제로 호출하면 돌아온 코드를 실행해 봐야 통과했는지
알 수 있습니다. 이 샘플은 실험 11부터 13까지 쓴 과제 24개 중 하나를 모델에 보내고, 돌아온 코드를 내 컴퓨터에서
그 과제의 테스트로 채점합니다. 15초 안에 테스트를 모두 통과하면 `passed`는 `True`입니다. 빈 답이 오면
`None`이고, 그 밖에는 모두 `False`입니다. 모델이 쓴 코드는 내 컴퓨터에서 내 권한으로 실행됩니다. 다른 사람이 쓴
프롬프트로 받은 코드라면 컨테이너 안에서 채점하세요.

```python title="samples/foundry/grade_code.py"
--8<-- "samples/foundry/grade_code.py:grade"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4-mini
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4 --live
```

```text
answered: gpt-5.4-mini
passed:   False
detail:   toll_schedule([(0, 4, 2), (2, 6, 5)], [(0, 6)]) == [28], expected [24]

answered: gpt-5.4
passed:   True
detail:   PASS
```

첫 번째 코드는 정답이 24인 테스트에서 28을 돌려줘 실패했습니다. 내 컴퓨터에서 도는 연습용 서버가 일부러 틀린
코드를 보낸 것이라, 실제 `gpt-5.4-mini`의 성능과는 관계가 없습니다. 전체 코드는 GitHub의
[`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py)에서
볼 수 있고, 실행 준비는 [Foundry API 샘플 코드](../manual/foundry-samples.md)에 정리했습니다.

다섯 과제에서는 `deep-reasoner`와 `premium-max`를 한 번도 고르지 않았습니다.
[다음 실험에서는 이 두 모델을 후보에서 아예 뺐습니다.](03-coverage-cliff.md)
