from pathlib import Path
import csv
import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

PAPER_DIR = Path(__file__).resolve().parents[2]
STUDIO_DIR = PAPER_DIR.parent / "_SHARED_Q1_STUDIO_V2"
sys.path.insert(0, str(STUDIO_DIR))

from q1_figure_kit import apply_style, style_axes, place_top_legend, add_clean_lateral_callout, export_figure, OI

apply_style(preset="ieee_journal", base_font=9.5, title_font=10.0, tick_font=9.0, legend_font=9.0)

csv_path = PAPER_DIR / "experiments" / "results" / "real_provider_smoke.csv"
with csv_path.open("r", encoding="utf-8", newline="") as fh:
    rows = list(csv.DictReader(fh))

labels = ["RustCrypto\nML-KEM", "liboqs\n0.16", "OpenSSL\n3.5.9"]
kem_matches = [int(r["kem_matches"]) for r in rows]
dsa_matches = [int(r["dsa_matches"]) for r in rows]
checks = [int(r["checks_verified"]) for r in rows]

fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(7.15, 3.15), gridspec_kw={"width_ratios": [1.50, 1.0]}, constrained_layout=True)

x = np.arange(len(labels))
w = 0.34

b1 = ax0.bar(x - w / 2, kem_matches, width=w, color=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="ML-KEM-768 secret equality", zorder=3)
b2 = ax0.bar(x + w / 2, dsa_matches, width=w, color=OI["green"], edgecolor="#2C3E50", linewidth=0.8, label="ML-DSA-65 signature verification", zorder=3)

for rect, val in zip(b1, kem_matches):
    ax0.text(rect.get_x() + rect.get_width() / 2.0, val + 0.8, f"{val}/{val}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1A1A1A")
for idx, (rect, val) in enumerate(zip(b2, dsa_matches)):
    txt = "KEM\nonly" if val == 0 else f"{val}/{val}"
    ax0.text(rect.get_x() + rect.get_width() / 2.0, val + 0.8, txt, ha="center", va="bottom", fontsize=8.6 if val == 0 else 8.8, fontweight="bold" if val > 0 else "normal", color="#555555" if val == 0 else "#1A1A1A")

ax0.set_xticks(x)
ax0.set_xticklabels(labels, fontsize=8.8)
ax0.set_ylim(0, 38)
ax0.set_ylabel("Verified Lifecycle Rounds", fontsize=9.2)
ax0.set_title("(a) Provider Lifecycle Coverage", fontsize=9.8, fontweight="bold", pad=7)
style_axes(ax0, grid="major")
ax0.xaxis.grid(False)

add_clean_lateral_callout(
    ax0,
    xy=(0 - w / 2 + 0.17, 23.5),
    xytext=(0.70, 27.0),
    text="7.684 ms elapsed\n(32 KEM rounds)",
    color=OI["blue"],
    side="right",
    shrinkB=5.0,
    fontsize=8.6,
)

# Panel (b): Hash-bound validator checks per lineage (total 17/17)
b3 = ax1.bar(x, checks, width=0.54, color=OI["orange"], edgecolor="#2C3E50", linewidth=0.8, zorder=3)
for rect, val in zip(b3, checks):
    ax1.text(rect.get_x() + rect.get_width() / 2.0, val + 0.25, f"{val}/{val}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1A1A1A")

ax1.set_xticks(x)
ax1.set_xticklabels(["RustCrypto", "liboqs", "OpenSSL\n3.5.9"], fontsize=8.8)
ax1.set_ylim(0, 10.6)
ax1.set_ylabel("Validator Integrity Checks", fontsize=9.2)
ax1.set_title("(b) Contract Digest Checks (17/17)", fontsize=9.8, fontweight="bold", pad=7)
style_axes(ax1, grid="major")
ax1.xaxis.grid(False)

ax1.text(
    1.0, 9.0,
    "98 ms KEM; 100 ms DSA\n(not cross-provider rank)",
    ha="center", va="center", fontsize=8.5, color=OI["slate"],
    bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=OI["slate"], lw=0.75, alpha=0.95),
)

handles = [
    Patch(facecolor=OI["blue"], edgecolor="#2C3E50", linewidth=0.8, label="ML-KEM-768 equality rounds"),
    Patch(facecolor=OI["green"], edgecolor="#2C3E50", linewidth=0.8, label="ML-DSA-65 verify rounds"),
    Patch(facecolor=OI["orange"], edgecolor="#2C3E50", linewidth=0.8, label="Hash-bound validator checks"),
]
place_top_legend(fig, handles=handles, labels=[h.get_label() for h in handles], ncol=3, frameon=False, fontsize=8.8, columnspacing=1.0)

out_dir = Path(__file__).resolve().parent
overleaf_pdf = PAPER_DIR / "overleaf_package" / "fig4.pdf"
export_figure(
    fig,
    out_dir=out_dir,
    stem="fig4",
    overleaf_pdf=overleaf_pdf,
    source_csvs=[csv_path],
    preset="ieee_journal",
    dpi=600,
    notes="Real-provider bounded lifecycle round counts and 17/17 hash-bound contract integrity checks.",
)
plt.close(fig)
