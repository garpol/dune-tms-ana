#!/usr/bin/env python3
"""
Generates publication-ready figures for DW-3 (ORMOCER-T, 200 um)
across all plateaus (Runs 1, 2, 3) vs reference RTD-7:
Sensors:
  - Sensor 1 (1543.1 nm): tau_lag = 4.0 s, N=19 plateaus
  - Sensor 2 (1548.8 nm): tau_lag = 1.0 s, N=19 plateaus
  - Sensor 3 (1554.7 nm): tau_lag = 2.0 s, N=19 plateaus
  - Sensor 4 (1560.5 nm): tau_lag = 1.5 s, N=14 plateaus (Run 1 excluded banner)

Outputs:
  - figures/dw3_s{1..4}_all_plateaus_3rows_rtd7.pdf (.png)
  - figures/dw3_s{1..4}_rms_histogram_rtd7.pdf (.png)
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
BRAIN_DIR = "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559"
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(BRAIN_DIR, exist_ok=True)

RTD_NAME = "RTD-7"
RTD_IDX = 6  # RTD-7 in 0-indexed array

CONFIG = [
    {
        'run_idx': 0,
        'run_id': 'Run 1\n(02/02/2026)',
        'file': 'data_root/20260202.root',
        'date': (2026, 2, 2),
        'shift': 3600.0 - 103.0,
        'sens': [4.654, 4.673, 4.797, np.nan],  # S4 not acquired in Run 1 (reference/sensitivity.csv)
        'trim': 30.0,
        'plateaus': [
            ('P1_R1', '16:57:00', '17:01:00', 0),
            ('P2_R1', '17:08:00', '17:12:00', 1),
            ('P3_R1', '17:17:00', '17:21:00', 2),
            ('P4_R1', '17:26:00', '17:30:00', 3),
            ('P5_R1', '17:46:00', '17:50:00', 4),
        ]
    },
    {
        'run_idx': 1,
        'run_id': 'Run 2\n(04/02/2026)',
        'file': 'data_root/20260204.root',
        'date': (2026, 2, 4),
        'shift': 7200.0 - 100.0,
        'sens': [4.65, 4.70, 4.79, 4.79],
        'trim': 120.0,
        'plateaus': [
            ('P1_R2', '15:15:00', '15:22:00', 0),
            ('P2_R2', '15:36:00', '15:43:00', 1),
            ('P3_R2', '15:53:00', '16:00:00', 2),
            ('P4_R2', '16:10:00', '16:17:00', 3),
            ('P5_R2', '16:28:00', '16:35:00', 4),
            ('P6_R2', '16:49:00', '16:56:00', 5),
            ('P7_R2', '17:08:00', '17:15:00', 6),
        ]
    },
    {
        'run_idx': 2,
        'run_id': 'Run 3\n(11/02/2026)',
        'file': 'data_root/20260211.root',
        'date': (2026, 2, 11),
        'shift': 7200.0 - 100.0,
        'sens': [4.733, 4.64, 4.737, 4.691],  # reference/sensitivity.csv (Mean)
        'trim': 120.0,
        'plateaus': [
            ('P1_R3', '15:59:00', '16:05:00', 0),
            ('P2_R3', '16:14:00', '16:20:00', 1),
            ('P3_R3', '16:28:00', '16:34:00', 2),
            ('P4_R3', '16:46:00', '16:52:00', 3),
            ('P5_R3', '17:01:00', '17:07:00', 4),
            ('P6_R3', '17:18:00', '17:24:00', 5),
            ('P7_R3', '17:35:00', '17:41:00', 6),
        ]
    },
]

def epoch(y, m, d, hms):
    h, mi, s = map(int, hms.split(':'))
    return (datetime.datetime(y, m, d, h, mi, s) - datetime.datetime(1970, 1, 1)).total_seconds()

# Pre-load all runs
print("Loading DW-3 ROOT files into memory...", flush=True)
run_data = []
for run in CONFIG:
    with uproot.open(run['file']) as f:
        peak = f['peak'].arrays(['t', 'wav'], library='np')
        temp = f['temp'].arrays(['t', 'temp'], library='np')
    t_temp = np.asarray(temp['t'], dtype=float).reshape(-1)
    temp_ref = np.asarray(temp['temp'][:, RTD_IDX], dtype=float)
    t_peak = np.asarray(peak['t'][:, 0], dtype=float) + run['shift']
    wav = peak['wav']
    y, m, d = run['date']
    win = [(epoch(y, m, d, a) - 5.0, epoch(y, m, d, b) + 5.0) for _, a, b, _ in run['plateaus']]

    def clean_pol(arr):
        c = arr.astype(float).copy()
        c[~np.isfinite(c) | (c < 1500.0)] = np.nan
        if np.sum(np.isfinite(c)) > 100:
            c[np.abs(c - np.nanmedian(c)) > 0.25] = np.nan
        for ts0, ts1 in win:
            mk = (t_peak >= ts0) & (t_peak <= ts1)
            sub = c[mk]
            if np.sum(np.isfinite(sub)) > 10:
                med = np.nanmedian(sub)
                mad = np.nanmedian(np.abs(sub - med))
                lim = max(0.012, 3.5 * 1.4826 * mad)
                sub[np.abs(sub - med) > lim] = np.nan
                c[mk] = sub
        return c

    sensor_fbg = []
    for s in range(4):
        p0 = clean_pol(wav[:, 0, s] * 1e9)
        p1 = clean_pol(wav[:, 1, s] * 1e9)
        with np.errstate(all='ignore'):
            w = np.nanmean(np.vstack([p0, p1]), axis=0)
        good = np.isfinite(w)
        tg, wg = t_peak[good], w[good]
        n_win = max(1, int(round(1.0 / np.median(np.diff(tg))))) if len(tg) > 10 else 1
        sensor_fbg.append({
            'tg': tg,
            'wg': wg,
            'n_win': n_win,
            'sens': run['sens'][s]
        })

    run_data.append({
        't_temp': t_temp,
        'temp_ref': temp_ref,
        'sensor_fbg': sensor_fbg,
        'config': run
    })

def process_dw3_sensor(s_idx, s_name, wl_str, tau_lag):
    print(f"\nProcessing DW-3 {s_name} ({wl_str}) with tau_lag = {tau_lag:.1f} s ...", flush=True)
    plateau_data = []

    for r_idx, rd in enumerate(run_data):
        run = rd['config']
        if s_idx == 3 and r_idx == 0:
            # S4 not acquired in Run 1
            continue

        t_temp = rd['t_temp']
        temp_ref = rd['temp_ref']
        sfbg = rd['sensor_fbg'][s_idx]
        tg, wg, n_win, sens_val = sfbg['tg'], sfbg['wg'], sfbg['n_win'], sfbg['sens']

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

            mW = (tg >= t0 - 180.0) & (tg <= tf + 180.0)
            tW = tg[mW]
            wW = wg[mW]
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

    rms_all = [p['rms_diff'] for p in plateau_data]
    n_tot = len(plateau_data)
    med_val = np.median(rms_all)
    mean_val = np.mean(rms_all)
    std_val = np.std(rms_all)
    n_le10 = sum(r <= 10.0 for r in rms_all)
    n_le20 = sum(r <= 20.0 for r in rms_all)
    print(f"=== DW-3 {s_name} (N={n_tot}) ===")
    print(f"Median RMS = {med_val:.2f} mK, Mean RMS = {mean_val:.2f} +/- {std_val:.2f} mK")
    print(f"<= 10 mK: {n_le10}/{n_tot} ({n_le10/n_tot*100:.1f}%), <= 20 mK: {n_le20}/{n_tot} ({n_le20/n_tot*100:.1f}%)")

    # 1. 3-ROW GRID PLOT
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
                label=f"DW-3 {s_name}\n($T_{{FBG}}, \\tau_{{lag}} = {tau_lag:.1f}\\ s$)")
        ax.set_title(f"{p['name']} ($\\bar{{T}} = {p['T_mean']:.2f}\\ \\mathrm{{K}}$)\nRMS = {p['rms_diff']:.2f} mK",
                     fontsize=8.5, pad=3, fontweight='bold')
        ax.set_xlabel("Time in plateau (min)", fontsize=7.5, labelpad=2)
        ax.set_ylabel(r"$T - \bar{T}\ (\mathrm{mK})$", fontsize=7.5, labelpad=2)
        ax.tick_params(labelsize=7.5)
        ax.grid(True, ls=":", alpha=0.5)

    if s_idx == 3:
        # S4 Run 1 excluded banner across cols 0..4
        ax_excl = fig.add_subplot(gs[0, :5])
        ax_excl.set_facecolor('#fdf0ed')
        for spine in ax_excl.spines.values():
            spine.set_edgecolor('#d90429')
            spine.set_linestyle('--')
            spine.set_linewidth(1.5)
        ax_excl.text(0.5, 0.5,
                     "Run 1 (02/02/2026): Sensor 4 not acquired (only 3 FBGs in range at that date)\n(Excluded pursuant to AGENTS.md data integrity protocol)",
                     ha='center', va='center', fontsize=11, fontweight='bold', color='#d90429')
        ax_excl.set_xticks([])
        ax_excl.set_yticks([])

    # Legend in empty slot (0, 5:7)
    ax_leg = fig.add_subplot(gs[0, 5:7])
    ax_leg.axis('off')
    # get handles from one of the active axes
    first_active = list(axes.values())[0]
    handles, labels = first_active.get_legend_handles_labels()
    ax_leg.legend(handles, labels, loc="center", fontsize=9.5, frameon=True,
                  facecolor="#f8f9fa", edgecolor="#ced4da", framealpha=0.95)

    for r, run_label in enumerate(["Run 1\n(02/02/2026)", "Run 2\n(04/02/2026)", "Run 3\n(11/02/2026)"]):
        fig.text(0.015, 0.77 - r * 0.29, run_label, fontsize=10, fontweight="bold",
                 va="center", ha="center", rotation=90, color="#1d3557")

    fig.suptitle(f"DW-3 {s_name} ({wl_str}, Ormocer-T $200\\ \\mu\\mathrm{{m}}$): Intra-Plateau Tracking Across Plateaus (Runs 1--3, Reference {RTD_NAME}, $\\tau_{{\\mathrm{{lag}}}} = {tau_lag:.1f}\\ \\mathrm{{s}}$)",
                 fontsize=12.0, fontweight="bold", y=0.975)

    s_tag = f"s{s_idx+1}"
    grid_pdf = os.path.join(OUTPUT_DIR, f"dw3_{s_tag}_all_plateaus_3rows_rtd7.pdf")
    grid_png = os.path.join(OUTPUT_DIR, f"dw3_{s_tag}_all_plateaus_3rows_rtd7.png")
    plt.savefig(grid_pdf, dpi=300)
    plt.savefig(grid_png, dpi=300)
    plt.savefig(os.path.join(BRAIN_DIR, f"dw3_{s_tag}_all_plateaus_3rows_rtd7.png"), dpi=300)
    plt.close()

    # 2. HISTOGRAM
    fig_h, ax_h = plt.subplots(figsize=(7, 4.8))
    max_x = max(25.0, np.percentile(rms_all, 95) * 1.25)
    bins = np.linspace(0.0, max_x, 26)
    ax_h.hist(rms_all, bins=bins, color="#457b9d", edgecolor="white", lw=1.2, rwidth=0.90)
    ax_h.axvline(med_val, color="#e63946", lw=2.0, ls="-", label=f"Median = {med_val:.2f} mK (Mean = {mean_val:.2f} mK)")
    ax_h.axvline(10.0, color="#2a9d8f", lw=1.8, ls="--", label=f"$\\leq 10\\ \\mathrm{{mK}}$: {n_le10}/{n_tot} ({n_le10/n_tot*100:.0f}\\%)")
    ax_h.axvline(20.0, color="#e76f51", lw=1.8, ls=":", label=f"Target ($20\\ \\mathrm{{mK}}$): {n_le20}/{n_tot} ({n_le20/n_tot*100:.0f}\\%)")
    ax_h.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})\ (\mathrm{mK})$", fontsize=11)
    ax_h.set_ylabel("Number of Plateaus", fontsize=11)
    ax_h.set_title(f"DW-3 {s_name} ({wl_str}): Tracking Residual Distribution\n({n_tot} Plateaus, Runs 1--3, Reference {RTD_NAME}, $\\tau_{{\\mathrm{{lag}}}} = {tau_lag:.1f}\\ \\mathrm{{s}}$)",
                   fontsize=11.0, fontweight="bold", pad=10)
    ax_h.legend(fontsize=9.0, loc="upper right")
    ax_h.grid(True, ls=":", alpha=0.6)
    ax_h.set_xlim(0.0, max_x)
    fig_h.tight_layout()
    hist_pdf = os.path.join(OUTPUT_DIR, f"dw3_{s_tag}_rms_histogram_rtd7.pdf")
    hist_png = os.path.join(OUTPUT_DIR, f"dw3_{s_tag}_rms_histogram_rtd7.png")
    fig_h.savefig(hist_pdf, dpi=300)
    fig_h.savefig(hist_png, dpi=300)
    fig_h.savefig(os.path.join(BRAIN_DIR, f"dw3_{s_tag}_rms_histogram_rtd7.png"), dpi=300)
    plt.close()

    return {
        'sensor': s_name,
        'wl': wl_str,
        'lag': tau_lag,
        'n': n_tot,
        'median': med_val,
        'mean': mean_val,
        'std': std_val,
        'le10': n_le10,
        'le20': n_le20,
        'grid_png': grid_png,
        'hist_png': hist_png
    }

# Execute for all 4 sensors
results = []
sensors_info = [
    (0, "Sensor 1", r"$\lambda_B \approx 1543.1\ \mathrm{nm}$", 4.0),
    (1, "Sensor 2", r"$\lambda_B \approx 1548.8\ \mathrm{nm}$", 1.0),
    (2, "Sensor 3", r"$\lambda_B \approx 1554.7\ \mathrm{nm}$", 2.0),
    (3, "Sensor 4", r"$\lambda_B \approx 1560.5\ \mathrm{nm}$", 1.5),
]

for s_idx, s_name, wl_str, tau_lag in sensors_info:
    res = process_dw3_sensor(s_idx, s_name, wl_str, tau_lag)
    results.append(res)

print("\n=== FINAL DW-3 SUMMARY ===")
for r in results:
    print(f"{r['sensor']} ({r['wl']}): Lag = {r['lag']:.1f} s | Median RMS = {r['median']:.2f} mK | Mean = {r['mean']:.2f} +/- {r['std']:.2f} mK | <=20 mK: {r['le20']}/{r['n']} ({r['le20']/r['n']*100:.1f}%)")
