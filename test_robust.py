"""Independent arrival simulation, small exhaustive games and CSV certificates."""
import csv
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import unittest

from robust import minimax
from search import doubling, evaluate, optimize
from shift import scenarios
from test_search import arrivals


def score(path, weights):
    times = arrivals(path)
    n = len(weights) // 2
    sites = list(range(-1, -n - 1, -1)) + list(range(1, n + 1))
    return F(sum(times[i] * w for i, w in zip(sites, weights)), sum(weights))


def worst(path):
    return max(F(t, abs(i)) for i, t in arrivals(path).items())


def feasible(n, cap):
    for left in combinations(range(2 * n), n):
        path = ''.join('L' if i in left else 'R' for i in range(2 * n))
        if worst(path) <= cap:
            yield path


class RobustTests(unittest.TestCase):
    def test_weighted_deadline_boundaries(self):
        # Enumerate by unit steps, including deadlines at zero-mass sites.
        paths = list(feasible(4, 100))
        ratios = {path: worst(path) for path in paths}
        for weights in [(0, 0, 0, 3, 1, 0, 0, 0), (5, 0, 2, 7, 5, 0, 2, 7)]:
            costs = {path: score(path, weights) for path in paths}
            for cap in sorted(set(ratios.values())):
                for strict in (False, True):
                    with self.subTest(weights=weights, cap=cap, strict=strict):
                        valid = [p for p, r in ratios.items()
                                 if r < cap or (not strict and r == cap)]
                        result = optimize(4, cap, strict=strict, weights=weights)
                        if not valid:
                            self.assertIsNone(result)
                            continue
                        self.assertIn(result.path, valid)
                        self.assertEqual(result.mean, min(costs[p] for p in valid))
                        self.assertEqual(result.mean, costs[result.path])

    def test_weighted_witness_ties(self):
        # Equal charged costs can hide different arrival sums while mass
        # remains. With zero remaining mass the earlier prefix wins a tie.
        for weights, path in [((2, 0, 1, 1, 2, 2), 'LRRRLL'),
                              ((0, 2, 0, 1, 0, 0), 'LLRRLR')]:
            result = optimize(3, 7, weights=weights)
            self.assertEqual(result.path, path)
            self.assertEqual(result.mean, score(path, weights))

    def test_exhaustive_games(self):
        # Directly check every pure path against the lower bound. This avoids
        # relying on the optimizer for the adversary's best response.
        for n in range(1, 9):
            sparse = tuple(int(i % 3 == 0) for i in range(2 * n))
            tilted = tuple(i*i + 2 for i in range(2 * n))
            for cap in (doubling(n).worst, F(2*n+1)):
                paths = list(feasible(n, cap))
                for a, b in [*scenarios(n).values(), (sparse, tilted)]:
                    c = minimax(n, cap, a, b)
                    self.assertIn(c.first, paths)
                    self.assertIn(c.second, paths)
                    self.assertTrue(0 <= c.adversary_a <= 1)
                    self.assertTrue(0 <= c.probability_first <= 1)
                    costs = [(score(p, a), score(p, b)) for p in paths]
                    self.assertEqual(min(x for x, y in costs), c.optimum_a)
                    self.assertEqual(min(y for x, y in costs), c.optimum_b)
                    alpha = c.adversary_a
                    lower = min(alpha * (x - c.optimum_a) + (1-alpha) * (y - c.optimum_b)
                                for x, y in costs)
                    self.assertEqual(lower, c.regret)
                    for mass, ref in [(a, c.optimum_a), (b, c.optimum_b)]:
                        p = c.probability_first
                        self.assertEqual(p * score(c.first, mass) + (1-p) * score(c.second, mass),
                                         ref + lower)

    def test_csv_certificates(self):
        with Path(__file__).with_name('shift.csv').open() as f:
            data = list(csv.DictReader(f))
        self.assertEqual(len({(r['n'], r['scenario']) for r in data}), 20)
        for row in data:
            n, cap = int(row['n']), F(row['cap'])
            self.assertEqual(cap, doubling(n).worst)
            a, b = scenarios(n)[row['scenario']]
            f, g = row['first'], row['second']
            s, t = row['specialist_a'], row['specialist_b']
            fixed = row['uniform_path']
            mirrored = fixed.translate(str.maketrans('LR', 'RL'))
            for path in (f, g, s, t, fixed, mirrored):
                self.assertEqual((path.count('L'), path.count('R')), (n, n))
                self.assertLessEqual(worst(path), cap)
            pa, pb = F(row['optimum_a']), F(row['optimum_b'])
            self.assertEqual((score(s, a), score(t, b)), (pa, pb))
            u, v = score(s, b) - pb, score(t, a) - pa
            self.assertEqual(F(row['specialist_regret']), u*v/(u+v) if u+v else 0)
            p, q = F(row['probability_first']), F(row['adversary_a'])
            self.assertTrue(0 <= p <= 1 and 0 <= q <= 1)
            regret = F(row['regret'])
            flip = []
            for label, w, ref in [('a', a, pa), ('b', b, pb)]:
                self.assertEqual(p*score(f, w) + (1-p)*score(g, w) - ref, regret)
                self.assertEqual(score(fixed, w) - ref, F(row['uniform_regret_' + label]))
                flip.append((score(fixed, w) + score(mirrored, w))/2 - ref)
            self.assertEqual(max(flip), F(row['mirror_regret']))
            # Verify the dual certificate independently of the intersection loop.
            weighted = [q*x/sum(a) + (1-q)*y/sum(b) for x, y in zip(a, b)]
            scale = q.denominator * sum(a) * sum(b)
            check = optimize(n, cap, weights=[int(z*scale) for z in weighted])
            self.assertEqual(check.mean - q*pa - (1-q)*pb, regret)

    def test_constraints_and_input(self):
        self.assertIsNone(minimax(1, 2, [1, 0], [0, 1]))
        self.assertIsNone(optimize(1, 3, strict=True, weights=(0, 1)))
        for invalid in [(0, 0), (1, -1), (1,), (1, 1.1), (True, 1)]:
            with self.assertRaises(ValueError):
                evaluate('LR', weights=invalid)
        self.assertEqual(optimize(1, 3, weights=iter([0, 4])).path, 'RL')
        c = minimax(4, 6, [1]*8, [5]*8)
        self.assertEqual(c.regret, 0)
        self.assertEqual(c.first, c.second)

    def test_scaling_and_swapping(self):
        a, b = (0, 3, 8, 1, 0, 2), (5, 2, 1, 0, 0, 0)
        c = minimax(3, 6, a, b)
        d = minimax(3, 6, b, [200 * x for x in a])
        self.assertEqual(c.regret, d.regret)
        self.assertEqual(c.mean(a), d.mean(a))
