#!/usr/bin/env bash
# 04_bench.sh — Ornith 비교 실측 (동일 과제, 시간 + tok/s 측정)
set -e
cd "$(dirname "$0")"
BASE=${BASE:-http://127.0.0.1:8081/v1/chat/completions}
OUT=bench_$(date +%m%d_%H%M).md
: > "$OUT"

run_case () {
  local label="$1" prompt="$2"
  echo "## $label" >> "$OUT"
  for i in 1 2; do
    T0=$(date +%s.%N)
    RESP=$(curl -s -m 600 "$BASE" -H "Content-Type: application/json" -d \
      "{\"model\":\"qwen4\",\"messages\":[{\"role\":\"user\",\"content\":$(python3 -c "import json,sys;print(json.dumps(sys.stdin.read()))" <<< "$prompt")}]}")
    T1=$(date +%s.%N)
    TOK=$(echo "$RESP" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['usage']['completion_tokens'])" 2>/dev/null || echo 0)
    ELAPSED=$(python3 -c "print(f'{$T1-$T0:.1f}')")
    echo "- run$i: ${ELAPSED}s, ${TOK} tokens" >> "$OUT"
    echo "$RESP" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['choices'][0]['message']['content'][:500])" >> "$OUT" 2>/dev/null
  done
  echo >> "$OUT"
}

echo "# Qwen4 35B 실측 — $(date)" >> "$OUT"

run_case "1. 단일 파일 리팩토링 (4k ctx)" \
"다음 Python 함수를 타입 힌트와 에러 처리를 추가해 리팩토링하고, 변경 이유를 3줄로 설명해줘: def calc(items): total=0; for i in items: total+=i['price']*i['qty']; return total"

run_case "2. 멀티파일 버그 추정 (16k ctx)" \
"FastAPI 서비스에서 POST /orders가 간헐적으로 500을 반환한다. 원인 후보 5가지와 각각의 확인 방법을 우선순위로 정리해줘. 답변은 표로."

run_case "3. 긴 문서 요약 (32k ctx)" \
"다음 회의록을 5줄 요약과 액션 아이템 목록으로 정리해줘. (여기에 실제 회의록 32k 분량 붙여넣기)"

echo "완료: $OUT — Ornith 동일 과제 결과와 비교하세요 (속도, tok/s, 품질 5점 채점)"
cat "$OUT"
