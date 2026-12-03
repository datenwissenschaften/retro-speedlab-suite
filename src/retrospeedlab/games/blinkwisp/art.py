HOOD = (
    "................",
    "......kkkk......",
    ".....krrrrkk....",
    "....krriirrrk...",
    "...krriirrrrrk..",
    "...krrkkkkkrrk..",
    "...krkwwwwwkrk..",
    "...kkwkwwwkwkk..",
    "....kwwwwwwwk...",
)
HOOD_BACK = (
    "................",
    "......kkkk......",
    ".....krrrrkk....",
    "....krrrrrrrk...",
    "...krrrrrrrrrk..",
    "...krrrrrrrrrk..",
    "...krriirrrrrk..",
    "...kkrrrrrrrkk..",
    "....krrrrrrrk...",
)
CLOAK = (
    "...kkkrrrrrkkk..",
    "..kwkrrrrrrrkwk.",
    "..kkkrriiirrkkk.",
    "....krrrrrrrk...",
)
CLOAK_BACK = (
    "...kkkrrrrrkkk..",
    "..kwkrrrrrrrkwk.",
    "..kkkrrrrrrrkkk.",
    "....krriirrrk...",
)
FEET = (
    "....krrrrrrrk...",
    "....kbbk.kbbk...",
    "....kkk...kkk...",
)
FEET_STEP = (
    "....krrrrrrk....",
    "...kbbk..kbk....",
    "...kkk...kk.....",
)
SIDE_HEAD = (
    "................",
    ".....kkkk.......",
    "....krrrrkk.....",
    "...krrrrrrrk....",
    "..krriirrrrrk...",
    "..krrrrrkkkkk...",
    "..krrrrkwwwwk...",
    "..kkrrrkwwkwk...",
    "...krrrkwwwwk...",
)
SIDE_CLOAK = (
    "...kkrrrkkkk....",
    "...krrrrrrkwk...",
    "...krrrriirkk...",
    "...krrrrrrrk....",
)
SIDE_STAND = (
    "....krrrrrrk....",
    "....kbbkkbbk....",
    "....kkk..kkk....",
)
SIDE_STRIDE = (
    "...krrrrrrrrk...",
    "..kbbk....kbbk..",
    "..kkk......kkk..",
)
SIDE_PASS = (
    ".....krrrrk.....",
    ".....kbbbk......",
    ".....kkkk.......",
)
HURT_HEAD = (
    "................",
    "......kkkk......",
    ".....krrrrkk....",
    "....krriirrrk...",
    "...krriirrrrrk..",
    "...krrkkkkkrrk..",
    "...krkwwwwwkrk..",
    "...kkkwkwkwkkk..",
    "....kwwkkkwwk...",
)
NELL_FRAMES = (
    HOOD + CLOAK + FEET,
    HOOD + CLOAK + FEET_STEP,
    HOOD_BACK + CLOAK_BACK + FEET,
    HOOD_BACK + CLOAK_BACK + FEET_STEP,
    SIDE_HEAD + SIDE_CLOAK + SIDE_STAND,
    SIDE_HEAD + SIDE_CLOAK + SIDE_STRIDE,
    SIDE_HEAD + SIDE_CLOAK + SIDE_PASS,
    HURT_HEAD + CLOAK + FEET,
)

WISP_FRAMES = (
    (
        "...t....",
        "..tt.t..",
        "..tcct..",
        ".tccct..",
        ".tcwwct.",
        "tcwwwwct",
        ".tcwwct.",
        "..tttt..",
    ),
    (
        "....t...",
        ".t.tt...",
        "..tcct..",
        "..tccct.",
        ".tcwwct.",
        "tcwwwwct",
        ".tcwwct.",
        "..tttt..",
    ),
    (
        "...tt...",
        "...t....",
        "..tcct..",
        ".tcccct.",
        ".tcwwct.",
        "tcwwwwct",
        ".tcwwct.",
        "..tttt..",
    ),
)

MOTH_FRAMES = (
    (
        "....k......k....",
        ".....k....k.....",
        "kk....kkkk....kk",
        "kpkk..kyyk..kkpk",
        "kppik.kbbk.kippk",
        "kpiipkkbbkkpiipk",
        "kppppkbbbbkppppk",
        ".kppppkbbkppppk.",
        "..kpppkbbkpppk..",
        ".kpipkkbbkkpipk.",
        ".kppk.kbbk.kppk.",
        "..kk...kk...kk..",
    ),
    (
        "....k......k....",
        ".....k....k.....",
        "......kkkk......",
        "..kk..kyyk..kk..",
        ".kpik.kbbk.kipk.",
        ".kpipkkbbkkpipk.",
        "..kppkbbbbkppk..",
        "..kpppkbbkpppk..",
        "...kppkbbkppk...",
        "...kpikbbkipk...",
        "....kk.kk.kk....",
        "................",
    ),
)

SPARK_FRAMES = (
    (
        "........",
        "...c....",
        "...c....",
        ".cctcc..",
        "...c....",
        "...c....",
        "........",
        "........",
    ),
    (
        "........",
        "........",
        "...t....",
        "..tct...",
        "...t....",
        "........",
        "........",
        "........",
    ),
)
EMBER_FRAMES = (
    (
        "........",
        "...y....",
        "..yoy...",
        "..ooo...",
        "...r....",
        "........",
        "........",
        "........",
    ),
    (
        "........",
        "........",
        "...o....",
        "...r....",
        "........",
        "........",
        "........",
        "........",
    ),
)
ASH_FRAMES = (
    (
        "........",
        ".bb.....",
        ".bo...b.",
        "....bb..",
        "..b.bk..",
        ".bk.....",
        "........",
        "........",
    ),
    (
        "........",
        "........",
        "..k.....",
        ".....b..",
        "..b.....",
        "........",
        "........",
        "........",
    ),
)
GLINT_FRAMES = (
    (
        "...w....",
        "...w....",
        "...w....",
        "www.www.",
        "...w....",
        "...w....",
        "...w....",
        "........",
    ),
    (
        "........",
        "........",
        "...c....",
        "..c.c...",
        "...c....",
        "........",
        "........",
        "........",
    ),
)
POOF_FRAMES = (
    (
        "........",
        "..ll....",
        ".lwwl.l.",
        ".lwwwll.",
        "..llwwl.",
        "...lll..",
        "........",
        "........",
    ),
    (
        "........",
        "........",
        "..l..l..",
        "...ll...",
        "..l..l..",
        "........",
        "........",
        "........",
    ),
)
HEART_FULL = (
    "........",
    ".kk.kk..",
    "krrkrik.",
    "krrrrrk.",
    "krrrrrk.",
    ".krrrk..",
    "..krk...",
    "...k....",
)
HEART_EMPTY = (
    "........",
    ".kk.kk..",
    "kddkddk.",
    "kdddddk.",
    "kdddddk.",
    ".kdddk..",
    "..kdk...",
    "...k....",
)


def mirrored(half: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(row + row[::-1] for row in half)


GLOAM_OPEN = mirrored(
    (
        "................",
        ".........k......",
        "..........k.....",
        "...........k....",
        "kkkk........k.kk",
        "kppikkk......kww",
        "kppppipkk...kwyk",
        "kpiiiippppk.kwwk",
        "kpiyyiippppkkbbk",
        "kpiyykiipppppkbb",
        "kpiiiiipppppkbbb",
        ".kpiiippppppkbbb",
        "..kppppppppkkbwb",
        "...kkpppppkpkbbb",
        "....kppppkppkbwb",
        "...kppiipppppkbb",
        "..kppikkiippppkb",
        "..kpik..kippppkb",
        "..kpk....kpppkkb",
        "...k......kppk.k",
        "...........kk...",
        "................",
    )
)
GLOAM_CLOSED = mirrored(
    (
        "..kk............",
        ".kpik...k.......",
        ".kpiik...k......",
        "..kpiik...k.....",
        "..kpyyik...k..kk",
        "...kpyyik...kkww",
        "...kpiiipk.kwwyk",
        "....kpiippkkwwwk",
        "....kpppppkkbbbk",
        ".....kppppppkbbb",
        ".....kpppppkkbbb",
        "......kpppkkbbwb",
        "......kppkpkkbbb",
        ".......kpk..kbwb",
        "........k...kbbb",
        "............kbbk",
        ".............kbb",
        "..............kk",
        "................",
        "................",
        "................",
        "................",
    )
)
GLOAM_FRAMES = (GLOAM_OPEN, GLOAM_CLOSED)
