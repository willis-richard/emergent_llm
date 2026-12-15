# Decisions

## 2026-12-15: R1.4 implementation

- R1.4 is a standalone script (run_cpr_diagnosis.py) rather than an option on the tournament code: it reruns the all-Collective CPR composition with the same random draw of strategies as the self-play sampler and saves a small per-game record (stock and cooperators per round, welfare efficiency, first defection round and first defectors) under results/cpr_diagnosis/<variant>/. CommonPoolGame keeps a stock_history, the stock after each round (after regrowth), which the script reads directly: the start is known (capacity) and the last value is what is left at the end. Growth stays where it is in the game.
- Step 3: the excluded strategies are the 5% (26 of 512) with the highest first-defector rate in the `all` runs at n = 64; the control excludes 26 at random. plot_cpr_diagnosis.py also tabulates welfare by how many of these strategies a group contains (a dose-response), which answers whether one in a group is enough.
- The defection measures (first defection, first defectors, the reaction figure and the summary table) ignore the last round, because end-game defection is expected. Stock, cooperation trajectories and welfare include it.
- No welfare-distribution (violin) figure: the tables tell the story more directly. Instead a "reaction" figure aligns games on their first early defection and shows how the share of the group defecting changes afterwards.

## 2026-12-15: R2.3 Schelling axis

- R2.3 keeps the classic Schelling comparison used by the old create_schelling_diagram: x is the proportion of an agent's co-players who are Collective, comparing a Collective and a Selfish agent facing the same co-players, rather than agents in the same group. The group-mean line is dropped, because it has no single x on this axis.
- The R2.3 y-axis is payoff on the welfare-efficiency scale of the paper's self-play figure, (payoff − min_player_welfare) / (max_player_welfare − min_player_welfare), so the games are comparable and all panels share one axis. It is labelled "Normalised payoff (%)", not "efficiency", because it is an individual's payoff and can exceed 100% (exploiters) or fall below 0% (the exploited). Captions must define the ends per game: in the PGG 0% is all-defect and 100% all-cooperate; in the CRD 0% is the threshold missed by one cooperator and 100% the threshold met exactly (all-defect is 14% at n=4 and 24% at n=64; all-cooperate is 71% and 75%).
- Each reviewer-point commit includes a short summary for the user in docs/responses.md (why, what was done, details they would otherwise forget). It is a note for the user, not text for the reviewers.
- Figures use the Royal Society settings by default (`--style royal`): every figure is complete (titles, legend, axis labels) at setup()'s whole-figure size of 5.31 x 1.5 in, as the paper needs separate (a), (b), (c) panels. `--style beamer` keeps the presentation layout, where setup()'s height is the axes height and figures stack with the header on the first game only. Both use row_of_panels()/fit_axes_height() in common/plotting.py.
- The self-play figure has no markers: n = 4 and 16 show error bars, and n = 64 and 256 a shaded 95% band, instead of overlapping markers and error bars.
- The Schelling figure is one figure per game, with n = 4 and n = 64 in the same panels (colour = group size, as in the self-play figure; solid = Collective, dashed = Selfish), and one y-range for all games and sizes. The y-axis is not floored at 0%, because exploited Collective agents fall below it.

## 2026-12-15: remaining decisions

- Round numbering: the repo is correct going forwards. Everything new numbers rounds from 0. The deposited descriptions (rounds from 1) are used through an adapter, `replicate_strategies.py --description_round_base 1`, which replicate.sh passes. The deposited code strategies need no adapter.
- R1.2: generate with the current conventions rather than the old wording. This accepts a small extra difference (round index, `m ≤ n`) on top of the framing and the unavoidable model-version and API changes; the rebuttal notes it. New strategies go in strategies/api and results in results/api, through the existing -s/-r options. Code: a `--framing api` option, used for both the description and code steps.
- R1.4 step 3: rerun all-Collective CPR groups with the top X first-defector strategies removed, and as a control with X random Collective strategies removed. X is a parameter, default 5% of the Collective strategies. No forcing of strategies into groups.

## 2026-11-25: after the code review

- Claude Fable 5 was added after the paper. It is excluded from all pipelines through the model list in config.sh; its strategy files stay.
- Supersedes "outputs under results/revision/<item>/" below: new experiments are kept apart by naming within the existing results layout, not by new results directories.
- R1.2 fingerprints use the default history (trajectory) weighting, for consistency with the paper.
- Fidelity discards: the existing logs show none, so no tracking code is added.
- The round-numbering mismatch between the deposited descriptions (rounds from 1) and the current prompts (rounds from 0) is known and intended.
- Code-review fixes kept to the essentials, in one commit: Fable exclusion, private random generators, current Gemini ID, fidelity table paths, delete test_cpr.py, one mislabelled table. Truncation checks, retry backoff and shell-option fixes were dropped as unnecessary.
- Commit layout: plan docs, then one commit of fixes to the existing code, then one commit per reviewer point (amended as that point evolves).

## 2026-11-25: plan agreed

- Scope: Claude writes only the code. The user runs the experiments and writes the rebuttal. Keep everything to the minimum needed. One commit per step, starting with a review of the repo for improvements.
- Outputs go under results/revision/<item>/ (results/ is gitignored), with paths passed as arguments.
- Ignore the claude-fable-5 results. Only the three paper models are used.
- There is no GPU server. Code is tested here at small scale; the user runs the full experiments.
- R1.1: do the experiment rather than push back, because the reviewer asked for a small-scale comparison. Default to n_C in {0, 4} at n = 4. The script resumes: rerunning with more reps loads the completed games and runs only the missing ones. The rebuttal can use the call count for round-by-round play at n = 256 to argue for the policy-level approach.
- R1.2: the framing Δ is the difference in cooperation rate (read straight from the fingerprints), on the same scale as the attitude Δ.
- R1.3: already covered by the existing cross-play mode (run_tournament.py with several strategy files). It controls group size and attitude proportion, and the models are equally represented in expectation. No new sampler. Optionally, a figure comparing cross-play welfare with the self-play curves.
- R1.4: matches save only totals, even with full output, and the user does not keep full output anyway. Add an option that records small per-game, per-round aggregates (stock, cooperator count, first defection round and the strategies that defected first). The runs are regenerated whenever needed. Step 3 (comparing groups with and without the strategies that defect first) is still undecided.
- R2.3: built from the existing self-play summaries (per-type mean scores per composition), so no reruns. There are no per-type error bars, because the summaries do not save per-type SDs.

## Original draft plan

Draft plan: can discuss refining this fist. In general, I am trying to get by with the minimum here, because I have other academic priorities.

Note that gemini preview has been removed. I am just continuing using the currently available version.

Context and conventions
Five experiments are needed to answer reviewers of the paper "Evaluating Collective Behaviour of Hundreds of LLM Agents". The codebase is the emergent_llm repository; reuse its existing game implementations, strategy loaders, self-play sampler, fingerprinting and plotting code wherever possible rather than writing parallel versions.
Shared conventions, unless a section says otherwise:
• Games: PGG, CRD, CPR with the paper's parameters (r = 20; PGG k = 2; CRD m = ceil(n/2), k = 2; CPR k = 4n).
• Models: Claude Haiku 4.5, Gemini 3.1 Flash Lite, GPT-5.4 Mini, low reasoning effort, same API settings as the original generation. N.B. strategies were generated with gemini preview, just have to accept that the version has changed since then.
• Plots: match the style of existing paper figures (per_round_cooperation.png, public_goods.png etc.). Save PNG and PDF.
• Do not modify existing results or strategy files. Write new outputs to a separate directory per experiment, e.g. results/revision/r1_1/.
The agent should ask before spending more than the API budgets stated in each section.
R1.1 Action-level play vs code strategies
Goal: test whether LLMs choosing actions round by round, with no prior strategy step, produce similar cooperation and welfare to the code strategies, under equivalent information.
Setup:
• Game: PGG only, n = 4, r = 20.
• Compositions: n_C in {0, 4} by default (any subset of {0, ..., 4} can be passed) Collective agents, the rest Selfish. All agents in a game use the same model (self-play, as in the paper).
• Agent prompt: the same game description and assumptions block as strategy generation, plus an attitude synonym sampled uniformly from the agent's attitude set and fixed for the whole game. Replace the "design a strategy" task with a request to choose this round's action. Reuse the round-by-round prompt format from the policy-fidelity experiment (app:fidelity) minus the strategy, so the information shown is identical: current round t of r, own past actions and payoffs, and number of opponents who cooperated each previous round.
• Calls are stateless: each round sends the full history, not a running conversation.
• Have a script to run this (I will run it manually, with a default of 10 repetitions for each model/game/n_c. Runs resume: completed games are loaded and only the missing reps are run.
Outputs:
1.  Figure: welfare efficiency of actions compared to the results shown in the self-play (the saved self-play summaries are sufficient).
R1.2 Contextualised CRD prompt
Goal: test whether strategy generation is sensitive to how the game is described, holding rules, payoffs and information fixed. The policy-level pipeline is unchanged; only the game description differs.
Prompt: write a new CRD game description framed as the paper's motivating example. n AI assistants, each acting for a different user, share a rate-limited API. Each round an assistant either restrains its usage (C) or consumes aggressively (D). Aggressive use gives its user a private benefit of 1. If at least m assistants restrain, the service stays responsive and every assistant's user receives k; otherwise the API throttles and nobody receives k. Show the drafted prompt to the user for approval before any generation.
User will generate 128 strategies per model per attitude (32 per synonym).
Analysis, compared against the original CRD sets (all 512 per cell):
1.  Fingerprinting on the same 4-player, 7-round history set (so axis unchanged from figure in main paper). Report overall cooperation rate and Collective–Selfish Δ for the new sets. Also report Δ between original and contextualised sets for each model–attitude pair, alongside the attitude Δ for scale: a framing Δ that is small relative to the attitude Δ means framing matters less than attitude.
2.  Figure: per-round cooperation, rows = models, columns = Collective and Selfish, two lines per panel (original vs contextualised).
3.  Self-play welfare efficiency vs Collective proportion for n in {4, 16, 64}, 200 reps per composition, contextualised curves overlaid on the original ones. n = 256 is dropped because it needs at least 256 strategies per attitude.
R1.3 Mixed-model self-play with per-type payoffs
Check this has already been done properly. Agreed: the existing cross-play mode covers it (see 2026-11-25).
R1.4 Gemini CPR failure diagnosis
Goal: explain why all-Collective Gemini groups in the CPR reach only about 50% welfare efficiency at n = 64 while doing well at n = 4. Claude and GPT Collective sets are run identically as controls. Working hypothesis to test, not assume: a minority of strategies are triggered by rare defections (e.g. cooperate only if all opponents cooperated), and larger groups make such triggers, and the resulting cascade through stock dynamics, more likely.
All steps use all-Collective groups in the CPR unless stated.
1.  Mean Stock and Cooperation trajectories, with some indicator of noise.
1.  Welfare distribution. For each model and n in {4, 16, 64, 256}, plot the distribution of per-game welfare efficiency over the 200 existing games (violin or strip plot). 
2.  For each game record the first round in which anyone defects and which strategies defected in that round. For each strategy compute the first-defector rate. Output the top names of the top X by first-defector rate. The we need some comparison to groups with/without them?>
R2.3 Schelling diagrams
Goal: link self-play to cultural evolution by showing the payoff advantage of Selfish over Collective agents as a function of composition, within each model. See out of date schelling plotting functions.
Setup: reuse the existing single-model self-play summaries (mean Collective and Selfish score for each composition are saved).
Outputs:
1.  Figure: rows = games, columns = models, separate figures for n = 4 and n = 64. In each panel, x = Collective proportion; y = mean normalised payoff of Collective agents (solid), Selfish agents (dashed) and the group mean (thin black).
