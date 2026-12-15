# RadarAlertas.com — Discovery & Brainstorming Profundo (Iteración 2 · Metodología BMAD)

**Rol:** Senior Product Manager & Estratega PropTech / LegalTech (Mercado Español)  
**Fecha:** 15 de diciembre de 2026  
**Objetivo del documento:** Definir la visión de producto de segunda generación, los *moats* defendibles y el motor de monetización B2C/B2B de **RadarAlertas.com** para que los agentes BMAD (Architect, PM, UX, Dev) trabajen sobre épicas de alto impacto real y descarten mejoras cosméticas.

---

## 0. Auditoría Técnica del Punto de Partida y Contexto de Mercado (España 2026)

### 0.1 Diagnóstico real del repositorio actual (`c:\Ideas\radar-alertas`)
Antes de proponer nada, se ha auditado el código productivo actual para apoyar cada iniciativa en los activos ya existentes y atacar sus cuellos de botella reales:

| Módulo auditado | Qué hace bien hoy | Limitación estructural que bloquea el siguiente nivel |
| :--- | :--- | :--- |
| `src/extractores/boe_pdf_auditor.py` | Descarga hasta 3 PDFs públicos (`ver=1`/`ver=3`) y aplica regex con `pypdf` (máx. 8 págs.) detectando indivisos, CRU, m² y menciones literales. | **Ciego a PDFs escaneados** (gran parte de las Certificaciones de Cargas de Juzgados son imagen sin capa de texto). **No reconstruye el orden cronológico de asientos** (qué carga ejecuta, cuáles son anteriores subsistentes y cuáles posteriores cancelables Art. 674 LEC) ni lee oficios bancarios de saldo vivo (Art. 657 LEC). |
| `src/extractores/boe_inmuebles.py` | Extrae pestañas `ver=1` y `ver=3`, `referencia_catastral`, `idufir`, `cantidad_reclamada`, `deposito`, `situacion_posesoria` y calcula un score básico. | **Valoración ingenua:** asume `alquiler = valor_referencia * 0.065 / 12` y `precio_salida = valor_referencia * 0.30` si no hay puja mínima. **No consulta la API pública de Catastro (`Consulta_DNPRC`)** ni el **Valor de Referencia Catastral (base mínima real del ITP desde Ley 11/2021)** ni testigos de `€/m²` por código postal. |
| `src/extractores/boe_vehiculos.py` | Extrae `BIEN.TIPO = 'V'` del BOE, marca/modelo, matrícula y depósito. | No cruza **Tablas Oficiales de Hacienda (Orden HFP de valores venales por marca/modelo/año)** ni VIN/matrícula para calcular valor real de mercado, depreciación e ITP vehicular exacto. |
| `src/telegram_bot/database.py` | SQLite local (`data/radar_usuarios.db`) con 7 tablas planas (`usuarios`, `alertas_enviadas`, `visitas_web`, `referidos`, `pagos_stripe`, `cuentas_pro`, `alertas_web`). | **Disco efímero en Render y sin almacén histórico de activos:** `cerradas_recientes.json` solo conserva 12 cierres. No existe tabla relacional de `subastas`, `cargas`, `cierres_historicos`, `watchlists`, `creditos_ia` ni `leads_b2b`. |
| `src/telegram_bot/bot_cloud.py` & `docs/assets/dossier-engine.js` | API `aiohttp` en Render (`/api/auditar`, `/api/alertas`, `/api/favoritos`, `/webhook/stripe`) + bot Telegram 24/7 + dossier HTML/jsPDF cliente. | El dossier es descriptivo (copia campos del BOE), **no prescriptivo** (no modela escenarios de puja secreta, sensibilidad financiera ni salida *flip* vs. *alquiler*). *(Nota técnica detectada en auditoría: las nuevas landings `/empleo`, `/licitaciones`, `/ayudas` apuntaban a `/api/alerta-web` en lugar de `/api/alertas` — fácil de unificar).* |

### 0.2 Cambio estructural en el mercado español (Ventana de oportunidad 2025–2026)
La entrada en vigor de la **LO 1/2025 de Eficiencia del Servicio Público de Justicia (3 de abril de 2025)** ha roto las reglas históricas de las subastas judiciales en España y provoca que hoy **convivan dos regímenes opuestos en el mismo Portal del BOE**:
- **Ejecuciones anteriores al 3/04/2025:** depósito `5%`, pujas públicas visibles, prórrogas de 1 hora, `40 días` hábiles para consignar el resto.
- **Ejecuciones iniciadas desde el 3/04/2025:** depósito **`20%`** (inmuebles) / **`10%`** (muebles), **pujas secretas (a ciegas)** sin ver ofertas rivales, cierre **improrrogable** y solo **`20 días`** para pagar el remate.

**Por qué esto es una oportunidad histórica para RadarAlertas:**
- Los agregadores legacy (**AlertaSubastas / Subastaplus**) siguen comportándose como meros "directorios con alertas por email".
- Los referentes educativos (**Subastanomics / Tristán el Subastero**) monetizan con formación cerrada y consultorías manuales (`150 € + IVA`), no con software escalable de análisis cuantitativo.
- Las plataformas concursales (**Escrapalia, Activos Concursales, Subastas Procuradores, Gobid**) y los **servicers distressed** (Aliseda, Hipoges, Solvia) fragmentan el inventario en más de 15 silos distintos.
- Con las **pujas secretas de la LO 1/2025**, el inversor **ya no puede tantear al mercado pujando de 100 € en 100 € al cierre**: o dispone de una **auditoría exacta de cargas, fiscalidad real y techo máximo rentable antes de pujar**, o sobrepaga decenas de miles de euros. **RadarAlertas debe evolucionar de "agregador de avisos" a "Bloomberg / Copiloto Jurídico-Financiero de Activos Distressed en España".**

---

## BLOQUE 1: Fricciones reales del comprador y cómo resolverlas con IA y Datos

### 1.1 Motor Híbrido OCR + LLM de Grafo Cronológico de Cargas (Art. 674 y 657 LEC)
* **Problema concreto que resuelve:** El 80% de los sustos catastróficos en subastas ocurre porque el comprador no sabe distinguir en la *Certificación de Dominio y Cargas* qué hipotecas o embargos son **anteriores** a la carga ejecutada (y por tanto **hereda y paga de su bolsillo**) frente a los **posteriores** (que se cancelan gratis por Art. 674 LEC). Además, una gran proporción de certificaciones registrales subidas por los Juzgados son PDFs escaneados donde `pypdf` devuelve texto vacío, y el capital pendiente real suele aparecer en un oficio bancario posterior (Art. 657 LEC) enterrado en el expediente.
* **Solución funcional y técnica:** Evolucionar `src/extractores/boe_pdf_auditor.py` de un extractor regex plano a un **pipeline de 3 etapas bajo demanda** (ejecutado en Render vía `/api/auditar` y cacheado en PostgreSQL por `id_subasta` para no pagar dos veces por el mismo PDF):
  1. **Extracción híbrida:** si `pypdf` devuelve `< 120` caracteres por página, activar fallback OCR ligero (`pymupdf` + Gemini Flash Vision / PaddleOCR).
  2. **Parsing estructurado con LLM (JSON Schema estricto):** enviar el texto completo de la Certificación + Edicto para extraer un **árbol ordenado cronológicamente de asientos**: `[inscripción/letra, fecha, acreedor, principal_inicial, saldo_oficio_657, relacion_con_ejecucion: ANTERIOR_SUBSISTENTE | CARGA_EJECUTADA | POSTERIOR_CANCELABLE]`.
  3. **Salida visual en `dossier-engine.js`:** renderizar una **Línea Temporal de Cargas** con semáforo rojo/verde y una cifra clara: **`Carga Heredada Estimada: X €`** (con citas literales verificables de la página exacta del PDF para blindaje legal).
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 4/5** — Es el mayor dolor real del comprador y el diferenciador #1 que ningún competidor español tiene automatizado con precisión cronológica; justifica tanto el Pay-per-Audit (`3,90 €` / Pack 5 `12,90 €`) como la suscripción PRO (`14,90 €/mes`).

---

### 1.2 Calculadora de Coste Oculto Total (Trampa del Valor de Referencia Catastral + Plusvalía + Afección Real IBI/Comunidad)
* **Problema concreto que resuelve:** Incluso cuando un inversor calcula bien el precio de remate, suele comerse **3 costes ocultos que destrozan su margen**:
  1. **La trampa fiscal de la Ley 11/2021:** en España, el ITP no se paga sobre el precio de adjudicación si el **Valor de Referencia Catastral (VRC)** es superior — si compras un piso de 180.000 € VRC por 95.000 € en subasta en Cataluña/Valencia (`10%` ITP), Hacienda te liquida **`18.000 €` de ITP, no `9.500 €`** (casi un 19% efectivo sobre tu compra).
  2. **Afección real de IBI (últimos 4 años) y Comunidad de Propietarios (año en curso + 3 años anteriores, Art. 9.1.e LPH).**
  3. **Plusvalía Municipal (IIVTNU)** y gastos de inscripción/mandamiento de cancelación.
* **Solución funcional y técnica:**
  1. En `src/extractores/boe_inmuebles.py`, aprovechar la `referencia_catastral` que ya capturamos para consultar la API pública gratuita de la Sede del Catastro (`OVCCallejero / Consulta_DNPRC`) y extraer **superficie construida exacta, año de construcción, uso y coeficiente de participación**.
  2. Incorporar una tabla parametrizada por municipio/CCAA en el motor financiero (`docs/assets/dossier-engine.js`) que estime: (a) ITP real sobre `max(puja, VRC_estimado)` permitiendo al usuario pegar el VRC exacto desde el enlace directo de Catastro en 1 clic; (b) provisión automática de IBI (0,4%–1,1% según municipio × 4 años) y Comunidad (según m² × 42 meses); (c) Plusvalía estimada (método objetivo vs. real) y costes de Registro/gestoría.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 2/5** — Muy bajo esfuerzo técnico sobre el código ya existente, pero transmite un nivel de rigor pericial inmediato frente a calculadoras simples de ITP de la competencia.

---

### 1.3 Motor de Valoración Real de Mercado (AVM Propio para Inmuebles y Vehículos)
* **Problema concreto que resuelve:** El llamado *"Valor de Subasta / Tasación"* del BOE está gravemente distorsionado: muchas hipotecas ejecutadas hoy se tasaron en el pico de **2006–2008** (infladas un 30–50% sobre el valor real actual) o en zonas despobladas sin liquidez. Mostrar "-70% de descuento" sobre una tasación irreal hace perder credibilidad ante inversores serios. En vehículos pasa lo mismo: el valor de tasación judicial suele estar obsoleto frente al mercado de ocasión.
* **Solución funcional y técnica:**
  1. **Inmuebles:** Sustituir el cálculo plano de `boe_inmuebles.py` (`valor_referencia * 0.065 / 12`) por una base de datos trimestral gratuita de **`€/m²` venta y alquiler por código postal / distrito** cruzando los datasets abiertos del **Ministerio de Vivienda (MIVAU)**, **Colegio de Registradores / Notariado (PENotariado)** y el **Índice de Precios de Referencia de Alquiler (SERPAVI)**. Al multiplicar `m² reales de Catastro × €/m² de su CP × factor de estado/antigüedad`, obtenemos una **Horquilla de Valor de Mercado Real (Conservador / Medio / Reformado)** y un **Descuento Real vs. Mercado** (no solo vs. BOE).
  2. **Vehículos:** Cargar en nuestra BD las **Tablas Oficiales de Precios Medios de Vehículos Usados de Hacienda (Orden HFP anual, 100% públicas)** + coeficientes de depreciación por años de matriculación, cruzándolas en `boe_vehiculos.py` con marca/modelo/año para calcular **Valor Venal Oficial, ITP exacto por CCAA y horquilla de reventa**.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 3/5** — Transforma el catálogo entero de "anuncios con descuentos ficticios" en un screener financiero fiable donde los filtros por descuento real sí sirven para tomar decisiones de compra.

---

### 1.4 Índice Predictivo de Riesgo Posesorio y Coste Financiero de Desalojo (Art. 675 LEC)
* **Problema concreto que resuelve:** Dos pisos idénticos al mismo precio pueden tener rentabilidades completamente opuestas según quién viva dentro: un piso vacío se revende en 4 meses; uno ocupado por el ejecutado con informe de vulnerabilidad en un juzgado saturado puede tardar 14–22 meses en recuperarse, comiéndose costes de abogado, comunidad, IBI y lucro cesante.
* **Solución funcional y técnica:** Ampliar el clasificador posesorio de `boe_inmuebles.py` y `boe_pdf_auditor.py` en un **Modelo de Scoring Posesorio (`0–100`)** que cruza 5 variables ya presentes (o extraíbles del PDF):
  1. `vivienda_habitual` (`Sí/No`, ya extraído en `boe_inmuebles.py` línea 159 — clave para moratorias y vulnerabilidad).
  2. Tipo de ocupante detectado en edicto/PDF (`Desocupado`, `Ejecutado`, `Arrendatario con contrato anterior/posterior`, `Tercero sin título`, `No consta`).
  3. Naturaleza del ejecutante (`Gran tenedor / Fondo / Banco` vs. `Particular / Comunidad / Hacienda` — afecta directamente a los requisitos de conciliación y vulnerabilidad).
  4. **Congestión judicial por partido judicial** (dataset público anual del **CGPJ — Tiempos medios de resolución por provincia/juzgado**).
  5. Salida financiera directa: estima **Meses hasta posesión** (ej. `2–4 m` vs. `10–18 m`) y traduce ese retraso a **€ de coste de tenencia y coste de oportunidad** dentro del ROI.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 3/5** — Resuelve el miedo psicológico #1 del comprador minorista y da al inversor profesional exactamente la métrica de plazo que mete en su Excel antes de pujar.

---

### 1.5 Calculadora Inversa de Puja Máxima Rentable (Adaptada a Régimen Pre-2025 vs. LO 1/2025)
* **Problema concreto que resuelve:** Con la reforma **LO 1/2025** (pujas secretas y depósito del `20%`), la pregunta del inversor ya no es *"¿cuánto vale esto?"*, sino **"¿cuál es el número EXACTO que debo teclear en mi puja secreta para ganar al menos un 20% neto en flip o un 8% neto en alquiler sin equivocarme?"**.
* **Solución funcional y técnica:**
  1. **Detector automático de régimen legal** en `boe_inmuebles.py` / `boe_pdf_auditor.py`: leer el año del procedimiento judicial (`Ejecución XXX/2025` o fecha de decreto) y el `%` de depósito real (`5%` vs. `20%` inmuebles / `10%` muebles) para etiquetar cada ficha claramente como **`Régimen Pre-2025 (Puja pública · 5%)`** o **`Régimen LO 1/2025 (Puja secreta · 20% · 20 días pago)`**.
  2. **Motor inverso interactivo en `dossier-engine.js`:** el usuario selecciona su estrategia (**Flipping / Reforma y Venta** o **Buy-to-Rent / Alquiler**), introduce su **ROI/TIR objetivo** y presupuesto de reforma, y el motor despeja automáticamente:
     $$\text{Puja Máxima} = \frac{\text{Valor Venta Estimado} \times (1 - \text{Margen Objetivo}) - \text{Cargas Anteriores} - \text{Reforma} - \text{Costes Posesión} - \text{IBI/Com.} - \text{ITP}_{VRC}}{1 + \text{Gastos Variables}}$$
     Mostrando además el **capital total requerido en mano** (depósito `20%` + resto en `20 días` + impuestos) y si la puja resultante supera los umbrales legales del Art. 670 LEC (`50%` / `70%` / `Cantidad Reclamada`).
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 2/5** — Extrema utilidad inmediata con bajo coste de desarrollo; convierte cada visita al dossier en una sesión interactiva de 5–10 minutos y diferencia radicalmente a RadarAlertas en el nuevo marco LO 1/2025.

---

## BLOQUE 2: Nuevas verticales de datos públicos de alto valor (más allá del BOE)

> **Principio estratégico:** Hoy `subastas.boe.es` es el canal más saturado de postores. El verdadero *alpha* (margen superior por menor competencia) está en **unificar en un único buscador y motor de auditoría las fuentes públicas y concursales fragmentadas** que el inversor medio no tiene tiempo de vigilar a mano.

### 2.1 Subastas de la Seguridad Social (TGSS — `seg-social.es`)
* **Problema concreto que resuelve:** La Tesorería General de la Seguridad Social subasta cada semana viviendas, locales, naves, fincas rústicas, turismos y furgonetas embargados en su **propio portal independiente** (fuera del BOE). Al requerir puja en sobre cerrado o presencial/telemática específica y tener una web arcaica, **tienen entre un 40% y un 70% menos postores** que el BOE, generando adjudicaciones a precios mucho más bajos.
* **Solución funcional y técnica:** Crear `src/extractores/tgss_subastas.py` (conectado a `actualizar_catalogo_web.py` y al esquema normalizado de inmuebles/vehículos) que parsee el buscador público de `seg-social.es` por provincia y tipo de bien, extraiga dirección/matrícula, **tipo de enajenación**, **cargas preferentes ya declaradas explícitamente por la TGSS** (¡gran ventaja: la TGSS suele publicar la cifra de cargas preferentes directamente en la ficha!), fecha/hora del acto y PDF de condiciones, integrándolo en el mismo catálogo y mapa de `/` con badge **`🏛️ Seguridad Social (TGSS)`**.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 2/5** — Fuente 100% oficial, datos más limpios en cargas que muchos juzgados y altísimo valor percibido porque el inversor ve oportunidades que NO están en el BOE.

---

### 2.2 Adjudicaciones Directas de la AEAT (Hacienda post-subasta desierta) + Decomisos ORGA / PNSD / Aduanas
* **Problema concreto que resuelve:** Cuando una subasta de Hacienda queda desierta (o con pujas insuficientes), la AEAT abre una fase de **Enajenación / Adjudicación Directa** (oferta en sobre o telemática donde a menudo no existe tipo mínimo rígido y se aceptan ofertas agresivas). Paralelamente, la **ORGA (Oficina de Recuperación y Gestión de Activos)**, el **Plan Nacional sobre Drogas (PNSD)** y **Aduanas** subastan vehículos de gama alta, embarcaciones, relojes y propiedades decomisadas libres de cargas previas en la mayoría de lotes.
* **Solución funcional y técnica:**
  1. Ampliar el scraper del BOE/AEAT (`src/extractores/aeat_directas.py`) para detectar: (a) subastas `SUB-AT-*` finalizadas sin postor o con adjudicación directa abierta; (b) anuncios de enajenación directa y subastas de **Aduanas / Delegaciones de Economía y Hacienda** publicados en BOE Sección 5B y sede AEAT.
  2. Crear un filtro estrella en la web y en alertas VIP: **`🔥 Sin competencia / Adjudicación Directa & Decomisos`**.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 3/5** — Activos de enorme gancho viral (coches premium decomisados, adjudicaciones directas sin mínimo) que disparan tanto el tráfico orgánico como la conversión a PRO.

---

### 2.3 Meta-Agregador Unificado de Liquidaciones Concursales (Concursos de Acreedores)
* **Problema concreto que resuelve:** Con el repunte de liquidaciones empresariales en España, miles de activos de altísimo valor (naves industriales, solares, promociones a medio terminar, locales comerciales, flotas enteras de vehículos y maquinaria) se liquidan **fuera del BOE**, dispersos en el **Registro Público Concursal (`publicidadconcursal.es`)** y en más de 10 **entidades especializadas** (*Escrapalia, Activos Concursales, Subastas Procuradores, Gobid, International Auction Group, Eactivos, Surus*). Además, las ventas concursales suelen ser **más rápidas, visitables y con cancelación limpia de cargas en fase de liquidación (TRLC)**.
* **Solución funcional y técnica:** Desarrollar una capa de conectores ligeros (`src/extractores/concursales/`) con un conector base normalizado hacia nuestro esquema de activos (`tipo`, `subtipo`, `precio_salida`, `tasacion`, `provincia`, `cierre_iso`, `origen: CONCURSAL`, `comision_entidad_pct` — dato clave que muchos inversores olvidan sumar, normalmente `3%–5% + IVA`). Empezar por **Registro Público Concursal + 3 mayores portales especializados** (con enlace directo al lote original, actuando como el *"Skyscanner / Idealista de Activos Concursales en España"*).
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 4/5** — Abre de golpe el segmento de inversores patrimoniales, promotores y empresas industriales (tickets mucho más altos y gran potencial de acuerdos B2B/afiliación directa con las entidades especializadas).

---

### 2.4 Subastas Notariales y Patrimonio Público "Limpio" (SEGIPSA, INVIED Defensa, ADIF, Patrimonio CCAA y Ayuntamientos)
* **Problema concreto que resuelve:** Una enorme masa de compradores particulares (familias y pequeños ahorradores) descarta las subastas judiciales por pánico a **okupas, cargas ocultas o no poder visitar el inmueble**. Sin embargo, organismos públicos como **INVIED (Ministerio de Defensa)**, **SEGIPSA (Patrimonio del Estado)**, **ADIF**, **Correos**, Comunidades Autónomas y Ayuntamientos subastan periódicamente **viviendas vacías, locales, garajes y parcelas 100% libres de cargas y visitables**, igual que las **subastas notariales** (`SUB-NV`/`SUB-NE`).
* **Solución funcional y técnica:**
  1. En `boe_inmuebles.py`, capturar explícitamente el origen `SUBASTA.ORIGEN` (separando Judicial vs. Notarial vs. Administrativa) y añadir un extractor mensual ligero (`src/extractores/patrimonio_publico.py`) sobre los portales abiertos de **SEGIPSA, INVIED y BOE Sección 5B ("subasta pública enajenación inmueble")**.
  2. Crear un sello y landing SEO de máxima conversión para público conservador: **`🛡️ Subastas Limpias (Visitables · Libres de Cargas y Okupas)`**.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 3/5** — Expande el TAM (mercado direccionable) del inversor agresivo al comprador final tradicional, multiplicando tráfico SEO de altísima intención.

---

### 2.5 Vertical Profesional de Vehículos: Flotas, Embargos Multi-Fuente y Ficha Mecánico-Fiscal Automática
* **Problema concreto que resuelve:** Los compraventas profesionales y particulares que buscan coches embargados en `boe_vehiculos.py` se enfrentan a 3 problemas: inventario pequeño si solo miran el BOE (~35 coches), ausencia de valoración real y miedo a embargos/reservas de dominio o falta de llaves.
* **Solución funcional y técnica:**
  1. Unificar vehículos de **BOE + TGSS + Escrapalia/ORGA/PNSD + Subastas de Flotas Municipales** (pasando de ~35 a **200–400 vehículos activos** en España).
  2. Enriquecer cada vehículo automáticamente en `boe_vehiculos.py` con: **extracción de matrícula/bastidor (VIN)**, cruce con **Tablas Orden HFP** (valor venal + ITP exacto), **distintivo ambiental DGT estimado por combustible/año**, detección regex en el edicto de *"dispone de llaves / documentación / depositario"* y enlaces 1-clic a **Informe DGT + CarVertical (afiliación) + comparador Coches.net filtrado por marca/modelo/año**.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 2/5** — Reutiliza `boe_vehiculos.py` directamente, multiplica por 5–10× el inventario de coches y dispara ingresos inmediatos por afiliación automotriz + planes PRO para compraventas.

---

## BLOQUE 3: Funcionalidades diferenciales y efectos red (Moat)

> **Prerrequisito arquitectónico compartido (P0):** Migrar `src/telegram_bot/database.py` de SQLite local en disco efímero de Render a **PostgreSQL gestionado (Neon / Supabase Free/Pro Tier)** manteniendo exactamente la misma interfaz Python. Sin base de datos persistente relacional, no se puede construir ni el histórico de cierres, ni la Watchlist con alertas de cambio, ni la economía de créditos/leads.

### 3.1 Observatorio Histórico de Precios Reales de Adjudicación (Data Moat Irreplicable)
* **Problema concreto que resuelve:** Bajo el régimen de **pujas secretas (LO 1/2025)**, el dato más valioso de toda España es saber **a qué porcentaje del valor de subasta se adjudicaron realmente los últimos 50 pisos en Madrid Centro, Valencia o Málaga** (y cuántos quedaron desiertos). Hoy esa información desaparece del radar en cuanto cierra la subasta (`cerradas_recientes.json` solo guarda 12 registros y no registra la mejor postura final).
* **Solución funcional y técnica:**
  1. Crear una tabla `historico_cierres` en PostgreSQL que almacene **todas las subastas que pasan de estado `EJ` (en celebración) a `CL` (concluida)**, leyendo automáticamente la pestaña de **Pujas (`ver=5`) y el Certificado de Cierre público del BOE** tras la conclusión para registrar: `mejor_postura_final`, `pct_sobre_tasacion`, `quedo_desierta (bool)`, `regimen_lo_2025 (bool)`, `provincia`, `codigo_postal`, `subtipo`, `situacion_posesoria`.
  2. Mostrar en cada ficha activa un bloque propietario: **`📊 Benchmark Histórico en CP 280XX: los pisos libres cerraron de media al 64% de tasación (14 subastas últimos 6 meses); 21% quedaron desiertas`**.
  3. Crear páginas SEO públicas del **"Índice RadarAlertas de Precios de Subasta en España"** (atrae backlinks orgánicos de prensa económica y blogs inmobiliarios).
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 3/5** — **Moat puro y acumulativo:** cuanto antes empieces a capturar cada cierre diario en PostgreSQL, más imposible será para cualquier competidor nuevo replicar tu histórico de 12–36 meses.

---

### 3.2 Simulador Interactivo de Estrategia de Puja LEC (Umbrales 50% / 70% / Puja Secreta / Cesión de Remate)
* **Problema concreto que resuelve:** Los artículos **670 y 671 de la LEC** son un laberinto para el postor: si pujas `69%` pasa una cosa (el ejecutado tiene 10 días para traer a un tercero); si pujas `70%` ganas directo; si pujas `< 50%` pero cubres la `cantidad_reclamada` + costas puedes ganar igual; si es vivienda habitual del deudor el banco puede adjudicársela al `70%` si queda desierta. Un error de 1.000 € en la puja puede costarte perder un chollo o quedar atrapado meses.
* **Solución funcional y técnica:** Construir un componente interactivo en `dossier-engine.js` (y standalone en `/simulador-puja` como herramienta viral SEO) con un **slider de puja en euros** conectado a los datos reales del expediente (`valor_subasta`, `cantidad_reclamada`, `vivienda_habitual`, `regimen_lo_2025`):
  - Al mover el slider, muestra en tiempo real la **zona legal en la que cae tu puja**:
    - 🟢 **Aprobación directa (≥ 70%)**
    - 🟡 **Zona de traslado al ejecutado (50%–69,9% o cubre deuda):** explica el plazo exacto de 10 días y probabilidad de mejora.
    - 🔴 **Zona de riesgo de rechazo (< 50% sin cubrir deuda)** o **oportunidad de Cesión de Remate posterior con el banco**.
  - Incluye el cálculo de **coste de inmovilización del depósito** (`5%` vs. `20%` LO 1/2025) y la casilla de **reserva de postura** con advertencia de liquidez.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 2/5** — 100% frontend sobre datos que ya capturamos (`valor_subasta`, `cantidad_reclamada`, `vivienda_habitual`). Enganche brutal, compartible en redes/foros y cero coste de servidor.

---

### 3.3 Watchlist Inteligente + Alertas "Sniper" Multi-Canal (Telegram / WhatsApp) con Detector de Eventos
* **Problema concreto que resuelve:** Las alertas diarias genéricas por provincia generan fatiga ("ruido"). Lo que retiene a un inversor activo es **vigilar 5 expedientes concretos** y enterarse **al minuto** si: (1) el juzgado sube un documento nuevo (ej. oficio bancario de saldo o aclaración de posesión), (2) la subasta se suspende o se reanuda, (3) en régimen Pre-2025 aparece la primera puja rival, o (4) faltan exactamente **24h y 3h para el cierre improrrogable** bajo LO 1/2025.
* **Solución funcional y técnica:**
  1. Aprovechar la tabla `cuentas_pro.favoritos_json` (migrada a tabla relacional `watchlist_items` en PostgreSQL) y el bot 24/7 ya desplegado en Render (`src/telegram_bot/bot_cloud.py`).
  2. Añadir un worker ligero cada 30–60 minutos en `bot_cloud.py` que solo re-chequea los `id_subasta` que tengan al menos 1 usuario en Watchlist (bajo volumen = cero bloqueos del BOE), haciendo *diff* de: `estado_subasta`, `num_documentos_pdf`, `puja_maxima_actual` (en Pre-2025) y `horas_para_cierre`.
  3. Disparar **Alertas Sniper instantáneas por Telegram** (y WhatsApp vía Cloud API / link directo) + alertas de nuevas oportunidades filtradas por **Scoring Compuesto (Descuento Real AVM + Riesgo Cargas + Riesgo Posesorio)**.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 3/5** — Reduce el *churn* mensual drásticamente: el usuario **no puede cancelar la suscripción PRO mientras tiene 4 expedientes vigilados en su Watchlist**.

---

### 3.4 Dossier "Investor-Grade / Bankable" en PDF (Escenarios + Marca Blanca para Brokers/Personal Shoppers)
* **Problema concreto que resuelve:** El PDF actual generado por `jsPDF` en `dossier-engine.js` es útil para uso personal, pero un inversor que busca **financiación puente, co-inversores (familia/socios) o un Personal Shopper Inmobiliario** que cobra `3.000–6.000 €` a clientes finales necesita un **Memorándum de Inversión presentable** con cuenta de resultados (P&L) en 3 escenarios (*Conservador / Base / Optimista*), comparativa *Flip vs. Alquiler*, cronograma legal de pagos y su propio logo/contacto.
* **Solución funcional y técnica:**
  1. Evolucionar `descargarDossierPDF(item)` en `docs/assets/dossier-engine.js` (o micro-endpoint HTML-to-PDF con WeasyPrint/Playwright en Render para maquetación editorial impecable) añadiendo: portada ejecutiva, mapa estático + captura/link Street View, tabla cronológica de cargas (Bloque 1.1), P&L completo con VRC/ITP/IBI/Comunidad, y **tabla de sensibilidad** (`¿Qué pasa si la reforma sube +20% o la posesión tarda +6 meses?`).
  2. Modo **Marca Blanca (Plan Broker/Agencia):** permite subir logo, nombre de agencia y teléfono del profesional en `cuentas_pro` para exportar dossiers listos para enviar a sus clientes compradores.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 2/5** — Abre directamente el tier B2B de `79 €/mes` para personal shoppers, inmobiliarias y brokers de subastas.

---

### 3.5 Efecto Red: "Radar de Campo" Colaborativo + Tablón Verificado de Cesiones de Remate
* **Problema concreto que resuelve:** Dos problemas insolubles con solo scraping:
  1. Como las subastas judiciales no se visitan, el inversor de Madrid que quiere pujar en Alicante necesita saber **cómo está realmente la calle, el portal, los buzones y si hay okupas o tapias**.
  2. Muchos adjudicatarios/bancos que ganan una subasta quieren **ceder el remate** (Art. 647.3 LEC) rápidamente antes de escriturar, y muchos compradores con capital quieren comprar esas cesiones ya ganadas sin el riesgo ni la incertidumbre de la puja secreta.
* **Solución funcional y técnica:**
  1. **Radar de Campo (Crowdsourcing incentivado):** Cualquier usuario puede subir un **informe de visita exterior verificado** (3 fotos geolocalizadas de fachada/buzones/entorno + respuesta a 4 checks: estado edificio, indicios ocupación, barrio) de una subasta en su ciudad. A cambio, gana **2 créditos de Auditoría IA gratis** (o días PRO). Los usuarios PRO pueden ver esos informes de campo en la ficha del expediente → **efecto red real** que ningún portal oficial ni scraping puede igualar.
  2. **Módulo de Cesiones de Remate Verificadas (`/cesiones`):** Espacio donde bancos, fondos y subasteros profesionales publican cesiones de remate o derechos de crédito (NPLs) vinculados al expediente BOE auditado por nuestro motor.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 4/5** — Verdadero efecto red (oferta y demanda alimentándose mutuamente) y semilla de un futuro marketplace transaccional con *success fees*. *(Recomendado para Fase 2–3 cuando haya masa crítica de usuarios activos).*

---

## BLOQUE 4: Estrategia de Monetización B2C y B2B

### 4.1 Arquitectura de Pricing Híbrida B2C sin Fricción: Semáforo Free + Impulso `3,90 €` / Pack 5 `12,90 €` + Ancla PRO `14,90 €/mes`
* **Problema concreto que resuelve:** Un salto binario de `0 €` a suscripción mensual frena al comprador ocasional español que llega desde Google para revisar *un solo piso*. A la vez, mostrar gratis el **semáforo de riesgo** (ej. *"2 cargas detectadas · Riesgo posesorio"*) crea urgencia inmediata, y situar el desbloqueo puntual en `3,90 €` convierte la suscripción mensual de `14,90 €/mes` ilimitada en una compra lógica evidente en cuanto el usuario analiza 4 expedientes.
* **Solución funcional y técnica:** Configurar 4 escalones en Stripe (conectados al webhook `/webhook/stripe` en `bot_cloud.py` + `creditos_auditoria` en Neon PostgreSQL):
  1. **Free (`0 €`):** Buscador + Curso Visual + Manual LEC + Calculadora básica + **Semáforo de Riesgo gratuito visible en ficha** (nº de cargas detectadas, alerta posesoria y régimen LO 1/2025 como gancho de conversión).
  2. **Desbloqueo Individual Impulsivo (`3,90 €` pago único):** Desbloquea el expediente completo + **Auditoría IA de Cargas (OCR+LLM)** + **Coste Oculto VRC/ITP** + **Dossier PDF**. *(Coste variable IA < `0,03 €` → margen bruto > 98%).*
  3. **Pack 5 Auditorías (`12,90 €` · `2,58 €/unidad`):** Saldo de créditos sin caducidad en `creditos_auditoria` para el comprador que compara varios lotes sin suscribirse.
  4. **Suscripción PRO (`14,90 €/mes`):** **Auditorías IA ilimitadas** *(fair-use 20/día)* + **alertas instantáneas** + acceso total al histórico de cierres *(se amortiza frente a 4 desbloqueos sueltos; opcionalmente Tier Broker/Agencia `49–79 €/mes` en Fase 2 con marca blanca y API)*.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 2/5** — Maximiza conversión del tráfico frío con compra impulsiva de `3,90 €` y dispara la conversión a PRO (`14,90 €/mes`) por efecto ancla directo.

---

### 4.2 Monetización B2B por Lead-Gen Contextual de Alta Intención ("Botón de Acción" en el Dossier)
* **Problema concreto que resuelve:** Un visitante que acaba de auditar un piso de `140.000 €` en `/analizar` y descubre que: (a) necesita `110.000 €` en **20 días** (LO 1/2025), (b) hay un **okupa o carga compleja**, o (c) quiere comprar un **coche embargado y transferirlo en DGT**, tiene una **intención de contratación inmediata** que vale oro para profesionales del sector. Hoy ese usuario se va a Google a buscar un abogado o broker y RadarAlertas captura `0 €`.
* **Solución funcional y técnica:** Inyectar **CTAs contextuales e inteligentes** dentro de `dossier-engine.js` que **solo se disparan cuando los datos del expediente confirman la necesidad** (máxima conversión, cero sensación de spam):
  - **Si `deposito_20%` o plazo `20 días` (LO 1/2025):** *"¿Necesitas financiación puente o hipoteca para subasta en 15 días? → Comparar oferta con broker especializado"* (**Lead B2B a brokers de capital privado / hipotecas de subasta:** `50–150 €` por lead cualificado o `0,5%–1%` *success fee* sobre préstamo firmado = `500–1.500 €` por operación).
  - **Si `cargas_anteriores == True` o `indiviso == True` o `ocupado == True`:** *"Revisar este expediente con un abogado especialista en subastas (respuesta en 24h)"* (**Lead B2B a despachos de abogados de subastas / mediación posesoria:** `60–180 €` por lead verificado o `20%` de comisión sobre honorarios).
  - **Si `derecho_tipo` requiere verificación registral urgente:** Enlace gestionado de **Nota Simple Urgente** / gestoría registral (`5–8 €` de margen por pedido) y **Tasación oficial homologada**.
  - **Si `tipo == vehiculo`:** **CarVertical / Informe DGT + Gestoría de transferencia + Grúa nacional** (afiliación directa + CPL).
  - Técnico: formulario ligero en modal que guarda el lead en tabla `leads_b2b` en PostgreSQL (con el `id_subasta`, provincia, tasación y hallazgo ya adjuntos) y lo enruta automáticamente por email/webhook (Resend) al partner asignado de esa provincia.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 5/5 | Esfuerzo: 2/5** — **Un solo cierre hipotecario o 5 leads legales al mes facturan más que 80 suscripciones de 9,90 €**, con esfuerzo técnico mínimo porque ya tenemos el contexto exacto del expediente.

---

### 4.3 Servicio Productizado "Puja Asistida / Llave en Mano" mediante Red de Partners Certificados
* **Problema concreto que resuelve:** Hay un segmento enorme de compradores con liquidez (`80.000–300.000 €`) que quieren comprar un piso con un 30% de descuento, **pero jamás se atreverán a pujar solos en `subastas.boe.es`** por miedo a cometer un error irreversible con el depósito del `20%`. Los brokers tradicionales cobran `3%–5%` (`6.000–12.000 €`) con procesos lentos y opacos.
* **Solución funcional y técnica:** Lanzar el botón **"Delegar esta subasta (Llave en Mano)"** en los expedientes de `> 60.000 €`. RadarAlertas actúa como **capa de captación y tecnología** (sin contratar abogados en plantilla):
  - **Paquete 1 — Revisión Jurídica Express por Abogado Colegiado (`199 €`):** validación humana de nuestra auditoría IA + llamada de 20 min antes de pujar (`70%` abogado partner / `30%` RadarAlertas).
  - **Paquete 2 — Gestión Integral de Compra y Posesión (`1.900 €` fijo o `2,5%` a éxito):** el partner gestiona Nota Simple, puja asistida, consignación, cancelación Art. 674 y toma de posesión Art. 675 (`25%` comisión para RadarAlertas por originación cualificada).
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 2/5** — Cero desarrollo complejo (checkout Stripe + enrutado al partner en `bot_cloud.py`), pero requiere cerrar acuerdos comerciales iniciales con 3–5 despachos de abogados de subastas de confianza en Madrid, Cataluña, Valencia y Andalucía.

---

### 4.4 B2B Data-as-a-Service & API para Fondos Distressed, Servicers, Family Offices e Inmobiliarias
* **Problema concreto que resuelve:** Inmobiliarias especializadas en inversión, *family offices*, gestores de carteras NPL y empresas de reformas/compraventa necesitan **feeds diarios estructurados** (JSON/CSV/Webhook) de nuevas subastas multi-fuente (BOE + TGSS + Concursales) ya geolocalizadas, filtradas por sus códigos postales objetivo y enriquecidas con cargas y AVM, para alimentar sus propios CRMs internos.
* **Solución funcional y técnica:** Exponer endpoints autenticados por API Key en `bot_cloud.py` (`/api/v1/subastas`, `/api/v1/cierres`, `/api/v1/auditoria/{id}`), apoyados en PostgreSQL, con cuotas por plan (`199 €/mes` Agencia hasta `499 €/mes` Fondo/Servicer + webhook en tiempo real).
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 3/5** — Ingresos recurrentes B2B de muy baja rotación (*churn* < 5% anual); con apenas **10 clientes B2B** se superan los `2.500–4.000 €/mes` de MRR estable.

---

### 4.5 Monetización del Ecosistema de Portales Paralelos (`/empleo`, `/ayudas`, `/licitaciones`) como Motor CAC = 0 €
* **Problema concreto que resuelve:** Los 3 portales paralelos ya desplegados (`/empleo`, `/ayudas`, `/licitaciones`) generan un volumen de búsquedas en Google **10–20× superior** al de subastas, pero hoy operan 100% en abierto sin captura de ingresos directa.
* **Solución funcional y técnica:**
  1. **`/licitaciones` (B2B directo):** Conectar los **feeds XML/ATOM oficiales de PLACE** (pasando de `60` contratos BOE a `1.000+` contratos menores locales) + añadir botón **"Resumir Pliego PDF en 30s (IA)"** bajo un plan **`RadarConcursos Pyme (19 €/mes)`** para autónomos y empresas (reformas, limpieza, informática).
  2. **`/empleo` y `/ayudas` (Afiliación contextual + AdSense):** Integrar botones nativos de utilidad dentro de cada ficha (ej. *"Practicar tests de Auxiliar C2"* → afiliación OpositaTest/Adams/MasterD `20–50 €` por alta; *"Tramitar esta ayuda con gestoría"* → afiliación TaxDown/Declarando) + Google AdSense una vez superadas `150` visitas orgánicas/día.
* **Impacto en retención/ingresos vs. Esfuerzo técnico:** **Impacto: 4/5 | Esfuerzo: 2/5** — Convierte el tráfico gratuito de los portales paralelos en caja recurrente que financia el crecimiento y el SEO del dominio principal `radaralertas.com`.

---

## 5. Matriz de Priorización BMAD (Hoja de Ruta de Ejecución)

Para que los agentes BMAD (Architect → SM → Dev) ejecuten en el orden de máximo ROI y menor riesgo técnico:

| Prioridad | Iniciativa | Bloque | Impacto | Esfuerzo | Dependencia clave |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **P0 (Base)** | **Migración `database.py` a PostgreSQL (Neon/Supabase) + unificación `/api/alertas`** | Infra | **5/5** | **2/5** | Ninguna (desbloquea todo lo demás) |
| **P0** | **3.1 Observatorio Histórico de Cierres BOE (`historico_cierres`)** | Moat | **5/5** | **3/5** | PostgreSQL — *empezar YA a acumular histórico* |
| **P0** | **1.5 Calculadora Inversa Puja Máxima + Detector LO 1/2025 (5% vs. 20% secreta)** | IA/Datos | **5/5** | **2/5** | Ninguna (puro valor inmediato en `dossier-engine.js`) |
| **P0** | **1.2 Coste Oculto Total (Catastro `Consulta_DNPRC` + VRC/ITP + IBI/Com.)** | IA/Datos | **4/5** | **2/5** | API gratuita Catastro |
| **P0** | **4.1 Pricing sin Fricción (Semáforo Free + `3,90 €` / Pack 5 `12,90 €` / PRO `14,90 €/mes`)** | Monetiz. | **5/5** | **2/5** | PostgreSQL + Stripe Checkout |
| **P1** | **1.1 Motor Híbrido OCR + LLM Grafo Cronológico de Cargas (Art. 674/657)** | IA/Datos | **5/5** | **4/5** | PostgreSQL (caché) + API LLM Vision |
| **P1** | **1.3 AVM Valoración Real (MIVAU/Notariado `€/m²` + Tablas HFP Vehículos)** | IA/Datos | **5/5** | **3/5** | Datasets abiertos trimestrales |
| **P1** | **2.1 Integración Subastas Seguridad Social (TGSS) + 2.5 Vertical Vehículos** | Verticales | **5/5** | **2/5** | Esquema normalizado multi-origen |
| **P1** | **4.2 Lead-Gen B2B Contextual (Financiación puente, Abogados, DGT/CarVertical)** | Monetiz. | **5/5** | **2/5** | Tabla `leads_b2b` + acuerdos 3–5 partners |
| **P1** | **3.3 Watchlist Inteligente + Alertas Sniper de Cambios en Expediente** | Moat | **5/5** | **3/5** | PostgreSQL + Worker 30m en `bot_cloud.py` |
| **P2** | **3.2 Simulador Interactivo LEC + 3.4 Dossier PDF Bankable Marca Blanca** | Moat | **4/5** | **2/5** | `dossier-engine.js` |
| **P2** | **2.3 Meta-Agregador Activos Concursales + 2.2 AEAT Directas / ORGA / PNSD** | Verticales | **5/5** | **4/5** | Conectores normalizados |
| **P2** | **1.4 Índice Predictivo Posesión + 2.4 Patrimonio Público Limpio (SEGIPSA/INVIED)** | IA/Vert. | **4/5** | **3/5** | Dataset CGPJ + scraper patrimonio |
| **P3** | **3.5 Radar de Campo + Cesiones de Remate + 4.4 API B2B Distressed** | Moat/B2B | **5/5** | **4/5** | Masa crítica de usuarios PRO |

---

### Siguiente paso recomendado en el flujo BMAD
Pasar este documento (`brainstorming-session-results.md`) al agente **Architect / PM** para convertir el bloque **P0** en el **PRD v2 + Arquitectura PostgreSQL + Epics & User Stories** del primer sprint de alto impacto (*PostgreSQL + Captura Histórica de Cierres + Motor LO 1/2025 + Catastro/VRC + Pay-per-Audit*).
