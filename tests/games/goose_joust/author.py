import random
from dataclasses import dataclass
from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.codes import PLAY, TUMBLE
from retrospeedlab.games.goose_joust.layout import ARENA, MODE, TIMER
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.goose_joust.pilot import Pilot

SNAPSHOT_EVERY = 30
KEPT_SNAPSHOTS = 12
NUDGE_FRAMES = 24
NUDGES = ("", "LEFT", "RIGHT", "A", "A+LEFT", "A+RIGHT")
ATTEMPT_LIMIT = 4000
FRAME_LIMIT = 40000

app = typer.Typer()


@dataclass(slots=True)
class Snapshot:
    ram: bytearray
    pilot: Pilot


def rewound(snapshot: Snapshot) -> Pilot:
    return Pilot(snapshot.pilot.previous, snapshot.pilot.since_flap, list(snapshot.pilot.presses))


def nudge(ram: bytearray, pilot: Pilot, chooser: random.Random) -> None:
    for _ in range(NUDGE_FRAMES):
        names = chooser.choice(NUDGES)
        if "A" in pilot.previous.split("+"):
            names = names.replace("A+", "").replace("A", "")
        cartridge.step(ram, buttons_of(names))
        pilot.previous = names
        pilot.since_flap = 0 if "A" in names else pilot.since_flap + 1
        pilot.presses.append(names)


def pilot_run() -> list[str]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    pilot = Pilot()
    snapshots: list[Snapshot] = []
    chooser = random.Random(19)
    attempts = 0
    while not cartridge.won(bytes(ram)):
        if len(pilot.presses) > FRAME_LIMIT or attempts > ATTEMPT_LIMIT:
            raise RuntimeError("The pilot found no clean way through")
        if ram[MODE] == PLAY and len(pilot.presses) % SNAPSHOT_EVERY == 0:
            snapshots = [*snapshots[-KEPT_SNAPSHOTS:], Snapshot(bytearray(ram), rewound(Snapshot(ram, pilot)))]
        pilot.fly(ram)
        if ram[MODE] != TUMBLE:
            continue
        attempts += 1
        back = min(len(snapshots), 1 + attempts % 6)
        snapshots = snapshots[: len(snapshots) - back + 1]
        ram = bytearray(snapshots[-1].ram)
        pilot = rewound(snapshots[-1])
        nudge(ram, pilot, chooser)
    logger.info(f"Won in {triple(ram, TIMER)} frames after {attempts} rewinds, arena {ram[ARENA]}")
    return pilot.presses


@app.command()
def write(output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(format_route(compressed(pilot_run())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
