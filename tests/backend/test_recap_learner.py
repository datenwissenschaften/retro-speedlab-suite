from collections import Counter
from random import Random

import pytest

from retrospeedlab.backend.recap.learner import (
    BULLETS,
    MAX_SECTIONS,
    PLAIN,
    STORY,
    chosen_hour,
    chosen_variant,
    credited,
    followed,
)
from retrospeedlab.backend.recap.model import RecapPost

DRAWS = 400
ALL_KINDS = ["rivalry", "closer", "lab", "run", "humans", "best", "level"]


def post(sections: list[str], form: str, hour: int, score: int | None) -> RecapPost:
    return RecapPost(message="1", sections=sections, form=form, emoji=PLAIN, hour=hour, score=score)


def leads(posts: list[RecapPost], kinds: list[str]) -> Counter[str]:
    rng = Random(7)
    return Counter(chosen_variant(posts, kinds, rng).sections[0] for _ in range(DRAWS))


def test_before_any_reaction_the_editorial_order_leads_and_the_rest_still_gets_tried() -> None:
    led = leads([], ["rivalry", "level"])

    assert led["level"] > 0.9 * DRAWS
    assert led["rivalry"] > 0


def test_one_lucky_post_does_not_shift_the_order_yet() -> None:
    led = leads([post(["rivalry"], BULLETS, 20, 3)], ["rivalry", "level"])

    assert led["level"] > 0.8 * DRAWS


def test_a_section_people_keep_reacting_to_moves_to_the_lead() -> None:
    posts = [post(["level"], BULLETS, 20, 0) for _ in range(15)] + [
        post(["rivalry"], BULLETS, 20, 6) for _ in range(15)
    ]

    assert leads(posts, ["rivalry", "level"])["rivalry"] > 0.95 * DRAWS


def test_a_recap_shows_at_most_four_sections() -> None:
    variant = chosen_variant([], ALL_KINDS, Random(1))

    assert len(variant.sections) == MAX_SECTIONS and set(variant.sections) <= set(ALL_KINDS)


def test_the_form_and_the_hour_follow_the_reactions() -> None:
    posts = [post(["level"], STORY, 18, 5) for _ in range(20)] + [post(["level"], BULLETS, 20, 0) for _ in range(20)]
    rng = Random(3)

    forms = Counter(chosen_variant(posts, ["level"], rng).form for _ in range(DRAWS))
    hours = Counter(chosen_hour(posts, rng) for _ in range(DRAWS))

    assert forms[STORY] > 0.95 * DRAWS
    assert hours[18] > 0.9 * DRAWS


def test_an_unmeasured_recap_cannot_be_credited() -> None:
    with pytest.raises(ValueError, match="not measured"):
        credited([post(["level"], BULLETS, 20, None)], lambda found: found.sections)


@pytest.mark.parametrize(
    "content", [None, "", "story", "story-emoji", "story-loud-level", "poem-emoji-level", "story-emoji-"]
)
def test_a_variant_that_is_no_recap_variant_is_not_followed(content: str | None) -> None:
    assert followed(content, ALL_KINDS) is None
