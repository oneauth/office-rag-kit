# qwen4-office-kit → 사내 RAG 키트

Qwen4 사무실 로컬 구동은 폐기. 본 키트는 **사내 RAG 전용**:

- 임베딩: 사내 제공 EmbeddingGemma2 (`http://common.llm.skhynix.com/v1/embeddings`, config.json 기본값)
- 답변 생성: 사내 LLM 게이트웨이 (같은 호스트 `/v1/chat/completions`, chat_model은 config에서 지정 가능·빈값=게이트웨이 기본)
- 저장: SQLite (외부 패키지 불필요, numpy만) · 해시 증분 인덱싱 · 삭제 파일 자동 반영

## 설치·사용 (사무실 4줄)

```powershell
cd D:\qwen4; mkdir rag 2>$null; cd rag
irm https://raw.githubusercontent.com/oneauth/office-rag-kit/main/rag_setup.ps1 -OutFile rag_setup.ps1; .\rag_setup.ps1
# → config.json 메모장: sources(소스 폴더들) 채우고 저장
python rag_index.py config.json
python rag_ask.py "kafka 배포 방법" 5
```

- 검색만: `python rag_search.py "질의" 5`
- config.json: `chat_model`에 게이트웨이 모델명 지정 가능 (빈값 = 기본 모델)

## Qdrant K8s 서비스 모드 (사무실 K8s 있을 때 — 권장)

1. Qdrant 배포:
   ```powershell
   cd D:\qwen4\rag
   irm https://raw.githubusercontent.com/oneauth/office-rag-kit/main/office_rag/k8s/qdrant.yaml -OutFile qdrant.yaml
   kubectl apply -f qdrant.yaml
   kubectl get svc qdrant   # NodePort 30833 확인
   ```
2. config.json에 추가:
   ```json
   "qdrant_url": "http://<노드IP>:30833",
   "qdrant_collection": "office_docs",
   "vector_dim": 768
   ```
3. 인덱싱·검색 (pip 불필요 — REST API 직결):
   ```powershell
   python rag_index_qdrant.py config.json
   python rag_search_qdrant.py "질의" 5
   ```
- 벡터: 768차원 코사인 (EmbeddingGemma2 MRL) · PVC 20Gi 영속 · 증분 해시 장부 동일
- 장점: 중앙 벡터 서버 — 여러 클라이언트·서비스가 동시 검색 가능, 규모 확장 대응
