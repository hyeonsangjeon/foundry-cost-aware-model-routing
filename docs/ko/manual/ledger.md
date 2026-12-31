# 라우팅 기록 검증하기

원장은 실행 기록을 차례로 이어 붙인 파일입니다. 모델을 고르거나 비용을 계산할 때 쓴 입력값이 합계와 함께 들어
있어서, 프롬프트를 다시 보내지 않고도 같은 결과가 나오는지 계산해 볼 수 있습니다. 계산한 값이 기록과 같으면
`PASS`가 나옵니다.

## Azure에 접속하지 않고 호출 비용 다시 계산하기

저장소 최상위 폴더에서 다음 명령을 실행하면 [실험 10](../lab-notebook/10-measured-ledger.md)에서 다룬 과제 5개의
원장을 검증합니다. 저장된 원장과, 어떤 요금이 빠졌는지 적어 둔 정정 기록만 읽으므로 자격 증명은 필요 없습니다.

```bash
cost-router ledger measured-replay \
  --ledger samples/ledger/arena-measured.ledger.jsonl
```

출력에는 다음 줄이 들어 있습니다.

```text
records: 5
replayed: 5
  → each recorded call cost re-derived from its usage × the pinned rate card
  → router arm cost is pricing incomplete — missing Router input markup
```

마지막 줄은 라우터 비용에 빠진 요금이 있다는 경고입니다. 원장에 적힌 호출은 2026년 7월 20일에 보냈는데, 비용을
계산할 때 쓴 요율표에 라우터의 입력 토큰 추가 요금이 없었습니다. 같은 요율표로 다시 계산하면 기록과 같은 값이
나오므로 출력은 `status: PASS`로 끝납니다. 토큰 사용량과 직접 호출의 비용은 참고할 수 있지만, 라우터 비용은
일부가 빠진 값이라 절감률 계산에 **쓰면 안 됩니다**.

원장 한 행에는 과제 하나를 네 가지 비교 전략(arm)으로 실행한 결과가 모두 들어 있습니다. 마지막 행은
`merge_intervals` 테스트를 작성하는 과제 `t-0006`이고, 이 행의 `outcome.arms`에서 라우터 호출과 직접 호출만
뽑으면 다음과 같습니다.

| 필드 | 라우터 호출(`router.calls[0]`) | 직접 호출(`premium.calls[0]`) |
| --- | --- | --- |
| 요청한 배포 `deployment` | `model-router` | `gpt-5.4` |
| 응답에 적힌 모델 `model` | `grok-4-1-fast-reasoning` | `gpt-5.4` |
| 입력 토큰 `usage.input` (그중 캐시) | 59 (59) | 65 (0) |
| 추론을 제외한 출력 토큰 `usage.output` | 0 | 368 |
| 추론 토큰 `usage.reasoning` | 1,042 | 0 |

검증할 때는 먼저 행마다 내용이 해시(`record_hash`)와 맞는지, 바로 앞 행과 이어지는지(`previous_hash`), 함께
저장된 요율표가 그대로인지(`pricing_hash`) 봅니다. 그다음 사용량(`usage`)에 그 요율표(`pricing_snapshot`)를
적용해 호출별 비용을 다시 계산합니다. 답을 채점하거나 청구서와 대조하지는 않습니다.

??? note "빠진 요금을 원장에 바로 고쳐 넣지 않은 이유"
    호출한 뒤에 나온 요율표로는 호출한 날의 요율이 얼마였는지 입증할 수 없습니다. 그래서 원본은 바꾸지 않고
    요금이 빠진 이유를 `samples/annotations/legacy-router-pricing.annotation.json`에 따로 적었습니다. 이 요금
    정정 기록에는 사용량 기록, 네 전략의 비교 보고서, 원장의 경로와 바이트 수, SHA-256이 들어 있고, 원장 다섯
    행의 해시와 마지막 해시도 적혀 있습니다.

    정정 기록이 없거나 원본과 맞지 않으면 라우터 기록의 검증은 실패합니다. 원본은 그대로 보관하세요. 비용을 고쳐
    발표하려면 호출한 날의 요율과 적용일을 입증하는 자료(`reprice.rate_basis`)와 해시를 따로 붙인 대체
    파일(`reprice.superseding_artifact`)이 필요합니다.

## 오프라인 실험의 모델 선택 과정 검증하기

오프라인 실험의 원장에는 어떤 모델을 왜 골랐는지가 남습니다. 아래 첫 번째 명령은 모델을 고른 과정을 로컬 파일에
기록하고, 두 번째 명령은 그 기록으로 결정을 다시 내려 결과가 같은지 봅니다. 두 명령 모두 Azure에 접속하지
않습니다. 이미 있는 파일을 지정하면 행이 그 뒤에 더해져 건수가 아래와 달라지므로, 한 번 더 실행할 때는
경로를 바꿉니다.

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

위 예시의 검사 결과는 도구가 만든 합성 데이터입니다. 파일에 저장된 검사 결과로 과제 하나만 보려면
`cost-router route-once --task-id t-0003 --ledger results/local/one.jsonl`을 실행합니다. 이 과제에서는
`swift-coder`가 테스트에 실패하고, 통과한 후보 셋 중 순서가 가장 앞인 `balanced-pro`가 채택됩니다. 둘 다
예제용으로 지은 모델 이름입니다. 비용은 검토한 답을 모두 더하지 않고 채택한 답만
계산합니다(`selected-execution-only`).

??? note "선택 기록이 검증을 통과하는 조건"
    검증할 때는 과제를 다시 분류하고 예산에 따른 판단(`gate_decision`)도 다시 내립니다. 정책과 요율,
    `raw_candidates`에 저장된 후보 순서와 검사 결과도 대조합니다. 이렇게 다시 내린 결정이 원장의 `final`과
    같아야 합니다. 기록이 한 건 이상 있고, 모든 결정이 일치하고, 필수 필드가 99% 이상 채워져 있으면
    통과합니다. 형식이 잘못된 행은 이 검사를 하기 전에 거부될 수 있습니다.

    Python에서는 `synth_signal_source()`나 `fixture_signal_source(path)`로 검사 결과를 넘깁니다. 오프라인
    원장에는 `SignalSource`의 출처가 `synth`나 `fixture`인 결과만 기록할 수 있고, `measured`나 `live`는
    받지 않습니다.

## 벤치마크 실행 폴더 검증하기 { #jsonl }

벤치마크는 `manifest.json`이 있는 비공개 실행 폴더 전체로 검증합니다. 공개 요약본이나 호출 기록 파일 하나로는
검증할 수 없습니다. `<run-id>`에는 저장한 실행의 ID를 넣습니다.

```bash
RUN='results/local/run/<run-id>'
cost-router measure replay --run "$RUN"
```

기록이 맞으면 `summary byte-identical : yes`, `file fingerprints match: yes`, `status: PASS`가 나옵니다. 하나라도
다르면 원본은 그대로 두고, `--json`을 붙인 출력의 `fingerprint_issues`와 `cost_mismatches`에서 어긋난 곳을
찾습니다. 검증에 실패했다고 유료 실험을 다시 실행하지는 마세요.

| 다른 기록 | 확인하는 방법 |
| --- | --- |
| 로컬 프록시 원장 | `cost-router ledger proxy-verify --ledger <file>`로 검증합니다. |
| 해시로 연결하지 않은 합계 이력 | [실험 지표 읽고 저장하기](metrics.md)에 정리했습니다. |
| 공유용 보고서 | `cost-router measure publish --run "$RUN" --json`을 실행하면 보고서가 터미널에만 출력되고 외부로 전송되지는 않습니다. 공유하기 전에 식별 정보, 프롬프트, 비공개 요율이 남아 있는지 보고 지워야 합니다. 자격 증명과 `raw_outputs`는 공개하면 안 됩니다. |

검증에서는 기록과 계산이 맞는지만 봅니다. 채점한 답이 충분한지, 빠진 요금은 없는지는
[측정 절차와 비교 기준](measurement-protocol.md)에 따라 따로 판단해야 합니다.
