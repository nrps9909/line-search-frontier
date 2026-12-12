"""Exact mean/worst-case trade-offs for bounded discrete line search."""
from fractions import Fraction
from typing import NamedTuple


class Result(NamedTuple):
    total: int
    worst: Fraction
    path: str

    @property
    def mean(self):
        return Fraction(self.total, len(self.path))


def evaluate(path):
    """An L or R discovers the next point on that side, crossing old ground as needed."""
    pos = elapsed = total = 0
    radii = {'L': 0, 'R': 0}
    worst = Fraction(0)
    for side in path:
        if side not in radii:
            raise ValueError('Expected L or R')
        radii[side] += 1
        target = radii[side] * (-1 if side == 'L' else 1)
        elapsed += abs(target - pos)
        total += elapsed
        worst = max(worst, Fraction(elapsed, abs(target)))
        pos = target
    if not path or radii['L'] != radii['R']:
        raise ValueError('Both sides must reach the same positive radius')
    return Result(total, worst, path)


def doubling(n):
    return geometric(n, 1, 20)


def geometric(n, start, tenths):
    """Alternate sides, growing the last excursion by tenths/10 and rounding up."""
    if n < 1 or start < 1 or tenths <= 10:
        raise ValueError('Positive radii and growth factor above one required')
    path = ''
    side, extent = 'R', start
    while len(path) < 2 * n:
        path += side * (min(extent, n) - path.count(side))
        side = 'L' if side == 'R' else 'R'
        extent = (extent * tenths + 9) // 10
    return evaluate(path)


def optimize(n, bound, *, strict=False):
    """Minimize the sum of discovery times with worst ratio <= bound (or < if strict)."""
    if n < 1:
        raise ValueError('Positive radius required')
    p, q = bound.numerator, bound.denominator
    # Layer number k gives l+r. Group by (left radius, current side).
    # Within each group store elapsed time -> (sum of arrivals, witness).
    layer = {(0, 'R'): {0: (0, '')}}
    for k in range(2 * n):
        following = {}
        for (left, last), entries in layer.items():
            best = None
            for time, (cost, path) in sorted(entries.items()):
                if best is not None and cost >= best:
                    continue  # An earlier and no more costly prefix dominates.
                best = cost
                for side, radius in [('L', left), ('R', k - left)]:
                    if radius == n:
                        continue
                    arrival = time + (1 if last == side else k + 1)
                    if arrival * q + int(strict) > p * (radius + 1):
                        continue
                    key = (left + (side == 'L'), side)
                    group = following.setdefault(key, {})
                    item = (cost + arrival, path + side)
                    if arrival not in group or item < group[arrival]:
                        group[arrival] = item
        if not following:
            return None
        layer = following
    total, path = min(item for group in layer.values() for item in group.values())
    result = evaluate(path)
    assert result.total == total
    return result


def frontier(n):
    """All distinct nondominated (mean, worst) points, in descending worst ratio."""
    candidate = optimize(n, 2 * n + 1)
    while candidate is not None:
        following = optimize(n, candidate.worst, strict=True)
        if following is None or following.total > candidate.total:
            yield candidate
        candidate = following
