# Foundry 접근 준비하기

[실험 결과를 읽거나](../lab-notebook/index.md) [저장해 둔 기록을 검증할](ledger.md) 때는 Azure 리소스가
필요 없습니다. Model Router에 직접 요청을 보내려면 라우터 배포 하나와 Microsoft Entra ID 인증부터
준비합니다. 나머지 배포는 무엇과 비교할지에 맞춰 추가하면 됩니다.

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
| 실험 11–13처럼 세 모드를 직접 호출과 비교 | 모드를 서로 다르게 설정한 라우터 배포 세 개와 직접 호출할 모델의 배포 하나가 필요합니다. 실험 11–13에서는 `gpt-5.6-sol`을 직접 호출했습니다. |
| 실험 10의 네 전략을 실제로 호출해 다시 비교 | 라우터 배포와 [역할별로 고른 모델](fleet.md)의 배포가 필요합니다. 실험 09와 10의 저장된 기록은 무료로 읽을 수 있습니다. |

### 라우터가 고르는 모델의 배포 {#5-selection}

라우터가 고르는 모델은 Claude를 제외하면 따로 배포하지 않아도 됩니다.
[실험 12](../lab-notebook/12-router-modes-measured.md)에서는 Cost 모드로 설정한 `model-router-cost`에 요청을
보냈고, 채점한 응답 68건에는 모두 `grok-4-1-fast-reasoning`이 답했다고 적혀 있었습니다. 이 결과를 얻는 데
Grok 배포는 필요 없었습니다. 라우터를 거치지 않고 Grok을 직접 호출해 비교하려면 Grok 배포가 있어야 합니다.

실험 12의 나머지 라우터 배포는 Balanced 모드인 `model-router`와 Quality 모드인 `model-router-quality`였습니다.
배포 이름을 이렇게 지어도 모드가 저절로 정해지지는 않습니다. 비교하기 전에 각 배포가 실제로 어떤 모드인지,
라우터가 어떤 모델을 고를 수 있는지 Azure에서 확인하고 모델 버전과 모드를 기록해 둡니다. 모델 목록을
제한했다면 그 목록도 함께 적습니다.

### 여러 모델을 동시에 호출할 때의 배포와 비용 {#4-fanout}

nano, mini, `gpt-5.4`에 같은 프롬프트를 직접 보내려면 배포가 세 개 필요합니다. 라우터에 보내면 요청 한 번에
모델 하나가 답하지만, 이렇게 직접 보내면 세 번 호출하므로 답을 하나만 쓰더라도 세 건의 비용이 모두 듭니다.
예산에도 모든 호출을 넣어야 합니다.

## 리소스와 접근 권한 준비하기

`cost-router`는 Azure 리소스를 만들어 주지 않습니다. 사용 승인을 받은 구독과 리전에서 필요한 모델을 쓸 수
있는지, 어떤 버전이 있고 할당량은 얼마나 되는지부터 알아봅니다.

1. Python 3.11 또는 3.12 환경에서 `python -m pip install -e '.[foundry]'`로 실제 호출에 필요한
   선택 패키지를 설치합니다. 오프라인 예시만 실행한다면 없어도 됩니다.
2. 모델을 호출할 계정이나 관리 ID에 리소스의 **Cognitive Services OpenAI User** 역할을 부여해 달라고
   관리자에게 요청합니다. Contributor 역할만으로는 모델을 호출할 수 없습니다. 배포 설정까지 조회하려면
   관리 API 읽기 권한도 필요합니다.
3. 내 컴퓨터에서는 `az login`으로 Microsoft Entra ID에 로그인하고, Azure에서 실행할 때는 관리 ID를 씁니다.
   리소스의 로컬 인증(키 인증)은 꺼 두고, 설정 파일에는 토큰이나 API 키를 넣지 마세요.

??? warning "관리자가 Azure 리소스를 조회하거나 만드는 명령"
    아래 명령은 Azure에 접속합니다. 리소스를 만들거나 권한을 바꾸거나 비용이 드는 작업은 반드시 승인을 받은
    뒤에 하세요. 꺾쇠 안에 넣을 실제 값과 명령 출력은 공개하면 안 됩니다.

    쓸 수 있는 리소스가 이미 있으면 그 리소스를 씁니다. 없으면 승인받은 리소스 그룹에 사용자 지정
    하위 도메인이 있는 Foundry 리소스(`AIServices`, `S0`)를 만들고 로컬 인증을 끕니다. 리소스가 준비되면
    다음 명령으로 어느 구독에 연결됐는지, 어떤 모델을 쓸 수 있고 어떤 배포가 이미 있는지 조회합니다.

    ```bash
    RG='<resource-group>'
    ACCOUNT='<resource-name>'
    az account show --query name -o tsv
    az cognitiveservices account list-models -g "$RG" -n "$ACCOUNT" -o table
    az cognitiveservices account deployment list -g "$RG" -n "$ACCOUNT" -o table
    ```

    다음은 배포를 새로 만들고 호출할 계정에 역할을 부여하는 예시입니다. 버전과 SKU, 용량에는 그 리전에서
    승인받은 값을 넣고, 배포를 만든 뒤에는 포털에서 라우팅 모드를 확인합니다.

    ```bash
    az cognitiveservices account deployment create -g "$RG" -n "$ACCOUNT" \
      --deployment-name model-router --model-format OpenAI \
      --model-name model-router --model-version '<available-version>' \
      --sku-name '<approved-sku>' --sku-capacity '<capacity>'
    az role assignment create --assignee-object-id '<caller-object-id>' \
      --assignee-principal-type User --role 'Cognitive Services OpenAI User' \
      --scope '<resource-id>'
    ```

    관리 ID에 역할을 주려면 `User` 대신 `ServicePrincipal`을 지정합니다. 변경 사항이 반영되기까지
    몇 분 걸릴 수 있습니다.

## 실행 계획과 실제 호출 설정 맞추기 {#7-code}

`cost-router config init`을 한 번 실행하면 `.foundry.local.yaml`이 생깁니다. 이 파일에서 아래 값을 내 환경에
맞게 고치고 나머지 필드는 그대로 둡니다. 엔드포인트에는 프로젝트 URL이나 개별 배포의 경로가 아닌
**리소스의 HTTPS 주소**를 적습니다.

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
`.env`에 이 세 값을 계획과 똑같이 적어야 합니다. 셸에 이미 설정해 둔 환경 변수가 있으면 `.env`보다
우선하니 그 값도 함께 맞춥니다.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
AZURE_AI_FOUNDRY_AUTH=entra
AZURE_AI_FOUNDRY_API_VERSION=2024-10-21
```

`cost-router foundry status`는 `.env`와 환경 변수에 있는 설정만 보여 줍니다. `credentialed: yes`는 필요한
값이 채워졌다는 표시이고, 토큰이 유효한지는 이 명령으로 알 수 없습니다. `.foundry.local.yaml`과 `.env`는
둘 다 Git에 올리지 마세요. 진단 결과를 공유하기 전에는 호스트, ID, 배포 이름, URL 쿼리, 키 일부, 비공개
요율을 지워야 합니다.

??? note "프롬프트를 보내지 않고 Azure에서 권한 확인하기 (선택)"
    Azure에 접속해도 되는 환경이면 `cost-router doctor --config .foundry.local.yaml --check-identity`로
    권한까지 점검할 수 있습니다. 데이터를 조회하기만 하고, 결과는 세 항목으로 나뉘어 나옵니다.

    | 항목 | 확인하는 내용 |
    | --- | --- |
    | `token_acquired` | Microsoft Entra 토큰을 받을 수 있는지 |
    | `data_plane_rbac_verified` | 모델 목록을 조회할 권한이 있는지. 모델을 실제로 호출해 보지는 않습니다. |
    | `deployment_config_verified` | 라우터의 모드나 직접 호출할 모델의 이름과 버전이 계획과 같은지 |

    배포 설정은 관리 API의 `2026-07-15-preview` 버전으로 조회하며, 위에서 적은 모델 호출용 API 버전과는
    별개입니다. 계획에 라우터 모드를 적지 않았으면 Balanced로 보고 대조합니다. `unknown`으로 남은 항목은
    비교를 시작하기 전에 해결해야 합니다.

## 과제에 참고 문서를 붙일 때 {#2-kb}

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
