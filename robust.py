"""Exact two-scenario minimax regret for bounded discrete line search."""
from fractions import Fraction
from typing import NamedTuple

from search import evaluate, optimize, weights_for


class Point(NamedTuple):
    path: str
    a: Fraction
    b: Fraction

    @property
    def slope(self):
        return self.a - self.b

    def value(self, alpha):
        return self.b + alpha * self.slope


class Certificate(NamedTuple):
    first: str
    second: str
    probability_first: Fraction
    adversary_a: Fraction
    regret: Fraction
    optimum_a: Fraction
    optimum_b: Fraction

    def mean(self, weights):
        weights = tuple(weights)
        x = evaluate(self.first, weights=weights).mean
        y = evaluate(self.second, weights=weights).mean
        return self.probability_first * x + (1 - self.probability_first) * y


def blend(a, b, alpha):
    """Integer masses proportional to alpha * P_a + (1 - alpha) * P_b."""
    left = alpha.numerator * sum(b)
    right = (alpha.denominator - alpha.numerator) * sum(a)
    return tuple(left * x + right * y for x, y in zip(a, b))


def minimax(n, bound, a, b):
    """Minimize worst expected excess steps over the two prior-specific optima.

    The adversary chooses a scenario before seeing the random draw. Every
    schedule in the support must separately satisfy the pointwise travel cap.
    """
    a, b = weights_for(n, a), weights_for(n, b)
    best_a = optimize(n, bound, weights=a)
    if best_a is None:
        return None
    best_b = optimize(n, bound, weights=b)

    def point(path):
        return Point(path, evaluate(path, weights=a).mean - best_a.mean,
                     evaluate(path, weights=b).mean - best_b.mean)

    def pure(p, alpha):
        return Certificate(p.path, p.path, Fraction(1), alpha, p.a,
                           best_a.mean, best_b.mean)

    # A path is a line in alpha (probability of scenario A). The minimum
    # envelope of all lines is a lower bound on achievable worst regret.
    up, down = point(best_b.path), point(best_a.path)
    if up.slope == 0:
        return pure(up, Fraction(0))
    if down.slope == 0:
        return pure(down, Fraction(1))
    while True:
        alpha = (down.b - up.b) / (up.slope - down.slope)
        optimum = optimize(n, bound, weights=blend(a, b, alpha))
        p = point(optimum.path)
        if p.value(alpha) == up.value(alpha):
            # The oracle certifies this intersection. Mix to equalize regret.
            prob = -down.slope / (up.slope - down.slope)
            return Certificate(up.path, down.path, prob, alpha, p.value(alpha),
                               best_a.mean, best_b.mean)
        if p.slope == 0:
            return pure(p, alpha)
        if p.slope > 0:
            up = p
        else:
            down = p
