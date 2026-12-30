"""Create controlled plan variants before running paired simulations."""
from dataclasses import replace

from .types import Plan


def compare_fake(direct: Plan, slot: int, route: tuple[tuple[float, int], ...],
                 at: float, target: int) -> dict[str, Plan]:
    """Compare route only, then add a flash without changing movement."""
    if slot not in direct.routes or not route or at < route[0][0]:
        raise ValueError("Select an existing attacker and a route starting before the flash")
    moved = replace(direct, routes={**direct.routes, slot: route})
    casts = sorted((*moved.casts, (at, slot, "flash", target)), key=lambda c: c[0])
    return {"direct": direct, "route": moved, "flash": replace(moved, casts=tuple(casts))}
