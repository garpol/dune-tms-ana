#!/bin/bash
# Copia incremental de los .txt crudos de Jordi (EOS user) al espacio del proyecto (EOS project).
# - No borra nada en destino (sin --delete) y no sobrescribe ficheros ya copiados (--ignore-existing).
# - Solo copia Frame_Sensors y RTD_Calibs.
# Uso manual:   bash sync_raw_data.sh
# Uso periodico: acrontab -e  ->  */30 * * * * lxplus.cern.ch bash /afs/cern.ch/work/v/vgarciap/rtd-calibration-ana/RTD_Calibration_VGP/scripts/sync_raw_data.sh >> /afs/cern.ch/work/v/vgarciap/sync_raw_data.log 2>&1

SRC="/eos/user/j/jcapotor/RTDdata/Data"
DST="/eos/project/n/neutrinos-ific/02-Temperature_Monitor_System/IFIC/Lab_Tests/RTD_Calibs/Raw_Data"

echo "=== $(date '+%F %T') sync start ==="
[ -d "$DST" ] || { echo "ERROR: no existe $DST"; exit 1; }
for d in Frame_Sensors RTD_Calibs; do
    rsync -a --ignore-existing --itemize-changes "$SRC/$d" "$DST/"
done
echo "=== $(date '+%F %T') sync done ==="
