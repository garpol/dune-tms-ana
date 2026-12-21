#!/usr/bin/env python3
import os
os.environ.setdefault("MPLCONFIGDIR", "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559/scratch")
import datetime
import numpy as np
import pandas as pd
import uproot
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUTPUT_DIR = "figures"
BRAIN_DIR = "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 1. PEEK-4 Sensor 1 (20 plateaus, RTD-7, tau_lag = 10.5 s)
PEEK4_RUNS = [
    {
        "file": "data_root/20260609.root", "date": (2026, 6, 9), "is_utc": True, "shift": 7200.0, "sens": 17.765, "trim": 120.0,
        "plateaus": [
            ("P1_R1", "14:00", "14:11"), ("P2_R1", "14:22", "14:33"), ("P3_R1", "14:50", "15:01"),
            ("P4_R1", "15:12", "15:23"), ("P5_R1", "15:40", "15:51"), ("P6_R1", "16:08", "16:19"),
            ("P7_R1", "16:24", "16:35")
        ]
    },
    {
        "file": "data_root/20260610.root", "date": (2026, 6, 10), "is_utc": True, "shift": 7200.0, "sens": 18.260, "trim": 120.0,
        "plateaus": [
            ("P1_R2", "14:03", "14:13"), ("P2_R2", "14:20", "14:30"), ("P3_R2", "14:45", "14:55"),
            ("P4_R2", "15:12", "15:23"), ("P5_R2", "15:38", "15:48")
        ]
    },
    {
        "file": "data_root/20260611.root", "date": (2026, 6, 11), "is_utc": False, "shift": 0.0, "sens": 18.669, "trim": 120.0,
        "plateaus": [
            ("P1_R3", "13:49", "13:59"), ("P2_R3", "14:12", "14:22"), ("P3_R3", "14:40", "14:50"),
            ("P4_R3", "15:10", "15:20"), ("P5_R3", "15:40", "15:50"), ("P6_R3", "16:09", "16:19"),
            ("P7_R3", "16:52", "17:02"), ("P8_R3", "17:10", "17:20")
        ]
    }
]

# 2. PEEK-3 Sensor 1 (18 plateaus, RTD-8, tau_lag = 11.0 s)
PEEK3_RUNS = [
    {
        "file": "data_root/20260326.root", "date": (2026, 3, 26), "is_utc": True, "shift": 7100.0, "sens": 3.0802, "trim": 120.0,
        "plateaus": [
            ("P1_R1", "13:40", "13:49"), ("P2_R1", "14:02", "14:11"), ("P3_R1", "14:23", "14:32"),
            ("P4_R1", "14:41", "14:50"), ("P5_R1", "14:57", "15:06"), ("P6_R1", "15:15", "15:24"),
            ("P7_R1", "15:33", "15:42")
        ]
    },
    {
        "file": "data_root/20260327.root", "date": (2026, 3, 27), "is_utc": True, "shift": 7100.0, "sens": 3.0623, "trim": 120.0,
        "plateaus": [
            ("P1_R2", "13:47", "13:55"), ("P2_R2", "14:10", "14:18"), ("P3_R2", "14:25", "14:33"),
            ("P4_R2", "14:41", "14:49"), ("P5_R2", "14:58", "15:06"), ("P6_R2", "15:15", "15:23"),
            ("P7_R2", "15:31", "15:39")
        ]
    },
    {
        "file": "data_root/20260420.root", "date": (2026, 4, 20), "is_utc": True, "shift": 14260.0, "sens": 3.1141, "trim": 30.0,
        "plateaus": [
            ("P1_R3", "17:13", "17:15"), ("P2_R3", "17:19", "17:21"), ("P3_R3", "17:26", "17:28"),
            ("P4_R3", "17:57", "17:59")
        ]
    }
]

def compute_rms_list(runs_cfg, rtd_idx, lag_s):
    rms_list = []
    for run in runs_cfg:
        with uproot.open(run["file"]) as f:
            peak = f["peak"].arrays(["t", "wav"], library="np")
            temp = f["temp"].arrays(["t", "temp"], library="np")
        t_temp = np.asarray(temp["t"], dtype=float).reshape(-1)
        temp_ref = np.asarray(temp["temp"][:, rtd_idx], dtype=float)
        t_peak = np.asarray(peak["t"][:, 0], dtype=float) + run["shift"]
        wav_raw = (peak["wav"][:, 0, 0] * 1e9 + peak["wav"][:, 1, 0] * 1e9) / 2.0
        good = (wav_raw > 1500) & np.isfinite(wav_raw)
        t_clean, w_clean = t_peak[good], wav_raw[good]
        dt = np.median(np.diff(t_clean))
        n_win = max(1, int(round(1.0 / dt)))

        y, m, d = run["date"]
        for name, t0_s, tf_s in run["plateaus"]:
            h0, m0 = map(int, t0_s.split(":"))
            hf, mf = map(int, tf_s.split(":"))
            if not run["is_utc"]:
                h0 -= 2
                hf -= 2
            t0 = (datetime.datetime(y, m, d, h0, m0) - datetime.datetime(1970, 1, 1)).total_seconds()
            tf = (datetime.datetime(y, m, d, hf, mf) - datetime.datetime(1970, 1, 1)).total_seconds()
            t0_act = t0 + run["trim"]

            mT = (t_temp >= t0_act) & (t_temp <= tf)
            tT, TT = t_temp[mT], temp_ref[mT]
            T_mK = (TT - np.mean(TT)) * 1000.0

            mW = (t_clean >= t0 - 180.0) & (t_clean <= tf + 180.0)
            tW, wW = t_clean[mW], w_clean[mW]
            fbg_mK = (wW - np.mean(wW)) * 1000.0 / (run["sens"] / 1000.0)
            fbg_sub = pd.Series(fbg_mK).rolling(n_win, center=True, min_periods=1).mean().values
            fbg_at_rtd = np.interp(tT, tW - lag_s, fbg_sub)
            fbg_rel = fbg_at_rtd - np.mean(fbg_at_rtd)
            rms_list.append(float(np.sqrt(np.mean((fbg_rel - T_mK) ** 2))))
    return np.array(rms_list)

rms_peek4 = compute_rms_list(PEEK4_RUNS, rtd_idx=6, lag_s=10.5)
rms_peek3 = compute_rms_list(PEEK3_RUNS, rtd_idx=7, lag_s=11.0)

mean_p4 = float(np.mean(rms_peek4))
mean_p4_no_outliers = float(np.mean(rms_peek4[rms_peek4 < 10.0]))  # 17 plateaus, excluding 3 outliers
mean_p3 = float(np.mean(rms_peek3))

print(f"PEEK-4: Mean = {mean_p4:.2f} mK, Mean (exc. outliers) = {mean_p4_no_outliers:.2f} mK")
print(f"PEEK-3: Mean = {mean_p3:.2f} mK")

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10.5,
    "axes.labelsize": 11,
    "axes.titlesize": 11,
    "legend.fontsize": 9.5,
})

# =========================================================================
# OVERLAID SINGLE-PANEL HISTOGRAM (Anselmo's request: Option 2)
# =========================================================================
bins = np.linspace(0, 20, 21)
fig, ax = plt.subplots(figsize=(7.2, 4.5), dpi=300)

p4_label = (
    r"$\mathbf{PEEK}$-$\mathbf{4}$ ($390\,\mu\mathrm{m}$)" + "\n"
    f"Mean = {mean_p4:.1f} mK ({mean_p4_no_outliers:.1f} mK exc. outliers)"
)
p3_label = (
    r"$\mathbf{PEEK}$-$\mathbf{3}$ ($155\,\mu\mathrm{m}$)" + "\n"
    f"Mean = {mean_p3:.1f} mK"
)

ax.hist(rms_peek4, bins=bins, color="#2b5c8f", alpha=0.78, edgecolor="white", linewidth=1.0, rwidth=0.88,
        label=p4_label)
ax.hist(rms_peek3, bins=bins, color="#e07a5f", alpha=0.78, edgecolor="white", linewidth=1.0, rwidth=0.88,
        label=p3_label)

ax.set_xlabel(r"$\mathrm{RMS}(T_{\mathrm{FBG}} - T_{\mathrm{RTD}})$ (mK)")
ax.set_ylabel("Number of plateaus")
ax.set_title("Tracking Residual Distribution: PEEK-4 vs PEEK-3", fontweight="bold", pad=8)
ax.set_xlim(0, 20)
ax.set_ylim(0, 8.5)
ax.grid(True, linestyle=":", alpha=0.55)
ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#cccccc", labelspacing=0.75)

fig.tight_layout()
PAPER_DIR = "paper_figures"
os.makedirs(PAPER_DIR, exist_ok=True)
for d in (OUTPUT_DIR, PAPER_DIR):
    fig.savefig(os.path.join(d, "peek4_vs_peek3_rms_histogram_overlaid.pdf"), dpi=300)
    fig.savefig(os.path.join(d, "peek4_vs_peek3_rms_histogram_overlaid.png"), dpi=300)
fig.savefig("/afs/cern.ch/work/v/vgarciap/Draft-paper-fibras-rep.-2026/figures/peek4_vs_peek3_rms_histogram_overlaid.pdf", dpi=300)
plt.close(fig)

print("Generated updated overlaid histogram matching Anselmo's request.")
