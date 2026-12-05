from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.promotion.short.clock import shown
from retrospeedlab.backend.promotion.short.timeline import Cut

scenarios("features/short_still.feature")

FINISHED = 99.75
SHOWN_SECONDS = 28.0


@given("a Short of the last 28 s of a level the AI finished in 1:39.75", target_fixture="cut")
def short_cut() -> Cut:
    return Cut(FINISHED - SHOWN_SECONDS, FINISHED, 0.0, False)


@when("the Short's still is taken", target_fixture="still_at")
def still_taken(cut: Cut) -> float:
    return cut.still_at


@then("it is taken in the hold after the finish")
def in_the_hold(cut: Cut, still_at: float) -> None:
    assert cut.finish_at < still_at < cut.total


@then(parsers.parse('the clock there shows "{time}"'))
def final_clock(cut: Cut, time: str) -> None:
    assert shown(cut.end) == time
