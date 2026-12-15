#!/usr/bin/env python3
"""
Generate publication-grade vector (.pdf) and preview (.png) figures for the DUNE FD TMS RTD Calibration paper.

All figures use verified experimental data from:
  - RTD_Calibration_VGP/data/LogFile.csv
  - RTD_Calibration_VGP/config/sensors.yaml
  - RTD_Calibration_VGP/data/temperature_files/RTD_Calibs/
  - RTD_Calibration_VGP/data/results/calibration_constants_tree.csv

Subcommands:
  python RTD_Calibration_VGP/scripts/generate_paper_figures.py --stats
  python RTD_Calibration_VGP/scripts/generate_paper_figures.py --run-plots
  python RTD_Calibration_VGP/scripts/generate_paper_figures.py --set-plots
  python RTD_Calibration_VGP/scripts/generate_paper_figures.py --histograms
  python RTD_Calibration_VGP/scripts/generate_paper_figures.py --trees
  python RTD_Calibration_VGP/scripts/generate_paper_figures.py --all
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import warnings
from pathlib import Path

_mpl_dir = Path(tempfile.gettempdir()) / f"mpl_cache_{os.getuid()}"
_mpl_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_mpl_dir))

import numpy as np
import pandas as pd
import yaml

REPO_PKG = Path(__file__).resolve().parents[1]
WORKSPACE = REPO_PKG.parent
if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))

DATA_CALIBS = REPO_PKG / "data" / "temperature_files" / "RTD_Calibs"
EOS_FALLBACKS = [
    REPO_PKG / "data" / "temperature_files" / "CERNBox_Data" / "RTD_Calibs",
    Path("/eos/user/j/jcapotor/RTDdata/Data/RTD_Calibs"),
    Path("/eos/project/n/neutrinos-ific/02-Temperature_Monitor_System/IFIC/Lab_Tests/RTD_Calibs"),
]
LOGFILE_PATH = REPO_PKG / "data" / "LogFile.csv"
SENSORS_YAML = REPO_PKG / "config" / "sensors.yaml"
TREE_RESULTS_CSV = REPO_PKG / "data" / "results" / "calibration_constants_tree.csv"
PAPER_FIGS_DIR = REPO_PKG / "outputs" / "paper_figures"

N_CROWN = 12


def apply_pub_style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.8,
        "axes.labelsize": 10.2,
        "axes.titlesize": 10.4,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 8.6,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.top": True,
        "ytick.right": True,
        "axes.linewidth": 0.85,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })
    return plt


def save_fig(fig, stem: str, dpi: int = 250):
    PAPER_FIGS_DIR.mkdir(parents=True, exist_ok=True)
    preview_dir = REPO_PKG / "docs" / "paper_figures_preview"
    preview_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = PAPER_FIGS_DIR / f"{stem}.pdf"
    png_path = preview_dir / f"{stem}.png"
    fig.savefig(pdf_path)
    fig.savefig(png_path, dpi=dpi)
    print(f"  Saved: {pdf_path} & {png_path.name} (preview)")


def build_file_index() -> dict[str, Path]:
    idx = {}
    if DATA_CALIBS.exists():
        for p in DATA_CALIBS.rglob("*.txt"):
            idx[p.stem] = p
    return idx


def find_txt_file(fname: str, idx: dict[str, Path]) -> Path | None:
    if fname in idx:
        return idx[fname]
    for base in EOS_FALLBACKS:
        if base.exists():
            hits = list(base.rglob(f"{fname}.txt"))
            if hits:
                idx[fname] = hits[0]
                return hits[0]
    return None


def load_raw_txt(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep="\t", header=None).iloc[:, :16]
    df.columns = ["Date", "Time"] + [f"channel_{i}" for i in range(1, 15)]
    dt = pd.to_datetime(df["Date"] + " " + df["Time"], format="%m/%d/%Y %I:%M:%S %p", errors="coerce")
    if dt.isna().any():
        dt = dt.fillna(pd.to_datetime(df["Date"] + " " + df["Time"], format="%m/%d/%Y %H:%M:%S", errors="coerce"))
    if dt.isna().any():
        dt = dt.fillna(pd.to_datetime(df["Date"] + " " + df["Time"], dayfirst=True, errors="coerce"))
    df = df.loc[dt.notna()].drop(columns=["Date", "Time"]).astype(float)
    df.index = dt[dt.notna()]
    df = df.sort_index()
    df = df.where((df >= 60.0) & (df <= 350.0)).dropna(how="all")
    return df


def get_sensor_mapping(row: pd.Series) -> dict[int, int]:
    """Map channel 1..14 -> integer sensor ID using S1..S20 non-null columns (matching Run.associate_sensors)."""
    s_cols = [f"S{i}" for i in range(1, 21)]
    vals = []
    for c in s_cols:
        v = row.get(c)
        if pd.notna(v) and str(v).strip():
            try:
                vals.append(int(float(v)))
            except Exception:
                pass
    return {ch: vals[ch - 1] for ch in range(1, min(15, len(vals) + 1))}


def detect_faulty_channels(df: pd.DataFrame) -> set[int]:
    """Match Run.load_temperature_file + Run.filter_faulty_channels(70, 320)."""
    faulty = set()
    for ch in range(1, 15):
        col = f"channel_{ch}"
        if col not in df.columns:
            faulty.add(ch)
            continue
        s = df[col]
        if s.isna().sum() > 40 or s.isna().any():
            faulty.add(ch)
        elif s.min(skipna=True) < 70.0 or s.max(skipna=True) > 320.0:
            faulty.add(ch)
        elif s.nunique(dropna=True) <= 1:
            faulty.add(ch)
    return faulty


def load_metadata():
    lf = pd.read_csv(LOGFILE_PATH, dtype=str)
    with open(SENSORS_YAML, "r", encoding="utf-8") as f:
        raw_sets = yaml.safe_load(f)["sensors"]["sets"]
    sensors_cfg = {int(float(k)): v for k, v in raw_sets.items()}
    return lf, sensors_cfg


def valid_cal_rows(lf: pd.DataFrame, set_id: int) -> pd.DataFrame:
    cset = pd.to_numeric(lf["CalibSetNumber"], errors="coerce")
    sub = lf[cset == float(set_id)].copy()
    sub = sub[sub["Filename"].notna()]
    for kw in ("pre", "st", "lar"):
        sub = sub[~sub["Filename"].str.lower().str.contains(kw, regex=False)]
    sub = sub[sub["Selection"].fillna("").str.strip().str.upper() != "BAD"]
    return sub


def compute_all_sets_stats(lf: pd.DataFrame, sensors_cfg: dict, file_idx: dict[str, Path]):
    """
    Compute exact set repeatability stats (matching Set.offset_repeatability) and
    pairwise error matrices E_ij (matching Set.calculate_constants_and_errors)
    for all completed FD-HD sets:
      - Round 1: Sets 1..11, 13..48, 59..60 (49 sets: Sets 1-2 + 47 tree sets)
      - Round 2: Sets 49..55 (7 sets)
      - Round 3: Set 57 (1 set)
    """
    target_sets = sorted(list(range(1, 12)) + list(range(13, 56)) + [57, 59, 60])
    set_results = {}
    pairwise_errors = {}  # set_id -> DataFrame (12x12 in mK)
    pairwise_means = {}   # set_id -> DataFrame (12x12 in mK)

    for sid in target_sets:
        rows = valid_cal_rows(lf, sid)
        if rows.empty:
            continue
        cfg = sensors_cfg.get(sid, {})
        raised_ids = [int(x) for x in (cfg.get("raised") or [])]
        discarded_ids = set(int(x) for x in (cfg.get("discarded") or []))
        rnd = cfg.get("round", 1)

        loaded_runs = []
        for _, r in rows.iterrows():
            fn = str(r["Filename"]).strip()
            p = find_txt_file(fn, file_idx)
            if p is None:
                continue
            try:
                df = load_raw_txt(p)
            except Exception:
                continue
            if df.empty:
                continue
            mapping = get_sensor_mapping(r)
            if len(mapping) < 12:
                continue
            faulty = detect_faulty_channels(df)
            loaded_runs.append((fn, df, mapping, faulty))

        if len(loaded_runs) < 2:
            continue

        ref_mapping = loaded_runs[0][2]  # ch 1..14 -> sensor_id
        # Determine reference channel per crown sensor (matching Set.offset_repeatability)
        red_channels = []
        if len(raised_ids) >= 2:
            for rid in raised_ids[:2]:
                for ch in range(1, 13):
                    if ref_mapping.get(ch) == rid:
                        red_channels.append(ch)
                        break

        ref_ch_for = {}
        skip_duplicate_raised_ch = None
        if len(red_channels) == 2:
            for ch in range(1, 15):
                if ch not in ref_mapping:
                    continue
                if ch in red_channels:
                    other = [rc for rc in red_channels if rc != ch][0]
                    ref_ch_for[ch] = other
                    if ch > other:
                        skip_duplicate_raised_ch = ch
                else:
                    dists = [
                        (abs(ch - rc) % 12 if abs(ch - rc) % 12 <= 6 else 12 - (abs(ch - rc) % 12))
                        for rc in red_channels
                    ]
                    ref_ch_for[ch] = red_channels[int(np.argmin(dists))]
        else:
            for ch in range(1, 15):
                if ch in ref_mapping:
                    ref_ch_for[ch] = 2

        # Compute per-channel repeatability (20-40 min window, 3xIQR filter, ddof=1)
        ch_stats = {}
        for ch in range(1, 13):
            sensor_id = ref_mapping[ch]
            ref_ch = ref_ch_for[ch]
            ref_id = ref_mapping[ref_ch]
            is_zero_entry = (ch == skip_duplicate_raised_ch) or (len(red_channels) < 2 and ch == 2)

            run_means, run_stds = [], []
            for fn, df, mp, faulty in loaded_runs:
                # Find channels in this run matching sensor_id and ref_id
                c_s = next((c for c, s in mp.items() if s == sensor_id), None)
                c_r = next((c for c, s in mp.items() if s == ref_id), None)
                if c_s is None or c_r is None or c_s in faulty or c_r in faulty:
                    continue
                t0 = df.index.min()
                t1 = df.index.max()
                dur = (t1 - t0).total_seconds() / 60.0
                if dur >= 39.0:
                    w = df[(df.index >= t0 + pd.Timedelta(minutes=20)) & (df.index <= t0 + pd.Timedelta(minutes=40))]
                else:
                    w = df[(df.index >= max(t0, t1 - pd.Timedelta(minutes=20))) & (df.index <= t1)]
                off = (w[f"channel_{c_r}"] - w[f"channel_{c_s}"]).dropna() * 1e3
                if len(off) > 10:
                    run_means.append(float(off.mean()))
                    run_stds.append(float(off.std(ddof=1)))

            rm = np.array(run_means)
            rs = np.array(run_stds)
            valid = ~np.isnan(rm) & ~np.isnan(rs) & (rs > 0)
            if is_zero_entry and ch == 2 and len(red_channels) < 2:
                sigma_val = 0.0
                mean_val = 0.0
            elif np.sum(valid) >= 2:
                vm, vs = rm[valid], rs[valid]
                q1, q3 = np.percentile(vm, 25), np.percentile(vm, 75)
                iqr = q3 - q1
                omask = (vm >= q1 - 3.0 * iqr) & (vm <= q3 + 3.0 * iqr)
                if np.sum(omask) >= 2:
                    fm, fs = vm[omask], vs[omask]
                else:
                    fm, fs = vm, vs
                mean_val = float(np.average(fm, weights=1.0 / (fs ** 2)))
                sigma_val = float(np.std(fm, ddof=1))
            else:
                mean_val, sigma_val = np.nan, np.nan

            ch_stats[ch] = {
                "sensor_id": sensor_id,
                "ref_ch": ref_ch,
                "ref_id": ref_id,
                "mean_mK": mean_val,
                "sigma_mK": sigma_val,
                "is_discarded": sensor_id in discarded_ids,
                "is_zero_ref_entry": is_zero_entry,
                "n_valid_runs": int(np.sum(valid)),
            }

        # Also compute 12x12 pairwise inter-run error matrix E_ij (mK) across runs (masking faulty channels & >1 K anomalies)
        crown_ids = [ref_mapping[ch] for ch in range(1, 13)]
        off_mats = []
        for fn, df, mp, faulty in loaded_runs:
            t0, t1 = df.index.min(), df.index.max()
            dur = (t1 - t0).total_seconds() / 60.0
            if dur >= 39.0:
                w = df[(df.index >= t0 + pd.Timedelta(minutes=20)) & (df.index <= t0 + pd.Timedelta(minutes=40))]
            else:
                w = df[(df.index >= max(t0, t1 - pd.Timedelta(minutes=20))) & (df.index <= t1)]
            if len(w) < 10:
                continue
            c_means = []
            for sid_c in crown_ids:
                c_k = next((c for c, s in mp.items() if s == sid_c), None)
                if c_k is None or c_k in faulty:
                    c_means.append(np.nan)
                else:
                    s_col = w[f"channel_{c_k}"].dropna()
                    c_means.append(float(s_col.mean() * 1e3) if len(s_col) > 10 else np.nan)
            v = np.array(c_means, dtype=float)
            diff_m = v[:, None] - v[None, :]
            diff_m[np.abs(diff_m) > 1000.0] = np.nan
            off_mats.append(diff_m)
        if len(off_mats) >= 2:
            arr_off = np.array(off_mats)
            # Apply 3xIQR per pair when >=3 runs available, then std(ddof=1)
            e_mat = np.full((12, 12), np.nan)
            m_mat = np.full((12, 12), np.nan)
            for i in range(12):
                for j in range(12):
                    if i == j:
                        e_mat[i, j] = 0.0
                        m_mat[i, j] = 0.0
                        continue
                    vals_ij = arr_off[:, i, j]
                    vals_ij = vals_ij[~np.isnan(vals_ij)]
                    if len(vals_ij) >= 3:
                        q1, q3 = np.percentile(vals_ij, 25), np.percentile(vals_ij, 75)
                        iqr = q3 - q1
                        keep = vals_ij[(vals_ij >= q1 - 3.0 * iqr) & (vals_ij <= q3 + 3.0 * iqr)]
                        if len(keep) >= 2:
                            vals_ij = keep
                    if len(vals_ij) >= 2:
                        e_mat[i, j] = float(np.std(vals_ij, ddof=1))
                        m_mat[i, j] = float(np.mean(vals_ij))
            pairwise_errors[sid] = pd.DataFrame(e_mat, index=crown_ids, columns=crown_ids)
            pairwise_means[sid] = pd.DataFrame(m_mat, index=crown_ids, columns=crown_ids)

        set_results[sid] = {
            "round": rnd,
            "n_runs": len(loaded_runs),
            "raised_ids": raised_ids,
            "discarded_ids": discarded_ids,
            "channels": ch_stats,
            "crown_ids": crown_ids,
            "mean_matrix": pairwise_means.get(sid),
        }

    return set_results, pairwise_errors


def print_verified_summary(set_results: dict, pairwise_errors: dict):
    print("=== VERIFIED DATASET SUMMARY ===")
    print(f"Processed sets: {len(set_results)} -> {sorted(set_results.keys())}")

    r1_tree_sets = [s for s in sorted(set_results) if s in list(range(3, 12)) + list(range(13, 49)) + [59, 60]]
    r2_sets = [s for s in sorted(set_results) if 49 <= s <= 55]
    r3_sets = [s for s in sorted(set_results) if s == 57]

    # 1) Validated entries per round (omitting the 1 duplicate/zero reference entry per set)
    for name, slist in [("Round 1 (47 tree sets)", r1_tree_sets), ("Round 2 (Sets 49-55)", r2_sets), ("Round 3 (Set 57)", r3_sets)]:
        vals = []
        unique_sids = set()
        for s in slist:
            for ch, st in set_results[s]["channels"].items():
                if not st["is_discarded"]:
                    unique_sids.add(st["sensor_id"])
                    if not st["is_zero_ref_entry"] and pd.notna(st["sigma_mK"]):
                        vals.append(st["sigma_mK"])
        print(f"{name}: unique_valid_sensors={len(unique_sids)}, non_ref_entries={len(vals)}, mean={np.mean(vals):.3f} mK, std={np.std(vals):.3f} mK, median={np.median(vals):.3f} mK")

    # 2) Unique Round 1 sensors BEFORE quality filtering (no double counting of rescued sensors!)
    # If a sensor appears in Sets 46-48, we keep its initial (pre-rescue) sigma for "before rescue/cuts",
    # AND we also check "final unique tested (527 sensors: rescued take their rescued set, permanently discarded take their set)".
    first_appearance = {}
    final_appearance = {}
    for s in r1_tree_sets:
        for ch, st in set_results[s]["channels"].items():
            sid = st["sensor_id"]
            if sid not in first_appearance:
                first_appearance[sid] = (s, st)
            # Final appearance: prefer non-discarded entry if rescued in 46-48
            if sid not in final_appearance or not st["is_discarded"]:
                final_appearance[sid] = (s, st)

    pre_cut_unique = [st["sigma_mK"] for _, st in first_appearance.values() if not st["is_zero_ref_entry"] and pd.notna(st["sigma_mK"])]
    final_all_unique = [st["sigma_mK"] for _, st in final_appearance.values() if not st["is_zero_ref_entry"] and pd.notna(st["sigma_mK"])]
    perm_disc_vals = [st["sigma_mK"] for _, st in final_appearance.values() if st["is_discarded"] and pd.notna(st["sigma_mK"])]
    print(f"Round 1 unique sensors total: {len(final_appearance)} (valid={sum(not st['is_discarded'] for _,st in final_appearance.values())}, perm_discarded={sum(st['is_discarded'] for _,st in final_appearance.values())})")
    print(f"  Initial pre-rescue unique entries (n={len(pre_cut_unique)}): mean={np.mean(pre_cut_unique):.3f} mK, std={np.std(pre_cut_unique):.3f} mK")
    print(f"  Final unique incl. 26 perm. discarded (n={len(final_all_unique)}): mean={np.mean(final_all_unique):.3f} mK, std={np.std(final_all_unique):.3f} mK")
    print(f"  Permanently discarded sigmas (n={len(perm_disc_vals)}): {[round(x,2) for x in sorted(perm_disc_vals)]}")

    # 3) Circular distance E_ij (excl. discarded sensors) across all tree sets (R1 + R2 + R3)
    for d in range(1, 7):
        evals = []
        for s in r1_tree_sets + r2_sets + r3_sets:
            if s not in pairwise_errors:
                continue
            disc = set_results[s]["discarded_ids"]
            cids = set_results[s]["crown_ids"]
            edf = pairwise_errors[s]
            for i in range(12):
                for j in range(i + 1, 12):
                    if cids[i] in disc or cids[j] in disc:
                        continue
                    if min(abs(i - j), 12 - abs(i - j)) == d:
                        v = edf.iloc[i, j]
                        if pd.notna(v) and np.isfinite(v):
                            evals.append(float(v))
        print(f"  Distance d={d} ({d*30:3d} deg): n_pairs={len(evals)}, mean={np.mean(evals):.3f} +/- {np.std(evals)/np.sqrt(len(evals)):.3f} mK (median={np.median(evals):.3f})")

    # 4) Check CalibrationNetwork cumulative tree uncertainties
    if TREE_RESULTS_CSV.exists():
        tdf = pd.read_csv(TREE_RESULTS_CSV)
        calc = tdf[tdf["Status"] == "Calculado"]["Error_K"].dropna() * 1e3
        print(f"CalibrationNetwork tree CSV (n={len(calc)} sensors): min={calc.min():.3f} mK, median={calc.median():.3f} mK, p95={np.percentile(calc,95):.3f} mK, max={calc.max():.3f} mK")


def generate_run_level_plots(lf: pd.DataFrame, file_idx: dict[str, Path]):
    plt = apply_pub_style()

    # --- 1) Cooldown (Set 10 Run 1 pre) + 40-min immersion plateau (Set 59 Run 3) ---
    p_cool = find_txt_file("20221611_ln2_r48421_r48422_48864-48875_1_pre", file_idx)
    p_run59 = find_txt_file("20250924_ln2_r48177_r49264_58374-58398_3", file_idx)
    if p_cool is None or p_run59 is None:
        raise FileNotFoundError("Missing Set 10 pre or Set 59 Run 3 raw file.")

    df_cool = load_raw_txt(p_cool)
    df_59 = load_raw_txt(p_run59)

    fig1, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(10.8, 4.1))

    t_cool = (df_cool.index - df_cool.index[0]).total_seconds() / 60.0
    cmap12 = plt.cm.tab20(np.linspace(0, 0.9, 12))
    for i in range(1, 13):
        lbl = "12 crown RTDs (S1–S12)" if i == 1 else None
        ax_a.plot(t_cool, df_cool[f"channel_{i}"], color=cmap12[i - 1], lw=1.05, alpha=0.9, label=lbl)
    for j, col_c in zip([13, 14], ["#333333", "#666666"]):
        lbl = "2 central ref. RTDs (Ref. 1–2)" if j == 13 else None
        ax_a.plot(t_cool, df_cool[f"channel_{j}"], color=col_c, lw=1.1, ls="--", alpha=0.85, label=lbl)

    ax_a.set_xlabel("Elapsed time from start  [min]")
    ax_a.set_ylabel("Temperature  [K]")
    ax_a.set_title("(a) Gradual pre-cooling and immersion", fontsize=10.2)
    ax_a.set_xlim(0, float(t_cool.max()) + 0.3)
    ax_a.set_ylim(68, 312)
    ax_a.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    ax_a.legend(frameon=True, facecolor="white", edgecolor="0.82", loc="upper right")

    t_59 = (df_59.index - df_59.index[0]).total_seconds() / 60.0
    for i in range(1, 13):
        lbl = "12 crown RTDs (S1–S12)" if i == 1 else None
        ax_b.plot(t_59, df_59[f"channel_{i}"], color=cmap12[i - 1], lw=1.0, alpha=0.9, label=lbl)
    for j, col_c in zip([13, 14], ["#222222", "#666666"]):
        lbl = "2 central ref. RTDs (Ref. 1–2)" if j == 13 else None
        ax_b.plot(t_59, df_59[f"channel_{j}"], color=col_c, lw=1.05, ls="--", alpha=0.85, label=lbl)

    ax_b.axvspan(20.0, 40.0, color="#2b5c8f", alpha=0.08, label="Stable analysis window (20–40 min)")
    ax_b.axvline(20.0, color="#b03a2e", ls="--", lw=1.2)
    ax_b.axvline(40.0, color="#1b4f72", ls="--", lw=1.2)
    ax_b.set_xlabel("Elapsed time in LN$_2$ bath  [min]")
    ax_b.set_ylabel("Uncalibrated temperature  [K]")
    ax_b.set_title("(b) 40-minute calibration run in LN$_2$", fontsize=10.2)
    ax_b.set_xlim(0, float(t_59.max()))
    ax_b.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    ax_b.legend(frameon=True, facecolor="white", edgecolor="0.82", loc="center left", fontsize=8.3)

    fig1.tight_layout()
    save_fig(fig1, "run_cooldown_and_plateau")
    plt.close(fig1)

    # --- 2) Offsets (raw & centered) + 1-min binned RMS for Set 59, Run 3 (crown Ch 2..12 vs Ref Ch 1) ---
    row59 = lf[lf["Filename"].fillna("").str.strip() == "20250924_ln2_r48177_r49264_58374-58398_3"].iloc[0]
    mp59 = get_sensor_mapping(row59)
    ref_id = mp59[1]

    fig2, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(12.6, 3.85))
    t_all = (df_59.index - df_59.index[0]).total_seconds() / 60.0
    w_mask = (t_all >= 20.0) & (t_all <= 40.0)
    t_win = t_all[w_mask]

    # Resample 1-min bins relative to run start
    t0_ts = df_59.index[0]

    for ch in range(2, 13):
        c_col = cmap12[ch - 1]
        diff_mK = (df_59[f"channel_{ch}"] - df_59["channel_1"]) * 1e3
        ax1.plot(t_all, diff_mK, color=c_col, lw=0.95, alpha=0.9)

        win_diff = diff_mK.iloc[w_mask]
        centered = win_diff - win_diff.mean()
        ax2.plot(t_win, centered, color=c_col, lw=0.8, alpha=0.85)

        rms_1m = diff_mK.resample("1min", origin=t0_ts).std().dropna()
        t_1m = (rms_1m.index - t0_ts).total_seconds() / 60.0 + 0.5
        ax3.plot(t_1m, rms_1m.values, color=c_col, lw=0.95, alpha=0.88)

    ax1.axvspan(20.0, 40.0, color="#2b5c8f", alpha=0.08)
    ax1.axvline(20.0, color="#b03a2e", ls="--", lw=1.15)
    ax1.axvline(40.0, color="#1b4f72", ls="--", lw=1.15)
    ax1.set_xlim(0, float(t_all.max()))
    ax1.set_xlabel("Elapsed time  [min]")
    ax1.set_ylabel(r"Raw offset $T_i(t) - T_{\mathrm{ref}}(t)$  [mK]")
    ax1.set_title("(a) Raw crown offsets (vs. Crown S1)", fontsize=10.0)
    ax1.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)

    ax2.axhline(0.0, color="0.25", lw=0.8, ls=":")
    ax2.set_xlim(20.0, 40.0)
    ax2.set_ylim(-1.35, 1.35)
    ax2.set_xlabel("Analysis window time  [min]")
    ax2.set_ylabel(r"Centered offset $\Delta T_{i,\mathrm{ref}}(t) - \Delta T_{i,\mathrm{ref}}^{(r)}$  [mK]")
    ax2.set_title("(b) Centered offsets (20–40 min)", fontsize=10.0)
    ax2.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)

    ax3.axvspan(20.0, 40.0, color="#2b5c8f", alpha=0.08, label="20–40 min window")
    ax3.axvline(20.0, color="#b03a2e", ls="--", lw=1.15)
    ax3.axvline(40.0, color="#1b4f72", ls="--", lw=1.15)
    ax3.set_xlim(0, float(t_all.max()))
    ax3.set_ylim(0.0, 0.72)
    ax3.set_xlabel("Elapsed time  [min]")
    ax3.set_ylabel("One-minute binned RMS  [mK]")
    ax3.set_title("(c) Short-term RMS stability (Crown S2–S12)", fontsize=10.0)
    ax3.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    ax3.legend(frameon=True, facecolor="white", edgecolor="0.82", loc="upper right", fontsize=8.3)

    fig2.tight_layout()
    save_fig(fig2, "run_offsets_and_rms_set59")
    plt.close(fig2)

    # --- 3) Clean paper version of intra-run V-profile across 4 valid runs (Set 59, zero internal IDs) ---
    rows59 = valid_cal_rows(lf, 59)
    fig3, (axv1, axv2) = plt.subplots(1, 2, figsize=(10.8, 4.05))
    r_cols = ["#1b4f72", "#b03a2e", "#1e8449", "#7d3c98"]
    r_mks = ["o", "s", "^", "D"]
    k_signed = list(range(-6, 7))
    ref_ch_v = 11  # Crown S11

    for r_idx, (_, r) in enumerate(rows59.iterrows()):
        p = find_txt_file(str(r["Filename"]).strip(), file_idx)
        if p is None:
            continue
        df_r = load_raw_txt(p)
        t_end = df_r.index.max()
        w = df_r[df_r.index >= t_end - pd.Timedelta(minutes=20)]
        rms_mat = np.zeros((12, 12))
        for i in range(12):
            for j in range(12):
                if i != j:
                    diff_ij = (w[f"channel_{i + 1}"] - w[f"channel_{j + 1}"]) * 1e3
                    rms_mat[i, j] = float(diff_ij.std(ddof=1))
        y_v = []
        for k in k_signed:
            ch_k = ((ref_ch_v - 1 + k) % 12)
            y_v.append(rms_mat[ch_k, ref_ch_v - 1])
        axv1.plot(
            k_signed, y_v, marker=r_mks[r_idx % 4], color=r_cols[r_idx % 4],
            lw=1.35, ms=5.0, label=f"Run {r_idx + 1}",
        )

        d_vals = list(range(0, 7))
        d_means, d_sems = [0.0], [0.0]
        for d in range(1, 7):
            vals_d = []
            for i in range(12):
                for j in range(i + 1, 12):
                    if min(abs(i - j), 12 - abs(i - j)) == d:
                        vals_d.append(rms_mat[i, j])
            arr_d = np.array(vals_d)
            d_means.append(float(arr_d.mean()))
            d_sems.append(float(arr_d.std(ddof=1) / np.sqrt(len(arr_d))))
        axv2.errorbar(
            d_vals, d_means, yerr=d_sems,
            marker=r_mks[r_idx % 4], color=r_cols[r_idx % 4],
            lw=1.35, ms=5.0, capsize=2.8, label=f"Run {r_idx + 1}",
        )

    axv1.set_xticks(k_signed)
    axv1.set_ylim(0.0, 0.90)
    axv1.set_xlabel("Relative angular step $k$ along crown ($30^\\circ$/step)")
    axv1.set_ylabel(r"Intra-run dispersion $\sigma_{\mathrm{intra}}$  [mK]")
    axv1.set_title("(a) Single crown reference (Crown S11)", fontsize=10.1)
    axv1.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    axv1.legend(frameon=True, facecolor="white", edgecolor="0.82", loc="upper center")

    axv2.set_xticks(list(range(0, 7)))
    axv2.set_xticklabels([f"{d}\n({d*30}°)" for d in range(0, 7)])
    axv2.set_ylim(0.0, 0.70)
    axv2.set_xlabel("Circular separation distance $d$ along crown")
    axv2.set_ylabel(r"Mean pairwise $\sigma_{\mathrm{intra}}$  [mK]")
    axv2.set_title("(b) Averaged over all 12 crown sensors (mean $\\pm$ SEM)", fontsize=10.1)
    axv2.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    axv2.legend(frameon=True, facecolor="white", edgecolor="0.82", loc="lower right")

    fig3.tight_layout()
    save_fig(fig3, "crown_intrarun_v_profile")
    plt.close(fig3)


def generate_set_level_plots(lf: pd.DataFrame, sensors_cfg: dict, file_idx: dict[str, Path],
                             set_results: dict, pairwise_errors: dict):
    plt = apply_pub_style()

    # --- 1) Clean 3x4 vector repeatability grid for Set 37 (11 crown comparisons + Ch 13 central ref, zero empty gaps) ---
    rows37 = valid_cal_rows(lf, 37)
    runs37 = []
    for _, r in rows37.iterrows():
        fn = str(r["Filename"]).strip()
        p = find_txt_file(fn, file_idx)
        if p is not None:
            df = load_raw_txt(p)
            mp = get_sensor_mapping(r)
            runs37.append((int(float(r["N_Run"])), df, mp))

    mp0 = runs37[0][2]  # ch 1..14 -> sid
    # Raised references in Set 37: 55014 (Ch 3) and 55084 (Ch 9)
    red_chs = [3, 9]
    discarded37 = {55015, 55083}

    # Build 12 panels: crown Ch 1..8, 10..12 (11 panels, where Ch 3 compares 55084 vs 55014) + Ch 13 (central ref 48176)
    panel_channels = [1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13]
    run_colors = ["#1b4f72", "#d35400", "#1e8449", "#8e44ad"]

    fig1, axes = plt.subplots(3, 4, figsize=(12.4, 7.6), sharex=True)
    for ax, ch in zip(axes.ravel(), panel_channels):
        sid = mp0[ch]
        if ch == 3:
            ref_ch = 9
        elif ch <= 12:
            d3 = min(abs(ch - 3), 12 - abs(ch - 3))
            d9 = min(abs(ch - 9), 12 - abs(ch - 9))
            ref_ch = 3 if d3 <= d9 else 9
        else:
            ref_ch = 3
        ref_sid = mp0[ref_ch]

        rmeans, rstds = [], []
        for idx_r, (nrun, df, mp) in enumerate(runs37):
            t0 = df.index.min()
            w = df[(df.index >= t0 + pd.Timedelta(minutes=20)) & (df.index <= t0 + pd.Timedelta(minutes=40))]
            t_rel = (w.index - (t0 + pd.Timedelta(minutes=20))).total_seconds() / 60.0
            c_s = next(c for c, s in mp.items() if s == sid)
            c_r = next(c for c, s in mp.items() if s == ref_sid)
            off = (w[f"channel_{c_r}"] - w[f"channel_{c_s}"]) * 1e3
            ax.plot(t_rel, off, color=run_colors[idx_r % 4], lw=0.75, alpha=0.88, label=f"Run {idx_r + 1}")
            rmeans.append(float(off.mean()))
            rstds.append(float(off.std(ddof=1)))

        rm, rs = np.array(rmeans), np.array(rstds)
        mu_w = float(np.average(rm, weights=1.0 / (rs ** 2)))
        sig_rep = float(np.std(rm, ddof=1))

        is_disc = sid in discarded37
        is_bridge = (ch == 3)
        title_col = "#922b21" if is_disc else ("#1b4f72" if is_bridge else "black")
        if is_disc:
            for sp in ax.spines.values():
                sp.set_edgecolor("#b03a2e")
                sp.set_linewidth(1.35)

        ref_lbl = "Bridge B1 (S3)" if ref_ch == 3 else "Bridge B2 (S9)"
        if is_bridge:
            panel_title = "Bridge B1 (S3) vs. Bridge B2 (S9)"
        elif ch == 13:
            panel_title = "Central Ref. 1 vs. Bridge B1 (S3)"
        elif is_disc:
            panel_title = f"Crown S{ch} vs. {ref_lbl.split()[0]} {ref_lbl.split()[1]} [EXCLUDED]"
        else:
            panel_title = f"Crown S{ch} vs. {ref_lbl.split()[0]} {ref_lbl.split()[1]}"
        ax.set_title(panel_title, fontsize=8.6, color=title_col, pad=3.5)
        ax.grid(True, linestyle="--", linewidth=0.45, alpha=0.35)
        ax.set_xlim(0, 20)
        ax.text(
            0.97, 0.94,
            f"$\\overline{{\\Delta T}} = {mu_w:.2f}$ mK\n$\\sigma_{{\\mathrm{{rep}}}} = {sig_rep:.2f}$ mK",
            transform=ax.transAxes, ha="right", va="top", fontsize=7.7,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#b03a2e" if is_disc else "0.78", alpha=0.92),
        )
        if ch == 1:
            ax.legend(loc="lower left", fontsize=7.2, frameon=True, facecolor="white", edgecolor="0.82", ncol=2)

    for ax in axes[2, :]:
        ax.set_xlabel("Window time (20–40 min)  [min]", fontsize=9.2)
    for ax in axes[:, 0]:
        ax.set_ylabel(r"$T_{\mathrm{ref}}(t) - T_i(t)$  [mK]", fontsize=9.2)

    fig1.tight_layout()
    save_fig(fig1, "offset_repeatability_set_37")
    plt.close(fig1)

    # --- 2) Inter-run calibration repeatability error E_ij vs circular distance d (all 55 tree sets, excl. discarded) ---
    r1_tree_sets = [s for s in sorted(set_results) if s in list(range(3, 12)) + list(range(13, 49)) + [59, 60]]
    r2_sets = [s for s in sorted(set_results) if 49 <= s <= 55]
    r3_sets = [s for s in sorted(set_results) if s == 57]

    d_list = list(range(0, 7))
    means, sems, medians = [0.0], [0.0], [0.0]
    n_pairs_list = [0]
    for d in range(1, 7):
        evals = []
        for s in r1_tree_sets + r2_sets + r3_sets:
            if s not in pairwise_errors:
                continue
            disc = set_results[s]["discarded_ids"]
            cids = set_results[s]["crown_ids"]
            edf = pairwise_errors[s]
            for i in range(12):
                for j in range(i + 1, 12):
                    if cids[i] in disc or cids[j] in disc:
                        continue
                    if min(abs(i - j), 12 - abs(i - j)) == d:
                        v = edf.iloc[i, j]
                        if pd.notna(v) and np.isfinite(v):
                            evals.append(float(v))
        arr_e = np.array(evals)
        means.append(float(arr_e.mean()))
        sems.append(float(arr_e.std(ddof=1) / np.sqrt(len(arr_e))))
        medians.append(float(np.median(arr_e)))
        n_pairs_list.append(len(arr_e))

    fig2, axd = plt.subplots(figsize=(6.2, 4.05))
    axd.errorbar(
        d_list, means, yerr=sems,
        fmt="-o", color="#1b4f72", ecolor="#1b4f72", lw=1.4, ms=5.5, capsize=3.2,
        label=f"Mean $\\pm$ SEM ({sum(n_pairs_list)} validated pairs, 55 sets)",
    )
    axd.plot(
        d_list, medians,
        "--s", color="#b03a2e", lw=1.15, ms=4.5, alpha=0.88,
        label="Median pairwise repeatability",
    )
    for d in range(1, 7):
        axd.annotate(
            f"{means[d]:.2f}",
            xy=(d, means[d] + sems[d]),
            xytext=(0, 5), textcoords="offset points",
            ha="center", va="bottom", fontsize=8.3, color="#1b4f72",
        )

    axd.set_xticks(d_list)
    axd.set_xticklabels([f"{d}\n({d*30}°)" for d in d_list])
    axd.set_xlim(-0.3, 6.35)
    axd.set_ylim(0, max(means) * 1.22)
    axd.set_xlabel("Circular separation distance $d$ along 12-RTD crown")
    axd.set_ylabel(r"Run-to-run repeatability $\sigma_{\mathrm{rep},ij}$  [mK]")
    axd.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    axd.legend(frameon=True, facecolor="white", edgecolor="0.82", loc="lower right")
    fig2.tight_layout()
    save_fig(fig2, "distance_error_crown")
    plt.close(fig2)


def generate_histograms_and_sigmas(set_results: dict):
    plt = apply_pub_style()

    # --- 1) Representative sensor-by-sensor repeatability for Sets 25 to 31 ---
    subset_sets = [25, 26, 27, 28, 29, 30, 31]
    set_palette = ["#1b4f72", "#b03a2e", "#1e8449", "#7d3c98", "#b9770e", "#117864", "#2e4053"]
    set_markers = ["o", "s", "^", "D", "v", "P", "X"]

    fig1, axs = plt.subplots(figsize=(8.6, 3.9))
    x_pos = 0
    boundaries = []
    centers = []
    all_vals = []

    for idx_s, s in enumerate(subset_sets):
        start_x = x_pos
        ch_dict = set_results[s]["channels"]
        pts_x, pts_y = [], []
        for ch in range(1, 13):
            st = ch_dict[ch]
            if st["is_discarded"] or st["is_zero_ref_entry"]:
                continue
            val = st["sigma_mK"]
            if pd.notna(val) and np.isfinite(val):
                pts_x.append(x_pos)
                pts_y.append(val)
                all_vals.append(val)
                x_pos += 1
        axs.scatter(
            pts_x, pts_y,
            color=set_palette[idx_s], marker=set_markers[idx_s], s=34, zorder=3,
            label=f"Set {s} ($n={len(pts_y)}$)",
        )
        centers.append((start_x + x_pos - 1) / 2.0)
        if idx_s < len(subset_sets) - 1:
            boundaries.append(x_pos - 0.5)

    for b in boundaries:
        axs.axvline(b, color="0.78", ls="--", lw=0.8)
    axs.axhline(3.0, color="#b03a2e", ls="--", lw=1.1, label="Acceptance cut (3.0 mK)")

    axs.set_xticks(centers)
    axs.set_xticklabels([f"Set {s}" for s in subset_sets])
    axs.set_xlim(-1.0, x_pos)
    axs.set_ylim(0.0, 3.72)
    axs.set_xlabel("Calibration set (validated crown RTDs, excluding bridge reference zero-entries)")
    axs.set_ylabel(r"Repeatability $\sigma_{\mathrm{rep}}$  [mK]")
    axs.set_title(
        f"Sensor-by-sensor repeatability across Sets 25–31 ($n = {len(all_vals)}$, $\\mu = {np.mean(all_vals):.2f}$ mK, $\\sigma = {np.std(all_vals):.2f}$ mK)",
        fontsize=10.1,
    )
    axs.grid(True, axis="y", linestyle="--", linewidth=0.5, alpha=0.35)
    axs.legend(frameon=True, facecolor="white", edgecolor="0.82", ncol=4, fontsize=8.0, loc="upper right")
    fig1.tight_layout()
    save_fig(fig1, "sigmas_sets_25_31")
    plt.close(fig1)

    # --- 2) Two-panel vector histograms: (a) Validated R1 vs R2 vs R3; (b) Unique R1 before vs after quality cuts ---
    r1_tree_sets = [s for s in sorted(set_results) if s in list(range(3, 12)) + list(range(13, 49)) + [59, 60]]
    r2_sets = [s for s in sorted(set_results) if 49 <= s <= 55]
    r3_sets = [s for s in sorted(set_results) if s == 57]

    def get_round_vals(slist):
        out = []
        for s in slist:
            for ch, st in set_results[s]["channels"].items():
                if not st["is_discarded"] and not st["is_zero_ref_entry"] and pd.notna(st["sigma_mK"]):
                    out.append(float(st["sigma_mK"]))
        return np.array(out)

    v_r1 = get_round_vals(r1_tree_sets)
    v_r2 = get_round_vals(r2_sets)
    v_r3 = get_round_vals(r3_sets)

    # Unique Round 1 sensors before rescue/cuts (first appearance of each unique sensor ID, no duplicates!)
    first_app = {}
    for s in r1_tree_sets:
        for ch, st in set_results[s]["channels"].items():
            sid = st["sensor_id"]
            if sid not in first_app:
                first_app[sid] = st
    v_r1_raw_unique = np.array([
        float(st["sigma_mK"]) for st in first_app.values()
        if not st["is_zero_ref_entry"] and pd.notna(st["sigma_mK"])
    ])

    fig2, (axh1, axh2) = plt.subplots(1, 2, figsize=(11.4, 4.35))

    # Panel (a): Validated R1, R2, R3 (density / normalized or counts? Normalized density lets R1/R2/R3 compare cleanly!)
    bins_a = np.arange(0.0, 4.6, 0.25)
    axh1.hist(
        v_r1, bins=bins_a, density=True, histtype="stepfilled",
        color="#2b5c8f", alpha=0.30, edgecolor="#1b4f72", lw=1.35,
        label=f"Round 1: 47 tree sets ($n={len(v_r1)}$, $\\mu={v_r1.mean():.2f}$, $\\sigma={v_r1.std():.2f}$ mK)",
    )
    axh1.hist(
        v_r2, bins=bins_a, density=True, histtype="stepfilled",
        color="#e67e22", alpha=0.30, edgecolor="#b9770e", lw=1.35,
        label=f"Round 2: 7 bridge sets ($n={len(v_r2)}$, $\\mu={v_r2.mean():.2f}$, $\\sigma={v_r2.std():.2f}$ mK)",
    )
    axh1.hist(
        v_r3, bins=bins_a, density=True, histtype="step",
        edgecolor="#1e8449", lw=1.75, ls="-",
        label=f"Round 3: 1 bridge set ($n={len(v_r3)}$, $\\mu={v_r3.mean():.2f}$, $\\sigma={v_r3.std():.2f}$ mK)",
    )
    axh1.axvline(3.0, color="#b03a2e", ls="--", lw=1.05, label="3.0 mK acceptance cut")
    axh1.set_xlim(0.0, 4.5)
    axh1.set_xlabel(r"Repeatability standard deviation $\sigma_{\mathrm{rep}}$  [mK]")
    axh1.set_ylabel("Probability density  [mK$^{-1}$]")
    axh1.set_title("(a) Validated sensors by calibration round", fontsize=10.2)
    axh1.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    axh1.legend(frameon=True, facecolor="white", edgecolor="0.82", fontsize=8.0, loc="upper right")

    # Panel (b): Unique Round 1 sensors BEFORE vs AFTER quality cuts & rescue sets (counts, with overflow bin >= 5.5 mK)
    overflow_edge = 5.5
    bins_b = np.arange(0.0, overflow_edge + 0.251, 0.25)  # last bin [5.25, 5.50] -> we add [5.5, 5.75] as overflow!
    bins_b_ext = np.append(bins_b, overflow_edge + 0.25)

    raw_clipped = np.clip(v_r1_raw_unique, 0.0, overflow_edge + 0.12)
    val_clipped = np.clip(v_r1, 0.0, overflow_edge + 0.12)
    n_overflow = int(np.sum(v_r1_raw_unique > overflow_edge))

    axh2.hist(
        raw_clipped, bins=bins_b_ext, histtype="stepfilled",
        color="#c0392b", alpha=0.25, edgecolor="#922b21", lw=1.25,
        label=f"Before cuts & re-testing ($n={len(v_r1_raw_unique)}$, $\\mu={v_r1_raw_unique.mean():.2f}$, $\\sigma={v_r1_raw_unique.std():.2f}$ mK)",
    )
    axh2.hist(
        val_clipped, bins=bins_b_ext, histtype="stepfilled",
        color="#2b5c8f", alpha=0.35, edgecolor="#1b4f72", lw=1.35,
        label=f"Validated after re-testing ($n={len(v_r1)}$, $\\mu={v_r1.mean():.2f}$, $\\sigma={v_r1.std():.2f}$ mK)",
    )
    axh2.axvline(3.0, color="#b03a2e", ls="--", lw=1.05, label="3.0 mK cut (5.0 mK in initial sets)")
    if n_overflow > 0:
        axh2.annotate(
            f"Overflow\n$>5.5$ mK\n($n={n_overflow}$, up to 25 mK)",
            xy=(overflow_edge + 0.125, n_overflow + 1.5),
            xytext=(overflow_edge - 0.85, 22),
            arrowprops=dict(arrowstyle="->", color="#922b21", lw=0.9),
            ha="center", fontsize=7.8, color="#922b21",
        )

    axh2.set_xlim(0.0, overflow_edge + 0.35)
    xt = [0, 1, 2, 3, 4, 5, overflow_edge + 0.125]
    axh2.set_xticks(xt)
    axh2.set_xticklabels(["0", "1", "2", "3", "4", "5", ">5.5"])
    axh2.set_xlabel(r"Repeatability standard deviation $\sigma_{\mathrm{rep}}$  [mK]")
    axh2.set_ylabel("Number of unique Round 1 entries")
    axh2.set_title("(b) Round 1 unique sensors: effect of cuts and re-testing", fontsize=10.2)
    axh2.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    axh2.legend(frameon=True, facecolor="white", edgecolor="0.82", fontsize=7.9, loc="upper right")

    fig2.tight_layout()
    save_fig(fig2, "repeatability_histograms_rounds")
    plt.close(fig2)

    # --- 3) Calibration constants and closure of the multi-round tree (from recompute_tree_constants.py) ---
    generate_constants_figure(set_results)



def generate_constants_figure(set_results: dict):
    """Calibration constants C_i = T_i - T_ABS and closure of the paths (recomputed, see recompute_tree_constants.py)."""
    plt = apply_pub_style()
    rec = REPO_PKG / "data" / "results" / "calibration_constants_recomputed.csv"
    if not rec.exists():
        raise FileNotFoundError("Run scripts/recompute_tree_constants.py first.")
    df = pd.read_csv(rec)
    c_mk = (df["C_K"].values - df["C_K"].mean()) * 1e3
    ms = df[df["N_paths"] >= 2]
    spread = ms["path_spread_K"].values * 1e3

    # Bridge pairs promoted from Round 1 to Round 2: difference between the two measurements of the same pair
    r2_ids = [49, 50, 51, 52, 53, 54, 55]
    r1_ids = [s for s in sorted(set_results) if s in list(range(3, 12)) + list(range(13, 46))]
    bdiff_3yr, bdiff_same = [], []
    for s1 in r1_ids:
        m1 = set_results[s1].get("mean_matrix")
        if m1 is None:
            continue
        for s2 in r2_ids:
            m2 = set_results.get(s2, {}).get("mean_matrix")
            if m2 is None:
                continue
            common = [x for x in m1.index[:12] if x in m2.index[:12]]
            if len(common) == 2:
                a, b = common
                d1, d2 = float(m1.loc[a, b]), float(m2.loc[a, b])
                if np.isfinite(d1) and np.isfinite(d2):
                    if s1 <= 15:
                        bdiff_3yr.append(d2 - d1)
                    else:
                        bdiff_same.append(d2 - d1)
    bdiff = np.array(bdiff_3yr + bdiff_same, dtype=float)
    f_err = df["formal_err_K"].values * 1e3
    print(f"[constants] n={len(df)}, spread(C_i)={np.std(c_mk, ddof=1):.1f} mK, formal_err median={np.median(f_err):.2f} mK")
    print(f"[closure] n={len(spread)}, median={np.median(spread):.2f}, p95={np.percentile(spread,95):.2f}, max={spread.max():.2f} mK")
    print(f"[bridge R1->R2] n={len(bdiff)}, mean={bdiff.mean():+.2f}, med|d|={np.median(np.abs(bdiff)):.2f}, RMS={np.sqrt(np.mean(bdiff**2)):.2f}, max|d|={np.abs(bdiff).max():.2f} mK")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.05))

    # Panel (a): Pre-calibration raw sensor offsets (why calibration is required)
    ax1.hist(c_mk, bins=np.linspace(-420, 460, 31), color="#5d6d7e", alpha=0.82, edgecolor="#1c2833", lw=0.7)
    ax1.set_xlim(-420, 460)
    ax1.set_xlabel(r"Uncalibrated factory offset $T_i^{\mathrm{raw}} - \langle T^{\mathrm{raw}} \rangle$  [mK]")
    ax1.set_ylabel("Number of RTDs")
    ax1.set_title("(a) Before calibration: intrinsic RTD offset spread", fontsize=10.1)
    ax1.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    ax1.text(
        0.97, 0.95,
        f"$n = {len(c_mk)}$ RTDs\nFactory r.m.s. $= {np.std(c_mk, ddof=1):.0f}$ mK\n(subtracted via $T_i^{{\\mathrm{{cal}}}} = T_i^{{\\mathrm{{raw}}}} - C_i$)",
        transform=ax1.transAxes, ha="right", va="top", fontsize=8.3,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="0.8", alpha=0.94),
    )

    # Panel (b): Post-calibration validation — Round 2 vs Round 1 residual on all 42 promoted bridge pairs inside +-5 mK band
    y_min, y_max = -14.8, 11.5
    x_3yr = np.arange(1, len(bdiff_3yr) + 1)
    x_same = np.arange(len(bdiff_3yr) + 1, len(bdiff) + 1)
    ax2.axhspan(-5.0, 5.0, color="#2e7d32", alpha=0.11, label=r"DUNE requirement ($\pm 5$ mK)")
    ax2.axhline(5.0, color="#2e7d32", ls=":", lw=0.9)
    ax2.axhline(-5.0, color="#2e7d32", ls=":", lw=0.9)
    ax2.axhline(0.0, color="0.30", ls="--", lw=0.95)
    in_3yr = [i for i, v in enumerate(bdiff_3yr) if y_min <= v <= y_max]
    out_3yr = [(x_3yr[i], bdiff_3yr[i]) for i, v in enumerate(bdiff_3yr) if v < y_min]
    ax2.scatter(
        [x_3yr[i] for i in in_3yr], [bdiff_3yr[i] for i in in_3yr],
        color="#d35400", marker="s", s=38, zorder=3,
        label=f"1–3 year interval, 2022–2024$\\rightarrow$2025 ($n={len(bdiff_3yr)}$, 1 at $-37$ mK)",
    )
    for xo, yo in out_3yr:
        ax2.annotate(
            f"1 pair at {yo:.1f} mK",
            xy=(xo, y_min + 0.15), xytext=(xo + 3.2, y_min + 1.5),
            arrowprops=dict(arrowstyle="-|>", color="#d35400", lw=1.2),
            color="#b94a00", fontsize=7.9, va="center", ha="left",
        )
    ax2.scatter(
        x_same, bdiff_same, color="#1b4f72", marker="o", s=34, zorder=3,
        label=f"Same-year interval ($n={len(bdiff_same)}$, r.m.s. $={np.sqrt(np.mean(np.square(bdiff_same))):.1f}$ mK)",
    )
    ax2.set_xlim(0, len(bdiff) + 1)
    ax2.set_ylim(y_min, y_max)
    ax2.set_xlabel("Promoted Round 1 $\\rightarrow$ Round 2 bridge pair index")
    ax2.set_ylabel(r"Post-calibration residual $C_{\mathrm{B1,B2}}^{(\mathrm{R2})} - C_{\mathrm{B1,B2}}^{(\mathrm{R1})}$  [mK]")
    ax2.set_title("(b) After calibration: inter-round reproducibility", fontsize=10.1)
    ax2.grid(True, linestyle="--", linewidth=0.5, alpha=0.35)
    ax2.text(
        0.97, 0.04,
        f"Median $|\\Delta| = {np.median(np.abs(bdiff)):.2f}$ mK (r.m.s. $= {np.sqrt(np.mean(bdiff**2)):.2f}$ mK)\n"
        f"Tree uncertainty $\\sigma_{{C_i}}$: median $= {np.median(f_err):.1f}$ mK",
        transform=ax2.transAxes, ha="right", va="bottom", fontsize=7.9,
        bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="0.8", alpha=0.94),
    )
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="0.82", fontsize=7.5)

    fig.tight_layout()
    save_fig(fig, "calibration_constants_and_closure")
    plt.close(fig)


def generate_tree_schematics():
    plt = apply_pub_style()
    from matplotlib.patches import FancyBboxPatch, Circle

    # --- 1) Clean vector diagram of FD-HD 4-Round Calibration Tree ---
    fig1, ax = plt.subplots(figsize=(11.6, 5.2))
    ax.set_xlim(-1, 104)
    ax.set_ylim(0, 56)
    ax.axis("off")

    col_done = "#2e7d32"
    col_done_fill = "#dcedc8"
    col_pend = "#7f8c8d"
    col_pend_fill = "#f2f4f4"

    def draw_box(x, y, w, h, title, sub, done=True, dashed=False, title_fs=8.5, sub_fs=7.5):
        ec = col_done if done else col_pend
        fc = col_done_fill if done else col_pend_fill
        ls = "--" if dashed else "-"
        box = FancyBboxPatch(
            (x - w / 2, y - h / 2), w, h,
            boxstyle="round,pad=0.28,rounding_size=1.0",
            facecolor=fc, edgecolor=ec, linewidth=1.35, linestyle=ls,
        )
        ax.add_patch(box)
        ax.text(x, y + 1.1, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color="#1c2833")
        ax.text(x, y - 1.3, sub, ha="center", va="center", fontsize=sub_fs, color="#2c3e50")

    def arrow(x1, y1, x2, y2, label=None, lx=0, ly=0):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.4", color="#34495e", lw=1.05),
        )
        if label:
            ax.text((x1 + x2) / 2 + lx, (y1 + y2) / 2 + ly, label, fontsize=7.6, color="#34495e", ha="center")

    # Round labels on far left (well separated from boxes)
    for ry, rtxt in [(8.5, "Round 1"), (22.0, "Round 2"), (35.5, "Round 3"), (48.0, "Round 4")]:
        ax.text(0.2, ry, rtxt, ha="left", va="center", fontsize=9.4, fontweight="bold", color="#1b4f72")

    # Early APA sets + Central Reference Cross-Calibration Set
    draw_box(15.5, 8.5, 12.6, 6.2, "Early APA sets", "2 sets (24 RTDs)", done=True)
    draw_box(15.5, 22.0, 12.6, 6.2, "Central Ref. Set", "12 bath ref. probes", done=True)
    arrow(15.5, 11.8, 15.5, 18.7, "central\nrefs", lx=-3.6, ly=-0.3)

    # Main Left Branch: 36 R1 sets -> 6 R2 sets (R2-1..R2-6) -> R3-1
    r1_left_xs = [27.5, 36.2, 44.9, 53.6, 62.3, 71.0]
    r2_labels = [f"Bridge R2-{k}" for k in range(1, 7)]
    for idx_g, gx in enumerate(r1_left_xs):
        draw_box(gx, 8.5, 7.6, 6.2, "6 R1 sets", "72 RTDs", done=True)
        draw_box(gx, 22.0, 7.6, 6.0, r2_labels[idx_g], "12 bridge RTDs", done=True, title_fs=8.1, sub_fs=7.1)
        arrow(gx, 11.8, gx, 18.9, "2/set" if idx_g == 0 else None, lx=-2.5)
        arrow(gx, 25.2, 49.25, 32.2)

    ax.text(49.25, 2.2, "Main branch: 36 Round 1 sets (incl. re-tested sets) — all calibrated",
            ha="center", fontsize=8.0, color="#1c2833")

    draw_box(49.25, 35.5, 19.5, 6.2, "Round 3 — Bridge R3-1", "12 bridge RTDs (2 per R2 set)", done=True)

    # Right Branch: 6 R1 sets -> R2-7 (done), and 7 R1 sets (5 done, 2 sched.) -> R2-8 (sched.) -> R3-2 -> R4
    draw_box(81.5, 8.5, 8.6, 6.2, "6 R1 sets", "72 RTDs", done=True)
    draw_box(81.5, 22.0, 8.6, 6.0, "Bridge R2-7", "12 bridge RTDs", done=True, title_fs=8.1, sub_fs=7.1)
    arrow(81.5, 11.8, 81.5, 18.9, "2/set", lx=-2.5)

    draw_box(94.5, 8.5, 14.2, 6.2, "7 R1 sets", "5 calibrated, 2 sched.", done=False, dashed=True, title_fs=8.2, sub_fs=7.2)
    draw_box(94.5, 22.0, 10.5, 6.0, "Bridge R2-8", "scheduled", done=False, dashed=True, title_fs=8.1)
    arrow(94.5, 11.8, 94.5, 18.9)

    draw_box(88.0, 35.5, 17.5, 6.2, "Round 3 — Bridge R3-2", "12 bridge RTDs (6 + 6, sched.)", done=False, dashed=True, title_fs=8.2, sub_fs=7.1)
    arrow(81.5, 25.2, 86.2, 32.2, "6", lx=-1.8)
    arrow(94.5, 25.2, 89.8, 32.2, "6", lx=1.8)

    draw_box(73.5, 48.0, 23.5, 6.2, "Round 4 Global Closure", "Links both Round 3 branches (scheduled)", done=False, dashed=True)
    arrow(49.25, 38.8, 67.5, 44.8, "6 RTDs", lx=-4.2, ly=0.8)
    arrow(88.0, 38.8, 79.5, 44.8, "6 RTDs", lx=4.2, ly=0.8)

    # Legend box cleanly in empty upper-left space (x = 9..56, y = 46..53)
    leg_done = FancyBboxPatch((9.2, 50.2), 2.4, 2.1, boxstyle="round,pad=0.08", facecolor=col_done_fill, edgecolor=col_done, lw=1.2)
    leg_pend = FancyBboxPatch((9.2, 46.6), 2.4, 2.1, boxstyle="round,pad=0.08", facecolor=col_pend_fill, edgecolor=col_pend, lw=1.2, ls="--")
    ax.add_patch(leg_done)
    ax.add_patch(leg_pend)
    ax.text(12.4, 51.25, "Calibrated in LN$_2$ (49 Round 1 sets, 7 Round 2 sets, 1 Round 3 set, 1 central-ref. set)", va="center", fontsize=8.0)
    ax.text(12.4, 47.65, "Scheduled closure sets (2 Round 1, 1 Round 2, 1 Round 3, 1 Round 4)", va="center", fontsize=8.0)

    fig1.tight_layout()
    save_fig(fig1, "fd_hd_calibration_tree")
    plt.close(fig1)

    # --- 2) Clean vector diagram of Two-Round Frame Sensors Calibration Tree (FRAME_SET1..15 all measured!) ---
    fig2, ax2 = plt.subplots(figsize=(9.6, 3.6))
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 36)
    ax2.axis("off")

    ax2.text(3.0, 8.5, "Round 1", ha="left", va="center", fontsize=9.5, fontweight="bold", color="#1b4f72")
    ax2.text(3.0, 27.5, "Round 2", ha="left", va="center", fontsize=9.5, fontweight="bold", color="#1b4f72")

    xs_f = np.linspace(15, 94, 15)
    for idx_f, xf in enumerate(xs_f, start=1):
        n_rtd = "2" if idx_f in (1, 2) else ("8" if idx_f == 3 else "12")
        circ = Circle((xf, 8.5), radius=2.15, facecolor=col_done_fill, edgecolor=col_done, lw=1.3)
        ax2.add_patch(circ)
        ax2.text(xf, 8.5, f"F{idx_f}", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#1c2833")
        ax2.text(xf, 4.6, f"{n_rtd} RTDs", ha="center", va="center", fontsize=6.7, color="#34495e")
        ax2.annotate(
            "", xy=(54.5 + (xf - 54.5) * 0.18, 24.0), xytext=(xf, 10.9),
            arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.35", color="#34495e", lw=0.85),
        )

    box_r2 = FancyBboxPatch(
        (38.5, 24.3), 32.0, 6.6,
        boxstyle="round,pad=0.3,rounding_size=1.1",
        facecolor=col_pend_fill, edgecolor=col_pend, lw=1.35, linestyle="--",
    )
    ax2.add_patch(box_r2)
    ax2.text(54.5, 28.6, "Round 2 Bridge Set(s)", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#1c2833")
    ax2.text(54.5, 26.2, "Links promoted bridge sensors across Round 1 sets", ha="center", va="center", fontsize=7.8, color="#2c3e50")

    ld = Circle((16.5, 31.8), radius=1.1, facecolor=col_done_fill, edgecolor=col_done, lw=1.2)
    lp = FancyBboxPatch((15.4, 27.6), 2.2, 2.0, boxstyle="round,pad=0.05", facecolor=col_pend_fill, edgecolor=col_pend, lw=1.2, ls="--")
    ax2.add_patch(ld)
    ax2.add_patch(lp)
    ax2.text(18.6, 31.8, "Measured in LN$_2$ (15 Round 1 sets, 156 RTDs)", va="center", fontsize=8.0)
    ax2.text(18.6, 28.6, "Round 2 linking set (scheduled)", va="center", fontsize=8.0)

    fig2.tight_layout()
    save_fig(fig2, "frame_sensors_tree")
    plt.close(fig2)


def generate_frame_and_ref58_figure(lf: pd.DataFrame, file_idx: dict[str, Path]):
    """Generate two-panel vector figure for standard APA frame RTDs (FRAME_SET4-15) and central ref probes (Set 58)."""
    plt = apply_pub_style()

    # Panel (a): Standard APA frame RTDs (FRAME_SET4..15)
    sigma_dir = REPO_PKG / "notebooks" / "outputs" / "offset_repeatability_FRAME_SET"
    sigma_files = sorted(sigma_dir.glob("FRAME_SET*_global_sigmas.csv"))
    crown_sigmas = []
    for f in sigma_files:
        df_s = pd.read_csv(f)
        for _, r in df_s.iterrows():
            sid = str(r.iloc[0]).replace(".0", "").strip()
            if sid.startswith("10") and len(sid) == 4:
                continue  # exclude central STS reference sensors 1001..1012
            crown_sigmas.append(float(r.iloc[1]))
    crown_sigmas = np.array(crown_sigmas, dtype=float)

    # Panel (b): Set 58 (12 central bath reference probes cross-calibrated in LN2)
    s58 = lf[
        (lf["CalibSetNumber"] == "58")
        & (lf["Type"] == "Cal")
        & (~lf["Filename"].str.contains("_pre", na=False))
        & (lf["Selection"].fillna("") != "BAD")
    ]
    run_windows = []
    for _, r in s58.iterrows():
        fpath = find_txt_file(r["Filename"], file_idx)
        if fpath is None:
            continue
        df_r = load_raw_txt(fpath)
        mapping = get_sensor_mapping(r)
        t_end = df_r.index.max()
        win = df_r.loc[df_r.index >= t_end - pd.Timedelta(minutes=20)].copy()
        win = win.rename(columns={f"channel_{ch}": str(sid) for ch, sid in mapping.items()})
        run_windows.append(win)

    mapping_0 = get_sensor_mapping(s58.iloc[0])
    crown_58 = [str(mapping_0[ch]) for ch in range(1, 13)]
    ref_master = crown_58[0]  # 48176
    probes_other = crown_58[1:]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.15), gridspec_kw={"width_ratios": [1.0, 1.15]})

    # --- Panel (a): Histogram of FRAME_SET4..15 ---
    bins = np.linspace(0.0, 6.5, 27)
    ax1.hist(crown_sigmas, bins=bins, color="#3b6fb6", alpha=0.82, edgecolor="#1c2833", linewidth=0.75)
    mu_f = float(np.mean(crown_sigmas))
    med_f = float(np.median(crown_sigmas))
    sd_f = float(np.std(crown_sigmas, ddof=1))
    ax1.axvline(mu_f, color="#c0392b", linestyle="-", linewidth=1.35, label=f"Mean = {mu_f:.2f} mK")
    ax1.axvline(med_f, color="#1e8449", linestyle="--", linewidth=1.35, label=f"Median = {med_f:.2f} mK")
    ax1.set_xlim(0.0, 6.5)
    ax1.set_xlabel("Run-to-run offset repeatability $\\sigma_{\\mathrm{rep}}$ [mK]")
    ax1.set_ylabel("Number of frame sensors")
    ax1.set_title("(a) Standard APA frame RTDs (12 multi-run sets)", pad=7)
    ax1.grid(True, linestyle=":", alpha=0.45)
    stats_box = (
        f"$n = {len(crown_sigmas)}$ crown pairs\n"
        f"$\\mu = {mu_f:.2f}$ mK, $\\sigma = {sd_f:.2f}$ mK\n"
        f"95th pct. = {np.percentile(crown_sigmas, 95):.2f} mK"
    )
    ax1.text(
        0.96, 0.62, stats_box, transform=ax1.transAxes,
        ha="right", va="top", fontsize=8.4,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#bdc3c7", alpha=0.94),
    )
    ax1.legend(loc="upper right", frameon=True, edgecolor="#bdc3c7")

    # --- Panel (b): Set 58 run-by-run residuals relative to 48176 ---
    run_colors = ["#1f77b4", "#2ca02c", "#ff7f0e", "#9467bd"]
    run_markers = ["o", "s", "^", "D"]
    x_pos = np.arange(len(probes_other))
    sigmas_58 = []

    for r_idx, win in enumerate(run_windows):
        res_r = []
        for sid in probes_other:
            all_runs_off = [(w[sid] - w[ref_master]).mean() * 1000.0 for w in run_windows]
            cur_off = (win[sid] - win[ref_master]).mean() * 1000.0
            res_r.append(cur_off - float(np.mean(all_runs_off)))
        jitter = (r_idx - 1.5) * 0.085
        ax2.scatter(
            x_pos + jitter, res_r,
            color=run_colors[r_idx % len(run_colors)],
            marker=run_markers[r_idx % len(run_markers)],
            s=26, alpha=0.88, zorder=3,
            label=f"Valid run {r_idx + 1}",
        )

    for idx_p, sid in enumerate(probes_other):
        vals = [(w[sid] - w[ref_master]).mean() * 1000.0 for w in run_windows]
        sd = float(np.std(vals, ddof=1))
        sigmas_58.append(sd)
        ax2.errorbar(
            idx_p, 0.0, yerr=sd,
            fmt="none", ecolor="#2c3e50", elinewidth=1.25, capsize=3.5, capthick=1.1, zorder=2,
        )

    ax2.errorbar([], [], yerr=[], fmt="none", ecolor="#2c3e50", elinewidth=1.25, capsize=3.5, label="$\\pm 1\\sigma_{\\mathrm{rep}}$")
    ax2.axhline(0.0, color="#7f8c8d", linestyle="--", linewidth=0.9, zorder=1)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels([f"Ref. {k}" for k in range(2, len(probes_other) + 2)], rotation=32, ha="right", fontsize=8.4)
    ax2.set_ylim(-3.9, 4.3)
    ax2.set_ylabel("Centered offset residual vs. Ref. 1  [mK]")
    ax2.set_xlabel("Central bath reference probe")
    ax2.set_title("(b) Central bath reference probes cross-calibration", pad=7)
    ax2.grid(True, linestyle=":", alpha=0.45)
    ax2.text(
        0.03, 0.95,
        f"Mean $\\sigma_{{\\mathrm{{rep}}}} = {np.mean(sigmas_58):.2f}$ mK\nMedian = {np.median(sigmas_58):.2f} mK",
        transform=ax2.transAxes, ha="left", va="top", fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#bdc3c7", alpha=0.94),
    )
    ax2.legend(loc="upper right", ncol=2, fontsize=7.8, frameon=True, edgecolor="#bdc3c7")

    fig.tight_layout()
    save_fig(fig, "frame_and_ref58_results")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stats", action="store_true")
    parser.add_argument("--run-plots", action="store_true")
    parser.add_argument("--set-plots", action="store_true")
    parser.add_argument("--histograms", action="store_true")
    parser.add_argument("--trees", action="store_true")
    parser.add_argument("--frame-ref58", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Optional output directory for publication vector PDFs (default: RTD_Calibration_VGP/outputs/paper_figures).",
    )
    args = parser.parse_args()

    global PAPER_FIGS_DIR
    if args.out_dir is not None:
        PAPER_FIGS_DIR = args.out_dir.expanduser().resolve()

    lf, sensors_cfg = load_metadata()
    file_idx = build_file_index()

    need_stats = args.stats or args.set_plots or args.histograms or args.all
    set_results, pairwise_errors = ({}, {})
    if need_stats:
        set_results, pairwise_errors = compute_all_sets_stats(lf, sensors_cfg, file_idx)

    if args.stats:
        print_verified_summary(set_results, pairwise_errors)
    if args.run_plots or args.all:
        generate_run_level_plots(lf, file_idx)
    if args.set_plots or args.all:
        generate_set_level_plots(lf, sensors_cfg, file_idx, set_results, pairwise_errors)
    if args.histograms or args.all:
        generate_histograms_and_sigmas(set_results)
    if args.trees or args.all:
        generate_tree_schematics()
    if args.frame_ref58 or args.all:
        generate_frame_and_ref58_figure(lf, file_idx)


if __name__ == "__main__":
    main()
