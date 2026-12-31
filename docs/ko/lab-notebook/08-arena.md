# 08 비용과 대기 시간 함께 비교하기 {#08}

코드를 고치는 과제 하나를 네 가지 방식으로 풀 때의 비용과 예상 대기 시간을 비교했습니다. 검사를 통과한
방식 중에서는 저렴한 모델부터 순서대로 시도하는 쪽이 가장 저렴했습니다. 대신 `swift-coder`가 실패한 뒤에야
`balanced-pro`로 넘어가 통과했기 때문에, 예상 대기 시간은 네 방식 중 가장 길었습니다.

실제 모델을 호출하지 않은 모의 실험입니다. 모델 이름은 예제용이고, 통과 여부와 비용은 미리 만든 검사 결과와
예시 요율로 정했습니다(`measured=false`). 대기 시간도 실제로 재지 않고 토큰 수로 계산했습니다.

## 1시간 30분을 초로 바꾸는 과제

`t-0003`은 `parse_duration` 함수를 고치는 과제입니다. `1h30m`을 5,400초로 바꾸면서 `45s`처럼 단위가 하나인 입력도
전처럼 처리하고, 빈 문자열이나 `10x`는 거부해야 합니다. [과제 설명](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/prompts/curated-arena.sample.json)은
화면에 보여 주는 용도입니다. 코드를 생성해서 실행하지는 않고, 통과 여부는 [실험 02](02-curated.md)의 검사 결과를 그대로 씁니다.

| 방식 | 모델 | 예상 비용 | 예상 대기 시간 | 검사 |
| --- | --- | ---: | ---: | --- |
| 가장 저렴한 후보만 | `swift-coder` | $0.006680 | 15,485 ms | 실패 |
| 가장 비싼 후보만 | `premium-max` | $0.081981 | 26,860 ms | 통과 |
| 모든 후보 동시 호출 | 후보 네 개 전부 | $0.179844 | 26,860 ms | 통과 |
| 순서대로 시도 | `swift-coder` → `balanced-pro` | **$0.032793** | **33,556 ms** | 통과 |

`swift-coder`는 컴파일과 테스트에 실패했고 `balanced-pro`와 `deep-reasoner`, `premium-max`는 모두 통과했습니다.
모든 후보를 동시에 호출하면 네 모델의 비용이 다 들고, 가장 느린 모델이 끝날 때까지 기다려야 합니다. 순서대로
시도하면 `balanced-pro`에서 멈추는 대신 두 번의 대기 시간이 더해집니다. 실험 02에서는 이 과제의 후보를 모두
비교했습니다. 표의 마지막 방식은 이와 달리 어떤 과제든 순서대로 시도합니다.

!!! note "표의 $0.032793에 넣지 않은 비용"
    순서대로 시도하는 방식의 대기 시간에는 두 번이 모두 들어가지만, CLI가 표시하는 비용은 고른 모델인
    `balanced-pro`의 비용뿐입니다. 실패한 `swift-coder`의 비용까지 더한 전체 시도의 비용은 $0.039473입니다.
    표의 $0.032793과 비교하면 가장 비싼 후보만 쓸 때는 2.5배, 모든 후보를 동시에 호출할 때는 5.5배가 듭니다.
    순서대로 시도할 때의 예상 대기 시간은 가장 비싼 후보만 쓸 때의 1.25배입니다.

    CLI는 통과한 방식 중에서만 가장 저렴한 방식과 가장 빠른 방식을 고릅니다. 가장 비싼 후보만 쓸 때와 모든 후보를
    동시에 호출할 때는 대기 시간이 같아서, 표에서 먼저 나온 쪽을 가장 빠른 방식으로 표시합니다. 통과한 세 방식의
    답 중 어느 것이 더 나은지는 따지지 않습니다.

## 첫 시도에 통과한 과제

`slugify` 함수를 작성하는 `t-0001`에서는 `mini-fast`가 바로 통과합니다. 그래서 가장 저렴한 후보만 쓰든 순서대로
시도하든 $0.000487에 3,080 ms로 같습니다. 가장 비싼 `balanced-pro`만 쓰면 $0.006480, 후보 세 개를 모두 호출하면
$0.008296이고 예상 대기 시간은 둘 다 4,399 ms입니다. 네 방식 모두 통과합니다.

??? info "대기 시간을 계산한 식"
    예제 데이터에는 시간 기록이 없어서 아래 식으로 계산했습니다. `i`는 후보를 저렴한 순서로 놓고 0부터 매긴 번호이고,
    `output`과 `reasoning`은 합성 데이터에 적힌 출력 토큰과 추론 토큰 수입니다.

    ```text
    ms = 150 + 90*i + 1000*(output + reasoning) / max(40, 200 - 28*i)
    ```

    `t-0003`을 순서대로 시도하면 15,485 + 18,071.4 = 33,556.4 ms입니다. 동시에 호출하면 가장 느린 모델의 대기 시간인
    26,859.7 ms입니다. 토큰 수와 식에 쓴 상수는 실제 배포에서 잰 값에 맞춰 보정하지 않았습니다.

## 오프라인으로 재현하기

```bash
cost-router compare --task t-0003
cost-router compare --task t-0001
```

`--json`을 붙이면 비용이 소수점 여섯 자리까지 나옵니다. 이 비교에는 과제 전체에 적용하는 통과 기준이 따로 없습니다.
대신 비용 계산 방식과 예상 대기 시간, 항목별 1위를 `tests/test_arena.py`에서 검증합니다.

[데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)에서 **과제 하나 비교**를 누르면 두 과제를 번갈아 볼 수 있습니다.
화면에 나온 값은 [과제 하나를 네 방식으로 비교하기](../manual/head-to-head.md)에서 하나씩 설명합니다.

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 버그를 고치는 과제 하나를 위 표와 같은 네 방식으로 풀고, Model Router에도 한 번 보냅니다. 예제용 모델
대신 실제 모델을 쓰고, 대기 시간은 요청마다 직접 잽니다. 동시에 호출할 때는 가장 오래 걸린 요청의 시간을 대기
시간으로 보고, 순서대로 시도할 때는 모든 요청의 시간을 더합니다. 비용에는 위 표와 달리 실패한 시도의 비용도
들어갑니다.

```python title="samples/foundry/compare_approaches.py"
--8<-- "samples/foundry/compare_approaches.py:approaches"
```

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

`try in order`는 `gpt-5.4`까지 가지 않고 멈춰서 `all in parallel`보다 비용이 적게 들지만, 두 요청을 차례로 기다리느라
더 오래 걸립니다. 답한 모델과 토큰 수, 시간은 모두 내 컴퓨터에서 도는 연습용 서버가 정한 예시라서 이 표로 어느
방식이 나은지 판단할 수는 없습니다. 전체 코드는 [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py)에
있고, 여기서 부르는 `try_in_order`와 `call_in_parallel` 함수는
[Foundry API 샘플 코드](../manual/foundry-samples.md#approaches)에서 볼 수 있습니다.

[다음 실험에서는 과제 다섯 개를 Azure에 실제로 보내고, 답한 모델과 응답 시간을 기록했습니다.](09-live-routing-proof.md)
