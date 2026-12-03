from retrospeedlab.games.windrung.courses import Sky
from retrospeedlab.games.windrung.skies_high import (
    SKY_5_COURSE_1,
    SKY_5_COURSE_2,
    SKY_5_COURSE_3,
    SKY_6_COURSE_1,
    SKY_6_COURSE_2,
    SKY_6_COURSE_3,
)
from retrospeedlab.games.windrung.skies_low import (
    SKY_1_COURSE_1,
    SKY_1_COURSE_2,
    SKY_1_COURSE_3,
    SKY_2_COURSE_1,
    SKY_2_COURSE_2,
    SKY_2_COURSE_3,
)
from retrospeedlab.games.windrung.skies_mid import (
    SKY_3_COURSE_1,
    SKY_3_COURSE_2,
    SKY_3_COURSE_3,
    SKY_4_COURSE_1,
    SKY_4_COURSE_2,
    SKY_4_COURSE_3,
)

SKIES = (
    Sky("MEADOW HILLS", (SKY_1_COURSE_1, SKY_1_COURSE_2, SKY_1_COURSE_3)),
    Sky("CHIMNEY ROW", (SKY_2_COURSE_1, SKY_2_COURSE_2, SKY_2_COURSE_3)),
    Sky("GULL COAST", (SKY_3_COURSE_1, SKY_3_COURSE_2, SKY_3_COURSE_3)),
    Sky("THUNDERHEAD", (SKY_4_COURSE_1, SKY_4_COURSE_2, SKY_4_COURSE_3)),
    Sky("SPIRE PEAKS", (SKY_5_COURSE_1, SKY_5_COURSE_2, SKY_5_COURSE_3)),
    Sky("STORM EYE", (SKY_6_COURSE_1, SKY_6_COURSE_2, SKY_6_COURSE_3)),
)
SKY_NAMES = tuple(sky.name for sky in SKIES)
LAST_SKY = len(SKIES) - 1
