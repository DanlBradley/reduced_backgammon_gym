import random


class Backgammon:
    """Single-game backgammon without the doubling cube or match scoring."""

    def __init__(self, rng=None):
        self.n_spots = 24
        self.n_home_positions = 6
        self.n_pieces = 15
        self.dice_sides = 6
        self.max_n_stack = self.n_pieces

        self.bar_spot = self.n_spots
        self.off_spot = self.n_spots

        self.white, self.black = 0, 1
        self.colors = {self.white: "White", self.black: "Black"}
        self.tokens = {self.white: "O", self.black: "X", None: "-"}
        self._rng = rng if rng is not None else random

        self.board, self.bar, self.off = self.initiate_board()
        self.players_home_positions = {
            self.white: range(self.n_spots - self.n_home_positions, self.n_spots),
            self.black: range(self.n_home_positions),
        }

        self.used_dice = []
        self.non_used_dice = []
        self.dice = ()
        self.starting_agent = self.white
        self._opening_roll()

    def initiate_board(self):
        board = [
            {"spot": point, "count": 0, "color": None}
            for point in range(self.n_spots)
        ]
        starting_positions = {
            self.white: {0: 2, 11: 5, 16: 3, 18: 5},
            self.black: {23: 2, 12: 5, 7: 3, 5: 5},
        }
        for color, positions in starting_positions.items():
            for point, count in positions.items():
                board[point].update({"count": count, "color": color})

        return board, {self.white: 0, self.black: 0}, {self.white: 0, self.black: 0}

    def _opening_roll(self):
        while True:
            white_roll = self._rng.randint(1, self.dice_sides)
            black_roll = self._rng.randint(1, self.dice_sides)
            if white_roll != black_roll:
                break

        self.starting_agent = self.white if white_roll > black_roll else self.black
        self.dice = (white_roll, black_roll)
        self.used_dice = []
        self.non_used_dice = [white_roll, black_roll]

    def roll(self):
        first = self._rng.randint(1, self.dice_sides)
        second = self._rng.randint(1, self.dice_sides)
        self.dice = (first, second)
        self.used_dice = []
        self.non_used_dice = [first] * 4 if first == second else [first, second]
        return self.dice

    def get_opponent_color(self, color):
        return self.black if color == self.white else self.white

    def get_players_positions(self):
        positions = {self.white: [], self.black: []}
        for point in self.board:
            if point["color"] is not None:
                positions[point["color"]].append(point)

        for color in (self.white, self.black):
            if self.bar[color] > 0:
                positions[color].append({
                    "spot": self.bar_spot,
                    "count": self.bar[color],
                    "color": color,
                })
        return positions

    def can_bear_off(self, color):
        if self.bar[color] > 0:
            return False
        home = self.players_home_positions[color]
        return all(
            point["color"] != color or point["spot"] in home
            for point in self.board
        )

    def _is_furthest_from_bearing_off(self, color, source):
        home = self.players_home_positions[color]
        for point in home:
            if self.board[point]["color"] != color:
                continue
            if color == self.white and point < source:
                return False
            if color == self.black and point > source:
                return False
        return True

    def is_src_furthest_piece(self, color, action):
        _, (source, _) = action
        return (
            source != self.bar_spot
            and self.can_bear_off(color)
            and self._is_furthest_from_bearing_off(color, source)
        )

    def _is_blocked(self, color, destination):
        point = self.board[destination]
        return point["color"] == self.get_opponent_color(color) and point["count"] >= 2

    def _basic_actions_for_die(self, color, die):
        actions = []
        if self.bar[color] > 0:
            destination = die - 1 if color == self.white else self.n_spots - die
            if not self._is_blocked(color, destination):
                actions.append((die, (self.bar_spot, destination)))
            return actions

        direction = 1 if color == self.white else -1
        for source, point in enumerate(self.board):
            if point["color"] != color:
                continue

            destination = source + direction * die
            if 0 <= destination < self.n_spots:
                if not self._is_blocked(color, destination):
                    actions.append((die, (source, destination)))
                continue

            if not self.can_bear_off(color):
                continue

            distance_to_off = self.n_spots - source if color == self.white else source + 1
            if die == distance_to_off:
                actions.append((die, (source, self.off_spot)))
            elif die > distance_to_off and self._is_furthest_from_bearing_off(color, source):
                actions.append((die, (source, self.off_spot)))

        return actions

    def _basic_valid_actions(self, color):
        actions = []
        for die in sorted(set(self.non_used_dice)):
            actions.extend(self._basic_actions_for_die(color, die))
        return actions

    def alternate_generate_actions(self, color):
        return self._basic_valid_actions(color)

    def _clone(self):
        clone = object.__new__(Backgammon)
        clone.__dict__ = self.__dict__.copy()
        clone.board = [point.copy() for point in self.board]
        clone.bar = self.bar.copy()
        clone.off = self.off.copy()
        clone.used_dice = self.used_dice.copy()
        clone.non_used_dice = self.non_used_dice.copy()
        return clone

    def _apply_action(self, color, action):
        die, (source, destination) = action

        if source == self.bar_spot:
            self.bar[color] -= 1
        else:
            source_point = self.board[source]
            source_point["count"] -= 1
            if source_point["count"] == 0:
                source_point["color"] = None

        if destination == self.off_spot:
            self.off[color] += 1
        else:
            destination_point = self.board[destination]
            if (
                destination_point["color"] == self.get_opponent_color(color)
                and destination_point["count"] == 1
            ):
                self.bar[self.get_opponent_color(color)] += 1
                destination_point.update({"count": 0, "color": None})

            if destination_point["count"] == 0:
                destination_point["color"] = color
            destination_point["count"] += 1

        self.non_used_dice.remove(die)
        self.used_dice.append(die)

    def _position_key(self, color):
        return (
            color,
            tuple(sorted(self.non_used_dice)),
            tuple((point["count"], point["color"]) for point in self.board),
            self.bar[self.white],
            self.bar[self.black],
        )

    def _max_playable_moves(self, color, cache):
        key = self._position_key(color)
        if key in cache:
            return cache[key]
        if not self.non_used_dice:
            return 0

        basic_actions = self._basic_valid_actions(color)
        if not basic_actions:
            cache[key] = 0
            return 0

        best = 0
        for action in basic_actions:
            clone = self._clone()
            clone._apply_action(color, action)
            best = max(best, 1 + clone._max_playable_moves(color, cache))
        cache[key] = best
        return best

    def get_valid_actions(self, color):
        """Return internal (die, move) actions that maximize legal dice usage."""
        basic_actions = self._basic_valid_actions(color)
        if not basic_actions:
            return []

        cache = {}
        max_moves = self._max_playable_moves(color, cache)
        valid_actions = []
        for action in basic_actions:
            clone = self._clone()
            clone._apply_action(color, action)
            if 1 + clone._max_playable_moves(color, cache) == max_moves:
                valid_actions.append(action)

        is_opening_decision = not self.used_dice and len(set(self.non_used_dice)) == 2
        if max_moves == 1 and is_opening_decision:
            higher_die = max(self.non_used_dice)
            higher_die_actions = [action for action in valid_actions if action[0] == higher_die]
            if higher_die_actions:
                return higher_die_actions

        return valid_actions

    def new_is_valid(self, color, action):
        die, move = action
        return (abs(die), move) in self.get_valid_actions(color)

    def alternate_execute_action(self, color, action):
        die, move = action
        action = (abs(die), move)
        if action not in self.get_valid_actions(color):
            return False
        self._apply_action(color, action)
        return True

    def get_action_space(self):
        return [self.n_spots + 1, self.n_spots + 1]

    def get_observation_space(self):
        points = [self.n_pieces * 2 + 1] * self.n_spots
        bars = [self.n_pieces + 1] * 2
        dice_counts = [5] * self.dice_sides
        return points + bars + dice_counts

    def get_current_observation(self):
        observation = []
        for point in self.board:
            if point["color"] == self.black:
                observation.append(point["count"] + self.n_pieces)
            else:
                observation.append(point["count"])

        observation.extend([self.bar[self.white], self.bar[self.black]])
        observation.extend(
            self.non_used_dice.count(side)
            for side in range(1, self.dice_sides + 1)
        )
        return observation

    def render(self, round_nr):
        print(f"ROUND: {round_nr} | WHITE: O | BLACK: X")
        print("=" * 112)
        points = " ".join(f"{point:>3}" for point in range(self.n_spots))
        tokens = " ".join(
            f"  {self.tokens[point['color']]}" for point in self.board
        )
        counts = " ".join(f"{point['count']:>3}" for point in self.board)
        print(f"POINTS:{points}")
        print(f"PIECES:{tokens}")
        print(f"COUNTS:{counts}")
        print(
            f"BAR white={self.bar[self.white]} black={self.bar[self.black]} | "
            f"OFF white={self.off[self.white]} black={self.off[self.black]}"
        )
