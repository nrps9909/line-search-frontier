"""Exact mean/worst-case trade-offs for bounded discrete line search."""
from fractions import Fraction
from itertools import accumulate
from typing import NamedTuple


class Result(NamedTuple):
    total: int
    worst: Fraction
    path: str

    @property
    def mean(self):
        return Fraction(self.total, len(self.path))


class WeightedResult(NamedTuple):
    total: int
    worst: Fraction
    path: str
    mass: int

    @property
    def mean(self):
        return Fraction(self.total, self.mass)


def weights_for(n, weights):
    """Site masses in order -1, -2, ..., -n, +1, +2, ..., +n."""
    if type(n) is not int or n < 1:
        raise ValueError('Positive integer radius required')
    if weights is None:
        return (1,) * (2 * n)
    weights = tuple(weights)
    if (len(weights) != 2 * n or any(type(w) is not int or w < 0 for w in weights)
            or not any(weights)):
        raise ValueError('Expected 2n nonnegative integer masses with positive sum')
    return weights


def evaluate(path, *, weights=None):
    """An L or R discovers the next point on that side, crossing old ground as needed."""
    masses = weights_for(len(path) // 2, weights)
    pos = elapsed = total = 0
    radii = {'L': 0, 'R': 0}
    worst = Fraction(0)
    for side in path:
        if side not in radii:
            raise ValueError('Expected L or R')
        radii[side] += 1
        target = radii[side] * (-1 if side == 'L' else 1)
        elapsed += abs(target - pos)
        index = radii[side] - 1 + (len(path) // 2 if side == 'R' else 0)
        if radii[side] > len(path) // 2:
            raise ValueError('Unbalanced path')
        total += elapsed * masses[index]
        worst = max(worst, Fraction(elapsed, abs(target)))
        pos = target
    if not path or radii['L'] != radii['R']:
        raise ValueError('Both sides must reach the same positive radius')
    if weights is None:
        return Result(total, worst, path)
    return WeightedResult(total, worst, path, sum(masses))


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


def optimize(n, bound, *, strict=False, weights=None):
    """Minimize expected arrival subject to the cap at every site, even zero-mass sites."""
    masses = weights_for(n, weights)
    if weights is not None:
        weights = masses  # Also support one-shot iterables.
    p, q = bound.numerator, bound.denominator
    # Each deadline is integral. Subtract one before division for a strict cap.
    deadlines = [(d * p - int(strict)) // q for d in range(1, n + 1)]
    prefix = list(accumulate(masses, initial=0))
    symmetric = masses[:n] == masses[n:]
    # Layer number k gives l+r. Group by (left radius, current side).
    # Charge each step to all undiscovered sites, including the next discovery.
    # Thus each site's mass pays exactly for its eventual arrival time.
    # Store elapsed time -> (cost already charged, witness).
    layer = {(0, 'R'): {0: (0, '')}}
    for k in range(2 * n):
        following = {}
        for (left, last), entries in layer.items():
            right = k - left
            remaining = (prefix[n] - prefix[left]) + (prefix[-1] - prefix[n + right])
            # Build the two possible transitions once per interval. Reject
            # a move if even turning back immediately afterwards would miss
            # the deadline on the other side.
            moves = []
            for side, radius, other in [('L', left, right), ('R', right, left)]:
                if radius == n or (k == 0 and symmetric and side == 'R'):
                    continue
                travel = 1 if last == side else k + 1
                limit = deadlines[radius]
                if other < n:
                    limit = min(limit, deadlines[other] - (k + 2))
                moves.append((side, travel, limit, travel * remaining))
            best = None
            for time, (cost, path) in sorted(entries.items()):
                # An earlier prefix can replay any feasible suffix at the same
                # extra cost. Keep ties while mass remains to preserve witnesses.
                if best is not None and (cost > best or (remaining == 0 and cost == best)):
                    continue
                best = cost
                for side, travel, limit, charge in moves:
                    arrival = time + travel
                    if arrival > limit:
                        continue
                    key = (left + (side == 'L'), side)
                    group = following.setdefault(key, {})
                    item = (cost + charge, path + side)
                    if arrival not in group or item < group[arrival]:
                        group[arrival] = item
        if not following:
            return None
        layer = following
    total, path = min(item for group in layer.values() for item in group.values())
    result = evaluate(path, weights=weights)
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
