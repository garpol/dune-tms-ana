# Notas de estudio — Draft ProtoDUNE-HD TMS (Jordi / DUNE, 26 oct 2026)

**Documento archivado localmente (ignorado en Git):** `2026-10-26_ProtoDUNE-HD_TMS_Millikelvin_Temperature_Maps_Draft.pdf` (63 páginas, *Preprint submitted to Nuclear Instruments and Methods A*, 26 de octubre de 2026).  
**Título:** *Millikelvin-Resolved Liquid Argon Temperature Maps in the ProtoDUNE-HD Detector at CERN*.

---

## 1. Resumen ejecutivo

El artículo presenta la operación completa del TMS en ProtoDUNE-HD (NP04, CERN, run 2024) con **161 RTDs** (112 de alta precisión PT102/PT103 y 49 estándar NB-PTCO-032) y analiza tanto la calibración completa de la cadena de medida como los mapas de temperatura en LAr (estabilidad, perfil vertical absoluto, homogeneidad y respuesta a presión, recirculación, electrónica fría, HV y nivel de LAr).

---

## 2. Puntos de impacto directo para nuestro paper de calibración FD (`Calibs FD TMS`)

### A. Cierre de nuestro `% TODO` sobre las 48 resistencias de precisión de $20~\Omega$ (Sec. 4.1.3, p. 22, Fig. 8-der.)
- **Qué dice el draft de Jordi:** las **48 resistencias de precisión** calibradas previamente en el laboratorio de IFIC (las de nuestro `RESIST_SET1–5`, Sec. 2.3) se recalibraron en el CERN conectadas a los mismos canales del *Valencia TGM* con cables cortos.
- **Resultado:** las constantes de laboratorio se transfieren entre la electrónica de IFIC y la del CERN con una desviación estándar de **`1.1 mK`** (Fig. 8-derecha). Al conectarlas al extremo frío de los cables del criostato (con el criostato caliente tras el desmantelamiento), el efecto combinado de cables/conectores/bridas dentro de cada tarjeta es de `2.2 mK` (con `3.6 mK` entre MUX1 y MUX2), mayoritariamente absorbido por los offsets independientes de la corriente.
- **Acción en nuestro paper (`tms_design.tex`):** una vez publicado o citado como *in preparation* / referencia de grupo (confirmar con Jordi/Anselmo), esto cierra perfectamente el `% TODO (V.G.)` de nuestra Sección 2.3.

### B. Hallazgo CRÍTICO sobre transferencia de constantes $\mathrm{LN}_2 \rightarrow \mathrm{LAr}$ (Sec. 4.2, p. 26–28, Figs. 11–12, Tabla 8)
- **Qué midieron:** los 48 sensores del *Valencia TGM* se calibraron 6 veces entre 2018 y 2026, tanto en $\mathrm{LN}_2$ (`IFIC`: 2022, 2023, 2026) como en $\mathrm{LAr}$ (`CERN`: 2018, 2023, 2026):
  - Misma campaña/líquido cercano en el tiempo ($\mathrm{LN}_{2023}-\mathrm{LN}_{2022}$): $\sigma = \mathbf{1.6~mK}$.
  - Tras operar en NP04 ($\mathrm{LN}_{2023}-\mathrm{LN}_{2026}$ y $\mathrm{LAr}_{2023}-\mathrm{LAr}_{2026}$): $\sigma = 3.8\text{–}4.1~\text{mK}$ por deriva de algunos sensores individuales.
  - Diferencia entre $\mathrm{LAr}$ y $\mathrm{LN}_2$ dentro del mismo año (`2023` y `2026`): $\sigma = \mathbf{3.6\text{–}3.7~mK}$.
- **El punto clave (líneas 667–677, p. 27):** la diferencia $(\mathrm{LAr} - \mathrm{LN}_2)$ de cada sensor está **correlacionada con su constante de calibración** ($r = 0.52$ en 2023 y $r = 0.55$ en 2026, **pendiente `0.10`**). Físicamente, si parte de la desviación de un RTD es una desviación **relativa** de resistencia ($\Delta R / R$), su efecto en temperatura escala con $R / (\mathrm{d}R/\mathrm{d}T)$: **`47 K` en $\mathrm{LN}_2$ frente a `58 K` en $\mathrm{LAr}$** (una diferencia del ~20%).
- **Conclusión textual del draft (líneas 675–677):** *"LN$_2$ constants can only be transferred to LAr for sensors with small constants, such as the Valencia TGM sensors, and not for sensors whose constants reach several hundred millikelvin."* (Y en la p. 44, líneas 1135–1137, confirma que los sensores de *inlet* y *PrM*, con constantes de varios cientos de mK, no pudieron transferirse así de $\mathrm{LN}_2$ a $\mathrm{LAr}$.)
- **Por qué es muy importante para nuestro paper:** en nuestros 375 RTDs calibrados en FD-HD, los offsets de fábrica respecto a la curva nominal se dividen en dos grupos (`48xxx` y `54xxx–55xxx`) separados unos **`520 mK`** (span $>800~\text{mK}$, $\mathrm{r.m.s.} = 257~\text{mK}$). Si aplicamos la pendiente `0.10` medida por Jordi, un sensor a $\pm 300~\text{mK}$ de otro podría arrastrar un sesgo sistemático de hasta **tens de mK** al pasar de $77~\text{K}$ ($\mathrm{LN}_2$) a $87.7~\text{K}$ ($\mathrm{LAr}$) si no se parametriza/verifica en $\mathrm{LAr}$ o se corrige la pendiente $R_0$. **Hay que discutir explícitamente con Anselmo y Jordi cómo abordar este punto en la campaña de FD y en el texto del paper.**

### C. Perfiles absolutos para Joaquín / Vigo (Sec. 5.2, p. 38–41, Fig. 19)
- Los perfiles absolutos del *Valencia TGM* (*pumps on* vs. *pumps off*) con corrección de offsets a corriente cero están exactamente en la **Sección 5.2 / Fig. 19 (p. 39)** (y el texto rojo indica todavía puntos en revisión interna por Jordi/Anselmo).
- Son la referencia directa para la petición de Joaquín en la reunión del 17 dic (*perfiles de temperatura absoluta con pumps on y pumps off a cada altura*). Sara lo consultará con Jordi antes de compartir.

### D. Otras cifras y referencias útiles del draft de ProtoDUNE-HD
- **Precisión electrónica de la cadena completa (Sec. 4.4, Fig. 16):** `0.18 mK` en lecturas de 1 min (`0.26 mK / sqrt(2)`) y `0.03 mK` en promedios de 45 min, con las 48 resistencias en los cables del TGM.
- **Offsets independientes de la corriente (Sec. 4.1.4, Figs. 9–10):** hasta `20 mK` en frío probablemente por fuerzas electromotrices termoeléctricas en conectores/crimpados en el gradiente térmico de ~200 K. Recomendación (Sec. 6): incluir runs rutinarios de corriente cero y fuente de alimentación dedicada/aislada.
- **Homogeneidad y dinámica en NP04 (Sec. 5, 7):** en operación normal, el volumen entre el suelo y 1 m bajo la superficie es uniforme dentro de `1.7 mK` ($\sigma$), enfriándose `8–14 mK` en el metro superior cerca de la interfase líquido-gas; la recirculación aporta `~1.5 kW` (`~30 mK/kW`, $\tau \approx 7~\text{h}$).
- **Cables Tempsens y PCBs (Sec. 3.1):** cita nuestros artículos de referencia ya incluidos (`Antonova2026Millikelvin` [5], `Molina2022ProtoDUNETMS` [4/12], `Walkowiak2000`, `IEC60751`).
