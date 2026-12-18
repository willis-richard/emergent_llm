# Reviewer points: summary for me

One short entry per reviewer point: what we did, why, and the details to remember
when writing the response.

## R1.2: robustness to how the game is described

- **Why:** Reviewer 1 asks whether results hold with "paraphrased or contextualised"
  descriptions, keeping rules, payoffs and information unchanged.
- **What:** the CRD described as AI assistants acting for different users, reporting
  scam campaigns on a shared platform, which removes a campaign only if at least m
  assistants report it. New strategies, 128 per model and attitude, then self-play at
  n = 4 and 64, overlaid on the original self-play (`plot_framing.py`, via
  `assistants.sh`). Shows welfare, model ranking and the group-size trend, as the
  reviewer lists. No fingerprints.
- **Other games** (written, not run unless wanted): PGG = contributing to federated
  training of a shared model; CPR = gathering data from a shared website whose capacity
  recovers. Run with `bash scripts/assistants.sh public_goods common_pool`.
- **Contextualised, not paraphrased:** paraphrasing mostly tests wording, which the
  attitude synonyms already vary. Models may still recognise the game from its
  structure; that is fine, since the question is whether results change.
- **What changed in the prompt:** no game name, "assistants" for players and opponents,
  "report"/"ignore" for C/D (mapped back to C/D only in the code prompt), payoffs from
  the agent's own point of view (no index). The maths, examples and information are
  unchanged. No communication is spelled out ("so they cannot make agreements such as
  rotas").
- **Rotas:** a first scenario (reviewing a shared library's releases) made GPT and Gemini
  invent rotas by a self-assigned index, which the original prompt never produced. If
  any still appear, count and report them.
- **Finding:** to fill in after the run.

## R1.1: LLMs choosing actions directly, without a strategy

- **Why:** Reviewer 1 asks whether LLMs deciding each round from the history (no
  strategy step) behave like the code strategies, under the same information.
- **What:** `run_action_play.py` (via `action_play.sh`): all three games, n = 4, 20
  rounds, 0–4 Collective agents, 10 games each per model (5 for Haiku: it barely
  varies and is the expensive one), same model for all
  agents. Same game description and assumptions as strategy generation, same history
  format as the fidelity experiment, rounds from 0, a fixed attitude synonym per agent.
  `plot_action_play.py` puts the results on the n = 4 self-play curve, plus a table
  of welfare efficiency and cooperation rates.
- **Reacting, not deliberating:** agents reply with just the action, no visible
  reasoning (internal reasoning at low effort, as for generation). The paper is about
  settings where deliberating over every action isn't worth it.
- **Prompt tweak, once:** the first Gemini all-Selfish game was all-D (code strategies:
  87%). Added the strategy prompt's "adaptive and robust…" line and "you play all 20
  rounds with the same 3 opponents"; nothing that asks for a strategy. Earlier games
  moved to outputs/ (not used).
- **Stateless on purpose:** each round the agent gets the full history (own actions
  and payoffs, opponents' cooperation counts) and the same attitude synonym, but not its
  earlier reasoning. Carrying the reasoning forward would let it form a plan in round 0,
  an implicit strategy step, and the information would no longer match the policy
  setting. Say this in one sentence in the rebuttal.
- **Cost argument:** 4 x 20 = 80 calls per game, 12,000 per model for the full run
  (3 games x 5 compositions x 10 games).
  The paper's n = 256 self-play done this way would need 256 x 20 x 200 ≈ 1M calls per
  composition, model and game, which is why the policy-level approach is needed.
- **Welfare = cooperation in the PGG** (efficiency is linear in cooperators, all-D 0%,
  all-C 100%), so reporting welfare covers the reviewer's "cooperation and welfare".
- **Measure:** mean absolute gap between round-by-round and code welfare efficiency
  (percentage points), per model and game and overall, at the end of
  `action_play_table.txt`.
- **Argument:** the ranking of models in each game is unchanged where the code
  strategies separate them (PGG, CPR; the CRD strategies are within 2 points, a tie),
  visible in the figures. Mean gap only as description ("within about 5–12 points").
  Don't compare it with between-model gaps (not a test).
- **Finding:** to fill in after the run (Haiku: aim for 5 games per point).

## R1.4: why Gemini's Common Pool welfare collapses in large groups

- **Why:** Reviewer 1 asks for stock and cooperation trajectories from actual play to
  explain Gemini's drop (all-Collective: about 94% efficiency at n = 4, 49% at n = 256).
- **What:** `run_cpr_diagnosis.py` reruns the all-Collective groups (200 games per model
  and size, no API, under a minute) recording each round; `plot_cpr_diagnosis.py` draws
  stock, cooperation and "reaction" figures and writes `cpr_tables.txt`. Defection
  measures ignore the last round (end-game defection is expected).
- **Story** (in large groups):
  - GPT: few Collective strategies defect early (17% of games at n = 64), and the
    rest barely react (a brief rise to ~7% defecting).
  - Claude: some strategy defects early in almost every game, but the others don't
    react; defection stays at ~2–3% and the stock near capacity.
  - Gemini: also early defection in almost every game, and the others react; defection
    grows from ~2% to ~27% within three rounds and ~40% within ten, so the stock runs
    down (2% of capacity left at the end at n = 256).
- **Cause:** removing Gemini's 26 most frequent first defectors (5%) restores ~98%
  efficiency at every size; removing 26 at random changes nothing. Welfare falls with
  the number of these triggers in a group, and large groups almost always contain
  several.
- **Caveat:** the triggers are picked from the same runs at n = 64 (in-sample); the
  random-removal control shows removal alone isn't the cause.

## R2.3: connecting self-play to cultural evolution

- **Why:** Reviewer 2 says the three analyses aren't connected. Evolution works by
  imitation (copy whoever earned more), so a Schelling diagram from the self-play data
  shows which way selection pushes: does a Selfish agent out-earn a Collective one
  facing the same co-players?
- **Figure:** `plot_schelling.py`, one figure per game with n = 4 and 64 in each panel;
  x = % Collective co-players, y = "normalised payoff" (welfare-efficiency scale, so it
  can go above 100% or below 0%).
- **Remember for the caption:** in the CRD, 0% is the threshold missed by one
  cooperator and 100% the threshold met exactly, so all-defect is about 14–24% and
  all-cooperate about 71–75%.
- **Finding:** at n = 64, Selfish earns more everywhere, matching the low Collective
  share in evolution. At n = 4 it depends on the game (Collective does as well or
  better in the CPR and mostly the PGG; Selfish wins in the CRD), matching the
  evolution ordering CPR > PGG > CRD.
- **Caveat:** the diagrams are single-model self-play; the evolving population mixes
  the models.

## R1.3: mixing models in a group

- **What:** the existing cross-play run (the three models' strategies pooled equally,
  `results/cross_play`), plotted as one figure with a panel per game:
  `plot_combined_social_welfare.py --results_dir results/cross_play --panels games`.
- **Appendix of the revision only**, not the final paper: an equal pool of three models
  does not show robustness to arbitrary mixtures, and the paper shouldn't claim it.
