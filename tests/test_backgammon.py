import random
import unittest

import numpy as np

from reduced_backgammon_gym.envs.backgammon import Backgammon
from reduced_backgammon_gym.envs.backgammon_env import BackgammonEnv


WHITE = 0
BLACK = 1


def make_env(points=None, bars=(0, 0), dice=(1, 2), player=WHITE):
    env = BackgammonEnv()
    state = [0] * 33
    for point, (color, count) in (points or {}).items():
        state[point] = count if color == WHITE else 15 + count
    state[24], state[25] = bars
    for die in dice:
        state[25 + die] += 1
    state[32] = player
    env.set_starting_state_and_player(state, player)
    return env


def assert_piece_conservation(test_case, game):
    for color in (WHITE, BLACK):
        total = game.bar[color] + game.off[color]
        total += sum(point["count"] for point in game.board if point["color"] == color)
        test_case.assertEqual(total, 15)


class BackgammonRuleTests(unittest.TestCase):
    def test_standard_starting_position_and_opening_roll(self):
        game = Backgammon(rng=random.Random(7))
        expected = {
            0: (WHITE, 2), 11: (WHITE, 5), 16: (WHITE, 3), 18: (WHITE, 5),
            23: (BLACK, 2), 12: (BLACK, 5), 7: (BLACK, 3), 5: (BLACK, 5),
        }
        self.assertEqual(len(game.board), 24)
        for point, (color, count) in expected.items():
            self.assertEqual(game.board[point]["color"], color)
            self.assertEqual(game.board[point]["count"], count)
        self.assertEqual(len(game.non_used_dice), 2)
        self.assertNotEqual(game.non_used_dice[0], game.non_used_dice[1])
        self.assertIn(game.starting_agent, (WHITE, BLACK))
        assert_piece_conservation(self, game)

    def test_normal_move_uses_one_die(self):
        env = make_env(points={0: (WHITE, 2)}, dice=(1, 2))
        observation, reward, terminated, truncated, info = env.step((0, 1))
        self.assertTrue(info["executed"])
        self.assertEqual(reward, 0)
        self.assertEqual(env.gym.board[0]["count"], 1)
        self.assertEqual(env.gym.board[1]["count"], 1)
        self.assertEqual(env.gym.non_used_dice, [2])
        self.assertFalse(terminated)
        self.assertFalse(truncated)

    def test_single_opposing_checker_is_hit(self):
        env = make_env(points={0: (WHITE, 2), 1: (BLACK, 1)}, dice=(1, 2))
        _, _, _, _, info = env.step((0, 1))
        self.assertTrue(info["executed"])
        self.assertEqual(env.gym.bar[BLACK], 1)
        self.assertEqual(env.gym.board[1]["color"], WHITE)
        self.assertEqual(env.gym.board[1]["count"], 1)
        assert_piece_conservation(self, env.gym)

    def test_two_opposing_checkers_block_a_point(self):
        env = make_env(points={0: (WHITE, 2), 1: (BLACK, 2)}, dice=(1,))
        self.assertNotIn((0, 1), env.get_valid_actions())

    def test_bar_entry_is_mandatory(self):
        env = make_env(points={0: (WHITE, 1)}, bars=(1, 0), dice=(1, 2))
        actions = env.get_valid_actions()
        self.assertTrue(actions)
        self.assertTrue(all(source == 24 for source, _ in actions))

    def test_fully_blocked_bar_entry_has_no_actions(self):
        env = make_env(
            points={0: (BLACK, 2), 1: (BLACK, 2)},
            bars=(1, 0),
            dice=(1, 2),
        )
        self.assertEqual(env.get_valid_actions(), [])

    def test_higher_die_is_required_when_only_one_die_can_be_played(self):
        env = make_env(
            points={2: (BLACK, 2)},
            bars=(1, 0),
            dice=(1, 2),
        )
        self.assertEqual(env.get_valid_actions(), [(24, 1)])

    def test_dice_order_lookahead_preserves_two_move_turn(self):
        env = make_env(
            points={5: (WHITE, 1), 2: (BLACK, 2), 7: (BLACK, 2)},
            bars=(1, 0),
            dice=(1, 2),
        )
        self.assertEqual(env.get_valid_actions(), [(24, 1)])
        env.step((24, 1))
        self.assertIn((5, 6), env.get_valid_actions())

    def test_doubles_provide_four_moves(self):
        env = make_env(points={0: (WHITE, 4)}, dice=(1, 1, 1, 1))
        self.assertEqual(env.get_n_actions(), 4)
        for remaining in (3, 2, 1, 0):
            _, _, _, _, info = env.step((0, 1))
            self.assertTrue(info["executed"])
            self.assertEqual(env.get_n_actions(), remaining)
        self.assertEqual(env.gym.board[0]["count"], 0)
        self.assertEqual(env.gym.board[1]["count"], 4)

    def test_exact_and_oversized_bearing_off(self):
        exact = make_env(points={23: (WHITE, 1)}, dice=(1,))
        self.assertIn((23, 24), exact.get_valid_actions())
        exact.step((23, 24))
        self.assertEqual(exact.gym.off[WHITE], 15)

        oversized = make_env(points={20: (WHITE, 1)}, dice=(6,))
        self.assertIn((20, 24), oversized.get_valid_actions())

        black_oversized = make_env(points={3: (BLACK, 1)}, dice=(5,), player=BLACK)
        self.assertIn((3, 24), black_oversized.get_valid_actions())

    def test_oversized_bearing_off_requires_furthest_checker(self):
        env = make_env(points={18: (WHITE, 1), 20: (WHITE, 1)}, dice=(6,))
        self.assertIn((18, 24), env.get_valid_actions())
        self.assertNotIn((20, 24), env.get_valid_actions())

    def test_invalid_action_does_not_change_state(self):
        env = make_env(points={0: (WHITE, 2)}, dice=(1, 2))
        before = env.get_current_observation()
        after, reward, _, _, info = env.step((10, 11))
        self.assertFalse(info["executed"])
        self.assertEqual(reward, -1)
        np.testing.assert_array_equal(after, before)

    def test_seeded_reset_and_observation_contract(self):
        env = BackgammonEnv()
        first, first_info = env.reset(seed=42)
        second, second_info = env.reset(seed=42)
        self.assertEqual(first.shape, (33,))
        self.assertTrue(env.observation_space.contains(first))
        self.assertEqual(first_info, second_info)
        np.testing.assert_array_equal(first, second)
        self.assertEqual(env.round_nr, 1)

    def test_to_string_decodes_observation_without_mutating_it(self):
        env = BackgammonEnv()
        observation, _ = env.reset(seed=42)
        original = observation.copy()

        text = env.to_string(observation)

        self.assertIn("Turn: White (0)", text)
        self.assertIn("Dice left: [1, 6]", text)
        self.assertIn("W2", text)
        self.assertIn("B5", text)
        self.assertIn("Bar: white=0 black=0", text)
        self.assertIn("Off: white=0 black=0", text)
        np.testing.assert_array_equal(observation, original)

        with self.assertRaises(ValueError):
            env.to_string(observation[:-1])


class BackgammonGameTests(unittest.TestCase):
    def test_random_games_finish_with_conserved_pieces(self):
        for seed in range(10):
            with self.subTest(seed=seed):
                env = BackgammonEnv(max_episodes=2000)
                observation, _ = env.reset(seed=seed)
                rng = random.Random(seed + 1000)
                for _ in range(env.max_episodes):
                    for _ in range(env.get_n_actions()):
                        actions = env.get_valid_actions()
                        if not actions:
                            break
                        observation, _, terminated, truncated, info = env.step(rng.choice(actions))
                        self.assertTrue(info["executed"])
                        self.assertTrue(env.observation_space.contains(observation))
                        assert_piece_conservation(self, env.gym)
                        if terminated or truncated:
                            break
                    if terminated or truncated:
                        break
                    env.change_player_turn()

                self.assertTrue(terminated, f"seed {seed} reached the round limit")
                self.assertEqual(info["winner"], env.current_agent)
                self.assertEqual(env.gym.off[env.current_agent], 15)


if __name__ == "__main__":
    unittest.main()
