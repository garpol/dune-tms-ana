# Reunión Vigo–Valencia (17 de diciembre de 2026) — Notas, resumen de slides y plan de acción

**Participantes:** Equipo IFIC/Valencia (Anselmo, Sara, Vicky) y Universidade de Vigo (Alejandro Bellón, Joaquín y equipo).  
**Documentos originales archivados localmente (ignorados en Git):**
- Slides de Alejandro (17 dic 2026): `2026-12-17_Vigo_Simulaciones_CFD_Calibrado.pdf` (o `.pptx`)
- Notas originales de reunión: `2026-12-17_Reunion_Vigo_Valencia_Notas.pdf`
- Próxima reunión: **pre-agendada viernes 8 de enero a las 12:00** (si no hay avances relevantes, se aplaza al **15 de enero**).

---

## 1. Resumen de decisiones tomadas en la reunión

1. **Integración en el paper (Sección 5):** las simulaciones CFD de la cápsula de calibración no irán como un capítulo desconectado aparte, sino integradas en la **Sección 5** del manuscrito (`Calibs FD TMS (Vlc-Vigo)`), posiblemente articulando cómo las simulaciones validan e informan la optimización del setup de calibración.
2. **Selección de figuras (artículo vs. material suplementario):** en el cuerpo principal del artículo se incluirá **una figura representativa de cada tipo**; las series completas, mapas adicionales y vídeos de evolución temporal se derivarán a **Material Suplementario en Elsevier / NIMA** (enlace online).
   - *Nota verificada sobre Elsevier / NIMA:* Elsevier soporta ficheros multimedia y vídeos (`.mp4` recomendado, además de `.pdf`/imágenes/tablas) como Material Suplementario asociado al artículo online en ScienceDirect.
3. **Metodología de comparación de repetibilidad con los datos:** para comparar de forma justa con la Fig. 8 del paper ($\sigma_{\mathrm{rep},ij}$ vs. distancia angular $d$), **se debe inyectar primero el ruido electrónico real** ($0.29/\sqrt{2}~\text{mK} \approx 0.20~\text{mK}$ por canal) en cada serie temporal simulada antes de calcular la RMS/repetibilidad entre simulaciones (curva amarilla / método `d` de Alejandro).

---

## 2. Resumen técnico de las slides de Alejandro (17 dic 2026)

| Slide / Figura propuesta | Qué muestra | Resultado numérico / comparación con datos (`Set 59`) | Comentario / punto a revisar |
| :--- | :--- | :--- | :--- |
| **Slide 2 — Fig. 2: Fluctuación intra-run** | RMS de $T_i(t)-T_{\mathrm{ref}}(t)$ en 20 min vs. posición relativa $k$ (izq.) y media sobre las 12 referencias vs. distancia $d$ (der.) | `Set 59` (4 runs): `0.39–0.60 mK` a $180^\circ$. **Run A ($h = 10/2~\mathrm{W/m^2K}$) = `0.56 mK`** y **D7 (capa 7 mm) = `0.46 mK`** caen de lleno dentro de la banda del `Set 59`. `C` = `0.98 mK`, `B` = `1.23 mK`. Ruido electrónico = `0.29 mK` por pareja. | **Excelente encaje cuantitativo.** Comparación directa 1 a 1 con nuestra Fig. 6 (`crown_intrarun_v_profile`). |
| **Slide 3 — Fig. 3: Mapas espaciotemporales de la corona** | Anomalía de cada canal respecto a la media (20 min, media móvil 30 s, escala $\pm 0.6~\text{mK}$) | Tanto en `Set 59` (Runs 2 y 5) como en CFD (`A` y `C`) aparecen bandas térmicas que duran varios minutos y rotan o se invierten por la corona. `A` coincide en amplitud; `C` satura la escala. | Confirma cualitativamente y en escala de amplitudes la rotación/oscilación azimutal observada en los datos reales. |
| **Slide 4 — Comprobación: Repetibilidad entre runs** | Comparación con Fig. 8 (`distance_error_crown`: `0.82–0.83 mK` a $30^\circ$ → `1.33 mK` a $180^\circ$) | CFD (con ruido en la serie): **`0.21–0.40 mK`** a $30^\circ$ y **`0.84–1.06 mK`** a $180^\circ$. Queda por debajo de la medida experimental en todas las distancias. | *(Nota: la imagen de la gráfica faltaba/salió en blanco en el PDF exportado; pedir a Alejandro que la revise).* Ver interpretación física en Sec. 3. |
| **Slide 5 — Fig. 1: Corrientes en el plano de la cápsula** | Campo de velocidad $|v|$ y offset $T_i - T_{\mathrm{medio}}$ en el plano de los sensores (`D7_2`, $t=100, 400, 800, 1200~\text{s}$) | Flujo débil ($\le 0.2~\text{mm/s}$ a 100 s; franjas $> 0.3~\text{mm/s}$ desde 800 s; flujo descendente hasta `0.28 mm/s`). Pendiente generar la misma figura para **Run A**. | Ideal como figura explicativa de la física interna en la Sección 5 (y los distintos tiempos/runs en material suplementario). |
| **Slide 6 — Fig. 4: Velocidad en plano vertical ($x=0$)** | Campo de velocidades $|v_{yz}|$ en los anulares concéntricos (`D7_2`, $0\text{–}23~\text{mm/s}$) | El fluido circula rápido por los volúmenes anulares exteriores (`~23 mm/s`) y queda mucho más quieto dentro de la cápsula gracias a las barreras concéntricas. | Justifica físicamente por qué el diseño de contenedores anidados atenúa ~2 órdenes de magnitud la convección. |
| **Slide 7 — Fig. 5: Temperatura en plano vertical ($x=0$)** | Campo de temperatura absoluta ($77.35\text{–}77.70~\text{K}$) | El calor entra por paredes y fondo externos; se observa una capa externa pegada al vaso ~`200 mK` más caliente (posible ebullición no modelada). | Explicación muy visual del aislamiento térmico y de las limitaciones del modelo térmico puro en la pared externa. |

---

## 3. Lectura física clave sobre la Slide 4 (para el paper)

Que la CFD quede por debajo de la repetibilidad medida entre runs (`0.21–0.40` vs. `0.83 mK` a $30^\circ$, y `0.84–1.06` vs. `1.33 mK` a $180^\circ$) **no es un fallo del modelo, sino un resultado físico muy coherente**:

- **Crecimiento angular (término convectivo del baño):** en los datos reales, el crecimiento en cuadratura entre vecinos ($30^\circ$) y opuestos ($180^\circ$) es:
  $$\sqrt{1.33^2 - 0.83^2} \approx 1.04~\text{mK}.$$
  En la CFD (tomando el rango `0.84–1.06 mK` con ruido `~0.30 mK` a $30^\circ$), el crecimiento en cuadratura es:
  $$\sqrt{0.95^2 - 0.30^2} \approx 0.90~\text{mK} \quad (\text{o } \sqrt{1.00^2 - 0.30^2} \approx 0.95~\text{mK}).$$
  **La parte dependiente de la distancia concuerda notablemente bien.**
- **Suelo constante independiente de la distancia:** los datos tienen un suelo adicional casi constante en torno a $\sqrt{0.83^2 - 0.30^2} \approx 0.77~\text{mK}$ (`~0.75–0.85 mK`) ya a $d=1$ ($30^\circ$). Es exactamente lo que esperamos en ciclos reales de inmersión por efectos no incluidos en una simulación puramente térmica de baño:
  - histéresis de los RTDs tras calentamiento/enfriamiento (`77 K ↔ 255 K`),
  - micro-tensiones mecánicas en el montaje/conectores IDC-4 y contacto térmico PCB–baño entre inmersiones,
  - variaciones barométricas de presión atmosférica entre runs (saturación de $\mathrm{LN}_2$) y pequeñas diferencias en la altura de llenado.

Esto convierte la comparación en un argumento sólido para el artículo: la CFD reproduce la **componente espacial convectiva** (`~0.9–1.0 mK` entre extremos de la corona), mientras que la diferencia constante (`~0.8 mK`) acota las **contribuciones mecánicas/térmicas de re-inmersión** de cada sensor.

---

## 4. Otros temas tratados en la reunión (contexto de grupo)

- **Fibras con recubrimiento de PIC / poliamida:** bloqueo temporal pendiente de confirmación exacta de composición por parte del proveedor antes de cerrar el ajuste/interpretación en ese plot.
- **Experimento de contracción del criostato en IFIC:** montaje preparado con fibra entre tapa y base; se testeará después de Navidad.
- **Simulaciones de Protobium (Joaquín):** ajustando modelo 2D (retraso puntual por fuente de alimentación quemada en PC). Joaquín necesita **perfiles de temperatura absoluta con *pumps on* y *pumps off* a cada altura**. **Sara** consultará con **Jordi** si se pueden compartir los datos/gráficas de **Fig. 19** del draft de ProtoDUNE-HD (26 oct 2026) con los colaboradores de DRE.

---

## 5. Plan de acción (antes y después de Navidad)

### Hasta Navidad (sin prisas)
1. **[Alejandro — acción principal]** Redactar en Overleaf la descripción de las simulaciones en la **Sección 5** e incorporar al menos una figura representativa de cada tipo (generando también la versión `Run A` del mapa horizontal y corrigiendo el gráfico ausente de la Slide 4).
2. **[Vicky]** Mandar un correo breve a Alejandro (opcional, muy útil antes del parón) comentándole:
   - qué buena pinta tienen las Figs. 2 y 3 (encaje de `Run A` y `D7` con `Set 59`),
   - el detalle de que el gráfico de la Slide 4 salió en blanco en el PDF y la lectura física de la descomposición en cuadratura,
   - la confirmación de que **Elsevier/NIMA acepta Material Suplementario** (vídeos `.mp4` y figuras extra online),
   - acordar qué figuras concretas deja él como principales en Overleaf para luego pulir la narrativa conjunta.
3. **[Sara / Jordi]** Consultar con Jordi sobre compartir los perfiles absolutos de temperatura vertical (*pumps on* / *pumps off*, Sec. 5.2 / Fig. 19 del draft PD-HD) para Joaquín.

### Después de Navidad (semana del 4 al 8/15 de enero)
1. **[Vicky / Sara]** Revisar y depurar en Overleaf la **Sección 5** una vez Alejandro haya subido texto y figuras, unificando notación ($\sigma_{\mathrm{intra}}$, $\sigma_{\mathrm{rep}}$, escala $\mathrm{mK}$, nomenclatura de sensores) con la Sección 3–4 y ajustando la estructura si conviene añadir una subsección sobre validación/optimización del setup.
2. **[Vicky / Anselmo]** Resolver los `% TODO` experimentales restantes (autoría/orden final con Vigo, cita pública del requisito `5 mK`, confirmación con Lake Shore sobre los dos lotes de offset `48xxx` vs `54xxx–55xxx`, y evaluación de la transferencia $\mathrm{LN}_2 \to \mathrm{LAr}$ identificada en el draft de Jordi).
3. **Reunión de seguimiento:** viernes **8 de enero a las 12:00** (o **15 de enero** si falta material tras las fiestas).
