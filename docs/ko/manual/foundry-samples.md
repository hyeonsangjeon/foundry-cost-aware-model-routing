---
hide: [navigation]
description: Azure AI Foundry에서 Model Router를 배포하고 호출하는 샘플 코드입니다. 모델을 고르는 코드, 비용을 계산하는 코드, 답을 채점하고 기록하는 코드도 하나씩 실행해 볼 수 있습니다.
---

# Foundry API 샘플 코드

이 사이트의 실험과 설명서에 나오는 기능을 Foundry API로 구현한 코드입니다. 모두 저장소의
[`samples/foundry`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/samples/foundry) 폴더에
있습니다. `--live` 없이 실행하면 Azure 대신 내 컴퓨터에서 도는 연습용 서버가 답하므로 Azure 계정이 필요 없고
무료입니다. `--live`를 붙이면 내 Azure 배포를 호출하고 요금이 나옵니다.

## 설치하고 첫 요청 보내기 {#first-call}

Python 3.11이나 3.12가 필요합니다. 저장소를 받아 가상 환경에 Foundry용 패키지와 함께 설치하고 첫 샘플을 실행합니다.
Windows에서는 WSL 터미널에서 실행합니다. uv를 쓰거나 이미 설치했다면 [오프라인 실험 시작하기](install.md#foundry-api)를
보세요.

```bash
git clone https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing
cd foundry-cost-aware-model-routing
python3.12 -m venv .venv  # 3.11이면 python3.11
source .venv/bin/activate
python -m pip install -e '.[foundry]'
python samples/foundry/first_call.py
```

```text
Offline replies. Nothing is sent to Azure (measured=false).

requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
time:      0.2 s
```

`requested`는 요청을 보낸 배포이고 `answered`는 답한 모델입니다. 라우터가 요청마다 모델을 하나 고르기 때문에 두
이름이 다릅니다. 그 아래에는 답으로 받은 코드가 이어서 나옵니다. 연습용 서버의 답과 토큰 수는 예시라서 이 출력으로
모델을 평가할 수는 없습니다.

요청을 보내는 코드는 아래 두 함수입니다. 실험에 쓴 클라이언트와 같은 요청을 보내고, 다른 Python 샘플도 대부분 이
함수를 불러 씁니다. 배포 이름은 요청의 `model`에 넣고, 답한 모델의 이름은 응답의 `model`에서 읽습니다.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:connect"


--8<-- "samples/foundry/foundry_client.py:ask"
```

두 함수와 함께 쓰는 `Reply` 클래스까지 전체 코드는 [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py)에 있습니다.

## 내 Azure 배포로 실행하기 {#live}

[배포와 권한을 준비](foundry-setup.md)한 다음, 저장소 최상위 폴더에 `.env` 파일을 만들고 리소스 주소와
라우터 배포 이름을 적습니다.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
```

`az login`으로 로그인하고 권한부터 확인합니다. 앞의 두 명령은 프롬프트를 보내지 않아 무료이고, 요금은 마지막
명령부터 나옵니다.

```bash
az login
python samples/foundry/check_access.py --live
python samples/foundry/first_call.py --live
```

다른 Python 샘플에도 `--live`를 붙일 수 있습니다. 라우터 대신 모델을 직접 호출하는 샘플에는 그 모델의 배포도 있어야
합니다. 배포가 없으면 오류의 마지막 줄에 필요한 배포 이름이 나옵니다. `record_calls.py`는 `--live`로 실행할 때 기록을
저장할 파일도 `--out`으로 지정해야 합니다.

샘플은 기본으로 실험 12와 같은 코딩 과제를 보냅니다. 실험 12에서는 요청 하나에 평균 $0.001(Cost)부터 $0.023(Quality)까지
들었습니다. 예산을 정하고 승인을 받아 측정하려면 샘플 대신 [실행 계획](run-plan.md)과 `cost-router benchmark run`을
쓰세요.

## 내 프로젝트에서 호출하기 {#own-project}

위의 샘플은 저장소의 코드를 함께 불러 씁니다. 내 프로젝트에서는 아래 파일 하나로 시작하면 됩니다. 필요한 패키지는
두 개입니다.

```bash
python -m pip install openai azure-identity
```

```python title="ask_router.py"
import os

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI

client = AzureOpenAI(
    azure_endpoint=os.environ["AZURE_AI_FOUNDRY_ENDPOINT"],
    api_version="2024-10-21",
    azure_ad_token_provider=get_bearer_token_provider(
        DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
    ),
    max_retries=0,  # a request that is sent again can be billed again
)

response = client.chat.completions.create(
    model="model-router",  # the name of your router deployment
    messages=[{"role": "user", "content": "Write slugify(title) in Python."}],
    max_completion_tokens=8192,
)
print("answered by", response.model)
print(response.choices[0].message.content)
```

먼저 아래 명령으로 무료로 시험합니다. Azure 대신 연습용 서버가 답합니다. 내가 짠 다른 Python 파일도 주소를
`AZURE_AI_FOUNDRY_ENDPOINT`에서 읽으면 같은 방법으로 시험할 수 있습니다. 다른 주소로 연결하려는 파일은 연결하기
전에 멈춥니다. 다만 그 파일이 따로 실행한 프로세스까지 막지는 못합니다. 연습용 서버는 채팅 완성 요청에만 답합니다.

```bash
# ask_router.py가 있는 폴더에서 실행 (저장소를 홈 폴더에 받았을 때의 경로)
python ~/foundry-cost-aware-model-routing/samples/foundry/offline_server.py --run ask_router.py
```

Azure를 호출하려면 `az login`으로 로그인하고 환경 변수 `AZURE_AI_FOUNDRY_ENDPOINT`에 리소스 주소를 넣은 다음
`python ask_router.py`를 실행합니다. 이 파일에는 `--live` 옵션이 없어서 실행하면 바로 요금이 나옵니다.

이 코드는 실험에서 쓴 `api-version` 주소로 호출합니다. v1 주소를 쓰는 코드와 필요한 역할은
[Foundry 접근 준비하기의 4단계](foundry-setup.md#first-request)에 있습니다.

## Azure에 배포하고 권한 주기 {#setup}

스크립트는 `--apply`를 붙여야 Azure 설정을 바꿉니다. 붙이지 않으면 보낼 명령만 출력합니다.

<div class="lab-files" markdown>

??? example "라우터 세 개와 직접 호출할 모델 배포하기 `create_deployments.sh`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/create_deployments.sh) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```bash
    --8<-- "samples/foundry/create_deployments.sh"
    ```

??? example "같은 배포를 Bicep으로 만들기 `model_router.bicep`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/model_router.bicep) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```typescript
    --8<-- "samples/foundry/model_router.bicep"
    ```

??? example "모델을 호출할 계정에 역할 주기 `grant_access.sh`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grant_access.sh) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```bash
    --8<-- "samples/foundry/grant_access.sh"
    ```

??? example "프롬프트를 보내지 않고 권한 확인하기 `check_access.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/check_access.py) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```python
    --8<-- "samples/foundry/check_access.py"
    ```

??? example "네 경로를 비교하는 실행 계획 작성하기 `four_routes.example.yaml`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml) / [비용 승인 전에 실행 계획 검토하기 페이지에서 설명 읽기](run-plan.md#foundry-api)

    ```yaml
    --8<-- "samples/foundry/four_routes.example.yaml"
    ```

</div>

## Model Router 호출하기 {#calls}

<div class="lab-files" markdown>

??? example "Python으로 요청하고 답한 모델 확인하기 `first_call.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py) / [실험 09 페이지에서 설명 읽기](../lab-notebook/09-live-routing-proof.md#foundry-api)

    ```python
    --8<-- "samples/foundry/first_call.py"
    ```

??? example "api-version이 없는 v1 주소로 호출하기 `first_call_v1.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call_v1.py) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```python
    --8<-- "samples/foundry/first_call_v1.py"
    ```

??? example "요청마다 라우팅 모드 바꾸기 (미리 보기) `mode_per_request.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/mode_per_request.py) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```python
    --8<-- "samples/foundry/mode_per_request.py"
    ```

??? example "curl로 호출하기 `first_call.sh`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.sh) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```bash
    --8<-- "samples/foundry/first_call.sh"
    ```

??? example "Node.js로 호출하기 `first_call.mjs`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.mjs) / [Foundry 접근 준비하기 페이지에서 설명 읽기](foundry-setup.md#foundry-api)

    ```javascript
    --8<-- "samples/foundry/first_call.mjs"
    ```

??? example "출력 한도 때문에 답이 비었는지 확인하기 `output_limit.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/output_limit.py) / [실험 11 페이지에서 설명 읽기](../lab-notebook/11-router-modes-void.md#foundry-api)

    ```python
    --8<-- "samples/foundry/output_limit.py"
    ```

??? example "대기 시간과 재시도할 오류 정하기 `timeout_and_retry.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/timeout_and_retry.py) / [실험 13 페이지에서 설명 읽기](../lab-notebook/13-router-modes-rate-card-gap.md#foundry-api)

    ```python
    --8<-- "samples/foundry/timeout_and_retry.py"
    ```

??? example "같은 프롬프트를 반복하고 캐시 토큰 기록하기 `cache_tokens.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/cache_tokens.py) / [프롬프트 캐시 분석 페이지에서 설명 읽기](prompt-cache-observed.md#foundry-api)

    ```python
    --8<-- "samples/foundry/cache_tokens.py"
    ```

</div>

## 모델 선택 방식 구현하기 {#approaches}

아래 샘플은 저장소에 있는 코딩 과제로 실행합니다. 내 코드로 옮길 때는 `load_task`를 내 프롬프트로, `grade`를 내 검사
코드로 바꿉니다. 비용 계산에는 이 저장소의 `router` 패키지를 쓰므로 저장소를 설치한 환경이 필요합니다.

<div class="lab-files" markdown>

??? example "저렴한 모델부터 시도하고 통과하면 멈추기 `try_in_order.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py) / [실험 01 페이지에서 설명 읽기](../lab-notebook/01-hero.md#foundry-api)

    ```python
    --8<-- "samples/foundry/try_in_order.py"
    ```

??? example "프롬프트 하나를 세 모델에 동시에 보내기 `call_in_parallel.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/call_in_parallel.py) / [실험 05 페이지에서 설명 읽기](../lab-notebook/05-ensemble-fanout.md#foundry-api)

    ```python
    --8<-- "samples/foundry/call_in_parallel.py"
    ```

??? example "과제 점수에 따라 순서대로 또는 동시에 보내기 `choose_approach.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py) / [실험 06 페이지에서 설명 읽기](../lab-notebook/06-fanout-dial.md#foundry-api)

    ```python
    --8<-- "samples/foundry/choose_approach.py"
    ```

??? example "난이도를 보고 모델 하나만 고르기 `pick_once.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/pick_once.py) / [실험 07 페이지에서 설명 읽기](../lab-notebook/07-model-router.md#foundry-api)

    ```python
    --8<-- "samples/foundry/pick_once.py"
    ```

??? example "과제 하나를 다섯 방식으로 비교하기 `compare_approaches.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py) / [실험 08 페이지에서 설명 읽기](../lab-notebook/08-arena.md#foundry-api)

    ```python
    --8<-- "samples/foundry/compare_approaches.py"
    ```

??? example "Cost, Balanced, Quality와 직접 호출 비교하기 `compare_routes.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) / [실험 12 페이지에서 설명 읽기](../lab-notebook/12-router-modes-measured.md#foundry-api)

    ```python
    --8<-- "samples/foundry/compare_routes.py"
    ```

??? example "로컬 모델을 먼저 쓰고 실패하면 Foundry로 보내기 `local_then_foundry.yaml`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/local_then_foundry.yaml) / [채팅 요청을 로컬 모델로 보내기 페이지에서 설명 읽기](openai-proxy.md#foundry-api)

    ```yaml
    --8<-- "samples/foundry/local_then_foundry.yaml"
    ```

</div>

## 비용 계산하고 결과 기록하기 {#results}

<div class="lab-files" markdown>

??? example "토큰 수와 요율표로 비용 계산하기 `calculate_cost.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py) / [측정 절차와 비교 기준 페이지에서 설명 읽기](measurement-protocol.md#foundry-api)

    ```python
    --8<-- "samples/foundry/calculate_cost.py"
    ```

??? example "돌아온 코드를 테스트로 채점하기 `grade_code.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py) / [측정 절차와 비교 기준 페이지에서 설명 읽기](measurement-protocol.md#foundry-api)

    ```python
    --8<-- "samples/foundry/grade_code.py"
    ```

??? example "예산을 넘기 전에 멈추기 `budget_limit.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/budget_limit.py) / [비용 승인 전에 실행 계획 검토하기 페이지에서 설명 읽기](run-plan.md#foundry-api)

    ```python
    --8<-- "samples/foundry/budget_limit.py"
    ```

??? example "호출 기록을 저장하고 나중에 검증하기 `record_calls.py`"
    [GitHub에서 보기](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py) / [실험 10 페이지에서 설명 읽기](../lab-notebook/10-measured-ledger.md#foundry-api)

    ```python
    --8<-- "samples/foundry/record_calls.py"
    ```

</div>
