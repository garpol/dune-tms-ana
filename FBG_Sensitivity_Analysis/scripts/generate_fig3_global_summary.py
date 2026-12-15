import os
import matplotlib.pyplot as plt
import numpy as np

# Estilo unificado para paper
plt.rcParams.update({
    "font.size": 11,
    "font.family": "sans-serif",
    "axes.labelsize": 11,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 10,
    "legend.fontsize": 9.5,
})

fibers = [
    'PEEK-1\n(440–450 µm)', 
    'PEEK-7\n(410–420 µm)', 
    'PEEK-4\n(440–450 µm)', 
    'PEEK-3\n(200 µm)', 
    'FBGS-2\n(200 µm)', 
    'DW-3\n(200 µm)', 
    'POLY-2\n(200 µm)'
]

categories = [
    'PEEK Thick (410–450 µm)',
    'PEEK Thick (410–450 µm)',
    'PEEK Thick (410–450 µm)',
    'PEEK Thin (200 µm)',
    'Ormocer (200 µm)',
    'Ormocer-T (200 µm)',
    'Polyimide (200 µm)'
]

style_map = {
    'PEEK Thick (410–450 µm)': {'color': '#1A365D', 'marker': 'o'},  # Azul marino
    'PEEK Thin (200 µm)':       {'color': '#00B4D8', 'marker': 's'},  # Turquesa
    'Ormocer (200 µm)':         {'color': '#1B4332', 'marker': 'D'},  # Verde bosque
    'Ormocer-T (200 µm)':       {'color': '#38A169', 'marker': '^'},  # Verde lima
    'Polyimide (200 µm)':       {'color': '#E85D04', 'marker': 'p'}   # Naranja
}

runs_data = [
    [20.45, 20.73, 20.60],       # PEEK-1
    [18.93, 19.68, 20.26],       # PEEK-7
    [18.65, 18.85, 19.21],       # PEEK-4
    [3.06, 3.09, 3.11],          # PEEK-3
    [7.12, 7.15, 7.28],          # FBGS-2
    [4.68, 4.67, 4.78],          # DW-3
    [3.62, 3.61, 3.70]           # POLY-2
]

means = [20.59, 19.62, 18.90, 3.09, 7.19, 4.71, 3.64]
sigmas = [0.19, 0.72, 0.29, 0.03, 0.11, 0.03, 0.08]

fig, ax = plt.subplots(figsize=(9.8, 5.0), dpi=300)
x_pos = np.arange(len(fibers))

# 1. Puntos individuales de cada ciclo (runs discretos con jitter)
for i, (runs, cat) in enumerate(zip(runs_data, categories)):
    st = style_map[cat]
    jitter = np.linspace(-0.13, 0.13, len(runs))
    ax.scatter(x_pos[i] + jitter, runs, color=st['color'], alpha=0.35, s=36,
               marker=st['marker'], zorder=3, edgecolors='none')

# 2. Medias consolidadas con barras de error sigma
plotted_labels = set()
for i, (m, s, cat) in enumerate(zip(means, sigmas, categories)):
    st = style_map[cat]
    lbl = cat if cat not in plotted_labels else ''
    plotted_labels.add(cat)
    
    # Barra de error vertical sólida
    ax.errorbar(x_pos[i], m, yerr=s, fmt='none', ecolor='#1A202C', 
                elinewidth=1.6, capsize=5, capthick=1.4, zorder=4)
    # Marcador de la media
    ax.scatter(x_pos[i], m, color=st['color'], marker=st['marker'], 
               s=55, zorder=5, label=lbl, edgecolors='black', linewidth=0.7)

# Formato de ejes y títulos
ax.set_xticks(x_pos)
ax.set_xticklabels(fibers, fontweight='medium')
ax.set_ylabel('Thermal Sensitivity (pm/K)', fontweight='bold')
ax.set_xlabel('Fiber Configuration and Coating Outer Diameter', fontweight='bold', labelpad=10)

ax.set_title('Cryogenic Thermal Sensitivity & Run-to-Run Repeatability ($n=3$)', 
             pad=12, fontweight='bold')

ax.grid(True, linestyle=":", alpha=0.4)
ax.set_ylim(0, 23.5)

# Separador sutil entre PEEK grueso y el resto
ax.axvline(x=2.5, color='#CBD5E0', linestyle='--', linewidth=1.2, zorder=1)

# Leyenda unificada
ax.legend(title='Coating Material & Thickness', 
          
          loc='upper right', frameon=True, framealpha=0.95, columnspacing=1.0)

plt.tight_layout()

os.makedirs('figures', exist_ok=True)
os.makedirs('paper_figures', exist_ok=True)

for prefix in ['figures', 'paper_figures']:
    pdf_path = f'{prefix}/fig3_global_sensitivity_summary.pdf'
    png_path = f'{prefix}/fig3_global_sensitivity_summary.png'
    plt.savefig(pdf_path)
    plt.savefig(png_path, dpi=300)
    print(f'Saved {pdf_path} and {png_path}')

print('DONE_GENERATION')
