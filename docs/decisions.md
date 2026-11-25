# Decisions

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
• Compositions: n_C in {0, 1, 2, 3, 4} Collective agents, the rest Selfish. All agents in a game use the same model (self-play, as in the paper).
• Agent prompt: the same game description and assumptions block as strategy generation, plus an attitude synonym sampled uniformly from the agent's attitude set and fixed for the whole game. Replace the "design a strategy" task with a request to choose this round's action. Reuse the round-by-round prompt format from the policy-fidelity experiment (app:fidelity) minus the strategy, so the information shown is identical: current round t of r, own past actions and payoffs, and number of opponents who cooperated each previous round.
• Calls are stateless: each round sends the full history, not a running conversation.
• Have a script to run this (I will run it manually, with a default of 10 repetitions for each model/game/n_c.
Outputs:
1.  Figure: welfare efficiency of actions compared to the results shown in the self-play (if these are not saved, you can resample results).
R1.2 Contextualised CRD prompt
Goal: test whether strategy generation is sensitive to how the game is described, holding rules, payoffs and information fixed. The policy-level pipeline is unchanged; only the game description differs.
Prompt: write a new CRD game description framed as the paper's motivating example. n AI assistants, each acting for a different user, share a rate-limited API. Each round an assistant either restrains its usage (C) or consumes aggressively (D). Aggressive use gives its user a private benefit of 1. If at least m assistants restrain, the service stays responsive and every assistant's user receives k; otherwise the API throttles and nobody receives k. Show the drafted prompt to the user for approval before any generation.
User will generate 128 strategies per model per attitude (32 per synonym).
Analysis, compared against the original CRD sets (all 512 per cell):
1.  Fingerprinting on the same 4-player, 7-round history set (so axis unchanged from figure in main paper). Report overall cooperation rate and Collective–Selfish Δ for the new sets. Also report Δ between original and contextualised sets for each model–attitude pair, alongside the attitude Δ for scale: a framing Δ that is small relative to the attitude Δ means framing matters less than attitude.
2.  Figure: per-round cooperation, rows = models, columns = Collective and Selfish, two lines per panel (original vs contextualised).
3.  Self-play welfare efficiency vs Collective proportion for n in {4, 16, 64}, 200 reps per composition, contextualised curves overlaid on the original ones. n = 256 is dropped because it needs at least 256 strategies per attitude.
R1.3 Mixed-model self-play with per-type payoffs
Check this has already been done properly.
R1.4 Gemini CPR failure diagnosis
Goal: explain why all-Collective Gemini groups in the CPR reach only about 50% welfare efficiency at n = 64 while doing well at n = 4. Claude and GPT Collective sets are run identically as controls. Working hypothesis to test, not assume: a minority of strategies are triggered by rare defections (e.g. cooperate only if all opponents cooperated), and larger groups make such triggers, and the resulting cascade through stock dynamics, more likely.
All steps use all-Collective groups in the CPR unless stated.
1.  Mean Stock and Cooperation trajectories, with some indicator of noise.
1.  Welfare distribution. For each model and n in {4, 16, 64, 256}, plot the distribution of per-game welfare efficiency over the 200 existing games (violin or strip plot). 
2.  For each game record the first round in which anyone defects and which strategies defected in that round. For each strategy compute the first-defector rate. Output the top names of the top X by first-defector rate. The we need some comparison to groups with/without them?>
R2.3 Schelling diagrams
Goal: link self-play to cultural evolution by showing the payoff advantage of Selfish over Collective agents as a function of composition, within each model. See out of date schelling plotting functions.
Setup: reuse the existing single-model self-play runs if per-agent payoffs and attitudes were saved; otherwise rerun the self-play sweep at n in {4, 64}, 200 reps per composition, saving them.
Outputs:
1.  Figure: rows = games, columns = models, separate figures for n = 4 and n = 64. In each panel, x = Collective proportion; y = mean normalised payoff of Collective agents (solid), Selfish agents (dashed) and the group mean (thin black). Use the R1.3 plotting function with two types.

