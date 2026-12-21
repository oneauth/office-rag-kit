# qwen4-office-kit → 사내 RAG 키트

Qwen4 사무실 로컬 구동은 폐기. 본 키트는 **사내 RAG 전용**:

- 임베딩: 사내 제공 EmbeddingGemma2 (`http://common.llm.skhynix.com/v1/embeddings`, config.json 기본값)
- 답변 생성: 사내 LLM 게이트웨이 (같은 호스트 `/v1/chat/completions`, chat_model은 config에서 지정 가능·빈값=게이트웨이 기본)
- 저장: SQLite (외부 패키지 불필요, numpy만) · 해시 증분 인덱싱 · 삭제 파일 자동 반영

## 설치·사용 (사무실 4줄)

```powershell
cd D:\qwen4; mkdir rag 2>$null; cd rag
irm https://raw.githubusercontent.com/oneauth/qwen4-office-kit/main/rag_setup.ps1 -OutFile rag_setup.ps1; .\rag_setup.ps1
# → config.json 메모장: sources(소스 폴더들) 채우고 저장
python rag_index.py config.json
python rag_ask.py "kafka 배포 방법" 5
```

- 검색만: `python rag_search.py "질의" 5`
- config.json: `chat_model`에 게이트웨이 모델명 지정 가능 (빈값 = 기본 모델)
