# 대시보드에서 모델 선택 확인하기

대시보드에서는 과제를 하나씩 골라 라우터가 어떤 모델을 왜 선택했는지 볼 수 있습니다. 공개 데모는 저장된 데이터를 보여 주기만 하므로 설치나 로그인이 필요 없고 모델도 호출하지 않습니다.

## 공개 데모에서 모의 실험 보기

[과제 100개를 자동으로 재생하는 데모](/foundry-cost-aware-model-routing/ko/demo/?run=1)를 열고 다음 순서로 보면 됩니다.

1. 비용부터 봅니다. 과제마다 가장 비싼 후보를 쓰면 $2.23이고, 라우터가 고른 모델의 비용만 더하면 $1.66입니다. 어느 쪽이든 과제 100개가 모두 모의 검사를 통과합니다. 실패한 시도와 고르지 않은 후보까지 254번의 시도를 전부 더하면 $3.36입니다.
2. **과제별 선택 과정**에서 `t-0078`을 고르면 첫 후보 `mini-fast`가 통과한 기록이 나옵니다. 첫 시도에 통과했으므로 `balanced-pro`와 `deep-reasoner`는 시도하지 않습니다. 모두 예제용으로 지은 이름이고 실제 배포 이름은 아닙니다.
3. **과제 하나 비교**를 누르면 같은 과제를 네 방식으로 처리한 결과가 나란히 나옵니다. 처음에 선택돼 있는 `t-0003`은 `1h30m`을 초로 바꾸는 과제입니다. 첫 후보 `swift-coder`는 모의 컴파일과 테스트에 실패합니다. 순서대로 시도하는 방식은 다음 후보 `balanced-pro`가 통과하면 거기서 멈춥니다.

네 방식을 비교하는 화면에서는 사람이 직접 만든 과제 5개의 검사 결과를 씁니다. 100개를 재생할 때는 자동으로 생성한 검사 결과를 쓰기 때문에 과제 번호가 같아도 결과가 다를 수 있습니다. 둘 다 모의 실험이고(`measured=false`) 응답 시간도 추정한 값입니다. 방식마다 비용과 시간을 어떻게 계산하는지는 [과제 하나를 네 방식으로 비교하기](head-to-head.md)에 정리했습니다.

## 실험 12의 실측 결과 보기

[실험 12 화면](/foundry-cost-aware-model-routing/ko/demo/?view=measured)에는 요청한 배포와 실제로 답한 모델이 함께 나옵니다. `measured=true`는 실험 12에서 유료로 호출해 얻은 기록이라는 뜻이고, 화면을 연다고 다시 호출하지는 않습니다.

| 요청한 배포 | 채점한 응답에 적힌 모델 |
| --- | --- |
| Cost(`model-router-cost`) | 68건 모두 `grok-4-1-fast-reasoning` |
| 직접 호출(`gpt-5.6-sol`) | 72건 모두 `gpt-5.6-sol` |

Cost는 과제 24개 중 23개를 통과했습니다. 과제마다 세 번씩 모두 72번 시도해서 68건을 채점했습니다. 나머지 4건은 시간이 초과돼 답이 오지 않았기 때문에 표의 건수에 넣지 않았습니다. 네 경로의 비용과 통과율은 [과제 24개를 네 경로로 보낸 결과](routing-measured-results.md)에 있습니다. 모두 실험 12에서 한 번 측정한 값입니다. 비용은 기록된 토큰 수에 고정 요율을 곱해 계산했고 Azure 청구서와 대조하지는 않았습니다.

이 화면에는 저장된 결과만 나옵니다. 같은 네 경로로 요청을 보내는 코드는 샘플 [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py)에 있고, 실행 방법은 [Foundry API 샘플 코드](foundry-samples.md)에 정리했습니다.

## 내 컴퓨터에서 대시보드 띄우기

[CLI를 설치](install.md)했다면 저장소 최상위 폴더에서 오프라인 서버를 띄울 수 있습니다.

```bash
cost-router serve
```

터미널에 나온 주소를 브라우저에서 엽니다. 기본 주소는 `http://127.0.0.1:8000/`이고, 이 포트가 사용 중이면 다른 포트로 뜹니다. 주소 끝에 `?run=1`이나 `?autorun`을 붙이면 화면이 열리면서 재생이 시작됩니다. 서버를 `cost-router hero --serve`로 띄우면 이 자동 재생 주소가 바로 나옵니다. 로컬 화면은 실험 제목과 설명을 빼고 모두 영어로 나오며, `--locale ko`를 붙여도 바뀌지 않습니다. 끝낼 때는 `Ctrl+C`를 누릅니다.

서버가 제대로 떴는지는 다른 터미널에서 확인합니다.

```bash
curl -s http://127.0.0.1:8000/healthz
```

`status: ok`와 `offline: true`가 나오면 정상입니다. 화면에서는 예제 5개와 전체 100개를 바꿔 가며 볼 수 있습니다. [배포 모델 선택 화면](fleet.md)에는 저장해 둔 비교 기록이 들어 있습니다(`provenance=recorded`, `measured=false`). 여기서 역할을 바꿔도 기록의 숫자는 그대로이고, 고른 모델을 호출하지도 않습니다.

## 유료 Azure 실행 승인하기 {#approved-run}

유료 실행은 오프라인 대시보드와 따로 띄우는 로컬 화면에서 합니다. 먼저 [Foundry 접근 권한](foundry-setup.md)과 Azure CLI를 준비하고, 배포 모델과 프롬프트, 요율표, 예산을 [실행 계획](run-plan.md)에 적어 둬야 합니다. 기본 템플릿을 고치지 않은 채로는 실행할 수 없습니다.

```bash
az login
cost-router benchmark plan --config .foundry.local.yaml
cost-router dashboard --live --config .foundry.local.yaml
```

1. 터미널에서 `open` 뒤에 나온 로컬 주소를 엽니다. 주소에 세션 토큰이 들어 있으므로 다른 사람과 공유하면 안 됩니다. Azure 로그인은 터미널에서 `az login`으로 하고, 이 화면에는 로그인 정보를 입력하지 않습니다.
2. 화면의 `plan_hash`가 검토한 계획의 값과 같은지 봅니다. 프롬프트와 검증 규칙, 배포 모델, 반복 횟수, 재시도 한도, 예산도 계획과 맞는지 확인합니다. 화면에서는 긴 프롬프트가 잘리므로 [프롬프트 전문](customize.md)은 승인하기 전에 따로 읽어 둬야 합니다. 예산을 바꾸려면 계획 파일을 고치고 서버를 다시 띄운 다음 계획을 다시 검토합니다.
3. **지출을 승인할 때만** 승인란에 체크하고 **승인 후 실행(approve & run)** 버튼을 누릅니다. 화면을 여는 것만으로는 실행되지 않습니다. `--config` 없이 띄운 서버는 유료 실행을 거부합니다.
4. 실행하는 동안 진행 상황과 비용이 화면에 나옵니다. 중간에 멈춰도 이미 보낸 요청은 취소되지 않아 요금이 나올 수 있습니다. 실행이 끝난 뒤 `replay ok`, `summary matches`, `measured`가 모두 `true`여야 실행과 검증을 마친 실측 결과입니다. 일부만 실행하고 멈춘 기록은 검증을 통과해도 `measured`가 `false`입니다. 결과 파일은 `results/cockpit/<run-id>/`에 저장됩니다.

## 그 밖의 기능

??? info "비교 결과 읽는 법"
    - 정책 표에는 과제 유형마다 후보를 시도하는 순서가 적혀 있습니다. 비용과 통과율 그래프에서는 가장 저렴한 후보만 쓰기, 가장 비싼 후보만 쓰기, [처음에 한 번만 고르기](../lab-notebook/07-model-router.md), 실패하면 다음 모델 시도하기, 모든 후보 호출하기까지 다섯 방식을 비교합니다. 여기서 `coverage`는 과제 통과율입니다.
    - [정책 비교](../lab-notebook/03-coverage-cliff.md)에서는 비싼 후보를 뺀 `cost-cut` 예제를 기본 정책과 나란히 볼 수 있습니다. 통과율은 기본 정책이 100%, `cost-cut`이 67%입니다.
    - [후보 비교 기준](../lab-notebook/06-fanout-dial.md)별 비용 그래프에서는 과제 6개를 씁니다. `compare_min_value`를 0에서 1.01로 높이면 [모든 후보를 호출하느라 더 드는 비용](../lab-notebook/05-ensemble-fanout.md)이 약 $0.36에서 $0으로 줄어듭니다. 고른 모델의 비용은 그대로이고, 순서대로 시도하다 실패한 호출의 비용은 남습니다.
    - 실험마다 비용과 통과 기준도 볼 수 있습니다. 공개 데모에 나오는 실행 이력은 저장해 둔 예시라서 내 컴퓨터에서 실행한 기록은 들어 있지 않습니다.

??? example "로컬 서버에 요청 보내기"
    | 요청 | 결과 |
    | --- | --- |
    | `GET /` 또는 `GET /dashboard` | 대시보드 HTML |
    | `GET /healthz`, `GET /policy` | 서버 상태, 과제 유형별 모델 순서 |
    | `GET /replay?synth=true` | 과제 100개의 선택 과정과 요약. 쿼리를 빼면 5개만 나옵니다. |
    | `GET /compare?task=t-0003` | 예제 과제 5개를 각각 네 방식으로 비교한 결과. `task`로 지정한 과제가 기본 과제(`default`)가 됩니다. |
    | `GET /regression`, `GET /fanout-sweep` | 정책을 바꾼 결과, 후보 비교 기준을 바꾼 결과 |
    | `GET /experiments` | 오프라인 실험별 지표와 통과 기준 결과 |
    | `GET /experiment?name=curated` | 오프라인 실험 하나를 실행하고 이력에 추가 |
    | `GET /metrics/history` | 로컬 실행 이력 |
    | `GET /fleet`, `POST /fleet/run` | 배포 목록을 돌려주거나, 고른 역할을 검사하고 저장된 비교 기록을 돌려줍니다. |
    | `POST /route`, `POST /batch-route` | JSON으로 보낸 `task` 하나 또는 `tasks` 여러 개의 모델 선택 결과 |

    ```bash
    curl -s "http://127.0.0.1:8000/replay?synth=true" | head -c 400
    ```

??? example "정적 데모 내보내기와 컨테이너 실행"
    ```bash
    python scripts/build_static_site.py cost-router-dashboard ko
    ```

    내보낸 데모는 JSON을 상대 경로로 읽고, 실험 12의 기록도 읽기 전용으로 들어 있습니다. 영어판을 만들려면 `ko` 대신 `en`을 씁니다. 배포 모델을 고르는 화면과 유료 실행 기능은 빠져 있습니다.

    오프라인 서버를 Docker로 띄울 때는 `make docker-build`를 실행한 다음 `make docker-run`을 실행합니다. 기본 포트는 8000입니다.
