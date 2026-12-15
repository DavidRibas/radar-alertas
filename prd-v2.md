# PRD v2.0 — RadarAlertas (Bloque P0: Persistencia, Moat Histórico, LO 1/2025, Fiscalidad Real y Pay-per-Audit IA)

**Metodología:** BMAD (`*pm` Output)  
**Fecha:** 15 de diciembre de 2026  
**Documento de origen:** `brainstorming-session-results.md`  
**Arquitectura asociada:** `architecture-v2.md`  
**Restricción financiera clave:** Coste de infraestructura fija = **0,00 €/mes** (Neon Free Tier + Vercel Hobby + Render Free + GitHub Actions + Resend Free).

---

## 1. Visión de Producto y Problema a Resolver

### 1.1 Resumen Ejecutivo
RadarAlertas v1 demostró capacidad técnica para scrapear el BOE, generar SEO programático por provincias y operar 4 portales temáticos. Sin embargo, presenta **5 debilidades críticas que impiden escalar ingresos y construir barreras de entrada**:
1. **Amnesia de datos:** La base de datos vive en SQLite sobre disco efímero de Render y solo se conservan 12 cierres en `cerradas_recientes.json`.
2. **Ceguera ante la reforma LO 1/2025 (en vigor desde el 3/04/2025):** El BOE mezcla ejecuciones pre-2025 (`5%` depósito, puja pública) y post-2025 (**`20%` depósito, puja secreta a ciegas, 20 días para pagar**). Sin indicar el régimen ni ofrecer un benchmark histórico real, el comprador queda indefenso.
3. **Cálculo fiscal incompleto:** No se cruza la API oficial de Catastro ni se advierte la **trampa del Valor de Referencia Catastral (Ley 11/2021)** sobre el ITP, ni las afecciones reales de IBI y Comunidad.
4. **Fricción de monetización binaria:** El comprador ocasional que entra por Google para analizar *un único piso* rechaza una suscripción mensual (`9,90 €/mes`), saliendo sin convertir.

**Objetivo de v2.0 (Bloque P0):** Transformar RadarAlertas de un catálogo con alertas en un **Copiloto Jurídico-Financiero de Subastas BOE**, capaz de:
- Acumular el mayor **Observatorio Histórico de Precios Reales de Adjudicación** en España (Neon PostgreSQL).
- Calcular el **techo exacto de puja secreta** bajo LO 1/2025 incluyendo todos los costes ocultos (Catastro + VRC/ITP + IBI/Comunidad/Plusvalía).
- Monetizar tráfico frío de alta intención desde la primera visita mediante **Semáforo de Riesgo gratuito** en ficha + **Pay-per-Audit IA sin fricción (`3,90 €` suelto / Pack 5 por `12,90 €`)** como ancla hacia **PRO (`14,90 €/mes` ilimitado)**.

### 1.2 KPIs y Criterios de Éxito (90 días post-lanzamiento P0)

| Métrica | Baseline v1 | Objetivo v2 (P0) | Cómo se mide |
| :--- | :---: | :---: | :--- |
| Pérdida de datos ante reinicio/redeploy de Render | 100% (disco efímero) | **0%** | Neon PostgreSQL persistente |
| Cobertura de cierres BOE capturados en histórico | ~0% (12 JSON volátiles) | **≥ 90% de cierres del catálogo** | Filas nuevas/semana en `historico_cierres` |
| Precisión detector régimen LO 1/2025 vs Pre-2025 | 0% (no existe) | **≥ 97%** en muestra auditada | Test suite sobre 50 expedientes reales |
| Enriquecimiento automático Catastro (`Consulta_DNPRC`) | 0% (solo enlace) | **≥ 85%** en expedientes con RC válida | Tasa de hits en `catastro_cache` |
| Conversión visita `/analizar` → compra Pay-per-Audit (`3,90 €` / Pack `12,90 €`) | 0% | **3,5% – 6,0%** | Eventos `/webhook/stripe` (`audit_single` / `audit_pack5`) |
| Coste fijo mensual de infraestructura | 0 €/mes | **0 €/mes** (solo coste variable IA < 0,03 €/audit) | Cuota Neon `< 80%` CU-h y `< 400 MB` |

---

## 2. Personas Objetivo

1. **Comprador de 1 Oportunidad ("Carlos, 41 años"):** Busca comprar 1 vivienda o garaje en su ciudad para vivir o invertir ahorros. Llega por Google (`/subastas/valencia` o `/analizar`), ve en el **semáforo gratuito** *"2 cargas detectadas · Riesgo posesorio"* y **paga `3,90 €` por impulso** (menos que un desayuno) para abrir la auditoría completa sin atarse a suscripciones.
2. **Inversor Activo / Flipper ("Laura, 36 años"):** Compra 2–4 activos al año. Necesita saber en 3 minutos si el expediente es **LO 1/2025 (puja secreta)**, a qué `%` cerraron pisos similares en ese código postal, cuánto ITP real pagará por VRC y cuál es su **puja máxima exacta** para lograr ≥ 20% ROI.
3. **Personal Shopper / Abogado / Broker ("Javier, 45 años"):** Audita 10–20 expedientes por semana para terceros. Valora la rapidez, la precisión documental y poder descargar un dossier limpio y presentable.

---

## 3. Alcance Funcional: Épicas e Historias de Usuario (Bloque P0)

### EPIC 1: Persistencia Cloud en Neon PostgreSQL (Zero-Data-Loss)
* **Objetivo:** Sustituir SQLite local efímero (`data/radar_usuarios.db`) por Neon PostgreSQL con esquema preparado para históricos, cachés y créditos, manteniendo compatibilidad local para desarrollo.

#### US-1.1 — Capa de Persistencia Dual (`DATABASE_URL` → Neon / fallback SQLite)
* **Como** operador del sistema, **quiero** que `src/telegram_bot/database.py` utilice automáticamente Neon PostgreSQL cuando exista la variable `DATABASE_URL` y mantenga fallback SQLite en entornos locales de prueba sin `DATABASE_URL`.
* **Criterios de Aceptación (AC):**
  - [ ] Las 7 tablas existentes (`usuarios`, `alertas_enviadas`, `visitas_web`, `referidos`, `pagos_stripe`, `cuentas_pro`, `alertas_web`) funcionan sin cambios de contrato en los handlers de `bot_cloud.py` y `bot_alertas.py`.
  - [ ] El servidor web/bot usa la cadena **pooled (`-pooler`)** de Neon (`DATABASE_URL`), mientras las migraciones SQL usan la cadena **directa** (`DATABASE_URL_DIRECT`).
  - [ ] Al reiniciar o redesplegar el contenedor en Render, el 100% de alertas web, pagos Stripe y cuentas PRO permanecen intactos.
  - [ ] El arranque en frío de Neon (*Scale-to-Zero* tras 5 min de inactividad) se maneja con reintento automático (`connect_timeout=10`, 1 retry backoff) sin devolver HTTP 500 al usuario.

#### US-1.2 — Esquema Relacional v2 + Migraciones Idempotentes
* **Como** arquitecto/desarrollador, **quiero** gestionar el esquema mediante scripts de migración SQL versionados (`migrations/001_init_v2.sql`) idempotentes.
* **Criterios de Aceptación (AC):**
  - [ ] Se crean las nuevas tablas: `subastas_catalogo`, `historico_cierres`, `catastro_cache`, `auditorias_ia_cache`, `creditos_auditoria`, `entitlements_auditoria`.
  - [ ] Ninguna consulta frecuente del catálogo público web golpea Neon (la web estática sigue leyendo JSONs en CDN Vercel para mantener Neon en *Scale-to-Zero* la mayor parte del día y no consumir CU-hours innecesarias).

---

### EPIC 2: Observatorio Histórico de Cierres BOE (`historico_cierres`)
* **Objetivo:** Capturar sistemáticamente el desenlace real de cada subasta BOE que concluye para construir un activo de datos irreplicable.

#### US-2.1 — Detector de Transición de Estado y Captura de Cierres (`EJ` → `CL`)
* **Como** plataforma de inteligencia de mercado, **quiero** que el pipeline diario detecte qué expedientes que ayer estaban activos (`estado = 'EJ'`) hoy han pasado a concluidos (`CL`), suspendidos (`SU`) o cancelados (`CN`), y extraiga su resultado final oficial.
* **Criterios de Aceptación (AC):**
  - [ ] El job diario (`src/extractores/capturar_cierres_boe.py`) compara los `id_subasta` activos en `subastas_catalogo` con `cierre_iso <= now()` contra `detalleSubasta.php?idSub=...&ver=1` y `ver=5` (Pujas) / `verCertificadoCierre`.
  - [ ] Extrae y persiste en `historico_cierres`: `id_subasta`, `provincia`, `codigo_postal`, `localidad`, `subtipo`, `regimen_legal`, `valor_subasta`, `cantidad_reclamada`, `mejor_postura_final`, `pct_adjudicacion`, `quedo_desierta`, `situacion_posesoria`, `fecha_conclusion`, `url_certificado_cierre`.
  - [ ] Respeta rate-limiting estricto (máx. 2–3 hilos, `sleep` respetuoso y tope de tiempo por ejecución) para evitar bloqueos de `subastas.boe.es`.
  - [ ] Es 100% idempotente (`ON CONFLICT (id_subasta) DO UPDATE`).

#### US-2.2 — Agregados Estadísticos y Benchmark en Ficha Activa
* **Como** inversor, **quiero** ver dentro del dossier de cualquier subasta activa a qué porcentaje de tasación se adjudicaron subastas similares en esa provincia/CP y cuántas quedaron desiertas.
* **Criterios de Aceptación (AC):**
  - [ ] El pipeline diario compila un archivo estático ligero `docs/data/benchmarks_cierre.json` agrupado por `(provincia, subtipo)` y `(cp_prefijo, subtipo)` (evitando golpear Neon desde el frontend).
  - [ ] Si existen `n >= 3` cierres comparables, `dossier-engine.js` renderiza la tarjeta **"Benchmark Histórico Real"** (mediana `%` adjudicación, `%` desiertas y `n` muestras).
  - [ ] Si `n < 3`, muestra el agregado provincial o indica honestamente *"Acumulando muestra histórica en esta zona (`n` cierres registrados)"* sin inventar cifras.

---

### EPIC 3: Detector Automático de Régimen LO 1/2025 y Calculadora Inversa de Puja Máxima
* **Objetivo:** Dar al comprador claridad jurídica inmediata sobre las reglas de puja aplicables y calcular su techo máximo de puja secreta según rentabilidad objetivo.

#### US-3.1 — Clasificador Determinista de Régimen Legal (`LO_1_2025` vs `PRE_2025`)
* **Como** postor, **quiero** saber al primer golpe de vista si una subasta se rige por las reglas antiguas (`5%` depósito, puja visible, 40 días) o por la **LO 1/2025** (`20%` inmuebles / `10%` muebles, **puja secreta**, cierre improrrogable, 20 días de pago).
* **Criterios de Aceptación (AC):**
  - [ ] Función pura `detectar_regimen_legal(datos_gen, datos_bien, texto_pdf)` en `src/extractores/regimen_lec.py` con tests unitarios (`pytest`) cubriendo los 4 casos:
    1. **Subasta AEAT / Administrativa (`SUB-AT-*`):** `ADMINISTRATIVA_AEAT` (depósito `5%`, reglas RGR).
    2. **Subasta Notarial (`SUB-NV-*` / `SUB-NE-*`):** `NOTARIAL`.
    3. **Judicial LO 1/2025 (`SUB-JA-*`):** cuando `deposito / valor_subasta >= 0.18` (inmuebles) o `>= 0.09` (muebles), O el edicto/condiciones menciona `"LO 1/2025"` / `"pujas secretas"` / `"carácter secreto"` / `"improrrogable"` / procedimiento iniciado `>= 2025-04-03`.
    4. **Judicial Pre-2025 (`SUB-JA-*`):** depósito `~5%` y procedimiento anterior al 3/04/2025.
  - [ ] Devuelve metadatos estructurados: `regimen_codigo`, `etiqueta_ui`, `puja_secreta (bool)`, `deposito_pct_real`, `dias_pago_remate`, `prorrogable (bool)` y `nivel_confianza`.
  - [ ] Cada tarjeta del catálogo, dossier y resultado de `/analizar` muestra el badge claro (**`🔒 Puja Secreta · 20% (LO 1/2025)`** en ámbar/rojo o **`👁️ Puja Pública · 5% (Pre-2025)`** en azul).

#### US-3.2 — Calculadora Inversa de Puja Máxima Rentable + Semáforo Art. 670 LEC
* **Como** inversor, **quiero** fijar mi rentabilidad objetivo (Flipping o Alquiler) y mi estimación de reforma para que la calculadora despeje mi **Puja Máxima Exacta** y me avise en qué tramo legal del Art. 670 LEC cae.
* **Criterios de Aceptación (AC):**
  - [ ] Modo **Flipping (Reforma y Venta):** inputs ajustables (`Valor Venta Estimado`, `Reforma €`, `Cargas Anteriores €`, `Margen Neto Objetivo %`, `Meses hasta posesión/venta`) → calcula **Puja Máxima (€)**, **Capital Total Necesario en Mano (€)** (depósito + remate + impuestos + reforma) y **Beneficio Neto Estimado (€)**.
  - [ ] Modo **Alquiler (Buy-to-Rent):** inputs (`Alquiler Mensual €`, `Rentabilidad Neta Objetivo %`, `Reforma €`, `Cargas Anteriores €`) → calcula **Puja Máxima (€)** y **Yield Neto %**.
  - [ ] **Semáforo Art. 670 LEC en tiempo real:** compara la Puja Máxima calculada contra `valor_subasta` y `cantidad_reclamada`:
    - `≥ 70%` → *"Aprobación directa de remate (Art. 670.1 LEC)"*.
    - `50%–69,9%` o cubre deuda → *"Traslado 10 días al ejecutado para mejorar postura (Art. 670.4 LEC)"*.
    - `< 50%` y no cubre deuda → *"Riesgo alto de no aprobación / posible adjudicación al acreedor"*.

---

### EPIC 4: Motor de Coste Oculto Total (Catastro `Consulta_DNPRC` + Trampa VRC/ITP + Afecciones)
* **Objetivo:** Eliminar los errores de cálculo fiscal y de superficie integrando datos oficiales del Catastro y el impacto real del Valor de Referencia Catastral (Ley 11/2021).

#### US-4.1 — Integración Oficial API Catastro (`Consulta_DNPRC`) con Caché Persistente
* **Como** inversor, **quiero** que el sistema consulte automáticamente la Referencia Catastral en la Sede Electrónica del Catastro para mostrarme superficie construida real, año de construcción y uso sin salir de la ficha.
* **Criterios de Aceptación (AC):**
  - [ ] Módulo `src/extractores/catastro_client.py` consulta el servicio público gratuito `ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/OVCCallejero.asmx/Consulta_DNPRC` (timeout `5s`, validación formato RC 14 o 20 caracteres).
  - [ ] Parsea XML devolviendo: `superficie_construida_m2`, `anio_construccion`, `uso_principal`, `clase` (Urbano/Rústico), `coeficiente_participacion` y `direccion_catastral`.
  - [ ] Persiste el resultado en `catastro_cache` (Neon) con TTL de `90 días` para nunca repetir consultas innecesarias al Catastro.
  - [ ] Si el Catastro no responde o la RC es inválida, degrada limpiamente sin romper la auditoría ni el cron.

#### US-4.2 — Calculadora de Coste Oculto Total y Alerta Trampa ITP sobre VRC (Ley 11/2021)
* **Como** comprador, **quiero** ver desglosado el coste real total de adjudicación incluyendo la regla fiscal española del **Valor de Referencia Catastral (`max(puja, VRC)`)**, IBI pendiente, Comunidad y gastos registrales.
* **Criterios de Aceptación (AC):**
  - [ ] En el dossier y calculadora, se muestra la base imponible real del ITP: `Base ITP = max(Puja, VRC)`.
  - [ ] Incluye input numérico **"Valor de Referencia Catastral (VRC)"** + botón directo 1-clic a la consulta oficial de VRC en la Sede del Catastro (pre-copiando la RC al portapapeles).
  - [ ] Cuando `VRC > Puja`, dispara una **alerta fiscal destacada**: *"⚠️ Sobrecoste fiscal Ley 11/2021: pagarás +X € extra de ITP respecto a tu puja (tipo efectivo real: Y%)"*.
  - [ ] Desglosa automáticamente estimación configurable de: **IBI (4 años afección real)**, **Comunidad (año en curso + 3 años, Art. 9.1.e LPH)**, **Plusvalía Municipal (IIVTNU orientativa)** y **Registro/Cancelación de Cargas (~900–1.400 €)**.

---

### EPIC 5: Monetización Pay-per-Audit IA sin Fricción (`3,90 €` / Pack 5 `12,90 €` / PRO `14,90 €/mes`)
* **Objetivo:** Maximizar la conversión del tráfico SEO mediante un **semáforo gratuito de alertas de riesgo** en ficha, compra impulsiva de **`3,90 €`** (1 auditoría) o **Pack 5 por `12,90 €`** (`2,58 €/unidad`), y efecto ancla hacia la **Suscripción PRO (`14,90 €/mes`)** con auditorías ilimitadas + alertas instantáneas.

#### US-5.1 — Semáforo de Riesgo Gratuito + Escalera de Conversión Contextual
* **Como** visitante de `/analizar` o de una ficha en `/`, **quiero** ver gratis un **semáforo de riesgo resumido** (ej. *"🔴 2 cargas detectadas · 🟡 Riesgo posesorio · 🔒 Régimen LO 1/2025 (20%)"*) y poder desbloquear al instante el detalle jurídico-financiero completo sin fricción.
* **Criterios de Aceptación (AC):**
  - [ ] El preview gratuito en ficha y `/analizar` muestra siempre visible: ubicación, régimen LO 1/2025, Catastro (`m²` + año), número de PDFs detectados y el **Semáforo de Riesgo Gratuito** (recuento de cargas detectadas + nivel de riesgo posesorio + alerta de indiviso/VRC, ocultando el desglose cronológico de importes, citas literales y Dossier PDF completo).
  - [ ] Muestra 3 opciones claras ordenadas para maximizar anclaje:
    - **Impulso (1 expediente):** `Desbloquear esta auditoría — 3,90 €` *(pago único, sin suscripción)*.
    - **Ahorro (Pack 5):** `Pack 5 auditorías — 12,90 € (2,58 €/ud.)` *(créditos sin caducidad en tu email)*.
    - **Destacado (Ancla PRO):** `Plan PRO Ilimitado — 14,90 €/mes` *(auditorías ilimitadas + alertas instantáneas + acceso total — se amortiza con 4 expedientes)*.
  - [ ] Los usuarios con **Plan PRO activo (`14,90 €/mes`)** desbloquean cualquier auditoría al instante sin pagar extra (con política *fair-use* anti-scraping: ej. máx. 20 auditorías nuevas/día por cuenta).
  - [ ] Los usuarios con saldo en `creditos_auditoria` (Pack 5) ven un botón directo **"Usar 1 crédito (te quedan X)"** que desbloquea el expediente sin pasar por Stripe.

#### US-5.2 — Flujo End-to-End Stripe Checkout → Webhook Idempotente → Entrega Permanente
* **Como** comprador de una auditoría puntual (`3,90 €`), Pack 5 (`12,90 €`) o Plan PRO (`14,90 €/mes`), **quiero** recibir el dossier desbloqueado al instante al volver de Stripe y un correo de respaldo para consultarlo desde cualquier dispositivo.
* **Criterios de Aceptación (AC):**
  - [ ] Endpoint `POST /api/checkout/auditoria` en `bot_cloud.py` soporta `producto: "audit_single" (3,90 €) | "audit_pack5" (12,90 €) | "pro_mensual" (14,90 €/mes)`, creando la **Stripe Checkout Session** con `metadata={"tipo": producto, "id_subasta": id_sub, "email": email}` y `success_url="https://radaralertas.com/analizar?id={id_sub}&session_id={CHECKOUT_SESSION_ID}"`.
  - [ ] `/webhook/stripe` verifica obligatoriamente la firma criptográfica `Stripe-Signature` (`STRIPE_WEBHOOK_SECRET`), garantiza idempotencia por `session_id` en `pagos_stripe` y:
    - Si `audit_single (3,90 €)`: crea registro en `entitlements_auditoria` para `id_subasta`.
    - Si `audit_pack5 (12,90 €)`: desbloquea inmediatamente `id_subasta` (consume 1 crédito) y abona **4 créditos restantes** en `creditos_auditoria` asociados a `email`.
    - Si `pro_mensual (14,90 €/mes)`: activa/renueva `cuentas_pro` (30 días, auditorías ilimitadas + alertas instantáneas) y desbloquea `id_subasta`.
  - [ ] Ejecuta el **Motor Híbrido de Auditoría IA** (o lee de `auditorias_ia_cache` si ya fue auditado en los últimos 30 días → **coste variable `0,00 €`**) y envía un email automático vía Resend con el resumen y el enlace directo permanente al dossier + PDF.
  - [ ] Al aterrizar en `success_url`, el frontend consulta `GET /api/auditar/desbloqueada?id=...&session_id=...` (con polling breve de hasta 10s si el webhook tarda 1–2s) y renderiza el informe completo + botón de descarga PDF.

---

## 4. Non-Goals (Qué queda EXPLÍCITAMENTE FUERA de P0)
Para mantener foco y velocidad de entrega, **NO** entra en P0:
- Integración de nuevas fuentes fuera del BOE (TGSS, Concursales, AEAT Directas) → **P1/P2**.
- AVM basado en scraping de portales inmobiliarios privados → **P1** (en P0 usamos Catastro + valor editable por el inversor + histórico de cierres).
- Autenticación completa con contraseñas / OAuth → **No necesaria** (mantenemos magic links / email + `access_code` + `session_id` firmado para cero fricción).
- Watchlist con worker cada 30 min y Lead-Gen B2B con partners → **P1**.

---

## 5. Plan de Entrega en 4 Sprints Atómicos (Listo para `*dev`)

| Sprint | Duración est. | Épicas / Historias | Entregable verificable en producción |
| :---: | :---: | :--- | :--- |
| **Sprint 1** | 3–4 días | **EPIC 1 (Neon Postgres)** + **EPIC 2 (US-2.1 Captura Cierres)** | `database.py` operando 100% en Neon (`DATABASE_URL`), migración `001_init_v2.sql` aplicada, cron diario acumulando cierres reales en `historico_cierres`. |
| **Sprint 2** | 3–4 días | **EPIC 3 (LO 1/2025 + Calculadora Inversa)** + **US-2.2 (Benchmark UI)** | `regimen_lec.py` con tests `pytest` verdes; badges `LO 1/2025 (20% secreta)` vs `Pre-2025 (5%)`, calculadora inversa Flip/Alquiler y benchmark histórico en vivo en `/` y `/analizar`. |
| **Sprint 3** | 3–4 días | **EPIC 4 (Catastro `Consulta_DNPRC` + VRC/ITP + Afecciones)** | `catastro_client.py` cacheado en `catastro_cache` (Neon); alerta fiscal VRC Ley 11/2021 y desglose IBI/Comunidad/Plusvalía en `dossier-engine.js` y PDF. |
| **Sprint 4** | 4–5 días | **EPIC 5 (Semáforo Free + Pay-per-Audit `3,90 €` / Pack 5 `12,90 €` / PRO `14,90 €/mes`)** | Semáforo de riesgo gratuito en ficha, Checkout dinámico (`3,90 €` / `12,90 €` / `14,90 €`), consumo de créditos Pack 5, verificación `Stripe-Signature`, caché en `auditorias_ia_cache` y email Resend verificado en Stripe Test y Live. |
