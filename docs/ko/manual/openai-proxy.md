# 채팅 요청을 로컬 모델로 보내기

OpenAI Chat Completions 클라이언트를 이 프록시에 연결하면 요청이 로컬 모델로 먼저 갑니다. 어떤 모델이 답했는지는 응답 헤더에 나옵니다. 처음에는 모의 응답으로 동작을 점검하고, 그다음 로컬 모델을 연결합니다. 실제 로컬 모델을 쓸 때는 클라우드 후보가 없는 **`local-offline-only`** 설정을 고릅니다.

## 모델과 키 없이 점검하기

[CLI를 설치](install.md)했다면 바로 실행할 수 있습니다.

```bash
cost-router proxy --smoke
```

문제가 없으면 `proxy smoke PASS`와 `measured=false`가 나옵니다. 이 명령은 내 컴퓨터에 임시 서버를 띄워 다음 세 가지 동작을 점검하고, 요청 기록까지 검증한 뒤 서버를 종료합니다.

1. 첫 모델의 응답이 검사를 통과하면 그 응답을 돌려줍니다.
2. 첫 응답의 JSON 형식이 잘못되면 다음 모델이 답합니다.
3. 예산이 모자라면 다음 모델을 호출하기 전에 HTTP `429`로 막습니다. 모의 클라우드 서버의 호출 횟수가 늘지 않았는지도 함께 봅니다.

`cost-router proxy --smoke --json`으로 실행하면 성공한 요청마다 `selected_model`이 나옵니다. 기본 설정에서는 `qwen2.5-coder:7b`와 `gpt-4.1-mini`로 표시되지만 둘 다 모의 응답입니다. 기본으로 제공하는 설정 세 가지를 모두 점검하려면 `python scripts/smoke_proxy.py`를 실행합니다.

## Ollama 연결하기

`http://127.0.0.1:11434/v1`에서 Ollama가 실행 중이어야 하고, `ollama list`에 `qwen2.5-coder:7b`와 `qwen2.5-coder:14b`가 모두 있어야 합니다. 두 모델의 서버 주소를 환경 변수로 바꿨다면 모두 내 컴퓨터를 가리켜야 프롬프트가 밖으로 나가지 않습니다.

첫 번째 터미널에서 프록시를 띄웁니다. 요청 기록은 `--ledger`로 지정한 파일에 남습니다.

```bash
cost-router proxy --preset local-offline-only --port 8787 \
  --ledger proxy-ledger.jsonl
```

프록시 주소가 출력되면 다른 터미널에서 `model: auto`로 요청을 보냅니다. 프록시는 설정에 적힌 순서대로 모델을 시도합니다.

=== "curl"

    ```bash
    curl -i http://127.0.0.1:8787/v1/chat/completions \
      -H 'Content-Type: application/json' \
      -d '{
        "model": "auto",
        "messages": [{"role": "user", "content": "2 + 2의 답을 answer 키가 있는 JSON으로 반환하세요."}],
        "response_format": {"type": "json_object"},
        "stream": false
      }'
    ```

=== "Python"

    클라이언트 환경에 `python -m pip install openai`로 OpenAI SDK를 설치합니다. 아래 코드의 키는 SDK에 반드시 넣어야 하는 값이라 적어 둔 임시 문자열입니다. 클라이언트도 재시도를 하면 프록시가 몇 번 시도했는지 알기 어려워서 클라이언트 재시도는 꺼 뒀습니다.

    ```python
    from openai import OpenAI

    client = OpenAI(
        base_url="http://127.0.0.1:8787/v1",
        api_key="local-no-key-needed",
        max_retries=0,
    )
    reply = client.chat.completions.with_raw_response.create(
        model="auto",
        messages=[{"role": "user", "content": "2 + 2의 답을 answer 키가 있는 JSON으로 반환하세요."}],
        response_format={"type": "json_object"},
        stream=False,
    )
    print(reply.headers["X-Cost-Router-Selected-Model"])
    print(reply.headers["X-Cost-Router-Attempts"])
    print(reply.parse().choices[0].message.content)
    ```

첫 모델이 통과하면 HTTP `200` 응답에 다음과 같은 헤더가 붙습니다.

```text
X-Cost-Router-Selected-Model: qwen2.5-coder:7b
X-Cost-Router-Selected-Tier: local-fast
X-Cost-Router-Attempts: 1
X-Cost-Router-Escalated: false
X-Cost-Router-Measured: true
```

두 번째 모델이 답하면 모델은 `qwen2.5-coder:14b`, 단계는 `local-strong`, 시도 횟수는 `2`로 나옵니다. `Measured: true`는 모의 응답 대신 실제 서버로 요청을 보냈다는 표시입니다. 로컬 서버도 여기에 들어가므로 유료 API를 썼다는 뜻은 아닙니다. 로컬 모델의 요율은 0으로 두고 계산하며, 장비에 드는 비용은 넣지 않습니다.

## 다음 모델로 넘어가는 조건

`auto`로 보낸 요청은 연결에 실패하거나 시간이 초과되면 다음 모델로 넘어갑니다. 상태 코드가 2xx가 아닐 때, 응답 형식이 잘못됐을 때, 도구 호출도 없이 답이 비어 있을 때도 마찬가지입니다. `response_format`을 `json_object`나 `json_schema`로 지정하면 답이 JSON 문법에 맞는지도 검사합니다. 스키마를 지켰는지, 답이 맞는지는 보지 않습니다. 그래서 위 예제의 답이 `{"answer":5}`로 와도 통과할 수 있습니다.

| 응답 | 뜻과 대처 방법 |
| --- | --- |
| `400 unsupported_stream` | 프록시는 응답 전체를 받아서 검사하므로 스트리밍을 지원하지 않습니다. `stream`을 빼거나 `false`로 지정합니다. |
| `415 unsupported_media_type` | 요청에 `Content-Type: application/json` 헤더를 붙입니다. |
| `429 budget_gate_blocked` | 예산 한도에 걸려 호출을 보내지 않았습니다. 남은 예산은 `/v1/budget`에서 볼 수 있습니다. 그 전에 시도한 모델에는 비용이 들었을 수 있습니다. |
| `503 all_tiers_failed` | 검사를 통과한 응답이 없습니다. 모델 이름과 서버 주소, 실패 사유를 확인합니다. |

프록시는 `Ctrl+C`로 종료합니다. `--ledger`로 남긴 [요청 기록](ledger.md)은 다음 명령으로 검증합니다.

```bash
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

이 명령은 각 기록의 해시가 맞는지, `previous_hash`가 앞 기록의 `record_hash`와 이어지는지, 저장된 토큰 수와 요율로 비용을 다시 계산해도 같은 값이 나오는지 검사합니다. 모두 맞으면 `status: PASS`가 나옵니다. 실제 청구서와 대조하지는 않습니다.

## 추가 설정

??? warning "프롬프트가 외부로 나가고 요금이 나와도 괜찮을 때만 클라우드 설정 쓰기"
    설정마다 어떤 모델을 쓰는지는 `cost-router proxy --list-presets`로 볼 수 있습니다. 프록시를 띄우는 환경에 `OPENAI_API_KEY`가 있으면 기본 설정인 `ollama-to-frontier`와 Apple Silicon용 `mlx-to-frontier`는 **클라우드로 프롬프트를 보낼 수 있습니다**. 키가 없으면 클라우드 모델 두 개를 모두 건너뜁니다.

    | 설정 | 첫 모델 | 다음 모델 순서 |
    | --- | --- | --- |
    | `local-offline-only` | Ollama 7B | Ollama 14B만 사용 |
    | `ollama-to-frontier` | `qwen2.5-coder:7b` | `gpt-4.1-mini`, 그다음 `gpt-5.4` |
    | `mlx-to-frontier` | `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` | `gpt-4.1-mini`, 그다음 `gpt-5.4` |

    로컬 전용으로 띄운 서버를 종료한 뒤 아래 두 명령 중 하나만 실행합니다.

    ```bash
    cost-router proxy --preset ollama-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    ```bash
    cost-router proxy --preset mlx-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    프록시는 유료 모델을 호출하기 전에 예상 비용을 두 한도와 비교합니다. 하나는 프록시가 떠 있는 동안 쓴 비용을 모두 더한 누적 한도이고, 다른 하나는 요청 하나에 쓸 수 있는 한도입니다. 어느 쪽이든 넘으면 호출을 보내지 않고 `429`를 돌려줍니다. 오류 코드는 위 표의 `budget_gate_blocked`이고 오류 유형은 `budget_exceeded`입니다. 프록시가 자체적으로 적용하는 한도라서 서비스 제공자의 청구 한도와는 별개입니다.

??? example "서버 상태와 모델 목록, 지출 확인"
    ```bash
    curl -s http://127.0.0.1:8787/healthz
    curl -s http://127.0.0.1:8787/v1/models
    curl -s http://127.0.0.1:8787/v1/budget
    ```

    첫 번째 명령은 버전과 설정 이름, 예산을 보여 줍니다. 두 번째 명령은 별칭과 단계별 모델 이름을 보여 주는데, 모델 서버에 실제로 연결되는지는 확인하지 않습니다. 세 번째 명령에는 쓴 금액과 예약된 금액, 남은 예산, 처리 건수가 나옵니다.

    응답 헤더 중 `X-Cost-Router-Attempts`는 시도한 횟수이고 건너뛴 단계는 세지 않습니다. `X-Cost-Router-Estimated-Cost-Usd`는 보고된 사용량으로 계산한 비용이며 검사에서 탈락한 응답의 비용도 들어갑니다. `X-Cost-Router-Remaining-Budget-Usd`에는 남은 예산이 나오고, 한도를 정하지 않았으면 `unlimited`가 나옵니다. `X-Cost-Router-Ledger-Hash`는 `--ledger`로 기록을 남길 때만 붙습니다.

??? info "주소와 모델 변경, 클라이언트 인증"
    모델이나 서버 주소는 환경 변수로 바꿉니다. 아래 접두사 뒤에 `_BASE_URL`이나 `_MODEL`을 붙이면 변수 이름이 됩니다. 예를 들어 `COST_ROUTER_OLLAMA_MODEL`은 `ollama-to-frontier`의 첫 모델을 바꾸고, `local-offline-only`에는 적용되지 않습니다.

    | 접두사 | 기본 주소 |
    | --- | --- |
    | `COST_ROUTER_LOCAL_FAST`, `COST_ROUTER_LOCAL_STRONG` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_OLLAMA` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_MLX` | `http://127.0.0.1:8080/v1` |
    | `COST_ROUTER_TIER2`, `COST_ROUTER_FRONTIER` | `https://api.openai.com/v1` |

    자격 증명은 설정 YAML에 적지 말고 환경 변수에 둬야 합니다. 프록시는 기본적으로 `127.0.0.1`에서만 연결을 받고, 이때는 요청의 `Host`와 `Origin`도 확인합니다. 모델 서버가 다른 주소로 리디렉션해도 따라가지 않습니다.

    다른 컴퓨터에서 접속하게 하려면 `--host`로 연결을 받을 주소를 지정하고, `--allow-remote-host`와 `--auth-token-env COST_ROUTER_PROXY_TOKEN`도 함께 붙여야 합니다. 토큰은 그 환경 변수에 미리 넣어 둡니다. 인증을 켠 뒤에는 `/v1/` 요청에 `Authorization: Bearer <token>` 헤더를 붙입니다. SDK를 쓴다면 `api_key`에 프록시 토큰을 넣으면 됩니다. 여기에 클라우드 키를 넣으면 안 됩니다.

## Foundry API로 구현하기 {#foundry-api}

`--preset`에는 기본 설정의 이름 대신 YAML 파일 경로를 넣어도 됩니다. 아래 샘플은 요청을 Ollama로 먼저 보내고, Ollama가 답하지 못하거나 답이 검사를 통과하지 못하면 Azure AI Foundry의 모델 배포로 넘기는 설정입니다. Foundry로 넘어가면 프롬프트가 내 컴퓨터 밖으로 나가고 요금이 나옵니다.

```yaml title="samples/foundry/local_then_foundry.yaml"
--8<-- "samples/foundry/local_then_foundry.yaml:targets"
```

```bash
# 모의 서버로 설정 파일 점검 (무료, 모델과 키 필요 없음)
cost-router proxy --smoke --preset samples/foundry/local_then_foundry.yaml

# 프록시 시작 (로컬 모델이 답하지 못하면 내 Azure 배포 호출, 요금 발생)
export AZURE_AI_FOUNDRY_ENDPOINT='https://<resource>.openai.azure.com'
export AZURE_AI_FOUNDRY_API_KEY='<key>'
cost-router proxy --preset samples/foundry/local_then_foundry.yaml
```

```text title="첫 번째 명령의 출력"
proxy smoke PASS (preset=local-then-foundry, measured=false)
  1. local tier-1 hit       : HTTP 200  tier=local-ollama  escalated=False  frontier_calls=0  cost=$0.00
  2. tier-1 -> escalation   : HTTP 200  tier=foundry  escalated=True  frontier_calls=1  cost=$0.0003
```

두 번째 요청에서는 첫 모델의 답이 JSON이 아니어서 `foundry` 단계로 넘어갔습니다. 답과 토큰 수는 모의 서버가 지어낸 것이라 비용도 예시입니다.

프록시는 `.env`를 읽지 않으므로 환경 변수 두 개는 프록시를 띄우는 셸에서 직접 설정합니다. 하나라도 빠지면 시작할 때 `foundry` 줄에 `skipped`가 나오고 Azure로는 아무것도 보내지 않습니다. 둘 다 있으면 로컬 모델이 답하지 못한 요청은 Azure로 갑니다. Ollama가 꺼져 있을 때는 모든 요청이 Azure로 갑니다.

프록시는 키를 `api-key` 헤더에 넣어 보내고 Microsoft Entra ID 토큰은 쓰지 못합니다. 그래서 [Foundry 접근 준비하기](foundry-setup.md)에서 안내한 대로 키 인증을 꺼 둔 리소스에는 이 설정을 쓸 수 없습니다.

이 파일에 적힌 프록시 예산은 전체 $5, 요청당 $0.50이고 `--budget-usd`와 `--max-request-usd`로 바꿉니다. 요청에 출력 한도가 없으면 프록시는 답을 1,024토큰으로 잡고 예산과 비교합니다. 실제 답은 그보다 길 수 있으니 요청에 `max_completion_tokens`를 넣어 두세요. 한도를 `max_tokens`로 적으면 GPT-5 배포가 요청을 거부합니다. 그 밖에는 위의 Python 클라이언트 코드를 그대로 쓰면 됩니다.

전체 파일은 [`local_then_foundry.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/local_then_foundry.yaml)이고, Entra ID로 로그인해서 Foundry를 직접 호출하는 코드는 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
