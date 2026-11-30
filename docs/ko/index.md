# 비용을 고려한 Foundry 모델 라우팅

> **태스크를 통과할 수 있는 가장 싼 모델부터 시도합니다. 결과를 검사하고 실패하면 다음 모델을
> 부릅니다. 통과율 상승이 추가 비용만큼 가치가 있을 때만 더 비싼 모델을 쓰고, 결과를 검증할
> 증거를 기록합니다.**

이 페이지는 프로젝트 설치, 실험 실행, 결과 확인, 재현 방법을 정리합니다. 실험은 두 종류입니다.
하나는 실제 Azure Foundry를 호출해 측정한 실측 결과이고(실험 09·10·11·12·13), 다른 하나는 합성
데이터로 라우팅 로직을 검증하는 오프라인 실험입니다(실험 01–08). 오프라인 실험은 네트워크나
외부 호출 없이 같은 입력이면 같은 결과가 나옵니다.

!!! success "실측 결과 (measured=true · directional)"
    **실험 12(2차 유료 실측)** 에서 `router-cost`(Model Router의 Cost 모드)의 비용은
    `direct-premium`(프리미엄 모델 직접 호출 · `gpt-5.6-sol`)보다 **95.2% 낮았습니다**.
    통과율 차이는 **4.17퍼센트포인트** 이내였습니다. 이 결과는 24과제 × 4arm × n=3 = 288 계획
    셀, 단일 테넌트, 1회 측정에서 나왔으므로 방향성 신호이지 통계적 신뢰가 아닙니다.
    사전등록한 공개 기준은 통과했습니다.

    **이 숫자에는 조건 두 가지가 함께 따라갑니다.** 통과율 차이는 코드 품질이 아니라 전송
    타임아웃에서 나왔습니다. 그리고 [실험 13](lab-notebook/13-router-modes-rate-card-gap.md)이
    뒤에 확인한 대로, **비교 전략(arm)의 비용은 그 모드의 고정된 성질이 아니라 그날 라우터가
    어떤 백엔드를 내줬는지에 달린 값**입니다. 절감률도 어느 실행에서 무엇과 무엇을 견줬느냐에
    따라 달라지며, 사이트에는 비교 대상이 다른 값이 둘 더 있습니다
    ([정직함 규약](honesty.md)).
    → [라우팅 모드 실측 결과 대시보드](manual/routing-measured-results.md)

![실험 12 비용 대 통과율 산점도(measured=true, evidence_tier=directional): router-cost $0.06·통과율 95.8% 대 direct-premium $1.34·통과율 100.0% — 비용 95.2% 절감](/foundry-cost-aware-model-routing/assets/03d/cost-vs-quality-scatter.svg)

*`measured=true` · `evidence_tier=directional` — 실제 Azure AI Foundry에서 실행한 실험
12(24개 코딩 과제 × 4arm × n=3)의 결과입니다. `router-cost`($0.06 · 통과율 95.8%)가
`direct-premium`($1.34 · 통과율 100.0%)보다 비용이 **95.2% 낮았습니다**. 단일 테넌트·1회
측정의 방향성 신호이며 통계적 신뢰가 아닙니다. 통과율 격차는 코드 품질이 아니라 타임아웃에서
나왔고, 라우터 지출은 그날 배정된 백엔드 구성에 좌우됩니다.
→ [라우팅 모드 실측 결과](manual/routing-measured-results.md)*

결과를 비교하기 전에 Foundry가 이미 하는 일과 이 저장소가 더하는 일을 나눠 보겠습니다.

!!! abstract "내장 Model Router가 모델을 고른 뒤 이 저장소가 하는 네 가지"
    Azure AI Foundry **내장 Model Router**는 배포 하나로 크로스 프로바이더 **모델 선택**을
    처리합니다. 이 저장소는 그것을 **대체하지 않습니다**. 실행 과정에 네 가지 통제를 더합니다.
    ① 답을 실행 신호로 확인하고 실패한 경우에만 상위 모델을 시도합니다(**검증**) · ② 선택하지
    않은 후보까지 포함한 호출 비용을 합산합니다 · ③ 승인한 지출 한도에서
    멈춥니다 · ④ 다시 재생할 수 있는 기록에 모든 결정을 남깁니다(**감사 원장**). *내장
    라우터는 모델을 고르고, 이 저장소는 결과를 확인하고 지출을 통제하고 실행 기록을 남깁니다.*

[실험 07 · 단일 호출 라우팅](lab-notebook/07-model-router.md)은 모델을 한 번만 고르는 방식과
실패한 뒤 다시 시도할 수 있는 방식을 비교합니다. 합성 데이터에서 일반 **`single-call`** arm은
한 번 고르고 멈춰 **통과율(pass rate) 52%**를 냅니다. 관찰-후-에스컬레이션은 첫 결과를
확인하고 실패한 경우에만 상위 모델로 옮겨 **100%**에 도달합니다. 두 숫자 모두
`measured = false` 투영입니다.

여기서 **통과율(pass rate)** 은 **끝까지 통과(해결)한 태스크의 비율**입니다. 오프라인 CLI·실험
계약은 이 필드를 `coverage`로 부릅니다. 실측 결과에는 답이 도착해 실제로 채점할 수 있었던 셀의
비율인 **채점 커버리지**도 따로 나옵니다. 둘은 다른 지표입니다
([용어집](manual/glossary.md)).

아래 두 트랙은 숫자가 오프라인 계산에서 나왔는지 실제 호출에서 나왔는지를 구분합니다.

!!! warning "정직함이 먼저입니다 — 두 트랙"
    모든 결과는 두 트랙 중 하나에 속합니다. `measured` 라벨은 숫자가 실제 모델 호출에서
    나왔는지, 오프라인 계산에서 나왔는지를 알려 줍니다.

    **투영 트랙(실험 01–08)** 은 합성 데이터로 계산합니다(`labels.measured = false`). 실제 모델을
    부르지 않으며 모델 이름도 일반 자리표시자입니다. 이 숫자는 측정된 절감이 아닙니다.

    **실측 트랙(실험 09·10·11·12·13)** 은 실제 Azure Foundry 호출(`measured = true`)과 실제
    배포명을 씁니다. 그래도 근거 수준은 다섯 실험 모두 `evidence_tier = directional`입니다 —
    실험 09·10은 큐레이션 과제 5건, 실험 11·12·13은 24과제 × 4arm × n=3 = 288 계획 셀이며
    모두 단일 테넌트·1회 측정에서 나온 **방향성 신호**이지 통계적 신뢰가 아닙니다. 실험 11은
    사전등록 게이트 둘을 넘지 못해 **무효(VOID)**입니다 — 측정 자체는 남지만 계획한 비교의
    근거로는 쓸 수 없습니다. 실험 13은 게이트를 전부 통과했지만 Balanced arm의 12개 호출이
    요율 카드에 행이 없는 모델로 가 그 arm이 **cost-incomplete**이며, 그 arm의 절감 주장은
    싣지 않습니다. 각 페이지의 라벨을 확인하세요. 실제 절감은 여러분의 워크로드 구성과 요율에
    따라 달라집니다.

## 30초 안에 확인하기

```bash
git clone https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing
cd foundry-cost-aware-model-routing
pip install -e .          # cost-router 콘솔 스크립트 설치
cost-router hero          # 기본 비용·통과율 실험을 한 번에 실행
```

`cost-router hero`가 출력하는 before/after 블록(합성 워크로드 100건):

```text
before / after  (offline projection over synthetic data; labels.measured=false)
  BEFORE  naive: premium model on every task   $2.23
  AFTER   cost-aware routing                   $1.66
  SAVED   $0.57  (25.5% lower)  at 100.0% coverage

spotlight  t-0078 · validate · clean-first
  routed  mini-fast      $0.0003
  naive   deep-reasoner  $0.0071   (24.1x more)

reproducibility  PASS
  PASS  coverage: 100.0% ≥ 100.0%
  PASS  savings: 25.5% ≥ 20.0%
  PASS  tasks: 100 ≥ 100
```

대시보드로 라이브 관찰까지 한 번에:

```bash
cost-router hero --serve   # 실행 후 오프라인 대시보드를 띄웁니다
# 브라우저에서 http://127.0.0.1:8000/?run=1 열기 → 로드 즉시 자동 재생
```

!!! success "설치 없이 바로 체험 · 인터랙티브 오프라인 데모"
    클론하기 전에 결과를 보려면 브라우저에서 **인터랙티브 오프라인 데모**를 여세요.
    합성 워크로드 100건의 before/after와 대표 태스크가 자동으로 재생됩니다.

    [:material-rocket-launch: 인터랙티브 오프라인 데모 열기 (자동 재생)](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/demo/?run=1){ .md-button .md-button--primary target=_blank }

    이 데모는 GitHub Pages에 미리 렌더링된 정적 파일입니다 — 서버도, 네트워크
    호출도, 비밀값도 없고 **과금되는 라이브 대시보드가 아닙니다**. 숫자는
    `cost-router hero`와 동일하게 생성됩니다.

## OpenAI 호환 로컬 프록시 (Ollama / Apple Silicon MLX)

기존 OpenAI SDK 클라이언트의 `base_url`만 바꾸면 로컬 프록시(`/v1/chat/completions`)를
통해 Ollama 또는 Apple Silicon MLX 로컬 모델을 먼저 시도하고, 응답을 검증(HTTP 오류,
빈 출력, `json_object` 형식 위반)해 실패한 경우에만 클라우드 프런티어 모델로
에스컬레이션합니다. 호출 전 지출 한도(`HTTP 429 budget_exceeded`)로 예산을 지키고, 모든
요청을 해시 체인 비용 원장에 봉인합니다.

```bash
# Ollama 또는 Apple Silicon MLX 로컬 우선 -> 클라우드 프런티어 에스컬레이션
cost-router proxy --preset ollama-to-frontier --port 8787 --budget-usd 5.00 --ledger proxy-ledger.jsonl
cost-router proxy --preset mlx-to-frontier --port 8787 --budget-usd 5.00

# 키 없이 로컬 스텁 업스트림으로 전체 경로를 점검하는 스모크 테스트 (measured=false)
cost-router proxy --smoke

# 해시 체인 무결성과 기록된 usage 기준 비용 재생 검증
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8787/v1",
    api_key="local-no-key-needed",
)
resp = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "이 변경 내역을 세 줄로 요약해 주세요."}],
)
```

로컬 스모크 테스트(`--smoke` / `python scripts/smoke_proxy.py`)는 로컬 스텁 업스트림을
호출하므로 `measured=false`로 기록되고, 실제 Ollama·Apple Silicon MLX·클라우드 호출은
`measured=true`로 기록됩니다. 엔드포인트·프리셋·환경 변수·응답 헤더 전체 안내 →
[OpenAI 호환 로컬 프록시 매뉴얼](manual/openai-proxy.md).

## 목업이 아니라 당신의 Azure로 — 로컬 브라우저 실행 화면

위 오프라인 데모는 읽기 전용이며 이미 측정해 커밋한 결과를 보여 줍니다. 로컬 버전은 같은 화면을
실제 Foundry 배포에 대고 라이브로 실행합니다. 브라우저에는 자격 증명이 들어가지 않습니다.
`127.0.0.1`과 세션 토큰만 쓰고 Entra 로그인은 `az login`에서 읽습니다.

```bash
az login                      # 키리스 Entra — 브라우저에 입력란 없음
cost-router dashboard --live  # 127.0.0.1 + 임의 포트 + 세션 토큰 URL 출력
```

같은 UI에서 먼저 연결을 확인하고 나갈 프롬프트와 dry-run 비용을 보여 줍니다. 사람이
**승인하고 실행**을 선택하기 전에는 실행하지 않습니다. 그다음 실시간 진행 상황을
보여 주고 `results/cockpit/<run-id>` 스냅샷을 재생합니다. 전체 설정은
[Foundry 실전 구성](manual/foundry-setup.md) → [커스터마이징·브라우저 실행 화면](manual/customize.md) →
[감사 원장](manual/ledger.md) 순서로 진행하면 됩니다.

## 무엇을 보게 되나요

<div class="grid cards" markdown>

-   :material-check-decagram: **실측 결과 · 실험 12에서 router-cost 95.2% 절감**

    ---

    실험 12(`measured=true` · directional)에서 `router-cost`의 비용은 `direct-premium`
    기준선보다 **95.2% 낮았습니다**. 통과율 차이는 4.17퍼센트포인트 이내였습니다.
    → [라우팅 모드 실측 결과](manual/routing-measured-results.md)

-   :material-rocket-launch: **기본 실행 모드**

    ---

    한 커맨드가 before/after 결과, 대표 태스크, 재현성 자체 점검을 출력합니다.
    → [실험 01 · 저렴한 모델 우선 라우팅](lab-notebook/01-hero.md)

-   :material-scale-balance: **같은 통과율, 더 낮은 비용**

    ---

    항상 가장 싼 모델만 고르면 태스크의 22%만 풉니다. 항상 프리미엄 모델을 고르면 100%를
    풀지만 비용이 가장 큽니다. 라우팅은 싼 모델부터 시작해 실패하면 상위 모델로 옮기므로
    **100% 통과율을 지키며** 비용을 낮춥니다. → [핵심 개념](manual/concept.md)

-   :material-file-document-check: **재현 가능한 감사 원장**

    ---

    모든 라우팅 결정을 해시 체인 JSONL에 기록합니다. 저장된 입력을 다시 돌렸을 때 결과가
    바이트 단위로 같아야 합니다. → [감사 원장](manual/ledger.md)

-   :material-flask: **실험노트**

    ---

    실험노트에는 각 실험을 어떻게 돌렸는지, 어떤 정직 라벨이 붙는지, 어떤 숫자가 나왔는지를
    기록합니다. → [실험노트 소개](lab-notebook/index.md)

</div>

## 다음 단계

- 처음이라면 → [30초 설치](manual/install.md)
- OpenAI 호환 로컬 프록시(Ollama / Apple Silicon MLX) → [OpenAI 호환 로컬 프록시](manual/openai-proxy.md)
- 왜 이렇게 라우팅하는지 → [핵심 개념](manual/concept.md)
- 나만의 실험을 만들고 싶다면 → [실험 설정(YAML)](manual/experiments.md)
- 이 프로젝트의 주장 경계 → [정직함 규약](honesty.md)
