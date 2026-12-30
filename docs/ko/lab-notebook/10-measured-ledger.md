# 10 요금이 빠졌는데 검증은 왜 통과했을까?

[실험 09에서 네 가지 방식으로 호출한 기록](09-live-routing-proof.md)을 원장에 담았습니다.
**Azure를 다시 호출하지 않고** 검증했더니 다섯 행이 모두 통과했습니다.
그런데 같은 화면에 라우터 금액을 비교에 쓰지 말라는 문구도 떴습니다.

## 한 행에 담긴 여섯 번의 호출

첫 과제 `t-0001`은 `slugify("Hello, World!")`가 `hello-world`를 반환하도록 함수를
작성하는 일이었습니다. [당시 실행 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json)을
보면 이 과제 하나를 네 가지 비교 전략(arm)으로 풀었습니다. 그중 한 전략에서 모델을 세 개
불렀으니 원장 한 행에 호출 여섯 건이 들어갑니다.

| 비교 전략 | 요청한 배포 | `t-0001`에 답한 모델 | 호출 수 |
| --- | --- | --- | ---: |
| `cheapest` | `gpt-5.4-nano` | `gpt-5.4-nano` | 1 |
| `premium` | `gpt-5.4` | `gpt-5.4` | 1 |
| `ensemble` | `gpt-5.4-nano`, `gpt-5.4-mini`, `gpt-5.4` | 셋 모두 답했고 `gpt-5.4`의 답을 채택 | 3 |
| `router` | `model-router` | `grok-4-1-fast-reasoning` | 1 |

세 모델을 동시에 부를 때는 채점해서 가장 좋은 답을 고른 게 아니라 목록의 마지막 모델을
쓰기로 정해 뒀습니다. 사용량은 **세 모델 모두** 기록했고, 걸린 시간은 가장 늦게 도착한
응답을 기준으로 쟀습니다. 다섯 과제를 합하면 **호출 기록 30건**입니다. 정답 여부는 채점하지 않았습니다.

## 직접 검증해 보기 { #_8 }

CLI를 설치한 뒤 저장소 맨 위에서 실행하세요. [원장 다섯 행](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/ledger/arena-measured.ledger.jsonl)에
사용량과 요율이 같이 들어 있어 자격 증명이나 원래 과제 파일, 별도 요율표가 필요 없습니다.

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

`PASS`는 행 사이의 연결이 맞고 **같은 요율로 다시 계산하면 같은 금액이 나온다**는
뜻입니다. 예를 들어 위에서 GPT-5.4를 직접 호출했을 때 입력은 62토큰, 출력은 68토큰이었습니다.
100만 토큰당 각각 $1.25와 $10을 적용하면 `(62 × 1.25 + 68 × 10) / 1,000,000`입니다.
소수점 여섯째 자리까지 반올림하면 원장과 같은 **$0.000758**이 나옵니다.

## 원장만으로 알 수 없었던 것

당시 [공개 가격을 옮긴 요율표](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-5series.yaml)에는
백엔드 요율만 있고 **라우터의 입력 토큰 추가 요금**이 없었습니다.
계산은 맞아도 요금 한 항목이 통째로 빠질 수 있었습니다. 측정일인 2026년 7월 20일에
적용할 요율은 남아 있지 않아 나중에 찾은 요율로 다시 계산하지 않았습니다.

대신 원장은 그대로 두고 [요금 정정 기록](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)을
별도로 남겼습니다. 이 기록에 따라 라우터 금액은 비용과 절감률 비교에서 뺍니다.
정정 기록이 없거나 원본과 맞지 않으면 CLI는 이 원장의 검증 결과로 `FAIL`을 내고,
보고서는 라우터 금액을 표시하지 않습니다.

??? note "다섯 과제의 전략별 기록"

    아래는 당시 공개 요율로 계산한 값이며 **청구액이 아닙니다**.
    모델을 직접 부른 세 전략에는 라우터 추가 요금이 없습니다.
    라우터 금액은 옛 기록으로만 남겨 두며 다른 전략과 비교하지 않습니다.

    | 비교 전략 | 다섯 과제에 쓴 모델 | 평균 응답 시간 | 원장에 기록된 금액 |
    | --- | --- | ---: | ---: |
    | `cheapest` | `gpt-5.4-nano` 5건 | 9.08초 | $0.001191 |
    | `premium` | `gpt-5.4` 5건 | 4.11초 | $0.015368 |
    | `ensemble` | 매 과제마다 nano, mini, GPT-5.4 | 8.33초 | $0.022046 |
    | `router` | `gpt-5.4` 3건, `grok-4-1-fast-reasoning` 2건 | 12.18초 | $0.020806 **불완전** |

    실험 09의 라우터 단독 실행과 별개로, 출력 한도를 3,000토큰으로 두고 네 방식을
    비교한 기록입니다. `t-0001`의 Grok 추론 토큰도 단독 실행에서는 1,078개였지만
    여기서는 1,623개입니다. `measured=true`는 원래 사용량을 실측했다는 표시이지,
    이번 검증에 새 비용이 들었다는 뜻이 아닙니다. 한 테넌트에서 다섯 과제로 얻은
    결과라 방향만 보여 줍니다(`evidence_tier=directional`).

??? note "두 검사가 서로 다른 오류를 찾는 방법"

    1. **기록 확인.** 각 행은 정해진 형식으로 정리한 내용의 `record_hash`와
       앞 행을 가리키는 `previous_hash`를 담습니다. `t-0004`의 라우터 금액을
       $0.014502(추가 요금 누락)에서 $0.000001로 바꾸고 원래 해시를 그대로 두면
       세 번째 행에서 불일치가 드러납니다.
    2. **비용 재계산.** 행의 해시가 맞아도 호출별 금액이 저장된 사용량과 요율표
       `pricing_snapshot`으로 계산한 값과 다르면 통과하지 못합니다.
       라우터 호출의 금액이 다르면 `arms.router.calls[0].cost_usd`를 짚어 줍니다.

    두 검사 모두 기록이 서로 맞는지 확인합니다. 답의 정오나 청구액까지 검증하지는 않습니다.
    [원장 구현](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/measured.py)은
    `outcome`에 과제와 네 전략의 결과를 담고, `schema_version=1`, `captured_at`,
    `pricing_version`, 요율표의 `pricing_hash`를 함께 보관합니다.

    | 과제 | 앞 행의 해시 앞부분 | 이 행의 해시 앞부분 |
    | --- | --- | --- |
    | `t-0001` | `null` | `2ebe46b76991` |
    | `t-0003` | `2ebe46b76991` | `9f70f421498e` |
    | `t-0004` | `9f70f421498e` | `a3d0d95451ff` |
    | `t-0005` | `a3d0d95451ff` | `89b6da64fa12` |
    | `t-0006` | `89b6da64fa12` | `8847b126d77e` |

    [샘플 생성 스크립트](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/scripts/build_measured_ledger_sample.py)는
    `captured_at`을 원본의 `2026-07-20T16:33:39+00:00`으로 고정해 바이트까지 같은 원장을
    다시 만듭니다. 스크립트는 샘플을 덮어쓰지만 위 검증 명령은 읽기만 합니다.
    [오프라인 투영 원장](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/record.py)은
    별도로 관리합니다(`measured=false`).

[실험 11](11-router-modes-void.md)에서는 계산이 맞는지 확인하는 데서 한발 더 나아갔습니다.
두 요금을 모두 담은 요율표를 쓰고, 답으로 받은 코드를 실행해 채점하기 시작했습니다.
