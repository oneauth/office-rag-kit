# Qwen4 35B A3B — 사무실 PC 구동 키트 (VRAM 8GB + RAM 64GB)

대상: 회사 사무실 PC (llama.cpp, VRAM 8GB / DRAM 64GB)
모델: unsloth/Qwen4-35B-A3B-GGUF (Apache 2.0)
비교 대상: Ornith 1.5 9B (SWE-bench Verified 70.6%)

## 순서

1. `./01_setup.sh` — llama.cpp 최신 빌드 확인/업데이트 (Qwen4 지원 필요: PR #33626 병합 빌드)
2. `./02_download.sh` — UD-Q3_K_XL(19.4GB weights, 30.9GB 다운로드) + engram Q8_0 다운로드
3. `./03_run.sh` — 하이브리드 서버 기동 (GPU 8GB 오프로드 + 램/SSD 스트리밍 + MTP)
4. `./04_bench.sh` — Ornith 비교 실측 시나리오 실행

## 핵심 옵션 설명

- `--load-mode mmap --lazy-mode on`: 레이어를 필요 시점에 로딩 — 64GB 램에서 전체 weights 상주 가능
- `-ot per_layer_token_embd=CPU`: 임베딩 테이블(248,320 vocab)을 CPU/램으로 — VRAM 절약 핵심
- `--spec-type draft-mtp --spec-draft-n-max 2`: 내장 MTP 스페큘러티브 디코딩 (별도 draft 모델 불필요)
- engram(20B 사전)은 NVMe SSD 스트리밍 기본 — 램 64GB면 캐시로도 충분
- `-ngl N`: 8GB VRAM에 맞춰 오프로드 레이어 수 조정 (기본 999=전체 시도 → OOM 시 단계적으로 하향)

## 주의

- 출시 수일 차 모델: llama.cpp가 Qwen4 아키텍처를 지원하는 빌드(b12174 이후) 필수. 미지원이면 며칠 내 병합됨
- 추론 강도(thinking budget)를 너무 낮추면 에이전트 속도가 오히려 느려질 수 있음 (공식 경고)
- 다운로드는 반드시 사무실망에서: 총 ~35GB

## Ornith 비교 기준 (04_bench.sh)

동일 과제 3종 × 각 2회:
1. 단일 파일 리팩토링 (실제 사무실 코드 조각, 컨텍스트 ~4k)
2. 멀티파일 버그 수정 (터미널 에이전트 시나리오, 컨텍스트 ~16k)
3. 긴 문서 요약+요점 추출 (컨텍스트 ~32k)
측정: 응답 시간, tok/s, 결과물 품질(수동 채점 5점), 오류율

판정: 속도 ≥ Ornith의 70% & 품질 동급 이상 → 교체. 아니면 유지.

## 사무실(PC, 80/443만 허용 · HF 차단) 절차

1. PowerShell:
   ```powershell
   cd D:\qwen4
   irm https://raw.githubusercontent.com/oneauth/qwen4-office-kit/main/office_download.ps1 -OutFile office_download.ps1
   powershell -ExecutionPolicy Bypass -File office_download.ps1
   ```
   → ModelScope에서 3개 파일 동시 다운로드 (52GB, 재실행 시 이어받기)
2. llama.cpp: GitHub releases에서 `llama-bXXXX-bin-win-cuda-x64.zip` → `D:\qwen4\llamacpp\` 압축해제
3. 실행 (RAM 64GB 이상: `-ot per_layer_token_embd=CPU` 제거 — +48% 속도):
   ```powershell
   cd D:\qwen4\llamacpp
   .\llama-server.exe -m D:\qwen4\UD-Q3_K_XL\Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf --ple D:\qwen4\engram\Qwen4-35B-A3B-engram-Q8_0.gguf -ngl 999 -c 32768 --load-mode mmap --lazy-mode on --spec-type draft-mtp --spec-draft-n-max 2 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --host 127.0.0.1 --port 8081
   ```
   → OOM 시 -ngl 999를 80 → 60으로 내리기
