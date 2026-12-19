# Bounded line search under a worst-case guarantee

A searcher starts at zero. A single target is hidden uniformly among the integers from −n to n, excluding zero. The searcher knows n and finds the target only by reaching it. How quickly can it find the target on average if it must protect against expensive detours?

At **n = 64**, alternating excursions of length 1, 2, 4, 8, … capped at 64 take **158.52 steps** on average. An exact schedule takes **128.61** under the same worst-case limit. Tuning a simple geometric rule already gets to **130.45**. Most of the gain over doubling comes from changing its parameters.

![At radius 64, mean travel falls as the allowed worst ratio rises. The exact schedule narrowly improves on tuned geometric search.](frontier.png)

The left panel uses a log scale. The right panel enlarges the shaded region. Each green point represents a distinct efficient combination of average and worst-case performance. The dotted line marks the maximum ratio observed for doubling.

## What if the forecast is wrong?

The [distribution-shift study](SHIFT.md) tests 20 settings under the same travel cap. At radius 64, uncertainty about distance costs a fixed uniform schedule up to **2.664 extra steps** over a schedule that knows the distribution. A certified randomized policy cuts that penalty to **1.503 steps**. For left–right uncertainty, flipping a uniform solution with a fair coin already attains the optimum.

[Interactive chart in English and 繁體中文](explorer.html) · [Exact policy certificates](shift.csv) · [Reproduction checks](https://github.com/nrps9909/line-search-frontier/actions/workflows/reproduce.yml)

Download the HTML and open it locally. The chart works offline.

## Try the schedule

For n = 64 the exact schedule visits turning points **−2, +9, −25, +64, −64**, stopping upon discovery. A target at +1 costs five steps. The hardest relative case is at −26, reached after 226 steps, or 113/13 times the direct distance. The standard doubling maximum is 287/33.

```python
from search import doubling, optimize
baseline = doubling(64)
answer = optimize(64, baseline.worst)
print(answer.mean, answer.worst, answer.path)
```

Each letter in a path records one **newly discovered site**. For example, RLL discovers +1, −1 and −2 at times 1, 3 and 4. Crossing known sites costs one step per edge too. Reflecting a path leaves both metrics unchanged under the uniform prior.

## Results

The objective is the mean first arrival over all 2n sites. The constraint is the largest arrival time divided by absolute target distance. Each row uses the actual worst ratio for doubling at that radius as its cap. The tuned column searches integer starting distances and growth multipliers 1.1 through 4.0 in increments of 0.1, rounding each new excursion up and clipping at n. The exact column searches all deterministic discovery orders. Values below are rounded.

| Radius | Cap | Doubling | Tuned | Exact | Reduction vs doubling |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 17/3 | 8.75 | 7.50 | 7.50 | 14.29% |
| 8 | 7 | 18.62 | 14.38 | 14.38 | 22.82% |
| 16 | 71/9 | 38.56 | 31.25 | 31.25 | 18.96% |
| 24 | 71/9 | 61.21 | 46.71 | 46.71 | 23.69% |
| 32 | 143/17 | 78.53 | 63.94 | 62.97 | 19.82% |
| 48 | 143/17 | 123.85 | 100.79 | 97.85 | 20.99% |
| 63 | 95/11 | 156.51 | 128.70 | 126.87 | 18.94% |
| 64 | 287/33 | 158.52 | 130.45 | 128.61 | 18.87% |
| 65 | 287/33 | 161.98 | 132.20 | 130.42 | 19.49% |

[Exact results and discovery orders](results.csv) include a one-sided sweep, doubling, the best grid candidate, the matched exact solution and every efficient point. At n = 64 a sweep takes only 96.5 steps on average but can cost 129 times the direct distance. An average alone hides that risk.

## Why the solver is exact

1. Before discovery the only observation is absence. A deterministic policy therefore has a fixed order of discoveries. Visited sites form an interval. Any detour between discoveries can be removed without delaying any arrival.
2. After k discoveries, expanding on the same side costs one step. Switching sides costs k + 1. Reject a transition if it misses a deadline. Charge each step to every site still waiting at the start of that step. A site reached at time t contributes its mass exactly t times, giving the weighted arrival sum at completion.
3. For the same interval and current side, two prefixes have the same remaining mass M. Their charged costs are each the sum of weighted arrivals so far plus elapsed time times M. Any common suffix adds identical charges to both. An earlier prefix can meet every deadline the later one can, so it eliminates the later prefix whenever its charged cost is lower. This works even when its arrival sum so far is higher. We retain equal charges while M is positive to preserve the existing choice of route among tied optima. When M is zero, the earlier prefix wins a tie and all remaining deadlines still apply.
4. A sweep attains the unconstrained minimum mean. To see this, the base cost is one per discovery, and each side change after k discoveries adds k(2n − k) to the sum. Each of the n² pairs of opposite-side discoveries straddles at least one change. A sweep counts each pair once. Its ratio 2n + 1 therefore suffices for the initial solve.
5. Solve again with a strict bound below the returned ratio. If the mean stays equal, drop the previous point. Otherwise the previous point is efficient. Repeat until infeasible. The finite set of ratios shrinks at every iteration.

### Measuring the pruning effect

For `list(frontier(64))`, charging for waiting reduces feasible transitions inserted or compared in the next layer from 940,145 at commit `13f2281` to 557,214. All 54 points and their discovery orders are identical. To replicate the count in either revision, profile just the enumeration and read the call count for the dictionary `setdefault` method used once per feasible transition.

```sh
python3 -c 'import cProfile, search; cProfile.run("list(search.frontier(64))")' | grep setdefault
```

## Reproduction

Use Python 3.9+ in the repository root. The solver, tests and CSV generator use the standard library.

```sh
python3 -m unittest -v
python3 experiment.py
git diff --exit-code -- results.csv
```

An independent unit-step simulator checks **17,576** balanced discovery orders for n = 1 through 8 and compares the entire efficient set against the solver. It also replays every published CSV row. Larger instances rely on the recurrence and pruning argument for optimality. To redraw the optional figure, install matplotlib 3.9.4 and run `python3 plot.py`.

## Scope and background

This is an independent, AI-assisted computational study by Ting-An Chen. All instances are synthetic. The uniform study uses a known finite bound, perfect detection, no turn penalty and deterministic strategies. The improvement is specific to this model and these baselines. The follow-up allows a random choice between routes. Both studies assume perfect observations and a known distance bound.

For background on worst-case guarantees with bounded target distance, see Bose, De Carufel and Durocher, [Revisiting the Problem of Searching on a Line](https://arxiv.org/abs/1310.1048). This repository studies a discrete mean-cost objective under a ratio constraint. It makes no claim of theoretical novelty or peer review.

[MIT license](LICENSE)
