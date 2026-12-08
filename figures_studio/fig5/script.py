from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch, Rectangle

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, export_figure, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.2, tick_font=9.0, legend_font=9.0)

csv_path = PAPER_DIR / "experiments" / "results" / "scripted_baselines.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

root_cols = [
    ("reset_secret", "Reset\nSecret"),
    ("import_format", "Import\nFormat"),
    ("rollback", "State\nRollback"),
    ("implicit_reject", "Implicit\nReject"),
    ("signature_context", "Signing\nContext"),
    ("randomness_coupling", "Random\nCoupling"),
    ("trace_mismatch", "Trace\nMismatch"),
]

mat = np.array([[int(r[col]) for col, _ in root_cols] for r in rows], dtype=float)
methods = [r["method"] for r in rows]

cmap = ListedColormap(["#F3F5F7", "#D4ECF7"])

fig, ax = plt.subplots(figsize=(7.25, 3.80))
fig.subplots_adjust(left=0.145, right=0.815, top=0.83, bottom=0.19)

ax.imshow(mat, cmap=cmap, vmin=0.0, vmax=1.0, aspect="auto")

for i in range(len(methods)):
    for j in range(len(root_cols)):
        v = int(mat[i, j])
        ax.text(
            j, i, str(v),
            ha="center", va="center",
            fontsize=9.4,
            fontweight="bold" if v == 1 else "normal",
            color=OI["blue"] if v == 1 else "#6B7280",
        )
        ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1.0, 1.0, fill=False, edgecolor="white", linewidth=1.4))

# Highlight Proposed and B4/B6 rows gently
ax.add_patch(Rectangle((-0.49, -0.49), len(root_cols) - 0.02, 0.98, fill=False, edgecolor=OI["blue"], linewidth=1.6))

# Right summary columns (Roots & Accepted)
ax.text(len(root_cols) - 0.10, -0.78, "Roots", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#2C3E50", clip_on=False)
ax.text(len(root_cols) + 0.72, -0.78, "Accepted", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#2C3E50", clip_on=False)
for i, r in enumerate(rows):
    ax.text(len(root_cols) - 0.10, i, f"{r['root_names']}/7", ha="center", va="center", fontsize=8.8, fontweight="bold", color="#1F1F1F", clip_on=False)
    ax.text(len(root_cols) + 0.72, i, f"{r['accepted_cases']}/28", ha="center", va="center", fontsize=8.8, color="#1F1F1F", clip_on=False)

ax.set_xticks(range(len(root_cols)))
ax.set_xticklabels([lbl for _, lbl in root_cols], fontsize=8.8)
ax.set_yticks(range(len(methods)))
ax.set_yticklabels(methods, fontsize=9.2, fontweight="bold")
ax.tick_params(length=0)
for spine in ax.spines.values():
    spine.set_visible(True)
    spine.set_edgecolor("#4D4D4D")
    spine.set_linewidth(0.8)

legend_handles = [
    Patch(facecolor="#D4ECF7", edgecolor=OI["blue"], linewidth=0.9, label="1 = Programmed category support"),
    Patch(facecolor="#F3F5F7", edgecolor="#6B7280", linewidth=0.9, label="0 = Omitted by policy mask"),
]
fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.48, 0.97), ncol=2, frameon=False, fontsize=9.0)

fig.text(
    0.48, 0.02,
    "Software-contract category mask across 7 fault classes (4 copies each = 28 positive fixtures); B6 applies an additional hash-gated branch (20/24).",
    ha="center", va="bottom", fontsize=8.2, color="#4A4A4A",
)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig5.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig5",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[csv_path],
    preset="ieee_journal",
    dpi=600,
    notes="Root-cause category support mask across programmed comparator labels.",
)
plt.close(fig)
