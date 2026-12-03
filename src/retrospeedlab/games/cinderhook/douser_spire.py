from retrospeedlab.games.cinderhook.terrain import course, gap, ring, roof

DOUSER_SPIRE = course(
    "DOUSER SPIRE",
    "FLING INTO IT FAST. SLOW TOUCHES BOUNCE",
    (
        roof(7, 21, ring(4, 9)),
        gap(18, ring(3, 6), ring(9, 4), ring(15, 6)),
        roof(7, 21, ring(3, 9)),
    ),
)
