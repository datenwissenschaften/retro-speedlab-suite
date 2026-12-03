from dataclasses import dataclass


class Rejected(ValueError):
    pass


@dataclass(slots=True, frozen=True)
class Redemption:
    id: str
    reward: str
    viewer: str
    input: str


def read_redemption(event: dict) -> Redemption:
    return Redemption(
        id=event["id"], reward=event["reward"]["title"], viewer=event["user_name"], input=event["user_input"].strip()
    )


def only_answer(redemption: Redemption) -> str:
    if not redemption.input:
        raise Rejected("that needs an answer.")
    return redemption.input
