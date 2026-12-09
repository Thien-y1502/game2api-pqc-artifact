from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, place_top_legend, export_figure, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.0, tick_font=8.8, legend_font=8.8)

sum_csv = PAPER_DIR / "experiments" / "results" / "blind_eval_summary.csv"
red_csv = PAPER_DIR / "experiments" / "results" / "blind_reducer_comparison.csv"

with sum_csv.open("r", encoding="utf-8", newline="") as fh:
    sum_rows = list(csv.DictReader(fh))
with red_csv.open("r", encoding="utf-8", newline="") as fh:
    red_rows = list(csv.DictReader(fh))

fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(7.55, 3.25), gridspec_kw={"width_ratios": [1.0, 1.45]}, constrained_layout=True)

# Panel (a): Label-free blind fault detection recall across 140 instances
m_labels = ["Blind\nGame2API", "No-Reset\nOracle", "Stateless\nAPI", "Crash-Only\nFuzz"]
recalls = [float(r["recall_pct"]) for r in sum_rows]
classes = [int(r["fault_classes_detected"]) for r in sum_rows]
colors_a = [OI["blue"], OI["orange"], OI["sky"], OI["grey"]]
x0 = np.arange(len(m_labels))

bars0 = ax0.bar(x0, recalls, width=0.54, color=colors_a, edgecolor="#2C3E50", linewidth=0.8, zorder=3)
for rect, val, cls in zip(bars0, recalls, classes):
    ax0.text(
        rect.get_x() + rect.get_width() / 2.0,
        val + 2.5,
        f"{val:.1f}%\n({cls}/7)",
        ha="center",
        va="bottom",
        fontsize=8.6,
        fontweight="bold",
        color="#1A1A1A",
    )

ax0.set_xticks(x0)
ax0.set_xticklabels(m_labels, fontsize=8.6)
ax0.set_ylim(0, 132)
ax0.set_yticks([0, 20, 40, 60, 80, 100])
ax0.set_ylabel("Blind Fault Recall (%)", fontsize=9.2)
ax0.set_title("(a) Blind Detection (140 Fault / 70 Clean)", fontsize=9.5, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

ax0.text(
    2.0, 108.0,
    "0/70 false positives\nacross all 4 methods",
    ha="center", va="center", fontsize=8.6, fontweight="bold", color=OI["green"],
)

# Panel (b): Operational witness reduction per fault mechanism
f_map = {
    "reset_secret": "Reset\nsecret",
    "import_format": "Import\nformat",
    "rollback": "Epoch\nrollback",
    "implicit_reject": "Implicit\nreject",
    "signature_context": "Signing\ncontext",
    "randomness_coupling": "RNG\ncoupling",
    "trace_mismatch": "Trace\nmismatch",
}
f_labels = [f_map[r["fault"]] for r in red_rows]
orig = [int(r["original_steps"]) for r in red_rows]
greedy = [int(r["greedy_reduced_steps"]) for r in red_rows]
ddmin = [int(r["ddmin_reduced_steps"]) for r in red_rows]
x1 = np.arange(len(f_labels))
w = 0.27

ax1.bar(x1 - w, orig, width=w, color=OI["grey"], edgecolor="#2C3E50", linewidth=0.7, zorder=3)
ax1.bar(x1, greedy, width=w, color=OI["blue"], edgecolor="#2C3E50", linewidth=0.7, zorder=3)
ax1.bar(x1 + w, ddmin, width=w, color=OI["green"], edgecolor="#2C3E50", linewidth=0.7, zorder=3)

for idx in range(len(x1)):
    ax1.text(x1[idx], greedy[idx] + 0.35, f"{greedy[idx]}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=OI["blue"])
    ax1.text(x1[idx] + w, ddmin[idx] + 0.35, f"{ddmin[idx]}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=OI["green"])

ax1.set_xticks(x1)
ax1.set_xticklabels(f_labels, fontsize=8.5)
ax1.set_ylim(0, 16.5)
ax1.set_ylabel("Minimal Witness Trace Steps", fontsize=9.2)
ax1.set_title("(b) Measured Witness Minimization (87.01% Cut)", fontsize=9.5, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

ax1.text(
    3.0, 14.3,
    "Both reducers: mean 11.0 \u2192 1.43 steps (delta-debug: 9.71 queries)",
    ha="center", va="center", fontsize=8.6, fontweight="bold", color=OI["blue"],
    bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=OI["blue"], lw=0.80),
)

handles = [
    Patch(facecolor=OI["grey"], edgecolor="#2C3E50", linewidth=0.7, label="Identity stub (11.0 steps)"),
    Patch(facecolor=OI["blue"], edgecolor="#2C3E50", linewidth=0.7, label="Greedy backward (mean 1.43 steps, 11.0 queries)"),
    Patch(facecolor=OI["green"], edgecolor="#2C3E50", linewidth=0.7, label="Delta-debugging (mean 1.43 steps, 9.71 queries)"),
]
place_top_legend(fig, handles=handles, labels=[h.get_label() for h in handles], ncol=3, frameon=False, fontsize=8.6, columnspacing=0.9)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig7.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig7",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[sum_csv, red_csv],
    preset="ieee_journal",
    dpi=600,
    notes="Operational label-free blind evaluation across 140 fault and 70 clean instances plus measured greedy and ddmin witness reduction.",
)
plt.close(fig)
