# 대시보드에서 모델 선택 확인하기

브라우저에서 과제 하나를 골라 라우터가 어떤 모델을 왜 선택했는지 확인해 보세요. 공개 데모는 저장된 데이터를 읽습니다. 설치나 로그인 없이 볼 수 있고 모델을 새로 호출하지 않습니다.

## 모의 실험 살펴보기

[과제 100개 자동 재생하기](/foundry-cost-aware-model-routing/ko/demo/?run=1)

1. 과제마다 가장 비싼 모델을 썼을 때의 **$2.23**과 라우터가 선택한 답만 계산한 **$1.66**을 비교하세요. 두 방식 모두 모의 검사에서 100개를 통과했습니다. 실패한 시도와 선택하지 않은 후보까지 254번의 시도를 전부 더하면 **$3.36**입니다.
2. **이 모델을 선택한 이유**에서 `t-0078`을 고르세요. 첫 후보 `mini-fast`가 통과해 `balanced-pro`나 `deep-reasoner`는 시도하지 않았습니다. 모두 실제 배포 이름이 아닌 예시입니다.
3. **과제 하나 비교**를 누르세요. 기본 예제 `t-0003`은 `1h30m`을 초로 바꾸는 문제입니다. 첫 후보 `swift-coder`가 모의 컴파일과 테스트에서 실패합니다. 순서대로 시도할 때는 다음 후보 `balanced-pro`가 통과하면 멈춥니다.

네 가지 방식 비교에서는 사람이 직접 작성한 과제 5개의 검사 결과를 씁니다. 따라서 과제 번호가 같아도 100개 전체에 대해 생성한 결과와 다를 수 있습니다. 둘 다 `measured=false`이며 응답 시간도 추정치입니다. [네 가지 방식의 차이](head-to-head.md)를 살펴보세요.

## 과거 Azure 실측 결과 읽기

[실험 12 열기](/foundry-cost-aware-model-routing/ko/demo/?view=measured)에서 **요청한 배포**와 **실제로 답한 모델**을 비교하세요. `measured=true`는 당시 유료로 실행한 기록이라는 뜻입니다. 화면을 열어도 다시 실행되지 않습니다.

| 요청 | 채점한 응답에서 확인한 모델 |
| --- | --- |
| 비용 우선 모드(`model-router-cost`) | 68건 모두 `grok-4-1-fast-reasoning` |
| 직접 호출(`gpt-5.6-sol`) | 72건 모두 `gpt-5.6-sol` |

비용 우선 모드는 **24개 과제 중 23개**를 통과했습니다. 과제마다 세 번씩 시도한 72건 중 68건을 채점했고 4건은 시간 초과로 모델별 집계에서 빠졌습니다. [전체 결과](routing-measured-results.md)도 이 실험에 한정됩니다. 비용은 기록된 토큰 수와 고정 요율로 계산한 값이며 Azure 청구액이 아닙니다.

## 내 컴퓨터에서 오프라인으로 실행하기

[CLI 설치](install.md)를 마쳤다면 저장소 최상위 폴더에서 서버를 실행하세요.

```bash
cost-router serve
```

터미널에 표시된 주소를 여세요. 기본 주소는 `http://127.0.0.1:8000/`이며 포트가 사용 중이면 다른 포트가 표시됩니다. 주소 끝에 `?run=1` 또는 `?autorun`을 붙이면 자동으로 재생됩니다. `cost-router hero --serve`를 쓰면 자동 재생 주소가 바로 나옵니다. 종료하려면 `Ctrl+C`를 누르세요.

다른 터미널에서 서버 상태를 확인하세요.

```bash
curl -s http://127.0.0.1:8000/healthz
```

`status: ok`와 `offline: true`가 나오면 정상입니다. 예제 5개와 전체 100개를 번갈아 살펴보세요. [배포 모델 선택 화면](fleet.md)에서는 과거 비교 기록도 볼 수 있습니다(`provenance=recorded`, `measured=false`). 역할을 바꿔도 기록의 숫자가 달라지거나 선택한 모델이 호출되지는 않습니다.

## 유료 Azure 실행 승인하기 {#approved-run}

유료 실행은 별도의 로컬 화면에서 진행합니다. [Foundry 접근 권한](foundry-setup.md)과 Azure CLI를 준비하고, 배포 모델과 프롬프트, 요율표, 예산을 [실행 계획](run-plan.md)에 지정하세요. 기본 템플릿 그대로는 실행할 수 없습니다.

```bash
az login
cost-router benchmark plan --config .foundry.local.yaml
cost-router dashboard --live --config .foundry.local.yaml
```

1. 터미널에 출력된 로컬 주소를 여세요. 세션 토큰이 들어 있으므로 주소를 공유하지 마세요. 로그인은 브라우저 화면이 아니라 터미널에서 진행합니다.
2. 검토한 계획의 `plan_hash`와 화면의 값이 같은지 확인하세요. 프롬프트와 검증 규칙, 배포 모델, 반복 횟수, 재시도 한도, 예산을 확인합니다. 화면에서는 긴 프롬프트가 잘리므로 승인 전에 [전문을 미리 확인하세요](customize.md). 예산을 바꾸려면 **계획 파일을 수정한 뒤** 서버를 다시 시작하고 계획을 재검토하세요.
3. **지출을 승인할 때만** 승인란에 체크하고 **승인 후 실행(approve & run)** 버튼을 누르세요. 화면을 열기만 해서는 실행되지 않습니다. `--config`가 없으면 서버가 유료 실행을 거부합니다.
4. 진행 상황과 비용을 확인하세요. 중단해도 이미 보낸 요청은 취소되지 않을 수 있습니다. `replay ok`, `summary matches`, `measured`가 모두 `true`여야 실행과 검증을 마친 실측 결과입니다. 일부만 실행한 기록도 검증 자체는 통과할 수 있습니다. 결과 파일은 `results/cockpit/<run-id>/`에 저장됩니다.

## 대시보드의 다른 기능

??? info "비교 결과 읽는 법"
    - 정책 표에는 과제 유형별 후보 순서가 나옵니다. 비용과 통과율 그래프는 최저가 모델만 쓰기, 최고가 모델만 쓰기, [처음에 한 번만 선택하기](../lab-notebook/07-model-router.md), 실패한 뒤 재시도하기, 모든 후보 비교하기를 보여 줍니다. 여기서 `coverage`는 과제 통과율입니다.
    - [정책 비교](../lab-notebook/03-coverage-cliff.md): 비싼 후보를 제외한 `cost-cut` 예제에서는 통과율이 100%에서 67%로 떨어집니다.
    - [후보 비교 기준](../lab-notebook/06-fanout-dial.md): 과제 6개에서 `compare_min_value`를 0에서 1.01로 높이면 [전체 비교에 드는 추가 비용](../lab-notebook/05-ensemble-fanout.md)이 약 $0.36에서 $0으로 줄어듭니다. 선택한 답의 비용은 그대로이며 순서대로 재시도하는 비용은 남습니다.
    - 실험별로 비용과 통과 기준을 확인할 수 있습니다. 공개 데모의 실행 이력은 저장된 예제이며 내 컴퓨터에서 실행한 기록이 아닙니다.

??? example "로컬 서버에 요청 보내기"
    | 요청 | 결과 |
    | --- | --- |
    | `GET /` 또는 `GET /dashboard` | 대시보드 HTML |
    | `GET /healthz`, `GET /policy` | 서버 상태 또는 과제 유형별 모델 순서 |
    | `GET /replay?synth=true` | 과제 100개의 선택 과정과 요약. 쿼리를 생략하면 5개 |
    | `GET /compare?task=t-0003` | 한 문제를 네 가지 방식으로 비교한 결과 |
    | `GET /regression`, `GET /fanout-sweep` | 정책 또는 후보 비교 기준에 따른 결과 |
    | `GET /experiments` | 오프라인 지표와 검사 결과 |
    | `GET /experiment?name=curated` | 오프라인 실험 하나를 실행하고 이력에 추가 |
    | `GET /metrics/history` | 로컬 실행 이력 |
    | `GET /fleet`, `POST /fleet/run` | 배포 목록 조회 또는 역할 검증 후 과거 기록 반환 |
    | `POST /route`, `POST /batch-route` | JSON의 `task` 하나 또는 `tasks` 여러 개에 맞는 모델 선택 |

    ```bash
    curl -s "http://127.0.0.1:8000/replay?synth=true" | head -c 400
    ```

??? example "정적 데모 내보내기와 컨테이너 실행"
    ```bash
    python scripts/build_static_site.py cost-router-dashboard ko
    ```

    내보낸 데모는 상대 경로로 JSON을 읽으며 읽기 전용인 실험 12 기록도 포함합니다. 영어판은 `ko` 대신 `en`을 쓰세요. 배포 모델 선택과 유료 실행은 지원하지 않습니다.

    오프라인 서버를 Docker로 실행하려면 `make docker-build` 다음에 `make docker-run`을 실행하세요. 기본 포트는 8000입니다.
