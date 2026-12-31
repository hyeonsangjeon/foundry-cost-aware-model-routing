# 비용 승인 전에 실행 계획 검토하기

유료 호출을 승인하기 전에 어느 배포에 프롬프트를 몇 개 보내고 비용을 얼마까지 쓸지 검토합니다.
`benchmark plan`은 Azure에 접속하지 않고 이 내용을 출력하는 명령입니다. 계획을 출력했다고 해서
실행이 승인된 것은 아닙니다.

## 예시 계획 미리보기

저장소에 들어 있는 예시 설정으로 먼저 계획을 출력해 봅니다. 저장소 최상위 폴더에서 실행하며, 자격 증명이나
로컬 설정 파일이 없어도 됩니다.

```bash
cost-router benchmark plan --config foundry.example.yaml
```

출력에는 실행 모드와 요청을 보낼 배포가 나옵니다.

```text
  live_ready        : no
  run_mode          : smoke
  arms              :
    - router-smoke  (model_router, provider=openai, deployment=model-router)
```

그 아래 승인 요약에는 예정한 결과 건수와 지출 한도가 나옵니다.

```text
    planned cells   : 3
    worst-case reservation : $0.10 (whole ceiling reserved before dispatch)
```

이 예시는 연결이 되는지만 보는 계획이라 답의 품질은 평가하지 않습니다. `slugify`를 작성하고, 저장소 정보를
JSON으로 요약하고, `parse_duration`을 수정하는 세 과제를 `model-router`에 한 번씩 보냅니다. 예정한 결과는
과제 3개 × 비교 전략(arm) 1개 × 반복 1회로 3건이고, 출력에서는 한 건을 `cell`이라고 부릅니다. 어떤 모델이
답할지는 요청을 보내 봐야 알 수 있습니다.

요청마다 출력은 256토큰까지이고 재시도는 하지 않습니다. $0.10은 예상 비용이 아니라 승인할 지출 한도입니다.
미리보기는 이 한도만 정해 두면 볼 수 있지만, CLI로 실제 요청을 보내려면 `smoke` 모드에도 요율표가 필요합니다.

## 비교 대상 정하기

[Foundry 접근을 준비](foundry-setup.md)한 다음 `cost-router config init`을 한 번 실행합니다. 예시를 복사한
`.foundry.local.yaml`이 만들어지고, 설정은 이 파일에서 고칩니다. 저장소의 예시 파일은 그대로 둡니다. 같은
이름의 파일이 이미 있으면 `--force`를 지정하지 않는 한 덮어쓰지 않습니다.

비교할 대상은 `arms`에 적습니다. 항목 하나가 비교 전략 하나이고, 모든 항목에 같은 과제를 보냅니다.
[모델별 역할 정하기](fleet.md)에서 고른 모델은 이 목록으로 복사되지 않으므로 여기에 직접 적어야 합니다. 다음은
[실험 12](../lab-notebook/12-router-modes-measured.md)처럼 Model Router의 세 모드와 직접 호출을 비교할 때 쓰는
네 항목입니다. 배포 이름과 버전은 예시이므로 직접 확인한 값으로 바꿔야 합니다.

```yaml title="samples/foundry/four_routes.example.yaml"
--8<-- "samples/foundry/four_routes.example.yaml:arms"
```

| 확인할 내용 | 볼 곳 |
| --- | --- |
| 비교 전략의 이름 | `id`와 `requested_model`은 비교 전략마다 다르게 지정합니다. `requested_model`은 호출 기록의 `candidate_model`이 됩니다. |
| 요청을 보낼 배포 | `deployment`에 적은 배포로 요청을 보냅니다. `expected`는 배포 설정이 맞는지 대조할 때 쓰는 값이고, 여기에 적는다고 배포 설정이 바뀌지는 않습니다. |
| 실제로 답한 모델 | v2 기록의 `pricing.resolved_model`에 남습니다. 예를 들어 Cost 배포로 보낸 요청에는 `grok-4-1-fast-reasoning`이 적히기도 합니다. 공급자가 모델을 밝히지 않으면 요청한 이름이 대신 들어갈 수 있으므로, 배포 이름만 보고 답한 모델을 단정하면 안 됩니다. |

## 로컬 설정에서 검토할 값

답을 채점하려면 `run_mode: benchmark`로 바꿉니다. `benchmark` 아래의 값은 지출을 승인할 운영자와 함께
검토합니다.

| 필드 | 결정할 내용 |
| --- | --- |
| `workload`, `grader` | 과제 ID만 보지 말고 실제로 보낼 프롬프트를 읽어 봅니다. 코드를 실행해서 채점하려면 `kind: exec-signals`를 지정하고, `benchmarks/original-coding/tasks.jsonl`처럼 같은 폴더에 `harness/grade.py`가 있는 파일을 씁니다. 그렇지 않으면 채점되지 않을 수 있습니다. |
| `repetitions`, `max_output_tokens`, `retry.max_retries` | 예정한 건수는 과제 수 × 비교 전략 수 × 반복 횟수입니다. 한 건에 적게는 1번, 많게는 `1 + max_retries`번 호출하므로 예산에 재시도 비용도 넣습니다. |
| `rate_card`, `budget_usd` | 실행할 날짜와 모델에 맞는 [v2 요율표](measurement-protocol.md#61-v1-vs-v2)를 골라 고정합니다. 예산은 양수로 적고 `smoke_authorization_ceiling_usd`는 `null`로 둡니다. |
| `estimand` | 무엇을 한 단위로 비교할지, 반복과 실패를 어떻게 셀지 정합니다. 분모와 통과한 과제당 비용의 계산 방법, 짝지은 결과를 비교할 통계량도 적습니다. 분석 방법을 기록해 두는 항목이고 자동으로 검사하지는 않습니다. |
| `preregistration` | 결과를 보기 전에 [비교 기준](measurement-protocol.md)을 적은 문서를 Git에 커밋하고, 문서의 `path`와 Git `blob`, `commit`을 적습니다. |

YAML에는 자격 증명을 넣으면 안 됩니다. 인증은 Microsoft Entra ID로 합니다. 실제로 호출하는 클라이언트는
환경 변수를 따로 읽기 때문에, 셸과 `.env`에 있는 리소스와 인증 방식, API 버전이 계획과 같은지 맞춰 봐야
합니다. 예시 값을 모두 바꾼 다음 `template: false`로 고치고 계획을 다시 출력합니다.

```bash
cost-router doctor --config .foundry.local.yaml
cost-router benchmark plan --config .foundry.local.yaml
```

`live_ready: yes`는 엔드포인트가 정해져 있고 설정이 더 이상 템플릿이 아니라는 뜻입니다. 로그인이 됐는지는 이
값으로 알 수 없습니다. 운영자가 승인하는 것은 출력에 함께 나오는 `plan_hash`입니다. 승인하기 전에 예산과 저장
위치, 원문 보관 설정, 권한을 검토합니다.

CLI는 계획한 건(`cell`)을 새로 시작할 때마다 그때까지 계산한 비용의 합계를 예산과 비교하고, 예산에 닿았으면
실행을 멈춥니다. 한 건 안에서 재시도할 때는 다시 비교하지 않습니다. 보냈지만 답을 받지 못한 요청이나 요율이
없는 호출의 비용은 이 합계에 들어가지 않습니다. 그래서 로컬 예산을 정해 두더라도 **Azure 청구액이 그 안에
들어온다는 보장은 없습니다**.

??? note "계획의 해시가 달라지는 경우"
    `benchmark plan --json`을 실행하면 `execution`, `sources`와 표시 설정이 나옵니다. `plan_hash`는 그중
    `execution`만 정해진 형식으로 정리해 SHA-256으로 계산한 값입니다. 실행 모드와 배포 설정, 과제와 요율표
    파일의 해시, 예산, 반복 횟수, 출력 한도, 재시도, 제한 시간, 분석과 채점 방식, 사전등록, 난수 시드, 원문
    보관과 저장 설정이 들어갑니다. 요율표는 주석만 바꿔도 해시가 달라집니다. 표시 언어는 해시에 영향을 주지
    않습니다.

    과제, 요율표, 사전등록 파일은 설정 파일의 위치를 기준으로 찾습니다. 같은 값을 여러 곳에서 지정하면 CLI
    옵션, YAML, 셸 환경 변수, 기본값 순으로 앞에 있는 값을 적용합니다. 언어만 `--locale`,
    `COST_ROUTER_LOCALE`, `display.locale`, `en` 순서입니다. 계획에는 HTTPS 주소의
    `scheme://host[:port]`만 남고, 자격 증명이 들어 있는 URL은 거부합니다. 남은 호스트 이름과 리소스 ID,
    배포 이름, 파일 경로만 봐도 어떤 환경인지 드러날 수 있으므로 계획을 공유하기 전에 지워야 합니다.

    응답을 읽을 때 기다리는 시간은 기본 90초입니다. `overall_timeout_seconds: 120`은 해시에 들어가지만
    120초가 지났다고 실행을 중단하지는 않습니다. 호출은 과제, 회차, 비교 전략 순으로 진행합니다.
    `random_seed`를 고정해도 Azure의 답은 실행할 때마다 달라질 수 있습니다.

??? note "사전등록 문서를 검사하는 시점과 대상"
    미리보기에는 계획에 적힌 값만 나옵니다. 검사는 CLI가 유료 벤치마크를 시작하기 직전에 합니다. 실행을 시작하기
    전에 문서를 커밋해 뒀는지, `git rev-parse <commit>:<repo-path>`의 결과가 지정한 `blob`과 같은지 봅니다.
    비교하는 대상은 지정한 Git 객체이고, 작업 폴더에 있는 파일은 비교하지 않습니다. 필수 값이나 Git 이력이
    없거나 값이 다르면 실행하지 않습니다. 이력이 없다고 해서 문서가 바뀌었다는 뜻은 아닙니다. 이럴 때는 이력부터
    복원하면 됩니다.

## 지출 승인을 받은 뒤에만 실행하기 {#_5}

벤치마크 모드의 `benchmark run`이나 `benchmark smoke`를 `--live` 없이 실행하면 미리보기만 출력하고 종료 코드
2로 끝납니다. 오프라인에서 점검만 할 때는 정상 종료하는 `benchmark plan`을 씁니다. `measure run`이 출력하는
예상 비용으로는 유료 실행을 승인할 수 없습니다.

??? warning "운영자가 승인한 뒤에만 실행하는 유료 명령"
    다음 명령은 Azure에 프롬프트를 보내므로 비용이 발생할 수 있습니다. **운영자의 명시적인 승인 없이는**
    실행하면 안 됩니다. 해시는 운영자가 검토한 `sha256:…` 값을 그대로 씁니다. 계획을 출력할 때
    `--budget-usd`나 `--max-output-tokens`를 지정했다면 같은 값을 다시 지정해야 합니다.

    ```bash
    cost-router benchmark run --config .foundry.local.yaml \
      --live --approve-plan 'sha256:<reviewed-hash>'
    ```

    연결을 시험할 때도 그 계획을 따로 검토하고 승인받은 다음 `benchmark smoke`로 실행합니다. 해시가 없거나
    맞지 않으면 CLI는 클라이언트를 만들기 전에 종료 코드 1로 멈춥니다. 계획을 바꿨다면 다시 검토하고 새로
    승인받아야 합니다. [로컬 브라우저에서 실행](dashboard.md#approved-run)할 때도 검토한 계획을 연결하고
    명시적인 승인을 받아야 합니다. 세션 URL은 공유하면 안 됩니다.

실행이 끝나면 `results/local/run/<run-id>` 또는 `results/local/smoke/<run-id>` 아래에 있는
`manifest.json`의 해시가 승인한 값과 같은지 확인합니다. 응답 원문은 비공개로 보관하고, 합계는
[저장한 기록을 재생해 검증](ledger.md)한 다음에 씁니다.

## Foundry API로 구현하기 {#foundry-api}

위에 나온 `arms`는 샘플 파일 `four_routes.example.yaml`의 일부입니다. 이 파일에는 과제 24개를 네 경로로 세
번씩 보내는 계획이 들어 있고, 반복 횟수와 출력 한도, 예산, 제한 시간은 [실험 13](../lab-notebook/13-router-modes-rate-card-gap.md)과
같습니다. 파일을 고치지 않아도 계획을 출력해 볼 수 있습니다.

```bash
# 로컬 파일만 읽고 Azure에는 접속하지 않음
cost-router benchmark plan --config samples/foundry/four_routes.example.yaml
```

```text
    planned cells   : 288
    worst-case reservation : $20.00 (rate-derived reservation bounded by budget_usd)
```

둘째 줄의 $20.00는 파일에 적힌 예산입니다. 실행을 승인하면 이 금액이 지출 한도가 됩니다. 이 계획을 내 측정에
쓰려면 `config init`을 실행하는 대신 이 파일을 저장소 최상위 폴더에 `.foundry.local.yaml`로 복사하고,
`workload`와 `rate_card` 경로 앞의 `../../`를 지웁니다. 나머지 값은 위에서 설명한 대로 채웁니다.

??? example "`benchmark` 아래에 적은 반복 횟수, 출력 한도, 예산, 제한 시간"

    ```yaml title="samples/foundry/four_routes.example.yaml"
    --8<-- "samples/foundry/four_routes.example.yaml:limits"
    ```

직접 만든 프로그램에서 모델을 호출한다면 예산도 그 코드에서 지켜야 합니다. `cost-router benchmark run`은 새
호출을 시작하기 전에 그때까지 계산한 비용의 합계를 예산과 비교합니다. 다음 호출에 얼마가 들지는 따지지 않으므로
마지막 호출이 예산을 넘길 수 있습니다. 아래 샘플은 요청 하나에 들 수 있는 최대 비용을 먼저 떼어 두고, 남은
예산이 모자라면 요청을 보내지 않습니다. 두 방법 모두 Azure 청구액까지 제한하지는 못합니다.

```python title="samples/foundry/budget_limit.py"
--8<-- "samples/foundry/budget_limit.py:budget"
```

??? example "요청 하나에 들 수 있는 최대 비용 계산하기"

    ```python title="samples/foundry/budget_limit.py"
    --8<-- "samples/foundry/budget_limit.py:reserve"
    ```

```bash
python samples/foundry/budget_limit.py --budget 0.40          # 연습용 서버로 무료 실행
python samples/foundry/budget_limit.py --budget 0.40 --live   # 내 Azure 배포 호출 (요금 발생)
```

```text
Making up to 6 calls to model-router with a budget of $0.40.

span-gaps       reserved $0.3757, cost $0.0004, $0.3996 left
shard-key       reserved $0.3753, cost $0.0004, $0.3992 left
clamp-reading   reserved $0.3759, cost $0.0174, $0.3818 left
trim-silence    reserved $0.3755, cost $0.0165, $0.3653 left
running-parity  not sent, because it could cost $0.3761

calculated cost  $0.0347
```

앞의 네 요청에는 $0.0347만 썼습니다. 그런데 다섯 번째 요청에는 최대 $0.3761까지 들 수 있고 남은 예산은
$0.3653뿐이어서, 샘플은 이 요청을 보내지 않고 멈췄습니다. 최대 비용은 요율표에서 가장 비싼 모델이 출력 한도를 다
쓴다고 보고 계산합니다. 여기 나온 비용은 내 컴퓨터에서 도는 연습용 서버가 지어낸 토큰 수로 계산한 예시입니다.

전체 파일은 [`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml)과
[`budget_limit.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/budget_limit.py)에서
볼 수 있고, 배포를 만드는 스크립트와 다른 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
