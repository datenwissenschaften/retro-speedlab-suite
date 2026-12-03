from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Question:
    redemption: str
    viewer: str
    text: str


def read_question(event: dict) -> Question:
    return Question(redemption=event["id"], viewer=event["user_name"], text=event["user_input"].strip())
