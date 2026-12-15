import os
import json
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

PATM_PATERNA_BAR = 1.006
A_NIST, B_NIST, C_NIST = 3.7362, 264.651, -6.788

def nist_antoine_T(p_abs):
    return B_NIST / (A_NIST - np.log10(p_abs)) - C_NIST

def nist_antoine_P(T_k):
    return 10.0 ** (A_NIST - B_NIST / (T_k + C_NIST))

# Cargar los 124 plateaus ya extraídos
with open('figures/n2_saturation_plateaus_all_fibers.json', 'r') as f:
    pts = json.load(f)

print(f"Total plateaus cargados: {len(pts)}")

P_data = np.array([p['P_abs'] for p in pts])
T_data = np.array([p['T_rtd'] for p in pts])
T_err = np.array([p['T_std'] for p in pts])
P_err = np.array([p['P_std'] for p in pts])
res_nist = np.array([p['res_nist'] for p in pts])

def antoine_fit_func(T, A, B, C):
    return A - B / (T + C)

popt, pcov = curve_fit(antoine_fit_func, T_data, np.log10(P_data), p0=[3.7, 260.0, -7.0], maxfev=10000)
perr = np.sqrt(np.diag(pcov))
A_fit, B_fit, C_fit = popt

def fit_antoine_P(T_k):
    return 10.0 ** (A_fit - B_fit / (T_k + C_fit))

res_fit = T_data - (B_fit / (A_fit - np.log10(P_data)) - C_fit)
rmse_fit = float(np.sqrt(np.mean(res_fit**2)))
rmse_nist = float(np.sqrt(np.mean(res_nist**2)))
mean_res_nist = float(np.mean(res_nist))

fig, ax_main = plt.subplots(1, 1, figsize=(7.6, 5.2), dpi=300)
ax_main.tick_params(axis='both', which='major', labelsize=11.5)

T_dense = np.linspace(74.0, 95.0, 500)

# Curvas teóricas y fits
ax_main.plot(T_dense, nist_antoine_P(T_dense), 'k--', lw=2.2, alpha=0.85,
             label=r'NIST $\mathrm{N}_2$ saturation (Edejer & Thodos, 1967)', zorder=4)
ax_main.plot(T_dense, fit_antoine_P(T_dense), color='#D90429', lw=2.4,
             label=r'Experimental Antoine fit (RTD 7, all runs)', zorder=5)

# Línea atmosférica
ax_main.axhline(PATM_PATERNA_BAR, color='#6C757D', ls=':', lw=1.8, zorder=3,
                label=r'Atmospheric pressure $P_{\mathrm{atm}} = 1.006\ \mathrm{bar}$')

# PUNTOS EXPERIMENTALES UNIFICADOS
ax_main.errorbar(T_data, P_data, xerr=T_err, yerr=P_err,
                 fmt='o', color='#1D3557', markersize=6.2,
                 mec='black', mew=0.5, ecolor='#457B9D', elinewidth=0.9, capsize=2,
                 label=r'Experimental plateaus ($N = 124$, all runs)', zorder=10)

ax_main.set_xlabel(r'Temperature $T_{\mathrm{RTD}}$ (K)', fontsize=12.8, fontweight='bold')
ax_main.set_ylabel(r'Absolute Pressure $P_{\mathrm{abs}}$ (bar)', fontsize=12.8, fontweight='bold')
ax_main.set_xlim(75.0, 94.0)
ax_main.set_ylim(0.6, 5.0)
ax_main.set_title(r'Cryostat Thermodynamic Equilibrium: $\mathrm{N}_2$ Saturation Curve', fontsize=12.8, fontweight='bold', pad=10)

# Leyenda limpia de 4 entradas arriba a la izquierda
leg = ax_main.legend(loc='upper left', ncol=1, fontsize=10.8, framealpha=0.96, edgecolor='#ADB5BD',
                     borderpad=0.5, labelspacing=0.42, handletextpad=0.5, handlelength=2.0)

# Caja con parametros del fit y chi^2/ndf en la esquina inferior derecha
# chi2/ndf con errores combinados: T_std (+) propagacion de P_std a temperatura
dTdP_fit = B_fit / (A_fit - np.log10(P_data))**2 / (P_data * np.log(10))
sig_fit = np.sqrt(T_err**2 + (dTdP_fit * P_err)**2)
chi2ndf_fit = float(np.sum((res_fit / sig_fit)**2) / (len(T_data) - 3))
dTdP_nist = B_NIST / (A_NIST - np.log10(P_data))**2 / (P_data * np.log(10))
sig_nist = np.sqrt(T_err**2 + (dTdP_nist * P_err)**2)
chi2ndf_nist = float(np.sum((res_nist / sig_nist)**2) / len(T_data))
print(f"Antoine fit: chi2/ndf={chi2ndf_fit:.2f}, RMS={rmse_fit:.3f} K | NIST: mean={mean_res_nist:.3f} K, RMS={rmse_nist:.3f} K, chi2/ndf={chi2ndf_nist:.2f}")

fit_info_text = (
    r"$\mathbf{Antoine\ fit:}$ $\log_{10}(P_{\mathrm{abs}}/\mathrm{bar}) = A - \frac{B}{T + C}$" "\n"
    rf"$A = {A_fit:.3f} \pm {perr[0]:.3f}$,  $B = {B_fit:.1f} \pm {perr[1]:.1f}$,  $C = {C_fit:.1f} \pm {perr[2]:.1f}\ \mathrm{{K}}$" "\n"
    rf"$\mathrm{{RMS}} = {rmse_fit:.2f}\ \mathrm{{K}}$,  $\chi^2/\mathrm{{ndf}} = {chi2ndf_fit:.2f}$" "\n"
    r"$\mathbf{NIST\ residuals:}$" "\n"
    rf"$\langle \Delta T \rangle = {mean_res_nist:.2f}\ \mathrm{{K}}$,  $\mathrm{{RMS}} = {rmse_nist:.2f}\ \mathrm{{K}}$,  $\chi^2/\mathrm{{ndf}} = {chi2ndf_nist:.2f}$"
)

ax_main.text(0.96, 0.05, fit_info_text, transform=ax_main.transAxes,
             fontsize=9.6, va='bottom', ha='right',
             bbox=dict(boxstyle='round,pad=0.45', facecolor='#F8F9FA', edgecolor='#ADB5BD', lw=1.0, alpha=0.96))
ax_main.grid(True, which='major', linestyle='--', alpha=0.35)
ax_main.minorticks_on()
ax_main.grid(True, which='minor', linestyle=':', alpha=0.15)

os.makedirs('figures', exist_ok=True)
os.makedirs('paper_figures', exist_ok=True)
for out_p in [
    'figures/n2_saturation_all_fibers2.png',
    'paper_figures/n2_saturation_all_fibers2.png',
    'figures/n2_saturation_all_fibers.png',
    'figures/n2_saturation_all_fibers.pdf',
    'figures/n2_saturation_with_data.png',
    'figures/n2_saturation_with_data.pdf',
]:
    fig.savefig(out_p, dpi=300, bbox_inches='tight')
plt.close(fig)

print("¡Gráfico unificado (1 solo panel) generado con éxito!")
