from retrospeedlab.games.deepset.body import hero_pixel
from retrospeedlab.games.deepset.depths import current_depth
from retrospeedlab.games.deepset.tuning import CAMERA_LEAD, VIEW_HEIGHT


def camera_top(ram: bytes) -> int:
    lowest = max(0, current_depth(ram).height - VIEW_HEIGHT)
    return max(0, min(lowest, hero_pixel(ram)[1] - CAMERA_LEAD))
