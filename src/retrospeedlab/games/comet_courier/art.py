HEAD = (
    "......kkkkk.....",
    ".....kooooyyk...",
    "....kooooooyyk..",
    "....koooooooookk",
    "...kkkkkkkkkkkk.",
    ".kkkkksssswks...",
    ".knnnksssswksk..",
    ".knynkkssssskk..",
)
TORSO = (
    "cknnnkcccccbk...",
    "cknynkbbwbbbsk..",
    ".knnnkbbbbbbkk..",
    ".kkkkkbbbbbbk...",
)
TORSO_FLOWING = (
    "cknnnkcccccbk...",
    ".knynkbbwbbbsk..",
    ".knnnkbbbbbbkk..",
    ".kkkkkbbbbbbk...",
)
TORSO_STREAMING = (
    "ccknnkcccccbk...",
    "cknynkbbwbbbsk..",
    "cknnnkbbbbbbkk..",
    ".kkkkkbbbbbbk...",
)
TORSO_PROMISE = (
    "cknnnkcccccbk...",
    "cknynkbbwssbk...",
    ".knnnkbbbssbk...",
    ".kkkkkbbbbbbk...",
)
LEGS_STAND = (
    ".....kbbkkbbk...",
    ".....kbk..kbk...",
    "....kkrk..krkk..",
    "....kkkk..kkkk..",
)
LEGS_STRIDE = (
    "....kbbbbbbk....",
    "...kbbk..kbbk...",
    "..kkrk....krkk..",
    "..kkk......kkk..",
)
LEGS_PASS = (
    ".....kbbbbk.....",
    "......kbbk......",
    "......krrk......",
    "......kkkk......",
)
LEGS_REACH = (
    "....kbbbbbbk....",
    "....kbbk.kbbk...",
    "...kkrk...krkk..",
    "...kkk.....kkk..",
)
LEGS_TUCK = (
    "....kbbbbbbkk...",
    "...kkrrkkbbrrk..",
    "...kkkk..kkkkk..",
    "................",
)
LEGS_DANGLE = (
    ".....kbbbbk.....",
    ".....kbkkbk.....",
    ".....krkkrk.....",
    ".....kk..kk.....",
)
HEAD_HURT = (
    "......kkkkk.....",
    ".....kooooyyk...",
    "....kooooooyyk..",
    "....koooooooookk",
    "...kkkkkkkkkkkk.",
    ".kkkkksssskkks..",
    ".knnnksssssksk..",
    ".knynkksskkskk..",
)

PIP_FRAMES = (
    HEAD + TORSO + LEGS_STAND,
    HEAD + TORSO_FLOWING + LEGS_STAND,
    HEAD + TORSO_STREAMING + LEGS_STRIDE,
    HEAD + TORSO_FLOWING + LEGS_PASS,
    HEAD + TORSO_STREAMING + LEGS_REACH,
    HEAD + TORSO + LEGS_TUCK,
    HEAD + TORSO_FLOWING + LEGS_DANGLE,
    HEAD_HURT + TORSO + LEGS_DANGLE,
    HEAD + TORSO_STREAMING + LEGS_TUCK,
)
STAND, IDLE, RUN_STRIDE, RUN_PASS, RUN_REACH, JUMP, FALL, HURT, DASH = range(len(PIP_FRAMES))

BUG_SHELL = (
    "................",
    "................",
    "................",
    "................",
    "................",
    ".....kkkkkk.....",
    "...kkeeeeeekk...",
    "..keeeeyyeeeek..",
    ".keeeeyyeeeeeek.",
    ".keeeyyyyyeeekkk",
    ".keeeeeyyeeekwwk",
    ".kgeeeyyeeeekwkk",
    ".kggggggggggggk.",
    "..kkkkkkkkkkkk..",
)
BUG_FRAMES = (
    BUG_SHELL + ("...kk..kk..kk...", "..kk..kk..kk...."),
    BUG_SHELL + ("....kk..kk..kk..", ".....kk..kk..kk."),
)

PUFF_BODY = (
    ".......kk.......",
    ".....kkkkkk.....",
    "...kkwwwwwwkk...",
    "..kwwwgggggwwk..",
    ".kwwgkkkkkkggwk.",
    ".kwgkrrrrrrkgwk.",
    ".kwgkrwprrrkggk.",
    ".kggkrrrrrrkggk.",
    ".kgggkkkkkkgggk.",
    "..kggggggggggk..",
    "...kkgggggggk...",
    ".....kkkkkk.....",
)
PUFF_FRAMES = (
    ("..kkkkkkkkkkkk..", "..kggggggggggk..") + PUFF_BODY + ("......kook......", ".......yy......."),
    ("......kkkk......", "......kggk......") + PUFF_BODY + ("......kyyk......", "................"),
)

POT_TOP = (
    "................",
    "................",
    ".....kkkkkk.....",
    "....kvvvvvvk....",
    "...kvwwvvvvvk...",
)
POT_BOTTOM = (
    "...kvvvkkkvvk...",
    "...kvvkrrkvvk...",
    "...kvvkrwkvvk...",
    "...kvvvkkkvvk...",
    "..kkkkkkkkkkkk..",
    "..kllllllllllk..",
    ".klgggggggggglk.",
    ".kkkkkkkkkkkkkk.",
    "..kk........kk..",
)
POT_FRAMES = (
    POT_TOP + ("...kvwvvvvvvkkkk", "...kvvvvvvvvklll") + POT_BOTTOM,
    POT_TOP + ("...kvwvvvvvvkkkk", "...kvvvvvvvvkoyw") + POT_BOTTOM,
)

ORB_FRAMES = (
    (
        "................",
        "................",
        ".....kkkkkk.....",
        "....kcccccck....",
        "...kccwwcccck...",
        "..kccwwcccccck..",
        "..kcwwccccccck..",
        "..kccccccccbck..",
        "..kcccccccbbck..",
        "..kccccccbbbck..",
        "...kccccbbbck...",
        "....kcbbbbck....",
        ".....kkkkkk.....",
        "................",
        "................",
        "................",
    ),
    (
        "................",
        "......cccc......",
        ".....kkkkkk.....",
        "...ckwwwccckc...",
        "...kcwwwwccck...",
        "..kcwwwwwccccc..",
        ".ckcwwwwcccccck.",
        ".ckccwwcccccbckc",
        "..kccccccccbbck.",
        "..kccccccbbbbck.",
        "...kccccbbbbck..",
        "...ckcbbbbbckc..",
        ".....kkkkkk.....",
        "......cccc......",
        "................",
        "................",
    ),
    (
        "................",
        "................",
        ".....d.d.d......",
        "....d......d....",
        "...d........d...",
        "................",
        "..d..........d..",
        "................",
        "..d..........d..",
        "................",
        "...d........d...",
        "....d......d....",
        ".....d.d.d......",
        "................",
        "................",
        "................",
    ),
)

GEM_FRAMES = (
    ("...kk...", "..kyyk..", ".kywyyk.", "kywyyyyk", "kyyyyyok", ".kyyyok.", "..kyok..", "...kk..."),
    ("...kk...", "..kyyk..", ".kyyyyk.", "kyyyyyyk", "kyyyywok", ".kyyyok.", "..kyok..", "...kk..."),
)

HEART_FULL = ("........", ".kk.kk..", "krrkrrk.", "krwrrrk.", "krrrrrk.", ".krrrk..", "..krk...", "...k....")
HEART_EMPTY = ("........", ".kk.kk..", "kddkddk.", "kdddddk.", "kdddddk.", ".kdddk..", "..kdk...", "...k....")
LIFE_ICON = ("..kkkk..", ".kooyyk.", "kooooook", "kkkkkkkk", "kssswks.", "ksssssk.", ".kcccck.", "........")
SHOT_FRAMES = (
    ("........", "...yy...", "..ywwy..", ".ywwwwy.", ".ywwwwy.", "..ywwy..", "...yy...", "........"),
    ("...o....", ".o.yy.o.", "..ywwy..", "oywwwwyo", ".ywwwwy.", "..ywwy..", ".o.yy.o.", "....o..."),
)

DUST_FRAMES = (
    ("........", "........", "...ww...", "..wggw..", "..wggw..", "...ww...", "........", "........"),
    ("........", ".w....w.", "........", "...g....", "....g...", "........", ".g....w.", "........"),
)
STAR_FRAMES = (
    ("...w....", "...y....", "..yyy...", "wyywyyw.", "..yyy...", "...y....", "...w....", "........"),
    ("........", "........", "...y....", "..ywy...", "...y....", "........", "........", "........"),
)
BOOM_FRAMES = (
    ("........", "..y..y..", "...yy...", ".yywwyy.", ".yywwyy.", "...yy...", "..y..y..", "........"),
    (".o..o.o.", "..oyyo..", "oyywwyyo", ".ywwwwy.", ".ywwwwy.", "oyywwyyo", "..oyyo..", ".o.o..o."),
    ("r..o...r", ".o.r..o.", "..o..o..", "r..dd..r", "...dd...", "..o..o..", ".o..r.o.", "r...o..r"),
)
FLAME_FRAMES = (
    ("........", "...o....", "..oyo...", ".oyyyo..", ".oywyo..", "..oyo...", "...o....", "........"),
    ("........", "........", "...r....", "..ror...", "..roy...", "...r....", "........", "........"),
)
CHIP_FRAME = ("........", ".vk.....", ".kv..o..", "......k.", "..o.....", "....vk..", "....kv..", "........")

MAILBOX = (
    "................",
    "...........kkk..",
    "...........krrk.",
    "...........krrrk",
    "...kkkkkkk.krrk.",
    "..kbbbbbbbkkkk..",
    ".kbccbbbbbbbk...",
    ".kbcbbbbbbbbk...",
    ".kbbbbbbbbbbbk..",
    ".kbbkkkkkkkbbk..",
    ".kbbkyyyyykbbk..",
    ".kbbkkkkkkkbbk..",
    ".kbbbbbbbbbbbk..",
    ".kbbbbbybbbbbk..",
    ".kbbbbyyybbbbk..",
    ".kbbbbbbbbbbbk..",
    ".kbbbbbbbbbbbk..",
    ".kddddddddddddk.",
    ".kkkkkkkkkkkkkk.",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    "......kglk......",
    ".....kkglkk.....",
    "....kllllllk....",
    "....kkkkkkkk....",
)

POLE = tuple("......kgk......." for _ in range(22)) + (".....kkgkk......", "....kllllk......", "....kkkkkk......")
FLAG_DOWN = (
    "......kyk.......",
    "......kgk.......",
    "......kgk.......",
    "......kgk.......",
    "......kgk.......",
    "......kgkkk.....",
    "......kgklk.....",
)
FLAG_UP_A = (
    "......kyk.......",
    "......kgkkkkkk..",
    "......kgeeeeeek.",
    "......kgeewweeek",
    "......kgeeeeeek.",
    "......kgkkkkkk..",
    "......kgk.......",
)
FLAG_UP_B = (
    "......kyk.......",
    "......kgkkkkk...",
    "......kgeeeeekk.",
    "......kgeewweeek",
    "......kgeeeeekk.",
    "......kgkkkkk...",
    "......kgk.......",
)
FLAG_FRAMES = tuple(flag + POLE[: 32 - len(flag) - 3] + POLE[-3:] for flag in (FLAG_DOWN, FLAG_UP_A, FLAG_UP_B))

IRONMAW_TOP = (
    "................................",
    "......kkk..............kkk......",
    ".....kgggk............kgggk.....",
    ".....kglgk............kglgk.....",
    "......klk..kkkkkkkkkk..klk......",
    "......klkkkggggggggggkkklk......",
    ".....kkggggggggggggggggggkk.....",
    "....kgggwwgggggggggggggwwggk....",
    "...kggwwgggggggggggggggggwggk...",
    "...kgwgggkkkkggggggkkkkgggggk...",
    "..kggggkkrrrrkggggkrrrrkkgggk...",
    "..kgggkrrywrrkggggkrywrrrkggk...",
    "..kgggkkrrrrkggggggkrrrrkkgggk..",
    "..kllggkkkkgggggggggkkkkggllgk..",
    "..klllgggggggggggggggggggglllk..",
    "..kllkkkkkkkkkkkkkkkkkkkkkkllk..",
    "..kllkwkwkwkwkwkwkwkwkwkwkkllk..",
    "..kllkoyoyoyoyoyoyoyoyoyoykllk..",
    "..kllkyoyoyoyoyoyoyoyoyoyokllk..",
    "..kllkkwkwkwkwkwkwkwkwkwkwkllk..",
    "..klllkkkkkkkkkkkkkkkkkkkklllk..",
    "...kllllllllllllllllllllllllk...",
)
IRONMAW_STUNNED_TOP = (
    "...........y...y...y............",
    "......kkk...y..y..y....kkk......",
    ".....kgggk..y.y.y.y...kgggk.....",
    ".....kglgk............kglgk.....",
    "......klk..kyyyyyyyyk..klk......",
    "......klkkkgoyoyoyoygkkklk......",
    ".....kkggggggggggggggggggkk.....",
    "....kgggwwgggggggggggggwwggk....",
    "...kggwwgggggggggggggggggwggk...",
    "...kgwgggkkkkggggggkkkkgggggk...",
    "..kggggkkwkwkkggggkkwkwkkgggk...",
    "..kgggkkkwkkkggggggkkwkkkkggk...",
    "..kgggkkwkwkkggggggkwkwkkkgggk..",
    "..kllggkkkkgggggggggkkkkggllgk..",
    "..klllgggggggggggggggggggglllk..",
    "..kllkkkkkkkkkkkkkkkkkkkkkkllk..",
    "..kllkkwkwkwkwkwkwkwkwkwkwkllk..",
    "..kllkkkkkkkkkkkkkkkkkkkkkkllk..",
    "..kllkyoyoyoyoyoyoyoyoyoyokllk..",
    "..kllkkwkwkwkwkwkwkwkwkwkwkllk..",
    "..klllkkkkkkkkkkkkkkkkkkkklllk..",
    "...kllllllllllllllllllllllllk...",
)
IRONMAW_LEGS_A = (
    "....kkllllllllllllllllllllkk....",
    "...kgkkkkkkkkkkkkkkkkkkkkkkgk...",
    "..kggk...kllk.....kllk....kggk..",
    "..kgk....kllk.....kllk.....kgk..",
    "..kk....kkllkk...kkllkk.....kk..",
    "........kgggggk..kgggggk........",
    ".......kgggggggkkgggggggk.......",
    ".......kkkkkkkkkkkkkkkkkk.......",
    "................................",
    "................................",
)
IRONMAW_LEGS_B = (
    "....kkllllllllllllllllllllkk....",
    "...kgkkkkkkkkkkkkkkkkkkkkkkgk...",
    "..kggk..kllk.......kllk...kggk..",
    "..kgk...kllk.......kllk....kgk..",
    "..kk...kkllkk.....kkllkk....kk..",
    ".......kgggggk...kgggggk........",
    "......kgggggggk.kgggggggk.......",
    "......kkkkkkkkk.kkkkkkkkk.......",
    "................................",
    "................................",
)
IRONMAW_FRAMES = (
    IRONMAW_TOP + IRONMAW_LEGS_A,
    IRONMAW_TOP + IRONMAW_LEGS_B,
    IRONMAW_STUNNED_TOP + IRONMAW_LEGS_A,
)

PARCEL = (
    "................",
    "................",
    "................",
    "................",
    "....rr....rr....",
    "...rppr..rppr...",
    "....rrrrrrr.....",
    "..kkkkkrrkkkkkk.",
    "..koooowwoooonk.",
    "..kwwwwwwwwwwwk.",
    "..knnnnwwnnnnnk.",
    "..knnnnwwnnnnnk.",
    "..knnnnwwnnnnnk.",
    "..kkkkkkkkkkkkk.",
    "................",
    "................",
)
CLOCK_FACE = (
    "..kkkwwwwwwkkk..",
    "..kwwwwwkwwwwk..",
    ".kwwwwwwkwwwwwk.",
    ".kwwwwwwkwwwwwk.",
    ".kwwwwwkkwwwwwk.",
    ".kwwwwkwwwwwwwk.",
    ".kwwwkwwwwwwwwk.",
    "..kwwwwwwwwwwk..",
    "...kkkkkkkkkk...",
)
ALARM_FRAMES = (
    (
        "................",
        "................",
        "..kk........kk..",
        ".kyyk......kyyk.",
        ".kyyykkkkkkyyyk.",
        *CLOCK_FACE,
        "...kk......kk...",
        "................",
    ),
    (
        "y.kk........kk.y",
        ".kyyk......kyyk.",
        "ykyyykkkkkkyyyky",
        "y.kk........kk.y",
        *CLOCK_FACE,
        "...kk......kk...",
        "..y..........y..",
        "................",
    ),
)
LETTER = ("........", "kkkkkkkk", "kwwwwwwk", "kgwwwwgk", "kwgwwgwk", "kwwggwwk", "kkkkkkkk", "........")
PIP_PROMISE = HEAD + TORSO_PROMISE + LEGS_STAND
ODD_HAIR = (
    "....kkk.........",
    "...kwwgk.kkkk...",
    "...kwggkkwwwwk..",
    "....kkwwwwwwwwk.",
    "...kwwwwwgsssssk",
    "...kwwwwgssggggk",
)
ODD_EYES = "...kwwwgssgkwgsk"
ODD_EYES_DOWN = "...kwwwgssgkkgsk"
ODD_EYES_GLAD = "...kwwwgssgsskgk"
ODD_FACE = (
    "...kwwgssggggpkk",
    "....kwgssskksk..",
    ".....kkgsssssk..",
)
ODD_FACE_SAD = (
    "...kwwgssggggskk",
    "....kwgssskssk..",
    ".....kkgsssssk..",
)
ODD_FACE_GLAD = (
    "...kwwgssggggppk",
    "....kwgskssksk..",
    ".....kkgsssssk..",
)
ODD_BODY = (
    ".....kpwwwwpk...",
    "....kppvwwvppk..",
    "...kpppppppsssk.",
    "....knnnnnnnnk..",
    "...knnnnnnnnnnk.",
    "....kkk...kkk...",
)
ODD_REACH = (
    ".....kpwwwwpk...",
    "....kppvwwvppkss",
    "...kppppppppppkk",
    "....knnnnnnnnk..",
    "...knnnnnnnnnnk.",
    "....kkk...kkk...",
)
ODD_FRAMES = (
    ODD_HAIR + (ODD_EYES,) + ODD_FACE + ODD_BODY,
    ODD_HAIR + (ODD_EYES_DOWN,) + ODD_FACE_SAD + ODD_BODY,
    ODD_HAIR + (ODD_EYES_GLAD,) + ODD_FACE_GLAD + ODD_BODY,
    ODD_HAIR + (ODD_EYES,) + ODD_FACE + ODD_REACH,
)
BOX_LID = (
    "..kkkkkkkkkkkk..",
    "..knnnnnnnnnnk..",
    "..knrrrryrrrnk..",
    "..knrrryyyrrnk..",
)
BOX_BODY = (
    "..knrrryryrrnk..",
    "..knrrrrrrrrnk..",
    "..kkkkkkgkkkkk..",
    ".kyyyyyyyyyyyyk.",
    ".knnnnnnnnnnnnk.",
    ".knnnyyyyyynnnkk",
    ".knnnyykyyynnnky",
    ".knnnyyyyyynnnkk",
    ".knnnnnnnnnnnnk.",
    ".kyyyyyyyyyyyyk.",
    ".kkkkkkkkkkkkkk.",
)
MUSIC_BOX_FRAMES = (
    BOX_LID + ("..knrccyyyyrnk..",) + BOX_BODY,
    BOX_LID + ("..knrryyyyccnk..",) + BOX_BODY,
)
NOTE_FRAMES = (
    ("...kk...", "...kyk..", "...kyyk.", "...ky.k.", ".kkky...", "kyyyk...", "kyyk....", ".kk....."),
    ("..kkkkk.", "..kyyyyk", "..ky..yk", "..ky..yk", "kkky.kyk", "kyyykyyk", "kyykyyk.", ".kk..k.."),
)
TEACUP = ("........", "........", "kkkkkk..", "kwwwwkkk", "kwppwk.k", "kwwwwkkk", ".kwwk...", "kkkkkkk.")
CARD = ("........", ".kkkkkk.", ".kwwwwk.", ".kprpwk.", ".kwpwwk.", ".kwwwwk.", ".kkkkkk.", "........")
TEAPOT = (
    "................",
    "................",
    "................",
    "......kkk.......",
    ".....kyyyk......",
    "....kkkkkkk.....",
    "...kwwwwwwwk....",
    "..kwwppwwppwk.kk",
    "kkkwppppppppwkwk",
    "k.kwwppwwppwwkwk",
    "k.kwwwwwwwwwwkk.",
    "kkkwwwwwwwwwwk..",
    "...kwwwwwwwwk...",
    "....kkkkkkkk....",
    "................",
    "................",
)
NINETY = (
    "..kkkk...kkkk...",
    ".krrrrk.krrrrk..",
    "krrkkrrkrrkkrrk.",
    "krk..krkrk..krk.",
    "krrkkrrkrk..krk.",
    ".krrrrrkrk..krk.",
    "..kkkrrkrk..krk.",
    ".kk.krrkrrkkrrk.",
    ".krrrrk.krrrrk..",
    "..kkkk...kkkk...",
)
