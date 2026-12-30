# 언제 비용을 비교할 수 있을까?

절감률을 제시하기 전에 세 가지를 확인하세요. **채점할 답변이 충분히 왔나?
더 저렴한 전략도 필요한 만큼 과제를 통과했나? 모든 응답의 비용을 계산할 수 있었나?**
세 기준은 서로 다릅니다. 통과율이 높아도 빠진 요금이 해결되지는 않습니다.

## 기존 실측 결과에서 확인하기

저장소 최상위 폴더에서 [실험 12](../lab-notebook/12-router-modes-measured.md)의
공개 요약본을 읽어 보세요. 자격 증명이나 비공개 파일이 필요 없고 Azure에 접속하지 않습니다.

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

`model-router-cost`는 **요청한 배포 이름**입니다. 채점한 응답 68건에는 모두
**`grok-4-1-fast-reasoning`**이 답했다고 기록돼 있습니다. 시간 초과 4건은 어떤 모델이
맡았는지 추정하지 않습니다. 파일의 `measured: true`는 2026년 8월 6일의 실제 호출을
가리킵니다. 이 파일을 읽는다고 새로 실측하지는 않습니다.

반면 [기존 어댑터](foundry-live.md)는 저장한 응답을 재생할 때 `recorded`,
`measured: false`라고 표시합니다. 오프라인 실험의 `balanced-pro` 등은 가상의
모델입니다. 이들의 추정 비용이나 통과율을 Azure Model Router의 성과로 해석하면 안 됩니다.

## 분모부터 확인하기

이번 계획은 Python 과제 24개 × 전략 4개 × 반복 3회로 **결과 288건**을 예상했습니다.
한 과제에 한 전략을 한 번 적용한 결과가 한 건(`cell`)입니다. 재시도하면 호출 횟수가
늘어나지만 예정한 결과 건수나 과제 수가 늘어나지는 않습니다.

| 질문 | 실험 12의 계산 | 공개 요약본의 `result` 아래 필드 |
| --- | --- | --- |
| 얼마나 채점했나? | 채점 277건 / 예정 288건 = **96.18%**입니다. 시간 초과(HTTP 408) 11건도 분모에 남깁니다. | `grading.coverage` |
| 채점한 답변 중 몇 건이 통과했나? | 통과 274건 / 채점 277건 = **98.92%**입니다. 답변이 오지 않은 건은 빠집니다. | `coverage.coverage` |
| Cost 모드에서 몇 과제를 통과했나? | 통과 23개 / 예정 24개 = **95.8%**입니다. 세 번 중 적어도 두 번 통과해야 합니다. 응답이 없거나 채점하지 못했다면 통과 횟수에 넣지 않습니다. | `quality.by_candidate.model-router-cost.pass_rate` |

채점 커버리지는 전체뿐 아니라 **전략마다 따로** 봅니다. Cost는 68/72, Balanced는
69/72, Quality는 68/72, `gpt-5.6-sol` 직접 호출은 72/72였습니다.
예를 들어 Cost는 `toll-schedule`에서 세 번 모두 시간이 초과됐습니다.
세 답변을 모두 채점하지 못했지만 이 과제는 통과하지 못한 것으로 셉니다.

## 비용을 비교해도 되는지 판단하기

[실험 12의 사전등록 문서](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)에는
다음 기준을 미리 정해 두었습니다. 모든 과제에 공통으로 적용하는 기준은 아닙니다.

| 확인할 항목 | 기준과 판단 |
| --- | --- |
| 채점한 건수 | 필수 전략마다 예정 건수의 **90% 이상**을 채점해야 합니다. 재시도 후에도 미달하거나 예산 소진으로 예정 건수의 90%를 마치기 전에 중단하면 비교는 무효입니다. 중간까지 수집한 기록은 남깁니다. |
| 품질 | 과제 통과율이 **60% 이상**이고 프리미엄 모델 직접 호출보다 낮더라도 **10%포인트 이내**여야 합니다. 한 조건이라도 놓친 전략은 절감률을 제시할 수 없습니다. |
| 비교 조건 | 승인한 설정과 실제 적용한 설정이 다르면 차이를 밝힙니다. 그 차이가 영향을 준 비교에서는 절감률을 제시하지 않습니다. |
| 비용의 완전성 | 가격을 모르는 응답이 한 건이라도 있으면 해당 전략과 실행 전체의 절감률을 제시할 수 없습니다. 답변은 별도로 채점합니다. |

**세 실험의 결론이 달랐던 이유**를 이 기준으로 확인할 수 있습니다.

- [실험 11](../lab-notebook/11-router-modes-void.md)은 무효(VOID)입니다.
  전체 채점 커버리지는 90.6%였지만 Quality는 57/72(79.2%)에 그쳤습니다.
  별개로 288건 중 125건은 가격을 계산할 수 없었습니다.
- [실험 12](../lab-notebook/12-router-modes-measured.md)는 네 전략 모두 기준을
  충족했습니다. Cost는 23/24, 프리미엄 모델 직접 호출은 24/24로 통과율 차이는
  4.17%포인트입니다. 예산은 $20, 요율표로 계산한 합계는 $3.269553입니다.
- [실험 13](../lab-notebook/13-router-modes-rate-card-gap.md)은 Balanced 응답
  72건을 모두 채점했지만 `gpt-5.6-terra`가 답한 12건의 단가가 없었습니다.
  Balanced의 $1.327674와 실행 전체의 $4.196595는 **가격을 아는 건만 더한
  소계**입니다. 절감률의 근거로 쓸 수 없습니다.

**다른 과제에도 같은 결과를 기대할 수 있을까요?** 프롬프트 24개를 세 번 반복해도
서로 다른 프롬프트는 24개뿐입니다. 이 실험은 경향만 보여 줍니다(`evidence_tier: directional`).
[Microsoft Learn 평가 지침](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload)(2026-07-29 확인)은
30개 미만이면 경향만 살피고 통계적 신뢰성을 위해서는 100개 이상을 사용하도록 권합니다.
오프라인 데모의 합성 과제 100개를 실측한 프롬프트 100개로 셀 수는 없습니다.

## 요청한 배포가 아니라 답한 모델의 요금 계산하기 {#61-v1-vs-v2}

**v1** 요율표는 오프라인 실험과 기존 예시에 사용합니다. 단가가 없으면 `default` 값을
대신 쓸 수 있고 라우터 입력 요금이 없습니다. 일부 파트너 단가는 예시입니다.
요율표의 `version`과 `schema_version: 2`는 다른 개념입니다.

**v2**(`composite-rate-card-v2`)에서는 응답의 모델 이름과 정확히 일치하는 단가나
별칭을 찾습니다. 예를 들어 `grok-4-1-fast-reasoning`에는 `grok-4-1-fast`의
단가를 적용합니다. 모든 단가는 토큰 100만 개당 미국 달러 기준입니다.

```text
모델 비용 계산값 = (입력 − 캐시) × 입력 단가 + 캐시 × 캐시 단가
                + 출력 × 출력 단가 + 추론 × 추론 단가
직접 호출 비용   = 모델 비용 계산값 / 1,000,000
라우터 호출 비용 = (모델 비용 계산값 + 입력 × 라우터 입력 단가) / 1,000,000
```

라우터 추가 요금은 **캐시를 포함한 전체 입력**에 붙습니다. 실험 12와 13에서 쓴
2026년 8월 5일 기준 요율표(`samples/pricing/foundry-ext-router.yaml`)는 100만
토큰당 $0.14를 더합니다. 일부 모델은 문맥 길이별 요금 구간을 알 수 없어 보수적으로
긴 문맥 단가를 적용했습니다. Azure 청구액과는 다를 수 있습니다. 새 실험에서
`samples/pricing/foundry-ext-router-2026-08-15.yaml` 등 이후 요율표를 쓰기 전에는
출처와 적용일을 확인하세요. 과거 결과를 소급해 바꾸지 마세요.

v2 요율표에 해당 모델이나 필요한 토큰 종류의 단가가 없으면 `cost_usd: null`,
`pricing.priced: false`와 `pricing.reason`을 확인하세요. 실행 결과에는
`cost_complete: false`, `savings_claim_allowed: false`가 기록됩니다.
**가격을 모른다고 무료는 아닙니다.** 일부 금액이 빠진 소계만 보고 가장 저렴하다고 결론 내리지 마세요.

??? note "실험 12에 두 가지 절감률이 나오는 이유"
    Cost가 **프리미엄 모델 직접 호출**보다 저렴한 비율은
    `1 − 0.064867 / 1.340535` = **95.2%**입니다. 공개 필드 `cost.savings_pct`는
    모든 요금을 계산할 수 있는 전략 중 가장 저렴한 전략과 가장 비싼 전략을 비교합니다.
    Cost와 **Quality**($1.558659)를 비교한 값이 **95.8%**입니다. 비교 기준을 꼭
    밝히세요. 한 수치가 통과율과 우연히 같지만 두 수치 모두 비용을 비교한 값입니다.

    통과한 과제당 비용은 해당 전략의 비용을 통과한 과제 수로 나눕니다.
    Cost는 $0.064867 / 23 = $0.00282입니다. 단가가 빠졌거나 통과한 과제가
    없다면 통과당 비용을 확정할 수 없습니다.

## 새 실험의 근거 남기기

1. **호출 전**에는 오프라인 추정과 비교한 예상 방향과 이유, 과제 목록, 비교 전략,
   반복 횟수, 채점기, 실패 기준, 분모, 단가 출처, 분석 방법과 예산을 문서로 작성해
   커밋합니다. `benchmark.preregistration`에 그 문서를 지정하세요. 키 없이
   Microsoft Entra ID를 사용하고 [실행할 계획](run-plan.md)에 대해 운영자의
   명시적인 승인을 받으세요.
2. **실행 중**에는 중단 여부를 결정할 때만 `progress.json`을 참고하세요.
   지금까지 출력이 도착한 비율이지 최종 채점 커버리지가 아닙니다.
   중간 결과를 보고 프롬프트, 기준치, 분모를 바꾸지 마세요.
3. **실행 후**에는 비공개 스냅샷을 보관하고 [재생해 검증한](ledger.md) 뒤
   사전등록한 기준을 별도로 적용합니다. 자격 증명, 식별 정보, 원본 프롬프트와 응답,
   비공개 요율을 제거하고 검토한 요약본만 공유하세요.

??? note "스냅샷에서 누락 원인과 검증 자료 찾기"
    `manifest.json`에는 `plan_hash`, `partial`, `stopped_reason`과 `prereg` 항목
    (커밋, 시각, 검사 생략 여부, 설명)이 있습니다. 다음 파일 네 개의 SHA-256 해시도 기록합니다.

    | 파일 | 확인할 내용 |
    | --- | --- |
    | `prereg.md` | 사전등록 상태를 적은 메모입니다. 커밋한 사전등록 문서 원본이 아닙니다. |
    | `traces.jsonl` | 재시도를 포함해 호출 시도마다 한 줄입니다. `task_id`, `repeat_idx`, `candidate_model`, `attempt_idx`, `http_status`, `latency_ms`, `tokens`, `pricing.resolved_model`, `pricing.pricing_key`, `cost_usd`, `pass`, `fail_reason`을 따라가세요. |
    | `pricing.snapshot.yaml` | 재생에 사용하는 고정 요율표입니다. |
    | `summary.json` | 합계, 실패 내역, 채점 결과와 전략별 수치입니다. |

    채점 기록에는 `output_sha256`이나 `grade_error`가 있을 수 있습니다.
    원본 응답이 로컬의 `raw_outputs`에 저장될 수도 있습니다. 이 폴더는 공개하지 마세요.
    `exec-signals`로 채점하는 벤치마크라면 과제 파일과 같은 폴더에 `harness/grade.py`가
    있어야 합니다. 채점기가 없으면 미채점 상태로 남습니다.

    HTTP 429와 5xx가 발생하면 최대 `1 + retry.max_retries`회까지 시도합니다.
    대기 시간은 500ms에서 시작해 최대 30초까지 두 배씩 늘어납니다.
    `throttled_429`, `throttle_exhausted`, `backoff_ms_total`을 확인하세요.
    HTTP 408이나 전송 오류는 최초 요청에 이미 과금됐을 수 있어 다시 보내지 않습니다.

??? note "추가 기준을 명령으로 확인하기"
    `measure replay`는 기록이 일치하는지, `measure verify`는 별도로 지정한 한도와
    기준을 충족하는지 확인합니다. 두 명령 모두 위의 모든 기준을 자동으로 적용하지는
    않습니다. 로컬 스냅샷과 `expect` 항목을 담은 YAML을 준비해 실행하세요.

    ```bash
    cost-router measure verify --run 'results/local/run/<run-id>' \
      --contract '<contract.yaml>'
    ```

    | `expect` 아래 키 | 확인하는 값 |
    | --- | --- |
    | `min_coverage` | 채점한 답변 중 통과한 비율입니다. 채점 커버리지나 과제 통과율이 아닙니다. 미채점이면 검사를 통과하지 못합니다. |
    | `min_savings_pct`, `max_savings_pct` | `cost.savings_pct`의 백분율 범위입니다. 비교 대상이 항상 프리미엄 모델은 아닙니다. |
    | `max_tax_ratio` | 호출한 후보 중 비용 합계의 최댓값을 최솟값으로 나눈 값입니다. [오프라인 후보 비용 배수](metrics.md)와 다릅니다. |
    | `min_escalation_gain` | `mix`와 `single_call`의 `coverage` 차이입니다. 두 전략의 결과가 모두 있어야 합니다. |
    | `max_failure_rate` | 실패 건수 / 호출 시도 횟수입니다. |

    스냅샷이 90일보다 오래됐다면 경고가 나오지만 이 이유만으로 실패하지는 않습니다.
    단가 적용일은 따로 확인하세요.

다음으로 [실측 결과를 비교하거나](routing-measured-results.md)
[저장한 근거를 검증하세요](ledger.md).
