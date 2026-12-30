# Foundry 접근 준비하기

[실험을 둘러보거나](../lab-notebook/index.md) [저장된 기록을 검증할](ledger.md)
때는 **Azure 리소스가 필요 없습니다**. 직접 Model Router에 요청을 보낼 때는
라우터 배포 하나와 Microsoft Entra ID로 시작하세요. 나머지 배포는 비교하려는 대상에
맞춰 추가하면 됩니다.

## 예시 설정을 오프라인에서 점검하기

`cost-router`를 설치했다면 저장소 최상위 폴더에서 실행하세요.
로컬 파일과 필요한 패키지를 확인할 뿐 로그인하거나 프롬프트를 보내지 않습니다.

```bash
cost-router doctor --config foundry.example.yaml
```

출력에서 다음 세 줄을 찾으세요.

```text
token_acquired = false
data_plane_rbac_verified = unknown
deployment_config_verified = unknown
```

`unknown`은 **아직 확인하지 않았다**는 뜻입니다. 엔드포인트를 채우지 않았거나
선택 패키지가 없어도 종료 코드 1이 나올 수 있습니다. 인증에 실패했다는 의미는
아닙니다. 실행할 내용만 궁금하다면 [계획을 미리 확인하세요](run-plan.md).

## 어떤 배포가 필요할까? {#6-per-experiment}

| 목적 | 필요한 것 |
| --- | --- |
| 실험 01–08의 오프라인 비교 재현 | 로컬 데이터만 있으면 됩니다. `mini-fast`, `balanced-pro` 등은 가상의 모델 이름입니다. |
| 한 가지 라우팅 모드 시험 | Azure Model Router 배포 하나가 필요합니다. 예: `model-router`. |
| 실험 11–13처럼 라우팅 모드와 고정 모델 비교 | 설정이 다른 라우터 배포 세 개와 직접 호출할 모델 배포 하나가 필요합니다. 기존 실험에서는 `gpt-5.6-sol`을 직접 호출했습니다. |
| 기존 네 전략 비교를 실제로 다시 실행 | 라우터와 [선택한 역할](fleet.md)에 맞는 직접 호출용 배포가 필요합니다. 실험 09–10의 기록만 읽으면 무료입니다. |

### 라우터가 고른 모델도 따로 배포해야 하나요? {#5-selection}

아닙니다. [실험 12](../lab-notebook/12-router-modes-measured.md)에서는
**Cost** 모드로 설정한 `model-router-cost`에 요청했습니다. 채점한 응답 68건 모두
`grok-4-1-fast-reasoning`이 답했다고 기록돼 있습니다. 이때 Grok을 따로 배포할
필요는 없었습니다. Grok을 직접 호출해 비교하려면 별도 배포가 필요합니다.

나머지 라우터 배포는 `model-router`(**Balanced**)와 `model-router-quality`(**Quality**)였습니다.
**배포 이름만으로 모드가 정해지지 않습니다.** Azure에서 실제 설정과 선택 가능한
모델을 확인하고 비교 전에 모델 버전, 모드, 허용한 모델 목록의 제한 사항을 남기세요.

### 여러 모델을 동시에 부르면 무엇이 달라지나요? {#4-fanout}

nano, mini, `gpt-5.4`에 직접 보내려면 배포가 세 개 필요합니다. 한 답변만 남겨도
세 건의 비용이 듭니다. 라우터에 한 번 보내 모델 하나를 고르게 하는 것과 다릅니다.
예산에는 모든 호출을 포함하세요.

## 리소스와 접근 권한 준비하기

승인된 구독과 지역에서 모델별 제공 여부, 버전, 할당량부터 확인하세요.
`cost-router`가 Azure 리소스를 만들어 주지는 않습니다.

1. Python 3.11 또는 3.12 환경에서 `python -m pip install -e '.[foundry]'`로
   선택 패키지를 설치합니다. 오프라인 예시에는 필요 없습니다.
2. 관리자에게 요청해 호출 주체에 해당 리소스의 **Cognitive Services OpenAI User**
   역할을 부여합니다. Contributor만으로는 모델을 호출할 수 없습니다.
   배포 설정을 조회하려면 관리 API 읽기 권한도 필요합니다.
3. 로컬에서는 `az login`으로 Microsoft Entra ID에 로그인하고 Azure에서는 관리 ID를
   사용하세요. 키를 쓰는 로컬 인증은 끄고 설정 파일에 토큰이나 API 키를 넣지 마세요.

??? warning "관리자용: Azure 리소스 확인 또는 생성"
    다음 명령은 Azure에 접속합니다. 리소스를 만들거나 권한을 변경하거나 비용을
    지출하기 전에 반드시 명시적으로 승인을 받으세요. 꺾쇠 안의 값은 로컬에서만
    바꾸세요. 가능하면 기존 리소스를 사용합니다. 새로 만들어야 한다면 승인된 그룹에
    사용자 지정 하위 도메인이 있는 Foundry 리소스(`AIServices`, `S0`)를 만들고
    로컬 인증을 비활성화하세요.

    ```bash
    RG='<resource-group>'
    ACCOUNT='<resource-name>'
    az account show --query name -o tsv
    az cognitiveservices account list-models -g "$RG" -n "$ACCOUNT" -o table
    az cognitiveservices account deployment list -g "$RG" -n "$ACCOUNT" -o table
    ```

    다음은 **새 배포**를 만드는 예시입니다. 해당 지역에서 승인된 버전, SKU, 용량을
    지정하고 포털에서 라우팅 모드를 확인하세요.

    ```bash
    az cognitiveservices account deployment create -g "$RG" -n "$ACCOUNT" \
      --deployment-name model-router --model-format OpenAI \
      --model-name model-router --model-version '<available-version>' \
      --sku-name '<approved-sku>' --sku-capacity '<capacity>'
    az role assignment create --assignee-object-id '<caller-object-id>' \
      --assignee-principal-type User --role 'Cognitive Services OpenAI User' \
      --scope '<resource-id>'
    ```

    관리 ID라면 `User` 대신 `ServicePrincipal`을 지정하세요. 변경 사항이 반영되기까지
    몇 분 걸릴 수 있습니다. 명령 출력은 공개하지 마세요.

## 계획과 실제 호출 설정 맞추기 {#7-code}

`cost-router config init`을 한 번 실행해 `.foundry.local.yaml`을 만듭니다.
예시의 다른 필드는 남겨 두고 아래 값을 수정하세요. 프로젝트 URL이나 개별 배포 경로가
아닌 **리소스의 HTTPS 엔드포인트**를 씁니다.

```yaml
foundry:
  auth: entra
  endpoint_kind: azure_openai
  azure_openai_endpoint: https://<resource>.openai.azure.com/
  api_version: "2024-10-21"
```

`arms[].deployment`마다 Azure의 배포 이름을 정확히 적습니다. 배포 설정까지 확인하려면
`foundry.deployment_evidence.management_resource_id`에 Azure 리소스 ID를 넣고
비공개로 관리하세요. 계획을 다 작성하기 전까지는 `template: true`를 유지합니다.

계획 미리보기는 YAML을 읽고 **`.env`는 읽지 않습니다.** 실제 호출을 맡은 CLI
클라이언트는 환경 변수도 읽습니다. 비공개 `.env`에 호스트와 인증 방식, API 버전을
계획과 똑같이 적으세요. 셸에서 내보낸 값이 `.env`보다 우선하므로 함께 확인합니다.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
AZURE_AI_FOUNDRY_AUTH=entra
AZURE_AI_FOUNDRY_API_VERSION=2024-10-21
```

`cost-router foundry status`는 로컬 설정만 읽습니다. `credentialed: yes`여도
유효한 토큰을 받았다는 뜻은 아닙니다. 두 파일 모두 Git에 올리지 마세요.
진단 결과를 공유하기 전에는 호스트, ID, 배포 이름, URL 쿼리, 키 일부와 비공개 단가를 지우세요.

??? note "선택 사항: 프롬프트를 보내지 않고 온라인에서 권한 확인하기"
    Azure 접속이 허용된 환경에서
    `cost-router doctor --config .foundry.local.yaml --check-identity`를 실행하세요.
    데이터를 조회만 하며 세 가지를 따로 확인합니다.

    | 항목 | 확인하는 내용 |
    | --- | --- |
    | `token_acquired` | Microsoft Entra 토큰을 받을 수 있는가? |
    | `data_plane_rbac_verified` | 모델 목록을 조회할 권한이 있는가? 실제 추론 호출을 시험하지는 않습니다. |
    | `deployment_config_verified` | 라우터 모드나 직접 호출할 모델의 이름과 버전이 계획과 일치하는가? |

    배포 확인에는 앞에서 설정한 추론용 API가 아니라 관리 API `2026-07-15-preview`를
    사용합니다. 계획에 라우터 모드를 지정하지 않았다면 Balanced를 기준으로 대조합니다.
    `unknown`으로 남은 항목은 비교하기 전에 확인하세요.

## 선택 사항: 참고 문서 제공하기 {#2-kb}

저장소의 실험에는 검색 인덱스가 필요 없습니다. 직접 만든 과제에 문서를 쓰려면
Azure AI Search, 임베딩, 추가 입력 토큰 비용을 따로 잡으세요. 실행 도구는 문서를
검색하거나 검색과 임베딩 비용을 추론 비용에 더하지 않습니다.

### 모든 모델에 같은 자료 전달하기 {#3-system-prompt}

1. 승인을 받은 뒤 사용이 허용된 문서를 단락으로 나누고 임베딩을 만듭니다.
   인덱스를 임베딩 크기에 맞추고(`text-embedding-3-large`의 기본값은 3,072차원)
   `id`, `content`, `contentVector`를 저장합니다. Search가 임베딩 리소스를 직접
   호출한다면 해당 리소스에 한해 Search의 관리 ID에 접근 권한을 부여하세요.
2. 질문을 임베딩해 열람이 허용된 단락을 찾고 출처를 함께 보관합니다.
   전략과 반복 회차가 달라도 같은 참고 자료를 사용하세요.
3. 참고 자료와 출력 조건을 과제의 `system_prompt`에 넣습니다.
   [기존 어댑터](foundry-live.md)라면 `ArenaTask.system`에 넣습니다.
   유료 호출을 승인하기 전에 외부로 나갈 내용을 확인하세요.

[실행 계획 미리보기](run-plan.md)에서 프롬프트, 배포, 예산을 확인한 뒤 호출 여부를 결정하세요.
