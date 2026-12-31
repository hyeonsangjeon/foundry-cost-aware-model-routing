# 측정 절차와 비교 기준

비용이 줄었다고 말하려면 세 가지 조건이 맞아야 합니다. 채점할 답이 충분히 와야 하고, 저렴한 경로도
과제를 필요한 만큼 통과해야 하고, 모든 응답의 비용을 계산할 수 있어야 합니다. 세 조건은 따로 확인합니다.
통과율이 높더라도 요율이 빠진 응답이 있으면 절감률을 제시할 수 없습니다.

## 공개 요약본으로 결과 읽기

[실험 12](../lab-notebook/12-router-modes-measured.md)의 공개 요약본은 저장소에 들어 있어서 자격 증명이나
비공개 파일 없이 읽을 수 있습니다. 저장소 최상위 폴더에서 다음 코드를 실행합니다. Azure에는 접속하지
않습니다.

```bash
python - <<'PY'
import json
from pathlib import Path

r = json.loads(Path("docs/assets/03d/published.json").read_text())["result"]
name = "model-router-cost"
g = r["coverage_by_arm"][name]
q = r["quality"]["by_candidate"][name]
print(name, r["backends"][name])
print("graded", g["graded"], "/", g["planned"])
print("tasks", q["tasks_passed"], "/", q["tasks_planned"])
PY
```

```text
model-router-cost {'grok-4-1-fast-reasoning': 68}
graded 68 / 72
tasks 23 / 24
```

`model-router-cost`는 요청을 보낸 배포 이름입니다. 채점한 응답 68건에는 모두 `grok-4-1-fast-reasoning`이
답했다고 적혀 있습니다. 시간 초과로 끝난 4건은 어떤 모델이 맡았는지 추정하지 않고 모델별 건수에서
뺐습니다. 파일의 `measured: true`는 2026년 8월 6일에 실제로 호출한 결과라는 표시입니다. 이 파일을 읽는다고
새로 측정하는 것은 아닙니다.

저장한 응답을 [Foundry 어댑터](foundry-live.md)로 재생하면 모델을 호출하지 않으므로 `recorded`,
`measured: false`가 표시됩니다. 오프라인 실험에 나오는 `balanced-pro` 같은 이름은 예제용으로 만든 가상의
모델입니다. 가상의 모델로 계산한 비용이나 통과율을 Azure Model Router의 결과로 인용하면 안 됩니다.

## 비율마다 다른 분모

실험 12는 파이썬 과제 24개를 네 경로로 세 번씩 보내 결과 288건을 모으는 계획이었습니다. 과제 하나를 한
경로로 한 번 보낸 결과가 한 건이고, 코드에서는 이 단위를 `cell`이라고 부릅니다. 같은 요청을 재시도하면 호출
횟수는 늘어나지만 예정한 결과 건수와 과제 수는 그대로입니다.

| 비율 | 실험 12의 계산 | 공개 요약본의 `result` 아래 필드 |
| --- | --- | --- |
| 전체 채점 커버리지 | 채점 277건 / 예정 288건 = 96.18%입니다. 시간 초과(HTTP 408) 11건도 분모에 넣습니다. | `grading.coverage` |
| 채점한 답 중 통과한 비율 | 통과 274건 / 채점 277건 = 98.92%입니다. 답이 오지 않은 시도는 빠집니다. | `coverage.coverage` |
| Cost의 과제 통과율 | 통과 23개 / 예정 24개 = 95.8%입니다. 세 번 중 두 번 이상 통과한 과제를 셉니다. 응답이 없거나 채점하지 못한 시도는 통과로 세지 않습니다. | `quality.by_candidate.model-router-cost.pass_rate` |

채점 커버리지는 전체뿐 아니라 경로별로도 봅니다. 실험 12에서는 Cost가 68/72, Balanced가 69/72, Quality가
68/72, `gpt-5.6-sol` 직접 호출이 72/72였습니다. Cost에서는 `toll-schedule`이 세 번 모두 시간 초과로 끝나
채점할 답이 하나도 없었습니다. 이런 과제도 분모에서 빼지 않고, 통과하지 못한 것으로 셉니다.

## 비용을 비교할 수 있는 조건

다음 기준은 실험 11을 실행하기 전에 정했습니다. [실험 12의 사전등록 문서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)에도
그대로 옮겨 적었고, 실험 13까지 바꾸지 않았습니다. 다른 과제에도 그대로 적용할 수 있는 기준은 아닙니다.

| 항목 | 기준과 처리 |
| --- | --- |
| 채점 커버리지 | 비교에 필요한 경로마다 예정한 건수의 **90% 이상**을 채점해야 합니다. 재시도를 마치고도 모자라거나, 예산을 다 써서 예정한 건수의 90%를 끝내기 전에 멈추면 비교는 무효입니다. 그때까지 모은 기록은 남깁니다. |
| 과제 통과율 | **60% 이상**이어야 하고, 프리미엄 모델 직접 호출보다 낮더라도 차이가 **10퍼센트포인트 이내**여야 합니다. 둘 중 하나라도 벗어난 경로는 절감률을 제시할 수 없습니다. |
| 실행 설정 | 승인한 설정과 실제로 적용된 설정이 다르면 무엇이 달랐는지 밝힙니다. 그 차이가 영향을 준 비교에서는 절감률을 제시하지 않습니다. |
| 요율 | 요율이 없어 비용을 계산하지 못한 응답이 한 건이라도 있으면 그 경로와 실행 전체의 절감률을 제시할 수 없습니다. 답은 비용과 상관없이 채점합니다. |

세 실험에 같은 기준을 적용했지만 결과는 서로 달랐습니다.

- [실험 11](../lab-notebook/11-router-modes-void.md)은 무효(VOID)로 처리했습니다. 전체 채점 커버리지는
  90.6%였지만 Quality가 57/72(79.2%)로 기준에 못 미쳤습니다. 이와 별개로 288건 중 125건은 요율이 없어
  비용을 계산할 수 없었습니다.
- [실험 12](../lab-notebook/12-router-modes-measured.md)는 네 경로가 모두 기준을 넘었습니다. 과제 통과율은
  Cost가 23/24, 프리미엄 모델 직접 호출이 24/24로 4.17퍼센트포인트 차이였습니다. 요율표로 계산한 네
  경로의 비용은 합쳐서 $3.269553이었고 예산은 $20였습니다.
- [실험 13](../lab-notebook/13-router-modes-rate-card-gap.md)에서는 Balanced 응답 72건을 모두 채점했지만,
  그중 12건은 답한 모델인 `gpt-5.6-terra`의 요율이 없었습니다. Balanced의 $1.327674와 실행 전체의
  $4.196595는 이 12건을 뺀 합계라서 절감률의 근거로 쓸 수 없습니다.

과제를 세 번씩 반복했어도 서로 다른 프롬프트는 24개뿐입니다. 과제 수가 적어 경향만 볼 수
있고(`evidence_tier: directional`), 다른 과제에서도 같은 결과가 나온다는 뜻은 아닙니다. 2026년 7월 29일에
확인한 [Microsoft Learn 평가 지침](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload)은
프롬프트가 30개 미만이면 경향만 보고, 통계적으로 믿을 만한 결과를 얻으려면 100개 이상을 쓰라고 권합니다.
오프라인 데모의 과제 100개는 합성 데이터라서 실측한 프롬프트 100개로 세지 않습니다.

## 답한 모델의 요율로 비용 계산하기 {#61-v1-vs-v2}

요율표 형식에는 v1과 v2가 있습니다. v1은 오프라인 실험과 예전 예시에서 씁니다. 모델의 요율이 없으면
`default` 값으로 대신 계산할 수 있고, 라우터의 입력 요금은 들어 있지 않습니다. 파트너 모델의 요율 일부는
예시로 넣은 값입니다. v1 파일에 있는 `version`은 요율표의 개정 번호라서 v2 형식을 나타내는
`schema_version: 2`와는 다릅니다.

v2(`composite-rate-card-v2`)에서는 응답에 적힌 모델 이름으로 요율을 찾습니다. 이름이 정확히 같거나 별칭으로
등록돼 있어야 합니다. 예를 들어 `grok-4-1-fast-reasoning`이 답하면 `grok-4-1-fast`의 요율을 적용합니다.
요율은 모두 토큰 100만 개당 미국 달러 기준입니다.

```text
모델 비용 계산값 = (입력 − 캐시) × 입력 요율 + 캐시 × 캐시 요율
                + 출력 × 출력 요율 + 추론 × 추론 요율
직접 호출 비용   = 모델 비용 계산값 / 1,000,000
라우터 호출 비용 = (모델 비용 계산값 + 입력 × 라우터 입력 요율) / 1,000,000
```

라우터를 거치면 캐시된 토큰까지 포함한 전체 입력에 추가 요금이 붙습니다. 실험 12와 13에 쓴 2026년 8월 5일
요율표(`samples/pricing/foundry-ext-router.yaml`)에는 100만 토큰당 $0.14로 적혀 있습니다. 일부 모델은
문맥 길이에 따라 요율이 다른데 응답만 보고는 어느 구간인지 알 수 없습니다. 이런 모델에는 비용이 적게 계산되지
않도록 요율이 더 높은 긴 문맥 구간을 적용했습니다. 이렇게 계산한 비용은 Azure 청구액과 다를 수 있습니다.

새로 측정할 때는 `samples/pricing/foundry-ext-router-2026-08-15.yaml`처럼 그 뒤에 만든 요율표를 쓸 수
있습니다. 먼저 요율의 출처와 적용일을 확인해야 하고, 이미 끝난 실험의 결과를 이 요율로 고쳐서는 안 됩니다.

답한 모델의 요율이 v2 요율표에 없거나 필요한 토큰 종류의 요율이 비어 있으면 비용을 계산하지 않습니다.
호출 기록에는 `cost_usd: null`과 `pricing.priced: false`가 남고 이유는 `pricing.reason`에 적힙니다.
실행 결과에는 `cost_complete: false`, `savings_claim_allowed: false`가 기록됩니다. 요율이 없는 호출에도
비용은 들었으므로, 일부가 빠진 합계를 보고 가장 저렴한 경로를 정하면 안 됩니다.

??? note "실험 12의 두 가지 절감률"
    Cost를 프리미엄 모델 직접 호출과 비교하면 절감률은 `1 − 0.064867 / 1.340535` = 95.2%입니다. 공개
    파일의 `cost.savings_pct`는 비용을 모두 계산한 경로 중에서 가장 저렴한 경로를 가장 비싼 경로와 비교한
    값입니다. 실험 12에서는 Cost와 Quality($1.558659)를 비교해서 95.8%가 나왔습니다. 절감률을 인용할 때는
    무엇과 비교했는지도 함께 적어야 합니다. Cost의 과제 통과율도 95.8%지만 우연히 같은 숫자입니다.

    통과한 과제당 비용은 경로의 비용을 통과한 과제 수로 나눈 값입니다. Cost는 $0.064867 / 23 = $0.00282입니다.
    요율이 빠진 응답이 있거나 통과한 과제가 없으면 이 값은 확정할 수 없습니다.

## 새로 측정할 때 남기는 기록

1. 호출하기 전에 사전등록 문서를 써서 커밋합니다. 결과가 오프라인으로 계산한 값보다 높게 나올지 낮게 나올지
   예상해 이유와 함께 적고, 과제 목록과 비교 전략(arm), 반복 횟수, 채점기, 실패로 볼 기준, 분모, 요율의 출처,
   분석 방법, 예산도 정해 둡니다. 커밋한 문서는 설정의 `benchmark.preregistration`에 지정합니다. 인증에는 키
   대신 Microsoft Entra ID를 쓰고, 실행하려는 [계획](run-plan.md)은 운영자에게 명시적으로 승인받아야 합니다.
2. 실행하는 동안 `progress.json`은 실행을 멈출지 정할 때만 봅니다. 여기 나오는 비율은 그때까지 끝난 시도 중
   답이 도착한 비율이라 최종 채점 커버리지와 다릅니다. 중간 결과를 보고 프롬프트나 기준값, 분모를 바꾸면
   안 됩니다.
3. 실행이 끝나면 저장한 기록을 비공개로 보관하고 [재생해서 검증](ledger.md)한 다음, 사전등록한 기준을 따로
   적용합니다. 외부에는 자격 증명과 식별 정보, 프롬프트와 응답 원문, 비공개 요율을 지우고 검토를 마친
   요약본만 공유합니다.

??? note "저장한 기록에서 답이 빠진 원인 찾기"
    실행 폴더의 `manifest.json`에는 `plan_hash`, `partial`, `stopped_reason`이 있습니다. `prereg` 항목에는
    사전등록 커밋과 커밋 시각, 검사 생략 여부, 설명이 남습니다. 다음 파일 네 개의 SHA-256 해시도 함께
    기록됩니다.

    | 파일 | 내용 |
    | --- | --- |
    | `prereg.md` | 사전등록 상태를 적은 메모입니다. 사전등록 문서의 원본은 Git 커밋에 있습니다. |
    | `traces.jsonl` | 재시도를 포함해 호출을 시도할 때마다 한 줄씩 남습니다. 답이 빠진 원인은 `task_id`, `repeat_idx`, `candidate_model`, `attempt_idx`, `http_status`, `latency_ms`, `tokens`, `pricing.resolved_model`, `pricing.pricing_key`, `cost_usd`, `pass`, `fail_reason`에서 찾습니다. |
    | `pricing.snapshot.yaml` | 실행할 때 쓴 요율표의 사본입니다. 재생할 때도 이 요율로 계산합니다. |
    | `summary.json` | 합계, 실패 내역, 채점 결과와 비교 전략별 수치입니다. |

    채점한 기록에는 `output_sha256`이나 `grade_error`가 함께 남기도 합니다. 응답 원문이 로컬의
    `raw_outputs`에 저장되는 경우도 있는데, 이 폴더는 공개하면 안 됩니다. `exec-signals`로 채점하는
    벤치마크라면 과제 파일과 같은 폴더에 `harness/grade.py`가 있어야 합니다. 채점기가 없으면 답은 채점하지
    않은 상태로 남습니다.

    HTTP 429나 5xx가 오면 첫 요청을 포함해 최대 `1 + retry.max_retries`번까지 시도합니다. 다시 보내기
    전에 기다리는 시간은 500ms에서 시작해 두 배씩 늘어나고 30초를 넘지 않습니다. 기다린 시간의 합은
    `backoff_ms_total`에 적힙니다. 429를 받아 다시 보내게 된 시도는 `fail_reason`에 `throttled_429`로 남고,
    마지막 시도까지 429를 받으면 `throttle_exhausted`로 남습니다. 두 이름은 429에만 쓰고, 5xx에는 상태 코드가
    들어간 다른 이름을 씁니다. HTTP 408이나 전송 오류는 첫 요청이 이미 과금됐을 수 있어 다시 보내지 않습니다.

??? note "직접 정한 기준을 명령으로 검사하기"
    `measure replay`는 저장한 기록을 다시 계산해 원래 결과와 일치하는지 검사하고, `measure verify`는 따로
    지정한 한도와 기준을 지켰는지 검사합니다. 두 명령을 모두 실행해도 이 페이지의 기준이 전부 검사되지는
    않습니다. 로컬에 저장한 실행 기록과 `expect` 항목을 적은 YAML을 준비해 실행합니다.

    ```bash
    cost-router measure verify --run 'results/local/run/<run-id>' \
      --contract '<contract.yaml>'
    ```

    | `expect` 아래 키 | 검사하는 값 |
    | --- | --- |
    | `min_coverage` | 채점한 답 중 통과한 비율입니다. 채점 커버리지나 과제 통과율과는 다른 값입니다. 채점하지 않은 실행은 이 검사를 통과하지 못합니다. |
    | `min_savings_pct`, `max_savings_pct` | `cost.savings_pct`의 백분율 범위입니다. 비교 대상이 프리미엄 모델이 아닐 수도 있습니다. |
    | `max_tax_ratio` | 응답을 받은 후보들의 비용 합계 중 최댓값을 최솟값으로 나눈 값입니다. [오프라인 후보 비용 배수](metrics.md)와는 계산 방법이 다릅니다. |
    | `min_escalation_gain` | `mix`와 `single_call`의 `coverage` 차이입니다. 두 방식의 결과가 모두 있어야 합니다. |
    | `max_failure_rate` | 실패한 시도를 전체 시도 횟수로 나눈 값입니다. |

    실행한 지 90일이 넘은 기록에는 경고가 나오지만 그것만으로 검사가 실패하지는 않습니다. 요율의 적용일은
    따로 확인해야 합니다.

## Foundry API로 구현하기 {#foundry-api}

이 페이지의 기준을 적용하려면 응답마다 채점 결과와 비용이 있어야 합니다. `grade`는 실험에 쓴 채점기로 답의
코드를 검사하고, 답이 비어 있으면 `passed`를 `None`으로 둡니다. `cost_of`는 답한 모델의 요율로 비용을
계산하고, 실험 13의 `gpt-5.6-terra`처럼 요율이 없으면 `None`을 돌려줍니다. `None`을 `False`나 0으로 바꾸면 안
됩니다. 채점하지 못한 답을 틀린 답으로 세거나, 요율이 없는 호출을 $0로 더하게 됩니다.

```python title="samples/foundry/grade_code.py"
--8<-- "samples/foundry/grade_code.py:grade"
```

```python title="samples/foundry/calculate_cost.py"
--8<-- "samples/foundry/calculate_cost.py:price"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/grade_code.py --deployment model-router-cost
python samples/foundry/calculate_cost.py --router model-router-cost

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/grade_code.py --deployment model-router-cost --live
python samples/foundry/calculate_cost.py --router model-router-cost --live
```

```text title="grade_code.py"
answered: grok-4-1-fast-reasoning
passed:   True
detail:   PASS
```

```text title="calculate_cost.py"
answered: grok-4-1-fast-reasoning
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
router:   $0.000023
model:    $0.000379
total:    $0.000402
```

`router`는 입력 166토큰에 붙은 라우터 요금이고 `model`은 `grok-4-1-fast` 요율로 계산한 비용입니다. 요율은
8월 15일 요율표에서 가져오고, 다른 요율표를 쓰려면 `--card`로 지정합니다. 답과 토큰 수는 내 컴퓨터에서 도는
연습용 서버가 지어낸 예시라서 이 비용은 실제 결과가 아닙니다.

전체 파일은 [`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py)와
[`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py)입니다.
네 경로를 한꺼번에 비교하는 샘플은 [Foundry API 샘플 코드](foundry-samples.md)에서 찾을 수 있습니다.

실험 12의 네 경로를 나란히 놓은 표와 그래프는 [과제 24개를 네 경로로 보낸 결과](routing-measured-results.md)에
있고, 저장한 기록을 검증하는 명령은 [라우팅 기록 검증하기](ledger.md)에서 설명합니다.
