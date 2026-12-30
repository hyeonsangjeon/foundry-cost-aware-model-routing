# 모델별 역할 정하기

같은 프롬프트를 어떤 배포에 보낼지 정합니다. 기존 네 전략 비교에서 쓰는 로컬 모델 목록을
`fleet`이라고 합니다. 여기에 소형 모델, 프리미엄 모델, 동시에 호출할 후보와 라우터를
지정합니다. 새 벤치마크는 이 파일을 가져오지 않으므로 [실행 계획](run-plan.md)의
`arms`에 비교 대상을 직접 적으세요.

## 모델을 고르기 전에 호출 횟수 세기

저장소 최상위 폴더에서 예시 파일을 읽어 보세요. Azure에서 배포를 조회하거나
프롬프트를 보내지 않습니다.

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
| `cheapest` | `gpt-5.4-nano`를 직접 호출합니다. 최저가 모델을 자동으로 찾는 게 아니라 사용자가 지정합니다. | 1 |
| `premium` | 비교 기준으로 항상 `gpt-5.4`를 직접 호출합니다. | 1 |
| `ensemble` | nano, mini, `gpt-5.4`를 동시에 호출합니다. 비용은 세 건의 합계, 지연 시간은 가장 느린 한 건을 기준으로 합니다. 채점으로 고르는 대신 **목록의 마지막 모델**(`gpt-5.4`) 답변을 남깁니다. | 3 |
| `router` | `model-router`에 한 번 요청합니다. 실제로 답한 모델은 응답에서 확인합니다. 예: `grok-4-1-fast-reasoning`. | 1 |

네 전략이지만 프롬프트 하나당 **여섯 번** 호출합니다.
[기존 비교 기록](../lab-notebook/10-measured-ledger.md)의 프롬프트 5개에는 호출 30건이
들었습니다. 직접 호출한 답변을 동시 호출에 재사용하지 않았기 때문입니다.
이 기록은 답변을 채점하지 않았으며 라우터 비용에는 입력 토큰 추가 요금이 빠져 있습니다.

## 목록의 이름과 실제 배포 연결하기

위 출력에서 `->` 왼쪽은 목록에 적힌 이름(`name`), 오른쪽은 요청을 보낼 Azure 배포
이름(`deployment`)입니다. 두 이름이 달라도 됩니다. 예시 파일을 비공개로 복사한 뒤
소형 모델 항목만 다음처럼 바꿔 보세요.

```yaml
models:
  - name: gpt-5.4-nano
    deployment: nano-demo
    tier: small
    provider: openai
```

`roles.cheapest`에는 그대로 `gpt-5.4-nano`를 적습니다. 요청은 `nano-demo`로 갑니다.
비용을 확인할 때는 응답의 실제 모델 이름을 요율표와 대조하세요. `tier`는 분류용 표시입니다.
라우터가 Grok을 선택했다고 해서 목록에 Grok 배포를 따로 등록할 필요는 없습니다.

## 선택한 역할을 로컬에 저장하기

다음 예시는 동시에 호출할 후보에서 nano를 뺍니다. 첫 번째 명령은
`.foundry-fleet.local.yaml`에 저장하며 **기존 선택을 덮어씁니다**. 다른 경로에
저장하려면 `--out`을 붙이세요. 두 번째 명령은 방금 저장한 파일을 읽습니다.

```bash
cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
  --router model-router --cheapest gpt-5.4-nano --premium gpt-5.4 \
  --ensemble gpt-5.4-mini,gpt-5.4
cost-router models show --fleet .foundry-fleet.local.yaml --json
```

`valid`가 `true`이고 `slate.ensemble`에 배포가 두 개 있는지 확인하세요.
`roles`는 목록의 이름이고 `slate`는 요청할 배포입니다. 여기까지는 무료입니다.
**비용 지출을 명시적으로 승인받기 전에는 출력에 나온 `--live` 명령을 실행하지 마세요.**
실제 과금되는 별도 명령이며 실행 계획의 해시를 검사하지 않습니다.

??? note "대화형으로 고르거나 누락된 모델 찾기"
    `cost-router models list`로 모델 목록과 호출 방식을 확인하세요.
    `credentialed`는 로컬 설정이 있다는 뜻이지 권한 검증을 통과했다는 뜻은 아닙니다.
    `cost-router models select`에 번호나 이름을 입력하고, 그대로 둘 역할은 빈칸으로
    넘기세요. 여러 후보는 쉼표로 구분합니다.

    방금 저장한 파일을 자동으로 읽지 않습니다. `--fleet`, `FOUNDRY_FLEET_PATH`,
    `COST_ROUTER_FLEET`, 저장소에 포함된 예시 파일, 내장 기본값 순으로 찾습니다.
    `models show --json`의 `errors`를 보면 모델 이름의 중복, 목록에 없는 모델 지정,
    비어 있는 후보 목록을 찾을 수 있습니다.

    ```python
    from router.fleet import FleetRegistry

    fleet = FleetRegistry.resolve("samples/fleet/foundry-5series.fleet.yaml")
    changed = fleet.with_roles(ensemble=["gpt-5.4-mini", "gpt-5.4"])
    print(changed.slate().ensemble)  # ('gpt-5.4-mini', 'gpt-5.4')
    ```

??? note "배포가 하나뿐이거나 여러 공급자를 쓰는 경우"
    `samples/fleet/single-deployment.example.yaml`은 네 역할을 모두 `gpt-4o`에
    지정합니다. 그래도 프롬프트 하나당 네 번 호출합니다. 연결은 확인할 수 있지만
    서로 다른 모델을 비교할 수는 없습니다.

    `samples/fleet/foundry-ext-full.fleet.yaml`에는 `model-router`, `gpt-5.6-sol` 등
    12개 항목이 있습니다. 기본값인 `provider: openai`는 Azure OpenAI Chat Completions를
    사용합니다. 일곱 항목의 `provider: foundry`는 파트너 모델용 기존 연결 방식입니다.
    `https://<resource>.services.ai.azure.com/models`를 사용하며
    `AZURE_AI_FOUNDRY_INFERENCE_ENDPOINT`로 주소를 지정하고 Microsoft Entra ID로 인증합니다.

    `azure-ai-inference` SDK의 지원 종료일은 2026년 8월 26일입니다.
    `assert_provider_benchmark_safe`가 이 방식으로 벤치마크를 실행하거나 공개용 실측
    결과를 만드는 것을 막습니다. 기존 연결을 확인하는 용도로만 쓰세요.
    `samples/pricing/foundry-ext-full.yaml`의 파트너 단가는 예시입니다.

로컬 대시보드에 `recorded_fleet`이 보인다면 수치는 **방금 선택한 모델이 아니라
과거에 호출한 모델**의 결과입니다. [저장된 응답을 읽거나](foundry-live.md)
[새 벤치마크 계획을 미리 확인하세요](run-plan.md).
