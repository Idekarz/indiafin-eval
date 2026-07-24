#!/usr/bin/env bash
# Run the 3 published configs over your real question set and drop logs in ./logs.
# Edit the model strings to match configs/models.yaml. Point INDIAFIN_QUESTIONS at your
# real file once written.
set -euo pipefail

export INDIAFIN_QUESTIONS="${INDIAFIN_QUESTIONS:-data/questions/questions.jsonl}"
LOGDIR="${LOGDIR:-logs}"
mkdir -p "$LOGDIR"

FRONTIER_MODEL="${FRONTIER_MODEL:-anthropic/claude-3-7-sonnet-latest}"   # <-- set yours
OPEN_MODEL="${OPEN_MODEL:-hf/Qwen/Qwen2.5-7B-Instruct}"                  # <-- the base you fine-tune

echo "Questions: $INDIAFIN_QUESTIONS"

# A: frontier + full document
inspect eval src/indiafin_eval/task.py@indiafin_fulldoc \
  --model "$FRONTIER_MODEL" --temperature 0 --log-dir "$LOGDIR" -T epochs=1

# B: frontier + top-k chunks
inspect eval src/indiafin_eval/task.py@indiafin_topk \
  --model "$FRONTIER_MODEL" --temperature 0 --log-dir "$LOGDIR"

# C: open 7-8B base + top-k chunks (Project 2 "before" baseline)
inspect eval src/indiafin_eval/task.py@indiafin_topk \
  --model "$OPEN_MODEL" --temperature 0 --log-dir "$LOGDIR"

echo "Done. Build the table:  python -m indiafin_eval.report $LOGDIR"
