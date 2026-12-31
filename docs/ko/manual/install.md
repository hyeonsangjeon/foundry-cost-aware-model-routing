# 오프라인 실험 시작하기

예제 과제 100개의 예상 비용을 두 방식으로 비교합니다. 하나는 과제마다 후보 중 가장 비싼 모델을 쓰고, 다른 하나는 라우터에 선택을 맡깁니다. [브라우저에서 바로 봐도](/foundry-cost-aware-model-routing/ko/demo/?run=1) 되고, 아래 순서대로 CLI를 설치해 내 컴퓨터에서 실행해도 됩니다. 어느 쪽이든 결과는 같고 실제 모델은 호출하지 않습니다.

직접 쓴 프롬프트를 모델에 보내려면 [로컬 모델을 연결](openai-proxy.md)하거나, [Azure Foundry를 설정](foundry-setup.md)하고 유료 실험을 준비하면 됩니다.

## CLI 설치

Git과 **Python 3.11 또는 3.12**가 필요합니다. Linux와 macOS에서는 터미널에서, Windows에서는 WSL에서 명령을 실행합니다. 인터넷은 저장소와 패키지를 내려받을 때만 쓰고, 실험에는 API 키도 모델 파일도 필요 없습니다.

```bash
git clone https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing
cd foundry-cost-aware-model-routing
```

=== "pip"

    ```bash
    python3.12 -m venv .venv
    . .venv/bin/activate
    python -m pip install -e .
    ```

    Python 3.11을 쓴다면 첫 줄의 `python3.12`를 `python3.11`로 바꿉니다.

=== "uv"

    ```bash
    uv venv --python 3.12 .venv
    . .venv/bin/activate
    uv pip install -e .
    ```

## 예제 실행

가상 환경을 활성화한 상태로 저장소 최상위 폴더에서 실행합니다.

```bash
cost-router --version
cost-router hero
```

출력 끝부분에 다음 네 줄이 나오면 제대로 실행된 것입니다.

```text
reproducibility  PASS
  PASS  coverage: 100.0% ≥ 100.0%
  PASS  savings: 25.5% ≥ 20.0%
  PASS  tasks: 100 ≥ 100
```

과제 100개가 모두 모의 검사를 통과했다는 뜻입니다. 예상 비용은 과제마다 가장 비싼 후보를 쓰면 $2.23이고, 라우터가 고르면 $1.66입니다. 과제마다 고른 모델의 비용만 더한 값이라, 실패했거나 고르지 않은 시도의 비용은 빠져 있습니다. 출력에 붙는 `measured=false`는 추정한 비용이라는 표시이고, Azure에서 청구되는 금액은 없습니다.

다음 명령을 실행하면 과제 하나의 선택 과정만 JSON으로 나옵니다.

```bash
cost-router route-once --task-id t-0078 --synth
```

`t-0078`에서는 첫 후보인 `mini-fast`가 모든 검사를 통과해 그대로 선택됩니다(`clean-first`). 가장 비싼 후보를 쓰는 방식에서는 이 과제를 `deep-reasoner`가 맡습니다. 둘 다 예제용으로 만든 가상 모델입니다.

첫 후보가 검사에 실패해서 다음 모델로 넘어가는 과제는 [CLI로 모델 선택 과정 확인하기](cli.md)에서 따라가 봅니다. 통과 기준을 바꿔서 실행하는 방법은 [YAML로 모델 선택 규칙 시험하기](experiments.md)에 있습니다.

??? question "명령을 찾지 못하거나 설치나 검사에 실패할 때"
    새 터미널을 열면 가상 환경이 꺼져 있으므로 저장소 폴더로 돌아가 위의 활성화 명령을 다시 실행해야 합니다. 설치가 안 될 때는 `python --version`으로 버전부터 봅니다. 3.11과 3.12에서만 설치됩니다. 설치는 됐는데 명령만 찾지 못한다면 `python -m router hero`로 실행해도 됩니다.

    `FAIL`이 나오고 종료 코드가 0이 아니면 결과가 통과 기준에 못 미친 것입니다. 기준을 고치기 전에 `experiments/hero.yaml`의 입력값과 `cost-router hero --json`의 결과를 먼저 확인합니다.

??? example "다른 예제와 개발용 검사"
    `cost-router experiment list`를 실행하면 다른 예제의 이름이 나옵니다. `cost-router replay`는 과제 5개의 선택 과정을, `cost-router replay --synth`는 100개 전체의 선택 과정을 출력합니다.

    Make를 쓴다면 선택 과정은 `make replay`와 `make replay-all`로, 합계는 `make evals`와 `make evals-all`로 볼 수 있습니다. 코드를 고칠 때는 `python -m pip install -e ".[dev]"`나 `make dev`로 개발 도구를 설치합니다. 그러면 `make test`, `make lint`, `make check`도 쓸 수 있습니다.

??? info "설치에 걸린 시간"
    Linux 컴퓨터 한 대에서 잰 시간이라 환경이 다르면 달라집니다. 1초가 안 되는 마지막 행은 설치를 끝낸 뒤 명령만 실행한 시간입니다.

    | 구간 | CPython 3.11.15 | CPython 3.12.13 |
    | --- | ---: | ---: |
    | `git clone --depth 1` | 1.17초 | 1.37초 |
    | 가상 환경을 만들고 설치(pip 캐시 없이) | 7.18초 | 4.83초 |
    | 가상 환경을 만들고 설치(pip 캐시 사용) | 6.59초 | 4.60초 |
    | `cost-router hero --json` | 0.12초 | 0.12초 |

    마지막 행은 3회 실행한 값의 중앙값입니다(최솟값 0.12초, 첫 실행 0.18초). 시스템 정보에는 Ubuntu 22.04.5 LTS, x86_64, 가상 CPU 8개, `Linux-3.10.102-x86_64-with-glibc2.35`로 나왔고, 커널과 배포판이 실제로 맞는지는 따로 검증하지 않았습니다. Python은 두 버전 모두 uv로 설치했습니다. 캐시 없이 설치한 시간은 `pip install --no-cache-dir`로 쟀습니다.

## Foundry API로 구현하기 {#foundry-api}

위에서 실행한 `cost-router hero`는 비용만 계산하고 요청은 보내지 않습니다. API로 요청을 보내는 코드는 `samples/foundry` 폴더의 `first_call.py`에 있습니다. 이 샘플은 코딩 과제 하나를 Model Router 배포에 보내고, 어느 모델이 답했는지 출력합니다.

```python title="samples/foundry/first_call.py"
--8<-- "samples/foundry/first_call.py:call"
```

위에서 만든 가상 환경을 활성화한 상태에서 Foundry용 패키지를 추가로 설치하고 샘플을 실행합니다. `--live`를 붙이지 않으면 내 컴퓨터에서 도는 연습용 서버가 대신 답하므로 Azure 계정은 필요 없습니다.

=== "pip"

    ```bash
    python -m pip install -e '.[foundry]'
    ```

=== "uv"

    ```bash
    uv pip install -e '.[foundry]'
    ```

```bash
python samples/foundry/first_call.py          # 연습용 서버로 무료 실행
python samples/foundry/first_call.py --live   # 내 Azure 배포 호출 (요금 발생)
```

```text
Offline replies. Nothing is sent to Azure (measured=false).

requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
```

답한 모델과 토큰 수는 연습용 서버가 만든 예시입니다. 전체 코드는 [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)에서 볼 수 있고, `--live`로 실행하기 전에 준비할 배포와 `.env`는 [Foundry API 샘플 코드](foundry-samples.md#live)에 정리했습니다.
