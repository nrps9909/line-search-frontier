"""Regenerate exact CSV results with the standard library."""
import csv
from pathlib import Path
from search import doubling, evaluate, frontier, geometric, optimize


def main():
    output = Path(__file__).parent / 'results.csv'
    with output.open('w', newline='', encoding='utf-8') as handle:
        rows = csv.writer(handle, lineterminator='\n')
        rows.writerow(['n', 'policy', 'mean_steps', 'worst_ratio', 'discovery_order'])
        for n in (4, 8, 16, 24, 32, 48, 63, 64, 65):
            baseline = doubling(n)
            points = list(frontier(n))
            choice = min((r for r in points if r.worst <= baseline.worst),
                         key=lambda r: r.total)
            assert choice.total == optimize(n, baseline.worst).total
            # The first point on the other side costs 2*start+1, so larger
            # starts cannot meet the baseline cap (always below nine).
            candidates = (geometric(n, start, factor)
                          for start in range(1, n + 1) if 2 * start + 1 <= baseline.worst
                          for factor in range(11, 41))
            tuned = min(r for r in candidates if r.worst <= baseline.worst)
            assert choice.total <= tuned.total <= baseline.total
            policies = [('sweep', evaluate('R' * n + 'L' * n)),
                        ('doubling', baseline), ('tuned', tuned), ('matched', choice)]
            policies.extend(('frontier', r) for r in points)
            for name, result in policies:
                rows.writerow([n, name, result.mean, result.worst, result.path])
            print(n, len(points), float(baseline.mean), float(choice.mean),
                  f'{100 * (1 - choice.total / baseline.total):.2f}%',
                  baseline.worst, choice.worst, points[-1].worst, float(tuned.mean))


if __name__ == '__main__':
    main()
