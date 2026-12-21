import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.size": 11,
    "font.family": "sans-serif",
    "axes.labelsize": 11.5,
    "xtick.labelsize": 10.5,
    "ytick.labelsize": 10.5,
    "legend.fontsize": 9.3,
})

OUT_DIR = "/afs/cern.ch/work/v/vgarciap/dune-tms-ana/FBG_Sensitivity_Analysis/figures"
os.makedirs(OUT_DIR, exist_ok=True)

x_runs = np.array([0, 1, 2])

# PEEK-4 (reference/sensitivity.csv)
p4_s1 = np.array([17.76, 18.26, 18.67])
p4_s1_err = np.array([0.03, 0.09, 0.12])
p4_s2 = np.array([19.38, 19.98, 19.37])
p4_s2_err = np.array([0.08, 0.03, 0.07])

# PEEK-2 (lab ID: PEEK-7, reference/sensitivity.csv)
p2_s1 = np.array([18.661, 18.643, 19.470])
p2_s1_err = np.array([0.047, 0.367, 0.171])
p2_s2 = np.array([20.141, 19.016, 19.889])
p2_s2_err = np.array([0.354, 0.414, 0.068])
p2_s3 = np.array([22.183, 18.986, 19.615])
p2_s3_err = np.array([0.250, 0.372, 0.078])

# Sample stds (ddof=1)
def stats_str(vals):
    m = np.mean(vals)
    s = np.std(vals, ddof=1)
    return m, s, 100.0 * s / m

m_p4_s1, s_p4_s1, r_p4_s1 = stats_str(p4_s1)
m_p4_s2, s_p4_s2, r_p4_s2 = stats_str(p4_s2)
m_p2_s1, s_p2_s1, r_p2_s1 = stats_str(p2_s1)
m_p2_s2, s_p2_s2, r_p2_s2 = stats_str(p2_s2)
m_p2_s3, s_p2_s3, r_p2_s3 = stats_str(p2_s3)
m_p2_s3_r23, s_p2_s3_r23, r_p2_s3_r23 = stats_str(p2_s3[1:])

print(f"PEEK-4 S1: {m_p4_s1:.2f} +/- {s_p4_s1:.2f} ({r_p4_s1:.1f}%)")
print(f"PEEK-4 S2: {m_p4_s2:.2f} +/- {s_p4_s2:.2f} ({r_p4_s2:.1f}%)")
print(f"PEEK-2 S1: {m_p2_s1:.2f} +/- {s_p2_s1:.2f} ({r_p2_s1:.1f}%)")
print(f"PEEK-2 S2: {m_p2_s2:.2f} +/- {s_p2_s2:.2f} ({r_p2_s2:.1f}%)")
print(f"PEEK-2 S3 (all 3): {m_p2_s3:.2f} +/- {s_p2_s3:.2f} ({r_p2_s3:.1f}%)")
print(f"PEEK-2 S3 (R2-R3): {m_p2_s3_r23:.2f} +/- {s_p2_s3_r23:.2f} ({r_p2_s3_r23:.1f}%)")

def plot_peek2_panel(ax, title):
    ax.errorbar(
        x_runs, p2_s1, yerr=p2_s1_err, fmt="o-", color="#1A365D", lw=1.8,
        capsize=4.5, elinewidth=1.4, markersize=7.2, zorder=3,
        label=rf"Sensor 1 ($\bar{{S}}_1 = 18.9 \pm 0.5\ \mathrm{{pm/K}}$)",
    )
    ax.errorbar(
        x_runs, p2_s2, yerr=p2_s2_err, fmt="s-", color="#C53030", lw=1.8,
        capsize=4.5, elinewidth=1.4, markersize=7.2, zorder=3,
        label=rf"Sensor 2 ($\bar{{S}}_2 = 19.7 \pm 0.6\ \mathrm{{pm/K}}$)",
    )
    ax.errorbar(
        x_runs, p2_s3, yerr=p2_s3_err, fmt="^-", color="#2F855A", lw=1.8,
        capsize=4.5, elinewidth=1.4, markersize=7.6, zorder=4,
        label=rf"Sensor 3 ($\bar{{S}}_3 = 20.3 \pm 1.7\ \mathrm{{pm/K}}$)",
    )
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels([
        "Run 1\n(27-02-2025)",
        "Run 2\n(28-02-2025)",
        "Run 3\n(10-03-2025)",
    ], fontweight="medium")
    ax.set_xlabel("Runs under similar conditions", fontweight="bold", labelpad=8)
    ax.set_xlim(-0.35, 2.35)
    ax.set_ylim(17.2, 23.2)
    ax.set_title(title, pad=10, fontweight="bold", fontsize=11.0)
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="upper right", frameon=True, framealpha=0.95, fontsize=9.5)

# 1) Two-panel sober Fig. 4: PEEK-4 & PEEK-2
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), dpi=300, sharey=True)

ax1.errorbar(
    x_runs, p4_s1, yerr=p4_s1_err, fmt="o-", color="#1A365D", lw=1.8,
    capsize=4.5, elinewidth=1.4, markersize=7.2, zorder=3,
    label=rf"Sensor 1 ($\bar{{S}}_1 = 18.2 \pm 0.5\ \mathrm{{pm/K}}$)",
)
ax1.errorbar(
    x_runs, p4_s2, yerr=p4_s2_err, fmt="s-", color="#C53030", lw=1.8,
    capsize=4.5, elinewidth=1.4, markersize=7.2, zorder=3,
    label=rf"Sensor 2 ($\bar{{S}}_2 = 19.6 \pm 0.4\ \mathrm{{pm/K}}$)",
)
ax1.set_xticks([0, 1, 2])
ax1.set_xticklabels([
    "Run 1\n(09-06-2026)",
    "Run 2\n(10-06-2026)",
    "Run 3\n(11-06-2026)",
], fontweight="medium")
ax1.set_ylabel("Thermal Sensitivity (pm/K)", fontweight="bold")
ax1.set_xlabel("Runs under similar conditions", fontweight="bold", labelpad=8)
ax1.set_xlim(-0.35, 2.35)
ax1.set_ylim(17.2, 23.2)
ax1.set_title(r"(a) PEEK-4 ($D = 390 \pm 6\ \mu$m)", pad=10, fontweight="bold", fontsize=11.0)
ax1.grid(True, linestyle=":", alpha=0.45)
ax1.legend(loc="upper left", frameon=True, framealpha=0.95, fontsize=9.5)

plot_peek2_panel(ax2, r"(b) PEEK-2 ($D = 409 \pm 6\ \mu$m)")

plt.tight_layout(w_pad=1.6)
for ext in ("pdf", "png"):
    out = os.path.join(OUT_DIR, f"fig2_peek4_and_peek2_repeatability.{ext}")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    print("Saved:", out)
paper_pdf = "/afs/cern.ch/work/v/vgarciap/Draft-paper-fibras-rep.-2026/figures/fig2_peek4_and_peek2_repeatability.pdf"
fig.savefig(paper_pdf, bbox_inches="tight")
print("Saved:", paper_pdf)
plt.close(fig)

# 2) Standalone single-panel PEEK-2 plot
fig2, ax = plt.subplots(figsize=(7.2, 4.7), dpi=300)
plot_peek2_panel(ax, r"Thermal sensitivity across runs — PEEK-2 ($D = 409 \pm 6\ \mu$m)")
ax.set_ylabel("Thermal Sensitivity (pm/K)", fontweight="bold")
plt.tight_layout()
for ext in ("pdf", "png"):
    out = os.path.join(OUT_DIR, f"peek2_repeatability_only.{ext}")
    fig2.savefig(out, dpi=300, bbox_inches="tight")
    print("Saved:", out)
plt.close(fig2)
