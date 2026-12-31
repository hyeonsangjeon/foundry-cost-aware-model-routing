# 같은 과제 24개로 세 번 비교하기 {#24}

Model Router의 세 모드를 `gpt-5.6-sol` 직접 호출과 비교하려고 코딩 과제 24개를 준비했습니다.
같은 비교를 세 번 하면서 두 번째와 세 번째 실행 전에 설정을 바꿨습니다. 첫 번째 비교는 무효로
처리했고, 두 번째에서는 시간 초과로 과제를 놓쳤고, 세 번째에서는 요율표에 없는 모델이 답했습니다.

## 첫 번째 비교에서 출력 한도와 요율 확인하기 {#_1}

[실험 11](11-router-modes-void.md)에서는 출력 한도가 작아서 Quality의 답을 충분히 채점하지
못했습니다. 이와 별개로 125건은 캐시된 입력의 요율이 없어 비용을 계산할 수 없었습니다.
두 문제 중 하나만 있었어도 비교는 무효였습니다.

무효가 된 기록도 지우지 않았습니다. 다음 실험에서 설정을 왜 바꿨는지 여기에 나오기 때문입니다.

## 두 번째 비교에서 시간 초과 확인하기 {#11}

[실험 12](12-router-modes-measured.md)에서는 빠진 캐시 입력 요율을 채우고 출력 한도를 늘렸습니다.
네 경로의 비용을 모두 계산할 수 있게 됐습니다. 통과한 과제는 라우터의 세 모드가 24개 중
23개씩이었고, 직접 호출은 24개 전부였습니다.

세 모드가 놓친 과제를 기록에서 확인했습니다. Cost와 Balanced가 놓친 과제는
`toll-schedule`, Quality가 놓친 과제는 `dedupe-stable`이었고 모두 세 번 다 시간이 초과됐습니다.
클라이언트가 응답을 읽을 때 90초까지만 기다렸기 때문입니다. 이렇게 끊긴 11건은 전부 라우터를 거친 요청이었습니다.

과제 하나를 통과하려면 세 번 중 두 번은 검사를 통과해야 한다고 실행 전에 정해 뒀습니다.
답이 제때 오지 않은 시도는 통과로 세지 않습니다. 코드를 기다리는 사람에게는 맞는 기준이지만,
이 점수로 어느 모델이 코드를 더 잘 쓰는지는 알 수 없습니다. 그래서 다음 실험에서는 대기 시간을 바꿨습니다.

## 세 번째 비교에서 답한 모델 확인하기 {#_2}

[실험 13](13-router-modes-rate-card-gap.md)에서는 읽기 제한을 180초로 늘렸습니다. 시간 초과는
한 건으로 줄었고 네 경로 모두 과제 24개를 통과했습니다. 설정에는 전체 제한 시간도 240초로
적었지만 클라이언트가 실제로 적용한 것은 읽기 제한뿐입니다.

Balanced에서 답한 모델은 실험 12와 달랐습니다. 두 실험 모두 `model-router` 배포로 요청을 보냈습니다.

| 경로 | 응답에 적힌 모델 |
| --- | --- |
| 실험 12의 Balanced | Grok 57건, `gpt-5.4` 9건, `gpt-5.5` 3건 |
| 실험 13의 Balanced | `gpt-5.6-sol` 60건, `gpt-5.6-terra` 12건 |

실험 13에 쓴 요율표에는 `gpt-5.6-terra`가 없었습니다. 12건의 비용을 계산할 수 없어서
Balanced의 절감률은 싣지 않았습니다. Foundry가 왜 다른 모델을 골랐는지는 응답 기록만으로 알 수 없습니다.

## 비용과 함께 볼 항목 {#_3}

세 번 실행하고 나서는 비용을 볼 때 어떤 모델이 답했는지, 답이 오지 않은 요청은 몇 건인지,
모든 응답에 요율이 있는지를 함께 봅니다. 셋 다 문제가 없더라도 한 환경에서 과제 24개로 얻은
결과라서 다음 실행도 같을 거라고 장담할 수는 없습니다.

Azure를 호출하기 전에는 미리 만든 예제로 더 작은 실험을 했습니다. 저렴한 후보가 실패했을 때
한 번 더 시도할 만한지 보려는 것이었습니다. [코드 수정 예제](08-arena.md)에서는 두 번째 후보가
통과한 대신 대기 시간이 길어졌고, [어려운 과제 여섯 개](04-no-free-lunch.md)에서는 비용이 전혀 줄지 않았습니다.

## Foundry API로 구현하기 {#foundry-api}

세 번 비교하면서 바꾼 출력 한도, 대기 시간, 요율표는 모두 실행 계획 파일에 적습니다. 아래는 네 경로를
비교하는 예시 계획의 일부이고, 여기 적힌 값은 실험 13과 같습니다. 요율표는 같은 파일의 `rate_card`에
지정합니다. 실험 13에는 8월 5일 요율표를 썼지만, 이 예시에는 `gpt-5.6-terra`를 추가한 8월 15일 요율표를
적어 뒀습니다.

```yaml title="samples/foundry/four_routes.example.yaml"
--8<-- "samples/foundry/four_routes.example.yaml:limits"
```

다음 명령은 로컬 파일만 읽어 계획을 요약해 보여 주고, Azure에는 접속하지 않습니다.

```bash
cost-router benchmark plan --config samples/foundry/four_routes.example.yaml
```

```text title="출력의 일부"
    planned cells   : 288
    transport cutoffs : read 180s, overall 240s (NOT ENFORCED: no runner deadline)
                        differs from committed default: read 90s → 180s, overall 120s → 240s
    preregistration   : NONE PINNED — `benchmark run --live` will refuse
```

이 예시에는 비교 기준을 실행 전에 적어 두는 사전등록 문서가 없습니다. 그래서 마지막 줄에 나오듯, 유료 실행
명령인 `benchmark run --live`를 쓰면 CLI가 거부합니다. 실제로 비교하려면 사전등록 문서를 만들고
[계획을 검토해서 승인](../manual/run-plan.md)받아야 합니다. 계획 전체는
[`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml)에,
배포를 만드는 스크립트는 [Foundry API 샘플 코드](../manual/foundry-samples.md#setup)에 있습니다.

[실험 12 결과 보기](../manual/routing-measured-results.md){ .md-button .md-button--primary }
[실험 13개 모두 보기](index.md){ .md-button }

7월에 대시보드를 만들면서 적은 기록은 [개발 일지](devlog.md)에 있습니다.
