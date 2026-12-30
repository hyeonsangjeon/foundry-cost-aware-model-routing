# 실험에 쓸 과제 고르기

모델 선택을 모의 실험하려면 과제 정보와 검사 결과가 필요합니다. 실제 모델을 호출하려면 프롬프트가 있어야 하고, 답변의 품질까지 비교하려면 채점기도 필요합니다.

## 파일부터 확인하기

[CLI를 설치한 뒤](install.md) 저장소 최상위 폴더에서 코딩 과제 5개의 프롬프트를 미리 확인하세요. Azure로 요청을 보내지 않습니다.

```bash
cost-router measure catalog \
  --workload samples/telemetry/curated-arena-live.sample.jsonl \
  --candidates gpt-5.4-mini --pricing samples/pricing/foundry-5series.yaml --n 1
```

`tasks=5  graded=0  ungraded=5`가 나옵니다. `acceptance`는 사람이 읽고 판단할 기준이지 자동으로 검사하는 규칙이 아닙니다. `gpt-5.4-mini`는 비용을 추정할 때 지정한 후보일 뿐 실제로 답한 모델이 아닙니다.

`--workload`를 `samples/workloads/validated-smoke.example.jsonl`로 바꿔 보세요. 이번에는 `graded=3`이 나옵니다. 과제 3개 모두 `validation` 규칙이 있다는 뜻입니다. 아직 답변을 채점하지는 않았습니다. 미리 보기 명령은 이전 설정 방식을 쓰므로 실행 계획에 관한 안내가 나올 수 있습니다.

**다음 단계:** [직접 프롬프트와 규칙을 작성](customize.md)하거나 [실험 보드](../lab-notebook/index.md)에서 본 실험을 재현할 파일을 아래에서 고르세요.

## 목적에 맞는 파일 찾기

| 목적 | 파일 | 내용 |
| --- | --- | --- |
| 모델 선택 모의 실험 | `samples/telemetry/mixed-coding-workload.sample.jsonl` | 과제 100개의 유형, 난이도, 토큰 수가 있습니다. 프롬프트는 없습니다. 실험 01~07에서 전부 또는 일부를 씁니다. |
| 오프라인에서 네 가지 방식 비교 | `samples/prompts/curated-arena.sample.json` | [실험 08](../lab-notebook/08-arena.md)에 표시할 문제 설명 5개입니다. 모의 검사 결과는 따로 있습니다. 과제 입력용 JSONL이 아니라 JSON입니다. |
| 과거 모델 선택 확인 | `samples/telemetry/curated-arena-live.sample.jsonl` | 실험 09와 10에서 다룬 과제 5개입니다. 각 과제에 `prompt`와 사람이 읽을 기준인 `acceptance`가 있습니다. |
| 프롬프트 초안 작성 | `samples/workloads/curated.template.jsonl` | 과제 형식을 보여 주는 예제 3개입니다. 벤치마크 결과가 아닙니다. |
| 프롬프트 형식 점검 | `samples/workloads/validated-smoke.example.jsonl` | 검증 규칙이 있는 프롬프트 3개입니다. 실행 계획의 기본 템플릿에서 씁니다. |
| 코드 채점 | `benchmarks/original-coding/tasks.jsonl` | 실험 11~13의 `curated-24`입니다. 과제 24개의 답을 별도 프로그램으로 채점합니다. |

`curated-24`를 미리 보면 과제에 직접 작성된 규칙만 세기 때문에 `ungraded=24`가 나옵니다. 실제 벤치마크에서는 `benchmarks/original-coding/harness/grade.py`로 채점합니다. `validation`이 없다는 이유만으로 당시 답변을 채점하지 않았다고 볼 수는 없습니다.

## 과제별 실험 결과 찾기

- **01~08:** 오프라인 추정치입니다(`measured=false`). [CLI](cli.md)는 기본적으로 과제 5개의 저장된 검사 결과를 읽습니다. `--synth`를 붙이면 100개 전체의 검사 결과를 생성합니다. `hero-100-prompts`는 제안 단계라 파일이 없습니다.
- **09~10:** [실험 09](../lab-notebook/09-live-routing-proof.md)에서 `model-router`에 보낸 프롬프트 5개 중 `gpt-5.4`가 3개, `grok-4-1-fast-reasoning`이 2개에 답했습니다. [실험 10](../lab-notebook/10-measured-ledger.md)은 네 가지 방식으로 비교한 기록을 다시 유료 호출하지 않고 검증했습니다. 답변은 채점하지 않았습니다.
- **11~13:** 같은 과제 24개로 Azure 유료 실험을 세 차례 진행했습니다. 라우터의 세 모드와 `gpt-5.6-sol` 직접 호출을 과제마다 세 번씩 비교해 매 실험에서 **24 × 4 × 3 = 288건**을 계획했습니다.

??? info "세 차례 유료 실험 비교"
    실험마다 예산은 $20이었습니다. 아래 금액은 비용을 계산할 수 있는 건만 더한 값입니다. 요율이 없는 건을 무료로 간주하지 않으며 합계도 청구액과 다릅니다.

    | 실험 | 비용 산정분 합계 | 요율 누락 | 해석 |
    | --- | ---: | ---: | --- |
    | [11](../lab-notebook/11-router-modes-void.md) | $3.47 | 125건 | 무효(VOID). 품질 우선 모드의 채점 커버리지가 79.2%로 기준인 90%에 못 미쳤습니다. 요율 누락만으로도 무효입니다. |
    | [12](../lab-notebook/12-router-modes-measured.md) | $3.27 | 0건 | 요율 누락이 없었습니다. 288건 중 277건을 채점할 수 있었습니다. |
    | [13](../lab-notebook/13-router-modes-rate-card-gap.md) | $4.20 | 12건 | 요율표에 `gpt-5.6-terra`가 없어 균형 모드 비용을 일부만 계산했습니다. |

    유료로 실행한 실측(`measured=true`)이어도 절감률의 근거로 쓸 수 없는 경우가 있습니다. 프롬프트 24개로는 대략적인 경향만 알 수 있습니다. [Microsoft 평가 가이드](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload)도 30개 미만은 경향을 파악하는 용도로 보고, 더 신뢰할 만한 비교를 위해 100개 이상을 권장합니다. 같은 과제를 여러 번 실행해도 서로 다른 프롬프트 수는 늘지 않습니다.

    실험 전에 과제를 확정하세요. 프롬프트를 바꾸면 `workload_fingerprint`도 달라집니다. [측정 절차](measurement-protocol.md)에 따라 같은 과제로 실행한 결과끼리 비교하세요.
