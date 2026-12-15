#!/usr/bin/env python3
"""
Generates the two publication-ready figures requested by Anselmo for Section 4.2
(PEEK-4 Sensor 0 across all 20 plateaus in Runs 1, 2, and 3, using reference RTD-7):
1. 3-row x 8-column grid of all 20 plateaus aligned by temperature (no splines, no green/red shading,
   constant physical lag tau_lag = 10.0 s subtracted from FBG across all plateaus, showing only
   mean temperature and tracking difference RMS).
2. Histogram of the 20 tracking RMS values (RMS of delta_T_FBG - delta_T_RTD), showing that 16/20 (80%)
   fall below 5 mK (median = 2.95 mK, mean = 4.43 mK), well within the 20 mK target.
"""
import os
os.environ.setdefault("MPLCONFIGDIR", "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559/scratch")
import datetime
import numpy as np
import pandas as pd
import uproot
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.ticker import MultipleLocator, MaxNLocator

OUTPUT_DIR = "figures"
PAPER_DIR = "paper_figures"
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(PAPER_DIR, exist_ok=True)

TAU_LAG_S = 10.5  # Constant physical lag (s) between RTD-7 and FBG Sensor 0 applied to all plateaus

RUNS_CONFIG = [
    {
        "run_idx": 0,
        "run_id": "Run 1 (09/06/2026)",
        "file": "data_root/20260609.root",
        "date": (2026, 6, 9),
        "is_utc": True,
        "fbg_shift_s": 7200.0,
        "sens_s0": 17.765,
        # (plateau_name, start_str, end_str, col_idx_by_temp)
        "plateaus": [
            ("P1_R1", "14:00", "14:11", 0),  # 92.50 K
            ("P2_R1", "14:22", "14:33", 1),  # 91.24 K
            ("P3_R1", "14:50", "15:01", 2),  # 90.24 K
            ("P4_R1", "15:12", "15:23", 3),  # 87.38 K
            ("P5_R1", "15:40", "15:51", 5),  # 83.46 K
            ("P6_R1", "16:08", "16:19", 6),  # 80.62 K
            ("P7_R1", "16:24", "16:35", 7),  # 77.07 K
        ]
    },
    {
        "run_idx": 1,
        "run_id": "Run 2 (10/06/2026)",
        "file": "data_root/20260610.root",
        "date": (2026, 6, 10),
        "is_utc": True,
        "fbg_shift_s": 7200.0,
        "sens_s0": 18.260,
        "plateaus": [
            ("P1_R2", "14:03", "14:13", 1),  # 91.72 K
            ("P2_R2", "14:20", "14:30", 2),  # 90.38 K
            ("P3_R2", "14:45", "14:55", 3),  # 87.73 K
            ("P4_R2", "15:12", "15:23", 5),  # 83.51 K
            ("P5_R2", "15:38", "15:48", 6),  # 80.54 K
        ]
    },
    {
        "run_idx": 2,
        "run_id": "Run 3 (11/06/2026)",
        "file": "data_root/20260611.root",
        "date": (2026, 6, 11),
        "is_utc": False,
        "fbg_shift_s": 0.0,
        "sens_s0": 18.669,
        "plateaus": [
            ("P1_R3", "13:49", "13:59", 0),  # 92.47 K
            ("P2_R3", "14:12", "14:22", 1),  # 91.06 K
            ("P3_R3", "14:40", "14:50", 2),  # 89.47 K
            ("P4_R3", "15:10", "15:20", 3),  # 87.80 K
            ("P5_R3", "15:40", "15:50", 4),  # 85.79 K
            ("P6_R3", "16:09", "16:19", 5),  # 83.50 K
            ("P7_R3", "16:52", "17:02", 6),  # 80.84 K
            ("P8_R3", "17:10", "17:20", 7),  # 77.15 K
        ]
    }
]

plateau_data = []

for run in RUNS_CONFIG:
    with uproot.open(run["file"]) as f:
        peak_data = f["peak"].arrays(["t", "wav"], library="np")
        temp_data = f["temp"].arrays(["t", "temp"], library="np")

    t_temp = np.asarray(temp_data["t"], dtype=float).reshape(-1)
    t_peak = np.asarray(peak_data["t"][:, 0], dtype=float) + run["fbg_shift_s"]
    # Reference RTD-7 (index 6)
    temp_ref = np.asarray(temp_data["temp"][:, 6], dtype=float)

    # Sensor 0 (FBG-1, 1532 nm): average of P and S polarizations
    wav_raw = (peak_data["wav"][:, 0, 0] * 1e9 + peak_data["wav"][:, 1, 0] * 1e9) / 2.0
    good = (wav_raw > 1500) & np.isfinite(wav_raw)
    t_peak_clean, wav_clean = t_peak[good], wav_raw[good]

    dt_fbg = np.median(np.diff(t_peak_clean))
    n_win = max(1, int(round(1.0 / dt_fbg)))  # 1 s moving average
    sens_val = run["sens_s0"]
    fbg_mK_all = (wav_clean - np.mean(wav_clean)) * 1000.0 / (sens_val / 1000.0)
    fbg_smooth_all = pd.Series(fbg_mK_all).rolling(n_win, center=True, min_periods=1).mean().values

    y, m, d = run["date"]
    for name, t_start_str, t_end_str, col_idx in run["plateaus"]:
        h0, m0 = map(int, t_start_str.split(":"))
        hf, mf = map(int, t_end_str.split(":"))
        if not run["is_utc"]:
            h0 -= 2
            hf -= 2
        t0 = (datetime.datetime(y, m, d, h0, m0) - datetime.datetime(1970, 1, 1)).total_seconds()
        tf = (datetime.datetime(y, m, d, hf, mf) - datetime.datetime(1970, 1, 1)).total_seconds()
        t0_act = t0 + 120.0  # 120 s post-valve settling trim

        mT = (t_temp >= t0_act) & (t_temp <= tf)
        tT = t_temp[mT]
        T_raw = temp_ref[mT]

        t_min = (tT - t0_act) / 60.0
        T_mean = float(np.mean(T_raw))
        T_mK = (T_raw - T_mean) * 1000.0

        mW = (t_peak_clean >= t0 - 180.0) & (t_peak_clean <= tf + 180.0)
        tW = t_peak_clean[mW]
        fbg_sub = fbg_smooth_all[mW]

        # Apply constant physical lag TAU_LAG_S across all plateaus and subtract plateau mean
        fbg_at_rtd = np.interp(tT, tW - TAU_LAG_S, fbg_sub)
        fbg_rel = fbg_at_rtd - np.mean(fbg_at_rtd)

        diff_mK = fbg_rel - T_mK
        rms_diff = float(np.sqrt(np.mean(diff_mK**2)))

        plateau_data.append({
            "run_idx": run["run_idx"],
            "run_id": run["run_id"],
            "col_idx": col_idx,
            "name": name,
            "T_mean": T_mean,
            "t_min": t_min,
            "T_mK": T_mK,
            "fbg_rel": fbg_rel,
            "rms_diff": rms_diff
        })

# ==============================================================================
# FIGURE 1: 3-ROW x 8-COLUMN GRID OF ALL 20 PLATEAUS (ALIGNED BY TEMPERATURE)
# ==============================================================================
plt.rcParams.update({
    "font.size": 10.5,
    "font.family": "sans-serif",
    "axes.labelsize": 11.8,
    "axes.titlesize": 11.4,
    "xtick.labelsize": 10.2,
    "ytick.labelsize": 10.2
})

fig = plt.figure(figsize=(22.0, 9.2), dpi=300)
gs = GridSpec(3, 8, figure=fig, hspace=0.48, wspace=0.28)

row_headers = ["Run 1\n(09/06/2026)", "Run 2\n(10/06/2026)", "Run 3\n(11/06/2026)"]

# Track populated slots
populated = {(p["run_idx"], p["col_idx"]): p for p in plateau_data}

for r in range(3):
    for c in range(8):
        ax = fig.add_subplot(gs[r, c])
        if (r, c) not in populated:
            ax.axis("off")
            if (r, c) == (1, 0):
                # Put a clean, high-visibility legend in the empty Run 2 Col 0 slot
                leg_handles = [
                    plt.Line2D([0], [0], color="#1A365D", lw=2.8, label="Reference RTD 7\n" + r"($T_{\mathrm{RTD}} - \bar{T}_{\mathrm{RTD}}$)"),
                    plt.Line2D([0], [0], color="#C53030", lw=2.8, ls="--", label="PEEK-4 Sensor 1\n" + r"($T_{\mathrm{FBG}} - \bar{T}_{\mathrm{FBG}}$," + "\n" + r"$\Delta t_{\mathrm{lag}} = 10.5\ \mathrm{s}$)")
                ]
                ax.legend(handles=leg_handles, loc="center", bbox_to_anchor=(0.20, 0.5), frameon=True, framealpha=0.96,
                          edgecolor="#94A3B8", fontsize=11.8, handlelength=1.8, borderpad=0.55, labelspacing=0.65)
            continue

        p = populated[(r, c)]
        ax.plot(p["t_min"], p["T_mK"], color="#1A365D", lw=1.4, alpha=0.90, label="Reference RTD 7")
        ax.plot(p["t_min"], p["fbg_rel"], color="#C53030", lw=1.4, ls="--", alpha=0.92, label="PEEK-4 Sensor 1")

        ax.xaxis.set_major_locator(MultipleLocator(2))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))

        ax.set_facecolor("white")
        for spine in ax.spines.values():
            spine.set_edgecolor("#4A5568")
            spine.set_linewidth(1.1)

        title_str = f"{p['name']} ({p['T_mean']:.2f} K)\nRMS = {p['rms_diff']:.2f} mK"
        ax.set_title(title_str, fontweight="bold", color="#1A202C", fontsize=11.4, pad=5, linespacing=1.18)

        if r == 2 or ((r + 1, c) not in populated):
            ax.set_xlabel("Time in plateau (min)", fontweight="bold", fontsize=11.4, labelpad=3)
        if c == 0 or (r == 1 and c == 1) or ((r, c - 1) not in populated):
            ax.set_ylabel("T − T̄ (mK)", fontweight="bold", fontsize=12.6, labelpad=3)

        ax.grid(True, linestyle=":", alpha=0.45)

# Add row labels close to the left of the first column
for r in range(3):
    fig.text(0.078, 0.78 - r * 0.305, row_headers[r], fontsize=13.8, fontweight="bold",
             color="#1A365D", va="center", ha="center", rotation=90)

out_grid_png = os.path.join(OUTPUT_DIR, "peek4_s0_all_plateaus_3rows_rtd7.png")
out_grid_pdf = os.path.join(OUTPUT_DIR, "peek4_s0_all_plateaus_3rows_rtd7.pdf")
fig.savefig(out_grid_png, bbox_inches="tight")
fig.savefig(out_grid_pdf, bbox_inches="tight")
fig.savefig(os.path.join(PAPER_DIR, "peek4_s0_all_plateaus_3rows_rtd7.png"), bbox_inches="tight")
fig.savefig(os.path.join(PAPER_DIR, "peek4_s0_all_plateaus_3rows_rtd7.pdf"), bbox_inches="tight")
fig.savefig("/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559/peek4_s0_all_plateaus_3rows_rtd7.png", bbox_inches="tight")
plt.close(fig)

# ==============================================================================
# FIGURE 2: HISTOGRAM OF THE 20 PLATEAU RMS VALUES
# ==============================================================================
plt.rcParams.update({
    "font.size": 10.5,
    "font.family": "sans-serif",
    "axes.labelsize": 11.0,
    "axes.titlesize": 11.5,
    "xtick.labelsize": 10.0,
    "ytick.labelsize": 10.0,
    "legend.fontsize": 9.5
})

rms_all = np.array([p["rms_diff"] for p in plateau_data])
mean_rms = float(np.mean(rms_all))
med_rms = float(np.median(rms_all))
std_rms = float(np.std(rms_all, ddof=1))
n_under_5 = int(np.sum(rms_all <= 5.0))

fig2, ax2 = plt.subplots(figsize=(7.8, 4.8), dpi=300)

bins = np.arange(0.0, 14.0, 1.0)
counts, edges, patches = ax2.hist(
    rms_all, bins=bins, color="#2B6CB0", edgecolor="#1A365D", alpha=0.82, lw=1.2,
    label=f"All plateaus ($N = {len(rms_all)}$ across 3 runs)"
)

# Vertical reference lines
ax2.axvline(med_rms, color="#C53030", ls="-", lw=2.0,
            label=f"Median RMS = {med_rms:.2f} mK (Mean = {mean_rms:.2f} mK)")
ax2.axvline(5.0, color="#2F855A", ls="--", lw=1.8,
            label=f"5 mK reference ({n_under_5}/{len(rms_all)} plateaus, {100*n_under_5/len(rms_all):.0f}%)")

ax2.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})$ (mK)", fontweight="bold")
ax2.set_ylabel("Number of Plateaus", fontweight="bold")
ax2.set_title("PEEK-4 Sensor 1: Distribution of Tracking RMS Across All 20 Plateaus (RTD 7)", fontweight="bold", pad=10)
ax2.set_xlim(0.0, 13.5)
ax2.set_ylim(0, max(counts) + 1.5)
ax2.yaxis.get_major_locator().set_params(integer=True)
ax2.grid(True, linestyle=":", alpha=0.45)
ax2.legend(loc="upper right", frameon=True, framealpha=0.95, edgecolor="#CBD5E0")

plt.tight_layout()
out_hist_png = os.path.join(OUTPUT_DIR, "peek4_s0_rms_histogram_rtd7.png")
out_hist_pdf = os.path.join(OUTPUT_DIR, "peek4_s0_rms_histogram_rtd7.pdf")
fig2.savefig(out_hist_png, bbox_inches="tight")
fig2.savefig(out_hist_pdf, bbox_inches="tight")
fig2.savefig(os.path.join(PAPER_DIR, "peek4_s0_rms_histogram_rtd7.png"), bbox_inches="tight")
fig2.savefig(os.path.join(PAPER_DIR, "peek4_s0_rms_histogram_rtd7.pdf"), bbox_inches="tight")
plt.close(fig2)

print(f"Done! Median RMS = {med_rms:.2f} mK, Mean RMS = {mean_rms:.2f} +/- {std_rms:.2f} mK, <=5 mK: {n_under_5}/20")
