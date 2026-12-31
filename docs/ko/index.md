---
hide: [navigation, toc]
---

<div class="lab-home" markdown>
<div class="lab-lead" markdown>
<div class="lab-pitch" markdown>

<div class="lab-kicker"><span class="lab-measured">Azure AI Foundry</span> / 실험 12</div>

# 배포 하나로<br>**세 가지 모델 사용하기** {#foundry}

Model Router는 요청마다 모델을 하나씩 골라 줍니다. 실험 12에서는 코딩 과제 24개를 네 경로로
세 번씩 보냈고, Balanced 경로에서는 배포 하나로 Grok, GPT-5.4, GPT-5.5를 사용했습니다.
경로를 바꾸면 사용한 모델과 비용을 비교할 수 있습니다.

[실험 보드 :material-arrow-right:](lab-notebook/index.md){ .md-button .md-button--primary }
[:material-play-outline: 오프라인 데모](/foundry-cost-aware-model-routing/ko/demo/?run=1){ .md-button }

<small>데모는 설치나 로그인 없이 무료로 볼 수 있습니다.</small>

</div>
<div class="lab-instrument" markdown>

<!-- route-picker -->

<div class="lab-source" markdown="span">한 환경에서 한 번 측정한 결과입니다. [네 경로 나란히 보기 :material-arrow-right:](manual/routing-measured-results.md)</div>

</div>
</div>

<div class="lab-example lab-code" markdown>
<div markdown>

<div class="lab-kicker">샘플 코드</div>

## Foundry API로 호출하기

요청의 `model`에는 모델 이름 대신 Model Router 배포의 이름을 적습니다. 그러면 라우터가 모델을 하나 골라
요청을 넘기고, 답한 모델의 이름은 응답의 `model`에 나옵니다. 프롬프트 하나를 세 모델에 보내는 샘플과
비용을 계산하는 샘플도 있습니다.

[샘플 코드 모두 보기 :material-arrow-right:](manual/foundry-samples.md)

</div>

```python
response = client.chat.completions.create(
    model="model-router",  # 배포 이름
    messages=[{"role": "user", "content": prompt}],
    max_completion_tokens=8192,
)

print(response.model)  # grok-4-1-fast-reasoning
print(response.usage)  # 비용 계산에 쓰는 토큰 수
```

</div>

<div class="lab-example" markdown>
<div markdown>

<div class="lab-kicker">오프라인 예제 / 실험 02</div>

## 통과할 때까지 다음 모델 시도하기 {#_1}

테스트 코드를 작성하는 과제입니다. 답이 검사를 통과하지 못할 때만 다음 후보에게 맡깁니다.
모델 이름과 검사 결과는 예제용으로 미리 만들어 뒀습니다.

[모델을 고르는 과정 보기 :material-arrow-right:](manual/concept.md)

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

    [같은 과제 24개로 세 번 비교하기](lab-notebook/story-arc.md)

    두 번째에는 요율표와 출력 한도를, 세 번째에는 대기 시간을 바꿨습니다.

-   :material-console: **첫 실행**

    [내 컴퓨터에서 예제 실행하기](manual/install.md)

    CLI를 설치하고 예제 과제 100개를 돌려 봅니다.

-   :material-source-branch: **실전 적용**

    [클라우드보다 로컬 모델을 먼저 쓰기](manual/openai-proxy.md)

    OpenAI 클라이언트에 Ollama나 MLX를 연결합니다.

</div>

??? info "내 Foundry 배포 측정하기"

    이 사이트에서는 저장된 결과만 볼 수 있고, 측정은 내 컴퓨터에서 합니다.
    [Foundry를 설정](manual/foundry-setup.md)하고 [실행 계획과 예산을 검토](manual/run-plan.md)한 다음
    유료 호출을 승인하면 됩니다. [로컬 대시보드](manual/dashboard.md)로 실행한 기록은
    `results/cockpit/<run-id>`에 남습니다.

</div>
