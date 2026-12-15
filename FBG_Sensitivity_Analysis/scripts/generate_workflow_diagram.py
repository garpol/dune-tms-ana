import os
os.environ.setdefault("MPLCONFIGDIR", "/afs/cern.ch/user/v/vgarciap/.gemini/antigravity/brain/f85b2b4b-1be3-401e-adc0-1a829bfbf559/scratch")
import uproot
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker
import datetime
from scipy.stats import linregress
import os
import base64
import json

print("="*70)
print("Generating publication-ready Workflow Diagram (PEEK-4 Run 1, Single Unified Box)...")
print("="*70)

INPUT_FILENAME = "data_root/20260609.root" if os.path.exists("data_root/20260609.root") else "/eos/user/j/jcapotor/FBGdata/ROOTFiles/pressure_setup/20260609.root"
TIME_SHIFT = datetime.timedelta(hours=2)

with uproot.open(INPUT_FILENAME) as f:
    peak_data = f["peak"].arrays(["t", "wav"], library="np")
    temp_data = f["temp"].arrays(["t", "temp"], library="np")

t_temp_raw = temp_data["t"].reshape(-1)
t_peak_raw = peak_data["t"][:, 0]

t_temp_dt = np.array([datetime.datetime.utcfromtimestamp(t) for t in t_temp_raw])
t_peak_dt = np.array([datetime.datetime.utcfromtimestamp(t) + TIME_SHIFT for t in t_peak_raw])

# RTD 7 inside capsule (index 6)
temp_vals = temp_data["temp"][:, 6]

# PEEK-4 Sensor 1: Mean of P (pol 0) and S (pol 1), sensor 0
wav_pol_p = peak_data["wav"][:, 0, 0] * 1e9  # nm
wav_pol_s = peak_data["wav"][:, 1, 0] * 1e9  # nm
wav_vals = (wav_pol_p + wav_pol_s) / 2.0

# Tuned settled plateau windows (pure steady-state after valve adjustments)
manual_plateaus = [
    ("P1", "14:01", "14:11"),
    ("P2", "14:24", "14:33"),
    ("P3", "14:51", "15:00"),
    ("P4", "15:13", "15:22"),
    ("P5", "15:41", "15:50"),
    ("P6", "16:09", "16:18"),
    ("P7", "16:25", "16:34"),
]

date_str = "2026-06-09"
plateau_stats = []

for idx, (p_name, t0_s, tfin_s) in enumerate(manual_plateaus, 1):
    t0_dt = datetime.datetime.strptime(f"{date_str} {t0_s}:00", "%Y-%m-%d %H:%M:%S")
    tfin_dt = datetime.datetime.strptime(f"{date_str} {tfin_s}:00", "%Y-%m-%d %H:%M:%S")
    
    m_temp = (t_temp_dt >= t0_dt) & (t_temp_dt <= tfin_dt)
    m_wav = (t_peak_dt >= t0_dt) & (t_peak_dt <= tfin_dt) & (wav_vals > 1500)
    
    T_seg = temp_vals[m_temp]
    W_seg = wav_vals[m_wav]
    
    T_mean = float(np.nanmean(T_seg))
    T_std = float(np.nanstd(T_seg))
    T_sem = float(T_std / np.sqrt(len(T_seg)))
    
    W_mean = float(np.nanmean(W_seg))
    W_std = float(np.nanstd(W_seg))
    W_sem = float(W_std / np.sqrt(len(W_seg)))
    
    plateau_stats.append({
        'id': idx,
        'label': p_name,
        't0_dt': t0_dt,
        'tfin_dt': tfin_dt,
        'T_mean': T_mean,
        'T_std': T_std,
        'T_sem': T_sem,
        'W_mean': W_mean,
        'W_std': W_std,
        'W_sem': W_sem,
        'N_wav': int(len(W_seg)),
        'N_temp': int(len(T_seg))
    })

# Linear fit
T_arr = np.array([p['T_mean'] for p in plateau_stats])
W_arr = np.array([p['W_mean'] for p in plateau_stats])
T_sem_arr = np.array([p['T_sem'] for p in plateau_stats]) * 1000  # mK
W_sem_arr = np.array([p['W_sem'] for p in plateau_stats]) * 1000  # pm

slope, intercept, r_val, p_val, std_err = linregress(T_arr, W_arr)
slope_pmK = slope * 1000  # pm/K
std_err_pmK = std_err * 1000  # pm/K

# Time series bounds for panel (a)
t_start_global = datetime.datetime.strptime(f"{date_str} 13:40:00", "%Y-%m-%d %H:%M:%S")
t_end_global = datetime.datetime.strptime(f"{date_str} 16:45:00", "%Y-%m-%d %H:%M:%S")

m_t_all = (t_temp_dt >= t_start_global) & (t_temp_dt <= t_end_global)
m_w_all = (t_peak_dt >= t_start_global) & (t_peak_dt <= t_end_global) & (~np.isnan(wav_vals)) & (wav_vals > 1500)

dt_t_plot = t_temp_dt[m_t_all]
val_t_plot = temp_vals[m_t_all]

dt_w_plot = t_peak_dt[m_w_all]
val_w_plot = wav_vals[m_w_all]

# ============================================================================
# MATPLOTLIB STYLING (MATCHING FIGS 2, 3, 4)
# ============================================================================
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11.5,
    "axes.labelsize": 12.0,
    "xtick.labelsize": 11.0,
    "ytick.labelsize": 11.0,
    "legend.fontsize": 10.8,
    "figure.titlesize": 13.0
})

fig, (ax_a, ax_c) = plt.subplots(
    2, 1, figsize=(8.8, 7.4), dpi=300,
    gridspec_kw={"height_ratios": [1.1, 1.0], "hspace": 0.34}
)

# ----------------------------------------------------------------------------
# PANEL (a): TIME-SERIES AND PLATEAUS
# ----------------------------------------------------------------------------
ax_a_twin = ax_a.twinx()

color_T = '#1A365D'  # Dark Navy
color_W = '#C53030'  # Crimson Red

line_T = ax_a.plot(dt_t_plot, val_t_plot, color=color_T, lw=1.8, label=r'Reference RTD 7 ($T_{\mathrm{RTD}}$)')
line_W = ax_a_twin.plot(dt_w_plot[::10], val_w_plot[::10], color=color_W, lw=1.6, alpha=0.92,
                        label=r'PEEK-4 Sensor 1 ($\lambda_B$)')

# Shaded plateaus
for p in plateau_stats:
    ax_a.axvspan(p['t0_dt'], p['tfin_dt'], color='#2A9D8F', alpha=0.20, zorder=1)
    mid_t = p['t0_dt'] + (p['tfin_dt'] - p['t0_dt']) / 2
    ax_a.text(mid_t, 95.0, p['label'], ha='center', va='center', fontsize=10.0, fontweight='bold',
              color='#1B4332', bbox=dict(boxstyle='round,pad=0.22', facecolor='#E8F5E9', edgecolor='#A5D6A7', lw=0.9, alpha=0.95))

ax_a.set_ylabel(r'Temperature $T_{\mathrm{RTD}}$ (K)', fontsize=12.0, fontweight='bold', color=color_T)
ax_a_twin.set_ylabel(r'Bragg Wavelength $\lambda_B$ (nm)', fontsize=12.0, fontweight='bold', color=color_W)
ax_a.tick_params(axis='y', labelcolor=color_T)
ax_a_twin.tick_params(axis='y', labelcolor=color_W)

ax_a_twin.ticklabel_format(useOffset=False, style='plain', axis='y')
ax_a_twin.yaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f'))
ax_a_twin.set_ylim(1532.05, 1532.42)

ax_a.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
ax_a.set_xlabel('Time (UTC, HH:MM)', fontsize=12.0, fontweight='bold')
# ax_a.text(-0.10, 1.05, '(a)', transform=ax_a.transAxes, fontsize=14.0, fontweight='bold', va='bottom', ha='left')
ax_a.grid(True, ls=':', alpha=0.4)
ax_a.set_ylim(75.5, 96.8)
ax_a.set_xlim(t_start_global, t_end_global)

legend_lines_a = [
    plt.Line2D([0], [0], color=color_T, lw=2.0, label=r'Reference RTD 7 ($T_{\mathrm{RTD}}$)'),
    plt.Line2D([0], [0], color=color_W, lw=2.0, label=r'PEEK-4 Sensor 1 ($\lambda_B$)'),
    plt.Rectangle((0, 0), 1, 1, facecolor='#2A9D8F', alpha=0.25, label='Plateaus (P1–P7)')
]
ax_a.legend(handles=legend_lines_a, loc='lower left', fontsize=10.8, framealpha=0.95, frameon=True, edgecolor='#CBD5E0')

# ----------------------------------------------------------------------------
# PANEL (b): LINEAR REGRESSION FIT
# ----------------------------------------------------------------------------
T_dense = np.linspace(76.5, 93.5, 200)
W_dense = slope * T_dense + intercept

# Plot centroids
pt_line, = ax_c.plot(T_arr, W_arr, 'o', color='#1A365D', markersize=7.0,
                     label=r'Plateau averages ($\bar{T}, \bar{\lambda}_B$)', zorder=5)

# Plot linear fit line
fit_line, = ax_c.plot(T_dense, W_dense, color='#C53030', ls='--', lw=2.2,
                      label=rf'Linear fit ($R^2 = {r_val**2:.5f}$)', zorder=4)

ax_c.set_xlabel(r'Reference Temperature $\bar{T}_{\mathrm{RTD}}$ (K)', fontsize=12.0, fontweight='bold')
ax_c.set_ylabel(r'Bragg Wavelength $\bar{\lambda}_B$ (nm)', fontsize=12.0, fontweight='bold')
# ax_c.text(-0.10, 1.05, '(b)', transform=ax_c.transAxes, fontsize=14.0, fontweight='bold', va='bottom', ha='left')
ax_c.grid(True, ls=':', alpha=0.4)

ax_c.ticklabel_format(useOffset=False, style='plain', axis='y')
ax_c.yaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f'))
ax_c.set_ylim(1532.05, 1532.50)

# Clean single legend elevated well above the highest data points
ax_c.legend(handles=[pt_line, fit_line],
            labels=[
                r'Plateau averages ($\bar{T}, \bar{\lambda}_B$)',
                rf'Linear fit ($S = {slope_pmK:.2f} \pm {std_err_pmK:.2f}\ \mathrm{{pm/K}}$)'
            ],
            loc='upper left', bbox_to_anchor=(0.02, 0.97),
            fontsize=10.8, framealpha=0.96, frameon=True, edgecolor='#CBD5E0')

# ----------------------------------------------------------------------------
# EXPORT FIGURES
# ----------------------------------------------------------------------------
os.makedirs('paper_figures', exist_ok=True)
os.makedirs('figures', exist_ok=True)

out_png = 'paper_figures/fig0_calibration_workflow.png'
out_pdf = 'paper_figures/fig0_calibration_workflow.pdf'

fig.savefig(out_png, dpi=300, bbox_inches='tight')
fig.savefig(out_pdf, bbox_inches='tight')

# Also save to figures/workflow_diagram.pdf and .png for Overleaf compatibility
fig.savefig('figures/workflow_diagram.png', dpi=300, bbox_inches='tight')
fig.savefig('figures/workflow_diagram.pdf', bbox_inches='tight')

print(f"✓ Saved {out_png} and {out_pdf} and figures/workflow_diagram.pdf")
print("="*70)
