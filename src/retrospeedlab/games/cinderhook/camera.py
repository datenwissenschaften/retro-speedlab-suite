from retrospeedlab.games.cinderhook.layout import CAMERA_X
from retrospeedlab.games.cinderhook.motion import hero_pixel, velocity
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import SCREEN_WIDTH, SUBPIXELS, TILE
from retrospeedlab.games.shared.ram import Memory, set_word, word

ANCHOR_LEFT = 100
LEAD_FRAMES = 12
LEAD_LIMIT = 44
EASE = 6
MARGIN = 40


def camera_limit(course: Course) -> int:
    return max(0, course.columns * TILE - SCREEN_WIDTH)


def camera_target(ram: Memory, course: Course) -> int:
    lead = max(-LEAD_LIMIT, min(LEAD_LIMIT, velocity(ram)[0] * LEAD_FRAMES // SUBPIXELS))
    return max(0, min(camera_limit(course), hero_pixel(ram)[0] - ANCHOR_LEFT + lead))


def snap_camera(ram: bytearray, course: Course) -> None:
    set_word(ram, CAMERA_X, camera_target(ram, course))


def follow(ram: bytearray, course: Course) -> None:
    camera = word(ram, CAMERA_X)
    gap = camera_target(ram, course) - camera
    camera += gap // EASE if gap > 0 else -(-gap // EASE)
    x = hero_pixel(ram)[0]
    camera = max(x - SCREEN_WIDTH + MARGIN, min(x - MARGIN, camera))
    set_word(ram, CAMERA_X, max(0, min(camera_limit(course), camera)))
