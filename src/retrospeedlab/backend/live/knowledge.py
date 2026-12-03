from pydantic import BaseModel

KNOWLEDGE = "knowledge"
SPRITES = "sprites"


class Mechanic(BaseModel):
    title: str
    text: str


class Player(BaseModel):
    name: str
    text: str
    sprite: str | None


class Enemy(BaseModel):
    name: str
    text: str
    sprite: str | None
    levels: list[str | int]


class Powerup(BaseModel):
    name: str
    text: str
    sprite: str | None
    effect: str


class LevelGoal(BaseModel):
    name: str
    goal: str
    route: str
    hazards: list[str]


class RamValue(BaseModel):
    address: str | int
    name: str
    meaning: str
    verified: bool


class Knowledge(BaseModel):
    mechanics: list[Mechanic]
    player: Player | None
    enemies: list[Enemy]
    powerups: list[Powerup]
    levels: list[LevelGoal]
    ram: list[RamValue]


class Sprite(BaseModel):
    signature: str
    name: str
    png: str


class Learned(BaseModel):
    knowledge: Knowledge
    sprites: list[Sprite]


NOTHING_LEARNED = Knowledge(mechanics=[], player=None, enemies=[], powerups=[], levels=[], ram=[])


def read_learned(speedrun: dict) -> Learned:
    return Learned(
        knowledge=Knowledge.model_validate(speedrun[KNOWLEDGE]) if KNOWLEDGE in speedrun else NOTHING_LEARNED,
        sprites=speedrun[SPRITES] if SPRITES in speedrun else [],
    )
