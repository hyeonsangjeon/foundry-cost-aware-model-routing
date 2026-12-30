# 라우팅 기록 검증하기

프롬프트를 다시 보내지 않고도 과거 결과를 확인할 수 있습니다. 원장에는 합계뿐 아니라
모델을 고르거나 비용을 계산할 때 쓴 입력값도 남습니다. **`PASS`는 다시 계산한 값이
기록과 일치한다는 뜻입니다.** 요금 항목이 빠진 계산도 이 검사를 통과할 수 있습니다.

## Azure에 접속하지 않고 실측 비용 확인하기

저장소 최상위 폴더에서 [실험 10](../lab-notebook/10-measured-ledger.md)의
과제 5개를 검증합니다. 기존 원장과 요금 관련 주석을 읽기만 하므로 자격 증명이 필요 없습니다.

```bash
cost-router ledger measured-replay \
  --ledger samples/ledger/arena-measured.ledger.jsonl
```

출력에서 다음 줄을 찾으세요.

```text
records: 5
replayed: 5
  → each recorded call cost re-derived from its usage × the pinned rate card
  → router arm cost is pricing incomplete — missing Router input markup
```

요금이 누락됐다는 경고가 나오지만 마지막 줄은 `status: PASS`입니다.
원장 한 줄에는 API 호출 한 번이 아니라 **과제 하나를 네 가지 전략으로 실행한 결과**가
들어 있습니다. 마지막 과제는 `merge_intervals` 테스트를 작성하는 `t-0006`입니다.
이 행의 `outcome.arms`에서 두 전략을 비교해 보세요.

| 필드 | 라우터 호출(`router.calls[0]`) | 직접 호출(`premium.calls[0]`) |
| --- | --- | --- |
| 요청한 배포 `deployment` | `model-router` | `gpt-5.4` |
| 응답에 기록된 모델 `model` | `grok-4-1-fast-reasoning` | `gpt-5.4` |
| 입력 토큰 `usage.input` (그중 캐시) | 59 (59) | 65 (0) |
| 추론을 제외한 출력 토큰 `usage.output` | 0 | 368 |
| 추론 토큰 `usage.reasoning` | 1,042 | 0 |

검증기는 각 행의 `record_hash`, 직전 행과의 연결(`previous_hash`), 저장된 요율표의
`pricing_hash`를 확인합니다. 그런 다음 사용량(`usage`)과 당시 요율표(`pricing_snapshot`)로
호출별 비용을 다시 계산합니다. 답변을 다시 채점하거나 청구서와 대조하지는 않습니다.

2026년 7월 20일에 쓴 요율표에는 라우터의 입력 토큰 추가 요금이 빠졌습니다.
토큰 사용량과 직접 호출 기록은 참고할 수 있지만 **이 라우터 금액으로 절감률을 제시하면 안 됩니다.**

??? note "누락된 요금을 원장에 바로 고치지 않는 이유"
    나중에 나온 요율표로는 호출 당일의 단가를 입증할 수 없습니다.
    `samples/annotations/legacy-router-pricing.annotation.json`에 원본을 바꾸지 않고
    누락 사유를 기록했습니다. 사용량 기록, 네 전략의 비교 보고서, 원장을 각각 경로와
    바이트 수, SHA-256으로 식별하고 원장 다섯 행의 해시와 마지막 해시도 보관합니다.

    이 주석이 없거나 원본과 맞지 않으면 해당 라우터 기록의 검증은 실패합니다.
    원본은 그대로 보관하세요. 비용을 고쳐 발표하려면 당시 단가와 적용일을 입증하는
    자료(`reprice.rate_basis`)와 별도 해시를 붙인 대체 파일(`reprice.superseding_artifact`)이
    필요합니다.

## 모의 실험에서 특정 답변을 고른 이유 확인하기

이번에는 비용이 아니라 **모델 선택 과정**을 검증합니다. 로컬 파일에 결정을 기록하고
다시 재생하세요. 두 단계 모두 오프라인입니다. 같은 파일을 쓰면 뒤에 행이 더해지므로
아래와 같은 건수가 나오려면 새 경로를 쓰세요.

```bash
cost-router replay --synth --ledger results/local/routing.jsonl
cost-router ledger replay --ledger results/local/routing.jsonl
```

```text
records: 100
matched: 100
completeness: 100.0%
status: PASS
```

합성한 검사 결과 대신 저장된 검사 결과로 과제 하나만 확인하려면
`cost-router route-once --task-id t-0003 --ledger results/local/one.jsonl`을
실행하세요. `swift-coder`는 테스트에 실패하고 `balanced-pro`가 통과해 채택됩니다.
둘 다 가상의 모델입니다. 비용에는 검토한 답변 전체가 아니라 채택한 답변만
포함합니다(`selected-execution-only`).

??? note "선택 기록이 검증을 통과하려면"
    검증기는 과제의 특성과 예산에 따른 판단(`gate_decision`)을 재현하고 정책, 요율,
    `raw_candidates`에 저장된 후보 순서와 실행 신호를 확인합니다. 그 결과로 다시 내린
    결정이 원장의 `final`과 같아야 합니다. 기록이 한 건 이상이고, 모든 결정이 일치하며,
    필수 필드 완성도가 99% 이상이어야 통과합니다. 형식이 잘못된 행은 그 전에 거부될 수 있습니다.

    Python에서는 `synth_signal_source()`와 `fixture_signal_source(path)`로 검사 결과를
    공급합니다. 오프라인 원장은 `SignalSource`의 출처가 `synth` 또는 `fixture`인
    경우만 받아들입니다. `measured`나 `live`는 기록할 수 없습니다.

## JSONL 파일이 아니라 벤치마크 폴더라면

공개 요약본이나 개별 호출 기록이 아니라 `manifest.json`이 있는 비공개 실행 폴더가
필요합니다. `<run-id>`를 저장한 실행 ID로 바꾸세요.

```bash
RUN='results/local/run/<run-id>'
cost-router measure replay --run "$RUN"
```

`summary byte-identical : yes`, `file fingerprints match: yes`, `status: PASS`를
확인하세요. 값이 다르면 원본은 보존하고 `--json`을 붙여 `fingerprint_issues`와
`cost_mismatches`를 살펴보세요. 검증 실패를 해결하려고 유료 실험을 다시 실행할 필요는 없습니다.

| 다른 기록 | 확인 방법 |
| --- | --- |
| 로컬 프록시 원장 | `cost-router ledger proxy-verify --ledger <file>` |
| 해시로 연결하지 않은 합계 이력 | [실험 지표 읽기](metrics.md) |
| 공유용 보고서 | `cost-router measure publish --run "$RUN" --json`은 로컬에서만 내보냅니다. 공유 전 식별 정보, 프롬프트, 비공개 단가를 확인하고 제거하세요. 자격 증명과 `raw_outputs`는 공개하면 안 됩니다. |

기록이 일치해도 채점한 답변이 부족하거나 일부 요금이 빠졌을 수 있습니다.
결론을 내리기 전에 [실측 결과의 판단 기준](measurement-protocol.md)을 확인하세요.
