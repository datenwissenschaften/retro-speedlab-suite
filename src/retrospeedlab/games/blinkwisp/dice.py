from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

STATE = 0


class Dice:
    def __init__(self, seed: int) -> None:
        self.state = bytearray(2)
        set_word(self.state, STATE, seed)

    def roll(self, sides: int) -> int:
        return next_random(self.state, STATE) % sides

    def chance(self) -> bool:
        return bool(self.roll(2))

    def pick[Item](self, items: list[Item]) -> Item:
        return items[self.roll(len(items))]

    def shuffled[Item](self, items: list[Item]) -> list[Item]:
        mixed = list(items)
        for index in range(len(mixed) - 1, 0, -1):
            other = self.roll(index + 1)
            mixed[index], mixed[other] = mixed[other], mixed[index]
        return mixed
