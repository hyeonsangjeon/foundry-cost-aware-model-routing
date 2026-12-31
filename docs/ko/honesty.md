# 결과를 읽는 기준

“라우터로 비용을 95% 줄였다”는 말만으로는 무엇과 비교했고 어떤 과제를 풀었는지 알 수 없습니다.
사이트에 실린 숫자가 어디서 나왔고, 그 숫자로 무엇까지 말할 수 있는지 여기에 정리했습니다.
이 사이트는 독립적으로 진행한 실험 기록입니다. Foundry 공식 가이드가 아니고 서비스 성능을 보장하지도
않습니다. 비용은 토큰 사용량에 요율(토큰당 가격)을 곱한 값이며 Azure 청구서와 대조하지 않았습니다.

## 실험별로 알 수 있는 것과 없는 것

Azure AI Foundry의 Model Router는 요청마다 답할 모델을 골라 줍니다. 실험 11부터 13까지는 같은 코딩 과제
24개를 Model Router의 세 모드(Cost, Balanced, Quality)와 `gpt-5.6-sol` 직접 호출, 이렇게 네 경로로 보냈습니다.

| 실험 | 확인한 것 | 알 수 없는 것 |
| --- | --- | --- |
| [01–08 오프라인](manual/projection-results.md) | 미리 만든 검사 결과와 예시 요율을 넣었을 때 모델을 고르는 규칙이 어떻게 작동하는지 | 실제 모델의 비용과 정답률 |
| [09 요청 다섯 개 보내기](lab-notebook/09-live-routing-proof.md) | 어떤 모델이 답했고 토큰을 얼마나 썼는지 | 정답 여부와 전체 비용. 답을 채점하지 않았고 비용에는 라우터 입력 요금이 빠져 있습니다. |
| [10 호출 기록 검증](lab-notebook/10-measured-ledger.md) | 저장한 기록으로 비용을 다시 계산해도 같은 값이 나오는지. 실험 09와 같은 과제 다섯 개를 네 가지 방식으로 호출한 기록입니다. | 정확한 비용. 새로 호출하지 않았고 빠진 라우터 입력 요금도 채우지 않았습니다. |
| [11 네 경로를 처음으로 비교하기](lab-notebook/11-router-modes-void.md) | 첫 비교가 무효가 된 이유 | 비용이나 품질 순위 |
| [12 과제 24개를 네 경로로 보낸 결과](manual/routing-measured-results.md) | 과제 24개를 네 경로로 보냈을 때의 비용과 통과율. 시간 초과 11건이 포함돼 있고, 받은 응답의 비용은 모두 계산했습니다. | 다음 실행에서 답할 모델, 절감률, 응답 시간 |
| [13 대기 시간 늘리기](lab-notebook/13-router-modes-rate-card-gap.md) | 같은 과제에서 대기 시간을 늘렸을 때 달라진 점 | Balanced의 절감률. 응답 12건의 요율이 없습니다. |

실제 호출에서 나온 기록에는 `measured=true`가 붙습니다. 실행 전에 정한 기준을 통과했다는 뜻은 아니라서
무효로 처리한 실험 11에도 붙어 있습니다. 저장한 기록을 재생한다고 새 측정값이 생기지는 않습니다.
실측은 모두 한 환경에서 적은 과제로 진행했기 때문에 경향만 볼 수 있습니다(`evidence_tier=directional`).

오프라인 예제에는 `measured=false`가 붙습니다. `mini-fast` 같은 모델 이름과
`samples/pricing/illustrative.yaml`의 요율은 모두 예시로 정한 값입니다.

## 절감률과 비교 대상

| 절감률 | 실험 | 비용이 낮은 경로 | 비교 기준 |
| ---: | --- | --- | --- |
| 95.2% | 12 | `router-cost` | `direct-premium` |
| 95.8% | 12 | `router-cost` | `router-quality` |
| 94.7% | 13 | `router-cost` | `router-quality` |

첫 줄만 `gpt-5.6-sol`을 직접 호출한 경로(`direct-premium`)와 비교한 값입니다. 아래 두 줄은 같은 실험에서
비용을 모두 계산한 경로 중 가장 저렴한 쪽과 가장 비싼 쪽을 비교했습니다. 절감률은 반올림하기 전의
비용으로 `1 − 경로 비용 / 기준 비용`을 계산합니다. 절감률을 적을 때는
[통과율과 채점 커버리지](manual/glossary.md)도 함께 적습니다.

실험 12와 13에서 Cost의 답은 모두 Grok이 썼는데, [답에 쓴 토큰이 기록에서 빠졌습니다](lab-notebook/09-live-routing-proof.md#0).
그래서 실제 절감률은 표에 나온 값보다 조금 낮습니다. 빠진 토큰을 어림해서 넣으면 실험 12의 95.2%는 94.8% 정도가
됩니다.

## 요율이 없는 응답과 비용 합계

실험 11에서는 Quality로 보낸 시도 중 79.2%만 채점할 수 있어서, 실행 전에 정한 채점 커버리지 기준인 90%에
못 미쳤습니다. 이와 별개로 전체 시도의 43.4%는 요율이 없어 비용을 계산하지 못했고, Cost에서는 비용을
계산한 응답이 하나도 없었습니다. 두 문제 중 하나만 있었어도 비교는 무효였습니다.

실험 13은 실행 전에 정한 기준을 통과했지만 Balanced 요청 12건에 답한 `gpt-5.6-terra`가 요율표에 없었습니다.
이런 응답의 비용은 0으로 치지 않고 `null`로 남깁니다. 비용이 빠진 경로는 `cost-incomplete`로 분류하고
절감률을 내지 않습니다. 실험이 끝난 뒤 요율표를 고치더라도 저장한 기록은 바꾸지 않습니다.

비용을 더하는 방법은 오프라인 예제와 실측이 다릅니다.

- 오프라인 예제에서는 저장된 검사 결과를 조회할 뿐 모델을 호출하지 않습니다. 재생할 때는 기본적으로 고른
  모델의 비용만 더합니다(`selected-execution-only`). 나머지 후보까지 더한 값은 [후보를 모두 호출하고 비용 비교하기](lab-notebook/05-ensemble-fanout.md)에
  따로 정리했습니다.
- 실험 11부터 13까지는 `composite-rate-card-v2` 방식으로 계산했습니다. 답한 모델의 사용료를 구하고, 라우터를
  거친 요청에는 라우터 입력 요금을 더합니다. 합계에는 요율이 있는 시도만 들어갑니다.
  [라우팅 기록 검증](manual/ledger.md)에서는 저장한 사용량과 요율로 비용을 다시 계산해 기록과 같은지만 봅니다.

## Foundry API로 구현하기 {#foundry-api}

실험 11–13과 같은 방법으로 응답 하나의 비용을 계산하는 코드입니다. 토큰 수는 응답에 적힌 값을 쓰고,
요율은 답한 모델의 이름으로 요율표에서 찾습니다. 필요한 요율이 없으면 0 대신 `None`을 돌려줍니다.

```python title="samples/foundry/calculate_cost.py"
--8<-- "samples/foundry/calculate_cost.py:price"
```

```bash
# 연습용 서버로 무료 실행
python samples/foundry/calculate_cost.py
python samples/foundry/calculate_cost.py --direct gpt-5.6-terra \
  --card samples/pricing/foundry-ext-router.yaml

# 내 Azure 배포 호출 (요금 발생)
python samples/foundry/calculate_cost.py --live
```

```text title="연습용 서버의 출력"
answered: grok-4-1-fast-reasoning
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
router:   $0.000023
model:    $0.000379
total:    $0.000402

answered: gpt-5.6-terra
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
cost:     unknown, because the card is missing a rate for gpt-5.6-terra
```

`router`는 라우터 입력 요금이고 `model`은 답한 모델의 사용료입니다. 두 번째 명령에는 실험 13에 쓴 8월 5일
요율표를 지정했는데, 여기에 `gpt-5.6-terra`가 없어서 비용이 `unknown`으로 나옵니다. 토큰 수는 내 컴퓨터에서
도는 연습용 서버가 지어낸 값이라, 위에 나온 비용은 이 사이트의 실측 결과도 오프라인 실험 결과도 아닙니다.

전체 코드는 [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py)에,
설치 방법과 나머지 샘플은 [Foundry API 샘플 코드](manual/foundry-samples.md)에 있습니다.

## 직접 측정한 결과 공개하기 {#_5}

공급자가 문서로 밝힌 사실(Tier 1)과, 후보 순서나 임계값처럼 프로젝트에서 정한 가정(Tier 2)을 구분해서
적습니다. 자격 증명과 비공개 요율, 응답 원문은 로컬에 두고 식별 정보를 가린 자료만 공유합니다. 유료 실행을
승인하기 전에는 [측정 절차와 비교 기준](manual/measurement-protocol.md)을 먼저 검토합니다.
