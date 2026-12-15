# Reviewer points: summary for me

One short entry per reviewer point: what we did, why, and the details to remember
when writing the response.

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
