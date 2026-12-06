import random

import gymnasium as gym


class RandomAgent:
    def __init__(self, color):
        self.color = color

    def choose_action(self, actions):
        return random.choice(actions)


if __name__ == "__main__":
    env = gym.make("reduced_backgammon_gym:reducedBackgammonGym-v0")
    observation, info = env.reset(seed=42)

    game = env.unwrapped
    agents = {
        game.gym.white: RandomAgent(game.gym.white),
        game.gym.black: RandomAgent(game.gym.black),
    }

    terminated = False
    truncated = False

    for _ in range(game.max_episodes):
        agent = agents[game.current_agent]
        game.render()

        for _ in range(game.get_n_actions()):
            actions = game.get_valid_actions()
            if not actions:
                print("No legal actions; passing the turn.")
                break

            action = agent.choose_action(actions)
            observation, reward, terminated, truncated, info = env.step(action)
            if not info["executed"]:
                raise RuntimeError("The environment rejected a legal action")

            if terminated or truncated:
                break

        if terminated or truncated:
            winner = info["winner"]
            if winner is not None:
                print(f"AGENT: {winner} WON")
                game.render()
            else:
                print("Round limit reached.")
            break

        game.change_player_turn()
