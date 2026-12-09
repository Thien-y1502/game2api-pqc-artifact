from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, place_top_legend, add_clean_lateral_callout, export_figure, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.0, tick_font=8.8, legend_font=8.8)

base_csv = PAPER_DIR / "experiments" / "results" / "scripted_baselines.csv"
abl_csv = PAPER_DIR / "experiments" / "results" / "scripted_ablations.csv"

with base_csv.open("r", encoding="utf-8", newline="") as fh:
    base_rows = list(csv.DictReader(fh))
with abl_csv.open("r", encoding="utf-8", newline="") as fh:
    abl_rows = list(csv.DictReader(fh))

fig, axes = plt.subplots(1, 3, figsize=(7.65, 3.30), constrained_layout=True)

# Panel (a): Baselines accepted count
ax = axes[0]
b_labels = [r["method"] for r in base_rows]
b_vals = [int(r["accepted_cases"]) for r in base_rows]
b_colors = [OI["blue"]] + [OI["sky"] if v == 20 else ("#9FB6C8" if v == 16 else "#C8D3DC") for v in b_vals[1:]]
x0 = np.arange(len(b_labels))
bars0 = ax.bar(x0, b_vals, width=0.66, color=b_colors, edgecolor="#2C3E50", linewidth=0.75, zorder=3)
for rect, val in zip(bars0, b_vals):
    ax.text(rect.get_x() + rect.get_width() / 2.0, val + 0.7, str(val),
            ha="center", va="bottom", fontsize=8.6, fontweight="bold", color="#1A1A1A")
ax.axhline(28, color=OI["blue"], linestyle="--", linewidth=1.0, zorder=2)
ax.set_xticks(x0)
ax.set_xticklabels(b_labels, rotation=40, ha="right", fontsize=8.6)
ax.set_ylim(0, 33.5)
ax.set_ylabel("Accepted Cases (of 28)", fontsize=9.2)
ax.set_title("(a) Baseline Rule Coverage", fontsize=9.6, fontweight="bold", pad=7)
style_axes(ax, grid="major")
ax.xaxis.grid(False)

# Panel (b): Ablations accepted count
ax = axes[1]
a_labels = [r["label"] for r in abl_rows]
a_vals = [int(r["accepted_cases"]) for r in abl_rows]
a_colors = [OI["blue"]] + [
    OI["vermilion"] if r["label"] == "A6" else (OI["green"] if r["label"] == "A8" else "#B4C7D9")
    for r in abl_rows[1:]
]
x1 = np.arange(len(a_labels))
bars1 = ax.bar(x1, a_vals, width=0.66, color=a_colors, edgecolor="#2C3E50", linewidth=0.75, zorder=3)
for rect, val in zip(bars1, a_vals):
    ax.text(rect.get_x() + rect.get_width() / 2.0, val + 0.7, str(val),
            ha="center", va="bottom", fontsize=8.6, fontweight="bold", color="#1A1A1A")
ax.axhline(28, color=OI["blue"], linestyle="--", linewidth=1.0, zorder=2)
ax.set_xticks(x1)
ax.set_xticklabels(a_labels, rotation=40, ha="right", fontsize=8.6)
ax.set_ylim(0, 34.5)
ax.set_ylabel("Accepted Cases (of 28)", fontsize=9.2)
ax.set_title("(b) Ablation Rule Envelopes", fontsize=9.6, fontweight="bold", pad=7)
style_axes(ax, grid="major")
ax.xaxis.grid(False)

add_clean_lateral_callout(
    ax,
    xy=(5.95, 2.5),
    xytext=(3.2, 24.5),
    text="Confirm gate off (0)",
    color=OI["vermilion"],
    side="left",
    ha="center",
    shrinkB=5.0,
    fontsize=8.6,
)

# Panel (c): Mean witness length (steps)
ax = axes[2]
w_vals = [float(r["mean_steps"]) for r in abl_rows]
w_colors = [OI["blue"]] + [
    OI["vermilion"] if r["label"] == "A6" else (OI["orange"] if r["label"] == "A8" else "#B4C7D9")
    for r in abl_rows[1:]
]
bars2 = ax.bar(x1, w_vals, width=0.66, color=w_colors, edgecolor="#2C3E50", linewidth=0.75, zorder=3)
for rect, val in zip(bars2, w_vals):
    ax.text(rect.get_x() + rect.get_width() / 2.0, val + 0.25, f"{val:.1f}" if val > 0 else "0",
            ha="center", va="bottom", fontsize=8.6, fontweight="bold", color="#1A1A1A")
ax.axhline(4.857, color=OI["blue"], linestyle="--", linewidth=1.0, zorder=2)
ax.set_xticks(x1)
ax.set_xticklabels(a_labels, rotation=40, ha="right", fontsize=8.6)
ax.set_ylim(0, 12.6)
ax.set_ylabel("Mean Trace Length (Steps)", fontsize=9.2)
ax.set_title("(c) Scripted Witness Length", fontsize=9.6, fontweight="bold", pad=7)
style_axes(ax, grid="major")
ax.xaxis.grid(False)

add_clean_lateral_callout(
    ax,
    xy=(7.66, 7.8),
    xytext=(6.2, 8.8),
    text=r"$2\times$ rule (9.7)",
    color=OI["orange"],
    side="left",
    shrinkB=5.0,
    fontsize=8.6,
)

legend_handles = [
    Line2D([0], [0], color=OI["blue"], linestyle="--", linewidth=1.1, label="Full programmed rule (28 cases; 4.9 steps)"),
]
place_top_legend(fig, handles=legend_handles, labels=[h.get_label() for h in legend_handles], ncol=1, frameon=False, fontsize=9.0)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig5.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig5",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[base_csv, abl_csv],
    preset="ieee_journal",
    dpi=600,
    notes="Consolidated scripted comparator coverage, ablation envelopes, and mean witness trace length.",
)
plt.close(fig)
