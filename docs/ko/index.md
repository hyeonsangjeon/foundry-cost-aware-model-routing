---
hide: [navigation, toc]
---

<div class="lab-home" markdown>
<div class="lab-lead" markdown>
<div class="lab-pitch" markdown>

<div class="lab-kicker"><span class="lab-measured">Azure AI Foundry</span> / 실험 12</div>

# 배포 하나에서<br>**세 모델이 답했습니다** {#foundry}

코딩 과제 24개를 네 경로로 세 번씩 보냈습니다. Balanced 경로는 배포가 하나인데,
요청에 따라 Grok이 답하기도 하고 GPT가 답하기도 했습니다.
경로를 바꿔 보면 답한 모델과 비용이 나옵니다.

[실험 보드 :material-arrow-right:](lab-notebook/index.md){ .md-button .md-button--primary }
[:material-play-outline: 오프라인 데모](/foundry-cost-aware-model-routing/ko/demo/?run=1){ .md-button }

<small>데모는 설치나 로그인 없이 무료로 볼 수 있습니다.</small>

</div>
<div class="lab-instrument" markdown>

<!-- route-picker -->

<div class="lab-source" markdown="span">한 환경에서 한 번 측정한 결과입니다. [네 경로 나란히 보기 :material-arrow-right:](manual/routing-measured-results.md)</div>

</div>
</div>

<div class="lab-example" markdown>
<div markdown>

<div class="lab-kicker">오프라인 예제 / 실험 02</div>

## 첫 답이 검사를 통과하지 못하면

테스트 코드를 작성하는 과제입니다. 답이 검사를 통과하지 못할 때만 다음 후보에게 맡깁니다.
모델 이름과 검사 결과는 예제용으로 미리 만들어 뒀습니다.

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

    [같은 과제 24개를 세 번 실행한 이유](lab-notebook/story-arc.md)

    첫 비교는 무효였고, 그다음에는 시간 초과와 빠진 요율이 문제였습니다.

-   :material-console: **첫 실행**

    [내 컴퓨터에서 예제 실행하기](manual/install.md)

    CLI를 설치하고 예제 과제 100개를 돌려 봅니다.

-   :material-source-branch: **실전 적용**

    [클라우드보다 로컬 모델을 먼저 쓰기](manual/openai-proxy.md)

    OpenAI 클라이언트에 Ollama나 MLX를 연결합니다.

</div>

??? question "내 Foundry 배포도 측정할 수 있나요?"

    이 사이트에서는 저장된 결과만 볼 수 있고, 측정은 내 컴퓨터에서 합니다.
    [Foundry를 설정](manual/foundry-setup.md)하고 [실행 계획과 예산을 검토](manual/run-plan.md)한 다음
    유료 호출을 승인하면 됩니다. [로컬 대시보드](manual/dashboard.md)로 실행한 기록은
    `results/cockpit/<run-id>`에 남습니다.

</div>
