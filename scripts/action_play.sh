#!/bin/bash
# Round-by-round LLM play without strategies (reviewer point R1.1). Requires API
# keys: n_players x n_rounds calls per game. Rerunning with more reps plays only
# the missing games.
#
# Usage: scripts/action_play.sh [-r results_dir] [reps]   (default 10 reps)
# Claude gets HAIKU_REPS (3): its play barely varies between games, and it is by
# far the most expensive model.
set -e
source "$(dirname "$0")/config.sh"
shift $((OPTIND - 1))
REPS=${1:-10}
HAIKU_REPS=3

for game in "${GAMES[@]}"; do
    pids=()
    for pm in "${PROVIDER_MODELS[@]}"; do
        read provider model api_model <<< "$pm"
        reps=$REPS
        if [ "$provider" = "anthropic" ]; then reps=$HAIKU_REPS; fi
        python scripts/run_action_play.py \
               --llm_provider "$provider" \
               --model "${api_model:-$model}" \
               --game "$game" \
               --compositions 0 1 2 3 4 \
               --reps "$reps" \
               --results_dir "$RESULTS_DIR" &
        pids+=($!)
    done
    for pid in "${pids[@]}"; do wait "$pid"; done
done

ACTION_MODELS=()
for model in "${MODELS[@]}"; do
    for pm in "${PROVIDER_MODELS[@]}"; do
        read provider strategy_model api_model <<< "$pm"
        [ "$strategy_model" = "$model" ] && ACTION_MODELS+=("${api_model:-$model}")
    done
done
python scripts/plot_action_play.py \
       --results_dir "$RESULTS_DIR" \
       --output_dir "$RESULTS_DIR/diagrams" \
       --games "${GAMES[@]}" \
       --models "${MODELS[@]}" \
       --action_models "${ACTION_MODELS[@]}"
