# Plan de Calibración, Inventario y Asignación de T-Kits (DUNE FD1 TMS)

**Fecha de actualización:** 2 de Noviembre de 2026  
**Proyecto:** DUNE Far Detector 1 — Temperature Monitor System (FD1-HD y FD1-VD)  
**Documentos de referencia cruzados:**
- Asignación de Kits: `DUNE FD1 TMS production - T-KitsAssignment.csv`
- Estado de Calibración y Rondas: `CalibStatus.csv`
- Registro de Runs Criogénicos: `RTD_Calibration_VGP/data/LogFile.csv`
- Configuración del Árbol de Sensores: `RTD_Calibration_VGP/config/sensors.yaml`
- Documento de Inventario Histórico: `RTD_Calibration_VGP/docs/INVENTARIO-RTDS.pdf`

---

## 1. Resumen Ejecutivo del Proyecto (Meta: 156 Kits)

Para la instrumentación completa de los bastidores de las APAs de DUNE FD1 (150 APAs instaladas en el detector + 6 APAs de repuesto), se requieren **156 Temperature Kits (T-Kits)** físicos entregados y verificados.

| Estado en Base de Datos | Cantidad | Situación Real en el Laboratorio / Fábricas |
| :--- | :---: | :--- |
| **Delivered** | **129** | Kits entregados e instalados en fábricas (Daresbury y Chicago). |
| **Fabrication** | **12** | Kits CALCI 145 al 156 para Daresbury (entregas Nov 2026 – Ene 2027). **100% de sus RTD cubiertos y calibrados.** |
| **FAULTY / Devueltos** | **15** | Mazos devueltos al IFIC en 2022–2023 por incidencias en fábrica. **Físicamente vacíos** (sus sensores originales fueron reutilizados). |
| **Spares / Fila vacía** | **1** | Fila de reserva en tabla. |
| **TOTAL REGISTRADO** | **157** | **156 kits nominales de detector + 1 fila de reserva.** |

---

## 2. Diagnóstico Histórico: ¿Por qué descuadró el inventario original?

Una aparente discordancia matemática inicial hacía pensar que faltaban decenas de sensores o que el recuento se había realizado incorrectamente. El análisis forense sensor a sensor ha demostrado la causa exacta:

1. **Reutilización de los sensores de kits devueltos (42 sensores):**  
   Cuando los kits 7, 11, 14, 15, 16, 18, 20, 21, 22, 23, 25, 26, 27 y 28 fallaron en fábrica, se devolvieron al IFIC. Los 42 sensores RTD originales fueron desoldados/recuperados y **se reasignaron a kits posteriores (CALCI 24 al 52)**, los cuales fueron entregados a las fábricas para no frenar la producción de APAs. En la hoja de cálculo se borraron los IDs de las celdas de los kits fallidos, dejando los mazos físicos vacíos en el laboratorio.
2. **Peaje del árbol jerárquico (90 sensores *RAISED*):**  
   Para conectar los 48 sets de primera ronda en un árbol jerárquico de 4 rondas, se seleccionaron 2 sensores puente por set con $\sigma_{\text{rep}} < 3\text{ mK}$. Estos 90 sensores quedaron **inmovilizados en el laboratorio** para las re-inmersiones de Ronda 2 (Sets 49–55) y Ronda 3 (Set 57 y Set 62), impidiendo su ensamblaje temprano en kits de producción.
3. **Fuga a ProtoDUNE-VD (12 sensores):**  
   En enero de 2024, el **Set 12 completo (`48888`–`48899`)** fue transferido y enviado al CERN para la instrumentación de ProtoDUNE Vertical Drift (PD-VD).
4. **Descartes definitivos y roturas (~27 sensores):**  
   - Sensor `49316`: Roto durante los runs criogénicos del Set 30.
   - Sensor `48965`: Retenido de forma permanente en el banco de pruebas del laboratorio.
   - ~25 sensores con repetibilidad $\sigma_{\text{rep}} > 3\text{ mK}$ o ruido transitorio excluidos del árbol.
5. **Sistemas auxiliares (24 sensores):**  
   Instrumentación de T-Gradient (`TGrad`), matrices de gas (`GA-PM-PP`) y tuberías criogénicas (`Pipes`).

---

## 3. Estado de los Kits en Fabricación (CALCI 145 al 156) — 100% Calibrados

Los 12 kits actualmente en fase de montaje disponen de sus **36 sensores RTD (LAr) 100% asignados y con calibración válida ($\ge 4$ runs)** en `LogFile.csv`:
- **19 sensores con doble ronda completada (R1 + R2):** Procedentes de los sets rescatados 46, 47 y 48 (kits CALCI 145 al 150).
- **17 sensores con primera ronda de alta precisión:** Procedentes de los Sets 59 y 60 (kits CALCI 150 al 156).
- **Sensores de fibra óptica STS:** Asignados con identificadores de producción STS 129 al STS 140 para los kits de tipo A.

---

## 4. Auditoría de los Sets 59 y 60 (HD 1st Round)

Los Sets 59 y 60 (24 sensores nuevos de alta precisión) están **completamente asignados o comprometidos en el árbol**, por lo que **no aportan sensores libres**:

| Set | Sensor ID | Estado en el Árbol | Asignación en Producción |
| :---: | :---: | :---: | :--- |
| **59** | `58374` | Estándar | **CALCI 150** (fabricación - LAr17) |
| **59** | `58400` | **RAISED** | Reservado para rondas superiores del árbol |
| **59** | `58399`, `58371` | Estándar | **CALCI 151** (fabricación - LAr5, LAr14) |
| **59** | `58373`, `58372` | Estándar | **CALCI 152** (fabricación - LAr5, LAr14) |
| **59** | `58366`, `58401`, `58375`, `58370` | Estándar | **CALCI 153** (fabricación - LAr3, LAr8, LAr13, LAr18) |
| **59** | `58367` | **RAISED** | Reservado para rondas superiores del árbol |
| **59** | `58398` | Estándar | **CALCI 154** (fabricación - LAr1) |
| **60** | `58384` | **DISCARDED** | Descartado por criterio de repetibilidad ($\sigma_{\text{rep}} > 3\text{ mK}$) |
| **60** | `58385`, `58381` | **RAISED** | Reservados para rondas superiores del árbol |
| **60** | `58377`, `58405`, `58379` | Estándar | **CALCI 154** (fabricación - LAr6, LAr11, LAr16) |
| **60** | `58382`, `58378` | Estándar | **CALCI 155** (fabricación - LAr7, LAr16) |
| **60** | `58380`, `58376` | Estándar | **CALCI 156** (fabricación - LAr3, LAr12) |
| **60** | `58383` | Estándar | **CALCI 142** (entregado en Daresbury - LAr14) |
| **60** | `58402` | Estándar | **Kit nº 7** (reasignado) |

---

## 5. Solución al Déficit de HD: Liberación de Sensores de Segunda Ronda

Para completar los 156 kits requeridos, los mazos devueltos vacíos deben re-equiparse y enviarse.

### 5.1 Kits Devueltos y su Asignación Oficial (38 Sensores Necesarios)
- **Kit 7 (Daresbury):** **Asignado** con los sensores `55231` (LAr1, R1 Set 35 / R2 Set 48) y `58402` (LAr10, R1 Set 60).
- **Kit 31 (Chicago):** **Confirmado** conservando sus sensores originales `48850` (LAr5) y `48849` (LAr14).
- **13 kits devueltos restantes:**
  - 7 Kits Tipo A $\times 2 = 14$ sensores LAr (Kits 11, 15, 16, 20, 23, 25 y 26).
  - 6 Kits Tipo B $\times 4 = 24$ sensores LAr (Kits 14, 18, 21, 22, 27 y 28).
  - **Total necesario = 38 sensores LAr.**

### 5.2 Stock Disponible en Sets 49 al 55 (66 Sensores Disponibles HOY)
Los Sets 49 al 55 (Ronda 2) ya han sido ejecutados con $\ge 4$ runs en nitrógeno líquido (84 sensores en total). Descontando los 18 sensores que avanzan a la Ronda 3 (Sets 57 y 62), **quedan 66 sensores con su ciclo en el árbol finalizado y con doble calibración criogénica**:

| Set R2 | Sensores Disponibles para Enviar Inmediatamente |
| :---: | :--- |
| **Set 49** | `48203`, `48479`, `48491`, `48673`, `48800`, `48731`, `48753`, `48839`, `48845`, `48851` (10 sensores) |
| **Set 50** | `48857`, `48863`, `48875`, `48884`, `48887`, `48905`, `48911`, `48963`, `48521`, `48964` (10 sensores) |
| **Set 51** | `49106`, `49119`, `49123`, `49126`, `49131`, `49176`, `49181`, `49186`, `49192`, `49197` (10 sensores) |
| **Set 52** | `49204`, `49211`, `49227`, `49238`, `49244`, `49257`, `49250`, `55044`, `54875`, `54881` (10 sensores) |
| **Set 53** | `55208`, `55215`, `55264`, `55263`, `55168`, `55186`, `55194`, `55166`, `54930`, `55167` (10 sensores) |
| **Set 54** | `54876`, `54878`, `55241`, `55050`, `55041`, `55014`, `55084`, `55217`, `55188`, `55252` (10 sensores) |
| **Set 55** | `54841`, `55022`, `55021`, `55023`, `54856`, `55056` (6 sensores) |
| **TOTAL** | **66 sensores de altísima precisión listos para ensamblar (margen de +28 sensores).** |

### 5.3 Asignación Concreta de los 38 Sensores en T-KitsAssignment.csv

Todos estos sensores han sido registrados en `RTD_Calibration_VGP/docs/DUNE FD1 TMS production - T-KitsAssignment.csv`:

| Kit CALCI | Fábrica | Posición | Tipo | Config | Sensores RTD Asignados | Set R2 Origen |
| :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **CALCI 11** | Daresbury | UPPER | Tipo A | `UA-3` | **LAr5:** `48203`, **LAr14:** `48479` | Set 49 |
| **CALCI 14** | Daresbury | LOWER | Tipo B | `LB-4` | **LAr1:** `48491`, **LAr6:** `48673`, **LAr11:** `48800`, **LAr16:** `48731` | Set 49 |
| **CALCI 15** | Daresbury | UPPER | Tipo A | `UA-4` | **LAr7:** `48753`, **LAr16:** `48839` | Set 49 |
| **CALCI 16** | Daresbury | LOWER | Tipo A | `LA-4` | **LAr3:** `48845`, **LAr12:** `48851` | Set 49 |
| **CALCI 18** | Daresbury | LOWER | Tipo B | `LB-5` | **LAr1:** `48857`, **LAr5:** `48863`, **LAr10:** `48875`, **LAr15:** `48884` | Set 50 |
| **CALCI 20** | Daresbury | LOWER | Tipo A | `LA-5` | **LAr1:** `48887`, **LAr10:** `48905` | Set 50 |
| **CALCI 21** | Daresbury | UPPER | Tipo B | `UB-1` | **LAr1:** `48911`, **LAr5:** `48963`, **LAr10:** `48521`, **LAr15:** `48964` | Set 50 |
| **CALCI 22** | Daresbury | LOWER | Tipo B | `LB-1` | **LAr4:** `49106`, **LAr9:** `49119`, **LAr14:** `49123`, **LAr18:** `49126` | Set 51 |
| **CALCI 23** | Daresbury | UPPER | Tipo A | `UA-1` | **LAr1:** `49131`, **LAr10:** `49176` | Set 51 |
| **CALCI 25** | Chicago | UPPER | Tipo A | `UA-2` | **LAr3:** `49181`, **LAr12:** `49186` | Set 51 |
| **CALCI 26** | Chicago | LOWER | Tipo A | `LA-2` | **LAr7:** `49192`, **LAr16:** `49197` | Set 51 |
| **CALCI 27** | Chicago | UPPER | Tipo B | `UB-2` | **LAr1:** `49204`, **LAr6:** `49211`, **LAr11:** `49227`, **LAr16:** `49238` | Set 52 |
| **CALCI 28** | Chicago | LOWER | Tipo B | `LB-2` | **LAr3:** `49244`, **LAr8:** `49257`, **LAr13:** `49250`, **LAr18:** `55044` | Set 52 |

> [!IMPORTANT]
> - Ninguno de estos 38 sensores es un sensor *raised* que avance a Ronda 3 (Sets 57 o 62). Su solapamiento con Ronda 3 es exactamente CERO.
> - Se preservan 28 sensores de Ronda 2 en el laboratorio como stock de reserva.
> - Los 86 sensores de Vertical Drift permanecen 100% blindados sin tocar.

---

## 6. Estrategia y Plan para el Vertical Drift (FD-VD)

1. **Blindaje del lote de VD en el laboratorio:**  
   Los **86 sensores físicos PT-103** asignados a los Sets de VD (Sets 61, 66, 67, 68, 70 y 71) permanecen íntegramente reservados para el Vertical Drift.
2. **Necesidades del detector VD (66 sensores en total):**  
   - 16 sensores deben ser necesariamente modelo **PT-111** para las entradas de líquido criogénico (*inlets*).
   - 50 sensores estándar PT-103 (ampliamente cubiertos con los 86 disponibles en stock).
3. **Plan de compras exclusivo para VD:**  
   - **Comprar 16 sensores PT-111** (obligatorios, nunca estuvieron en stock).
   - Opcionalmente comprar 12 sensores PT-103 como margen de seguridad para sustitución en caso de roturas en montaje.

---

## 7. Próximos Pasos en el Laboratorio

```mermaid
flowchart TD
    subgraph Paso1 [Fase Inmediata: Cierre de Kits HD]
        R2_Sensors[38 Sensores de Sets 49-55] --> Assemble[Montaje en 13 Kits Devueltos]
        Assemble --> Deliver[Envío a Daresbury y Chicago -> 156 Kits Completos]
        STS_Recalib[Recalibración de 2 Sets de Fibras STS] --> Deliver
    end

    subgraph Paso2 [Fase de Cierre Árbol HD]
        S56[Ejecutar Set 56: 6 sensores] --> Tree_R2[Ronda 2 HD Cerrada]
        S62[Ejecutar Set 62: 6 sensores] --> Tree_R3[Ronda 3 HD Cerrada]
        S63[Set 63: Cierre Global] --> Tree_Done[Constantes HD Finales]
    end

    subgraph Paso3 [Fase Vertical Drift]
        Buy_111[Comprar 16 PT-111] --> VD_Campaign[Campaña Criogénica VD Sets 61, 66-68, 70, 71]
    end
```

1. **Aprobación de la dirección:** Validar el envío de los 38 sensores de Ronda 2 a las APAs de Daresbury/Chicago.
2. **Recalibración de fibras STS:** Ejecutar las corridas de los dos sets de bastidor STS pendientes.
3. **Ejecución criogénica del Set 56:** Cerrar formalmente los 6 sensores pendientes de la rama derecha de Ronda 2.
4. **Ejecución de los Sets 62 y 63:** Concluir el cálculo global de constantes del árbol jerárquico de HD.
5. **Campaña de Vertical Drift:** Iniciar la calibración de Sets 61, 66–68, 70, 71 una vez se recepcionen los sensores PT-111 para las *inlets*.

---

## 8. Checklist Operativo y Verificaciones Previas ("Antes de empezar")

Esta sección recoge las verificaciones técnicas y operativas obligatorias antes de reanudar cualquier corrida en el laboratorio:

### 8.1 Renombrar los sets duplicados 64 y 65 (HD vs VD) -> [APLICADO Y RESUELTO]
- **Situación:** En `CalibStatus.csv` existían dos filas con el número 64 y dos con el número 65.
- **Acción ejecutada:**
  - Los sets de Vertical Drift (filas inferiores) han sido formalmente renombrados a:
    - **`70 (1st round-NEWS): VD`** (referencias `55174`, `49263` y 12 sensores `58666`..`58755`).
    - **`71 (1ST round-NEWS): VD`** (referencias `55174`, `49263` y 12 sensores `58668`..`58485`).
  - Las filas superiores quedan como sets únicos de HD:
    - `64 (HD - 1st R)` (referencias `49265`, `49317` y 12 sensores `58705`..`58565`).
    - `65 (HD - 1st R)` (referencias `49265`, `49317` y 12 sensores `58566`..`59045`).
  - **Estado:** Actualizado en el Drive/Excel y propagado en `CalibStatus.csv` local y scripts de análisis. Cero riesgo de colisión.

### 8.2 Confirmación y sincronización con los archivos en CERNBox / EOS
- **Archivo maestro editable:** [Calibration-LogFile(reparado-editable).xlsx](https://cernbox.cern.ch/files/spaces/eos/project/n/neutrinos-ific/02-Temperature_Monitor_System/IFIC/Lab_Tests/RTD_Calibs/Calibration-LogFile%28reparado-editable%29.xlsx)
  - Este es el archivo oficial vivo de trabajo (indicado explícitamente en el título de la copia local `modificar en: ... (reparado-editable).xlsx`). Todos los cambios de nombres de sets (70/71) y asignaciones deben aplicarse aquí.
- **Archivo histórico de solo lectura:** [08.26-Calibration-LogFile(lectura).xlsx](https://cernbox.cern.ch/files/spaces/eos/project/n/neutrinos-ific/02-Temperature_Monitor_System/IFIC/Lab_Tests/RTD_Calibs/08.26-Calibration-LogFile%28lectura%29.xlsx)
  - Snapshot de lectura/congelado. **No requiere ser editado**, ya que actúa como copia de seguridad o consulta de estado a fecha de agosto 2026.
- **Acción:** Verificar en el archivo oficial en EOS si los Sets 61, 64, 66, 67 y 68 se quedaron sin medir o si hubo alguna adquisición experimental previa registrada directamente allí antes de iniciar nuevas corridas.

### 8.3 Control del ciclado térmico y rotación de referencias
Para evitar desgaste mecánico y derivas térmicas por choques criogénicos repetidos, el protocolo establece rotar las dos referencias centrales aproximadamente cada 6 sets (~24 baños).
- **Estado real de baños acumulados en `LogFile.csv`:**
  - `48177`: **116 baños** -> **Sobrecargada.** Debe pasar a reposo absoluto.
  - `48421`: **71 baños** -> **Carga alta.** Conviene rotarla.
  - `49262` (69 baños), `49263` (68 baños), `48176` (57 baños), `48422` (57 baños).
  - `49264` (**39 baños**), `55174` (**35 baños**), `49317` (**32 baños**), `49265` (**31 baños**), `49318` (**31 baños**), `49215` (**26 baños**).
- **Conclusión:** Las referencias programadas para los siguientes sets (`49215`, `49317`, `49265` y `49264`) están en un estado óptimo (entre 26 y 39 ciclos). Se puede operar con ellas con total fiabilidad, manteniendo fuera a la `48177`.

### 8.4 Estado del Kit 31 -> [CONFIRMADO Y RESUELTO]
- **Estado verificado:** En `T-KitsAssignment.csv`, el Kit 31 (Upper A, U-F-5-14-F) cuenta con sus sensores originales `48850` (LAr5) y `48849` (LAr14).
- **Resolución:** No requiere ninguna reasignación. Ambos sensores están operativos, calibrados y asignados a dicho kit.

### 8.5 Sensor roto 49316 (Set 30)
- Confirmado como dañado durante la campaña criogénica. Queda marcado en `sensors.yaml` con datos invalidados para que ningún script intente calcular constantes ni asignarlo a kits.

### 8.6 Protocolo post-set
Para cada nuevo set que se ejecute en el criostato:
1. Ejecutar: `python3 scripts/calculate_set_constants.py --set N`
2. Seleccionar los 2 sensores con menor $\sigma_{\text{rep}}$ como sensores *raised* hacia el árbol jerárquico.
3. Documentar en `sensors.yaml` y asignar el resto al inventario activo.
