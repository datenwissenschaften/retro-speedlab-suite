Rows = tuple[str, ...]

TAM_HEAD = (
    "..kkkk..",
    ".krrrok.",
    "krrrrrok",
    "kooooook",
    "ksbbkbbk",
    "kssssssk",
)
TAM_STAND = (*TAM_HEAD, ".kwwwwk.", "kcwwwwgk", "kcwwwwak", ".kcckgak", ".kckckwk", ".kk.kk..")
TAM_STRIDE = (*TAM_HEAD, ".kwwwwk.", "kcwwwwgk", "kcwwwwak", ".kcckgak", "kck..kwk", "kk...kk.")
TAM_PASS = (*TAM_HEAD, ".kwwwwk.", "kcwwwwgk", "kcwwwwak", ".kcckgak", "..kckgwk", "..kkkkk.")
TAM_FALL = (
    "k.kkkk.k",
    "kkrrrokk",
    "krrrrrok",
    "kooooook",
    "ksbbkbbk",
    "kssssssk",
    ".kwwwwk.",
    ".kwwwwk.",
    ".kcwwgk.",
    "..kcgak.",
    "..kcgak.",
    "...kwk..",
)
TAM_DIVE = (
    "..kkkk..",
    ".krrrok.",
    "krrrrrok",
    "kooooook",
    "kbbkbbkk",
    ".kwwwwk.",
    ".kcwwgk.",
    "..kcgak.",
    "..kcgak.",
    "...kwk..",
    "...kwk..",
    "....w...",
)
TAM_FIRE = (
    "..kkkk..",
    ".krrrok.",
    "krrrrrok",
    "kooooook",
    "ksbbkbbk",
    "kssssssk",
    "kkwwwwkk",
    "kcwwwwck",
    ".kwwwgak",
    ".kcgggak",
    "..kgwgk.",
    "..kwywk.",
)
TAM_HURT = tuple(row.replace("w", "r").replace("s", "w") for row in TAM_FALL)
TAM_FRAMES = (TAM_STAND, TAM_STRIDE, TAM_PASS, TAM_FALL, TAM_DIVE, TAM_FIRE, TAM_HURT)

PUFF_A = (
    "...kkkkkk...",
    "..kvvwvvvk..",
    ".kvwvvvvwvk.",
    "kvvvvvvvvvvk",
    "kvvvwvvvvwvk",
    "kkuuuuuuuukk",
    ".kuyuuuuyuk.",
    "..kkkkkkkk..",
    "...b.b..b.b.",
    "..b..b..b...",
    "...b...b..b.",
    "..b...b.....",
)
PUFF_B = (
    *PUFF_A[:8],
    "..b.b..b.b..",
    "...b..b..b..",
    "..b...b.b...",
    "....b.....b.",
)
GRUB_A = (
    "............",
    "............",
    "............",
    "......kkkk..",
    "..kkkkmmmmk.",
    ".kmmkmmmwkmk",
    "kmmmmmmmkkmk",
    "kpmmpmmpmmmk",
    "kpppppppppk.",
    ".kkkkkkkkkk.",
    ".k.k.k.k.k..",
    "............",
)
GRUB_B = (*GRUB_A[:10], "..k.k.k.k.k.", "............")
SNAPPER_A = (
    "............",
    "..w...w...w.",
    ".kwk.kwk.kwk",
    ".kwk.kwk.kwk",
    "krrrrrrrrrrk",
    "krorrorrorrk",
    "krrrrrrrrrrk",
    "kokkkkkkkywk",
    "kooooooookkk",
    ".kkkkkkkkkk.",
    ".k.k...k..k.",
    "k...k...k...",
)
SNAPPER_B = (*SNAPPER_A[:10], "..k.k..k.k..", ".k...k...k..")
FLIT_A = (
    "k..........k",
    "kt........tk",
    "ktt......ttk",
    "kttt.kk.tttk",
    ".kttkbbkttk.",
    "..kkkbbkkk..",
    "....kwwk....",
    "....kkkk....",
    ".....kk.....",
    "............",
    "............",
    "............",
)
FLIT_B = (
    "............",
    "............",
    "............",
    ".....kk.....",
    "....kbbk....",
    ".kkkkbbkkkk.",
    "kttttwwttttk",
    "ktttkkkkkttk",
    "ktt..kk...tk",
    "kt........tk",
    "k..........k",
    "............",
)
SPITTER_A = (
    "kkkk........",
    "kggkkkkk....",
    "kgkoooook...",
    "kgkoyyyook..",
    "kgkoykkyok..",
    "kgkoykrkok..",
    "kgkoykkyok..",
    "kgkoyyyook..",
    "kgkoooook...",
    "kggkkkkk....",
    "kkkk........",
    "............",
)
SPITTER_B = tuple(row.replace("kkyo", "kryo").replace("ykrk", "rrrk") for row in SPITTER_A)
BLOCK = (
    ".kkkkkkkkkk.",
    "kwwwwwwwwwak",
    "kwaawwwwwaak",
    "kwwwkwwkwwak",
    "kwwwwwwwwwak",
    "kawwwaawwwak",
    "kwwwwwwwwaak",
    "kaawwwwwwaak",
    "kaaaaaaaaaak",
    ".kkkkkkkkkk.",
)
GLOB = (
    ".ww.",
    "wwwa",
    "wwwa",
    "wwaa",
    ".wa.",
    ".a..",
    ".a..",
)
PELLET = (
    ".yy.",
    "yoor",
    "yorr",
    ".rr.",
)

ROCK_A = (
    "aaagaaag",
    "agguaggu",
    "agguaggu",
    "guuuguuu",
    "aaaaagaa",
    "aggggugg",
    "aggggugg",
    "guuuuuuu",
)
ROCK_B = (
    "aagaaaag",
    "aguagggu",
    "aguagggu",
    "uuuguuuu",
    "agaaaaga",
    "aguggggu",
    "aguggggu",
    "uuuuuuuu",
)
ROCK_DEEP = (
    "uuukuuuu",
    "uguuuuku",
    "uuuuuuuu",
    "kuuuguuu",
    "uuuuuuuk",
    "uukuuuuu",
    "uuuuuguu",
    "uguuuuuu",
)
SPIKES = (
    "..w...w.",
    "..w...w.",
    ".wwa.wwa",
    ".wwa.wwa",
    "wwaawwaa",
    "gggggggg",
    "guguuguu",
    "uuuuuuuu",
)
SLAG_A = (
    "..oyyo..",
    "oyoooyyo",
    "oooooooo",
    "oorooooo",
    "oooooroo",
    "rooooooo",
    "ooooorro",
    "rroooooo",
)
SLAG_B = (
    "yo....oy",
    "oyyooyoo",
    "oooooooo",
    "oooooroo",
    "orrooooo",
    "ooooooro",
    "rooooooo",
    "oorroooo",
)
CRUMBLE = (
    "ssskssss",
    "sccksccc",
    "sckkcccc",
    "kkcskkkk",
    "ssskcsss",
    "cccksccc",
    "ccckkkcc",
    "kkkkkkkk",
)
LEDGE = (
    "ssssssss",
    "cscccscc",
    "cccccccc",
    "kkkkkkkk",
    ".k....k.",
    ".k....k.",
    "........",
    "........",
)
MORTAR = (
    "yyyyyyyy",
    "wwwwwwww",
    "wwawwwaw",
    "wwwwwwww",
    "awwwawww",
    "wwwwwwww",
    "aaaaaaaa",
    "kkkkkkkk",
)
LANTERN_LIT = (
    "...kk...",
    "..kggk..",
    ".kyyyyk.",
    ".kywyyk.",
    ".kyyyyk.",
    "..kggk..",
    "...kk...",
    "........",
)
LANTERN_DARK = tuple(row.replace("y", "u").replace("w", "g") for row in LANTERN_LIT)
HEART = (
    ".kk.kk..",
    "krrkrok.",
    "krrrrrk.",
    "krrrrrk.",
    ".krrrk..",
    "..krk...",
    "...k....",
    "........",
)
HEART_EMPTY = tuple(row.replace("r", "u").replace("o", "u") for row in HEART)
PIP = (
    "kkkk....",
    "kyyk....",
    "kwak....",
    "kwak....",
    "kwak....",
    "kaak....",
    "kkkk....",
    "........",
)
PIP_EMPTY = tuple(row.replace("w", "u").replace("a", "u").replace("y", "u") for row in PIP)
SKULL = (
    ".kkkkk..",
    "kwwwwwk.",
    "kwkwkwk.",
    "kwwwwwk.",
    ".kwkwk..",
    ".kkkkk..",
    "........",
    "........",
)
