# When a search forecast is wrong

A searcher knows the target distribution is either A or B. Someone who knows **which** can pick a faster route. How many extra steps can the searcher expect to pay for that uncertainty?

[Download the bilingual interactive chart](https://raw.githubusercontent.com/nrps9909/line-search-frontier/main/explorer.html) and open the saved HTML locally. It works offline. Move the slider to select the probability of using route 1. The two lines show expected excess steps under A and B. The higher line determines the score. [Exact results](shift.csv) include routes and optimality certificates for every setting.

## Experiment

Both distributions live on the same 2n sites as [the uniform study](README.md). The target is drawn once. A policy randomly chooses a route **before** taking a step, independently of the target. Even an unlikely route must satisfy the doubling baseline's worst travel ratio at every site. That includes sites assigned zero probability.

- **Near vs far.** Each site at distance d has weight n + 1 − d under A and d under B. Normalize each by n(n + 1). Both sides are equally likely.
- **Left vs right.** Under A the target is on the left with probability 0.8, under B with probability 0.2. Distance is uniform in both cases.

Regret is expected travel minus the best expected travel under the true prior, subject to the same cap. We minimize the larger of the two regrets. All results below are **extra steps**, rounded to three decimals. The comparison uses a deterministic uniform optimum with fixed tie breaking, a 50/50 mixture with its reflection, and the best mixture of the two particular prior-specific optima returned by the solver. Ties can affect those baselines.

| Scenario | n | Fixed uniform | Random reflection | Mix specialists | Minimax |
| --- | ---: | ---: | ---: | ---: | ---: |
| Near vs far | 8 | 0 | 0 | 0 | 0 |
| Near vs far | 32 | 0.534 | 0.534 | 1.675 | 0.497 |
| Near vs far | 64 | 2.664 | 2.664 | 2.353 | 1.503 |
| Near vs far | 128 | 5.890 | 5.890 | 5.160 | 4.636 |
| Left vs right | 32 | 16.450 | 8.444 | 9.413 | 8.444 |
| Left vs right | 64 | 40.406 | 20.203 | 20.203 | 20.203 |
| Left vs right | 128 | 77.156 | 38.578 | 38.578 | 38.578 |

**Distance uncertainty.** At n = 64 the two routes turn at (−2, 9, −27, 64, −64) and (−3, 12, −35, 64, −64). Choose the first with probability 22047/22465. Both scenarios then cost about 1.503 extra steps. This cuts worst regret by 43.59% versus the fixed uniform route and 36.12% versus mixing the two specialists. Those percentages concern regret alone. The prior-specific optima already take about 90.21 and 164.34 steps. At n = 8 one route is optimal under both distributions.

**Direction uncertainty.** Reflection exactly solves this symmetric example. A and B have equal optimal costs by symmetry, and their average distribution is uniform. Every policy's larger regret is at least its average regret. Taking a uniform optimum and flipping its direction with probability one half minimizes the average while equalizing the two regrets. This argument holds at any feasible common cap.

## Checking the guarantee

For route r write its two regrets as a(r), b(r). If the adversary picks A with probability q, the weighted regret is

```text
L(r, q) = q a(r) + (1 − q) b(r).
```

At any q, the minimum of L over feasible routes is a lower bound on the worst regret of **any** mixture of routes. To compute that minimum, combine the two normalized distributions in proportion q and 1 − q and solve one weighted instance of the original dynamic program. Subtracting the weighted prior-specific optima shifts every line by the same amount. Integer weights and rational arithmetic keep comparisons exact.

1. Start with one optimal route for each scenario. Their lines have slopes of opposite sign, unless a single route wins under both.
2. At their intersection q, solve the weighted instance. If a lower line appears, replace the line with the same slope sign. A horizontal new minimum is already an optimal pure policy. Otherwise the two lines still bracket a maximum of the lower envelope. Each strict replacement tightens the bracket, and there are finitely many routes.
3. When the minimum matches the intersection, mix the two routes to make the average slope zero. Their two expected regrets then equal the lower bound, certifying optimality. The CSV column `probability_first` is the searcher's coin. The separate `adversary_a` is the lower-bound witness.

This bound also covers any convex combination of A and B if the comparator knows that combined distribution. The optimal cost is a minimum of linear functions, hence concave. Regret for a fixed policy is therefore convex in the distribution and cannot exceed its largest endpoint value on this segment.

The weighted solver still minimizes over deterministic discovery orders. Nonnegative weights preserve prefix dominance. It rejects an expansion if an immediate return to the opposite frontier would already miss its deadline. Symmetric weights permit a fixed initial orientation. The uniform frontier enumeration remains specific to uniform weights.

## Reproduce or change the priors

```sh
python3 -m unittest -v
python3 shift.py
python3 build_explorer.py
git diff --exit-code -- shift.csv explorer.html
```

```python
from robust import minimax
from search import doubling

# Masses in order −1, −2, −3, +1, +2, +3. The sums can differ.
a = (1, 2, 4, 1, 2, 4)
b = (6, 2, 1, 0, 1, 2)
c = minimax(3, doubling(3).worst, a, b)
print(c.first, c.second, c.probability_first, c.regret)
```

The solver returns `None` for an infeasible cap. All weights must be nonnegative integers with positive total mass. The viewer uses floating point for plotting only. The reset button restores the certified probability even when the slider rounds it for display.

Tests enumerate all discovery orders through n = 8 under two caps and three prior pairs, including sparse weights. A unit-step simulator checks feasibility, both prior-specific optima, and the lower bound against every feasible pure route. For all 20 published cases it replays the routes and checks the support mixture, then the weighted solver checks the lower bound. Large cases rely on the DP argument. All inputs are synthetic. An adversary who sees the realized route before choosing the scenario could invalidate the guarantee.

## Context

The finite-scenario formulation draws on [Mastin, Jaillet and Chin on randomized minmax regret](https://web.mit.edu/~jaillet/www/general/rand_mmr_final.pdf). [Angelopoulos on search with predictions](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.MFCS.2023.12) studies related consistency and robustness questions. Here the objective is additive regret under a fixed, pathwise competitive constraint. These experiments do not establish broad superiority or theoretical novelty.
