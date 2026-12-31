# 과제 하나를 네 방식으로 비교하기

예제 과제 `t-0003`에서는 `parse_duration("1h30m")`이 시간을 초로 바꾸지 못하는 오류를 고칩니다. 이
과제를 오프라인에서 네 방식으로 비교했습니다. 비용을 $0.05 미만으로 제한하면 검사를 통과하는 방식은
하나만 남습니다. `swift-coder`를 먼저 시도하고, 실패하면 `balanced-pro`로 넘어가는 방식입니다. 고른
모델의 비용은 $0.0328이고, 예상 대기 시간은 33.6초로 네 방식 중 가장 깁니다.

## 데모에서 따라가기

1. [오프라인 데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)를 열고
   **과제 하나 비교**를 누릅니다. 여기에 나오는 예제 다섯 개는 데모에서 재생하는 과제 100개와
   별개입니다.
2. 처음 열리는 과제는 **저장소 수정**(`t-0003`)입니다. `parse_duration("1h30m")`이 `None` 대신
   `5400`(초)을 반환하도록 고쳐야 합니다. `"45s"`에는 전과 같이 `45`를 반환해야 하고, `""`와
   `"10x"`는 거부해야 합니다. 단위가 하나인 입력을 다루는 기존 테스트도 통과해야 합니다.
3. 네 방식의 카드 위에는 순서대로 시도한 과정이 나옵니다. 저장해 둔 검사 결과에서 `swift-coder`는
   컴파일과 테스트에 실패합니다. 다음 후보인 `balanced-pro`가 패치 적용과 컴파일, 테스트, 린트를
   모두 통과해서 거기서 멈춥니다.

## 네 방식의 비용과 시간 { #comparison }

모델 이름은 예제용이고, 통과 여부와 비용은 미리 만든 검사 결과와 예시 요율로
정했습니다(`measured=false`). 시간도 실제로 재지 않고 토큰 수로 계산한 예시입니다.

| 방식 | 시도한 모델 | 검사 | 표시 비용 | 예상 시간 |
| --- | --- | --- | ---: | ---: |
| 가장 저렴한 후보만 | `swift-coder` | 실패 | $0.0067 | 15.5초 |
| 가장 비싼 후보만 | `premium-max` | 통과 | $0.0820 | 26.9초 |
| 모든 후보 동시 호출 | `swift-coder`, `balanced-pro`, `deep-reasoner`, `premium-max` | 통과 | $0.1798 | 26.9초 |
| 순서대로 시도 | `swift-coder` → `balanced-pro` | 통과 | $0.0328 | 33.6초 |

네 모델 중 `swift-coder`만 검사에 실패하고 나머지는 모두 통과합니다. 표시 비용에 넣는 범위는 방식마다
다릅니다. 모든 후보를 동시에 호출하면 네 모델의 비용을 모두 더하지만, 순서대로 시도하면 고른 모델인
`balanced-pro`의 비용만 표시합니다. 실패한 `swift-coder`까지 넣은 전체 시도의 비용은 $0.0395이고,
이 값도 $0.05를 넘지 않습니다.

시간까지 30초로 제한하면 두 조건을 모두 지키면서 통과하는 방식은 없습니다. 순서대로 시도하면
첫 시도의 15.5초에 두 번째 시도의 18.1초가 더해집니다. 모든 후보를 동시에 호출하면 가장 느린
`premium-max`가 끝날 때까지 기다리므로 가장 비싼 후보만 쓸 때와 같은 26.9초가 걸립니다. 두 방식은
시간이 같고, 비용은 모델 하나만 호출하는 쪽이 낮습니다.

??? example "화면에서 반올림하기 전의 값"
    ```bash
    cost-router compare --task t-0003 --json
    ```

    JSON에는 방식마다 `models`, `chosen_model`, `passed`, `cost_usd`, `latency_ms`가 나옵니다.
    모든 후보를 동시에 호출하는 방식은 한 모델이라도 통과하면 통과로 처리하고 `chosen_model`을
    `null`로 둡니다. 가장 빠른 방식이 둘이면 데모는 둘 다 표시하고, CLI는 먼저 나온 방식 하나만
    표시합니다. 비용의 단위는 달러, 시간의 단위는 밀리초입니다.

    ```text
    선택 비용   0.032793
    두 번 시도  0.006680 + 0.032793 = 0.039473
    동시 호출   0.006680 + 0.032793 + 0.058390 + 0.081981 = 0.179844
    순차 시간   15485.0 + 18071.4 = 33556.4 ms
    동시 시간   max(15485.0, 18071.4, 21628.6, 26859.7) = 26859.7 ms
    ```

    데모에 나오는 과제 설명은 `samples/prompts/curated-arena.sample.json`에서 읽어 화면에 보여 주기만
    합니다. 통과 여부는 `samples/responses/routing-signals.sample.json`에 저장된 검사 결과로 정하고,
    패치를 만들거나 테스트를 실행하지는 않습니다. 시간은 `src/router/arena.py`에서 계산합니다. 예상
    출력 토큰 1,138개와 추론 토큰 1,929개에 후보 순서마다 다르게 가정한 처리 속도를 적용하고, 계산식은
    [실험 08](../lab-notebook/08-arena.md)에 있습니다.

    사이트에 올린 데모는 다섯 예제를 `compare.json`에서 한 번에 읽습니다. 로컬 서버의
    `GET /compare`는 `tasks`, `default`, `arenas`를 반환합니다. `GET /compare?task=t-0001`로 요청하면
    과제 목록은 그대로이고 처음에 선택되는 과제만 바뀝니다.

## 같은 과제에서 시도한 모델이 달라지는 경우 {#_3}

- 선택 규칙이 다르면 시도하는 모델이 달라집니다. 위 표의 '순서대로 시도'는 언제나 후보를 하나씩
  검사합니다. `cost-router route-once --task-id t-0003`은 같은 검사 결과를 쓰지만
  [후보를 모두 비교하는 조건](experiment-atlas.md#selection)부터 따집니다. `t-0003`은 과제 점수가
  기준인 `0.75`를 채워서 네 후보를 모두 검사하고, 동점인 모델 중 정책에 먼저 나오는
  `balanced-pro`를 고릅니다.
- 검사 결과가 달라도 마찬가지입니다. 데모에서 과제 100개를 재생하면 **과제별 선택 기록**에도 `t-0003`이
  나오는데, 이때는 저장된 결과 대신 자동으로 만든 검사 결과를 씁니다. 여기서는 `balanced-pro`가
  테스트에 실패하고, 네 가지 검사를 처음으로 모두 통과하는 후보는 `deep-reasoner`입니다.

첫 시도에 통과하는 과제도 있습니다. `t-0001`은 `slugify`를 구현하는 과제인데 `mini-fast`가 한 번에
통과합니다. 가장 저렴한 후보만 쓸 때와 순서대로 시도할 때 모두 `mini-fast`를 한 번만 쓰므로 비용과
시간이 같습니다. 데모에서 **코드 작성**을 고르거나 `cost-router compare --task t-0001`을 실행하면 이
결과를 볼 수 있습니다.

## Foundry API로 구현하기 {#foundry-api}

`compare_approaches.py`는 과제 하나를 위의 네 방식과 Model Router로 처리하고, 방식마다 통과 여부와 비용, 대기
시간을 보여 줍니다. 답으로 받은 코드를 테스트로 채점하고, 시간도 토큰 수로 추정하지 않고 직접 잽니다. 기본
과제는 실험 11–13에 쓴 `apportion-remainder`이고, 수를 여러 몫으로 나눌 때 나머지를 빠뜨리는 함수를 고칩니다.
`--live`를 붙이면 예제용 모델 대신 내 Azure 배포를 호출하고, 붙이지 않으면 내 컴퓨터에서 도는 연습용 서버가
답합니다.

```bash
# 연습용 서버로 무료 실행
python samples/foundry/compare_approaches.py

# 내 Azure 배포를 최대 9번 호출 (요금 발생)
python samples/foundry/compare_approaches.py --live
```

```text title="연습용 서버의 출력"
approach         passed  all calls      wait  deployments called
cheapest only    no      $0.000148    0.12 s  gpt-5.4-nano
premium only     yes     $0.017252    0.20 s  gpt-5.4
all in parallel  yes     $0.017913    0.20 s  gpt-5.4-nano, gpt-5.4-mini, gpt-5.4
try in order     yes     $0.000660    0.26 s  gpt-5.4-nano, gpt-5.4-mini
Model Router     yes     $0.000437    0.20 s  model-router (grok-4-1-fast-reasoning answered)
```

처음 네 줄은 [위의 비교 표](#comparison)와 같은 순서입니다. 열은 이렇게 읽습니다.

- `passed`는 답이 테스트를 통과했는지를 나타냅니다. 배포를 여러 개 호출하는 방식은 답이 하나라도 통과하면
  `yes`입니다. 위에서 한 것처럼 `yes`인 방식만 남긴 다음, 비용과 시간이 한도 안에 드는지 봅니다.
- `all calls`는 그 방식으로 호출한 비용을 모두 더한 값입니다. 비교 표는 순서대로 시도할 때 고른 모델의
  비용만 세지만, 여기에는 실패한 첫 시도의 비용도 들어갑니다. 요율표에 없는 모델이 답하면 비용 대신
  `no rate`가 나옵니다.
- `wait`는 대기 시간입니다. 동시에 호출하면 가장 느린 호출에 걸린 시간이고, 순서대로 시도하면 모든 호출에
  걸린 시간을 더한 값입니다.

위 출력에 나온 답한 모델과 토큰 수, 시간은 모두 연습용 서버가 정한 예시라서, 어느 방식이 나은지는 여기서 알 수
없습니다.

??? example "다섯 방식으로 호출하고 비용과 시간을 계산하는 코드"
    ```python title="samples/foundry/compare_approaches.py"
    --8<-- "samples/foundry/compare_approaches.py:approaches"
    ```

표를 출력하는 부분까지 모두 보려면
[`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py)를
여세요. 설치 방법과 나머지 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
