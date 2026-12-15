#!/usr/bin/env python3
"""
Generates the publication-ready noise floor benchmark figure:
Compares raw optical data (125 Hz), 1 s moving average (1 Hz), and reference RTD
during a plateau at ~83.5 K (PEEK-4 Run 1, Plateau P5_R1).
Shows the linear drift fit on the top panel and reports the exact RMS around the linear fit
for each channel, plus the point-by-point tracking residual RMS in the bottom panel.
"""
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
PAPER_DIR = "paper_figures"
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(PAPER_DIR, exist_ok=True)

with uproot.open("data_root/20260609.root") as f:
    peak_data = f["peak"].arrays(["t", "wav"], library="np")
    temp_data = f["temp"].arrays(["t", "temp"], library="np")

t_temp = np.asarray(temp_data["t"], dtype=float).reshape(-1)
t_peak = np.asarray(peak_data["t"][:, 0], dtype=float) + 7200.0
temp_ref = np.asarray(temp_data["temp"][:, 6], dtype=float)

wav_raw = (peak_data["wav"][:, 0, 0] * 1e9 + peak_data["wav"][:, 1, 0] * 1e9) / 2.0
good = (wav_raw > 1500) & np.isfinite(wav_raw)
t_peak_clean, wav_clean = t_peak[good], wav_raw[good]

sens = 17.765  # pm/K for Run 1
dt_fbg = np.median(np.diff(t_peak_clean))
n_win = max(1, int(round(1.0 / dt_fbg)))  # 1 s moving average

# Filter over whole run to match exact anselmo analysis
fbg_mK_all = (wav_clean - np.mean(wav_clean)) * 1000.0 / (sens / 1000.0)
fbg_smooth_all = pd.Series(fbg_mK_all).rolling(n_win, center=True, min_periods=1).mean().values

# P5_R1: 15:40 to 15:51 UTC
y, m, d = 2026, 6, 9
t0 = (datetime.datetime(y, m, d, 15, 40) - datetime.datetime(1970, 1, 1)).total_seconds()
tf = (datetime.datetime(y, m, d, 15, 51) - datetime.datetime(1970, 1, 1)).total_seconds()
t0_act = t0 + 120.0  # 120 s post-valve settling trim

mT = (t_temp >= t0_act) & (t_temp <= tf)
tT = t_temp[mT]
T_raw = temp_ref[mT]

t_min_T = (tT - t0_act) / 60.0
T_mean = float(np.mean(T_raw))
T_mK = (T_raw - T_mean) * 1000.0

TAU_LAG_S = 10.5

# Shift FBG time by TAU_LAG_S so top and bottom panels are aligned
t_peak_shifted = t_peak_clean - TAU_LAG_S
mW = (t_peak_shifted >= t0_act) & (t_peak_shifted <= tf)
tW = t_peak_shifted[mW]
t_min_W = (tW - t0_act) / 60.0

# Full window for interpolation
mW_wide = (t_peak_shifted >= t0 - 180.0) & (t_peak_shifted <= tf + 180.0)
tW_wide = t_peak_shifted[mW_wide]
fbg_sub = fbg_smooth_all[mW_wide]

fbg_at_rtd = np.interp(tT, tW_wide, fbg_sub)
fbg_mean_plateau = float(np.mean(fbg_at_rtd))
fbg_rel = fbg_at_rtd - fbg_mean_plateau

# High-rate traces in plateau centered on the same plateau mean
fbg_raw_plateau = fbg_mK_all[mW] - fbg_mean_plateau
fbg_filt_plateau = fbg_smooth_all[mW] - fbg_mean_plateau

diff_mK = fbg_rel - T_mK
rms_diff_full = float(np.sqrt(np.mean(diff_mK**2)))

# Zoom window: 2 to 7 minutes
zoom_mask_W = (t_min_W >= 2.0) & (t_min_W <= 7.0)
zoom_mask_T = (t_min_T >= 2.0) & (t_min_T <= 7.0)

tW_z = t_min_W[zoom_mask_W]
tT_z = t_min_T[zoom_mask_T]
raw_z = fbg_raw_plateau[zoom_mask_W]
filt_z = fbg_filt_plateau[zoom_mask_W]
rtd_z = T_mK[zoom_mask_T]
diff_z = diff_mK[zoom_mask_T]

# Linear fits in the displayed window to remove the slow bath warming trend
p_fbg = np.polyfit(tW_z, filt_z, 1)
trend_W = np.polyval(p_fbg, tW_z)

p_rtd = np.polyfit(tT_z, rtd_z, 1)
trend_T = np.polyval(p_rtd, tT_z)

sigma_raw = float(np.sqrt(np.mean((raw_z - trend_W)**2)))
sigma_filt = float(np.sqrt(np.mean((filt_z - trend_W)**2)))
sigma_rtd = float(np.sqrt(np.mean((rtd_z - trend_T)**2)))
rms_diff_zoom = float(np.sqrt(np.mean(diff_z**2)))

fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(7.5, 5.2), sharex=True,
    gridspec_kw={"height_ratios": [2.2, 1.05], "hspace": 0.13}, dpi=300
)
ax1.tick_params(axis="both", which="major", labelsize=10.8)
ax2.tick_params(axis="both", which="major", labelsize=10.8)

# Top panel: Temperature traces + linear fit
ax1.plot(tW_z, raw_z, color="#CBD5E0", lw=0.7, alpha=0.85,
         label=rf"Raw FBG (125 Hz, $\mathrm{{RMS}}_{{\mathrm{{fit}}}} = {sigma_raw:.1f}\ \mathrm{{mK}}$)")
ax1.plot(tW_z, filt_z, color="#C53030", lw=1.7,
         label=rf"Filtered FBG (1 s, $\mathrm{{RMS}}_{{\mathrm{{fit}}}} = {sigma_filt:.1f}\ \mathrm{{mK}}$)")
ax1.plot(tT_z, rtd_z, color="#1A365D", lw=1.7, ls="--",
         label=rf"Reference RTD ($\mathrm{{RMS}}_{{\mathrm{{fit}}}} = {sigma_rtd:.1f}\ \mathrm{{mK}}$)")
ax1.plot(tW_z, trend_W, color="#C53030", lw=1.1, ls=":", alpha=0.85)
ax1.plot(tT_z, trend_T, color="#2D3748", lw=1.2, ls=":",
         label="Linear drift fits")

ax1.set_ylabel(r"$T - \bar{T}$ (mK)", fontsize=12.0, fontweight="bold")
ax1.set_ylim(-58, 96)
ax1.set_title(r"PEEK-4 Sensor 1 at $T \approx 83.5$ K (Run 1, P5)",
              fontsize=11.0, fontweight="bold", pad=7)
ax1.grid(True, linestyle=":", alpha=0.5)
leg1 = ax1.legend(loc="upper left", ncol=1, frameon=True, framealpha=0.95, edgecolor="#CBD5E0",
                  fontsize=9.6, labelspacing=0.32, handletextpad=0.5, borderpad=0.42)

# Bottom panel: Residual
ax2.axhline(0, color="#718096", lw=1.0, ls=":")
ax2.axhspan(-rms_diff_full, rms_diff_full, color="#E2E8F0", alpha=0.6,
            label=rf"$\pm 1\,\mathrm{{RMS}}$ band ($\mathrm{{RMS}} = {rms_diff_full:.1f}\ \mathrm{{mK}}$)")
ax2.plot(tT_z, diff_z, color="#2B6CB0", lw=1.4, marker="o", markersize=3.8,
         label=r"$T_{\mathrm{FBG}} - T_{\mathrm{RTD}}$")

ax2.set_xlabel("Time in plateau (min)", fontsize=12.0, fontweight="bold")
ax2.set_ylabel(r"$\Delta T$ (mK)", fontsize=12.0, fontweight="bold")
ax2.set_ylim(-6.8, 10.5)
ax2.grid(True, linestyle=":", alpha=0.5)
leg2 = ax2.legend(loc="upper left", ncol=2, frameon=True, framealpha=0.95, edgecolor="#CBD5E0",
                  fontsize=9.6, columnspacing=1.0, handletextpad=0.45, borderpad=0.4)

out_png = os.path.join(OUTPUT_DIR, "fig_noise_reduction_benchmark.png")
out_pdf = os.path.join(OUTPUT_DIR, "fig_noise_reduction_benchmark.pdf")
fig.savefig(out_png, bbox_inches="tight")
fig.savefig(out_pdf, bbox_inches="tight")
fig.savefig(os.path.join(PAPER_DIR, "fig_noise_reduction_benchmark.png"), bbox_inches="tight")
fig.savefig(os.path.join(PAPER_DIR, "fig_noise_reduction_benchmark.pdf"), bbox_inches="tight")
plt.close(fig)

print(f"Generated {out_pdf} successfully!")
print(f"  sigma_raw (around linear fit)  = {sigma_raw:.2f} mK")
print(f"  sigma_filt (around linear fit) = {sigma_filt:.2f} mK")
print(f"  sigma_rtd (around linear fit)  = {sigma_rtd:.2f} mK")
print(f"  tracking RMS (FBG - RTD)       = {rms_diff_full:.2f} mK (zoom: {rms_diff_zoom:.2f} mK)")
