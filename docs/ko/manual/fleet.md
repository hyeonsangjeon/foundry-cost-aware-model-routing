# 모델별 역할 정하기

`fleet`은 같은 프롬프트를 어떤 배포에 보낼지 적어 둔 로컬 모델 목록입니다. 실험 10처럼 네 전략을 비교할 때
쓰며, 소형 모델, 프리미엄 모델, 동시에 호출할 후보, 라우터로 각각 어떤 배포를 쓸지 여기에서 정합니다.
벤치마크를 실행할 때는 이 파일을 읽지 않으므로, 비교할 대상을 [실행 계획](run-plan.md)의 `arms`에 직접
적어야 합니다.

## 프롬프트 하나당 호출 횟수

저장소 최상위 폴더에서 다음 명령을 실행하면 예시 파일의 역할 배정이 나옵니다. 파일만 읽는 명령이라
Azure에서 배포를 조회하거나 프롬프트를 보내지 않습니다.

```bash
cost-router models show --fleet samples/fleet/foundry-5series.fleet.yaml
```

```text
  current slate
    router (main)     : model-router  ->  model-router
    cheapest          : gpt-5.4-nano  ->  gpt-5.4-nano
    premium           : gpt-5.4  ->  gpt-5.4
    ensemble / fan-out: gpt-5.4-nano + gpt-5.4-mini + gpt-5.4
```

| 역할 | 프롬프트 하나를 처리하는 방법 | 호출 횟수 |
| --- | --- | ---: |
| `cheapest` | `gpt-5.4-nano`를 직접 호출합니다. 도구가 요율을 비교해 골라 주지는 않으므로 어떤 모델을 쓸지 직접 지정합니다. | 1 |
| `premium` | 비교 기준인 `gpt-5.4`를 항상 직접 호출합니다. | 1 |
| `ensemble` | nano, mini, `gpt-5.4`를 동시에 호출합니다. 비용은 세 건을 모두 더하고, 응답 시간은 가장 늦게 온 응답으로 잽니다. 답을 채점하지 않고 목록의 마지막 모델인 `gpt-5.4`의 답을 남깁니다. | 3 |
| `router` | `model-router`에 한 번 요청합니다. 실제로 답한 모델의 이름은 `grok-4-1-fast-reasoning`처럼 응답에 적혀 옵니다. | 1 |

역할은 네 가지지만 프롬프트 하나를 처리할 때마다 여섯 번 호출합니다.
[실험 10의 기록](../lab-notebook/10-measured-ledger.md)에서는 프롬프트 5개에 30번 호출했습니다. `cheapest`와
`premium`이 받은 답을 `ensemble`에 다시 쓰지 않고 따로 호출했기 때문입니다. 이 기록의 답은 채점하지 않았고,
라우터 비용에는 입력 토큰 추가 요금이 빠져 있습니다.

## 목록의 이름과 실제 배포 연결하기

위 출력에서 `->` 왼쪽은 목록에 적은 이름(`name`)이고, 오른쪽은 요청을 보낼 Azure 배포의 이름(`deployment`)입니다.
두 이름은 달라도 됩니다. 예시 파일을 복사해 비공개로 두고, 소형 모델 항목만 다음과 같이 바꿔 볼 수 있습니다.

```yaml
models:
  - name: gpt-5.4-nano
    deployment: nano-demo
    tier: small
    provider: openai
```

`roles.cheapest`에는 목록의 이름인 `gpt-5.4-nano`를 그대로 두면 되고, 요청은 `nano-demo` 배포로 갑니다.
비용은 응답에 적힌 모델 이름으로 요율을 찾아 계산하므로, 그 이름이 요율표에 있는지 확인해야 합니다.
`tier`는 분류용으로 적는 값입니다. 라우터가 Grok을 골랐더라도 목록에 Grok 배포를 따로 등록할 필요는 없습니다.

## 선택한 역할을 로컬에 저장하기

다음은 동시에 호출할 후보에서 nano를 빼는 예시입니다. 첫 번째 명령은 고른 역할을 `.foundry-fleet.local.yaml`에
저장하며, 이 파일이 이미 있으면 **덮어씁니다**. 다른 경로에 저장하려면 `--out`을 붙입니다.
두 번째 명령은 저장한 파일을 읽어 결과를 보여 줍니다.

```bash
cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
  --router model-router --cheapest gpt-5.4-nano --premium gpt-5.4 \
  --ensemble gpt-5.4-mini,gpt-5.4
cost-router models show --fleet .foundry-fleet.local.yaml --json
```

두 번째 명령의 출력에서 `valid`가 `true`이고 `slate.ensemble`에 배포가 두 개 있으면 제대로 저장된 것입니다.
`roles`에는 목록의 이름이, `slate`에는 요청을 보낼 배포가 나옵니다. 여기까지는 비용이 들지 않습니다.

첫 번째 명령의 출력에는 `--live`가 붙은 명령도 나옵니다. 이 명령은 Azure에 실제로 요청을 보내므로 비용이 발생하고,
실행 계획의 해시도 검사하지 않습니다. 비용을 **승인받기 전에는 실행하지 마세요**.

??? note "대화형으로 고르거나 누락된 모델 찾기"
    `cost-router models list`는 목록에 있는 모델과 호출 방식을 보여 줍니다. 함께 나오는 `credentialed`는
    로컬 설정이 채워졌다는 표시이고, 권한까지 확인한 결과는 아닙니다. 역할 옵션 없이
    `cost-router models select`를 실행하면 역할마다 모델의 번호나 이름을 입력하게 됩니다. 바꾸지 않을 역할은
    빈칸으로 넘기고, 후보가 여럿이면 쉼표로 구분합니다.

    저장한 파일이 자동으로 쓰이지는 않습니다. 목록은 `--fleet`, `FOUNDRY_FLEET_PATH`, `COST_ROUTER_FLEET`,
    저장소에 포함된 예시 파일, 내장 기본값 순으로 찾습니다. 모델 이름이 중복됐거나, 목록에 없는 모델을 역할에
    지정했거나, 후보 목록이 비어 있으면 `models show --json`의 `errors`에 나옵니다.

    ```python
    from router.fleet import FleetRegistry

    fleet = FleetRegistry.resolve("samples/fleet/foundry-5series.fleet.yaml")
    changed = fleet.with_roles(ensemble=["gpt-5.4-mini", "gpt-5.4"])
    print(changed.slate().ensemble)  # ('gpt-5.4-mini', 'gpt-5.4')
    ```

??? note "배포가 하나뿐이거나 여러 공급자를 쓰는 경우"
    `samples/fleet/single-deployment.example.yaml`은 네 역할을 모두 `gpt-4o`에 맡깁니다. 모델이 하나뿐이어도
    프롬프트 하나당 네 번 호출합니다. 연결이 되는지는 확인할 수 있지만 모델끼리 비교할 수는 없습니다.

    `samples/fleet/foundry-ext-full.fleet.yaml`에는 `model-router`, `gpt-5.6-sol`을 비롯해 12개 항목이 있습니다.
    기본값은 `provider: openai`이고 Azure OpenAI Chat Completions로 호출합니다. 일곱 항목에는
    `provider: foundry`가 적혀 있는데, 파트너 모델을 호출하는 이전 연결 방식입니다. 주소는
    `https://<resource>.services.ai.azure.com/models` 형식이며 `AZURE_AI_FOUNDRY_INFERENCE_ENDPOINT`로
    지정하고, 인증에는 Microsoft Entra ID를 씁니다.

    이 방식에 필요한 `azure-ai-inference` SDK의 지원 종료일은 2026년 8월 26일입니다. 그래서
    `assert_provider_benchmark_safe`가 이 방식으로 벤치마크를 실행하거나 공개용 실측 결과를 만들지 못하게
    막습니다. 연결을 확인하는 용도로만 쓰세요. `samples/pricing/foundry-ext-full.yaml`에 적힌 파트너 모델의
    요율은 예시 값입니다.

로컬 대시보드에서도 역할을 고를 수 있지만, 화면에 나오는 수치는 실험 10의 기록에서 가져온 것이라 역할을 바꿔도
달라지지 않습니다. 기록할 때 쓴 리소스와 배포는 서버 응답의 `recorded_fleet`에 들어 있습니다.
[저장된 응답을 읽는 방법](foundry-live.md)과 [벤치마크 계획을 검토하는 방법](run-plan.md)은 따로 정리했습니다.

## Foundry API로 구현하기 {#foundry-api}

[`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py)는
모델 목록 파일을 읽지 않고, 네 역할에 쓸 배포를 명령 옵션으로 받습니다. 실험 11–13에 쓴 과제 하나를 역할마다
따로 보냅니다. 실험 10의 기록과 달리 모든 답을 테스트로 채점하고, 라우터 비용에 입력 토큰 추가 요금도 넣습니다.

| 역할 | 배포를 적는 곳 | 출력에 나오는 이름 |
| --- | --- | --- |
| `cheapest` | `--candidates`의 첫 번째 이름 | `cheapest only` |
| `premium` | `--candidates`의 마지막 이름 | `premium only` |
| `ensemble` | `--candidates`에 적은 이름 전부 | `all in parallel` |
| `router` | `--router` | `Model Router` |

```bash
# 연습용 서버로 무료 실행 (예시 파일과 같은 역할 배정)
python samples/foundry/compare_approaches.py \
  --candidates gpt-5.4-nano,gpt-5.4-mini,gpt-5.4 --router model-router

# 내 Azure 배포를 최대 9번 호출 (요금 발생)
python samples/foundry/compare_approaches.py --live \
  --candidates nano-demo,mini-demo,premium-demo --router router-demo
```

```text title="연습용 서버의 출력"
approach         passed  all calls      wait  deployments called
cheapest only    no      $0.000148    0.12 s  gpt-5.4-nano
premium only     yes     $0.017252    0.20 s  gpt-5.4
all in parallel  yes     $0.017913    0.20 s  gpt-5.4-nano, gpt-5.4-mini, gpt-5.4
try in order     yes     $0.000660    0.26 s  gpt-5.4-nano, gpt-5.4-mini
Model Router     yes     $0.000437    0.20 s  model-router (grok-4-1-fast-reasoning answered)
```

두 번째 명령에 적은 배포 이름은 예시이므로 내 리소스에 있는 배포 이름으로 바꿔서 실행합니다. `--candidates`에는
저렴한 모델부터 적습니다. 세 역할이 이 목록 하나를 함께 쓰기 때문에, 위의 예시처럼 nano를 `cheapest`로 두고
`ensemble`에서만 뺄 수는 없습니다. 그렇게 나누려면 모델 목록 파일을 읽는 `cost-router` 명령을 써야 합니다.

`try in order`는 위의 네 역할에 없는 방식으로, 같은 후보를 하나씩 시도하다가 통과하면 멈춥니다. 후보가 세
개면 네 역할만으로 여섯 번, 이 방식까지 더하면 최대 아홉 번 호출합니다. 답과 토큰 수, 시간은 모두 내 컴퓨터에서
도는 연습용 서버가 정해 둔 예시라서 이 출력으로 모델을 비교할 수는 없습니다.

??? example "옵션에 적은 배포를 방식마다 호출하는 코드"
    ```python title="samples/foundry/compare_approaches.py"
    --8<-- "samples/foundry/compare_approaches.py:approaches"
    ```

출력의 열을 읽는 방법은 [과제 하나를 네 방식으로 비교하기](head-to-head.md#foundry-api)에서 설명합니다. 배포를
만드는 스크립트는 [Foundry API 샘플 코드](foundry-samples.md#setup)에 다른 샘플과 함께 있습니다.
