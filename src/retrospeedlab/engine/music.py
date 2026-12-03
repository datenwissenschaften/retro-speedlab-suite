import pyxel

from retrospeedlab.engine.cartridge import Cartridge, Takes

MUSIC_CHANNELS = (0, 1, 2)


class Music:
    def __init__(self, cartridge: Cartridge, off: bool) -> None:
        self.cartridge = cartridge
        self.gains = [pyxel.channels[channel].gain for channel in MUSIC_CHANNELS]
        self.off = off
        self.take: str | None = None
        self.hear()

    def hear(self) -> None:
        for channel, gain in zip(MUSIC_CHANNELS, self.gains, strict=True):
            pyxel.channels[channel].gain = 0.0 if self.off else gain

    def toggle(self) -> None:
        self.off = not self.off
        self.hear()

    def play(self, take: str | None) -> None:
        if take is None or take == self.take:
            return
        if not isinstance(self.cartridge, Takes) or take not in self.cartridge.TAKES:
            raise ValueError(f"{self.cartridge.TITLE} has no music take {take!r}")
        self.cartridge.load_take(take)
        self.take = take
