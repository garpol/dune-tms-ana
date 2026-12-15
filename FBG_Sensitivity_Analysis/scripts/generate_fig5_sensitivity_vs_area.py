import os
os.environ.setdefault("MPLCONFIGDIR", "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559/scratch")
import csv
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

BASE = "/afs/cern.ch/user/v/vgarciap/rtd-calibration-ana/FBG_Sensitivity_Analysis"
d = 125.0  # silica cladding diameter (um)

# Load all valid single-run Mean sensitivities from reference/sensitivity.csv
rows = list(csv.DictReader(open(f"{BASE}/reference/sensitivity.csv")))
by_fiber = defaultdict(list)
for r in rows:
    if r["polarization"] == "Mean" and r["used_in_analysis"] == "yes" and r["run"] != "GLOBAL" and r["sensor"] != "ALL":
        by_fiber[r["fiber"]].append(float(r["sensitivity_pm_per_K"]))

# Canonical Table 2 outer diameters (D +/- SD in um)
fiber_specs = [
    # Paper ID,  CSV ID,   Material,    D_um,  dD_um
    ("PEEK-1",   "PEEK-1", "PEEK",      434.0, 2.0),
    ("PEEK-2",   "PEEK-7", "PEEK",      409.0, 6.0),
    ("PEEK-4",   "PEEK-4", "PEEK",      390.0, 6.0),
    ("ORMO-1",   "FBGS-2", "Ormocer",   195.0, 1.0),
    ("ORMOT-1",  "DW-3",   "Ormocer-T", 157.0, 3.0),
    ("POLY-2",   "PEEK-3", "Polyimide", 155.0, 1.0),
    ("POLY-1",   "POLY-2", "Polyimide", 154.0, 1.0),
]

data = []
print("=== Figure 5 Canonical Data (Mean +/- 1 SD across all gratings and runs) ===")
for pid, cid, mat, D, dD in fiber_specs:
    vals = np.array(by_fiber[cid], dtype=float)
    S_mean = float(np.mean(vals))
    S_sd = float(np.std(vals, ddof=1))  # sample SD combining repeatability & uniformity
    beta = (D**2 - d**2) / d**2
    dbeta = (2.0 * D / d**2) * dD
    print(f"  {pid:8s} ({mat:9s}): D = {D:5.1f} ± {dD:3.1f} um -> beta = {beta:5.2f} ± {dbeta:4.2f} | S = {S_mean:6.2f} ± {S_sd:4.2f} pm/K (N={len(vals)})")
    data.append((pid, mat, beta, dbeta, S_mean, S_sd))

SB_FIXED = 0.4  # Bare silica sensitivity at 77 K scaled to 1550 nm (James et al., 2002)

def fit_func(x, Smax, r):
    return SB_FIXED + Smax * (r * x) / (1.0 + r * x)

peek_pts = [row for row in data if row[1] == "PEEK"]
x_peek = np.array([r[2] for r in peek_pts])
dx_peek = np.array([r[3] for r in peek_pts])
S_peek = np.array([r[4] for r in peek_pts])
dS_peek = np.array([r[5] for r in peek_pts])

# Effective-variance least-squares fit (2 params, Sb fixed) accounting for both dS and dbeta
popt, pcov = curve_fit(fit_func, x_peek, S_peek, sigma=dS_peek, absolute_sigma=True, p0=[31.0, 0.17], maxfev=50000)
for _ in range(15):
    eps = 1e-5
    dfdx = (fit_func(x_peek + eps, *popt) - fit_func(x_peek - eps, *popt)) / (2.0 * eps)
    sig_eff = np.sqrt(dS_peek**2 + (dfdx * dx_peek)**2)
    popt, pcov = curve_fit(fit_func, x_peek, S_peek, sigma=sig_eff, absolute_sigma=True, p0=popt, maxfev=50000)
perr = np.sqrt(np.diag(pcov))

print(f"\nFit Results (Sb={SB_FIXED:.1f} pm/K fixed): Smax = {popt[0]:.2f} ± {perr[0]:.2f} pm/K, Ec/E = {popt[1]:.3f} ± {perr[1]:.3f}")
print(f"Implied Ec (with E=72 GPa): {72.0*popt[1]:.1f} ± {72.0*perr[1]:.1f} GPa")

# Publication styling matching canonical NIMA figures
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11.5,
    "axes.labelsize": 12.0,
    "xtick.labelsize": 11.0,
    "ytick.labelsize": 11.0,
    "legend.fontsize": 11.0,
})

colors = {
    "PEEK": "#111111",
    "Ormocer": "#d95f02",
    "Ormocer-T": "#2ca02c",
    "Polyimide": "#7570b3",
}
markers = {
    "PEEK": "o",
    "Ormocer": "s",
    "Ormocer-T": "^",
    "Polyimide": "D",
}

fig, ax = plt.subplots(figsize=(7.6, 5.2), dpi=300)

x_curve = np.linspace(0.0, 12.2, 400)
ax.plot(
    x_curve, fit_func(x_curve, *popt),
    color="#1f77b4", linestyle="--", linewidth=1.6,
    label="Fit to thick PEEK data",
    zorder=2,
)

# Bare silica reference point (James et al., 2002)
ax.plot(
    [0.0], [SB_FIXED],
    marker="o", markersize=5.2, markerfacecolor="white",
    markeredgecolor="#444444", markeredgewidth=1.3, linestyle="None",
    label="Bare silica (James et al.)",
    zorder=5,
)

plotted = set()
for pid, mat, x, dx, S, dS in data:
    lbl = mat if mat not in plotted else None
    plotted.add(mat)
    ax.errorbar(
        x, S, xerr=dx, yerr=dS,
        fmt=markers[mat], color=colors[mat], markersize=4.4,
        capsize=3.2, elinewidth=1.2, capthick=1.0, label=lbl, zorder=4,
    )

# Clean label offsets avoiding all vertical and horizontal error bars
label_layout = {
    "PEEK-1": (0,   8,  "center", "bottom"),
    "PEEK-2": (8, -14,  "left",   "top"),
    "PEEK-4": (-8, 10,  "right",  "bottom"),
    "POLY-2": (8,  -8,  "left",   "top"),
}

for pid, mat, x, dx, S, dS in data:
    if pid in label_layout:
        ox, oy, ha, va = label_layout[pid]
        ax.annotate(
            pid,
            xy=(x, S),
            xytext=(ox, oy),
            textcoords="offset points",
            ha=ha, va=va,
            fontsize=10.0,
            color="#222222",
            zorder=6,
        )

fit_summary = (
    r"$\mathbf{PEEK\ Fit\ Results:}$" + "\n"
    rf"$S_b = {SB_FIXED:.1f}\ \mathrm{{pm/K}}\ (\mathrm{{fixed}})$" + "\n"
    rf"$S_{{\max}} = {popt[0]:.0f} \pm {perr[0]:.0f}\ \mathrm{{pm/K}}$" + "\n"
    rf"$E_c / E = {popt[1]:.2f} \pm {perr[1]:.2f}$"
)
ax.text(
    0.96, 0.06, fit_summary,
    transform=ax.transAxes, ha="right", va="bottom",
    fontsize=10.5,
    bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor="#CBD5E0", alpha=0.96),
    zorder=5,
)

ax.set_xlabel(r"Coating-to-cladding area ratio, $\beta = (D^2 - d^2) / d^2$", fontweight="bold")
ax.set_ylabel(r"Thermal sensitivity, $S$ (pm/K)", fontweight="bold")
ax.set_xlim(-0.5, 12.2)
ax.set_ylim(-0.5, 23.5)
ax.grid(True, linestyle="--", alpha=0.45, linewidth=0.7)

ax.legend(
    loc="upper left",
    frameon=True,
    framealpha=0.96,
    edgecolor="#CBD5E0",
    fontsize=11.0,
    markerscale=1.4,
    labelspacing=0.4,
)

def beta_to_D(b):
    return d * np.sqrt(np.maximum(b, -0.99) + 1.0)

def D_to_beta(D_val):
    return (D_val / d)**2 - 1.0

secax = ax.secondary_xaxis("top", functions=(beta_to_D, D_to_beta))
secax.set_xlabel(r"Outer coating diameter, $D$ ($\mu\mathrm{m}$) [$d = 125\ \mu\mathrm{m}$]", fontweight="bold", labelpad=7)
d_ticks = [125, 160, 200, 250, 300, 350, 400, 450]
secax.set_ticks(d_ticks)
secax.set_xticklabels([str(t) for t in d_ticks])

fig.tight_layout()

for out_dir in [
    "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559",
    f"{BASE}/figures",
    f"{BASE}/paper_figures",
]:
    os.makedirs(out_dir, exist_ok=True)
    fig.savefig(f"{out_dir}/fig_sensitivity_vs_area_ratio.png", dpi=300)
    fig.savefig(f"{out_dir}/fig_sensitivity_vs_area_ratio.pdf")

plt.close(fig)
print("Saved publication-ready fig_sensitivity_vs_area_ratio.pdf and .png!")
