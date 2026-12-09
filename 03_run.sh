#!/usr/bin/env bash
# 03_run.sh — 하이브리드 서버 기동 (GPU 8GB 오프로드 + 램/SSD + MTP)
set -e
cd "$(dirname "$0")"
BIN=llama.cpp/build/bin/llama-server
MODEL=$(ls unsloth/Qwen4-35B-A3B-GGUF/UD-Q3_K_XL/*-00001-of-*.gguf | head -1)
ENGram=$(ls unsloth/Qwen4-35B-A3B-GGUF/engram/*Q8_0*.gguf | head -1)

# NGL: 8GB VRAM에서 OOM이면 10씩 내려가며 재시도
NGL=${NGL:-999}
CTX=${CTX:-32768}

"$BIN" \
  -m "$MODEL" \
  --ple "$ENGram" \
  -ngl "$NGL" \
  -c "$CTX" \
  --load-mode mmap --lazy-mode on \
  -ot per_layer_token_embd=CPU \
  --spec-type draft-mtp --spec-draft-n-max 2 \
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 \
  --host 127.0.0.1 --port 8081 \
  2>&1 | tee "run_$(date +%H%M).log"

echo "서버: http://127.0.0.1:8081/v1  (OpenAI 호환)"
