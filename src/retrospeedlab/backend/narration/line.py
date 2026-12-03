import re
from typing import NoReturn

from loguru import logger

NUMBER = re.compile(r"\d+(?:[.:]\d+)*")
QUOTES = "\"'“”"
HASHTAG = "#"
LINK = "://"
WRITING_SHARE = 0.75


def writing_limit(limit: int) -> int:
    return int(limit * WRITING_SHARE)


class Refusal(ValueError):
    pass


def refuse(reason: str, written: str) -> NoReturn:
    logger.warning(f"{reason}: {written!r}")
    raise Refusal(reason)


def validated_line(text: str, facts: str, limit: int) -> str:
    line = text.strip().strip(QUOTES).strip()
    if not line or "\n" in line:
        refuse("The model did not write one line", text)
    if len(line) > limit:
        refuse(f"The model wrote more than {limit} characters", line)
    if HASHTAG in line or LINK in line:
        refuse("The model wrote a hashtag or a link", line)
    invented = set(NUMBER.findall(line)) - set(NUMBER.findall(facts))
    if invented:
        refuse("The model wrote numbers that are not in the data", f"{sorted(invented)} in {line}")
    return line
