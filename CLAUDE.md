# myproject

@.devcontainer/claude/container.md

## The project
I would like you to help me with the review rebuttals to my paper (both in docs).
The paper is "Evaluating Collective Behaviour of Hundreds of LLM Agents". The reviews are in
`docs/reviews.txt`. The agreed plan is in `docs/decisions.md`; read it before doing anything.

## Layout
- `src/emergent_llm/`: the package.
- `scripts`: code I run to generate the results
- `docs/decisions.md`: decisions and their reasons, newest first. First we start by creating an agreed plan, which I have scoped out.

## How I work
- I review every commit in magit, so each commit should contain all the code for
  a single step. You can amend, etc. as you need to in order to achieve this.
- If the task is ambiguous or the plan has to change, ask rather than guess. Record agreed
  decisions in docs/decisions.md.

## Scope of your role
- Write the code, and with each reviewer-point commit a short summary for me in
  `docs/responses.md` (a few bullets: why, what was done, details I'd forget). It is
  not text for the reviewers. I run the experiments and write the rebuttal. Keep everything to the minimum needed, because I
  have other academic priorities.
- There is no GPU server, whatever the devcontainer notes say. I adapted a container I use
  for new repos. Test code here at small scale (few reps, small n), then hand it over.
- Never make paid API calls without asking. Don't write fake-API tests: I test new API code
  myself with one game or sample per model. Give me the commands. Use `--show_prompt`-style
  options so prompts can be checked for free.
- My commits may reach you via a local branch `incoming` that I push into this clone;
  fast-forward `claude` onto it.

## Facts about the repo
- Paper models: Claude Haiku 4.5, Gemini 3.1 Flash Lite, GPT-5.4 Mini. `claude-fable-5`
  strategies and results were added after the paper. They stay on disk but are excluded
  everywhere: `scripts/config.sh` lists them in `MODELS` (alphabetical), and
  `analyse.sh` passes `--models`.
- The Gemini preview model has been retired; the current one is `gemini-3.1-flash-lite`.
  `PROVIDER_MODELS` in `config.sh` is "provider strategy_model [api_model]": the deposited
  files keep the `-preview` name, the API calls use the current ID, and new strategy files
  are named after the model actually called.
- Round numbering: the repo is "correct going forwards". Everything new numbers rounds from
  0, as the prompts have since commit 294ffbe. The deposited descriptions number rounds from
  1 (old prompt), so they need an adapter: `replicate_strategies.py --description_round_base
  1`, which `replicate.sh` passes, reproducing the original fidelity prompts exactly. The
  deposited code strategies need no adapter: they were always written against
  `history.round_number`, counted from 0. Don't edit the deposited strategies.
- `results/` (gitignored) holds my existing results. Self-play is stored as summaries only
  (`--output_style summary`): per composition, the mean Collective and Selfish scores plus
  welfare mean/SD/SEM/p05/p95. No per-game or per-round data, and no SD per type.
  I never use full output (too much disk), so anything needing per-game data is regenerated.
- Even full output keeps only per-match totals (`MatchResult`). Stock and per-round actions
  are never recorded.
- Fingerprints: `diversity.py --weighting history` (the default, "trajectory") is what the
  paper uses. It is dominated by the last rounds (round 7 carries 75% of the weight at
  p=4, r=7). Keep it for R1.2 for consistency.
- The existing Schelling plots (`results.py` `create_schelling_diagram`) use `np.roll` and
  are misaligned at n=256, where only every 4th composition is run. Fine at n=4 and 64.
  New plots should match by composition, not by array position.
- Cultural evolution in the paper was run with several processes. Before the fixes commit,
  numpy's global generator was shared between workers, so runs were partly correlated (the
  spread between runs is understated). Whether to rerun is my decision.
- Keep experiments apart by naming within the existing results layout. The exception is
  R1.2, whose strategies and results live under their own roots (`-s strategies/api
  -r results/api`). Beware of silent resumes: batch tournaments and the diversity cache load
  existing results keyed on game/model only, without checking the config.
- The PGG fidelity runs had no discarded episodes; no tracking code is needed.
- `make test` and `make lint` don't work: pytest, isort, yapf and mypy aren't in the env.
  The smoke test is `python scripts/tests/test_tournament.py`, run from the repo root
  (it writes to `./test/`, which is gitignored).

## Commit layout
1. Plan docs (`decisions.md`, this file).
2. All fixes to the existing code: Fable exclusion, private random generators, current
   Gemini ID, fidelity table paths, description round-base option, delete `test_cpr.py`,
   a mislabelled table.
3. One commit per reviewer point, including its short summary in `docs/responses.md`.
   Amend that point's commit rather than adding more commits, but never rewrite a commit I
   have said is merged; follow-up changes then go in the current point's commit.
Keep changes simple: I review quickly, so only change what the revision needs.

## Next steps, in order (one commit per reviewer point)
1. Done (5e0c07b). R2.3: Schelling figure from the existing self-play summaries.
2. Done (04fa064). R1.4: option to record small per-game, per-round aggregates (stock, cooperator count,
   first defection round and the strategies that defected first), then the analysis:
   mean stock and cooperation trajectories with noise, welfare distribution, and
   first-defector rates. Step 3: `--exclude` a list of strategies from the pool; rerun
   all-Collective groups without the top X first defectors (default X = 5% of Collective
   strategies) and, as a control, without X random Collective strategies.
3. Done (R1.1 commit). R1.1: round-by-round action script (resumable; action_play.sh runs all
   three games, n_C 0–4, 10 reps): run_action_play.py, plot_action_play.py, action_play.sh.
- New prompts reuse the existing text and show only the differences (e.g. ASSUMPTIONS with
  one `.replace`), so the diff between prompt variants is easy to read.
- API clients: one `create_client(provider)` in generation/create_strategies.py.
4. R1.2: `--framing api` option in create_strategies (used for both the description and
   code steps), selecting a shared-API CRD description written in the current conventions
   (rounds from 0). Show me the draft prompt before any generation. Then the comparison
   analysis, reading `strategies/`+`results/` and `strategies/api`+`results/api`.
   To raise with me when we start R1.2 (not before): the paper's Δ (`compute_delta` in
   diversity.py) is a standardised distance between fingerprint centroids, not a
   cooperation-rate difference, so the framing Δ should probably use it too, to be on the
   attitude Δ's scale (this would change the 2026-11-25 decision). If so, the likely route
   is a `--compare_results_dir` option in diversity.py. diversity.py stays in scripts.
5. R1.3: nothing required; an optional cross-play vs self-play welfare figure.
