Rows = tuple[str, ...]

PIPE_TOPS = (2, 5, 1, 4, 0)
PIPE_WIDTH = 3
SIZE = 16


def organ_pipes() -> Rows:
    rows: list[str] = []
    for y in range(SIZE):
        row = ""
        for top in PIPE_TOPS:
            if y < top:
                row += "..."
            elif y == top:
                row += "kkk"
            elif y == top + 2:
                row += "kkk"
            else:
                row += "kyo"
        rows.append(row + "k")
    return tuple(rows)


SHELF = (
    "kkkkkkkkkkkkkkkk",
    "kbbbbbbbbbbbbbbk",
    "kbkkkkkkkkkkkkbk",
    "kbkyykkcckkrrkbk",
    "kbkyykkcckkrrkbk",
    "kbbbbbbbbbbbbbbk",
    "kbkkkkkkkkkkkkbk",
    "kbkwwkkkpppkkkbk",
    "kbkwwkkkpppkykbk",
    "kbbbbbbbbbbbbbbk",
    "kbkkkkkkkkkkkkbk",
    "kbkkggkyykkfwkbk",
    "kbkkggkyykkfwkbk",
    "kbbbbbbbbbbbbbbk",
    "kkbkkkkkkkkkkbkk",
    "kkkkkkkkkkkkkkkk",
)
STATUE = (
    "................",
    "......kkkk......",
    ".....kwwwwk.....",
    "....kwwfwwwk....",
    "....kwkwwkwk....",
    "....kwwwwwfk....",
    ".....kwwwfk.....",
    "......kwfk......",
    "....kkwwwwkk....",
    "...kwwwwwwffk...",
    "...kkkkkkkkkk...",
    "....kffffffk....",
    "....kfwwwwfk....",
    "....kffffffk....",
    "...kkkkkkkkkk...",
    "...kssssssssk...",
)
LOCKERS = (
    "kkkkkkkkkkkkkkkk",
    "kfssssskfsssssfk",
    "ksssssskssssssdk",
    "kssyssskssyssddk",
    "ksssssskssssssdk",
    "kkkkkkkkkkkkkkkk",
    "kfssssskfsssssfk",
    "ksssssskssssssdk",
    "kssyssskssyssddk",
    "ksssssskssssssdk",
    "kkkkkkkkkkkkkkkk",
    "kfssssskfsssssfk",
    "ksssssskssssssdk",
    "kssyssskssyssddk",
    "kddddddddddddddk",
    "kkkkkkkkkkkkkkkk",
)
CRATE = (
    "kkkkkkkkkkkkkkkk",
    "kooooooooooooook",
    "kobbbbbbbbbbbbok",
    "kobbbbbbbbbbbbok",
    "kkkkkkkkkkkkkkkk",
    "kobbbbbbbbbbbbok",
    "kobbbbkwwkbbbbok",
    "kobbbbkwwkbbbbok",
    "kkkkkkkkkkkkkkkk",
    "kobbbbbbbbbbbbok",
    "kobbbbbbbbbbbbok",
    "kkkkkkkkkkkkkkkk",
    "kobbbbbbbbbbbbok",
    "kobbbbbbbbbbbbok",
    "kooooooooooooook",
    "kkkkkkkkkkkkkkkk",
)
BOOKS = (
    "kkkkkkkkkkkkkkkk",
    "kbbbbbbbbbbbbbbk",
    "kbrrtyyvgcrpwtbk",
    "kbrrtyyvgcrpwtbk",
    "kbrrtyyvgcrpwtbk",
    "kbbbbbbbbbbbbbbk",
    "kbtvvgyrrwcctybk",
    "kbtvvgyrrwcctybk",
    "kbtvvgyrrwcctybk",
    "kbbbbbbbbbbbbbbk",
    "kbcyrrgtvvpwgrbk",
    "kbcyrrgtvvpwgrbk",
    "kbcyrrgtvvpwgrbk",
    "kbbbbbbbbbbbbbbk",
    "kkbkkkkkkkkkkbkk",
    "kkkkkkkkkkkkkkkk",
)
PIPES = organ_pipes()
CASE = (
    "kkkkkkkkkkkkkkkk",
    "ktttttttttttttck",
    "ktcttttttttttttk",
    "kttcttttttttttwk",
    "kttttttyyttttttk",
    "ktttttyyyytttttk",
    "kttttttyytttttck",
    "ktttttttttttttck",
    "kkkkkkkkkkkkkkkk",
    "kbbbbbbbbbbbbbbk",
    "kbooooooooooobbk",
    "kbbbbbbbbbbbbbbk",
    "kbkkkkkkkkkkkkbk",
    "kbk..........kbk",
    "kbk..........kbk",
    "kkk..........kkk",
)
CURTAIN = (
    "yyyyyyyyyyyyyyyy",
    "kokkokkokkokkokk",
    "krrvrrvrrvrrvrrk",
    "krrvrrvrrvrrvrrk",
    "krrvrrvrrvrrvrrk",
    "krrvrrvrrvrrvrrk",
    "krvrrvrrvrrvrrvk",
    "krvrrvrrvrrvrrvk",
    "krvrrvrrvrrvrrvk",
    "krrvrrvrrvrrvrrk",
    "krrvrrvrrvrrvrrk",
    "krrvrrvrrvrrvrrk",
    "krvrrvrrvrrvrrvk",
    "krvrrvrrvrrvrrvk",
    "kyvrkyvrkyvrkyvk",
    "kkkkkkkkkkkkkkkk",
)
PLANT = (
    "....k......k....",
    "...kek....kek...",
    "..kegk.kk.kgek..",
    "..kegkkeekkgek..",
    ".kegggkegkggegk.",
    ".keggekeegeggek.",
    "kegggeggegeggggk",
    "keggegeggeeggegk",
    "kgegggegggggegek",
    ".kggegggegggggk.",
    ".kggggegggeggk..",
    "..kkgggggggkkk..",
    "...kbbbbbbbbk...",
    "...kobbbbbbok...",
    "....kbbbbbbk....",
    "....kkkkkkkk....",
)
RACK = (
    "kkkkkkkkkkkkkkkk",
    "kfffffffffffffk.",
    "kk.k..k..k..k.k.",
    "kvvkrrkppktttk..",
    "kvvkrrkppktttk..",
    "kvvkrrkppktttk..",
    "kvvkrrkppktttk..",
    "kvvkrrkppktttk..",
    "kvvkrrkppktttk..",
    "kvvkrrkppktttk..",
    "kvkkrkkpkkttkk..",
    "kk.kk.kk.kk.k...",
    "k.............k.",
    "k.............k.",
    "kk...........kk.",
    "kkk.........kkk.",
)
