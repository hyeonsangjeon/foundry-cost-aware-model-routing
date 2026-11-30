# OpenAI 호환 로컬 프록시

OpenAI SDK 클라이언트에서 `base_url` 한 줄만 바꾸면 로컬 프록시를 거쳐 요청을 보낼 수
있습니다. 프록시는 먼저 빠른 로컬 모델(Ollama 또는 Apple Silicon MLX)을 시도하고, 응답을
검증한 뒤 실패한 경우에만 클라우드 프런티어 모델로 에스컬레이션합니다. 호출 전 지출
한도(예산 게이트)로 과금을 사전에 막고, 모든 요청을 해시 체인 비용 원장에 기록합니다.

!!! info "정직 라벨 — `measured=true`와 `measured=false` 구분"
    - **오프라인 스모크 테스트**(`cost-router proxy --smoke` 또는
      `python scripts/smoke_proxy.py`)는 로컬 스텁 업스트림을 호출하므로 모든 응답 헤더와
      원장 기록에 `measured=false`가 붙습니다.
    - **실제 업스트림 호출**(Ollama, Apple Silicon MLX, 클라우드 프런티어 API)은 응답
      헤더와 원장 기록에 `measured=true`가 붙습니다.
    - 스모크 실행 결과가 실측 지출로 섞이지 않도록 출처를 항상 명시합니다.

## 1. 드롭인 엔드포인트

프록시는 기본적으로 `127.0.0.1`에서 OpenAI Chat Completions 형식을 그대로 받으므로 Python,
TypeScript, `curl` 클라이언트가 `base_url`만 바꿔 바로 연결할 수 있습니다.

| 메서드 | 경로 | 역할 |
| --- | --- | --- |
| `POST` | `/v1/chat/completions` | 설정된 티어 순서대로 JSON 채팅 완성 요청(`Content-Type: application/json` 필수)을 라우팅하고, 결과를 검증해 실패 시 상위 티어로 재시도하며, 예산 한도 확인과 원장 기록을 수행합니다. |
| `GET` | `/v1/models` | `auto` 라우팅 별칭과 설정된 티어 모델을 OpenAI 모델 목록 형식으로 반환합니다. |
| `GET` | `/v1/budget` | 누적 지출, 설정된 지출 한도, 남은 USD 예산, 요청 횟수를 반환합니다. |
| `GET` | `/healthz` | 상태, 버전, 활성 프리셋 이름, 현재 예산 스냅샷(`status`, `version`, `preset`, `budget`)을 반환하는 상태 확인 엔드포인트입니다. |

### Python OpenAI SDK 빠른 시작

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8787/v1",
    api_key="local-no-key-needed",
)

response = client.chat.completions.create(
    model="auto",
    messages=[
        {"role": "system", "content": "간결하게 답하세요."},
        {"role": "user", "content": "HTTP 429 백프레셔 동작을 설명해 주세요."},
    ],
)
print(response.choices[0].message.content)
```

`api_key="local-no-key-needed"`는 OpenAI SDK의 클라이언트 측 필수 입력 검증만 통과시키기
위한 자리표시자이며 실제 API 키를 앱 코드에 넣지 않습니다. 클라우드 업스트림용 키는 프록시
프로세스의 환경 변수(`OPENAI_API_KEY`)에서만 읽습니다.

### `curl`로 모델·예산·상태 확인하기

```bash
curl -s http://127.0.0.1:8787/healthz
curl -s http://127.0.0.1:8787/v1/models
curl -s http://127.0.0.1:8787/v1/budget
```

## 2. 기본 제공 프리셋과 환경 변수

별도 YAML을 작성하지 않고 바로 실행할 수 있도록 세 가지 프리셋을 기본 제공합니다.
클라우드 티어는 선택 항목으로 선언되어 있어 `OPENAI_API_KEY`가 설정되지 않으면 자동으로
건너뜁니다.

| 프리셋 | 1단계 (우선 시도) | 에스컬레이션 티어 | 주요 용도 |
| --- | --- | --- | --- |
| `ollama-to-frontier` | `local-ollama` — 로컬 Ollama (`qwen2.5-coder:7b`, 토큰 비용 `$0.00`) | 선택적 `cloud-low-cost`(`gpt-4.1-mini`) → `cloud-frontier`(`gpt-5.4`) | 워크스테이션/서버 GPU에서 로컬 우선으로 처리하고 어려운 요청만 클라우드로 올릴 때 |
| `mlx-to-frontier` | `local-mlx` — 로컬 Apple Silicon MLX (`mlx-community/Qwen2.5-Coder-7B-Instruct-4bit`, 토큰 비용 `$0.00`) | 선택적 `cloud-low-cost`(`gpt-4.1-mini`) → `cloud-frontier`(`gpt-5.4`) | Apple Silicon Mac에서 온디바이스 추론을 먼저 시도하고 검증 실패 시에만 클라우드로 올릴 때 |
| `local-offline-only` | `local-fast` — 로컬 Ollama (`qwen2.5-coder:7b`) | `local-strong` — 로컬 Ollama (`qwen2.5-coder:14b`), 외부 호출 없음 | 외부 API 전송 없이 프롬프트를 로컬호스트 안에만 머무르게 해야 할 때 |

### 실행 명령

```bash
# Ollama 로컬 우선 -> 클라우드 프런티어 에스컬레이션 ($5.00 한도, 원장 기록)
cost-router proxy \
  --preset ollama-to-frontier \
  --port 8787 \
  --budget-usd 5.00 \
  --ledger proxy-ledger.jsonl

# Apple Silicon MLX 로컬 우선 -> 클라우드 프런티어 에스컬레이션
cost-router proxy \
  --preset mlx-to-frontier \
  --port 8787 \
  --budget-usd 5.00

# 외부 호출 없이 완전 로컬 라우팅 (로컬 7B -> 로컬 14B)
cost-router proxy \
  --preset local-offline-only \
  --port 8787
```

### 환경 변수

프리셋의 기본 엔드포인트와 모델은 표준 환경 변수로 덮어쓸 수 있습니다. 비밀 자격 증명은
프로세스 환경 변수에서만 읽으며, 프리셋 YAML 로더는 인라인 비밀 키(`api_key`, `token`,
`secret`, `password` 등)를 로드 시점에 거절합니다.

| 변수 | 역할 | 기본값 / 예시 값 |
| --- | --- | --- |
| `COST_ROUTER_OLLAMA_BASE_URL` | 로컬 Ollama OpenAI 호환 엔드포인트 주소 | `http://127.0.0.1:11434/v1` |
| `COST_ROUTER_OLLAMA_MODEL` | 1단계에서 시도할 로컬 Ollama 모델 이름 | `qwen2.5-coder:7b` |
| `COST_ROUTER_MLX_BASE_URL` | 로컬 Apple Silicon MLX 서버 주소 | `http://127.0.0.1:8080/v1` |
| `COST_ROUTER_MLX_MODEL` | 1단계에서 시도할 로컬 Apple Silicon MLX 모델 식별자 | `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` |
| `OPENAI_API_KEY` | 클라우드 에스컬레이션 티어 호출 시 프록시가 사용하는 인증 키 | *(셸 환경 변수로 export)* |
| `COST_ROUTER_FRONTIER_BASE_URL` | 프런티어 OpenAI 호환 업스트림 기본 URL | `https://api.openai.com/v1` |
| `COST_ROUTER_FRONTIER_MODEL` | 에스컬레이션 시 호출할 클라우드 프런티어 모델 식별자 | `gpt-5.4` |
| `COST_ROUTER_PROXY_TOKEN` | `--auth-token-env COST_ROUTER_PROXY_TOKEN`으로 지정하는 프록시 베어러 토큰 환경 변수 예시(루프백 외 바인딩 시 `--allow-remote-host`와 함께 필수) | *(셸 환경 변수로 export)* |

선택적 중간 클라우드 티어 및 완전 로컬 티어 재정의 변수(`COST_ROUTER_TIER2_BASE_URL`,
`COST_ROUTER_TIER2_MODEL`, `COST_ROUTER_LOCAL_FAST_BASE_URL`,
`COST_ROUTER_LOCAL_FAST_MODEL`, `COST_ROUTER_LOCAL_STRONG_BASE_URL`,
`COST_ROUTER_LOCAL_STRONG_MODEL`)도 함께 지원합니다.

## 3. 호출 전 지출 한도(예산 게이트)

`--budget-usd`를 지정하면 프록시는 과금되는 업스트림을 부르기 **전에** 지출 한도를 먼저
확인합니다. 누적 지출에 이번 호출 예상 비용을 더했을 때 한도를 넘으면 업스트림으로 요청을
보내지 않고 즉시 `HTTP 429`와 오류 유형 `budget_exceeded`, 코드 `budget_gate_blocked`
응답을 돌려줍니다.

```json
{
  "error": {
    "message": "proxy budget exceeded (max_budget_usd_exceeded): requested $0.008160, remaining $0.000100, cap $0.000100",
    "type": "budget_exceeded",
    "code": "budget_gate_blocked",
    "param": null
  }
}
```

업스트림 HTTP 요청이 로컬호스트 밖으로 나가기 전에 차단하므로 거절된 요청은 외부 과금을
발생시키지 않습니다(`$0.00`). 현재 누적 지출과 남은 예산은 언제든 `GET /v1/budget`으로
조회할 수 있습니다.

## 4. 응답 검증과 에스컬레이션

로컬 모델이 HTTP 200을 돌려주더라도 답이 쓸 만하다고 보장할 수 없습니다. 프록시는 1단계
응답을 호출자에게 넘기기 전에 세 가지 결정론적 검사를 실행하고, 하나라도 실패하면 다음
티어로 에스컬레이션합니다.

1. **HTTP 또는 전송 오류** — 로컬 런타임 미실행으로 인한 연결 실패, 타임아웃, 2xx가 아닌
   상태 코드.
2. **빈 출력** — `choices`가 비었거나 어시스턴트 메시지 본문이 공백인 경우.
3. **`json_object` 요청의 잘못된 JSON** — 호출자가
   `response_format: {"type": "json_object"}`를 지정했을 때 어시스턴트 응답을 JSON으로
   파싱해 보고, 파싱에 실패하면 깨진 문자열을 그대로 돌려주지 않고 상위 티어로 다시 시도합니다.

```python
response = client.chat.completions.create(
    model="auto",
    response_format={"type": "json_object"},
    messages=[{"role": "user", "content": "{\"status\": \"ok\"} 형식의 JSON만 반환하세요."}],
)
```

거절된 시도까지 포함해 모든 업스트림 호출 횟수가 `X-Cost-Router-Attempts`와 원장에
기록되므로, 에스컬레이션에 든 비용과 시도 내역이 가려지지 않습니다.

## 5. 관측성 응답 헤더

`POST /v1/chat/completions` 응답마다 라우팅·비용·예산·무결성 헤더가 함께 내려오므로
호출자나 API 게이트웨이가 응답 본문을 뜯지 않고도 라우팅 결과를 로깅할 수 있습니다.

| 헤더 | 의미 |
| --- | --- |
| `X-Cost-Router-Selected-Model` | 최종 채택된 응답을 생성한 업스트림 모델 식별자 |
| `X-Cost-Router-Selected-Tier` | 활성 프리셋에서 채택된 모델의 티어 라벨(예: `local-ollama`, `local-mlx`, `local-fast`, `local-strong`, `cloud-low-cost`, `cloud-frontier`) |
| `X-Cost-Router-Attempts` | 이 요청을 처리하며 실행한 총 업스트림 시도 횟수(1단계 통과 시 `1`, 에스컬레이션 시 `2` 이상) |
| `X-Cost-Router-Escalated` | 첫 티어에서 상위 티어로 에스컬레이션했으면 `true`, 아니면 `false` |
| `X-Cost-Router-Estimated-Cost-Usd` | 기록된 토큰 usage와 적용 요율표로 계산한 요청 비용(USD) |
| `X-Cost-Router-Remaining-Budget-Usd` | 이번 요청을 반영한 뒤 `--budget-usd` 한도에서 남은 예산(USD, 상한 미설정 시 `unlimited`) |
| `X-Cost-Router-Ledger-Hash` | 이 요청의 해시 체인 원장 레코드를 봉인한 SHA-256 해시 |
| `X-Cost-Router-Measured` | 실제 업스트림 호출이면 `true`, 로컬 스텁 스모크 실행이면 `false` |

## 6. 해시 체인 프록시 원장과 비용 재생 검증

`--ledger proxy-ledger.jsonl`을 지정하면 모든 프록시 요청이 추가 전용(append-only) 해시
체인 JSONL 원장에 기록됩니다. 각 줄에는 선택 모델, 티어, 시도 횟수, 에스컬레이션 여부,
토큰 usage, 요율 스냅샷, `measured` 라벨, `previous_hash`, `record_hash`가 담깁니다.

체인 무결성과 기록된 usage 기준 비용 재생(replay) 검증은 다음 명령으로 실행합니다.

```bash
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

`proxy-verify`는 세 가지를 검증합니다.

- **체인 연속성** — 각 레코드의 `previous_hash`가 직전 레코드의 `record_hash`와 일치하는지
  확인합니다.
- **변조 감지** — 어느 레코드라도 단 한 바이트만 수정하면 해시 검증이 즉시 실패합니다.
- **결정론적 비용 재생** — 저장된 토큰 수와 요율 스냅샷으로 USD 비용을 다시 계산해 기록된
  금액과 일치하는지 대조합니다.

오프라인 트랙과 실측 트랙이 공유하는 원장 구조는 [감사 원장](ledger.md)을 참고하세요.

## 7. 키 없는 오프라인 스모크 테스트

API 키, 클라우드 호출, 로컬 모델 다운로드 없이도 로컬 통과·검증 실패 뒤 에스컬레이션·`HTTP 429`(`type: budget_exceeded`, `code: budget_gate_blocked`) 차단·`X-Cost-Router-*` 헤더·원장 검증까지 전체 프록시 경로를 한 번에 점검할 수 있습니다.

```bash
cost-router proxy --smoke
```

독립 스모크 스크립트를 직접 실행해도 같은 경로를 검증합니다.

```bash
python scripts/smoke_proxy.py
```

스모크 실행은 루프백 포트에 로컬 스텁 업스트림을 띄워 모든 분기를 실행하고, 생성된 원장을
`proxy-verify`로 확인한 뒤 프로세스를 깔끔하게 정리합니다. 모든 스모크 레코드는
`measured=false`(`X-Cost-Router-Measured: false`)로 표시됩니다.

## 8. 범위 안내와 보안 경계

- **v1에서는 `stream: false` 고정** — v1 프록시는 응답을 채택하거나 에스컬레이션하기 전에
  빈 출력 여부와 `json_object` JSON 유효성을 검사해야 하므로 완성된 응답을 버퍼링합니다.
  `stream: true` 요청은 검증을 우회하지 않고 HTTP 400(`unsupported_stream`)으로 명확히
  거절합니다.
- **기본 로컬호스트 바인딩과 원격 바인딩 이중 요건** — 서버는 기본적으로 `127.0.0.1`에만
  바인딩되며, 루프백(`127.0.0.1`, `localhost`, `::1`) 바깥 주소에 바인딩하려면
  `--allow-remote-host`와 함께 `--auth-token-env`로 비어 있지 않은 베어러 토큰 환경 변수를
  **둘 다** 지정해야 합니다(예: `export COST_ROUTER_PROXY_TOKEN="<random-secret>"` 뒤
  `cost-router proxy --host 0.0.0.0 --allow-remote-host --auth-token-env COST_ROUTER_PROXY_TOKEN`).
  `--auth-token-env`가 활성화되면 호출자는 `Authorization: Bearer <token>` 헤더(또는
  OpenAI SDK의 `api_key`)로 토큰을 전달해야 합니다.
- **`Content-Type: application/json` 필수 검증** — `POST /v1/chat/completions`는
  `Content-Type: application/json` 헤더를 필수로 요구하며, JSON 미디어 타입이 아니거나 누락된
  요청은 본문을 파싱하기 전에 거절합니다.
- **루프백 모드 DNS 리바인딩·CSRF 방어** — 루프백으로 동작할 때 프록시는 들어오는 `Host`와
  `Origin` 헤더를 검사해 비루프백 호스트나 교차 출처 브라우저 요청을 차단함으로써 DNS
  리바인딩과 교차 사이트 요청 위조(CSRF)를 막습니다.
- **업스트림 HTTP 리다이렉트 거절** — 업스트림의 3xx HTTP 리다이렉트를 자동으로 따라가지
  않고 거절하므로, `Authorization`이나 `api-key` 자격 증명이 다른 출처로 전달되지 않습니다.
- **YAML 파일에 자격 증명 인라인 금지** — 프리셋·정책·요율 YAML에는 API 키나 토큰을
  넣지 않습니다. 클라우드 및 프록시 자격 증명은 `OPENAI_API_KEY`와 `--auth-token-env`로
  지정한 환경 변수에서만 읽습니다.
- **정직한 라벨 분리** — 로컬 스텁 스모크 테스트는 항상 `measured=false`, 실제 Ollama·Apple
  Silicon MLX·클라우드 호출은 `measured=true`로 기록됩니다.

## 관련 문서

- [CLI 레퍼런스](cli.md)
- [감사 원장](ledger.md)
- [라우팅 모드 실측 결과](routing-measured-results.md)
- [정직함 규약](../honesty.md)
