"""Map geometry for scouting and rehearsal."""
from collections import deque
from math import hypot

from .types import UNKNOWN, GameMap


def area_of(m: GameMap, x: float, y: float) -> int:
    distance, area = min((hypot(x - cx, y - cy), i) for i, (cx, cy) in enumerate(m.centres))
    return area if distance <= m.reach_cm else UNKNOWN


def neighbours(m: GameMap) -> list[tuple[int, ...]]:
    links = [set() for _ in m.centres]
    for a, b in m.edges:
        links[a].add(b)
        links[b].add(a)
    return [tuple(sorted(row)) for row in links]


def hops(m: GameMap) -> list[list[int]]:
    links = neighbours(m)
    distances = []
    for start in range(len(links)):
        row = [99] * len(links)
        row[start] = 0
        queue = deque([start])
        while queue:
            a = queue.popleft()
            for b in links[a]:
                if row[b] == 99:
                    row[b] = row[a] + 1
                    queue.append(b)
        distances.append(row)
    return distances


def aim_area(m: GameMap, x: float, y: float, ax: float, ay: float) -> int:
    home = area_of(m, x, y)
    norm = hypot(ax, ay)
    if home == UNKNOWN or not norm:
        return home
    best, target = 0.5, home
    for area in neighbours(m)[home]:
        cx, cy = m.centres[area]
        dx, dy = cx - x, cy - y
        length = hypot(dx, dy)
        if length:
            cosine = (dx * ax + dy * ay) / (norm * length)
            if cosine > best:
                best, target = cosine, area
    return target
