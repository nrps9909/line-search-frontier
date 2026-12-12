"""Reproduce exact distribution-shift comparisons and policy certificates."""
import csv
from pathlib import Path

from robust import minimax
from search import doubling, evaluate, optimize


def scenarios(n):
    near = tuple(range(n, 0, -1)) * 2
    far = tuple(range(1, n + 1)) * 2
    left = (4,) * n + (1,) * n
    right = left[::-1]
    return {'near-far': (near, far), 'left-right': (left, right)}


def rows():
    for n in (4, 8, 16, 24, 32, 48, 63, 64, 65, 128):
        cap = doubling(n).worst
        fixed = optimize(n, cap).path
        for name, (a, b) in scenarios(n).items():
            c = minimax(n, cap, a, b)
            x = evaluate(fixed, weights=a).mean - c.optimum_a
            y = evaluate(fixed, weights=b).mean - c.optimum_b
            assert c.mean(a) - c.optimum_a == c.mean(b) - c.optimum_b == c.regret
            assert c.regret <= max(x, y)
            mirrored = fixed.translate(str.maketrans('LR', 'RL'))
            mx = evaluate(mirrored, weights=a).mean - c.optimum_a
            my = evaluate(mirrored, weights=b).mean - c.optimum_b
            flip = max(x + mx, y + my) / 2
            # Best mixture restricted to one optimal specialist per scenario.
            specialist_a = optimize(n, cap, weights=a).path
            specialist_b = optimize(n, cap, weights=b).path
            u = evaluate(specialist_a, weights=b).mean - c.optimum_b
            v = evaluate(specialist_b, weights=a).mean - c.optimum_a
            restricted = u * v / (u + v) if u + v else u
            assert c.regret <= min(flip, restricted)
            yield dict(n=n, scenario=name, cap=cap, uniform_path=fixed,
                       uniform_regret_a=x, uniform_regret_b=y,
                       mirror_regret=flip, specialist_regret=restricted,
                       specialist_a=specialist_a, specialist_b=specialist_b,
                       **c._asdict())


def main():
    data = list(rows())
    with Path(__file__).with_name('shift.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    for row in data:
        print(row['n'], row['scenario'],
              *(round(float(row[k]), 4) for k in
                ('uniform_regret_a', 'uniform_regret_b', 'regret',
                 'probability_first', 'adversary_a')))


if __name__ == '__main__':
    main()
