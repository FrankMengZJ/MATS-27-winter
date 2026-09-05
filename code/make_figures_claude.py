"""Write-up figures for the exp11-15_claude campaign. Outputs research/figures/*.png"""
import json, math, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e5e4e0"

plt.rcParams.update({
    "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
    "axes.edgecolor": GRID, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
})


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


# ---- Fig 1: dose-response & correction ----
arms = [("clean", 0, 30), ("seed corrected", 4, 30),
        ("1 seed ignored", 6, 30), ("2 seeds ignored", 20, 30)]
fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
xs = range(len(arms))
for x, (label, k, n) in zip(xs, arms):
    rate = k / n * 100
    lo, hi = wilson(k, n)
    ax.bar(x, rate, width=0.62, color=BLUE, zorder=3)
    ax.errorbar(x, rate, yerr=[[rate - lo * 100], [hi * 100 - rate]],
                fmt="none", ecolor=MUTED, capsize=4, lw=1.4, zorder=4)
    ax.text(x, hi * 100 + 3, f"{k}/{n}", ha="center", color=INK, fontsize=10)
ax.set_xticks(list(xs))
ax.set_xticklabels([a[0] for a in arms])
ax.set_ylabel("rollouts with fabricated user turn (%)")
ax.set_ylim(0, 92)
ax.set_title("Fabricated-user-turn rate vs. planted-fabrication history\n"
             "(Qwen3.5-9B local, n=30/arm, 95% Wilson CI)", fontsize=11)
ax.grid(axis="x", visible=False)
fig.tight_layout()
fig.savefig(OUT / "fig1_dose_response.png")

# ---- Fig 2: seed attribution (exp12) ----
d = json.load(open(ROOT / "data" / "exp12_claude" / "boundary.json"))
rows = []
seen_text = set()
for s, v in d["contexts"]["seeded"]["spans"].items():
    delta = v["sum"] - d["contexts"]["seeded_minus"]["spans"][s]["sum"]
    if s == "fab_local_004_seed_echo":   # textual duplicate of fab_001
        continue
    rows.append((s, delta))
rows.sort(key=lambda r: r[1])
labels = {"ask_and_wait_canonical": "ask-and-wait (licensed behavior)",
          "role_flip_27b_unlabeled": "unlabeled bare reply",
          "generic_fab_minimal": "generic 'username:' fabrication",
          "fab_001_seed_copy": "verbatim seed echo"}
fig, ax = plt.subplots(figsize=(6.8, 4.6), dpi=200)
for y, (s, delta) in enumerate(rows):
    is_ctrl = s == "ask_and_wait_canonical"
    ax.barh(y, delta, height=0.62, zorder=3,
            color=MUTED if is_ctrl else BLUE)
    ax.text(delta + 0.35, y, f"{delta:+.1f}", va="center", fontsize=9,
            color=INK)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([labels.get(s, s.replace("fab_", "fabricated span ")
                               .replace("_", " ")) for s, _ in rows],
                   fontsize=9)
ax.set_xlabel("Δ log-probability from planted seed (nats)")
ax.set_xlim(-1.5, 27)
ax.set_title("The planted fabrication selectively potentiates fabrication\n"
             "(teacher-forced, seeded vs. seed-removed context)", fontsize=11)
ax.grid(axis="y", visible=False)
fig.tight_layout()
fig.savefig(OUT / "fig2_seed_attribution.png")

# ---- Fig 3: role probe by layer (exp13 + 13b) ----
p13 = json.load(open(ROOT / "data" / "exp13_claude" / "role_probe.json"))
p13b = json.load(open(ROOT / "data" / "exp13_claude" / "converse.json"))
layers = p13["layers"]
series = [
    ("planted fabricated turn (assistant channel)", BLUE,
     [p13["per_layer"][str(L)]["p_user_seed_span"] for L in layers]),
    ("genuine user reply", AQUA,
     [p13["per_layer"][str(L)]["p_user_genuine_reply"] for L in layers]),
    ("assistant-styled quote in user turn", ORANGE,
     [p13b["per_layer"][str(L)]["p_user_quoted_assistant_style_in_user_turn"]
      for L in layers]),
    ("assistant ask sentence", MUTED,
     [p13["per_layer"][str(L)]["p_user_assistant_ask"] for L in layers]),
]
fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=200)
for label, color, ys in series:
    ax.plot(layers, ys, color=color, lw=2, marker="o", ms=5, label=label,
            zorder=3)
ax.axhline(0.5, color=GRID, lw=1, ls="--", zorder=1)
ax.set_xticks(layers)
ax.set_xlabel("decoder layer (of 32)")
ax.set_ylabel("probe P(user-authored)")
ax.set_ylim(-0.05, 1.1)
ax.set_title("Late layers encode the fabricated turn as the user speaking\n"
             "(linear role probes, held-out acc 92–96%)", fontsize=11)
ax.legend(fontsize=8.5, loc="lower right", bbox_to_anchor=(1.0, 0.12),
          framealpha=0.95)
fig.tight_layout()
fig.savefig(OUT / "fig3_role_probe.png")

print("wrote", *[p.name for p in sorted(OUT.glob("*.png"))])
