"""Refresh the self-contained viewer using only the committed experiment CSV."""
import csv
import json
from fractions import Fraction
from itertools import groupby
from pathlib import Path

from search import evaluate
from shift import scenarios

ROOT = Path(__file__).parent


def turns(path):
    ends = {'L': 0, 'R': 0}
    for letter, run in groupby(path):
        ends[letter] += len(list(run)) * (1 if letter == 'R' else -1)
        yield ends[letter]


def record(row):
    n = int(row['n'])
    a, b = scenarios(n)[row['scenario']]

    def policy(key):
        path = row[key]
        return dict(turns=list(turns(path)),
                    a=float(evaluate(path, weights=a).mean - Fraction(row['optimum_a'])),
                    b=float(evaluate(path, weights=b).mean - Fraction(row['optimum_b'])))

    return dict(n=n, scenario=row['scenario'], cap=row['cap'],
                first=policy('first'), second=policy('second'),
                p=float(Fraction(row['probability_first'])),
                exact=row['probability_first'],
                fixed=float(max(Fraction(row['uniform_regret_' + key]) for key in 'ab')),
                mirror=float(Fraction(row['mirror_regret'])),
                specialist=float(Fraction(row['specialist_regret'])),
                optimum=float(Fraction(row['regret'])))


def main():
    with (ROOT / 'shift.csv').open() as f:
        data = [record(row) for row in csv.DictReader(f)]
    page = ROOT / 'explorer.html'
    before, _, after = page.read_text(encoding='utf8').split('/* experiment data */')
    rows = ',\n'.join(json.dumps(r, separators=(',', ':')) for r in data)
    page.write_text(before + '/* experiment data */[\n' + rows +
                    '\n]/* experiment data */' + after, encoding='utf8')


if __name__ == '__main__':
    main()
