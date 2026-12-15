# Reviewer points: summary for me

One short entry per reviewer point: what we did, why, and the details to remember
when writing the response.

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
