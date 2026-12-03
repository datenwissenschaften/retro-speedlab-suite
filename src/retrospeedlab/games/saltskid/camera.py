from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.layout import CAMERA_X, CAMERA_Y
from retrospeedlab.games.saltskid.skiff import Skiff
from retrospeedlab.games.saltskid.trig import cosine, scaled, sine
from retrospeedlab.games.saltskid.tuning import SCREEN_WIDTH, SUBPIXELS, VIEW_HEIGHT
from retrospeedlab.games.shared.ram import Memory, set_word, word

LEAD_FRAMES = 20
LOOK = 44
EASE = 6


def eased(current: int, target: int) -> int:
    step = (target - current) // EASE if target >= current else -((current - target) // EASE)
    if step == 0 and target != current:
        step = 1 if target > current else -1
    return current + step


def camera_target(course: Course, skiff: Skiff) -> tuple[int, int]:
    lead_x = max(-LOOK, min(LOOK, scaled(cosine(skiff.travel), skiff.speed) * LEAD_FRAMES // SUBPIXELS))
    lead_y = max(-LOOK, min(LOOK, scaled(sine(skiff.travel), skiff.speed) * LEAD_FRAMES // SUBPIXELS))
    x = max(0, min(course.width - SCREEN_WIDTH, skiff.px + lead_x - SCREEN_WIDTH // 2))
    y = max(0, min(course.height - VIEW_HEIGHT, skiff.py + lead_y - VIEW_HEIGHT // 2))
    return x, y


def follow_camera(ram: bytearray, course: Course, skiff: Skiff, snap: bool) -> None:
    x, y = camera_target(course, skiff)
    if not snap:
        x, y = eased(word(ram, CAMERA_X), x), eased(word(ram, CAMERA_Y), y)
    set_word(ram, CAMERA_X, x)
    set_word(ram, CAMERA_Y, y)


def camera(ram: Memory) -> tuple[int, int]:
    return word(ram, CAMERA_X), word(ram, CAMERA_Y)
