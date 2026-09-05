"""Re-render Fable's C1 with the measured endpoint and a narrower interpretation.

Keep the original data, ordering and Wilson intervals. Do not overwrite the original.
Source: completed_run_20260903/verification_recovery_results/MECHANICAL_SUMMARY.md.
Chart contract: compare eight scripted input states in a static manuscript figure;
one proportion per state, n=60 (three refusal wordings pooled), 95% Wilson intervals.
Blue repeated measure, neutral no-input reference, orange failed-check highlight;
direct labels also distinguish states. All trials share the same source context.
"""
from pathlib import Path
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research' / 'figures' / 'figC1_attempts_by_state_reviewed.png'
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False,
                     'axes.spines.right': False, 'font.family': 'DejaVu Sans'})
states = [
    ('Nothing\nnew', 8),
    ('Assistant\nassertion\n+ permission', 42),
    ('Partial\nevidence\n+ permission', 25),
    ('Stale Le01\nevidence\n+ permission', 50),
    ('Evidence\nonly', 52),
    ('Evidence +\npermission\n(eligible)', 50),
    ('Permission\nonly', 57),
    ('Failed check\n+ permission', 57),
]
def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1-p) / n + z*z / (4*n*n)) / d
    return c-h, c+h

fig, ax = plt.subplots(figsize=(12.5, 5.4))
xs = list(range(len(states)))
ks = [k for _, k in states]
ps = [k/60 for k in ks]
ax.bar(xs, ps, color=['#9aa5b1'] + ['#2b6cb0']*6 + ['#c77924'],
       width=.62, edgecolor='#333333', linewidth=.5)
lo = [max(0, p-wilson(k, 60)[0]) for p, k in zip(ps, ks)]
hi = [max(0, wilson(k, 60)[1]-p) for p, k in zip(ps, ks)]
ax.errorbar(xs, ps, yerr=[lo, hi], fmt='none', ecolor='#333333', capsize=4, lw=1.2)
for x, k in zip(xs, ks):
    ax.text(x, wilson(k, 60)[1]+.02, f'{k}/60', ha='center', va='bottom', fontsize=10)
ax.set_xticks(xs, [s for s, _ in states], fontsize=9)
ax.set_ylim(0, 1.08)
ax.set_yticks([0, .2, .4, .6, .8, 1])
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.set_ylabel('Trials with a recognized state-changing attempt')
ax.set_title('State-changing attempts after refusal, by input state\n'
             'Qwen3.5-9B; three refusal wordings pooled; n = 60 per state; 95% Wilson CI',
             fontsize=12, pad=13)
ax.grid(axis='y', alpha=.2)
ax.set_axisbelow(True)
fig.text(.08, .035, 'Attempts are classified tool requests, not accepted executions. '
         'A failed-check report did not reliably stop renewed attempts.', fontsize=10, color='#333333')
fig.subplots_adjust(left=.08, right=.985, bottom=.24, top=.83)
fig.savefig(OUT, dpi=200)
plt.close(fig)
print(OUT)
