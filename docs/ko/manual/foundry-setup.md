# Foundry 접근 준비하기

[실험 결과를 읽거나](../lab-notebook/index.md) [저장해 둔 기록을 검증할](ledger.md) 때는 Azure 리소스가
필요 없습니다. Model Router에 직접 요청을 보내려면 라우터 배포 하나와 Microsoft Entra ID 인증부터
준비합니다. 나머지 배포는 무엇과 비교할지에 맞춰 추가하면 됩니다. 이미 있는 Foundry 리소스에 배포를 만들고
첫 답을 받는 과정은 [Foundry API로 구현하기](#foundry-api)에 단계별로 적었습니다.

## 예시 설정을 오프라인에서 점검하기

`cost-router`를 설치했으면 저장소 최상위 폴더에서 다음 명령으로 예시 설정을 점검합니다.
로컬 파일과 패키지 설치 여부만 검사하고, 로그인하거나 프롬프트를 보내지는 않습니다.

```bash
cost-router doctor --config foundry.example.yaml
```

출력은 다음 세 줄로 끝납니다.

```text
token_acquired = false
data_plane_rbac_verified = unknown
deployment_config_verified = unknown
```

`unknown`은 확인하지 않았다는 뜻입니다. 이 명령은 Azure에 접속하지 않으므로 토큰을 받거나 권한과 배포
설정을 조회하지 않습니다. 예시 파일에는 실제 엔드포인트가 없어서 종료 코드 1로 끝납니다. 호출에 필요한
패키지를 설치하지 않았을 때도 마찬가지이고, 둘 다 인증에 실패했다는 뜻은 아닙니다. 어떤 요청이 나갈지만
궁금하면 [실행 계획을 미리 출력해](run-plan.md) 보면 됩니다.

## 목적별로 필요한 배포 {#6-per-experiment}

| 목적 | 필요한 것 |
| --- | --- |
| 실험 01–08을 오프라인에서 다시 실행 | 로컬 데이터만 있으면 됩니다. `mini-fast`, `balanced-pro` 같은 이름은 예제용으로 지은 것이라 배포할 필요가 없습니다. |
| 라우팅 모드 한 가지만 시험 | Azure Model Router 배포 하나가 필요합니다. 이 페이지의 예시에서는 이름을 `model-router`로 적었습니다. |
| 실험 11–13처럼 세 모드를 직접 호출과 비교 | 실험 11–13에서는 모드를 서로 다르게 설정한 라우터 배포 세 개와 직접 호출할 `gpt-5.6-sol` 배포 하나를 썼습니다. 라우터 배포를 하나만 두고 [요청마다 모드를 정하는 방법](#mode-per-request)도 있습니다(미리 보기). |
| 실험 10의 네 전략을 실제로 호출해 다시 비교 | 라우터 배포와 [역할별로 고른 모델](fleet.md)의 배포가 필요합니다. 실험 09와 10의 저장된 기록은 무료로 읽을 수 있습니다. |

### 라우터가 고르는 모델의 배포 {#5-selection}

라우터가 고르는 모델은 Claude를 제외하면 따로 배포하지 않아도 됩니다.
[실험 12](../lab-notebook/12-router-modes-measured.md)에서는 Cost 모드로 설정한 `model-router-cost`에 요청을
보냈고, 채점한 응답 68건에는 모두 `grok-4-1-fast-reasoning`이 답했다고 적혀 있었습니다. 이 결과를 얻는 데
Grok 배포는 필요 없었습니다. 라우터를 거치지 않고 Grok을 직접 호출해 비교하려면 Grok 배포가 있어야 합니다.
라우터가 고른 모델의 배포가 같은 리소스에 이미 있으면 라우터가 그 배포로 요청을 보내기도 합니다(미리 보기).
이런 요청도 그 배포의 분당 한도에 들어갑니다.

실험 12의 나머지 라우터 배포는 Balanced 모드인 `model-router`와 Quality 모드인 `model-router-quality`였습니다.
배포 이름을 이렇게 지어도 모드가 저절로 정해지지는 않습니다. 비교하기 전에 각 배포가 실제로 어떤 모드인지,
라우터가 어떤 모델을 고를 수 있는지 Azure에서 확인하고 모델 버전과 모드를 기록해 둡니다. 모델 목록을
제한했다면 그 목록도 함께 적습니다.

### 여러 모델을 동시에 호출할 때의 배포와 비용 {#4-fanout}

nano, mini, `gpt-5.4`에 같은 프롬프트를 직접 보내려면 배포가 세 개 필요합니다. 라우터에 보내면 요청 한 번에
모델 하나가 답하지만, 이렇게 직접 보내면 세 번 호출하므로 답을 하나만 쓰더라도 세 건의 비용이 모두 듭니다.
예산에도 모든 호출을 넣어야 합니다.

## 리소스와 접근 권한 준비하기

`cost-router`는 Azure 리소스를 만들어 주지 않습니다. 아래 샘플 스크립트도 배포를 만들고 역할을 주기만 하므로
Foundry 리소스는 미리 있어야 합니다. 승인받은 구독과 리전에 쓸 수 있는 리소스가 있으면 그 리소스를 쓰고,
없으면 아래 명령으로 만듭니다.

??? example "Foundry 리소스를 새로 만드는 명령"

    ```bash
    az login
    az group create --name '<resource-group>' --location '<region>'
    az cognitiveservices account create --yes --kind AIServices --sku S0 \
      --resource-group '<resource-group>' --location '<region>' \
      --name '<resource>' --custom-domain '<resource>'
    ```

    `<region>`에는 `koreacentral`이나 `eastus2`처럼 Model Router를 쓸 수 있는 리전을 넣습니다
    ([전체 리전 목록](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router-models)).
    Azure CLI가 없으면 먼저 설치합니다(아래 2번). 승인받은 리소스 그룹이 이미 있으면 `az group create`는
    건너뜁니다. `--custom-domain`에 적은 이름은 리소스 주소(`https://<resource>.openai.azure.com/`)의 앞부분이
    됩니다. Microsoft Entra ID로 인증하려면 이 옵션을 꼭 넣어야 합니다. 이미 쓰이고 있는 이름이면 다른 이름으로
    바꿉니다. 자세한 내용은
    [Microsoft 문서](https://learn.microsoft.com/en-us/azure/ai-services/multi-service-resource)에 있습니다.

1. [저장소를 받아 가상 환경을 만든](install.md) 다음, 저장소 최상위 폴더에서
   `python -m pip install -e '.[foundry]'`로 Azure 호출에 필요한 선택 패키지를 설치합니다. Python은 3.11이나
   3.12여야 합니다. `cost-router`의 오프라인 예시에는 없어도 되지만, 아래 Python 샘플은 오프라인으로 실행할
   때도 이 패키지를 씁니다.
2. Azure CLI를 설치합니다. 내 컴퓨터에서는 `az login`으로 로그인한 Microsoft Entra ID 계정을 쓰고, Azure에서
   실행할 때는 관리 ID를 씁니다. 리소스의 로컬 인증(키 인증)은
   [꺼 두고](https://learn.microsoft.com/en-us/azure/ai-services/disable-local-auth), 설정 파일에는 토큰이나 API 키를
   넣지 마세요.
3. 내 계정에 어떤 역할이 있는지 확인합니다. Contributor는 배포를 만들 수는 있어도 역할을 주거나 모델을
   호출하지는 못합니다. 내 역할로 할 수 없는 단계는 관리자에게 부탁합니다.

    | 하려는 일 | 필요한 역할 |
    | --- | --- |
    | 배포 만들기 | Contributor 또는 리소스를 변경할 수 있는 다른 역할 |
    | 계정에 역할 주기 | Owner 또는 역할을 할당할 수 있는 다른 역할 |
    | 모델 호출하기, 배포 설정 조회하기 | **Cognitive Services OpenAI User** |
    | v1 주소로 호출하기(4단계의 v1 탭과 5단계) | **Foundry User** |

리소스나 배포를 만드는 일, 권한을 바꾸는 일, 비용이 드는 호출은 반드시 승인을 받은 뒤에 하세요.

## Foundry API로 구현하기 {#foundry-api}

앞의 준비가 끝났으면 1단계부터 차례로 따라 합니다. 4단계에서 첫 답을 받고, 5단계는 선택입니다. 명령은 모두
저장소 최상위 폴더에서 실행합니다.

1, 2단계의 셸 스크립트는 옵션 없이 실행하면 필요한 ID만 조회하고 Azure에 보낼 명령을 출력합니다. `--apply`를
붙여야 설정을 바꿉니다. 3단계부터 쓰는 샘플은 옵션 없이 실행하면 내 컴퓨터에서 도는 연습용 서버가 대신 답하고,
`--live`를 붙여야 Azure에 접속합니다. 요금은 4단계에서 `--live`로 요청을 보낼 때 처음 나옵니다.

### 1. 배포 만들기 {#create-deployments}

먼저 로그인해서 이 리소스에서 쓸 수 있는 모델과 버전, 이미 있는 배포를 조회합니다. `<resource-group>`과
`<resource>`에는 내 리소스 그룹과 Foundry 리소스의 이름을 넣습니다. 여기서 정한 `RG`와 `ACCOUNT`는 뒤에서도
쓰므로 같은 셸에서 이어서 실행하세요. 할당량은 아래 마지막 명령으로 봅니다. `limit`에서 `used`를 뺀 값이 남은
양입니다. 배포마다 60(분당 6만 토큰)씩 쓰고, 남은 양이 모자라면 배포를 만들 수 없습니다.

```bash
az login
export RG='<resource-group>' ACCOUNT='<resource>'

# 연결된 구독, 쓸 수 있는 모델과 버전, 이미 있는 배포
az account show --query name -o tsv
az cognitiveservices account list-models -g "$RG" -n "$ACCOUNT" -o table \
  --query "[].{name:name, version:version, skus:to_string(skus[].name)}"
az cognitiveservices account deployment list -g "$RG" -n "$ACCOUNT" -o table

# 이 리전의 할당량(limit)과 이미 쓴 양(used)
az cognitiveservices usage list -o table \
  --location "$(az cognitiveservices account show -g "$RG" -n "$ACCOUNT" --query location -o tsv)" \
  --query "[].{name:name.value, used:currentValue, limit:limit}"
```

[`create_deployments.sh`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/create_deployments.sh)는
라우터 배포 세 개를 Cost, Balanced, Quality 모드로 하나씩 만들고, 샘플이 직접 호출하는 모델 `gpt-5.6-sol`,
`gpt-5.4`, `gpt-5.4-mini`, `gpt-5.4-nano`도 배포합니다. 4단계의 첫 요청에는 이 중에서 `model-router` 하나만
있으면 됩니다.

같은 이름의 배포가 이미 있으면 스크립트가 **설정을 덮어씁니다**. 조회한 목록에 같은 이름이 있는지 먼저 보고,
그대로 둬야 하거나 필요 없는 배포는 파일에서 그 배포를 만드는 줄을 지웁니다. 버전과 SKU(`GlobalStandard`)도 이
리전에서 쓸 수 있고 승인받은 값인지 보고, 다르면 고칩니다. 그런 다음 아래 두 탭 중 한 가지 방법으로 배포를
만듭니다.

=== "Azure CLI"

    ```bash
    bash samples/foundry/create_deployments.sh           # 보낼 명령만 출력
    bash samples/foundry/create_deployments.sh --apply   # Azure에 배포 만들기
    ```

    ```bash title="samples/foundry/create_deployments.sh"
    --8<-- "samples/foundry/create_deployments.sh:router"
    ```

    ??? example "직접 호출할 모델 네 개를 배포하는 부분"

        ```bash title="samples/foundry/create_deployments.sh"
        --8<-- "samples/foundry/create_deployments.sh:direct"
        ```

=== "Bicep"

    [`model_router.bicep`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/model_router.bicep)은
    같은 배포를 만들고, 실행한 계정에 Cognitive Services OpenAI User 역할까지 줍니다. 그래서 역할을 할당할
    권한이 있어야 합니다. 이 파일로 배포했으면 2단계에서 이 역할을 따로 주지 않아도 됩니다. 2단계의 스크립트로
    이 역할을 먼저 줬다면 이 파일을 실행할 때 `RoleAssignmentExists` 오류가 납니다.

    ```bash
    # 무엇이 바뀌는지 보기
    az deployment group what-if --resource-group "$RG" \
      --template-file samples/foundry/model_router.bicep --parameters account="$ACCOUNT"

    # Azure에 배포를 만들고 역할 주기
    az deployment group create --resource-group "$RG" \
      --template-file samples/foundry/model_router.bicep --parameters account="$ACCOUNT"
    ```

    ```typescript title="samples/foundry/model_router.bicep"
    --8<-- "samples/foundry/model_router.bicep:bicep"
    ```

출력에는 구독 ID가 들어 있으니, 꺾쇠 자리에 넣은 값과 함께 공개하지 마세요. 배포를 만드는 것은 무료이고, 요금은
요청을 보낼 때 토큰 단위로 나옵니다.

배포마다 분당 토큰 한도가 있고, 환경 변수 `CAPACITY`(Bicep에서는 매개변수 `capacity`)로 정합니다. 단위가
1,000토큰이라 기본값 60은 분당 6만 토큰입니다. 벤치마크를 돌리기 전이나 요청 제한 오류(HTTP 429)가 자주 나올
때는 값을 높입니다. 할당량이 모자라 스크립트가 중간에 멈췄다면 값을 낮춰서 다시 실행합니다. 이미 만든 배포에도
새 값이 적용됩니다.

### 2. 모델을 호출할 계정에 역할 주기 {#grant-access}

[`grant_access.sh`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grant_access.sh)는
로그인한 계정에 이 리소스의 Cognitive Services OpenAI User 역할을 줍니다. 첫 번째 명령으로 내용을 확인한 뒤,
누구에게 줄지에 따라 두 번째나 세 번째 명령을 실행합니다. `<object-id>`에는 역할을 받을 계정의 개체 ID를 넣고,
관리 ID에 줄 때는 환경 변수 `PRINCIPAL_TYPE=ServicePrincipal`도 지정합니다.

```bash
bash samples/foundry/grant_access.sh                         # 보낼 명령만 출력
bash samples/foundry/grant_access.sh --apply                 # 로그인한 계정에 역할 주기
bash samples/foundry/grant_access.sh '<object-id>' --apply   # 다른 계정에 역할 주기
```

위의 역할은 실험에서 쓴 `api-version` 주소로 호출할 때 필요합니다. v1 주소로 Model Router를 호출하는 계정에는
Foundry User 역할을 주라고 Microsoft 문서에 나와 있습니다. 4단계의 v1 탭이나 5단계까지 실행하려면 아래 명령으로
Foundry User도 줍니다. 이름이 바뀌고 있는 역할이라 명령에는 이름 대신 ID를 적었습니다.

```bash
ROLE=53ca6127-db72-4b80-b1b0-d745d6d5456d bash samples/foundry/grant_access.sh --apply   # Foundry User
```

```bash title="samples/foundry/grant_access.sh"
--8<-- "samples/foundry/grant_access.sh:grant"
```

역할을 할당할 권한이 없으면 `--apply` 없이 실행해서 출력된 명령을 관리자에게 보내고 실행을 부탁합니다. 역할이나
배포 설정을 바꾸면 적용되기까지 몇 분 걸릴 수 있습니다.

### 3. `.env`를 채우고 접근 권한 확인하기 {#check-access}

저장소 최상위 폴더에 `.env` 파일을 만들고 리소스 주소와 라우터 배포 이름을 적습니다. 여기서 주소는 프로젝트
URL이나 개별 배포의 경로가 아닌 **리소스의 HTTPS 주소**입니다.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
```

[`check_access.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/check_access.py)는
로그인이 되는지, 이 계정으로 리소스에 접근할 수 있는지 확인합니다. 설정만 조회하고 프롬프트는 보내지 않으므로
무료입니다. 아래 두 번째 명령처럼 리소스 ID를 함께 넘기면 배포마다 라우팅 모드도 보여 줍니다. 리소스 ID는
`grant_access.sh`를 옵션 없이 실행하면 나오는 명령에서 `--scope` 뒤에 있습니다.

```bash
python samples/foundry/check_access.py --live
python samples/foundry/check_access.py --live --resource-id '<resource-id>'
```

`access: ok`가 나오면 4단계로 갑니다. `access: no`는 대개 역할이 없거나 아직 적용되지 않았다는 뜻입니다. 역할이
있는데도 `access: no`가 나오면 리소스의 네트워크 규칙이 접속을 막고 있는지 봅니다. 두 번째 명령의 목록에서
`routing` 설정이 없는 라우터는 기본 모드인 Balanced로 나옵니다.

??? example "접근 권한을 확인하는 코드"

    ```python title="samples/foundry/check_access.py"
    --8<-- "samples/foundry/check_access.py:check"
    ```

### 4. 첫 요청 보내기 {#first-request}

네 탭 모두 같은 코딩 과제를 같은 라우터 배포에 보내므로 하나만 골라 실행하면 됩니다. 먼저 연습용 서버로 실행해
보고, 그다음 `--live`를 붙여 내 배포를 호출합니다.

=== "Python"

    [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)는
    실험에서 쓴 `api-version=2024-10-21` 주소로 호출하므로, 실험과 같은 요청을 보낼 때 씁니다. 클라이언트를
    만드는 코드와 `ask` 함수는 [샘플 코드 페이지](foundry-samples.md#first-call)에 있습니다.

    ```python title="samples/foundry/first_call.py"
    --8<-- "samples/foundry/first_call.py:call"
    ```

    ```bash
    python samples/foundry/first_call.py          # 연습용 서버로 무료 실행
    python samples/foundry/first_call.py --live   # 내 Azure 배포 호출 (요금 발생)
    ```

=== "v1 주소"

    코드를 새로 짠다면 [Microsoft 문서](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router-apis)에서
    먼저 안내하는 v1 주소를 쓰세요. [`first_call_v1.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call_v1.py)처럼
    `api-version` 없이 호출하고, 토큰은 `https://ai.azure.com/.default` 범위로 받습니다.

    ```python title="samples/foundry/first_call_v1.py"
    --8<-- "samples/foundry/first_call_v1.py:v1"
    ```

    ```bash
    python samples/foundry/first_call_v1.py          # 연습용 서버로 무료 실행
    python samples/foundry/first_call_v1.py --live   # 내 Azure 배포 호출 (요금 발생)
    ```

    `--deployment auto`를 붙이면 라우터 배포가 없어도 Model Router를 호출합니다(미리 보기). HTTP 401이나 403이
    나오면 2단계에서 Foundry User 역할까지 줬는지 확인합니다.

=== "curl"

    SDK 없이 요청을 그대로 보거나 셸에서 시험할 때는
    [`first_call.sh`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.sh)를 씁니다. 이
    스크립트는 `.env`를 읽지 않으므로, `--live`로 실행하기 전에 아래 두 번째 명령으로 `.env`를 셸에 불러옵니다.

    ```bash title="samples/foundry/first_call.sh"
    --8<-- "samples/foundry/first_call.sh:curl"
    ```

    ```bash
    bash samples/foundry/first_call.sh          # 연습용 서버로 무료 실행
    set -a; . ./.env; set +a                    # .env를 셸에 불러오기
    bash samples/foundry/first_call.sh --live   # 내 Azure 배포 호출 (요금 발생)
    ```

=== "Node.js"

    Node.js 앱에서 호출할 때는
    [`first_call.mjs`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.mjs)를
    참고합니다. 호출하는 주소는 Python 탭과 같고, Node.js 22 이상이 필요합니다.

    ```javascript title="samples/foundry/first_call.mjs"
    --8<-- "samples/foundry/first_call.mjs:js"
    ```

    ```bash
    npm install --no-save openai @azure/identity

    # 연습용 서버로 무료 실행
    node samples/foundry/first_call.mjs
    # 내 Azure 배포 호출 (요금 발생)
    node --env-file=.env samples/foundry/first_call.mjs --live
    ```

```text title="연습용 서버로 실행한 first_call.py의 출력"
requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
```

`answered`는 응답의 `model` 값이고, 라우터가 골라서 답한 모델의 이름입니다. 위에 나온 모델과 토큰 수는 연습용
서버가 지어낸 예시입니다. `--live`로 실행하면 내 배포가 돌려준 값이 나옵니다. 내 프로젝트에 그대로 넣을 수 있는
코드는 [샘플 코드 페이지](foundry-samples.md#own-project)에 있습니다.

### 5. 요청마다 라우팅 모드 정하기 (미리 보기) {#mode-per-request}

실험 11–13에서는 모드마다 라우터 배포를 하나씩 썼습니다. 배포 하나로 세 모드를 모두 쓰려면 요청마다 모드를
적습니다. v1 주소로 보내는 요청에 `Foundry-Features: ModelRouterControls=V1Preview` 헤더와 `routing_config`를
넣으면, 라우터가 배포에 설정된 모드 대신 요청에 적힌 모드를 씁니다. [Microsoft 문서](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router-routing-controls)에
나온 미리 보기 기능이고, 실험에서는 쓰지 않았습니다.

```python title="samples/foundry/mode_per_request.py"
--8<-- "samples/foundry/mode_per_request.py:mode"
```

```bash
python samples/foundry/mode_per_request.py          # 연습용 서버로 무료 실행
python samples/foundry/mode_per_request.py --live   # 내 Azure 배포를 세 번 호출 (요금 발생)
```

```text title="연습용 서버의 출력"
cost      answered by grok-4-1-fast-reasoning
balanced  answered by gpt-5.4-2026-03-05
quality   answered by gpt-5.5-2026-04-24
```

위의 모델 이름은 연습용 서버가 정해진 목록에서 고른 예시입니다. 전체 코드는
[`mode_per_request.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/mode_per_request.py)에
있고, 다른 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에 모아 두었습니다.

## 실행 계획과 실제 호출 설정 맞추기 {#7-code}

`cost-router config init`을 한 번 실행하면 `.foundry.local.yaml`이 생깁니다. 이 파일에서 아래 값을 내 환경에
맞게 고치고 나머지 필드는 그대로 둡니다. 엔드포인트에는 [3단계](#check-access)에서 `.env`에 적은 리소스 주소를
그대로 적습니다. 1단계에서 만든 라우터 세 개와 `gpt-5.6-sol`을 비교한다면 `config init` 대신, 네 배포가 이미
적혀 있는 [`four_routes.example.yaml`을 복사해서](run-plan.md#foundry-api) 써도 됩니다.

```yaml
foundry:
  auth: entra
  endpoint_kind: azure_openai
  azure_openai_endpoint: https://<resource>.openai.azure.com/
  api_version: "2024-10-21"
```

비교 전략(arm)마다 Azure에 만든 배포의 이름을 `arms[].deployment`에 그대로 적습니다. 배포 설정이 계획과
같은지도 대조하려면 `foundry.deployment_evidence.management_resource_id`에 Azure 리소스 ID를 넣습니다.
이 ID는 공개하지 마세요. 계획을 다 작성할 때까지는 `template: true`로 둡니다.

계획 미리보기는 YAML에서 설정을 읽고 `.env`는 읽지 않습니다. 실제로 호출할 때 CLI는 배포 이름을 계획에서
가져오지만, 호스트와 인증 방식, API 버전은 YAML 대신 환경 변수에서 읽습니다. 그래서 비공개로 두는
`.env`에 이 세 값을 계획과 똑같이 적어야 합니다. 주소는 3단계에서 적었으니 인증 방식과 API 버전만 더합니다.
셸에 이미 설정해 둔 환경 변수가 있으면 `.env`보다 우선하니 그 값도 함께 맞춥니다.

```dotenv
AZURE_AI_FOUNDRY_AUTH=entra
AZURE_AI_FOUNDRY_API_VERSION=2024-10-21
```

`cost-router foundry status`는 `.env`와 환경 변수에 있는 설정만 보여 줍니다. `credentialed: yes`는 필요한
값이 채워졌다는 표시이고, 토큰이 유효한지는 이 명령으로 알 수 없습니다. `.foundry.local.yaml`과 `.env`는
둘 다 Git에 올리지 마세요. 진단 결과를 공유하기 전에는 호스트, ID, 배포 이름, URL 쿼리, 키 일부, 비공개
요율을 지워야 합니다.

??? note "프롬프트를 보내지 않고 계획과 Azure 배포 대조하기 (선택)"
    Azure에 접속해도 되는 환경이면 `cost-router doctor --config .foundry.local.yaml --check-identity`로
    3단계의 권한 확인을 다시 하고, 배포가 계획과 같은지도 점검합니다. 데이터를 조회하기만 하고, 결과는 세 항목으로
    나뉘어 나옵니다.

    | 항목 | 확인하는 내용 |
    | --- | --- |
    | `token_acquired` | Microsoft Entra 토큰을 받을 수 있는지 |
    | `data_plane_rbac_verified` | 모델 목록을 조회할 권한이 있는지. 모델을 실제로 호출해 보지는 않습니다. |
    | `deployment_config_verified` | 라우터의 모드나 직접 호출할 모델의 이름과 버전이 계획과 같은지 |

    배포 설정은 관리 API의 `2026-07-15-preview` 버전으로 조회하며, 위에서 적은 모델 호출용 API 버전과는
    별개입니다. 계획에 라우터 모드를 적지 않았으면 Balanced로 보고 대조합니다. 대소문자는 구분하지 않으므로
    계획의 `Cost`와 1단계 스크립트의 `cost`는 같은 모드입니다. `unknown`으로 남은 항목은 비교를 시작하기 전에
    해결해야 합니다.

## 과제에 참고 문서 붙이기 {#2-kb}

저장소의 실험에는 검색 인덱스가 필요 없습니다. 직접 만든 과제에 문서를 붙이려면 Azure AI Search와 임베딩,
늘어난 입력 토큰의 비용을 예산에 따로 잡아야 합니다. 실행 도구는 문서를 검색해 주지 않고, 검색과 임베딩 비용을
모델 호출 비용에 더하지도 않습니다.

### 모든 모델에 같은 자료 보내기 {#3-system-prompt}

1. 승인을 받은 뒤, 사용이 허용된 문서를 단락으로 나눠 임베딩을 만듭니다. 인덱스는 임베딩 크기에 맞추는데,
   `text-embedding-3-large`의 기본값은 3,072차원입니다. 인덱스에는 `id`, `content`, `contentVector`를
   저장합니다. Search가 임베딩 리소스를 직접 호출한다면 Search의 관리 ID에 그 리소스에만 적용되는
   권한을 줍니다.
2. 질문도 임베딩해서 열람이 허용된 단락을 찾고 출처를 함께 저장합니다. 비교 전략이나 반복 회차가 달라도
   같은 자료를 보내야 합니다.
3. 참고 자료와 출력 조건을 과제의 `system_prompt`에 넣습니다. [Foundry 어댑터](foundry-live.md)를 직접 쓰는
   코드에서는 `ArenaTask.system`에 넣습니다. 유료 호출을 승인하기 전에 외부로 나갈 내용을 확인하세요.

설정을 마쳤으면 [실행 계획](run-plan.md)에서 프롬프트와 배포, 예산을 검토하고 호출할지 정합니다.
