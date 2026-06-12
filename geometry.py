"""Pure geometry/physics for the sound-transmission sandbox. No tkinter here."""

import math
from dataclasses import dataclass

GOLDEN_ANGLE = math.pi * (3.0 - math.sqrt(5.0))  # ~137.5 degrees

Point = tuple[float, float]
# A wall is a segment with a thickness category: ((x1, y1), (x2, y2), "low"|"med"|"high")
Wall = tuple[Point, Point, str]


@dataclass
class Endpoint:
    x: float
    y: float
    heard: bool  # True if the observer has clear line-of-sight to this point


def sunflower_points(n: int, radius: float) -> list[Point]:
    """Phyllotaxis disk: n offsets filling a disk of the given radius, centred on (0, 0)."""
    points = []
    for i in range(n):
        r = radius * math.sqrt((i + 0.5) / n)
        theta = i * GOLDEN_ANGLE
        points.append((r * math.cos(theta), r * math.sin(theta)))
    return points


def _orient(a: Point, b: Point, c: Point) -> float:
    """Cross product of (b - a) x (c - a); sign gives orientation of a->b->c."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(p1: Point, p2: Point, p3: Point, p4: Point) -> bool:
    """True if segment p1-p2 properly crosses segment p3-p4.

    Collinear/touching-endpoint edge cases return False; that's acceptable for this sandbox.
    """
    d1 = _orient(p3, p4, p1)
    d2 = _orient(p3, p4, p2)
    d3 = _orient(p1, p2, p3)
    d4 = _orient(p1, p2, p4)
    return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0)


def simulate(
    source: Point,
    observer: Point,
    walls: list[Wall],
    points: list[Point],
    penalties: dict[str, float],
) -> list[Endpoint]:
    """Project a sound ray to each offset point, dampen by walls crossed, then test
    whether the observer has clear line-of-sight to each ray endpoint.

    `points` are offsets relative to the source (e.g. from `sunflower_points`).
    `penalties` maps a wall category to the distance (px) a ray loses by crossing it.
    """
    sx, sy = source
    endpoints = []
    for dx, dy in points:
        target = (sx + dx, sy + dy)
        full_len = math.hypot(dx, dy)
        if full_len == 0.0:
            endpoints.append(Endpoint(sx, sy, _has_los(observer, source, walls)))
            continue

        # Sum the dampening of every wall this ray crosses.
        lost = 0.0
        for w in walls:
            if segments_intersect(source, target, w[0], w[1]):
                lost += penalties.get(w[2], 0.0)
        reach = max(0.0, full_len - lost)

        ex = sx + dx / full_len * reach
        ey = sy + dy / full_len * reach
        endpoints.append(Endpoint(ex, ey, _has_los(observer, (ex, ey), walls)))
    return endpoints


def _has_los(observer: Point, point: Point, walls: list[Wall]) -> bool:
    """Clear line-of-sight iff no wall segment crosses observer->point."""
    for w in walls:
        if segments_intersect(observer, point, w[0], w[1]):
            return False
    return True
