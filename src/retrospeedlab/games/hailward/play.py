from retrospeedlab.games.hailward.beam import Beam, beam_of, flare_of, update_beam
from retrospeedlab.games.hailward.boats import launch_boats, sail_boats
from retrospeedlab.games.hailward.codes import CLEAR, FINALE, GLITTER, LOST, SNOW, STEAM
from retrospeedlab.games.hailward.crown import heart_spot, update_crown
from retrospeedlab.games.hailward.effects import burst, cue, shake
from retrospeedlab.games.hailward.floes import floe_walls, spawn_floes, update_floes
from retrospeedlab.games.hailward.hail import update_hail
from retrospeedlab.games.hailward.layout import HOME, VILLAGE_FLASH, WAVE_CLOCK
from retrospeedlab.games.hailward.splits import save_split
from retrospeedlab.games.hailward.stage import current_wave, lights
from retrospeedlab.games.hailward.storm import update_storm
from retrospeedlab.games.hailward.tuning import CLEAR_FRAMES, COUNT_LIMIT, FINALE_FRAMES, LOST_FRAMES
from retrospeedlab.games.hailward.waves import Wave
from retrospeedlab.games.shared.ram import set_word, word

FINALE_SHAKE = 20


def update_harbor(ram: bytearray, wave: Wave, beam: Beam, flare: Beam | None) -> None:
    spawn_floes(ram, wave)
    launch_boats(ram, wave)
    update_floes(ram, beam, flare)
    sail_boats(ram, beam, wave.piece.fog, floe_walls(ram))


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    wave = current_wave(ram)
    set_word(ram, WAVE_CLOCK, min(COUNT_LIMIT, word(ram, WAVE_CLOCK) + 1))
    flared = update_beam(ram, held, pressed)
    beam, flare = beam_of(ram), flare_of(ram) if flared else None
    ram[VILLAGE_FLASH] = max(0, ram[VILLAGE_FLASH] - 1)
    update_storm(ram, wave)
    update_hail(ram, beam, flare)
    if wave.piece.crown and update_crown(ram, beam, flare):
        spot = heart_spot(ram)
        burst(ram, GLITTER, spot, 16, 10)
        burst(ram, SNOW, spot, 12, 8)
        shake(ram, FINALE_SHAKE)
        save_split(ram)
        cue(ram, FINALE, FINALE_FRAMES)
        return
    update_harbor(ram, wave, beam, flare)
    if not lights(ram):
        burst(ram, STEAM, (44, 160), 8, 6)
        cue(ram, LOST, LOST_FRAMES)
    elif wave.fleet.quota and ram[HOME] >= wave.fleet.quota:
        save_split(ram)
        cue(ram, CLEAR, CLEAR_FRAMES)
