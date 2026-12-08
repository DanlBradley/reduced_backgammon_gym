import random

import gymnasium as gym
from gymnasium import spaces
import numpy as np

from reduced_backgammon_gym.envs.backgammon import Backgammon


class BackgammonEnv(gym.Env):
    metadata = {"render_modes": ["human"]}

    def __init__(self, max_episodes=10_000):
        self.max_episodes = max_episodes
        self._rng = random.Random()
        self.gym = Backgammon(rng=self._rng)

        observation_nvec = self.gym.get_observation_space() + [2]
        self.observation_space = spaces.MultiDiscrete(
            np.asarray(observation_nvec, dtype=np.int64)
        )
        self.action_space = spaces.MultiDiscrete(
            np.asarray(self.gym.get_action_space(), dtype=np.int64)
        )

        self.current_agent = self.gym.starting_agent
        self.round_nr = 1

    def get_actions(self):
        return self.get_valid_actions()

    def get_valid_actions(self):
        actions = self.gym.get_valid_actions(self.current_agent)
        return list(dict.fromkeys(move for _, move in actions))

    def get_n_actions(self):
        return len(self.gym.non_used_dice)

    def step(self, action):
        source, destination = (int(value) for value in action)
        move = (source, destination)
        matching_actions = [
            candidate
            for candidate in self.gym.get_valid_actions(self.current_agent)
            if candidate[1] == move
        ]

        executed = False
        reward = -1
        if matching_actions:
            # An oversized bear-off can match several dice; use the smallest legal one.
            action = min(matching_actions, key=lambda candidate: candidate[0])
            self.gym._apply_action(self.current_agent, action)
            executed = True
            reward = 0

        terminated = False
        truncated = False
        winner = None
        if self.gym.off[self.current_agent] == self.gym.n_pieces:
            winner = self.current_agent
            terminated = True
            reward = 1
        elif self.round_nr >= self.max_episodes:
            truncated = True

        info = {
            "winner": winner,
            "executed": executed,
            "current_agent": self.current_agent,
        }
        return self.get_current_observation(), reward, terminated, truncated, info

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        if seed is not None:
            self._rng.seed(seed)
        self.gym = Backgammon(rng=self._rng)
        self.current_agent = self.gym.starting_agent
        self.round_nr = 1
        return self.get_current_observation(), {"current_agent": self.current_agent}

    def change_player_turn(self):
        self.round_nr += 1
        self.current_agent = self.gym.get_opponent_color(self.current_agent)
        self.gym.roll()

    def get_current_observation(self):
        observation = self.gym.get_current_observation() + [self.current_agent]
        return np.asarray(observation, dtype=np.int64)

    def to_string(self, observation):
        """Decode an observation into a readable snapshot without changing state."""
        values = np.asarray(observation)
        if values.shape != self.observation_space.shape:
            raise ValueError("observation must contain exactly 33 values")
        if not self.observation_space.contains(values):
            raise ValueError("observation contains a value outside its allowed range")
        values = values.astype(np.int64)

        cells = []
        white_on_board = 0
        black_on_board = 0
        for value in values[:self.gym.n_spots]:
            if value == 0:
                cells.append(".")
            elif value <= self.gym.n_pieces:
                cells.append(f"W{value}")
                white_on_board += int(value)
            else:
                count = int(value) - self.gym.n_pieces
                cells.append(f"B{count}")
                black_on_board += count

        white_bar = int(values[self.gym.n_spots])
        black_bar = int(values[self.gym.n_spots + 1])
        dice_counts = values[self.gym.n_spots + 2:self.gym.n_spots + 8]
        dice = [
            side
            for side, count in enumerate(dice_counts, start=1)
            for _ in range(int(count))
        ]
        player = "White" if values[32] == self.gym.white else "Black"

        return "\n".join([
            f"Turn: {player} ({values[32]})",
            f"Dice left: {dice}",
            "Points: " + " ".join(f"{point:>4}" for point in range(self.gym.n_spots)),
            "Pieces: " + " ".join(f"{cell:>4}" for cell in cells),
            f"Bar: white={white_bar} black={black_bar}",
            (
                f"Off: white={self.gym.n_pieces - white_on_board - white_bar} "
                f"black={self.gym.n_pieces - black_on_board - black_bar}"
            ),
        ])

    def render(self):
        self.gym.render(self.round_nr)
        print(
            f"TURN: {self.gym.colors[self.current_agent]} | "
            f"DICE LEFT: {self.gym.non_used_dice}"
        )
        print()

    def set_starting_state_and_player(self, state, player):
        """Load a 32-value game state, or a 33-value observation including player."""
        if player not in (self.gym.white, self.gym.black):
            raise ValueError("player must be 0 (white) or 1 (black)")

        state = [int(value) for value in state]
        expected_length = self.gym.n_spots + 2 + self.gym.dice_sides
        if len(state) not in (expected_length, expected_length + 1):
            raise ValueError(f"state must contain {expected_length} or {expected_length + 1} values")

        board = []
        for point, value in enumerate(state[:self.gym.n_spots]):
            if value == 0:
                count, color = 0, None
            elif 1 <= value <= self.gym.n_pieces:
                count, color = value, self.gym.white
            elif self.gym.n_pieces < value <= self.gym.n_pieces * 2:
                count, color = value - self.gym.n_pieces, self.gym.black
            else:
                raise ValueError(f"invalid point encoding {value} at index {point}")
            board.append({"spot": point, "count": count, "color": color})

        bar_values = state[self.gym.n_spots:self.gym.n_spots + 2]
        if any(value < 0 or value > self.gym.n_pieces for value in bar_values):
            raise ValueError("bar counts must be between 0 and 15")

        dice_counts = state[self.gym.n_spots + 2:expected_length]
        if any(value < 0 or value > 4 for value in dice_counts):
            raise ValueError("dice counts must be between 0 and 4")

        bar = {self.gym.white: bar_values[0], self.gym.black: bar_values[1]}
        off = {}
        for color in (self.gym.white, self.gym.black):
            on_board = sum(point["count"] for point in board if point["color"] == color)
            off[color] = self.gym.n_pieces - on_board - bar[color]
            if off[color] < 0:
                raise ValueError("state contains more than 15 pieces for a player")

        self.gym.board = board
        self.gym.bar = bar
        self.gym.off = off
        self.gym.non_used_dice = [
            side
            for side, count in enumerate(dice_counts, start=1)
            for _ in range(count)
        ]
        self.gym.used_dice = []
        self.gym.dice = tuple(self.gym.non_used_dice)
        self.gym.starting_agent = player
        self.current_agent = player
        self.round_nr = 1
