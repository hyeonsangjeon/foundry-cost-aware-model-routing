# 10 저장한 호출 기록 검증하기

실험 10에서는 [실험 09](09-live-routing-proof.md)와 같은 과제 다섯 개를 네 방식으로 호출해 저장해 둔 기록을 검증했습니다.
실험 09의 표에 나온 다섯 요청과는 별도로, 2026년 7월 20일에 호출한 기록입니다. 7월 22일에 이 기록을 과제마다 한 행씩
원장 파일로 옮긴 다음, Azure를 다시 호출하지 않고 비용 계산이 맞는지 검사했습니다. 다섯 행이 모두 통과했습니다.

원장의 라우터 비용에는 입력 토큰 추가 요금이 빠져 있어서, 검증 명령을 실행하면 이 비용을 비교에 쓰지 말라는
안내가 결과와 함께 나옵니다.

## 한 행에 담긴 호출 여섯 건

원장의 첫 행에 들어 있는 `t-0001`은 `slugify("Hello, World!")`가 `hello-world`를 반환하도록 함수를 작성하는
과제입니다. [원본 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json)에서는
이 네 방식을 비교 전략(arm)이라고 부릅니다. 그중 `ensemble`은 모델을 세 개 부르므로 한 행에 호출 여섯 건이
들어갑니다.

| 비교 전략 | 요청한 배포 | `t-0001`에 답한 모델 | 호출 수 |
| --- | --- | --- | ---: |
| `cheapest` | `gpt-5.4-nano` | `gpt-5.4-nano` | 1 |
| `premium` | `gpt-5.4` | `gpt-5.4` | 1 |
| `ensemble` | `gpt-5.4-nano`, `gpt-5.4-mini`, `gpt-5.4` | 세 모델이 모두 답했고 `gpt-5.4`의 답을 채택 | 3 |
| `router` | `model-router` | `grok-4-1-fast-reasoning` | 1 |

네 전략 모두 답을 채점하지 않았습니다. 그래서 세 모델을 동시에 부르는 `ensemble`에서는 목록의 마지막 모델이
보낸 답을 쓰기로 미리 정해 뒀습니다. 사용량은 세 모델 모두 기록했고, 응답 시간은 가장 늦게 온 응답을 기준으로
쟀습니다. 과제 다섯 개를 합하면 호출 기록은 30건입니다.

## 직접 검증해 보기 { #_8 }

CLI를 설치했으면 저장소 최상위 폴더에서 아래 명령을 실행합니다. [원장 다섯 행](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/ledger/arena-measured.ledger.jsonl)에
사용량과 요율이 함께 들어 있어서 자격 증명이나 원래 과제 파일, 별도 요율표는 필요 없습니다.

```bash
cost-router ledger measured-replay --ledger samples/ledger/arena-measured.ledger.jsonl
```

```text
records: 5
replayed: 5
  → each recorded call cost re-derived from its usage × the pinned rate card
  → router arm cost is pricing incomplete — missing Router input markup
     Model Router-derived cost omits the router input-token markup component. Retained as historical output; not publishable and not usable for a savings claim.
status: PASS
```

`PASS`는 행이 순서대로 이어져 있고, 저장한 사용량과 요율로 다시 계산한 비용이 기록과 같다는 뜻입니다.
위 표의 `premium` 호출을 예로 들면 입력이 62토큰, 출력이 68토큰이었습니다. 100만 토큰당 요율은
각각 $1.25와 $10이므로 `(62 × 1.25 + 68 × 10) / 1,000,000`을 계산합니다. 소수점 여섯 자리로 반올림하면
$0.000758로, 원장에 적힌 값과 같습니다.

## 요율표에 없던 라우터 요금

비용을 계산할 때 쓴 [요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-5series.yaml)는
공개 요율을 옮겨 적은 것입니다. 모델별 토큰 요율만 있고 라우터의 입력 토큰 추가 요금은 없습니다. 그래서 검증을
통과한 라우터 비용에도 이 요금은 빠져 있습니다. 호출한 날인 2026년 7월 20일에 적용되던 추가 요율은 저장해 두지
않았고, 다른 날의 요율을 가져와 다시 계산하지도 않았습니다.

원장은 그대로 두고 7월 29일에 [요금 정정 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)을
따로 남겼습니다. 이 기록에 따라 라우터 비용은 다른 전략과 비교하거나 절감률을 계산할 때 쓰지 않습니다.
정정 기록이 없거나 원본과 맞지 않으면 CLI는 이 원장을 `FAIL`로 판정하고, 보고서에는 라우터 비용이 나오지 않습니다.

??? note "과제 다섯 개의 비교 전략별 기록"

    비용은 공개 요율로 계산한 값이고 Azure 청구액은 아닙니다. 모델을 직접 부른 세 전략에는 라우터 추가 요금이
    붙지 않으므로, 빠진 항목이 있는 것은 `router`뿐입니다.

    | 비교 전략 | 과제 다섯 개에 답한 모델 | 평균 응답 시간 | 원장에 기록된 비용 |
    | --- | --- | ---: | ---: |
    | `cheapest` | `gpt-5.4-nano` 5건 | 9.08초 | $0.001191 |
    | `premium` | `gpt-5.4` 5건 | 4.11초 | $0.015368 |
    | `ensemble` | 과제마다 nano, mini, GPT-5.4 | 8.33초 | $0.022046 |
    | `router` | `gpt-5.4` 3건, `grok-4-1-fast-reasoning` 2건 | 12.18초 | $0.020806 (추가 요금 누락) |

    실험 09의 표는 라우터만 실행한 결과이고, 이 표는 출력 한도를 3,000토큰으로 두고 네 전략을 따로 실행한 결과입니다.
    `t-0001`에서 Grok이 쓴 추론 토큰도 라우터만 실행했을 때는 1,078개, 네 전략을 실행했을 때는 1,623개로 다릅니다.
    `measured=true`는 사용량을 실제 호출에서 받았다는 표시입니다. 원장을 검증할 때는 모델을 호출하지 않아서
    비용이 더 들지 않습니다. 한 테넌트에서 과제 다섯 개로 얻은 결과라 경향만 볼 수 있습니다(`evidence_tier=directional`).

??? note "원장을 검사하는 두 단계"

    1. 먼저 기록이 바뀌었는지 검사합니다. 행마다 내용을 정해진 형식으로 정리해 계산한 해시 `record_hash`와
       앞 행의 해시 `previous_hash`가 들어 있습니다. `t-0004`의 라우터 비용을 $0.014502에서 $0.000001로 바꾸고
       해시를 그대로 두면 세 번째 행에서 해시가 맞지 않아 실패합니다.
    2. 그다음 비용을 다시 계산합니다. 해시가 맞아도 호출별 비용이 저장된 사용량과 요율표 `pricing_snapshot`으로
       계산한 값과 다르면 통과하지 못합니다. 라우터 호출의 비용이 다르면 출력에 `arms.router.calls[0].cost_usd`가 나옵니다.

    두 단계 모두 기록 안의 값이 서로 맞는지만 봅니다. 답이 맞았는지, Azure가 얼마를 청구했는지는 알 수 없습니다.
    [원장 구현](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/measured.py)은
    `outcome`에 과제와 네 전략의 결과를 담고 `schema_version=1`, `captured_at`, `pricing_version`, 요율표의
    `pricing_hash`를 함께 저장합니다.

    | 과제 | 앞 행의 해시(앞부분) | 이 행의 해시(앞부분) |
    | --- | --- | --- |
    | `t-0001` | `null` | `2ebe46b76991` |
    | `t-0003` | `2ebe46b76991` | `9f70f421498e` |
    | `t-0004` | `9f70f421498e` | `a3d0d95451ff` |
    | `t-0005` | `a3d0d95451ff` | `89b6da64fa12` |
    | `t-0006` | `89b6da64fa12` | `8847b126d77e` |

    [샘플 생성 스크립트](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/scripts/build_measured_ledger_sample.py)는
    `captured_at`을 원본의 `2026-07-20T16:33:39+00:00`으로 고정하기 때문에 다시 실행해도 바이트까지 같은 원장이
    나옵니다. 이 스크립트는 샘플을 덮어쓰고, 위의 검증 명령은 읽기만 합니다.
    [오프라인 실험용 원장](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/record.py)은
    따로 관리합니다(`measured=false`).

## Foundry API로 구현하기 {#foundry-api}

이 샘플은 모델을 호출할 때마다 파일에 한 행씩 저장합니다. 파일을 검증할 때는 위의 원장처럼 해시와 비용을 다시
계산해 기록과 맞는지 봅니다. 원장에는 한 행에 과제 하나의 호출 여섯 건과 요율이 함께 들어 있습니다. 샘플은 한 행에
호출 한 건만 적고 요율은 적지 않아서, 검증할 때 [8월 15일 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router-2026-08-15.yaml)를
따로 읽습니다. 샘플이 계산한 비용에는 원장에서 빠진 라우터 추가 요금과
[Grok이 쓴 답의 토큰](09-live-routing-proof.md#0) 비용도 들어갑니다.

```python title="samples/foundry/record_calls.py"
--8<-- "samples/foundry/record_calls.py:verify"
```

```bash
# 연습용 서버로 무료 실행 (파일은 남지 않음)
python samples/foundry/record_calls.py

# 내 Azure 배포를 3번 호출하고 파일에 저장 (요금 발생)
python samples/foundry/record_calls.py --live --out results/local/calls.jsonl
```

```text title="연습용 서버의 출력"
Offline replies. Nothing is sent to Azure (measured=false).

Making 3 calls to model-router.
3 rows checked. Every hash, link and cost fits.
last hash: d3dd2ed2ef4a...

The same rows, with the cost in row 2 changed from 0.01737658 to 0.000001:
row 2: the contents don't match record_hash
row 2: cost_usd should be 0.01737658
```

출력의 뒷부분은 샘플이 둘째 행의 비용만 바꾼 사본을 만들어 다시 검증한 결과입니다. 해시와 비용이 둘 다 맞지 않는다고
나옵니다. 이 세 행은 내 컴퓨터에서 도는 연습용 서버로 만든 예시라서 위에서 검증한 7월 20일 기록과는 관계가 없습니다.
토큰 수를 지어냈기 때문에 비용도 실제 값이 아닙니다. 행마다 저장한 시각이 들어가므로 `last hash`는 실행할 때마다
달라집니다.

행을 저장하는 코드와 저장해 둔 파일을 검증하는 명령은 [라우팅 기록 검증하기](../manual/ledger.md#foundry-api)에
있습니다. 전체 코드는 [`record_calls.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py)에서,
설치 방법은 [Foundry API 샘플 코드](../manual/foundry-samples.md)에서 볼 수 있습니다.

[실험 11](11-router-modes-void.md)부터는 모델 요금과 라우터 추가 요금이 모두 들어 있는 요율표를 쓰고, 답으로 받은
코드를 실행해 채점했습니다.
