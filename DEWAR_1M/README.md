# DEWAR 1 m FBG & Temperature Analysis

Analysis module and Jupyter notebooks for Fiber Bragg Grating (FBG) optical sensors and cryogenic RTD temperature measurements acquired in the 1 m Dewar setup.

Raw ROOT files live on EOS at `/eos/user/j/jcapotor/FBGdata/ROOTFiles/Dewar1m/`.

---

## Directory Structure

```text
DEWAR_1M/
├── dewar_analysis.py                       # Reusable analysis module (loader, analyzer, plotter)
├── example_quick_analysis.py               # Minimal script example for terminal runs
├── DEWAR_GENERAL_ANALYSIS.executed.ipynb   # General analysis notebook (executed snapshot)
├── COMPARATIVE_ANALYSIS_07_11_vs_19_11.ipynb  # Run-to-run comparison (07/11 vs 19/11)
├── DEWAR_29_10.ipynb                       # Initial exploratory notebook (2025-10-29)
├── ROOT_DEWAR_29_10.ipynb                  # Run 2025-10-29
├── ROOT_DEWAR_07_11.ipynb                  # Run 2025-11-07
├── ROOT_DEWAR_19_11.ipynb                  # Run 2025-11-19
├── ROOT_DEWAR_24_11.ipynb                  # Run 2025-11-24
├── ROOT_DEWAR_26_11.ipynb                  # Run 2025-11-26
├── ROOT_DEWAR_28_11.ipynb                  # Run 2025-11-28
├── ROOT_DEWAR_03_12.ipynb                  # Run 2025-12-03
├── ROOT_DEWAR_18_12.ipynb                  # Run 2025-12-18
├── ROOT_DEWAR_19_12.ipynb                  # Run 2025-12-19
└── README.md                               # This file
```

---

## Core Module (`dewar_analysis.py`)

`dewar_analysis.py` encapsulates the full processing pipeline:

- **`DewarDataLoader(file_path, time_correction_hours=2.0)`**: reads ROOT trees with `uproot`, converts timestamps to `datetime`, and applies the default `+2 h` peak-time alignment.
- **`DewarAnalyzer(loader, config)`**: resamples Bragg wavelength ($\lambda_B$) and temperature series (`mean`, `std`, standard error), performs weighted linear fits ($T$ vs. $\lambda_B$, reporting `slope_K_nm` and `slope_mK_pm`), and computes inter-sensor offsets.
- **`DewarPlotter(config)`**: produces time-series, scatter/fit, multi-sensor comparison, and sensor-offset plots.
- **`quick_analysis(...)`**: single-call wrapper for rapid inspection of a given run and sensor.

### Quick Example

```python
from dewar_analysis import quick_analysis

loader, analyzer, plotter, fit_results = quick_analysis(
    file_path="/eos/user/j/jcapotor/FBGdata/ROOTFiles/Dewar1m/20251119.root",
    date="2025-11-19",
    start_hour=16,
    end_hour=18,
    sensor_idx=2,  # Sensor 3 (0-based)
    resample_interval="5min",
)
print(f"Slope: {fit_results['slope_mK_pm']:.2f} mK/pm")
```

---

## Sensor Mapping

| Index | Sensor | Height (m) | Notes |
| :---: | :--- | :---: | :--- |
| `0` | Sensor 1 | 2 | Active |
| `1` | Sensor 2 | 3 | Excluded from temperature reference |
| `2` | Sensor 3 | 4 | Active |
| `3` | Sensor 4 | 5 | Active |
| `4` | Sensor 5 | 6 | Typical reference sensor |

---

## Environment

Requires Python 3.9+ with `uproot`, `numpy`, `pandas`, and `matplotlib`. Local virtual environments (such as `.venv_dewar/`) are ignored in `.gitignore` and should not be committed.
