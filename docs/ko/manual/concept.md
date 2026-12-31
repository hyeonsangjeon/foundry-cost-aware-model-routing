# 모델을 고르는 과정

이 사이트에는 모델을 고르는 방법이 두 가지 나옵니다. Foundry의 Model Router는 답이 나오기 전에
요청마다 모델을 하나 고릅니다. 이 저장소의 오프라인 예제에서는 답을 검사해 보고, 통과하지 못하면
다음 후보에게 맡깁니다. 두 방법은 따로 실험했습니다. 오프라인 예제를 먼저 따라가 보고, Foundry에
보낸 요청은 그다음에 설명합니다.

## 오프라인 예제 따라가기

`t-0006`은 겹치는 구간을 합치는 함수 `merge_intervals`의 테스트를 작성하는 과제입니다. 빈 입력과
끝점이 맞닿는 구간도 테스트에 들어가야 합니다. 후보는 세 개이고, 과제 하나를 해결하는 데 드는 예상
비용이 낮은 모델부터 시도합니다. 이 순서는 정책 파일에 과제 유형마다 적어 뒀고, `t-0006`의 유형은
`test`입니다. 모델 이름과 검사 결과는 예제용으로 미리 만든 것이고, 실제 제품을 평가하지는
않았습니다(`measured=false`).

<div class="lab-trace" markdown>

**순서대로 시도** <small>t-0006</small>

1. `mini-fast` *테스트 실패*
2. `swift-coder` *테스트 실패*
3. `balanced-pro` **채택**

</div>

답은 패치 적용, 컴파일, 테스트, 린트 검사를 모두 통과해야 채택됩니다. 앞의 두 후보는 테스트에서만
실패했고, 세 번째 후보가 네 가지를 모두 통과해서 거기서 멈췄습니다. 후보가 모두 실패하면 검사를
가장 많이 통과한 후보의 이름이 기록에 남지만 `accepted`는 `false`입니다.

### 같은 과제에서 세 방식 비교하기 {#_3}

| 방식 | 검사할 후보 | 이 예제의 결과 |
| --- | --- | --- |
| 한 번만 고르기 | 난이도와 변경 규모 등으로 매긴 과제 점수를 보고 하나만 고릅니다. 이 과제에서는 가운데 후보인 `swift-coder`입니다. | 테스트에 실패하고 그대로 끝납니다. |
| 순서대로 시도 | `mini-fast`부터 시도하고, 실패할 때만 다음 후보로 넘어갑니다. | 세 번째 후보인 `balanced-pro`가 통과합니다. |
| 모두 비교 | 세 후보를 모두 검사해 통과한 검사의 비율을 비교합니다. 동점이면 순서가 앞선 후보를 고릅니다. | `balanced-pro`를 고릅니다. 전체 시도의 비용에는 세 후보가 모두 들어갑니다. |

저장해 둔 검사 결과를 재생하면 과제 점수(코드에서는 task value)에 따라 뒤의 두 방식 중 하나를 씁니다.
점수가 0.75 이상이면 후보를 모두 비교하고, 그보다 낮으면 순서대로 시도합니다. `t-0006`은 0.55라서
순서대로 시도하고, 저장소를 수정하는 `t-0003`은 0.75라서 모두 비교합니다. 같은 저장소 수정 과제라도
고칠 코드가 적으면 점수가 기준에 못 미칠 수 있습니다. 한 번만 고르는 방식은
[오프라인에서 비교하려고 만든 규칙](../lab-notebook/07-model-router.md)이고, Azure가 이런 식으로
모델을 고른다는 뜻은 아닙니다.

```bash
cost-router replay --json         # t-0006의 budget, attempts, signals, chosen 보기
cost-router compare --task t-0006 # 가장 저렴한 후보만 쓸 때, 가장 비싼 후보만 쓸 때와 비교하기
```

재생할 때는 모델을 호출하지 않고, 고른 모델의 비용만 셉니다. `t-0006`은 $0.0069이고, 세 후보를 모두
더하면 $0.0089입니다. 실제로 호출하면 실패한 앞의 두 번에도 시간이 걸리고 비용이 들 수 있습니다.

과제 유형마다 어떤 후보를 쓰는지, 점수의 기준값은 어디서 바꾸는지는
[과제별 후보와 설정](experiment-atlas.md)에 정리했습니다. 코드를 고치는 과제 하나를 네 방식으로
계산한 결과는 [과제 하나를 네 방식으로 비교하기](head-to-head.md)에 있습니다.

## Foundry에 보낸 요청

[실험 12](routing-measured-results.md)에서는 배포를 지정해 요청을 보내고, 어떤 모델이 답했는지는
응답에 적힌 이름으로 확인했습니다. 요청마다 모델을 하나만 썼고, 위 예제처럼 답을 검사해서 다음
후보로 넘기지는 않았습니다. `mini-fast`나 `balanced-pro` 같은 이름은 오프라인 예제에만 쓰며, Grok이나
GPT의 어떤 모델에도 해당하지 않습니다.

| 요청한 배포 | 모델을 고른 쪽 | 답한 모델 |
| --- | --- | --- |
| `gpt-5.6-sol` | 우리가 직접 지정 | 모든 요청에 `gpt-5.6-sol`이 답했습니다. |
| `model-router` | Foundry의 Balanced 모드 | 요청에 따라 Grok, `gpt-5.4`, `gpt-5.5`가 답했습니다. |

Cost와 Quality 모드의 요청은 각각 다른 라우터 배포로 보냈습니다. Foundry가 모델을 고른 이유는 응답에
나오지 않습니다. 과제마다 세 번씩 보낸 것은 결과가 일정한지 보기 위해서였고, 실패해서 다시 보낸 것은
아닙니다.

## Foundry API로 구현하기 {#foundry-api}

Model Router를 쓰면 코드에 적을 배포가 하나뿐입니다. 라우터 배포에 요청을 한 번 보내고, 어떤 모델이
답했는지는 `reply.model`에서 읽습니다.

```python title="samples/foundry/first_call.py"
--8<-- "samples/foundry/first_call.py:call"
```

라우터에 맡기지 않고 직접 고르려면 호출할 배포를 저렴한 순서로 모두 적어야 합니다. 샘플은 첫 번째
배포부터 호출해서 답으로 받은 코드를 테스트합니다. 통과하면 거기서 멈추고, 실패하면 다음 배포를
호출합니다. 위의 오프라인 예제는 미리 만든 검사 결과를 읽지만, 여기서는 테스트를 실제로 실행합니다.

```python title="samples/foundry/try_in_order.py"
--8<-- "samples/foundry/try_in_order.py:loop"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/first_call.py --task braid-channels
python samples/foundry/try_in_order.py --task braid-channels

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/first_call.py --task braid-channels --live
python samples/foundry/try_in_order.py --task braid-channels --live
```

```text title="first_call.py"
requested: model-router
answered:  gpt-5.5-2026-04-24
```

```text title="try_in_order.py"
gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410

all attempts   $0.000493
```

위 출력은 내 컴퓨터에서 도는 연습용 서버가 만든 예시입니다. 답한 모델도, 통과 여부와 비용도 실제 결과가
아닙니다. 전체 코드는 GitHub의
[`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)와
[`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py)에
있고, 설치하고 실행하는 방법은 [Foundry API 샘플 코드](foundry-samples.md)에 정리했습니다.

## 직접 실행하기 {#_4}

- 프롬프트를 외부로 보내지 않고 선택 과정만 보려면 [CLI를 설치해 예제를 재생](install.md)합니다. 출력에 나오는 `coverage`는 과제 통과율입니다.
- 로컬 모델을 먼저 쓰려면 [OpenAI 호환 프록시](openai-proxy.md)를 연결합니다. 전송 오류가 나거나 응답이 비었거나 형식이 맞지 않으면 프록시가 다음 모델로 넘깁니다. 답을 단위 테스트로 검사하지는 않습니다.
- 내 배포를 측정하려면 [실행 계획과 지출 한도](run-plan.md)를 먼저 검토하고, 실행이 끝나면 [저장한 기록을 검증](ledger.md)합니다. 채점할 수 있는 답이라고 모두 통과하는 것은 아니어서 통과율과 채점 커버리지를 따로 봅니다. 두 값의 차이는 [용어집](glossary.md)에 정리했습니다.

프롬프트 캐시는 따로 설정하지 않습니다. 이 프로젝트의 클라이언트는 응답에 적힌 캐시 토큰 수를 읽기만
하고, 캐시 키를 보내거나 같은 모델이 계속 답하도록 고정하지 않습니다. 요청에 어떤 항목을 넣어
보내는지는 [프롬프트 캐시 분석](prompt-cache-observed.md#5)에 적었습니다.
