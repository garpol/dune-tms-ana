# dune-tms-ana — DUNE Far Detector Temperature Monitoring System Analysis

*(Formerly `rtd-calibration-ana`.)* Analysis frameworks, calibration pipelines, notebooks, and paper figure generators for the DUNE Far Detector Temperature Monitoring System (TMS), covering platinum RTD mass calibration, FBG thermal sensitivity characterization, and 1 m Dewar instrumentation runs.

---

## Where Each Activity Happens (Code, Data & Publications)

| Activity | Where to Edit / Run | Link / Path |
| :--- | :--- | :--- |
| **Analysis code, scripts & figure generation** | This repository (`dune-tms-ana`, branch `develop`) | [github.com/garpol/dune-tms-ana](https://github.com/garpol/dune-tms-ana) |
| **RTD Calibration NIMA paper (LaTeX)** | Overleaf (`Calibs FD TMS (Vlc-Vigo)`, separate GitHub repo — edited collaboratively in Overleaf, no local copy in this repo) | [github.com/garpol/Calibs-FD-TMS-Vlc-Vigo-](https://github.com/garpol/Calibs-FD-TMS-Vlc-Vigo-) |
| **FBG Sensitivity NIMA paper (LaTeX)** | Overleaf (separate GitHub repo); NIMA cover letter & highlights in `FBG_Sensitivity_Analysis/submission_nima/` | [github.com/garpol/Draft-paper-fibras-rep.-2026](https://github.com/garpol/Draft-paper-fibras-rep.-2026) |
| **RTD logbooks & kit production tables** | Google Drive (editable master); periodic backups on CERNBox/EOS | See links in [RTD_Calibration_VGP/README.md](RTD_Calibration_VGP/README.md) |
| **Raw cryogenic `.txt` and `.root` data** | CERNBox / EOS (read-only via symlinks, never committed to Git) | `/eos/user/j/jcapotor/` and `/eos/project/n/neutrinos-ific/` |
| **Temporary exports & quick tests** | Local `tmp/` folder (ignored in Git; safe to clear periodically) | `tmp/` |

---

## Subprojects

| Directory | Scope | Documentation |
| :--- | :--- | :--- |
| **`RTD_Calibration_VGP/`** | Production-scale $\mathrm{LN}_2$ cross-calibration of platinum RTDs (FD-HD & FD-VD), multi-round tree closure, APA kit tracking, Vigo CFD bath benchmarks, and NIMA paper | [RTD_Calibration_VGP/README.md](RTD_Calibration_VGP/README.md) |
| **`FBG_Sensitivity_Analysis/`** | Cryogenic thermal sensitivity calibration & tracking resolution of Fiber Bragg Grating (FBG) sensors vs. PT102 RTDs (7 fibers, 17 sensors, 21 runs), Beamer slides & NIMA submission | [FBG_Sensitivity_Analysis/README.md](FBG_Sensitivity_Analysis/README.md) |
| **`DEWAR_1M/`** | Reusable `uproot` analysis module and run notebooks for 1 m Dewar FBG & RTD instrumentation tests | [DEWAR_1M/README.md](DEWAR_1M/README.md) |

---

## Top-Level Structure

```text
dune-tms-ana/
├── RTD_Calibration_VGP/       # RTD mass calibration pipeline, LogFile, configs, scripts & figure generators
├── FBG_Sensitivity_Analysis/  # Cryogenic FBG thermal sensitivity & tracking analysis + NIMA paper tools
├── DEWAR_1M/                  # 1 m Dewar FBG/RTD ROOT analysis module and run notebooks
├── scripts/                   # Shared helper utilities (calculate_set_constants.py, cleanup_temp_dirs.sh, ...)
├── tests/                     # Unit & smoke integration tests
├── docs/archive/              # Historical 2025/2026 development and bugfix notes
├── requirements.txt           # Python dependencies
├── setup.py                   # Editable package definition
└── README.md                  # This index
```

---

## Environment Setup & Tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the smoke test suite from the repository root:

```bash
.venv/bin/python -m pytest tests/ -q
```
