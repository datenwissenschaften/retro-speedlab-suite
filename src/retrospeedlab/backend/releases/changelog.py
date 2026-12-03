import re

from retrospeedlab.engine.collection import GAMES_COLLECTION

SECTION = "## "
ITEM = "- "
CHANGELOG = "CHANGELOG.md"
HEADLINE_CHARACTERS = 90
SENTENCE_END = re.compile(r"(?<=[.!?])\s")


def version_notes(changelog: str, version: str) -> list[str]:
    lines = changelog.splitlines()
    heading = f"{SECTION}{version}"
    if heading not in lines:
        raise ValueError(f"The changelog has no {heading} section")
    section = lines[lines.index(heading) + 1 :]
    end = next((index for index, line in enumerate(section) if line.startswith(SECTION)), len(section))
    notes = [line.strip().removeprefix(ITEM) for line in section[:end] if line.strip()]
    if not notes:
        raise ValueError(f"The changelog's {heading} section is empty")
    return notes


def read_notes(slug: str, version: str) -> list[str]:
    return version_notes((GAMES_COLLECTION / slug / CHANGELOG).read_text(encoding="utf-8"), version)


def headline(notes: list[str]) -> str:
    sentence = SENTENCE_END.split(notes[0], maxsplit=1)[0]
    if len(sentence) > HEADLINE_CHARACTERS:
        raise ValueError(f"The headline {sentence!r} is longer than {HEADLINE_CHARACTERS} characters")
    return sentence
