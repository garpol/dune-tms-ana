#!/usr/bin/env python3
"""
Safely apply the verified LogFile corrections to the master CERNBox Excel workbook:
  /eos/project/n/neutrinos-ific/02-Temperature_Monitor_System/IFIC/Lab_Tests/RTD_Calibs/Calibration-LogFile(reparado-editable).xlsx

Creates a timestamped backup in the same directory before saving in --apply mode.
Preserves all sheets, formulas, and formatting.

Usage:
  /usr/bin/python3 RTD_Calibration_VGP/scripts/fix_eos_logfile_xlsx.py --dry-run
  /usr/bin/python3 RTD_Calibration_VGP/scripts/fix_eos_logfile_xlsx.py --apply
"""
from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path
import openpyxl

DEFAULT_XLSX = Path(
    "/eos/project/n/neutrinos-ific/02-Temperature_Monitor_System/"
    "IFIC/Lab_Tests/RTD_Calibs/Calibration-LogFile(reparado-editable).xlsx"
)


def norm(val):
    if isinstance(val, float) and val.is_integer():
        return int(val)
    if isinstance(val, str):
        return val.strip()
    return val


def build_edits():
    """Return list of (sheet_name, cell_coord, expected_old, new_val, description)."""
    edits = []

    # 1. Set 14 Run 5 filenames (Col A, rows 191-192)
    edits.append((
        "DUNE-HD_LogFile", "A191",
        "20240627_ln2_r49215_r48422_48912-48963_4_pre",
        "20240627_ln2_r49215_r48422_48912-48963_5_pre",
        "Set 14 Run 5_pre filename",
    ))
    edits.append((
        "DUNE-HD_LogFile", "A192",
        "20240627_ln2_r49215_r48422_48912-48963_4",
        "20240627_ln2_r49215_r48422_48912-48963_5",
        "Set 14 Run 5 filename",
    ))

    # 2. Five 40-min calibration runs mislabeled Pre -> Cal (Col D)
    for row, desc in [
        (420, "Set 33 Run 4 Type"),
        (501, "Set 39 Run 3 Type"),
        (511, "Set 40 Run 2 Type"),
        (567, "Set 45 Run 4 Type"),
        (661, "Set 51 Run 2 Type"),
    ]:
        edits.append(("DUNE-HD_LogFile", f"D{row}", "Pre", "Cal", desc))

    # 3. Set 50: swap 48863 <-> 48963 (W=S8, AD=S15 in rows 639-655; X=S9, AC=S14 in row 656)
    for r in range(639, 656):
        edits.append(("DUNE-HD_LogFile", f"W{r}", 48863, 48963, f"Set 50 row {r} S8"))
        edits.append(("DUNE-HD_LogFile", f"AD{r}", 48963, 48863, f"Set 50 row {r} S15"))
    edits.append(("DUNE-HD_LogFile", "X656", 48963, 48863, "Set 50 Run 9 S9 (cables 2&3 swapped)"))
    edits.append(("DUNE-HD_LogFile", "AC656", 48863, 48963, "Set 50 Run 9 S14 (cables 2&3 swapped)"))

    # 4. Set 55: 54970 -> 54870 (W=S8) and swap 54856 <-> 55056 (AD=S15, AF=S17)
    for r in range(711, 719):
        edits.append(("DUNE-HD_LogFile", f"W{r}", 54970, 54870, f"Set 55 row {r} S8 typo"))
        edits.append(("DUNE-HD_LogFile", f"AD{r}", 54856, 55056, f"Set 55 row {r} S15"))
        edits.append(("DUNE-HD_LogFile", f"AF{r}", 55056, 54856, f"Set 55 row {r} S17"))

    # 5. Matching CalibStatus cells
    edits.append(("CalibStatus", "E51", 48863, 48963, "CalibStatus Set 50 S2"))
    edits.append(("CalibStatus", "L51", 48963, 48863, "CalibStatus Set 50 S9"))
    edits.append(("CalibStatus", "L56", 54856, 55056, "CalibStatus Set 55 S9"))
    edits.append(("CalibStatus", "N56", 55056, 54856, "CalibStatus Set 55 S11"))

    return edits


def main():
    parser = argparse.ArgumentParser(description="Fix verified LogFile errors in EOS Excel workbook.")
    parser.add_argument("--path", type=Path, default=DEFAULT_XLSX, help="Path to the master .xlsx file")
    parser.add_argument("--dry-run", action="store_true", help="Check target cells without modifying the file (default)")
    parser.add_argument("--apply", action="store_true", help="Write backup and save changes (default is dry-run)")
    args = parser.parse_args()

    xlsx_path: Path = args.path
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Workbook not found: {xlsx_path}")

    wb = openpyxl.load_workbook(xlsx_path, data_only=False)
    edits = build_edits()

    mismatches = []
    already_fixed = 0
    to_apply = 0
    for sname, coord, exp_old, new_val, desc in edits:
        ws = wb[sname]
        cur = norm(ws[coord].value)
        if cur == new_val:
            already_fixed += 1
        elif cur == exp_old:
            to_apply += 1
        else:
            mismatches.append((sname, coord, exp_old, cur, desc))

    print(f"Workbook: {xlsx_path}")
    print(f"Checked {len(edits)} cells: {to_apply} ready to update, {already_fixed} already updated, {len(mismatches)} unexpected.")
    if mismatches:
        for m in mismatches:
            print("  UNEXPECTED:", m)
        raise SystemExit("Aborting due to unexpected cell values.")

    if to_apply == 0:
        print("Nothing to change; workbook already has all corrections.")
        return

    if not args.apply:
        print("Dry-run OK. Re-run with --apply to create a backup and apply these updates.")
        return

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = xlsx_path.with_name(f"{xlsx_path.stem}_backup_{ts}{xlsx_path.suffix}")
    shutil.copy2(xlsx_path, backup_path)
    print(f"Created backup: {backup_path}")

    for sname, coord, exp_old, new_val, desc in edits:
        ws = wb[sname]
        if norm(ws[coord].value) == exp_old:
            ws[coord].value = new_val

    wb.save(xlsx_path)
    print(f"Saved {to_apply} updates to {xlsx_path}")

    # Re-open and verify
    wb2 = openpyxl.load_workbook(xlsx_path, data_only=False)
    for sname, coord, _, new_val, desc in edits:
        assert norm(wb2[sname][coord].value) == new_val, f"Verification failed at {sname}!{coord}"
    print("Post-save verification PASSED for all modified cells.")


if __name__ == "__main__":
    main()
