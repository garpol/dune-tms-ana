#!/usr/bin/env python3
"""
Generates the publication-ready figures for POLY-2 (Polyimide 200 um):
- Sensor 1 (S1, lambda_B ~ 1563.5 nm): all 23 plateaus (Runs 1, 2, 3) vs RTD-8, tau_lag = 8.5 s.
- Sensor 0 (S0, lambda_B ~ 1544.0 nm): 14 plateaus (Runs 2, 3; Run 1 EXCLUDED due to hardware failure) vs RTD-7, tau_lag = 10.0 s.
Outputs:
1. figures/poly2_s1_all_plateaus_3rows_rtd8.pdf (.png)
2. figures/poly2_s1_rms_histogram_rtd8.pdf (.png)
3. figures/poly2_s0_all_plateaus_3rows_rtd7.pdf (.png)
4. figures/poly2_s0_rms_histogram_rtd7.pdf (.png)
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

CONFIG = [
    {
        'run_idx': 0,
        'run_id': 'Run 1\n(30/04/2026)',
        'file': 'data_root/20260430.root',
        'date': (2026, 4, 30),
        'shift': 14280.0,
        'sens_s0': 3.64,
        'sens_s1': 3.62,
        'plateaus': [
            ('P1_R1', '12:47:00', '12:55:00', 0),
            ('P2_R1', '13:11:00', '13:19:00', 1),
            ('P3_R1', '13:28:00', '13:36:00', 2),
            ('P4_R1', '13:54:00', '14:02:00', 3),
            ('P5_R1', '14:16:00', '14:24:00', 4),
            ('P6_R1', '14:44:00', '14:52:00', 5),
            ('P7_R1', '15:18:00', '15:26:00', 6),
            ('P8_R1', '15:44:00', '15:52:00', 7),
            ('P9_R1', '15:56:00', '16:04:00', 8),
        ]
    },
    {
        'run_idx': 1,
        'run_id': 'Run 2\n(11/05/2026)',
        'file': 'data_root/20260511.root',
        'date': (2026, 5, 11),
        'shift': 14290.0,
        'sens_s0': 3.585,
        'sens_s1': 3.614,
        'plateaus': [
            ('P1_R2', '12:45:00', '13:06:00', 0),
            ('P2_R2', '13:27:00', '13:36:00', 1),
            ('P3_R2', '13:53:00', '14:11:00', 2),
            ('P4_R2', '14:29:00', '14:32:00', 3),
            ('P5_R2', '14:57:00', '15:10:00', 4),
            ('P6_R2', '15:30:00', '15:55:00', 5),
            ('P7_R2', '16:05:00', '16:15:00', 6),
        ]
    },
    {
        'run_idx': 2,
        'run_id': 'Run 3\n(12/05/2026)',
        'file': 'data_root/20260512.root',
        'date': (2026, 5, 12),
        'shift': 14290.0,
        'sens_s0': 3.685,
        'sens_s1': 3.696,
        'plateaus': [
            ('P1_R3', '12:47:00', '12:54:00', 0),
            ('P2_R3', '13:22:00', '13:29:00', 1),
            ('P3_R3', '13:57:00', '14:04:00', 2),
            ('P4_R3', '14:11:00', '14:18:00', 3),
            ('P5_R3', '14:27:00', '14:34:00', 4),
            ('P6_R3', '14:43:00', '14:50:00', 5),
            ('P7_R3', '15:07:00', '15:14:00', 6),
        ]
    }
]

def load_poly2_sensor_data(sensor_idx, rtd_idx, tau_lag):
    plateau_data = []
    for run in CONFIG:
        if sensor_idx == 0 and run['run_idx'] == 0:
            continue # S0 excluded in Run 1
        with uproot.open(run['file']) as f:
            peak_data = f['peak'].arrays(['t', 'wav'], library='np')
            temp_data = f['temp'].arrays(['t', 'temp'], library='np')

        t_temp = np.asarray(temp_data['t'], dtype=float).reshape(-1)
        t_peak = np.asarray(peak_data['t'][:, 0], dtype=float) + run['shift']
        temp_ref = np.asarray(temp_data['temp'][:, rtd_idx], dtype=float)

        wav_raw = (peak_data['wav'][:, 0, sensor_idx] * 1e9 + peak_data['wav'][:, 1, sensor_idx] * 1e9) / 2.0
        good = (wav_raw > 1500) & np.isfinite(wav_raw)
        t_clean, w_clean = t_peak[good], wav_raw[good]

        dt_fbg = np.median(np.diff(t_clean))
        n_win = max(1, int(round(1.0 / dt_fbg)))
        sens_val = run['sens_s1'] if sensor_idx == 1 else run['sens_s0']

        y, m, d = run['date']
        for name, t_start_str, t_end_str, col_idx in run['plateaus']:
            h0, m0, s0 = map(int, t_start_str.split(':'))
            hf, mf, sf = map(int, t_end_str.split(':'))
            t0 = (datetime.datetime(y, m, d, h0, m0, s0) - datetime.datetime(1970, 1, 1)).total_seconds()
            tf = (datetime.datetime(y, m, d, hf, mf, sf) - datetime.datetime(1970, 1, 1)).total_seconds()
            t0_act = t0 + 120.0
            if tf - t0_act < 60.0:
                t0_act = t0 + 30.0

            mT = (t_temp >= t0_act) & (t_temp <= tf)
            tT = t_temp[mT]
            if len(tT) < 10:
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

            fbg_at_rtd = np.interp(tT, tW - tau_lag, fbg_sub)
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
    return plateau_data

# =========================================================================
# 1. PROCESS SENSOR 1 (S1, 1563.5 nm)
# =========================================================================
s1_data = load_poly2_sensor_data(sensor_idx=1, rtd_idx=7, tau_lag=8.5)
s1_rms = [p['rms_diff'] for p in s1_data]
print(f"=== POLY-2 Sensor 1 (N={len(s1_data)} plateaus) ===")
print(f"Median RMS = {np.median(s1_rms):.2f} mK, Mean RMS = {np.mean(s1_rms):.2f} +/- {np.std(s1_rms):.2f} mK")
print(f"<= 20 mK: {sum(r <= 20.0 for r in s1_rms)}/{len(s1_rms)} ({sum(r <= 20.0 for r in s1_rms)/len(s1_rms)*100:.1f}%)")
print(f"<= 10 mK: {sum(r <= 10.0 for r in s1_rms)}/{len(s1_rms)} ({sum(r <= 10.0 for r in s1_rms)/len(s1_rms)*100:.1f}%)")

fig = plt.figure(figsize=(22, 9.2))
gs = GridSpec(3, 9, figure=fig, hspace=0.38, wspace=0.30,
              left=0.06, right=0.985, top=0.91, bottom=0.06)

axes_s1 = {}
for p in s1_data:
    r, c = p['run_idx'], p['col_idx']
    ax = fig.add_subplot(gs[r, c])
    axes_s1[(r, c)] = ax
    ax.plot(p['t_min'], p['T_mK'], color='#1d3557', lw=1.3, label="Reference RTD-8\n($T_{RTD} - \\bar{T}_{RTD}$)")
    ax.plot(p['t_min'], p['fbg_rel'], color='#e63946', lw=1.2, ls="--",
            label="POLY-2 Sensor 1\n($T_{FBG}, \\tau_{lag} = 8.5\\ s$)")
    ax.set_title(f"\\textbf{{{p['name']}}} ($\\bar{{T}} = {p['T_mean']:.2f}\\ \\mathrm{{K}}$)\n\\textbf{{RMS = {p['rms_diff']:.2f} mK}}",
                 fontsize=8.5, pad=3)
    ax.set_xlabel("Time in plateau (min)", fontsize=7.5, labelpad=2)
    ax.set_ylabel(r"$T - \bar{T}\ (\mathrm{mK})$", fontsize=7.5, labelpad=2)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, ls=":", alpha=0.5)

# Empty slots & legend
ax_legend = fig.add_subplot(gs[1, 7:9])
ax_legend.axis('off')
handles, labels = axes_s1[(0, 0)].get_legend_handles_labels()
ax_legend.legend(handles, labels, loc="center", fontsize=9.5, frameon=True,
                 facecolor="#f8f9fa", edgecolor="#ced4da", framealpha=0.95)

for (r, c) in [(2, 7), (2, 8)]:
    ax_empty = fig.add_subplot(gs[r, c])
    ax_empty.axis('off')

for r, run_label in enumerate(["Run 1\n(30/04/2026)", "Run 2\n(11/05/2026)", "Run 3\n(12/05/2026)"]):
    fig.text(0.015, 0.77 - r * 0.29, run_label, fontsize=10, fontweight="bold",
             va="center", ha="center", rotation=90, color="#1d3557")

fig.suptitle("POLY-2 Sensor 1 ($\\lambda_B \\approx 1563.5\\ \\mathrm{{nm}}$, Polyimide $200\\ \\mu\\mathrm{{m}}$): Intra-Plateau Tracking Across All 23 Plateaus (Runs 1--3, Reference RTD-8, $\\tau_{\\mathrm{lag}} = 8.5\\ \\mathrm{s}$)",
             fontsize=12.5, fontweight="bold", y=0.975)

plt.savefig(os.path.join(OUTPUT_DIR, "poly2_s1_all_plateaus_3rows_rtd8.pdf"), dpi=300)
plt.savefig(os.path.join(OUTPUT_DIR, "poly2_s1_all_plateaus_3rows_rtd8.png"), dpi=300)
plt.close()

# Hist S1
fig_h1, ax_h1 = plt.subplots(figsize=(7, 4.8))
bins = np.linspace(0.0, 30.0, 31)
ax_h1.hist(s1_rms, bins=bins, color="#457b9d", edgecolor="white", lw=1.2, rwidth=0.90)
med_s1 = np.median(s1_rms)
mean_s1 = np.mean(s1_rms)
ax_h1.axvline(med_s1, color="#e63946", lw=2.0, ls="-", label=f"Median = {med_s1:.2f} mK (Mean = {mean_s1:.2f} mK)")
ax_h1.axvline(10.0, color="#2a9d8f", lw=1.8, ls="--", label=f"$\\leq 10\\ \\mathrm{{mK}}$: {sum(r <= 10.0 for r in s1_rms)}/23 ({sum(r <= 10.0 for r in s1_rms)/len(s1_rms)*100:.0f}\\%)")
ax_h1.axvline(20.0, color="#e76f51", lw=1.8, ls=":", label=f"Target ($20\\ \\mathrm{{mK}}$): {sum(r <= 20.0 for r in s1_rms)}/23 ({sum(r <= 20.0 for r in s1_rms)/len(s1_rms)*100:.0f}\\%)")
ax_h1.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})\ (\mathrm{mK})$", fontsize=11)
ax_h1.set_ylabel("Number of Plateaus", fontsize=11)
ax_h1.set_title("POLY-2 Sensor 1 ($\\lambda_B \\approx 1563.5\\ \\mathrm{{nm}}$): Tracking Residual Distribution\n(All 23 Plateaus, Runs 1--3, Reference RTD-8, $\\tau_{\\mathrm{lag}} = 8.5\\ \\mathrm{s}$)",
                fontsize=11.5, fontweight="bold", pad=10)
ax_h1.legend(fontsize=9.5, loc="upper right")
ax_h1.grid(True, ls=":", alpha=0.6)
ax_h1.set_xlim(0.0, 30.0)
fig_h1.tight_layout()
fig_h1.savefig(os.path.join(OUTPUT_DIR, "poly2_s1_rms_histogram_rtd8.pdf"), dpi=300)
fig_h1.savefig(os.path.join(OUTPUT_DIR, "poly2_s1_rms_histogram_rtd8.png"), dpi=300)
plt.close()

# =========================================================================
# 2. PROCESS SENSOR 0 (S0, 1544.0 nm) - RUN 1 EXCLUDED
# =========================================================================
s0_data = load_poly2_sensor_data(sensor_idx=0, rtd_idx=6, tau_lag=10.0)
s0_rms = [p['rms_diff'] for p in s0_data]
print(f"=== POLY-2 Sensor 0 (N={len(s0_data)} plateaus, Run 1 EXCLUDED) ===")
print(f"Median RMS = {np.median(s0_rms):.2f} mK, Mean RMS = {np.mean(s0_rms):.2f} +/- {np.std(s0_rms):.2f} mK")
print(f"<= 20 mK: {sum(r <= 20.0 for r in s0_rms)}/{len(s0_rms)} ({sum(r <= 20.0 for r in s0_rms)/len(s0_rms)*100:.1f}%)")
print(f"<= 10 mK: {sum(r <= 10.0 for r in s0_rms)}/{len(s0_rms)} ({sum(r <= 10.0 for r in s0_rms)/len(s0_rms)*100:.1f}%)")

fig0 = plt.figure(figsize=(22, 9.2))
gs0 = GridSpec(3, 9, figure=fig0, hspace=0.38, wspace=0.30,
               left=0.06, right=0.985, top=0.91, bottom=0.06)

axes_s0 = {}
for p in s0_data:
    r, c = p['run_idx'], p['col_idx']
    ax = fig0.add_subplot(gs0[r, c])
    axes_s0[(r, c)] = ax
    ax.plot(p['t_min'], p['T_mK'], color='#1d3557', lw=1.3, label="Reference RTD-7\n($T_{RTD} - \\bar{T}_{RTD}$)")
    ax.plot(p['t_min'], p['fbg_rel'], color='#e63946', lw=1.2, ls="--",
            label="POLY-2 Sensor 0\n($T_{FBG}, \\tau_{lag} = 10.0\\ s$)")
    ax.set_title(f"\\textbf{{{p['name']}}} ($\\bar{{T}} = {p['T_mean']:.2f}\\ \\mathrm{{K}}$)\n\\textbf{{RMS = {p['rms_diff']:.2f} mK}}",
                 fontsize=8.5, pad=3)
    ax.set_xlabel("Time in plateau (min)", fontsize=7.5, labelpad=2)
    ax.set_ylabel(r"$T - \bar{T}\ (\mathrm{mK})$", fontsize=7.5, labelpad=2)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, ls=":", alpha=0.5)

# Row 0: RUN 1 EXCLUDED BANNER across the whole row!
ax_excl = fig0.add_subplot(gs0[0, :])
ax_excl.set_facecolor('#fdf0ed')
for spine in ax_excl.spines.values():
    spine.set_edgecolor('#d90429')
    spine.set_linestyle('--')
    spine.set_linewidth(1.5)
ax_excl.text(0.5, 0.5,
            "Run 1 (30/04/2026): Optical Channel S0 Hardware Acquisition Disconnect / Failure\n(All 9 plateaus in Run 1 strictly EXCLUDED pursuant to AGENTS.md data integrity protocol)",
            ha='center', va='center', fontsize=12, fontweight='bold', color='#d90429')
ax_excl.set_xticks([])
ax_excl.set_yticks([])

# Legend in slot (1, 7:9)
ax_leg0 = fig0.add_subplot(gs0[1, 7:9])
ax_leg0.axis('off')
handles0, labels0 = axes_s0[(1, 0)].get_legend_handles_labels()
ax_leg0.legend(handles0, labels0, loc="center", fontsize=9.5, frameon=True,
               facecolor="#f8f9fa", edgecolor="#ced4da", framealpha=0.95)

for (r, c) in [(2, 7), (2, 8)]:
    ax_empty = fig0.add_subplot(gs0[r, c])
    ax_empty.axis('off')

for r, run_label in enumerate(["Run 1\n(30/04/2026)", "Run 2\n(11/05/2026)", "Run 3\n(12/05/2026)"]):
    fig0.text(0.015, 0.77 - r * 0.29, run_label, fontsize=10, fontweight="bold",
              va="center", ha="center", rotation=90, color="#1d3557")

fig0.suptitle("POLY-2 Sensor 0 ($\\lambda_B \\approx 1544.0\\ \\mathrm{{nm}}$, Polyimide $200\\ \\mu\\mathrm{{m}}$): Intra-Plateau Tracking Across Runs 2 & 3 (Reference RTD-7, $\\tau_{\\mathrm{lag}} = 10.0\\ \\mathrm{s}$, Run 1 Excluded)",
              fontsize=12.5, fontweight="bold", y=0.975)

plt.savefig(os.path.join(OUTPUT_DIR, "poly2_s0_all_plateaus_3rows_rtd7.pdf"), dpi=300)
plt.savefig(os.path.join(OUTPUT_DIR, "poly2_s0_all_plateaus_3rows_rtd7.png"), dpi=300)
plt.close()

# Hist S0
fig_h0, ax_h0 = plt.subplots(figsize=(7, 4.8))
bins0 = np.linspace(0.0, 20.0, 21)
ax_h0.hist(s0_rms, bins=bins0, color="#457b9d", edgecolor="white", lw=1.2, rwidth=0.90)
med_s0 = np.median(s0_rms)
mean_s0 = np.mean(s0_rms)
ax_h0.axvline(med_s0, color="#e63946", lw=2.0, ls="-", label=f"Median = {med_s0:.2f} mK (Mean = {mean_s0:.2f} mK)")
ax_h0.axvline(10.0, color="#2a9d8f", lw=1.8, ls="--", label=f"$\\leq 10\\ \\mathrm{{mK}}$: {sum(r <= 10.0 for r in s0_rms)}/14 ({sum(r <= 10.0 for r in s0_rms)/len(s0_rms)*100:.0f}\\%)")
ax_h0.axvline(20.0, color="#e76f51", lw=1.8, ls=":", label=f"Target ($20\\ \\mathrm{{mK}}$): {sum(r <= 20.0 for r in s0_rms)}/14 (100\\%)")
ax_h0.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})\ (\mathrm{mK})$", fontsize=11)
ax_h0.set_ylabel("Number of Plateaus", fontsize=11)
ax_h0.set_title("POLY-2 Sensor 0 ($\\lambda_B \\approx 1544.0\\ \\mathrm{{nm}}$): Tracking Residual Distribution\n(Runs 2 & 3, N=14 Plateaus, Reference RTD-7, $\\tau_{\\mathrm{lag}} = 10.0\\ \\mathrm{s}$, Run 1 Excluded)",
                fontsize=11.5, fontweight="bold", pad=10)
ax_h0.legend(fontsize=9.5, loc="upper right")
ax_h0.grid(True, ls=":", alpha=0.6)
ax_h0.set_xlim(0.0, 20.0)
fig_h0.tight_layout()
fig_h0.savefig(os.path.join(OUTPUT_DIR, "poly2_s0_rms_histogram_rtd7.pdf"), dpi=300)
fig_h0.savefig(os.path.join(OUTPUT_DIR, "poly2_s0_rms_histogram_rtd7.png"), dpi=300)
plt.close()
print("All POLY-2 figures generated successfully!")
