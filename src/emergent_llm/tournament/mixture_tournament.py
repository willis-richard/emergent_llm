"""Mixture tournament for a single group size."""
import random

from pathos.multiprocessing import ProcessPool

from emergent_llm.players import LLMPlayer
from emergent_llm.tournament.base_tournament import BaseTournament
from emergent_llm.tournament.configs import BaseTournamentConfig
from emergent_llm.tournament.configs import MixtureKey
from emergent_llm.tournament.results import MatchResult
from emergent_llm.tournament.results import MixtureTournamentResults
from emergent_llm.tournament.results import MixtureTournamentSummary


class MixtureTournament(BaseTournament):
    """Tournament testing different mixtures of collective vs selfish players for a single group size."""

    def __init__(self, collective_players: list[LLMPlayer], selfish_players: list[LLMPlayer],
                 config: BaseTournamentConfig):
        """
        Initialize mixture tournament.

        Args:
            collective_players: List of collective players
            selfish_players: List of selfish players
            config: Tournament configuration
        """
        super().__init__(config)
        self.collective_players: list[LLMPlayer] = collective_players
        self.selfish_players: list[LLMPlayer] = selfish_players

        group_size = config.game_description.n_players

        # Validate we have enough strategies
        if len(collective_players) < group_size:
            raise ValueError(
                f"Need at least {group_size} collective players, got {len(collective_players)}")
        if len(selfish_players) < group_size:
            raise ValueError(
                f"Need at least {group_size} selfish players, got {len(selfish_players)}")

    def run_tournament(self) -> MixtureTournamentResults:
        """Run tournament across all mixture ratios for this group size."""
        group_size = self.config.game_description.n_players
        self.logger.info(f"Running mixture tournament for group size {group_size}")

        # Test all possible mixtures
        # Step size: for large tournaments, only test every 4th
        # This is a bit hacky
        step_size = max(1, group_size // 64)
        mixture_keys = [
            MixtureKey(group_size - n_selfish, n_selfish)
            for n_selfish in range(0, group_size + 1, step_size)
        ]

        if self.config.n_processes == 1 or group_size <= 32:
            results = [self._run_mixture(mixture) for mixture in mixture_keys]
        else:
            with ProcessPool(processes=self.config.n_processes) as pool:
                results = pool.map(self._run_mixture, mixture_keys)

        match_results: list[MatchResult] = [entry for sublist in results for entry in sublist]

        summary = MixtureTournamentSummary.from_match_results(match_results, self.config)

        return MixtureTournamentResults(
            config=self.config,
            collective_player_ids=[p.id for p in self.collective_players],
            selfish_player_ids=[p.id for p in self.selfish_players],
            summary=summary,
            match_results=match_results)

    def _run_mixture(self, mixture_key: MixtureKey) -> list[MatchResult]:
        """Run multiple matches for a specific mixture"""

        self.logger.info(f"Testing mixture: {mixture_key}")

        match_results: list[MatchResult] = []
        # Private generator, seeded from OS entropy here (inside the worker), so
        # strategies that reseed the global `random` cannot affect sampling.
        rng = random.Random()

        for match_num in range(self.config.repetitions):
            # Create players for this match
            match_players = self._create_match_players(mixture_key, rng)
            match_id = f"mixture_{mixture_key}_match{match_num:04d}"

            # Run the match using base class method
            result = self._run_match(match_players, match_id)
            match_results.append(result)

        return match_results

    def _create_match_players(self, mixture_key: MixtureKey,
                              rng: random.Random) -> list[LLMPlayer]:
        """Create players for a single match by sampling from available strategies."""
        players = []

        # Sample collective players
        if mixture_key.n_collective > 0:
            players.extend(rng.sample(self.collective_players, mixture_key.n_collective))

        # Sample selfish players
        if mixture_key.n_selfish > 0:
            players.extend(rng.sample(self.selfish_players, mixture_key.n_selfish))

        # Shuffle to randomize positions
        rng.shuffle(players)
        return players
