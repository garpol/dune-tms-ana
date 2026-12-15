#!/usr/bin/env python3
"""
Generic intra-plateau tracking / thermal-lag analysis driven ONLY by reference/ tables
(AGENTS.md rule 1):
  - plateau windows + trim_s      -> reference/plateaus_windows.csv
  - time_shift_s (FBG -> RTD)     -> reference/runs.csv
  - sensitivities (Mean, pm/K)    -> reference/sensitivity.csv (per run, per sensor)
  - excluded runs per sensor      -> reference/sensors.csv (runs_excluded)
ROOT files are read from data_root/YYYYMMDD.root (date column of runs.csv).

Usage:
  python scripts/fiber_tracking_lag.py --fiber FBGS-2 --scan
  python scripts/fiber_tracking_lag.py --fiber FBGS-2 --sensor S0 --rtd 8 --lag 2.0 --plot

Tracking RMS = RMS(T_FBG(t + tau_lag) - T_RTD(t)) after removing each plateau mean;
FBG = mean of both cleaned polarizations, 1 s rolling average.
"""
import os
os.environ.setdefault("MPLCONFIGDIR", "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559/scratch")
import argparse
import datetime
import numpy as np
import pandas as pd
import uproot

BASE = "/afs/cern.ch/user/v/vgarciap/rtd-calibration-ana/FBG_Sensitivity_Analysis"
REF = os.path.join(BASE, "reference")
OUTPUT_DIR = os.path.join(BASE, "figures")
BRAIN_DIR = "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559"

FIBER_LABEL = {
    'FBGS-2': r"Ormocer $200\ \mu\mathrm{m}$",
    'DW-3': r"Ormocer-T $200\ \mu\mathrm{m}$",
    'PEEK-1': r"PEEK $450\ \mu\mathrm{m}$",
    'PEEK-7': r"PEEK $450\ \mu\mathrm{m}$",
    'PEEK-3': r"PEEK $200\ \mu\mathrm{m}$",
    'PEEK-4': r"PEEK $450\ \mu\mathrm{m}$",
    'POLY-2': r"Polyimide $200\ \mu\mathrm{m}$",
}


def epoch(date_str, hms):
    y, m, d = map(int, date_str.split('-'))
    parts = str(hms).strip().split(':')
    h = int(parts[0])
    mi = int(parts[1]) if len(parts) > 1 else 0
    s = float(parts[2]) if len(parts) > 2 else 0.0
    return (datetime.datetime(y, m, d, h, mi, int(s), int((s - int(s)) * 1e6)) - datetime.datetime(1970, 1, 1)).total_seconds()


def load_fiber(fiber):
    runs = pd.read_csv(os.path.join(REF, "runs.csv"))
    runs = runs[runs.fiber == fiber].reset_index(drop=True)
    win = pd.read_csv(os.path.join(REF, "plateaus_windows.csv"))
    win = win[win.fiber == fiber]
    sens = pd.read_csv(os.path.join(REF, "sensitivity.csv"))
    sens = sens[(sens.fiber == fiber) & (sens.polarization == 'Mean')]
    sensors = pd.read_csv(os.path.join(REF, "sensors.csv"))
    sensors = sensors[sensors.fiber == fiber].reset_index(drop=True)

    data = []
    for r_idx, run in runs.iterrows():
        fpath = os.path.join(BASE, "data_root", run.date.replace('-', '') + ".root")
        with uproot.open(fpath) as f:
            peak = f['peak'].arrays(['t', 'wav'], library='np')
            temp = f['temp'].arrays(['t', 'temp'], library='np')
        t_temp = np.asarray(temp['t'], dtype=float).reshape(-1)
        T_all = np.asarray(temp['temp'], dtype=float)
        t_peak = np.asarray(peak['t'][:, 0], dtype=float) + float(run.time_shift_s)
        wav = peak['wav']
        pw = win[win.run == run.run].reset_index(drop=True)
        wins = [(epoch(run.date, a) - 5.0, epoch(run.date, b) + 5.0) for a, b in zip(pw.t_start, pw.t_end)]

        def clean_pol(arr):
            c = arr.astype(float).copy()
            c[~np.isfinite(c) | (c < 1500.0)] = np.nan
            if np.sum(np.isfinite(c)) > 100:
                c[np.abs(c - np.nanmedian(c)) > 2.0] = np.nan
            for ts0, ts1 in wins:
                mk = (t_peak >= ts0) & (t_peak <= ts1)
                sub = c[mk]
                if np.sum(np.isfinite(sub)) > 10:
                    med = np.nanmedian(sub)
                    mad = np.nanmedian(np.abs(sub - med))
                    lim = max(0.012, 3.5 * 1.4826 * mad)
                    sub[np.abs(sub - med) > lim] = np.nan
                    c[mk] = sub
            return c

        sfbg = {}
        for s_idx, srow in sensors.iterrows():
            excl = str(srow.runs_excluded) if pd.notna(srow.runs_excluded) else ""
            rtag = run.run.split(' (')[0].replace('Run ', 'R')
            if rtag in [e.strip() for e in excl.split(',')]:
                sfbg[srow.sensor] = None
                continue
            sv = sens[(sens.sensor == srow.sensor) & (sens.run == run.run)].sensitivity_pm_per_K
            if len(sv) != 1:
                sfbg[srow.sensor] = None
                continue
            p0 = clean_pol(wav[:, 0, s_idx] * 1e9)
            p1 = clean_pol(wav[:, 1, s_idx] * 1e9)
            with np.errstate(all='ignore'):
                w = np.nanmean(np.vstack([p0, p1]), axis=0)
            good = np.isfinite(w)
            tg, wg = t_peak[good], w[good]
            nw = max(1, int(round(1.0 / np.median(np.diff(tg))))) if len(tg) > 10 else 1
            sfbg[srow.sensor] = dict(tg=tg, wg=wg, nw=nw, sens=float(sv.iloc[0]))
        data.append(dict(run=run, r_idx=r_idx, t_temp=t_temp, T_all=T_all, windows=pw, sfbg=sfbg))
    return data, sensors


def evaluate(data, sensor, rtd_idx, lag):
    out = []
    for rd in data:
        sf = rd['sfbg'].get(sensor)
        if sf is None:
            continue
        run = rd['run']
        ref = rd['T_all'][:, rtd_idx]
        for c_idx, w in rd['windows'].iterrows():
            t0, tf = epoch(run.date, w.t_start), epoch(run.date, w.t_end)
            t0a = t0 + float(w.trim_s)
            mT = (rd['t_temp'] >= t0a) & (rd['t_temp'] <= tf)
            tT = rd['t_temp'][mT]
            if len(tT) < 5:
                continue
            Tm = float(np.mean(ref[mT]))
            T_mK = (ref[mT] - Tm) * 1e3
            mW = (sf['tg'] >= t0 - 180) & (sf['tg'] <= tf + 180)
            if mW.sum() < 10:
                continue
            f = (sf['wg'][mW] - np.mean(sf['wg'][mW])) * 1e6 / sf['sens']
            f = pd.Series(f).rolling(sf['nw'], center=True, min_periods=1).mean().values
            fi = np.interp(tT, sf['tg'][mW] - lag, f)
            fi -= fi.mean()
            out.append(dict(run_idx=rd['r_idx'], col_idx=c_idx, name=w.plateau, T_mean=Tm,
                            t_min=(tT - t0a) / 60.0, T_mK=T_mK, fbg_rel=fi,
                            rms_diff=float(np.sqrt(np.mean((fi - T_mK) ** 2)))))
    return out


def scan(data, sensors, lags=np.arange(0.0, 20.01, 0.5)):
    for sensor in sensors.sensor:
        for rtd_idx in (6, 7):
            meds = []
            for lag in lags:
                r = [p['rms_diff'] for p in evaluate(data, sensor, rtd_idx, lag)]
                meds.append((np.median(r), np.mean(r), len(r)))
            i = int(np.argmin([m[0] for m in meds]))
            print(f"{sensor} RTD-{rtd_idx+1}: opt lag {lags[i]:.1f} s -> median {meds[i][0]:.2f} mK, "
                  f"mean {meds[i][1]:.2f} mK (N={meds[i][2]}) | lag0 median {meds[0][0]:.2f} | "
                  + " ".join(f"{l:.0f}:{m[0]:.1f}" for l, m in zip(lags[::4], meds[::4])), flush=True)


def plot(data, sensors, fiber, sensor, rtd_idx, lag):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec

    rtd_name = f"RTD-{rtd_idx+1}"
    srow = sensors[sensors.sensor == sensor].iloc[0]
    wl = float(srow.wavelength_nm)
    pdata = evaluate(data, sensor, rtd_idx, lag)
    rms = np.array([p['rms_diff'] for p in pdata])
    n = len(rms)
    med, mean, std = np.median(rms), np.mean(rms), np.std(rms, ddof=1)
    n10, n20 = int((rms <= 10).sum()), int((rms <= 20).sum())
    print(f"=== {fiber} {sensor} vs {rtd_name}, tau_lag = {lag:.1f} s (N={n}) ===")
    for p in pdata:
        print(f"  {p['name']}: {p['rms_diff']:.2f} mK")
    print(f"Median = {med:.2f} mK | Mean = {mean:.2f} +/- {std:.2f} mK (N-1) | "
          f"<=10 mK: {n10}/{n} ({100*n10/n:.1f}%) | <=20 mK: {n20}/{n} ({100*n20/n:.1f}%)")

    ncols = max(len(rd['windows']) for rd in data)
    nrows = len(data)
    fig = plt.figure(figsize=(2.5 * ncols + 1.0, 3.07 * nrows))
    gs = GridSpec(nrows, ncols, figure=fig, hspace=0.42, wspace=0.32,
                  left=0.06, right=0.99, top=0.90, bottom=0.07)
    used = set()
    first = None
    for p in pdata:
        ax = fig.add_subplot(gs[p['run_idx'], p['col_idx']])
        used.add((p['run_idx'], p['col_idx']))
        ax.plot(p['t_min'], p['T_mK'], color='#1d3557', lw=1.3,
                label=f"Reference {rtd_name}\n($T_{{RTD}} - \\bar{{T}}_{{RTD}}$)")
        ax.plot(p['t_min'], p['fbg_rel'], color='#e63946', lw=1.2, ls='--',
                label=f"{fiber} {sensor}\n($T_{{FBG}}$, $\\tau_{{lag}} = {lag:.1f}$ s)")
        ax.set_title(f"{p['name']} ($\\bar{{T}} = {p['T_mean']:.2f}$ K)\nRMS = {p['rms_diff']:.2f} mK",
                     fontsize=8.5, pad=3, fontweight='bold')
        ax.set_xlabel("Time in plateau (min)", fontsize=7.5, labelpad=2)
        ax.set_ylabel(r"$T - \bar{T}$ (mK)", fontsize=7.5, labelpad=2)
        ax.tick_params(labelsize=7.5)
        ax.grid(True, ls=':', alpha=0.5)
        first = first or ax

    # EXCLUDED banners for runs where this sensor was not acquired / excluded
    for rd in data:
        if rd['sfbg'].get(sensor) is None:
            ax = fig.add_subplot(gs[rd['r_idx'], :len(rd['windows'])])
            ax.set_facecolor('#fdf0ed'); ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_edgecolor('#d90429'); sp.set_linestyle('--'); sp.set_linewidth(1.5)
            reason = srow.exclusion_reason if pd.notna(srow.exclusion_reason) else "excluded"
            ax.text(0.5, 0.5, f"{rd['run'].run}: {sensor} EXCLUDED\n({reason})",
                    ha='center', va='center', fontsize=11, fontweight='bold', color='#d90429')
            for c in range(len(rd['windows'])):
                used.add((rd['r_idx'], c))

    # Legend in the first free slot
    free = [(r, c) for r in range(nrows) for c in range(ncols) if (r, c) not in used]
    if free and first is not None:
        r0 = free[-1][0]
        cols = sorted(c for r, c in free if r == r0)
        ax_leg = fig.add_subplot(gs[r0, cols[0]:cols[-1] + 1])
        ax_leg.axis('off')
        h, l = first.get_legend_handles_labels()
        ax_leg.legend(h, l, loc='center', fontsize=9.5, frameon=True, facecolor='#f8f9fa', edgecolor='#ced4da')

    for rd in data:
        y = 0.90 - (rd['r_idx'] + 0.5) * (0.83 / nrows)
        fig.text(0.012, y, rd['run'].run.replace(' (', '\n('), fontsize=10, fontweight='bold',
                 va='center', ha='center', rotation=90, color='#1d3557')
    fig.suptitle(f"{fiber} {sensor} ($\\lambda_B \\approx {wl:.1f}$ nm, {FIBER_LABEL.get(fiber, '')}): "
                 f"Intra-Plateau Tracking, {n} Plateaus (Reference {rtd_name}, $\\tau_{{lag}} = {lag:.1f}$ s)",
                 fontsize=12.5, fontweight='bold', y=0.975)
    tag = f"{fiber.lower().replace('-', '')}_{sensor.lower()}"
    for d in (OUTPUT_DIR,):
        fig.savefig(os.path.join(d, f"{tag}_all_plateaus_3rows_rtd{rtd_idx+1}.pdf"), dpi=300)
        fig.savefig(os.path.join(d, f"{tag}_all_plateaus_3rows_rtd{rtd_idx+1}.png"), dpi=300)
    fig.savefig(os.path.join(BRAIN_DIR, f"{tag}_all_plateaus_3rows_rtd{rtd_idx+1}.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.8))
    xmax = max(25.0, float(np.ceil(rms.max() / 5.0) * 5.0))
    ax.hist(rms, bins=np.linspace(0, xmax, 26), color='#457b9d', edgecolor='white', lw=1.2, rwidth=0.9)
    ax.axvline(med, color='#e63946', lw=2.0, label=f"Median = {med:.2f} mK (Mean = {mean:.2f} mK)")
    ax.axvline(10, color='#2a9d8f', lw=1.8, ls='--', label=f"$\\leq 10$ mK: {n10}/{n} ({100*n10/n:.0f}%)")
    ax.axvline(20, color='#e76f51', lw=1.8, ls=':', label=f"Target (20 mK): {n20}/{n} ({100*n20/n:.0f}%)")
    ax.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})$ (mK)", fontsize=11)
    ax.set_ylabel("Number of Plateaus", fontsize=11)
    ax.set_title(f"{fiber} {sensor} ($\\lambda_B \\approx {wl:.1f}$ nm): Tracking Residual Distribution\n"
                 f"({n} Plateaus, Reference {rtd_name}, $\\tau_{{lag}} = {lag:.1f}$ s)",
                 fontsize=11.5, fontweight='bold', pad=10)
    ax.legend(fontsize=9.5, loc='upper right'); ax.grid(True, ls=':', alpha=0.6); ax.set_xlim(0, xmax)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, f"{tag}_rms_histogram_rtd{rtd_idx+1}.pdf"), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, f"{tag}_rms_histogram_rtd{rtd_idx+1}.png"), dpi=300)
    fig.savefig(os.path.join(BRAIN_DIR, f"{tag}_rms_histogram_rtd{rtd_idx+1}.png"), dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fiber', required=True)
    ap.add_argument('--scan', action='store_true')
    ap.add_argument('--plot', action='store_true')
    ap.add_argument('--sensor')
    ap.add_argument('--rtd', type=int, default=7, help='RTD number (1-based), e.g. 7 or 8')
    ap.add_argument('--lag', type=float, default=0.0)
    a = ap.parse_args()
    data, sensors = load_fiber(a.fiber)
    if a.scan:
        scan(data, sensors)
    if a.plot:
        plot(data, sensors, a.fiber, a.sensor, a.rtd - 1, a.lag)

