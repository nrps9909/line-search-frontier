"""Optional figure, using matplotlib 3.9.4."""
import csv
from fractions import Fraction
from pathlib import Path
import matplotlib.pyplot as plt

root = Path(__file__).parent
with (root / 'results.csv').open() as f:
    rows = [row for row in csv.DictReader(f) if row['n'] == '64']


def xy(row):
    return tuple(float(Fraction(row[key])) for key in ('worst_ratio', 'mean_steps'))


points = [xy(row) for row in rows if row['policy'] == 'frontier']
policies = {row['policy']: xy(row) for row in rows}
ink, teal = '#19354b', '#00786c'
fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), width_ratios=[1, 1.1])
fig.subplots_adjust(left=.08, right=.975, bottom=.19, top=.76, wspace=.26)
fig.text(.08, .895, 'How much does a worst-case guarantee cost?', fontsize=18,
         weight='bold', color=ink)
fig.text(.08, .824, '64 sites on each side   /   Uniform target   /   Lower is better on both axes',
         color=ink, fontsize=11)
for ax in axes:
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.grid(color='#dfe6ed', lw=.7)
    ax.tick_params(colors=ink, length=0, pad=7)
    ax.scatter(*zip(*points), color=teal, s=16, linewidth=0)
    ax.set_xlabel('Worst travel / direct distance', labelpad=10, color=ink)
axes[0].set_ylabel('Mean steps', labelpad=8, color=ink)
axes[0].set_xscale('log')
axes[0].set_xticks([8, 16, 32, 64, 128], ['8', '16', '32', '64', '128'])
axes[0].minorticks_off()
axes[0].axvspan(7.4, 9, color=teal, alpha=.08)
axes[0].text(17, 140, '54 efficient policies', color=teal, weight='bold')
axes[0].annotate('Sweep', policies['sweep'], xytext=(-41, 12),
                 textcoords='offset points', color=ink)
axes[1].set(xlim=(7.4, 9), ylim=(124, 163), xticks=[7.5, 8, 8.5, 9])
axes[1].axvline(policies['doubling'][0], color=ink, ls=':', alpha=.55)
for key, label, color, pos in [
    ('doubling', 'Doubling   158.52', '#ba4521', (8.05, 158)),
    ('tuned', 'Tuned   130.45', '#575098', (7.51, 130.3)),
    ('matched', 'Exact   128.61', teal, (8.06, 125.8)),
]:
    x, y = policies[key]
    axes[1].scatter(x, y, s=65, color=color, edgecolor='white', zorder=4)
    axes[1].annotate(label, (x, y), xytext=pos, color=color, weight='bold',
                     arrowprops=dict(arrowstyle='-', color=color, shrinkB=6))
fig.savefig(root / 'frontier.png', dpi=160)
