import random

import gymnasium as gym


def play_headless_episode(seed=None):
    """Play one random episode without rendering, returning its winner."""
    env = gym.make("reduced_backgammon_gym:reducedBackgammonGym-v0")
    game = env.unwrapped
    observation, _ = env.reset(seed=seed)
    rng = random.Random(seed)
    winner = None

    for _ in range(game.max_episodes):
        for _ in range(game.get_n_actions()):
            actions = game.get_valid_actions()
            if not actions:
                break
            observation, reward, terminated, truncated, info = env.step(rng.choice(actions))
            if terminated or truncated:
                winner = info["winner"]
                break

        if terminated or truncated:
            break
        game.change_player_turn()

    env.close()
    return winner, observation


if __name__ == "__main__":
    winner, _ = play_headless_episode(seed=42)
    print(f"Winner: {winner}")
