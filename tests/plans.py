"""Plans used by the simulator tests."""
from sparring.types import Plan
from sparring.yard import A_MAIN, A_SITE, A_SPAWN, B_MAIN, B_SITE, HOMES, MID


def _routes(main, hit, fifth):
    r = {s: ((0.0, A_SPAWN), (main, A_MAIN), (hit, A_SITE)) for s in range(5, 9)}
    r[9] = fifth
    return r


_CASTS = ((14.0, 5, "smoke", A_SITE), (14.0, 6, "flash", A_SITE))
DIRECT = Plan(_routes(14.0, 16.0, ((0.0, A_SPAWN), (8.0, MID))), _CASTS, "A")
FAKE = Plan(_routes(14.0, 16.0, ((0.0, A_SPAWN), (6.0, B_MAIN))), ((8.0, 9, "flash", B_SITE),) + _CASTS, "A")
OWN = [HOMES, (A_SITE, A_SITE, B_SITE, B_SITE, B_SITE), HOMES]
LEAGUE = [HOMES]
