#!/usr/bin/env python3
"""
Generates the publication-ready figures for PEEK-4 Sensor 1 (FBG-2, lambda_B ~ 1535 nm)
across all 20 plateaus in Runs 1, 2, and 3:
1. 3-row x 8-column grid of all 20 plateaus aligned by temperature against reference RTD-8.
2. Histogram of the 20 tracking RMS values.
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

OUTPUT_DIR = "figures"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Sensor 1 uses RTD-8 (co-located reference sensor) and tau_lag = 10.5 s (or 12.0 s)
TAU_LAG_S = 10.5
RTD_IDX = 7  # RTD-8 (column 7)
RTD_NAME = "RTD-8"

RUNS_CONFIG = [
    {
        "run_idx": 0,
        "run_id": "Run 1 (09/06/2026)",
        "file": "data_root/20260609.root",
        "date": (2026, 6, 9),
        "is_utc": True,
        "fbg_shift_s": 7200.0,
        "sens_s1": 19.379,
        "plateaus": [
            ("P1_R1", "14:00", "14:11", 0),  # 92.50 K
            ("P2_R1", "14:22", "14:33", 1),  # 91.24 K
            ("P3_R1", "14:50", "15:01", 2),  # 90.24 K
            ("P4_R1", "15:12", "15:23", 3),  # 87.38 K
            ("P5_R1", "15:40", "15:51", 4),  # 83.46 K
            ("P6_R1", "16:08", "16:19", 5),  # 80.62 K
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
        "sens_s1": 19.977,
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
        "sens_s1": 19.372,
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

def filter_envelope_fbg2(y, window_size=301, threshold_nm=0.035):
    s = pd.Series(y)
    rolling_q90 = s.rolling(window=window_size, center=True, min_periods=1).quantile(0.90)
    dev = np.abs(s - rolling_q90)
    valid_mask = dev < threshold_nm
    s_clean = s.copy()
    s_clean[~valid_mask] = np.nan
    return s_clean.interpolate(method='linear', limit_direction='both').values

plateau_data = []

for run in RUNS_CONFIG:
    with uproot.open(run["file"]) as f:
        peak_data = f["peak"].arrays(["t", "wav"], library="np")
        temp_data = f["temp"].arrays(["t", "temp"], library="np")

    t_temp = np.asarray(temp_data["t"], dtype=float).reshape(-1)
    t_peak = np.asarray(peak_data["t"][:, 0], dtype=float) + run["fbg_shift_s"]
    temp_ref = np.asarray(temp_data["temp"][:, RTD_IDX], dtype=float)

    # Sensor 1 (FBG-2, 1535 nm): average of P and S polarizations
    wav_raw = (peak_data["wav"][:, 0, 1] * 1e9 + peak_data["wav"][:, 1, 1] * 1e9) / 2.0
    good = (wav_raw > 1500) & np.isfinite(wav_raw)
    t_peak_clean, wav_clean = t_peak[good], wav_raw[good]

    dt_fbg = np.median(np.diff(t_peak_clean))
    n_win = max(1, int(round(1.0 / dt_fbg)))
    sens_val = run["sens_s1"]

    y, m, d = run["date"]
    for name, t_start_str, t_end_str, col_idx in run["plateaus"]:
        h0, m0 = map(int, t_start_str.split(":"))
        hf, mf = map(int, t_end_str.split(":"))
        if not run["is_utc"]:
            h0 -= 2
            hf -= 2
        t0 = (datetime.datetime(y, m, d, h0, m0) - datetime.datetime(1970, 1, 1)).total_seconds()
        tf = (datetime.datetime(y, m, d, hf, mf) - datetime.datetime(1970, 1, 1)).total_seconds()
        t0_act = t0 + 120.0  # 120 s trim

        mT = (t_temp >= t0_act) & (t_temp <= tf)
        tT = t_temp[mT]
        T_raw = temp_ref[mT]

        t_min = (tT - t0_act) / 60.0
        T_mean = float(np.mean(T_raw))
        T_mK = (T_raw - T_mean) * 1000.0

        mW = (t_peak_clean >= t0 - 180.0) & (t_peak_clean <= tf + 180.0)
        tW = t_peak_clean[mW]
        wW = wav_clean[mW]
        wW_filt = filter_envelope_fbg2(wW)
        fbg_mK = (wW_filt - np.mean(wW_filt)) * 1000.0 / (sens_val / 1000.0)
        fbg_sub = pd.Series(fbg_mK).rolling(n_win, center=True, min_periods=1).mean().values

        # Apply constant physical lag TAU_LAG_S and center at 0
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

print(f"Loaded {len(plateau_data)} plateaus for PEEK-4 Sensor 1.")
rms_all = [p["rms_diff"] for p in plateau_data]
print(f"Median RMS = {np.median(rms_all):.2f} mK, Mean RMS = {np.mean(rms_all):.2f} +/- {np.std(rms_all):.2f} mK")
print(f"Below 20 mK: {sum(r < 20.0 for r in rms_all)}/{len(rms_all)} ({sum(r < 20.0 for r in rms_all)/len(rms_all)*100:.1f}%)")
print(f"Below 15 mK: {sum(r < 15.0 for r in rms_all)}/{len(rms_all)} ({sum(r < 15.0 for r in rms_all)/len(rms_all)*100:.1f}%)")

# =========================================================================
# FIGURE 1: 3-ROW x 8-COLUMN GRID
# =========================================================================
fig = plt.figure(figsize=(20, 9.2))
gs = GridSpec(3, 8, figure=fig, hspace=0.38, wspace=0.30,
              left=0.065, right=0.985, top=0.91, bottom=0.06)

axes = {}
for p in plateau_data:
    r = p["run_idx"]
    c = p["col_idx"]
    ax = fig.add_subplot(gs[r, c])
    axes[(r, c)] = ax

    ax.plot(p["t_min"], p["T_mK"], color="#1d3557", lw=1.3, label=f"Reference {RTD_NAME}\n($T_{{RTD}} - \\bar{{T}}_{{RTD}}$)")
    ax.plot(p["t_min"], p["fbg_rel"], color="#e63946", lw=1.2, ls="--",
            label=f"PEEK-4 Sensor 2\n($T_{{FBG}}, \\tau_{{lag}} = {TAU_LAG_S:.1f}\\ s$)")

    ax.set_title(f"\\textbf{{{p['name']}}} ($\\bar{{T}} = {p['T_mean']:.2f}\\ \\mathrm{{K}}$)\n\\textbf{{RMS = {p['rms_diff']:.2f} mK}}",
                 fontsize=8.5, pad=3)
    ax.set_xlabel("Time in plateau (min)", fontsize=7.5, labelpad=2)
    ax.set_ylabel(r"$T - \bar{T}\ (\mathrm{mK})$", fontsize=7.5, labelpad=2)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, ls=":", alpha=0.5)

# Empty slots: format slot (1, 0) with clean legend
ax_legend = fig.add_subplot(gs[1, 0])
ax_legend.axis("off")
handles, labels = axes[(0, 0)].get_legend_handles_labels()
ax_legend.legend(handles, labels, loc="center", bbox_to_anchor=(0.40, 0.50), fontsize=9.0, frameon=True,
                 facecolor="#f8f9fa", edgecolor="#ced4da", framealpha=0.95)

# Hide other empty slots
for (r, c) in [(1, 4), (1, 7)]:
    ax_empty = fig.add_subplot(gs[r, c])
    ax_empty.axis("off")

# Run labels on the far left
for r, run_label in enumerate(["Run 1\n(09/06/2026)", "Run 2\n(10/06/2026)", "Run 3\n(11/06/2026)"]):
    fig.text(0.015, 0.77 - r * 0.29, run_label, fontsize=10, fontweight="bold",
             va="center", ha="center", rotation=90, color="#1d3557")

fig.suptitle(f"PEEK-4 Sensor 2 ($\\lambda_B \\approx 1535\\ \\mathrm{{nm}}$): Intra-Plateau Temperature Tracking Across All 20 Plateaus (Runs 1--3, Reference {RTD_NAME}, $\\tau_{{\\mathrm{{lag}}}} = {TAU_LAG_S}\\ \\mathrm{{s}}$)",
             fontsize=12.5, fontweight="bold", y=0.975)

out_grid_pdf = os.path.join(OUTPUT_DIR, "peek4_s1_all_plateaus_3rows_rtd8.pdf")
out_grid_png = os.path.join(OUTPUT_DIR, "peek4_s1_all_plateaus_3rows_rtd8.png")
plt.savefig(out_grid_pdf, dpi=300)
plt.savefig(out_grid_png, dpi=300)
plt.close()
print(f"Saved: {out_grid_pdf} and {out_grid_png}")

# =========================================================================
# FIGURE 2: HISTOGRAM OF RMS TRACKING VALUES
# =========================================================================
fig2, ax2 = plt.subplots(figsize=(7, 4.8))
bins = np.linspace(0.0, 25.0, 26)
n_counts, _, patches = ax2.hist(rms_all, bins=bins, color="#457b9d", edgecolor="white", lw=1.2, rwidth=0.90)

med_val = np.median(rms_all)
mean_val = np.mean(rms_all)
std_val = np.std(rms_all)

ax2.axvline(med_val, color="#e63946", lw=2.0, ls="-", label=f"Median = {med_val:.2f} mK (Mean = {mean_val:.2f} mK)")
ax2.axvline(15.0, color="#2a9d8f", lw=1.8, ls="--", label=f"$\\leq 15\\ \\mathrm{{mK}}$: {sum(r <= 15.0 for r in rms_all)}/20 ({sum(r <= 15.0 for r in rms_all)/len(rms_all)*100:.0f}\\%)")
ax2.axvline(20.0, color="#e76f51", lw=1.8, ls=":", label=f"Target ($20\\ \\mathrm{{mK}}$): {sum(r <= 20.0 for r in rms_all)}/20 ({sum(r <= 20.0 for r in rms_all)/len(rms_all)*100:.0f}\\%)")

ax2.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})\ (\mathrm{mK})$", fontsize=11)
ax2.set_ylabel("Number of Plateaus", fontsize=11)
ax2.set_title(f"PEEK-4 Sensor 2 ($\\lambda_B \\approx 1535\\ \\mathrm{{nm}}$): Tracking Residual Distribution\n(All 20 Plateaus, Runs 1--3, Reference {RTD_NAME}, $\\tau_{{\\mathrm{{lag}}}} = {TAU_LAG_S}\\ \\mathrm{{s}}$)",
              fontsize=11.5, fontweight="bold", pad=10)
ax2.legend(fontsize=9.5, loc="upper right")
ax2.grid(True, ls=":", alpha=0.6)
ax2.set_xlim(0.0, 25.0)

out_hist_pdf = os.path.join(OUTPUT_DIR, "peek4_s1_rms_histogram_rtd8.pdf")
out_hist_png = os.path.join(OUTPUT_DIR, "peek4_s1_rms_histogram_rtd8.png")
fig2.tight_layout()
fig2.savefig(out_hist_pdf, dpi=300)
fig2.savefig(out_hist_png, dpi=300)
plt.close()
print(f"Saved: {out_hist_pdf} and {out_hist_png}")
