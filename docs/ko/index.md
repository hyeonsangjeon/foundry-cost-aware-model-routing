---
hide: [navigation, toc]
---

<div class="lab-home" markdown>
<div class="lab-lead" markdown>
<div class="lab-pitch" markdown>

<div class="lab-kicker"><span class="lab-measured">Azure AI Foundry</span> / 실험 12</div>

# 배포는 하나,<br>**답한 모델은 셋.** {#foundry}

코딩 과제 24개를 경로마다 세 번씩 보냈습니다.
**Balanced**는 요청마다 Grok이나 GPT 중 하나를 골랐습니다.
경로를 바꿔 응답 모델과 비용을 비교해 보세요.

[실험 보드 :material-arrow-right:](lab-notebook/index.md){ .md-button .md-button--primary }
[:material-play-outline: 오프라인 데모](/foundry-cost-aware-model-routing/ko/demo/?run=1){ .md-button }

<small>설치나 로그인 없이 무료로 보는 데모입니다.</small>

</div>
<div class="lab-instrument" markdown>

<!-- route-picker -->

<div class="lab-source" markdown="span">한 환경에서 한 번 측정한 기록입니다. [네 경로 나란히 보기 :material-arrow-right:](manual/routing-measured-results.md)</div>

</div>
</div>

<div class="lab-example" markdown>
<div markdown>

<div class="lab-kicker">오프라인 예제 / 실험 02</div>

## 첫 답이 틀리면 어떻게 할까요?

테스트를 작성하는 과제입니다. **검사에 실패한 경우에만** 다음 후보로 넘어갑니다.
여기서는 실제 Foundry 모델이 아니라 예시 이름과 미리 만든 검사 결과를 씁니다.

[선택 과정 따라가기 :material-arrow-right:](manual/concept.md)

</div>
<div class="lab-trace" markdown>

**`merge_intervals` 테스트 작성** <small>t-0006</small>

1. `mini-fast` *테스트 실패*
2. `swift-coder` *테스트 실패*
3. `balanced-pro` **채택**

</div>
</div>

<div class="lab-reading" markdown>

-   :material-notebook-outline: **실험 노트**

    [같은 24문제를 세 번 돌린 이유](lab-notebook/story-arc.md)

    시간 초과를 고치다 뜻밖의 빈칸을 발견했습니다.

-   :material-console: **첫 실행**

    [내 컴퓨터에서 예제 재생하기](manual/install.md)

    다섯 건의 선택을 확인한 뒤 100건으로 늘려 봅니다.

-   :material-source-branch: **실전 적용**

    [클라우드 전에 로컬 모델부터 쓰기](manual/openai-proxy.md)

    OpenAI 클라이언트에 Ollama나 MLX를 연결합니다.

</div>

??? question "내 Foundry 배포도 측정할 수 있나요?"

    이 사이트가 아닌 내 컴퓨터에서 가능합니다. [Foundry를 설정](manual/foundry-setup.md)하고
    [실행 계획과 예산을 확인](manual/run-plan.md)한 뒤 유료 호출을 승인하세요.
    [로컬 대시보드](manual/dashboard.md)는 기록을 `results/cockpit/<run-id>`에 저장합니다.

</div>
