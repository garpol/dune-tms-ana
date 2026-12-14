#!/usr/bin/env python3
"""
Independent recomputation of the multi-round calibration constants C_i = T_i - T_ABS
from the set-level offset matrices stored in notebooks/calibration_constants_and_errors.xlsx.

Convention: matrix[a, b] = <T_a - T_b> in K (set-level weighted mean over the valid runs),
and Errors_CalibSet_N[a, b] = run-to-run repeatability E_ab in K.

Chain for a Round 1 sensor i in set s:
    i -> A   (A = one of the two bridge sensors of set s, measured in set s)
    A -> A'  (A' = bridge sensor of the Round 2 set t that also contains A, measured in set t)
    A' -> ABS (ABS = absolute reference, measured in the Round 3 set)
C_i = d(i,A) + d(A,A') + d(A',ABS)

The script also reports the closure of the paths (max - min across the paths of each sensor),
which is the actual test of the method (all paths must give the same T_i - T_ABS).

Usage: python3 RTD_Calibration_VGP/scripts/recompute_tree_constants.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import openpyxl
import yaml

PKG = Path(__file__).resolve().parents[1]
XLSX = PKG / "notebooks" / "calibration_constants_and_errors.xlsx"
OLD_CSV = PKG / "data" / "results" / "calibration_constants_tree.csv"
OUT_CSV = PKG / "data" / "results" / "calibration_constants_recomputed.csv"
SENSORS_YAML = PKG / "config" / "sensors.yaml"

ABS_SENSOR = "48484"
R3_SET = 57
R2_SETS = [49, 51, 52, 53, 54]          # Round 2 sets connected to the R3 set
# Round 1 sets feeding each Round 2 set (found from the common bridge sensors, see main())
# Set 50 is not used: its bridge pair is inconsistent with the Round 1 sets feeding it.


def load_sheet(wb, name):
    ws = wb[name]
    rows = list(ws.iter_rows(values_only=True))
    cols = [str(x).replace(".0", "") for x in rows[0][1:]]
    idx = [str(r[0]).replace(".0", "") for r in rows[1:]]
    vals = [[np.nan if v is None else float(v) for v in r[1:]] for r in rows[1:]]
    return pd.DataFrame(vals, index=idx, columns=cols)


def main():
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    avail = sorted(int(s.split("_")[1]) for s in wb.sheetnames if s.startswith("CalibSet_"))
    D = {s: load_sheet(wb, f"CalibSet_{s}") for s in avail}
    E = {s: load_sheet(wb, f"Errors_CalibSet_{s}") for s in avail}

    with open(SENSORS_YAML, "r", encoding="utf-8") as f:
        cfg = {int(float(k)): v for k, v in yaml.safe_load(f)["sensors"]["sets"].items()}
    discarded = {s: {str(x) for x in (cfg.get(s, {}).get("discarded") or [])} for s in avail}

    def crown(s):  # drop the two central references (last two columns)
        return list(D[s].index[:-2])

    r3_crown = crown(R3_SET)
    r2_bridge = {t: [x for x in crown(t) if x in r3_crown] for t in R2_SETS}
    r1_sets = [s for s in avail if s not in R2_SETS + [R3_SET, 50, 55, 58] and 3 <= s <= 39]

    rows = []
    for s in r1_sets:
        sens = crown(s)
        # Round 2 set connected to this Round 1 set through two common crown bridge sensors
        link = None
        for t in R2_SETS:
            common = [x for x in sens if x in crown(t)]
            if len(common) == 2:
                link = (t, common)
        if link is None:
            continue
        t, bridges = link
        a2 = [x for x in r2_bridge[t] if x not in discarded.get(t, set())]
        bridges = [b for b in bridges if b not in discarded.get(s, set())]
        for i in sens:
            if i in discarded.get(s, set()):
                continue
            paths, perr = [], []
            for A in bridges:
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
                "Sensor": i, "R1_set": s, "R2_set": t, "N_paths": len(p),
                "C_K": float(np.sum(w * p) / np.sum(w)),
                "formal_err_K": float(1.0 / np.sqrt(np.sum(w))),
                "best_path_err_K": float(e.min()),
                "path_spread_K": float(p.max() - p.min()),
            })
    df = pd.DataFrame(rows)
    df = df[df.formal_err_K < 0.05].copy()   # drop entries built on a faulty channel (errors of K)
    df.to_csv(OUT_CSV, index=False)
    print(f"Recomputed constants for {len(df)} sensors in {df.R1_set.nunique()} Round 1 sets -> {OUT_CSV.name}")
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
    print("C_i range [mK]: min=%.1f max=%.1f std=%.1f" % (1e3 * df.C_K.min(), 1e3 * df.C_K.max(), 1e3 * df.C_K.std()))
    print("Per Round 1 set median spread [mK]:", (1e3 * ms.groupby("R1_set").path_spread_K.median()).round(1).to_dict())

    old = pd.read_csv(OLD_CSV)
    old = old[(old.Status == "Calculado") & (old.Error_K < 1)][["Sensor", "Set", "Constante_Calibracion_K"]]
    old["Sensor"] = old["Sensor"].astype(str)
    m = df.merge(old, left_on=["Sensor", "R1_set"], right_on=["Sensor", "Set"])
    m["diff_mK"] = 1e3 * (m.C_K - m.Constante_Calibracion_K)
    print("\nComparison with the old CSV (same sensor and set), difference [mK]:")
    print(m.groupby("R1_set").diff_mK.agg(["count", "median", lambda x: x.abs().max()]).round(1).to_string())


if __name__ == "__main__":
    main()
