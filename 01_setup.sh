#!/usr/bin/env bash
# 01_setup.sh — llama.cpp 빌드 확인/업데이트 (Qwen4 지원)
set -e
cd "$(dirname "$0")"

if [ ! -d llama.cpp ]; then
  git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
fi
cd llama.cpp
git pull -q

# Qwen4 아키텍처 지원 여부 확인
if grep -q "Qwen4" src/llama-arch.cpp 2>/dev/null || grep -rq "Qwen4" src/ 2>/dev/null; then
  echo "[ok] 이 빌드 소스에 Qwen4 지원 포함"
else
  echo "[warn] Qwen4 미지원 빌드일 수 있음 — git pull 후 재확인하거나 수일 대기"
fi

# 서버 바이너리 재빌드 (CUDA — 8GB 카드 가정, 필요시 CMAKE_ARGS 조정)
if command -v cmake >/dev/null; then
  cmake -B build -DGGML_CUDA=ON 2>/dev/null || cmake -B build
  cmake --build build --config Release -j$(nproc) --target llama-server llama-cli
  echo "[ok] build/bin/llama-server 준비 완료"
else
  echo "[!] cmake 없음 — 미리 빌드된 릴리스 바이너리 사용 권장 (github.com/ggml-org/llama.cpp/releases)"
fi
