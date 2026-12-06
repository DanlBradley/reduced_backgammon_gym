# Backgammon Gymnasium Environment

A lightweight, state-based backgammon environment for reinforcement learning. It uses the standard 24-point board, 15 checkers per player, and six-sided dice. Observations are numerical vectors; no vision or Atari components are required.

The package and environment ID retain their original `reduced_backgammon_gym` names for compatibility, but the game now uses the full board.

## Included rules

- Standard starting position and opening roll
- Opposing movement directions
- Six-sided dice and four moves for doubles
- Blocked points, hitting, and mandatory bar re-entry
- Exact and oversized bearing off
- Maximum possible dice usage, including dice-order lookahead
- Higher-die rule when only one of two different dice can be played
- Win detection and configurable round-limit truncation

The doubling cube, match scoring, gammons, and backgammons are not included.

## Install and run

```bash
uv sync
```

```bash
uv run example.py
```

The example plays a complete game between two random agents and renders a text board. For an episode without rendering:

```bash
uv run python other_example_file.py
```

## Gymnasium API

```python
import gymnasium as gym

env = gym.make("reduced_backgammon_gym:reducedBackgammonGym-v0")
observation, info = env.reset(seed=42)
game = env.unwrapped

for _ in range(game.max_episodes):
    for _ in range(game.get_n_actions()):
        actions = game.get_valid_actions()
        if not actions:
            break

        action = actions[0]
        observation, reward, terminated, truncated, info = env.step(action)
        if terminated or truncated:
            break

    if terminated or truncated:
        break
    game.change_player_turn()
```

A step moves one checker. After using the available dice—or when no legal action exists—call `change_player_turn()`. A blocked turn is therefore passed explicitly.

### Observations

The `MultiDiscrete` observation is a NumPy vector of 33 integers:

| Indices | Meaning |
| --- | --- |
| `0–23` | Board points: `0` empty, `1–15` white pieces, `16–30` black pieces (`15 + count`) |
| `24` | Number of white pieces on the bar |
| `25` | Number of black pieces on the bar |
| `26–31` | Remaining count of dice showing 1 through 6 |
| `32` | Current player: `0` white, `1` black |

White moves toward increasing point indices; black moves toward decreasing indices.

### Actions

An action is a `(source, destination)` pair:

- Sources `0–23` are board points.
- Source `24` is the bar.
- Destination `24` bears a piece off.
- `get_valid_actions()` returns the currently legal action pairs. `get_actions()` is an alias.

For an oversized bear-off that is legal with multiple dice, the environment uses the smallest legal die.

### Rewards and info

- `1` for the winning move
- `0` for another accepted move
- `-1` for a rejected action

The step `info` dictionary contains `winner`, `executed`, and `current_agent`. Reset `info` contains `current_agent`.

### Custom positions

`set_starting_state_and_player(state, player)` accepts either the 32-value board/bar/dice portion or a complete 33-value observation. Piece counts not present on the board or bar are treated as borne off.

## Tests

```bash
uv run python -m unittest discover -s tests -v
```
