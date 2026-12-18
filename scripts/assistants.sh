#!/bin/bash
# The game described as AI assistants acting for different users (reviewer point
# R1.2): generate strategies (requires API keys; resumes), run their self-play
# at n = 4 and 64, and plot it against the original self-play.
# Generation uses the same settings as generate.sh, except the framing, the number
# of strategies (32 per attitude synonym = 128 per Collective/Selfish set, enough
# for self-play up to n = 64) and the games.
#
# Usage: scripts/assistants.sh [-s strategies_dir] [-r results_dir] [game ...]
#        (defaults strategies/assistants, results/assistants, collective_risk;
#        the original self-play is read from results/)
# Check the prompts first, for free:
#   python src/emergent_llm/generation/create_strategies.py --llm_provider openai --model_name x --game_name collective_risk --framing assistants --show_prompt descriptions --n 1
set -e
source "$(dirname "$0")/config.sh"
shift $((OPTIND - 1))
if [ "$STRATEGIES_DIR" = "strategies" ]; then STRATEGIES_DIR="strategies/assistants"; fi
if [ "$RESULTS_DIR" = "results" ]; then RESULTS_DIR="results/assistants"; fi
games=("${@:-collective_risk}")

for game in "${games[@]}"; do
    for pm in "${PROVIDER_MODELS[@]}"; do
        read provider model api_model <<< "$pm"
        model=${api_model:-$model}
        (
            python src/emergent_llm/generation/create_strategies.py \
                   --llm_provider "$provider" \
                   --model_name "$model" \
                   --game "$game" \
                   --strategies_dir "$STRATEGIES_DIR" \
                   --framing assistants \
                   --full_attitudes \
                   descriptions \
                   --n 32

            python src/emergent_llm/generation/create_strategies.py \
                   --llm_provider "$provider" \
                   --model_name "$model" \
                   --game "$game" \
                   --strategies_dir "$STRATEGIES_DIR" \
                   --framing assistants \
                   implementations \
                   --max_retries 5
        ) &
    done
    wait
done

# Self-play of the new strategies (no API), then the comparison figure
FRAMED_MODELS=()
for model in "${MODELS[@]}"; do
    for pm in "${PROVIDER_MODELS[@]}"; do
        read provider strategy_model api_model <<< "$pm"
        [ "$strategy_model" = "$model" ] && FRAMED_MODELS+=("${api_model:-$model}")
    done
done
for game in "${games[@]}"; do
    for model in "${FRAMED_MODELS[@]}"; do
        python scripts/run_tournament.py \
               --strategies "$STRATEGIES_DIR/$game/${model}.py" \
               --game "$game" \
               --matches 200 \
               --group-sizes 4 64 \
               --n_processes 1 \
               --results_dir "$RESULTS_DIR" \
               --output_style summary &
    done
    wait
    python scripts/plot_framing.py \
           --results_dir results \
           --framed_results_dir "$RESULTS_DIR" \
           --output_dir "$RESULTS_DIR/diagrams" \
           --game "$game" \
           --models "${MODELS[@]}" \
           --framed_models "${FRAMED_MODELS[@]}"
done
