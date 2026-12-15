#!/usr/bin/env python3
"""
kits_pool.py - Analysis of DUNE FD1 TMS Kits & RTD Sensor Pool
Cross-references:
 - DUNE FD1 TMS production - T-KitsAssignment.csv
 - Calibration-LogFile - CalibStatus.csv
 - RTD_Calibration_VGP/data/LogFile.csv
"""
import csv
from collections import defaultdict, Counter

def load_data():
    kits_csv = 'RTD_Calibration_VGP/docs/DUNE FD1 TMS production - T-KitsAssignment.csv'
    calib_csv = 'RTD_Calibration_VGP/docs/Calibration-LogFile (modificar en_ _eos_project_n_neutrinos-ific_02-Temperature_Monitor_System_IFIC_Lab_Tests_RTD_Calibs_Calibration-LogFile(reparado-editable).xlsx) - CalibStatus.csv'
    logfile_csv = 'RTD_Calibration_VGP/data/LogFile.csv'

    # 1. Parse LogFile
    runs_per_set = defaultdict(int)
    with open(logfile_csv, mode='r', encoding='utf-8', errors='ignore') as f:
        reader = csv.DictReader(f)
        for row in reader:
            csn = row.get('CalibSetNumber', '').strip()
            fname = row.get('Filename', '').strip()
            if '_pre' not in fname.lower() and csn:
                try:
                    csn_int = int(float(csn))
                    runs_per_set[csn_int] += 1
                except ValueError:
                    pass

    # 2. Parse CalibStatus
    # Map set number/label -> list of sensors
    # Also map sensor_id -> list of (set_name, is_executed)
    sets_dict = {}
    sensor_calib_history = defaultdict(list)

    with open(calib_csv, mode='r', encoding='utf-8', errors='ignore') as f:
        rows = list(csv.reader(f))

    for r in rows:
        if not r: continue
        col0 = r[0].strip()
        if not col0 or col0.lower().startswith('calibset') or col0.lower().startswith('2nd round') or col0.lower().startswith('1st round'):
            continue
        # Extract base integer if any
        set_num = None
        # look for leading digits
        import re
        m = re.match(r'^(\d+)', col0)
        if m:
            set_num = int(m.group(1))

        refs = [x.strip() for x in r[1:3] if x.strip()]
        sensors = [x.strip() for x in r[3:15] if x.strip() and not x.strip().startswith('(')]
        
        is_executed = False
        if set_num is not None:
            is_executed = (runs_per_set.get(set_num, 0) >= 4)

        sets_dict[col0] = {
            'set_num': set_num,
            'refs': refs,
            'sensors': sensors,
            'is_executed': is_executed,
            'runs': runs_per_set.get(set_num, 0) if set_num else 0
        }

        for s in sensors:
            sensor_calib_history[s].append({
                'set_label': col0,
                'set_num': set_num,
                'is_executed': is_executed,
                'runs': runs_per_set.get(set_num, 0) if set_num else 0
            })

    # 3. Parse Kits
    kits = []
    with open(kits_csv, mode='r', encoding='utf-8', errors='ignore') as f:
        rows = list(csv.reader(f))

    for idx, r in enumerate(rows[2:], start=3):
        if len(r) > 33 and (r[1].strip() or r[2].strip() or r[33].strip()):
            calci = r[1].strip()
            fact = r[2].strip()
            uplow = r[3].strip()
            ktype = r[4].strip()
            calci_cfg = r[5].strip()
            apa_cfg = r[6].strip()
            
            s1 = (r[8].strip(), r[9].strip())
            s2 = (r[11].strip(), r[12].strip())
            s3 = (r[14].strip(), r[15].strip())
            s4 = (r[17].strip(), r[18].strip())
            sensors = [s for s in [s1, s2, s3, s4] if s[0] or s[1]]
            
            needed = r[30].strip()
            factory = r[31].strip()
            status = r[33].strip()

            kits.append({
                'row': idx,
                'calci': calci,
                'fact': fact,
                'uplow': uplow,
                'type': ktype,
                'calci_cfg': calci_cfg,
                'apa_cfg': apa_cfg,
                'sensors': sensors,
                'needed': needed,
                'factory': factory,
                'status': status
            })

    return runs_per_set, sets_dict, sensor_calib_history, kits

def analyze():
    runs_per_set, sets_dict, sensor_calib_history, kits = load_data()

    print("==================================================")
    print(" 1. KITS OVERVIEW")
    print("==================================================")
    status_counts = Counter(k['status'] for k in kits)
    for s, c in status_counts.items():
        print(f"  Status '{s}': {c} kits")

    print("\n==================================================")
    print(" 2. KITS IN FABRICATION (CALCI 145-156)")
    print("==================================================")
    fab_kits = [k for k in kits if k['status'] == 'fabrication']
    all_fab_sensors = []
    for k in fab_kits:
        print(f"\nKit CALCI {k['calci']} ({k['uplow']} {k['type']}, {k['apa_cfg']}) - Needed: {k['needed']}, Factory: {k['factory']}")
        for stype, sid in k['sensors']:
            if stype.startswith('LAr'):
                all_fab_sensors.append(sid)
                history = sensor_calib_history.get(sid, [])
                exec_runs = sum(h['is_executed'] for h in history)
                hist_str = ", ".join([f"{h['set_label']} ({'OK: ' + str(h['runs']) + ' runs' if h['is_executed'] else 'PENDING'})" for h in history])
                print(f"    {stype:5s} [ID {sid:5s}]: {len(history)} sets assigned -> {hist_str if hist_str else 'NO CALIBRATION FOUND'}")
            else:
                print(f"    {stype:5s} [{sid}]: STS fiber sensor")

    print("\n==================================================")
    print(" 3. SENSOR CALIBRATION COVERAGE FOR FABRICATION KITS")
    print("==================================================")
    fab_sensor_counts = Counter()
    for sid in all_fab_sensors:
        history = sensor_calib_history.get(sid, [])
        num_exec = sum(1 for h in history if h['is_executed'])
        fab_sensor_counts[num_exec] += 1
    print(f"Total LAr sensors in fabrication kits: {len(all_fab_sensors)}")
    for num_cal, count in sorted(fab_sensor_counts.items()):
        print(f"  Calibrated {num_cal} times (>=4 runs in LogFile): {count} sensors")

    print("\n==================================================")
    print(" 4. FAULTY KITS ANALYSIS")
    print("==================================================")
    faulty_kits = [k for k in kits if k['status'] == 'FAULTY']
    print(f"Total FAULTY kits: {len(faulty_kits)}")
    for k in faulty_kits:
        lar_sensors = [s for s in k['sensors'] if s[0].startswith('LAr') and s[1]]
        sts_sensors = [s for s in k['sensors'] if not s[0].startswith('LAr')]
        print(f"  CALCI {k['calci']:2s} | Needed: {k['needed']:10s} | {k['uplow']} {k['type']} | Config: {k['apa_cfg']:12s} | LAr: {lar_sensors} | STS: {sts_sensors}")

    print("\n==================================================")
    print(" 5. SENSORS CALIBRATED IN SETS 59 & 60 BUT NOT IN FAB KITS")
    print("==================================================")
    set59_sensors = set(sets_dict.get('59 (HD-1st R)', {}).get('sensors', []))
    set60_sensors = set(sets_dict.get('60 (HD-1st R)', {}).get('sensors', []))
    recent_calibrated = set59_sensors | set60_sensors
    assigned_fab = set(all_fab_sensors)
    free_recent = recent_calibrated - assigned_fab
    print(f"Total sensors calibrated in Sets 59 & 60: {len(recent_calibrated)}")
    print(f"Sensors from Sets 59/60 assigned to Fab kits: {len(recent_calibrated & assigned_fab)}")
    print(f"Remaining available from Sets 59/60: {len(free_recent)} -> {sorted(list(free_recent))}")

if __name__ == '__main__':
    analyze()

