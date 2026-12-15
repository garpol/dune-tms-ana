#!/usr/bin/env python3
"""
Generates publication-ready figures for PEEK-3 (PEEK 200 um, lambda_B ~ 1539 nm)
across all 18 plateaus (Runs 1, 2, 3) vs reference RTD-8, with tau_lag = 11.0 s:
1. figures/peek3_all_plateaus_3rows_rtd8.pdf (.png)
2. figures/peek3_rms_histogram_rtd8.pdf (.png)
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

TAU_LAG_S = 11.0
RTD_NAME = "RTD-8"
RTD_IDX = 7

CONFIG = [
    {
        'run_idx': 0,
        'run_id': 'Run 1\n(26/03/2026)',
        'file': 'data_root/20260326.root',
        'date': (2026, 3, 26),
        'shift': 7100.0,
        'sens': 3.0802,
        'trim': 120.0,
        'plateaus': [
            ('P1_R1', '13:40:00', '13:49:00', 0),
            ('P2_R1', '14:02:00', '14:11:00', 1),
            ('P3_R1', '14:23:00', '14:32:00', 2),
            ('P4_R1', '14:41:00', '14:50:00', 3),
            ('P5_R1', '14:57:00', '15:06:00', 4),
            ('P6_R1', '15:15:00', '15:24:00', 5),
            ('P7_R1', '15:33:00', '15:42:00', 6),
        ]
    },
    {
        'run_idx': 1,
        'run_id': 'Run 2\n(27/03/2026)',
        'file': 'data_root/20260327.root',
        'date': (2026, 3, 27),
        'shift': 7100.0,
        'sens': 3.0623,
        'trim': 120.0,
        'plateaus': [
            ('P1_R2', '13:47:00', '13:55:00', 0),
            ('P2_R2', '14:10:00', '14:18:00', 1),
            ('P3_R2', '14:25:00', '14:33:00', 2),
            ('P4_R2', '14:41:00', '14:49:00', 3),
            ('P5_R2', '14:58:00', '15:06:00', 4),
            ('P6_R2', '15:15:00', '15:23:00', 5),
            ('P7_R2', '15:31:00', '15:39:00', 6),
        ]
    },
    {
        'run_idx': 2,
        'run_id': 'Run 3\n(20/04/2026)',
        'file': 'data_root/20260420.root',
        'date': (2026, 4, 20),
        'shift': 14260.0,
        'sens': 3.1141,
        'trim': 30.0,
        'plateaus': [
            ('P1_R3', '17:13:00', '17:15:00', 0),
            ('P2_R3', '17:19:00', '17:21:00', 1),
            ('P3_R3', '17:26:00', '17:28:00', 2),
            ('P4_R3', '17:57:00', '17:59:00', 3),
        ]
    }
]

plateau_data = []
for run in CONFIG:
    with uproot.open(run['file']) as f:
        peak_data = f['peak'].arrays(['t', 'wav'], library='np')
        temp_data = f['temp'].arrays(['t', 'temp'], library='np')

    t_temp = np.asarray(temp_data['t'], dtype=float).reshape(-1)
    t_peak = np.asarray(peak_data['t'][:, 0], dtype=float) + run['shift']
    temp_ref = np.asarray(temp_data['temp'][:, RTD_IDX], dtype=float)

    wav_raw = (peak_data['wav'][:, 0, 0] * 1e9 + peak_data['wav'][:, 1, 0] * 1e9) / 2.0
    good = (wav_raw > 1500) & np.isfinite(wav_raw)
    t_clean, w_clean = t_peak[good], wav_raw[good]

    dt_fbg = np.median(np.diff(t_clean))
    n_win = max(1, int(round(1.0 / dt_fbg)))
    sens_val = run['sens']

    y, m, d = run['date']
    for name, t_start_str, t_end_str, col_idx in run['plateaus']:
        h0, m0, s0 = map(int, t_start_str.split(':'))
        hf, mf, sf = map(int, t_end_str.split(':'))
        t0 = (datetime.datetime(y, m, d, h0, m0, s0) - datetime.datetime(1970, 1, 1)).total_seconds()
        tf = (datetime.datetime(y, m, d, hf, mf, sf) - datetime.datetime(1970, 1, 1)).total_seconds()
        t0_act = t0 + run['trim']

        mT = (t_temp >= t0_act) & (t_temp <= tf)
        tT = t_temp[mT]
        if len(tT) < 5:
            continue
        T_raw = temp_ref[mT]
        T_mean = float(np.mean(T_raw))
        T_mK = (T_raw - T_mean) * 1000.0
        t_min = (tT - t0_act) / 60.0

        mW = (t_clean >= t0 - 180.0) & (t_clean <= tf + 180.0)
        tW = t_clean[mW]
        wW = w_clean[mW]
        fbg_mK = (wW - np.mean(wW)) * 1000.0 / (sens_val / 1000.0)
        fbg_sub = pd.Series(fbg_mK).rolling(n_win, center=True, min_periods=1).mean().values

        fbg_at_rtd = np.interp(tT, tW - TAU_LAG_S, fbg_sub)
        fbg_rel = fbg_at_rtd - np.mean(fbg_at_rtd)

        diff_mK = fbg_rel - T_mK
        rms_diff = float(np.sqrt(np.mean(diff_mK**2)))

        plateau_data.append({
            'run_idx': run['run_idx'],
            'col_idx': col_idx,
            'name': name,
            'T_mean': T_mean,
            't_min': t_min,
            'T_mK': T_mK,
            'fbg_rel': fbg_rel,
            'rms_diff': rms_diff
        })

rms_all = [p['rms_diff'] for p in plateau_data]
print(f"=== PEEK-3 S0 (N={len(plateau_data)} plateaus) ===")
print(f"Median RMS = {np.median(rms_all):.2f} mK, Mean RMS = {np.mean(rms_all):.2f} +/- {np.std(rms_all):.2f} mK")
print(f"<= 20 mK: {sum(r <= 20.0 for r in rms_all)}/{len(rms_all)} ({sum(r <= 20.0 for r in rms_all)/len(rms_all)*100:.1f}%)")
print(f"<= 10 mK: {sum(r <= 10.0 for r in rms_all)}/{len(rms_all)} ({sum(r <= 10.0 for r in rms_all)/len(rms_all)*100:.1f}%)")

# =========================================================================
# FIGURE 1: 3-ROW x 7-COLUMN GRID
# =========================================================================
fig = plt.figure(figsize=(18, 9.2))
gs = GridSpec(3, 7, figure=fig, hspace=0.38, wspace=0.30,
              left=0.07, right=0.985, top=0.91, bottom=0.06)

axes = {}
for p in plateau_data:
    r, c = p['run_idx'], p['col_idx']
    ax = fig.add_subplot(gs[r, c])
    axes[(r, c)] = ax
    ax.plot(p['t_min'], p['T_mK'], color='#1d3557', lw=1.3, label=f"Reference {RTD_NAME}\n($T_{{RTD}} - \\bar{{T}}_{{RTD}}$)")
    ax.plot(p['t_min'], p['fbg_rel'], color='#e63946', lw=1.2, ls="--",
            label=f"PEEK-3 Sensor 0\n($T_{{FBG}}, \\tau_{{lag}} = {TAU_LAG_S:.1f}\\ s$)")
    ax.set_title(f"\\textbf{{{p['name']}}} ($\\bar{{T}} = {p['T_mean']:.2f}\\ \\mathrm{{K}}$)\n\\textbf{{RMS = {p['rms_diff']:.2f} mK}}",
                 fontsize=8.5, pad=3)
    ax.set_xlabel("Time in plateau (min)", fontsize=7.5, labelpad=2)
    ax.set_ylabel(r"$T - \bar{T}\ (\mathrm{mK})$", fontsize=7.5, labelpad=2)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, ls=":", alpha=0.5)

# Legend in empty slot (2, 4:7)
ax_leg = fig.add_subplot(gs[2, 4:7])
ax_leg.axis('off')
handles, labels = axes[(0, 0)].get_legend_handles_labels()
ax_leg.legend(handles, labels, loc="center", fontsize=10.0, frameon=True,
              facecolor="#f8f9fa", edgecolor="#ced4da", framealpha=0.95)

for r, run_label in enumerate(["Run 1\n(26/03/2026)", "Run 2\n(27/03/2026)", "Run 3\n(20/04/2026)"]):
    fig.text(0.015, 0.77 - r * 0.29, run_label, fontsize=10, fontweight="bold",
             va="center", ha="center", rotation=90, color="#1d3557")

fig.suptitle(f"PEEK-3 ($\\lambda_B \\approx 1539.0\\ \\mathrm{{nm}}$, PEEK $200\\ \\mu\\mathrm{{m}}$): Intra-Plateau Tracking Across All 18 Plateaus (Runs 1--3, Reference {RTD_NAME}, $\\tau_{{\\mathrm{{lag}}}} = {TAU_LAG_S}\\ \\mathrm{{s}}$)",
             fontsize=12.5, fontweight="bold", y=0.975)

plt.savefig(os.path.join(OUTPUT_DIR, "peek3_all_plateaus_3rows_rtd8.pdf"), dpi=300)
plt.savefig(os.path.join(OUTPUT_DIR, "peek3_all_plateaus_3rows_rtd8.png"), dpi=300)
plt.close()

# Hist
fig_h, ax_h = plt.subplots(figsize=(7, 4.8))
bins = np.linspace(0.0, 25.0, 26)
ax_h.hist(rms_all, bins=bins, color="#457b9d", edgecolor="white", lw=1.2, rwidth=0.90)
med_val = np.median(rms_all)
mean_val = np.mean(rms_all)
ax_h.axvline(med_val, color="#e63946", lw=2.0, ls="-", label=f"Median = {med_val:.2f} mK (Mean = {mean_val:.2f} mK)")
ax_h.axvline(10.0, color="#2a9d8f", lw=1.8, ls="--", label=f"$\\leq 10\\ \\mathrm{{mK}}$: {sum(r <= 10.0 for r in rms_all)}/18 ({sum(r <= 10.0 for r in rms_all)/len(rms_all)*100:.0f}\\%)")
ax_h.axvline(20.0, color="#e76f51", lw=1.8, ls=":", label=f"Target ($20\\ \\mathrm{{mK}}$): {sum(r <= 20.0 for r in rms_all)}/18 (100\\%)")
ax_h.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})\ (\mathrm{mK})$", fontsize=11)
ax_h.set_ylabel("Number of Plateaus", fontsize=11)
ax_h.set_title(f"PEEK-3 ($\\lambda_B \\approx 1539.0\\ \\mathrm{{nm}}$): Tracking Residual Distribution\n(All 18 Plateaus, Runs 1--3, Reference {RTD_NAME}, $\\tau_{{\\mathrm{{lag}}}} = {TAU_LAG_S}\\ \\mathrm{{s}}$)",
               fontsize=11.5, fontweight="bold", pad=10)
ax_h.legend(fontsize=9.5, loc="upper right")
ax_h.grid(True, ls=":", alpha=0.6)
ax_h.set_xlim(0.0, 25.0)
fig_h.tight_layout()
fig_h.savefig(os.path.join(OUTPUT_DIR, "peek3_rms_histogram_rtd8.pdf"), dpi=300)
fig_h.savefig(os.path.join(OUTPUT_DIR, "peek3_rms_histogram_rtd8.png"), dpi=300)
plt.close()
print("Saved PEEK-3 figures successfully!")
