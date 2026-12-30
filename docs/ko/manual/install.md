# 오프라인 실험 시작하기

예제 과제 100개를 매번 가장 비싼 모델에 맡길 때와 라우터가 모델을 고를 때의 비용을 비교해 보세요. [브라우저에서 바로 보기](/foundry-cost-aware-model-routing/ko/demo/?run=1)를 열거나 아래 명령으로 같은 결과를 확인할 수 있습니다. 두 방법 모두 실제 모델을 호출하지 않습니다.

직접 프롬프트를 보내려면 [로컬 모델 연결하기](openai-proxy.md) 또는 [유료 실험을 위한 Azure Foundry 설정](foundry-setup.md)으로 이동하세요.

## CLI 설치하기

Linux나 macOS의 터미널에서 Git과 **Python 3.11 또는 3.12**를 준비하세요. Windows에서는 WSL을 쓰세요. 저장소와 패키지를 내려받을 때만 인터넷에 연결하면 됩니다. 실험에는 API 키도, 모델 파일도 필요 없습니다.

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

    Python 3.11을 쓰면 첫 줄의 `python3.12`를 `python3.11`로 바꾸세요.

=== "uv"

    ```bash
    uv venv --python 3.12 .venv
    . .venv/bin/activate
    uv pip install -e .
    ```

## 예제 실행하기

가상 환경을 활성화한 채 저장소 최상위 폴더에서 실행하세요.

```bash
cost-router --version
cost-router hero
```

출력 끝부분에서 다음 네 줄을 확인하세요.

```text
reproducibility  PASS
  PASS  coverage: 100.0% ≥ 100.0%
  PASS  savings: 25.5% ≥ 20.0%
  PASS  tasks: 100 ≥ 100
```

모의 검사에서 과제 100개가 모두 통과했습니다. 예상 비용은 **$2.23에서 $1.66으로** 줄었습니다. 여기서는 모든 시도가 아니라 과제별로 최종 선택한 모델의 비용만 합산합니다. `measured=false`는 Azure 청구액이 아닌 추정치라는 뜻입니다.

예를 들어 `t-0078`에서는 첫 후보인 `mini-fast`가 모든 검사를 통과했습니다(`clean-first`). 가장 비싼 모델을 썼다면 `deep-reasoner`를 골랐을 겁니다. 두 이름 모두 가상의 모델을 가리킵니다. 다음 명령으로 선택 과정을 확인하세요.

```bash
cost-router route-once --task-id t-0078 --synth
```

**다음 단계:** [검사에 실패해 다음 모델을 고른 사례](cli.md)를 살펴보거나 [실험 통과 기준을 바꿔 보세요](experiments.md).

??? question "명령을 찾지 못하거나 설치 또는 검사에 실패하면?"
    새 터미널을 열었다면 저장소 폴더로 돌아가 위의 가상 환경 활성화 명령을 다시 실행하세요. `python --version`으로 버전도 확인하세요. 3.11과 3.12만 설치를 지원합니다. 설치한 CLI는 `python -m router hero`로도 실행할 수 있습니다.

    `FAIL`이 나오고 종료 코드가 0이 아니면 실험이 기준에 미달한 것입니다. 기준을 바꾸기 전에 `experiments/hero.yaml`의 입력값과 `cost-router hero --json`의 결과를 확인하세요.

??? example "다른 예제와 개발용 검사"
    `cost-router experiment list`로 예제를 찾아보세요. `cost-router replay`는 과제 5개, `cost-router replay --synth`는 100개 전체의 선택 과정을 보여 줍니다.

    Make를 쓴다면 `make replay`와 `make replay-all`로 선택 과정을, `make evals`와 `make evals-all`로 합계를 확인할 수 있습니다. `python -m pip install -e ".[dev]"` 또는 `make dev`로 개발 도구를 설치하면 `make test`, `make lint`, `make check`도 쓸 수 있습니다.

??? info "설치에는 얼마나 걸렸나요?"
    한 Linux 환경에서 관찰한 시간으로, 다른 환경에서도 같은 속도를 보장하지는 않습니다. 1초가 채 걸리지 않은 구간은 **설치를 마친 뒤** 명령을 실행한 시간입니다.

    | 구간 | CPython 3.11.15 | CPython 3.12.13 |
    | --- | ---: | ---: |
    | `git clone --depth 1` | 1.17초 | 1.37초 |
    | 가상 환경 생성 후 설치, pip 캐시 미사용 | 7.18초 | 4.83초 |
    | 가상 환경 생성 후 설치, pip 캐시 사용 | 6.59초 | 4.60초 |
    | `cost-router hero --json` | 0.12초 | 0.12초 |

    마지막 행은 3회 실행의 중앙값입니다(최솟값 0.12초, 첫 실행 0.18초). 시스템이 보고한 환경은 Ubuntu 22.04.5 LTS, x86_64, 가상 CPU 8개, `Linux-3.10.102-x86_64-with-glibc2.35`입니다. 커널과 배포판 정보는 별도로 검증하지 않았습니다. 두 Python 버전 모두 uv로 설치했고, 캐시를 쓰지 않을 때는 `pip install --no-cache-dir`을 사용했습니다.
