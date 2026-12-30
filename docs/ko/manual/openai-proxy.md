# 채팅 요청을 로컬 모델로 보내기

OpenAI Chat Completions 클라이언트를 프록시에 연결하고 응답 헤더에서 어떤 모델이 답했는지 확인하세요. 먼저 모의 응답으로 점검합니다. 실제 로컬 모델을 쓸 때는 클라우드 후보가 없는 **`local-offline-only`** 설정을 사용하세요.

## 모델과 키 없이 점검하기

[CLI 설치](install.md)를 마친 뒤 실행하세요.

```bash
cost-router proxy --smoke
```

`proxy smoke PASS`와 `measured=false`를 확인하세요. 이 명령은 내 컴퓨터에서 임시 서버를 띄워 다음 세 가지 상황을 점검하고 요청 기록을 검증한 뒤 서버를 종료합니다.

1. 첫 모델의 응답이 검사를 통과합니다.
2. 첫 응답의 JSON 형식이 잘못돼 다음 모델이 답합니다.
3. 예산이 부족해 다음 시도를 HTTP `429`로 차단합니다. 모의 클라우드 호출 횟수는 늘지 않습니다.

`cost-router proxy --smoke --json`으로 실행하면 성공한 요청마다 `selected_model`이 나옵니다. 기본 설정에서는 `qwen2.5-coder:7b`와 `gpt-4.1-mini`가 표시됩니다. 두 답변 모두 모의 응답입니다. `python scripts/smoke_proxy.py`는 기본 제공 설정 세 가지를 모두 점검합니다.

## Ollama 연결하기

이제 `http://127.0.0.1:11434/v1`에서 Ollama를 실행해 두세요. `ollama list`로 `qwen2.5-coder:7b`와 `qwen2.5-coder:14b`가 모두 있는지 확인하세요. 두 모델의 주소 모두 내 컴퓨터를 가리키도록 유지하세요.

첫 번째 터미널에서 프록시를 실행하고 요청 기록을 남깁니다.

```bash
cost-router proxy --preset local-offline-only --port 8787 \
  --ledger proxy-ledger.jsonl
```

다른 터미널에서 `model: auto`로 요청을 보내면 설정에 지정한 순서대로 모델을 시도합니다.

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

    클라이언트 환경에 `python -m pip install openai`로 OpenAI SDK를 설치하세요. 아래 키는 SDK의 필수 입력란을 채우기 위한 임시 문자열입니다. 프록시의 시도 횟수만 확인할 수 있도록 클라이언트 재시도는 꺼 둡니다.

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

두 번째 모델이 답하면 `qwen2.5-coder:14b`, `local-strong`, 시도 횟수 `2`가 표시됩니다. **`Measured: true`는 로컬을 포함해 실제 서버를 쓰는 모드라는 뜻**입니다. 유료 API를 호출했다는 뜻은 아닙니다. 여기서는 로컬 모델의 토큰 단가를 0으로 두며 장비 비용은 계산하지 않습니다.

## 언제 다음 모델을 시도하나요?

`auto`에서는 연결 실패, 시간 초과, 2xx가 아닌 상태 코드, 잘못된 응답 형식, 도구 호출 없이 비어 있는 답변 중 하나라도 발생하면 다음 모델로 넘어갑니다. `response_format`을 `json_object` 또는 `json_schema`로 지정하면 JSON 문법 오류도 재시도 사유입니다. 스키마 일치 여부나 정답까지 검사하지는 않으므로 `{"answer":5}`도 통과할 수 있습니다.

| 응답 | 대처 방법 |
| --- | --- |
| `400 unsupported_stream` | `stream`을 생략하거나 `false`로 지정하세요. 프록시는 응답 전체를 받아 검사합니다. |
| `415 unsupported_media_type` | `Content-Type: application/json` 헤더를 보내세요. |
| `429 budget_gate_blocked` | `/v1/budget`을 확인하세요. 차단된 요청은 보내지 않았지만 이전 시도에는 비용이 들었을 수 있습니다. |
| `503 all_tiers_failed` | 모델 이름, 서버 주소, 실패 사유를 확인하세요. 검사를 통과한 응답이 없습니다. |

**다음 단계:** `Ctrl+C`로 프록시를 종료하고 `--ledger`로 남긴 [요청 기록](ledger.md)을 검증하세요.

```bash
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

`status: PASS`는 각 기록의 해시가 일치하고 `previous_hash`가 앞 기록의 `record_hash`와 이어지며, 저장된 토큰 수와 요율로 비용을 다시 계산한 값이 일치한다는 뜻입니다. 청구서와 대조한 결과는 아닙니다.

## 추가 설정

??? warning "프롬프트 외부 전송과 비용 발생을 허용할 때만 클라우드 사용"
    `cost-router proxy --list-presets`로 설정별 모델을 확인하세요. 프록시 환경에 `OPENAI_API_KEY`가 있으면 기본 설정인 `ollama-to-frontier`와 Apple Silicon용 `mlx-to-frontier`는 **클라우드로 프롬프트를 보낼 수 있습니다**. 키가 없으면 두 클라우드 모델을 모두 건너뜁니다.

    | 설정 | 첫 모델 | 다음 모델 순서 |
    | --- | --- | --- |
    | `local-offline-only` | Ollama 7B | Ollama 14B만 사용 |
    | `ollama-to-frontier` | `qwen2.5-coder:7b` | `gpt-4.1-mini` 다음 `gpt-5.4` |
    | `mlx-to-frontier` | `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` | `gpt-4.1-mini` 다음 `gpt-5.4` |

    로컬 전용 서버를 종료한 뒤 아래 명령 중 **하나만** 실행하세요.

    ```bash
    cost-router proxy --preset ollama-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    ```bash
    cost-router proxy --preset mlx-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    프록시는 유료 모델을 호출하기 전에 예상 비용이 프록시 실행 중의 누적 한도와 요청당 한도 안에 드는지 확인합니다. 어느 한도라도 넘으면 해당 호출을 보내지 않고 `429`(`budget_exceeded`)를 반환합니다. 프록시가 자체적으로 적용하는 한도이지 서비스 제공자의 청구 한도가 아닙니다.

??? example "서버 상태와 모델 목록, 지출 확인"
    ```bash
    curl -s http://127.0.0.1:8787/healthz
    curl -s http://127.0.0.1:8787/v1/models
    curl -s http://127.0.0.1:8787/v1/budget
    ```

    첫 번째 명령은 버전과 설정 이름, 예산을 보여 줍니다. 두 번째는 별칭과 단계별 모델 목록을 보여 줄 뿐 연결 여부는 확인하지 않습니다. 세 번째는 사용액과 예약액, 남은 예산, 처리 건수를 보여 줍니다.

    `X-Cost-Router-Attempts`에는 건너뛴 단계가 포함되지 않습니다. `X-Cost-Router-Estimated-Cost-Usd`는 탈락한 응답까지 포함해 보고된 사용량으로 계산합니다. `X-Cost-Router-Remaining-Budget-Usd`에는 남은 예산 또는 `unlimited`가 표시됩니다. `X-Cost-Router-Ledger-Hash`는 `--ledger`로 기록을 남겼을 때만 표시됩니다.

??? info "주소와 모델 변경, 클라이언트 인증"
    아래 접두사에 `_BASE_URL` 또는 `_MODEL`을 붙여 환경 변수를 지정하세요. 예를 들어 `COST_ROUTER_OLLAMA_MODEL`은 `ollama-to-frontier`의 첫 모델을 바꿉니다. `local-offline-only`에는 적용되지 않습니다.

    | 접두사 | 기본 주소 |
    | --- | --- |
    | `COST_ROUTER_LOCAL_FAST`, `COST_ROUTER_LOCAL_STRONG` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_OLLAMA` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_MLX` | `http://127.0.0.1:8080/v1` |
    | `COST_ROUTER_TIER2`, `COST_ROUTER_FRONTIER` | `https://api.openai.com/v1` |

    자격 증명은 설정 YAML이 아닌 환경 변수에 두세요. 프록시는 기본적으로 `127.0.0.1`에서만 연결을 받고 로컬 전용 모드에서 `Host`와 `Origin`을 확인합니다. 모델 서버의 리디렉션은 따르지 않습니다.

    로컬 외부에서 접속하려면 `--allow-remote-host`와 `--auth-token-env COST_ROUTER_PROXY_TOKEN`을 모두 지정하고 해당 환경 변수에 토큰을 설정해야 합니다. 인증을 켰다면 `/v1/` 요청에 `Authorization: Bearer <token>`을 보내거나 SDK의 `api_key`에 프록시 토큰을 넣으세요. 여기에 클라우드 키를 쓰지 마세요.
