from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.belfryview import draw_belfry_back, draw_belfry_front
from retrospeedlab.games.goose_joust.chimneyview import draw_chimney_back, draw_chimney_front
from retrospeedlab.games.goose_joust.codes import BELL, CHIMNEY, KEEP, POND, TIDE, WIND
from retrospeedlab.games.goose_joust.floodview import draw_flood_back, draw_flood_front
from retrospeedlab.games.goose_joust.keepview import draw_keep_back, draw_keep_front
from retrospeedlab.games.goose_joust.pondview import draw_pond_back, draw_pond_front
from retrospeedlab.games.goose_joust.windmillview import draw_windmill_back, draw_windmill_front
from retrospeedlab.games.shared.ram import Memory


def draw_back(arena: Arena, time: int, frame: int) -> None:
    piece = arena.piece
    if piece == POND:
        draw_pond_back(arena, time)
    elif piece == BELL:
        draw_belfry_back(arena, time, frame)
    elif piece == WIND:
        draw_windmill_back(arena, time)
    elif piece == CHIMNEY:
        draw_chimney_back(arena, time, frame)
    elif piece == TIDE:
        draw_flood_back(arena, time)
    elif piece == KEEP:
        draw_keep_back(arena, time)


def draw_front(ram: Memory, arena: Arena, time: int, frame: int) -> None:
    piece = arena.piece
    if piece == POND:
        draw_pond_front(arena, time)
    elif piece == BELL:
        draw_belfry_front(arena, time, frame)
    elif piece == WIND:
        draw_windmill_front(arena, time)
    elif piece == CHIMNEY:
        draw_chimney_front(ram)
    elif piece == TIDE:
        draw_flood_front(arena, time)
    elif piece == KEEP:
        draw_keep_front(arena, time)
