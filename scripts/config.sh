#!/bin/bash
# Shared settings, sourced by generate.sh, analyse.sh and replicate.sh

RESULTS_DIR="results"
STRATEGIES_DIR="strategies"
N_PROCESSES=1
BETA=1
GAMES_PER_AGENT=4

GAMES=("public_goods" "collective_risk" "common_pool")
# "provider strategy_model [api_model]": strategy_model names the deposited
# strategy files; api_model is the model called now, if it differs (the Gemini
# preview model used for generation has been retired).
PROVIDER_MODELS=(
    "openai gpt-5.4-mini"
    "google gemini-3.1-flash-lite-preview gemini-3.1-flash-lite"
    "anthropic claude-haiku-4-5"
)
EVOLUTION_PLAYERS=(4 64)

# Strategy files used in the paper (alphabetical = figure order). Other files in
# $STRATEGIES_DIR, e.g. claude-fable-5 (added after the paper), are ignored.
MODELS=("claude-haiku-4-5" "gemini-3.1-flash-lite-preview" "gpt-5.4-mini")

while getopts "r:s:n:b:g:" opt; do
    case "$opt" in
        r) RESULTS_DIR="$OPTARG" ;;
        s) STRATEGIES_DIR="$OPTARG" ;;
        n) N_PROCESSES="$OPTARG" ;;
        *) exit 1 ;;
    esac
done
