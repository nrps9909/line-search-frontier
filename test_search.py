"""Independent exhaustive oracle using unit steps, without the DP recurrence."""
from fractions import Fraction
from itertools import combinations
import unittest
import csv
from pathlib import Path

from search import doubling, evaluate, frontier, optimize


def arrivals(path):
    pos = 0
    seen = {0}
    times = {}
    t = 0
    for letter in path:
        direction = 1 if letter == 'R' else -1
        while pos in seen:
            pos += direction
            t += 1
        times[pos] = t
        seen.add(pos)
    return times


def walk(path):
    times = arrivals(path)
    return sum(times.values()), max(Fraction(t, abs(x)) for x, t in times.items())


class LineTests(unittest.TestCase):
    def test_all_small_frontiers(self):
        for n in range(1, 9):
            by_ratio = {}
            for left in combinations(range(2 * n), n):
                path = ''.join('L' if i in left else 'R' for i in range(2 * n))
                cost, ratio = walk(path)
                self.assertEqual((cost, ratio), evaluate(path)[:2])
                by_ratio[ratio] = min(cost, by_ratio.get(ratio, cost))
            best = float('inf')
            expected = []
            for ratio, cost in sorted(by_ratio.items()):
                if cost < best:
                    best = cost
                    expected.append((cost, ratio))
            points = list(frontier(n))
            self.assertEqual([r[:2] for r in points], expected[::-1])
            for result in points:
                self.assertEqual(result[:2], walk(result.path))
                self.assertEqual(result.total, optimize(n, result.worst).total)
            self.assertIsNone(optimize(n, points[-1].worst, strict=True))

    def test_published_witnesses(self):
        with Path(__file__).with_name('results.csv').open() as f:
            for row in csv.DictReader(f):
                n = int(row['n'])
                path = row['discovery_order']
                self.assertEqual((path.count('L'), path.count('R')), (n, n))
                total, worst = walk(path)
                self.assertEqual(Fraction(total, 2*n), Fraction(row['mean_steps']))
                self.assertEqual(worst, Fraction(row['worst_ratio']))

    def test_known_paths(self):
        self.assertEqual(evaluate('RL')[:2], (4, 3))
        self.assertEqual(evaluate('RRLL')[:2], (14, 5))
        self.assertEqual(doubling(4).path, 'RLLRRRLL')
        self.assertEqual(doubling(4).worst, Fraction(17, 3))
        self.assertEqual(evaluate('RLLR')[:2], evaluate('LRRL')[:2])

    def test_doubling_bound(self):
        self.assertLess(doubling(4096).worst, 9)
        self.assertGreater(doubling(4096).worst, Fraction(899, 100))

    def test_invalid_inputs(self):
        for path in ('', 'RRL', 'LXR'):
            with self.assertRaises(ValueError):
                evaluate(path)
        with self.assertRaises(ValueError):
            optimize(0, 3)
        with self.assertRaises(ValueError):
            doubling(0)


if __name__ == '__main__':
    unittest.main()
