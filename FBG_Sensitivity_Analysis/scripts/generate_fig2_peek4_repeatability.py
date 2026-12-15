import os
os.environ.setdefault("MPLCONFIGDIR", "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559/scratch")
import json
import base64
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.size": 11,
    "font.family": "sans-serif",
    "axes.labelsize": 11.5,
    "xtick.labelsize": 10.5,
    "ytick.labelsize": 10.5,
    "legend.fontsize": 10.0
})

fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=300)

x_runs = np.array([0, 1, 2])

# Individual sensor sensitivities across the 3 runs (reference/sensitivity.csv)
s1_vals = [17.76, 18.26, 18.67]
s1_errs = [0.03, 0.09, 0.12]
s1_mean, s1_sigma = 18.2, 0.5

s2_vals = [19.38, 19.98, 19.37]
s2_errs = [0.08, 0.03, 0.07]
s2_mean, s2_sigma = 19.6, 0.4

ax.errorbar(x_runs, s1_vals, yerr=s1_errs, fmt="o-", color="#1A365D", lw=1.8,
            capsize=4.5, elinewidth=1.4, markersize=7.5, zorder=3,
            label=rf"Sensor 1 ($\bar{{S}}_1 = {s1_mean:.1f} \pm {s1_sigma:.1f}\ \mathrm{{pm/K}}$)")

ax.errorbar(x_runs, s2_vals, yerr=s2_errs, fmt="s-", color="#C53030", lw=1.8,
            capsize=4.5, elinewidth=1.4, markersize=7.5, zorder=3,
            label=rf"Sensor 2 ($\bar{{S}}_2 = {s2_mean:.1f} \pm {s2_sigma:.1f}\ \mathrm{{pm/K}}$)")

ax.set_xticks([0, 1, 2])
ax.set_xticklabels([
    "Run 1\n(09-06-2026)",
    "Run 2\n(10-06-2026)",
    "Run 3\n(11-06-2026)"
], fontweight="medium")

ax.set_ylabel("Thermal Sensitivity (pm/K)", fontweight="bold")
ax.set_xlabel("Runs under similar conditions", fontweight="bold", labelpad=8)
ax.set_ylim(17.2, 21.0)
ax.set_xlim(-0.35, 2.35)
ax.set_title("Thermal sensitivity measured across runs under similar conditions (PEEK-4)", pad=12, fontweight='bold', fontsize=10.8)
ax.grid(True, linestyle=":", alpha=0.4)

ax.legend(loc="upper left", frameon=True, framealpha=0.95)

plt.tight_layout()
os.makedirs("figures", exist_ok=True)
os.makedirs("paper_figures", exist_ok=True)
plt.savefig("figures/fig2_peek4_repeatability.pdf", bbox_inches="tight")
plt.savefig("figures/fig2_peek4_repeatability.png", dpi=300, bbox_inches="tight")
plt.savefig("paper_figures/fig2_peek4_repeatability.pdf", bbox_inches="tight")
plt.savefig("paper_figures/fig2_peek4_repeatability.png", dpi=300, bbox_inches="tight")

nb_path = "notebooks/PEEK/Analisis_FBG_PEEK4_2sensores_20260611_3.ipynb"
if os.path.exists(nb_path):
    with open("figures/fig2_peek4_repeatability.png", "rb") as f_img:
        img_b64 = base64.b64encode(f_img.read()).decode("utf-8")
    with open(nb_path, "r") as f_nb:
        nb = json.load(f_nb)
    with open(__file__, "r") as f_code:
        nb["cells"][58]["source"] = f_code.read().splitlines(keepends=True)
    nb["cells"][58]["outputs"] = [{
        "data": {
            "image/png": img_b64,
            "text/plain": ["<Figure size 2160x1380 with 1 Axes>"]
        },
        "metadata": {},
        "output_type": "display_data"
    }]
    with open(nb_path, "w") as f_nb:
        json.dump(nb, f_nb, indent=1)
    print("✓ Updated Notebook Cell 58!")

print("✓ Saved figures/fig2_peek4_repeatability.pdf and .png")
