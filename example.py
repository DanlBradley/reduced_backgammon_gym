import gymnasium as gym
import random

class RandomAgent:
    def __init__(self, color):
        self.color = color

    def choose_random_action(self, actions):
        return random.choice(actions)

if __name__ == '__main__':

    env = gym.make('reduced_backgammon_gym:reducedBackgammonGym-v0')
    observation, info = env.reset()

    game = env.unwrapped
    agents = {game.gym.white: RandomAgent(game.gym.white), game.gym.black: RandomAgent(game.gym.black)}

    terminated = False
    truncated = False

    for _ in range(game.max_episodes):
        agent = agents[game.current_agent]
        game.render()

        for _ in range(game.get_n_actions()):
            actions = game.get_actions()
            while actions:
                action = agent.choose_random_action(actions)
                observation, reward, terminated, truncated, info = env.step(action)
                if info['executed']:
                    break
                actions.remove(action)

            if terminated or truncated:
                break

        if terminated or truncated:
            winner = info['winner']
            if winner is not None:
                print("AGENT:", agents[winner].color, "WON")
                game.render()
            break

        game.change_player_turn()