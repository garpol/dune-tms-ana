import os
os.environ.setdefault("MPLCONFIGDIR", "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/2d814113-0ee9-4a0d-b8e4-a0c66c51ca96/scratch")
import csv
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

BASE = "/afs/cern.ch/work/v/vgarciap/dune-tms-ana/FBG_Sensitivity_Analysis"
d_si = 125.0  # silica cladding diameter (um)
d_pi = 155.0  # polyimide-coated base fiber diameter (um)

# Load all valid single-run Mean sensitivities from reference/sensitivity.csv
rows = list(csv.DictReader(open(f"{BASE}/reference/sensitivity.csv")))
by_fiber = defaultdict(list)
for r in rows:
    if r["polarization"] == "Mean" and r["used_in_analysis"] == "yes" and r["run"] != "GLOBAL" and r["sensor"] != "ALL":
        by_fiber[r["fiber"]].append(float(r["sensitivity_pm_per_K"]))

# Canonical Table 2 outer diameters (D +/- SD in um)
fiber_specs = [
    # Paper ID,  CSV ID,   Material,    D_um,  dD_um, fit_peek
    ("PEEK-1",   "PEEK-1", "PEEK*",     434.0, 2.0,   True),
    ("PEEK-2",   "PEEK-7", "PEEK*",     409.0, 6.0,   True),
    ("PEEK-4",   "PEEK-4", "PEEK*",     390.0, 6.0,   True),
    ("ORMO-1",   "FBGS-2", "Ormocer",   195.0, 1.0,   False),
    ("ORMOT-1",  "DW-3",   "Ormocer-T", 157.0, 3.0,   False),
    ("PEEK-3",   "PEEK-3", "PEEK*",     155.0, 1.0,   False),
    ("POLY-1",   "POLY-2", "Polyimide", 154.0, 1.0,   False),
]

data = []
print("=== Figure 5 Canonical Data (Mean +/- 1 SD across all gratings and runs) ===")
for pid, cid, mat, D, dD, fit_peek in fiber_specs:
    vals = np.array(by_fiber[cid], dtype=float)
    S_mean = float(np.mean(vals))
    S_sd = float(np.std(vals, ddof=1))  # sample SD combining repeatability & uniformity
    b125 = (D**2 - d_si**2) / d_si**2
    db125 = (2.0 * D / d_si**2) * dD
    b155 = (D**2 - d_pi**2) / d_pi**2
    db155 = (2.0 * D / d_pi**2) * dD
    print(f"  {pid:8s} ({mat:9s}): D = {D:5.1f} +/- {dD:3.1f} um -> beta = {b125:5.2f} +/- {db125:4.2f} | beta_PEEK = {b155:5.2f} | S = {S_mean:6.2f} +/- {S_sd:4.2f} pm/K (N={len(vals)})")
    data.append((pid, mat, b125, db125, b155, db155, S_mean, S_sd, fit_peek))

SB_REF = 0.4  # Bare silica sensitivity at 77 K scaled to 1550 nm (James et al., 2002) - reference only
S_PI = [r[6] for r in data if r[0] == "POLY-1"][0]  # Polyimide-coated base fiber sensitivity (3.64 pm/K)

def fit_func(b155, dSmax, r_eff):
    return S_PI + dSmax * (r_eff * b155) / (1.0 + r_eff * b155)

peek_pts = [row for row in data if row[8]]
x_peek = np.array([r[4] for r in peek_pts])
dx_peek = np.array([r[5] for r in peek_pts])
S_peek = np.array([r[6] for r in peek_pts])
dS_peek = np.array([r[7] for r in peek_pts])

# Effective-variance least-squares fit (2 params, anchored at POLY-1: beta_PEEK=0, S=S_PI)
popt, pcov = curve_fit(fit_func, x_peek, S_peek, sigma=dS_peek, absolute_sigma=True, p0=[28.0, 0.22], maxfev=50000)
for _ in range(15):
    eps = 1e-5
    dfdx = (fit_func(x_peek + eps, *popt) - fit_func(x_peek - eps, *popt)) / (2.0 * eps)
    sig_eff = np.sqrt(dS_peek**2 + (dfdx * dx_peek)**2)
    popt, pcov = curve_fit(fit_func, x_peek, S_peek, sigma=sig_eff, absolute_sigma=True, p0=popt, maxfev=50000)
perr = np.sqrt(np.diag(pcov))

S_asym = S_PI + popt[0]
A_si = np.pi * (d_si / 2.0)**2
A_pi = np.pi * ((d_pi / 2.0)**2 - (d_si / 2.0)**2)
E_eff = (72.0 * A_si + 3.2 * A_pi) / (A_si + A_pi)

print(f"\nFit Results (anchored at POLY-1, S_PI={S_PI:.2f} pm/K):")
print(f"  dSmax = {popt[0]:.2f} +/- {perr[0]:.2f} pm/K -> S_asym = {S_asym:.2f} +/- {perr[0]:.2f} pm/K")
print(f"  Ec/E_eff = {popt[1]:.3f} +/- {perr[1]:.3f}")
print(f"  Implied Ec (with E_eff={E_eff:.1f} GPa): {E_eff*popt[1]:.1f} +/- {E_eff*perr[1]:.1f} GPa")

# Linear transformation between beta (d=125 um) and beta_PEEK (d_PI=155 um)
def b125_to_b155(b125):
    return (d_si / d_pi)**2 * (b125 + 1.0) - 1.0

def b155_to_b125(b155):
    return (d_pi / d_si)**2 * (b155 + 1.0) - 1.0

# Publication styling matching canonical NIMA figures
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11.5,
    "axes.labelsize": 11.8,
    "xtick.labelsize": 11.0,
    "ytick.labelsize": 11.0,
    "legend.fontsize": 10.6,
})

colors = {
    "PEEK*":     "#111111",
    "Ormocer":   "#d95f02",
    "Ormocer-T": "#2ca02c",
    "Polyimide": "#7570b3",
}
markers = {
    "PEEK*":     "o",
    "Ormocer":   "s",
    "Ormocer-T": "^",
    "Polyimide": "D",
}

fig, ax = plt.subplots(figsize=(7.6, 5.2), dpi=300)

# PEEK fit starting at beta_PEEK = 0 (D = 155 um, anchored at POLY-1)
b155_curve = np.linspace(0.0, 7.6, 400)
b125_curve = b155_to_b125(b155_curve)
ax.plot(
    b125_curve, fit_func(b155_curve, *popt),
    color="#1f77b4", linestyle="--", linewidth=1.6,
    label="Fit to thick PEEK",
    zorder=2,
)

# Subtle vertical guide at beta_PEEK = 0
ax.axvline(b155_to_b125(0.0), color="#cccccc", linestyle=":", linewidth=1.0, zorder=1)

# Bare silica reference point (James et al., 2002) - not included in fit
ax.plot(
    [0.0], [SB_REF],
    marker="o", markersize=5.2, markerfacecolor="white",
    markeredgecolor="#444444", markeredgewidth=1.3, linestyle="None",
    label="Bare silica (James et al.)",
    zorder=5,
)

plotted = set()
for pid, mat, b125, db125, b155, db155, S, dS, fit_peek in data:
    lbl = mat if mat not in plotted else None
    plotted.add(mat)
    ax.errorbar(
        b125, S, xerr=db125, yerr=dS,
        fmt=markers[mat], color=colors[mat], markersize=4.5,
        capsize=3.2, elinewidth=1.2, capthick=1.0, label=lbl, zorder=4,
    )

# Clean label offsets avoiding all vertical and horizontal error bars
label_layout = {
    "PEEK-1": (0,   9,  "center", "bottom"),
    "PEEK-2": (8, -14,  "left",   "top"),
    "PEEK-4": (-8, 10,  "right",  "bottom"),
    "PEEK-3": (10, -8,  "left",   "top"),
}

for pid, mat, b125, db125, b155, db155, S, dS, fit_peek in data:
    if pid in label_layout:
        ox, oy, ha, va = label_layout[pid]
        ax.annotate(
            pid,
            xy=(b125, S),
            xytext=(ox, oy),
            textcoords="offset points",
            ha=ha, va=va,
            fontsize=10.0,
            color="#222222",
            zorder=6,
        )

fit_summary = (
    r"$\mathbf{PEEK\ Fit\ (}\beta_{\mathrm{PEEK}}\mathbf{):}$" + "\n"
    rf"$S_b = {S_PI:.2f}\ \mathrm{{pm/K}}\ (\mathrm{{POLY\text{{-}}1}})$" + "\n"
    rf"$S_{{\max}} = {S_asym:.0f} \pm {perr[0]:.0f}\ \mathrm{{pm/K}}$" + "\n"
    rf"$E_c / E_b = {popt[1]:.2f} \pm {perr[1]:.2f}$"
)
ax.text(
    0.96, 0.06, fit_summary,
    transform=ax.transAxes, ha="right", va="bottom",
    fontsize=10.2,
    bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor="#CBD5E0", alpha=0.96),
    zorder=5,
)

ax.set_xlabel(r"Area ratio over bare silica, $\beta = (D^2 - d^2) / d^2$ ($d = 125\;\mu\mathrm{m}$)", fontweight="bold")
ax.set_ylabel(r"Thermal sensitivity, $S$ (pm/K)", fontweight="bold")
ax.set_xlim(-0.5, 12.2)
ax.set_ylim(-0.5, 23.5)
ax.grid(True, linestyle="--", alpha=0.45, linewidth=0.7)

ax.legend(
    loc="upper left",
    frameon=True,
    framealpha=0.96,
    edgecolor="#CBD5E0",
    fontsize=10.5,
    markerscale=1.35,
    labelspacing=0.38,
)

secax = ax.secondary_xaxis("top", functions=(b125_to_b155, b155_to_b125))
secax.set_xlabel(
    r"PEEK-to-base area ratio, $\beta_{\mathrm{PEEK}} = (D^2 - d_b^2) / d_b^2$ ($d_b = 155\;\mu\mathrm{m}$)",
    fontweight="bold",
    labelpad=7,
    color="#1f77b4",
)
secax.set_xticks([0, 1, 2, 3, 4, 5, 6, 7])
secax.tick_params(axis="x", colors="#1f77b4")

fig.tight_layout()

for out_dir in [
    f"{BASE}/figures",
    f"{BASE}/paper_figures",
]:
    os.makedirs(out_dir, exist_ok=True)
    fig.savefig(f"{out_dir}/fig_sensitivity_vs_area_ratio.png", dpi=300)
    fig.savefig(f"{out_dir}/fig_sensitivity_vs_area_ratio.pdf")

fig.savefig("/afs/cern.ch/work/v/vgarciap/Draft-paper-fibras-rep.-2026/figures/fig_sensitivity_vs_area_ratio_v7.pdf")

plt.close(fig)
print("Saved publication-ready fig_sensitivity_vs_area_ratio.pdf and .png!")
