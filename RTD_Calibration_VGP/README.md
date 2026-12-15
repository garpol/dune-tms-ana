# RTD_Calibration_VGP

Production-scale cryogenic calibration analysis of platinum RTDs for the DUNE Far Detector Temperature Monitoring System (TMS), including Lake Shore PT-103 / PT-111 high-precision sensors, standard APA frame sensors, central bath reference probes, and precision 20 $\Omega$ readout calibration resistors.

---

## Directory Structure

```text
RTD_Calibration_VGP/
├── config/
│   ├── config.yml                  # Global processing settings and paths
│   ├── sensors.yaml                # Per-set bridge sensors, discarded sensors, and round IDs
│   ├── tree.yaml                   # Hierarchical multi-round calibration tree topology
│   ├── reference_sensors.yaml      # Central bath reference probe pool configuration
│   ├── frame_sensors_tree.yaml     # Two-round tree for standard APA frame RTDs
│   └── README.md                   # Documentation of tree and YAML configuration
├── data/
│   ├── LogFile.csv                 # Local CSV mirror of the calibration logbook
│   ├── LogFile_smoke.csv           # Minimal smoke dataset for CI/tests
│   ├── results/
│   │   └── calibration_constants_recomputed.csv  # Recomputed 3-round constants C_i = T_i - T_ABS
│   └── temperature_files/          # Raw DAQ run files (.txt) and EOS symlinks (ignored in git)
├── src/                            # Core Python classes (Logfile, Set, Run, SetSTS, RunSTS, CalibrationNetwork)
├── scripts/
│   ├── recompute_tree_constants.py # Independent multi-round constant & closure recomputation
│   ├── generate_paper_figures.py   # Reproducible vector figures (PDF/PNG) and verified dataset stats
│   ├── vigo_rms_vs_distance.py     # Intra-run crown V-profiles & spatial Fourier analysis for CFD
│   ├── fix_eos_logfile_xlsx.py     # Safe backup-and-patch tool for the CERNBox Excel LogFile
│   ├── kits_pool.py                # FD-HD APA kit production & calibrated sensor pool tracking
│   └── sync_raw_data.sh            # Helper to sync raw run .txt files from EOS
├── notebooks/                      # Interactive Jupyter notebooks (SET_BUENO, RUN_BUENO, STS, TREE)
├── docs/                           # Working notes (kit plan, Vigo CFD feedback)
└── overleaf/                       # Independent Git repo linked to Overleaf (Calibs-FD-TMS-Vlc-Vigo-)
```

---

## Logbook Single Source of Truth

The calibration logbook is kept synchronized across three locations:

1. **Master Excel on CERNBox (EOS)**:
   `/eos/project/n/neutrinos-ific/02-Temperature_Monitor_System/IFIC/Lab_Tests/RTD_Calibs/Calibration-LogFile(reparado-editable).xlsx`
2. **Google Drive Sheet mirror**: synced with the same cell structure (`DUNE-HD_LogFile` and `CalibStatus`).
3. **Local CSV copy**: `RTD_Calibration_VGP/data/LogFile.csv`, read directly by the analysis scripts.

Use `RTD_Calibration_VGP/scripts/fix_eos_logfile_xlsx.py --dry-run` (or `--apply` with automatic timestamped backup) to verify logbook patches against the EOS workbook.

---

## Standard Workflows

Run all commands from the repository root using `.venv/bin/python`:

### 1. Recompute Multi-Round Calibration Constants & Closure
Reads `data/LogFile.csv`, `config/sensors.yaml`, and raw `.txt` files over the 20–40 min equilibrium window, updating `data/results/calibration_constants_recomputed.csv`:
```bash
.venv/bin/python RTD_Calibration_VGP/scripts/recompute_tree_constants.py
```

### 2. Regenerate NIMA Paper Figures & Dataset Statistics
Outputs publication vector PDFs directly to `overleaf/figures/` and PNG previews to `docs/paper_figures_preview/`:
```bash
.venv/bin/python RTD_Calibration_VGP/scripts/generate_paper_figures.py --stats --all
```

### 3. Vigo CFD Benchmark (Intra-Run Crown V-Profile & Dipolar Mode)
```bash
.venv/bin/python RTD_Calibration_VGP/scripts/vigo_rms_vs_distance.py
```

### 4. Kit Assignment & Pool Summary
```bash
.venv/bin/python RTD_Calibration_VGP/scripts/kits_pool.py
```

### 5. Single-Set CLI Inspection
```bash
.venv/bin/python scripts/calculate_set_constants.py --set 12
```

---

## Overleaf Paper Synchronization

`RTD_Calibration_VGP/overleaf/` is an independent Git repository synchronized with Overleaf via GitHub (`garpol/Calibs-FD-TMS-Vlc-Vigo-`). To avoid merge conflicts when co-authors edit in Overleaf:

1. **Before editing locally:** in Overleaf click `Menu -> GitHub -> Push Overleaf changes to GitHub`, then run:
   ```bash
   git -C RTD_Calibration_VGP/overleaf pull --rebase origin main
   ```
2. **After committing local changes/figures:** push and pull into Overleaf:
   ```bash
   git -C RTD_Calibration_VGP/overleaf push origin main
   ```
   Then click `Menu -> GitHub -> Pull GitHub changes into Overleaf`.
