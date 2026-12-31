# 용어집

이 사이트의 숫자를 읽을 때 헷갈리기 쉬운 말을 모았습니다. 예를 들어 실험 12에서 `router-cost`의
통과율은 95.8%, 채점 커버리지는 94.4%였습니다. 통과율은 통과한 과제를 세고 채점 커버리지는 채점할 수
있었던 응답을 세기 때문에 두 값이 다릅니다.

## 통과율과 채점 커버리지 { #denominators }

**비교 전략(arm)**은 같은 계획으로 같은 과제를 실행해 서로 비교하는 방식 하나하나를 말합니다. 실험
11–13을 다룬 페이지에서는 비교 전략을 경로라고 부릅니다. **셀(cell)**은 과제 하나를 비교 전략 하나로
한 번 실행한 단위입니다. 실험 11–13에서는 과제 24개를 경로 4개로 3번씩 보내기로 계획했으므로 셀이
실험마다 288개, 경로마다 72개입니다. 재시도하면 시도 횟수는 늘지만 계획한 셀 수는 그대로입니다.

| 지표 | 분자 / 분모 | 예시 |
| --- | --- | --- |
| **통과율 (pass rate)**, 오프라인 출력의 `coverage` | 통과한 과제 수 / 집계한 과제 수 | 실험 03에서 후보를 줄인 정책은 67/100 = 67% |
| **통과율 (pass rate)**, 실측 기록의 `pass_rate` | 반복한 횟수의 절반을 넘게 통과한 과제 수 / 그 경로에 계획한 과제 수 | 실험 12의 `router-cost`는 23/24 = 95.8% |
| **채점 커버리지 (grading coverage)** | 통과나 실패로 채점한 셀 수 / 계획한 셀 수 | 실험 12의 `router-cost`는 68/72 = 94.4%, 네 경로 전체는 277/288 = 96.18% |
| 채점한 셀의 통과 비율 | 통과한 셀 수 / 채점한 셀 수 | 실험 12 전체는 274/277 = 98.917% |

한 과제를 세 번 보내 두 번 통과하고 한 번은 시간이 초과됐다면, 절반을 넘게 통과했으므로 그 과제는
통과한 것으로 셉니다. 이 과제만 놓고 보면 채점 커버리지는 2/3이고, 채점한 셀의 통과 비율은
2/2입니다. 채점 결과가 실패여도 채점 커버리지의 분자에는 들어갑니다. 시간 초과처럼 채점하지 못한
셀만 빠집니다.

??? info "각 지표가 들어 있는 JSON 필드"
    [실험 12 데이터](/foundry-cost-aware-model-routing/assets/03d/published.json)에서
    `by_candidate`와 `coverage_by_arm` 아래의 키는 배포 이름입니다.

    | 필드 | 의미 |
    | --- | --- |
    | `result.quality.by_candidate.<deployment>.pass_rate` | 경로별 과제 통과율 |
    | `result.coverage_by_arm.<deployment>.coverage` | 경로별 채점 커버리지. 경로마다 90% 이상이어야 합니다. |
    | `result.grading.coverage` | 실행 전체의 채점 커버리지 |
    | `result.coverage.coverage` | 채점한 셀의 통과 비율. `measure verify`는 이 값을 `min_coverage`와 비교합니다. |

    오프라인 실험 YAML의 `expect.min_coverage`는 과제 통과율의 하한입니다. 채점을 얼마나 빠짐없이
    했는지는 이 값으로 알 수 없습니다.

## 비교 전략, 배포, 백엔드의 차이 { #experiment-arm-labels }

비교 전략은 요청을 보내는 방식에 붙인 이름이고, 배포는 그 요청을 받는 곳입니다. 백엔드는 실제로
답한 모델이며 응답의 `response.model`에 나옵니다. 다른 페이지에서는 백엔드 대신 답한 모델이라고
적었습니다. 예를 들어 실험 12에서 `router-cost`의 요청은 `model-router-cost` 배포로 보냈고, 채점한
응답 68건은 모두 `grok-4-1-fast-reasoning`이 답한 것입니다.

| 실험 11–13의 비교 전략 | 요청 방식 | 배포 이름 |
| --- | --- | --- |
| `router-cost` | Model Router의 Cost 모드 | `model-router-cost` |
| `router-balanced` | Model Router의 Balanced 모드 | `model-router` |
| `router-quality` | Model Router의 Quality 모드 | `model-router-quality` |
| `direct-premium` | 라우터를 거치지 않고 직접 호출 | `gpt-5.6-sol` |

오프라인 실험에도 `cost`, `balanced`, `quality`라는 이름이 나오지만 Model Router의 모드와는 관계가
없습니다. 비교 기준으로 쓰는 방식의 이름이고, [과제 유형별 후보](experiment-atlas.md#candidates)에서
각각 첫 번째, 가운데, 마지막 후보를 고릅니다. 후보가 네 개면 `balanced`는 세 번째 후보를 씁니다.
그래서 저장소를 수정하는 과제에서 `balanced`가 고르는 모델은 `balanced-pro`가 아니라
`deep-reasoner`입니다. `all_premium`은 유형마다 마지막 후보를 쓰는 '가장 비싼 후보만' 방식이고,
`direct-premium`과는 다릅니다.

## 비용 용어 { #costs }

| 용어 | 뜻 |
| --- | --- |
| 한 번만 고르기(`single_call`) | 검사 결과를 보기 전에 후보를 하나만 고르는 방식입니다. 난이도와 변경 규모 등으로 매긴 과제 점수에 따라 후보를 정합니다. |
| 순서대로 시도(ordered) | 후보를 하나씩 검사하다가 처음 통과한 후보에서 멈추는 방식입니다. 그 전에 실패한 후보도 시도 횟수에 들어갑니다. |
| 모두 비교(compare, fan-out) | 한 과제의 후보를 모두 동시에 검사하고 그중 하나를 고르는 방식입니다. `fanout.tax_ratio`는 이렇게 처리한 과제만 모아, 전체 후보의 비용을 고른 모델의 비용으로 나눈 값입니다. '모든 후보 동시 호출'도 후보를 모두 검사하지만, 하나를 고르지 않고 전체 후보의 비용을 셉니다. |
| 고른 모델의 비용과 전체 시도의 비용 | 고른 모델의 비용은 과제마다 고른 모델 하나씩만 더한 값이고, 오프라인 출력에는 `total_cost_usd`로 나옵니다. [전체 시도의 비용](projection-results.md#accounting)은 순서대로 시도하다 실패한 후보까지, 시도한 후보의 비용을 모두 더한 값입니다. |
| 통과한 과제당 비용 | 그 경로에서 계산할 수 있는 비용을 모두 더해 통과한 과제 수로 나눈 값입니다. 통과한 응답 수로 나누지 않습니다. |
| 복합 요율 | [v2 요율표](measurement-protocol.md#61-v1-vs-v2)에서 쓰는 계산 방법입니다. 라우터를 거친 호출은 답한 모델의 사용료에 라우터의 입력 토큰 요금을 더합니다. 직접 호출에는 라우터 요금이 붙지 않습니다. |
| 비용 계산 완료 | `cost_complete=true`는 기록된 호출의 비용을 모두 계산했다는 뜻입니다. 요율이 없는 호출은 0으로 처리하지 않고 `cost_usd=null`로 남기며, 그 호출이 들어 있는 경로는 절감률을 내지 않습니다. 이 원칙을 fail-closed라고 합니다. |

퍼센트포인트는 두 비율의 차이를 나타내는 단위입니다. 24/24와 23/24는 4.17퍼센트포인트 차이입니다.

절감률은 두 비용의 차이를 비교 기준의 비용으로 나눈 값이고, 반올림하기 전의 비용으로 계산합니다.
비교 기준이 다르면 값도 달라집니다. [실험 12](routing-measured-results.md)에서 `router-cost`의 절감률은
`direct-premium`과 비교하면 95.2%, `router-quality`와 비교하면 95.8%였습니다.
[실험 13](../lab-notebook/13-router-modes-rate-card-gap.md)의 94.7%는 `router-cost`를 `router-quality`와
비교한 값입니다.

??? note "실험 기록과 설정에 나오는 말"
    - 실험 01–08은 합성 데이터로 계산했기 때문에 `measured=false`입니다. `measured=true`는 실제로
      호출해서 사용량을 기록했다는 표시이고, 청구서와 대조했거나 답을 채점했다는 뜻은 아닙니다.
      `provenance`는 실제로 호출했는지(`live`), 저장한 응답을 읽었는지(`recorded`), 테스트용
      클라이언트를 썼는지(`test`)를 구분합니다. 저장한 응답을 재생해도 실측값이 새로 생기지는 않습니다.
    - `evidence_tier=directional`은 한 환경에서 적은 과제로 얻은 결과라 경향만 볼 수 있다는 표시입니다.
      실험 09–10은 과제 5개, 11–13은 24개만 다뤘으므로 일반적인 성능으로 볼 수는 없습니다.
      파일 이름에 나오는 `03D`는 실험 11–13을 묶어 부르는 이름입니다.
    - [플릿(fleet)](fleet.md)은 배포 목록과 각 배포가 맡을 역할을 합친 설정입니다.
    - [`plan_hash`](run-plan.md)는 워크로드와 요율까지 포함한 최종 실행 계획의 해시값입니다.
    - [감사 원장](ledger.md)은 기존 기록을 고치지 않고 새 기록을 해시로 이어 붙이는 파일입니다.
      모델을 고른 과정을 검증하거나 비용을 다시 계산할 때 씁니다.

이 사이트의 숫자를 인용할 때는 실험 번호, 비교 기준, 분모를 함께 적어야 합니다. 자세한 내용은
[결과를 읽는 기준](../honesty.md)에 있습니다.

## Foundry API로 구현하기 {#foundry-api}

이 사이트에서 자주 쓰는 용어가 샘플 코드의 어디에 나오는지 정리했습니다.

| 용어 | 코드에 나오는 곳 | 파일 |
| --- | --- | --- |
| 경로(비교 전략) | `ROUTES`에 경로 이름과 호출할 배포를 짝지어 적습니다. | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) |
| 배포 | 요청의 `model=deployment` | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| 답한 모델(백엔드) | 응답의 `response.model` | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| 출력 한도 | 요청의 `max_completion_tokens`. GPT 모델에서는 추론에 쓴 토큰도 이 한도에 들어갑니다. | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| 캐시 토큰, 추론 토큰 | `reply.tokens`의 `cached`와 `reasoning`. 캐시 토큰 수는 `input`에도 들어 있고, 추론 토큰 수는 `output`에서 빠져 있습니다. | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| 통과율 | `tasks_passed()`는 반복한 횟수의 절반을 넘게 통과한 과제를 셉니다. | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) |
| 채점 커버리지 | `passed`가 `None`이 아닌 결과를 셉니다. 답이 비었거나 요청이 실패하면 `None`으로 남습니다. | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) |
| 복합 요율 | `include_router_markup=router`. 라우터를 거친 호출에만 라우터의 입력 토큰 요금을 더합니다. | [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py) |
| 요율이 없는 호출 | `cost_of()`가 `None`을 돌려줍니다. 비용을 비교하는 샘플은 이런 호출이 있으면 합계를 내지 않습니다. | [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py) |

배포와 답한 모델, 출력 한도는 요청을 보내는 `ask()` 함수에 모두 나옵니다.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:ask"
```

아래 명령은 과제 하나를 네 경로로 보내고, 경로마다 통과한 과제와 채점한 답, 비용, 답한 모델을 표로 보여 줍니다.
`--live`를 붙이지 않으면 내 컴퓨터에서 도는 연습용 서버가 Azure 대신 답합니다.

```bash
python samples/foundry/compare_routes.py          # 연습용 서버로 무료 실행
python samples/foundry/compare_routes.py --live   # 내 Azure 배포를 4번 호출 (요금 발생)
```

설치 방법과 나머지 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
