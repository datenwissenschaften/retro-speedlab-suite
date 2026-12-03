from retrospeedlab.games.speedrun.windrung import FAR_AWAY
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.drift import MOVES, UNREACHABLE, distances, move_frames, reachable
from retrospeedlab.games.windrung.field import start_point
from retrospeedlab.games.windrung.skies import SKIES
from retrospeedlab.games.windrung.tuning import DELIVERIES_PER_SKY, MOST_VX, TILE
from tests.games.windrung.helpers import campaign_courses

SKY_COUNT = 6


def forward(course: Course) -> set[tuple[int, int]]:
    x, y = start_point(course)
    start = (x // TILE, y // TILE)
    seen, todo = {start}, [start]
    while todo:
        here = todo.pop()
        for move in MOVES:
            if move_frames(course, here, move) is None:
                continue
            there = (here[0] + move[0], here[1] + move[1])
            if there not in seen:
                seen.add(there)
                todo.append(there)
    return seen


def traps(course: Course) -> list[tuple[int, int]]:
    far = distances(course)
    return [(column, row) for column, row in forward(course) if far[row * course.width + column] >= UNREACHABLE]


def test_there_are_six_skies_of_three_letters() -> None:
    assert len(SKIES) == SKY_COUNT and all(len(sky.courses) == DELIVERIES_PER_SKY for sky in SKIES)


def test_every_campaign_course_reaches_its_mailbox_without_a_trap() -> None:
    for index, course in enumerate(campaign_courses()):
        assert reachable(course) and not traps(course), index


def test_every_course_fits_the_progress_scale_and_the_speed_cap() -> None:
    for course in campaign_courses():
        x, y = start_point(course)
        assert distances(course)[y // TILE * course.width + x // TILE] < FAR_AWAY
        assert all(abs(wind) + course.gust < MOST_VX for wind in course.winds)
