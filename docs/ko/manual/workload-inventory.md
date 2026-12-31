# 실험에 쓸 과제 고르기

무엇을 실험하느냐에 따라 필요한 파일이 다릅니다. 모델 선택을 모의로 실험할 때는 과제 정보와 검사 결과가 있으면 됩니다. 실제 모델을 호출하려면 프롬프트가 있어야 하고, 답변의 품질까지 비교하려면 채점기도 필요합니다.

## 파일 내용 미리 보기

과제 파일을 고르기 전에 안에 든 프롬프트부터 봅니다. [CLI를 설치한](install.md) 뒤 저장소 최상위 폴더에서 아래 명령을 실행하면 코딩 과제 5개의 프롬프트가 나옵니다. Azure로는 아무 요청도 보내지 않습니다.

```bash
cost-router measure catalog \
  --workload samples/telemetry/curated-arena-live.sample.jsonl \
  --candidates gpt-5.4-mini --pricing samples/pricing/foundry-5series.yaml --n 1
```

출력에는 `tasks=5  graded=0  ungraded=5`가 나옵니다. 이 파일에는 자동으로 채점할 규칙이 없기 때문입니다. 과제마다 있는 `acceptance`는 사람이 읽고 판단할 때 쓰는 기준입니다. `gpt-5.4-mini`는 비용을 추정하려고 지정한 후보일 뿐 실제로 답한 모델이 아닙니다.

`--workload`를 `samples/workloads/validated-smoke.example.jsonl`로 바꾸면 `graded=3`이 나옵니다. 과제 3개에 모두 `validation` 규칙이 있다는 뜻이며, 답변을 채점한 결과는 아닙니다. 미리 보기 명령은 예전 설정 방식을 쓰기 때문에 실행 계획에 관한 안내가 함께 나올 수 있습니다.

프롬프트와 규칙을 직접 쓰는 방법은 [내 프롬프트 미리 확인하기](customize.md)에 있습니다. [실험 보드](../lab-notebook/index.md)에서 본 실험을 다시 해 보려면 아래 표에서 그 실험에 쓴 파일을 찾으면 됩니다.

## 목적에 맞는 파일 찾기

| 목적 | 파일 | 내용 |
| --- | --- | --- |
| 모델 선택 모의 실험 | `samples/telemetry/mixed-coding-workload.sample.jsonl` | 과제 100개의 유형, 난이도, 토큰 수가 있고 프롬프트는 없습니다. 실험 01~07에서 전부 또는 일부를 씁니다. |
| 오프라인에서 네 방식 비교 | `samples/prompts/curated-arena.sample.json` | [실험 08](../lab-notebook/08-arena.md) 화면에 표시하는 과제 설명 5개입니다. 모의 검사 결과는 다른 파일에 있습니다. JSON 파일이라서 JSONL을 받는 과제 입력에는 쓸 수 없습니다. |
| 저장된 모델 선택 확인 | `samples/telemetry/curated-arena-live.sample.jsonl` | 실험 09와 10에 쓴 과제 5개입니다. 과제마다 `prompt`와, 사람이 읽고 판단할 기준인 `acceptance`가 있습니다. |
| 프롬프트 초안 작성 | `samples/workloads/curated.template.jsonl` | 과제를 적는 형식을 보여 주는 예제 3개입니다. 벤치마크 결과는 들어 있지 않습니다. |
| 프롬프트 형식 점검 | `samples/workloads/validated-smoke.example.jsonl` | 검증 규칙이 있는 프롬프트 3개입니다. 실행 계획의 기본 템플릿에서 이 파일을 씁니다. |
| 코드 채점 | `benchmarks/original-coding/tasks.jsonl` | 실험 11~13에 쓴 `curated-24`입니다. 과제 24개의 답을 별도 프로그램으로 채점합니다. |

`curated-24`를 미리 보면 `ungraded=24`가 나옵니다. 미리 보기는 과제 파일에 적힌 규칙만 세는데, 이 과제들은 벤치마크를 실행할 때 `benchmarks/original-coding/harness/grade.py`로 채점합니다. 과제 파일에 `validation`이 없어도 실험 11~13의 답변은 이 채점기로 채점했습니다.

## 실험별 과제와 결과

- 실험 01~08은 오프라인에서 추정한 결과입니다(`measured=false`). [CLI](cli.md)는 기본적으로 과제 5개의 저장된 검사 결과를 읽고, `--synth`를 붙이면 100개 전체의 검사 결과를 생성합니다. `hero-100-prompts`는 제안만 해 둔 상태라 파일이 없습니다.
- [실험 09](../lab-notebook/09-live-routing-proof.md)에서는 `model-router`에 프롬프트 5개를 보냈고, `gpt-5.4`가 3개에, `grok-4-1-fast-reasoning`이 2개에 답했습니다. [실험 10](../lab-notebook/10-measured-ledger.md)에서는 유료 호출을 다시 하지 않고, 네 가지 비교 전략으로 호출해 둔 기록을 검증했습니다. 두 실험 모두 답변을 채점하지 않았습니다.
- 실험 11~13은 같은 과제 24개로 Azure에서 진행한 유료 실험입니다. 라우터의 세 모드와 `gpt-5.6-sol` 직접 호출까지 네 경로로 과제마다 세 번씩 보내, 실험마다 24 × 4 × 3 = 288번 시도했습니다.

??? info "유료 실험 세 번의 비용과 결과"
    실험마다 예산은 $20이었습니다. 표의 비용은 요율이 있는 응답만 더한 값이라 요율이 없는 응답의 비용은 빠져 있습니다. Azure 청구서와 대조한 값은 아닙니다.

    | 실험 | 계산한 비용 | 비용을 계산하지 못한 응답 | 결과 |
    | --- | ---: | ---: | --- |
    | [11](../lab-notebook/11-router-modes-void.md) | $3.47 | 125건 | 무효(VOID)로 처리했습니다. Quality의 채점 커버리지가 79.2%로 기준인 90%보다 낮았습니다. 이와 별개로 125건은 요율이 없었고, 이것만으로도 비교는 무효였습니다. |
    | [12](../lab-notebook/12-router-modes-measured.md) | $3.27 | 0건 | 모든 응답의 비용을 계산했습니다. 288번 시도한 것 중 277건을 채점했습니다. |
    | [13](../lab-notebook/13-router-modes-rate-card-gap.md) | $4.20 | 12건 | 요율표에 `gpt-5.6-terra`가 없어서 Balanced의 비용을 일부만 계산했습니다. |

    유료로 호출해 측정한 결과(`measured=true`)라도 절감률의 근거로 쓸 수 없는 경우가 있습니다. 프롬프트가 24개면 대략적인 경향만 볼 수 있습니다. [Microsoft 평가 가이드](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload)도 30개 미만은 경향을 보는 용도로 설명하고, 더 믿을 만한 비교에는 100개 이상을 권합니다. 같은 과제를 여러 번 실행해도 서로 다른 프롬프트의 수는 늘지 않습니다.

    과제는 실험을 시작하기 전에 정해 둬야 합니다. 프롬프트를 바꾸면 `workload_fingerprint`도 달라집니다. 비교는 같은 과제로 실행한 결과끼리만 하고, 구체적인 방법은 [측정 절차와 비교 기준](measurement-protocol.md)을 따릅니다.

## Foundry API로 구현하기 {#foundry-api}

Foundry API 샘플은 `curated-24`의 과제를 보내고, 답을 채점할 때는 실험 11~13과 같은 채점기를 씁니다. 어떤 과제를 보낼지는 과제 파일에 적힌 `id`를 `--task`에 넣어 정합니다. `compare_routes.py`에는 `id` 대신 `--tasks`로 과제 수를 적습니다. 그러면 파일 앞에서부터 그 수만큼 보내는데, 앞의 8개는 모두 쉬운 과제입니다.

```python title="samples/foundry/grade_code.py"
--8<-- "samples/foundry/grade_code.py:grade"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4-mini
python samples/foundry/compare_routes.py --tasks 2

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4-mini --live
```

```text title="grade_code.py"
answered: gpt-5.4-mini
passed:   False
detail:   toll_schedule([(0, 4, 2), (2, 6, 5)], [(0, 6)]) == [28], expected [24]
```

```text title="compare_routes.py"
Making 8 calls, 2 on each route.

1/8 span-gaps #1 router-cost: passed
2/8 span-gaps #1 router-balanced: passed
3/8 span-gaps #1 router-quality: passed
4/8 span-gaps #1 direct-premium: passed
5/8 shard-key #1 router-cost: passed
```

내 컴퓨터에서 도는 연습용 서버는 벤치마크에 들어 있는 정답이나 일부러 틀리게 쓴 코드로 답하므로, 통과 여부는 모델의 실력과 관계가 없습니다.

`compare_routes.py`는 과제 2개를 네 경로로 보낼 때 8번 호출하고, `--tasks 24 --repeats 3`이면 실험 11~13에서처럼 288번 호출합니다. 예산 한도가 없으니 `--live`를 붙일 때는 적은 수부터 실행하세요. 전체 코드는 [`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py)와 [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py)에, 설치 방법은 [Foundry API 샘플 코드](foundry-samples.md)에 있습니다.
