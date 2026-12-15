#!/usr/bin/env python3
"""
Independent recomputation of the multi-round calibration constants C_i = T_i - T_ABS
directly from LogFile.csv + raw cryogenic run .txt files (20-40 min equilibrium window).

Convention:
  - D[s].loc[a, b] = <T_a - T_b> in K (set-level mean over valid runs after 3xIQR outlier filter)
  - E[s].loc[a, b] = run-to-run repeatability sigma_rep(a, b) in K

Chain for a Round 1 sensor i in set s:
    i -> A   (A = one of the two bridge sensors of set s, measured in set s)
    A -> A'  (A' = bridge sensor of the Round 2 set t that also contains A, measured in set t)
    A' -> ABS (ABS = absolute reference 48484, measured in the Round 3 set 57)
C_i = d(i, A) + d(A, A') + d(A', ABS)

The script also reports:
  1. Path-to-path closure (max - min across the 2-4 paths of each sensor to ABS)
  2. Direct Round 1 -> Round 2 inter-round reproducibility on all promoted bridge pairs.

Usage: .venv/bin/python RTD_Calibration_VGP/scripts/recompute_tree_constants.py
"""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_paper_figures import (  # noqa: E402
    build_file_index,
    compute_all_sets_stats,
    load_metadata,
)

PKG = SCRIPT_DIR.parent
OLD_CSV = PKG / "data" / "results" / "calibration_constants_tree.csv"
OUT_CSV = PKG / "data" / "results" / "calibration_constants_recomputed.csv"

ABS_SENSOR = "48484"
R3_SET = 57
R2_SETS = [49, 50, 51, 52, 53, 54]       # All 6 Round 2 sets connected to Round 3 Set 57
ALL_R2_SETS = [49, 50, 51, 52, 53, 54, 55]


def to_str_df(df_mK: pd.DataFrame) -> pd.DataFrame:
    out = (df_mK * 1e-3).copy()
    out.index = [str(x) for x in out.index]
    out.columns = [str(x) for x in out.columns]
    return out


def main():
    lf, sensors_cfg = load_metadata()
    file_idx = build_file_index()
    set_results, pairwise_errors = compute_all_sets_stats(lf, sensors_cfg, file_idx)

    avail = sorted(s for s in set_results if set_results[s].get("mean_matrix") is not None and s in pairwise_errors)
    D = {s: to_str_df(set_results[s]["mean_matrix"]) for s in avail}
    E = {s: to_str_df(pairwise_errors[s]) for s in avail}
    discarded = {
        s: {str(int(x)) for x in (sensors_cfg.get(s, {}).get("discarded") or [])}
        for s in avail
    }

    def crown(s: int) -> list[str]:
        return list(D[s].index[:12])

    r3_crown = crown(R3_SET)
    r2_bridge = {t: [x for x in crown(t) if x in r3_crown] for t in R2_SETS}
    r1_sets = [s for s in avail if s not in ALL_R2_SETS + [R3_SET, 58] and 3 <= s <= 48]

    rows = []
    for s in r1_sets:
        sens = crown(s)
        link = None
        for t in R2_SETS:
            common = [x for x in sens if x in crown(t)]
            if len(common) == 2:
                link = (t, common)
                break
        if link is None:
            continue
        t, bridges = link
        a2 = [x for x in r2_bridge[t] if x not in discarded.get(t, set())]
        bridges_valid = [b for b in bridges if b not in discarded.get(s, set()) and b not in discarded.get(t, set())]
        for i in sens:
            if i in discarded.get(s, set()):
                continue
            paths, perr = [], []
            for A in bridges_valid:
                for A2 in a2:
                    try:
                        d1, e1 = D[s].loc[i, A], E[s].loc[i, A]
                        d2, e2 = D[t].loc[A, A2], E[t].loc[A, A2]
                        d3, e3 = D[R3_SET].loc[A2, ABS_SENSOR], E[R3_SET].loc[A2, ABS_SENSOR]
                    except KeyError:
                        continue
                    vals = np.array([d1, d2, d3, e1, e2, e3], dtype=float)
                    if np.isnan(vals).any():
                        continue
                    if i == A:
                        d1, e1 = 0.0, 0.0
                    if A == A2:
                        d2, e2 = 0.0, 0.0
                    paths.append(d1 + d2 + d3)
                    perr.append(np.sqrt(e1**2 + e2**2 + e3**2))
            if not paths:
                continue
            p, e = np.array(paths), np.array(perr)
            w = 1.0 / np.maximum(e, 1e-9) ** 2
            rows.append({
                "Sensor": i,
                "R1_set": s,
                "R2_set": t,
                "N_paths": len(p),
                "C_K": float(np.sum(w * p) / np.sum(w)),
                "formal_err_K": float(1.0 / np.sqrt(np.sum(w))),
                "best_path_err_K": float(e.min()),
                "path_spread_K": float(p.max() - p.min()),
            })

    df = pd.DataFrame(rows)
    df = df[df.formal_err_K < 0.05].copy()
    df.to_csv(OUT_CSV, index=False)

    print(f"Recomputed constants for {len(df)} sensors in {df.R1_set.nunique()} Round 1 sets -> {OUT_CSV.name}")
    print(f"Unique sensor IDs in closed 3-round branch: {df.Sensor.nunique()}")
    ms = df[df.N_paths >= 2]
    print(f"Sensors with >=2 paths: {len(ms)}")
    print("Path spread (max-min) [mK]: median=%.2f  p90=%.2f  p95=%.2f  max=%.2f" % (
        1e3 * ms.path_spread_K.median(), 1e3 * ms.path_spread_K.quantile(.9),
        1e3 * ms.path_spread_K.quantile(.95), 1e3 * ms.path_spread_K.max()))
    print("Formal inverse-variance error [mK]: median=%.3f p95=%.3f max=%.3f" % (
        1e3 * df.formal_err_K.median(), 1e3 * df.formal_err_K.quantile(.95), 1e3 * df.formal_err_K.max()))
    print("Best single-path error [mK]:        median=%.3f p95=%.3f max=%.3f" % (
        1e3 * df.best_path_err_K.median(), 1e3 * df.best_path_err_K.quantile(.95), 1e3 * df.best_path_err_K.max()))
    print("Fraction of sensors with path spread < 5 mK: %.1f%%, < 10 mK: %.1f%%" % (
        100 * (ms.path_spread_K < 5e-3).mean(), 100 * (ms.path_spread_K < 10e-3).mean()))
    print("C_i range [mK]: min=%.1f max=%.1f std=%.1f (span=%.1f)" % (
        1e3 * df.C_K.min(), 1e3 * df.C_K.max(), 1e3 * df.C_K.std(),
        1e3 * (df.C_K.max() - df.C_K.min())))
    print("Per Round 1 set median spread [mK]:", (1e3 * ms.groupby("R1_set").path_spread_K.median()).round(1).to_dict())

    # Bridge pairs R1 -> R2 across all 7 measured Round 2 sets (Sets 49..55)
    print("\n=== ROUND 1 -> ROUND 2 BRIDGE PAIR REPRODUCIBILITY (Sets 49..55) ===")
    bp_rows = []
    for s1 in [s for s in avail if 3 <= s <= 48]:
        for s2 in [t for t in ALL_R2_SETS if t in avail]:
            common = [x for x in crown(s1) if x in crown(s2)]
            if len(common) == 2:
                a, b = common
                d1 = 1e3 * float(D[s1].loc[a, b])
                d2 = 1e3 * float(D[s2].loc[a, b])
                e1 = 1e3 * float(E[s1].loc[a, b])
                e2 = 1e3 * float(E[s2].loc[a, b])
                bp_rows.append({
                    "R1": s1, "R2": s2, "A": a, "B": b,
                    "d_R1_mK": d1, "d_R2_mK": d2, "diff_mK": d2 - d1,
                    "err_comb_mK": float(np.sqrt(e1**2 + e2**2)),
                })
    bdf = pd.DataFrame(bp_rows)
    print(bdf.round(2).to_string(index=False))
    print(f"\nAll {len(bdf)} R1->R2 bridge pairs: mean={bdf.diff_mK.mean():+.2f} mK, "
          f"median|d|={bdf.diff_mK.abs().median():.2f} mK, RMS={np.sqrt(np.mean(bdf.diff_mK**2)):.2f} mK")
    b_no10 = bdf[bdf.R1 != 10]
    print(f"Excluding Set 10 single 3-yr drift outlier ({len(b_no10)} pairs): "
          f"mean={b_no10.diff_mK.mean():+.2f} mK, RMS={np.sqrt(np.mean(b_no10.diff_mK**2)):.2f} mK, "
          f"max|d|={b_no10.diff_mK.abs().max():.2f} mK")

    if OLD_CSV.exists():
        old = pd.read_csv(OLD_CSV)
        old = old[(old.Status == "Calculado") & (old.Error_K < 1)][["Sensor", "Set", "Constante_Calibracion_K"]]
        old["Sensor"] = old["Sensor"].astype(str)
        m = df.merge(old, left_on=["Sensor", "R1_set"], right_on=["Sensor", "Set"])
        m["diff_mK"] = 1e3 * (m.C_K - m.Constante_Calibracion_K)
        print("\nComparison with old calibration_constants_tree.csv (same sensor & set), diff [mK]:")
        print(m.groupby("R1_set").diff_mK.agg(["count", "median", lambda x: x.abs().max()]).round(1).to_string())


if __name__ == "__main__":
    main()
