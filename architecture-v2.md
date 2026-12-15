# Architecture v2.0 — RadarAlertas (Bloque P0 · Neon PostgreSQL, LO 1/2025, Catastro/VRC y Pay-per-Audit IA)

**Metodología:** BMAD (`*architect` Output)  
**Fecha:** 15 de diciembre de 2026  
**PRD de referencia:** `prd-v2.md`  
**Objetivo arquitectónico:** Evolucionar el stack actual (`Vercel + Render + GitHub Actions + Resend + Stripe`) hacia una plataforma persistente sobre **Neon PostgreSQL** con **coste fijo de infraestructura = 0,00 €/mes** y coste variable IA `< 0,03 €/auditoría` (margen bruto > 98% incluso en el desbloqueo impulsivo de `3,90 €` y Pack 5 a `2,58 €/ud.`).

---

## 1. Arquitectura de Sistema y Guardarraíles de Coste Cero

```mermaid
flowchart TB
    subgraph CDN["Capa Pública CDN — Vercel Hobby (0 €/mes · outputDirectory: docs/)"]
        WEB["index.html · /analizar · /curso · /empleo · /licitaciones · /ayudas"]
        JS["docs/assets/dossier-engine.js<br/>(Calc Inversa LO 1/2025 + VRC/ITP)"]
        JSON["docs/data/*.json<br/>(oportunidades + benchmarks_cierre.json)"]
    end

    subgraph BATCH["Capa Batch ETL — GitHub Actions (0 €/mes · 2x/día)"]
        CRON1["actualizar_catalogo_web.py<br/>(Inmuebles + Vehículos + Catastro + LO 1/2025)"]
        CRON2["capturar_cierres_boe.py<br/>(Transiciones EJ → CL + ver=5 + Certificado Cierre)"]
        CRON3["Compilador benchmarks_cierre.json<br/>(Medianas CP/Provincia)"]
    end

    subgraph API["Runtime Transaccional 24/7 — Render Web Service (aiohttp + PTB)"]
        BOT["src/telegram_bot/bot_cloud.py"]
        EP1["POST /api/alertas · /api/favoritos"]
        EP2["GET /api/auditar (Preview gratis)"]
        EP3["POST /api/checkout/auditoria (3,90 € / 12,90 € / 14,90 €)"]
        EP4["POST /webhook/stripe (HMAC Verified)"]
        EP5["GET /api/auditar/desbloqueada (Motor OCR+LLM)"]
    end

    subgraph DATA["Persistencia & Servicios Externos"]
        NEON[("Neon PostgreSQL (Free Tier)<br/>0,5 GB · 100 CU-h/mes · Scale-to-Zero")]
        BOE["subastas.boe.es · Catastro OVCCallejero"]
        AI["Gemini Flash Vision / pypdf<br/>(Cacheado 30 días en Neon)"]
        EXT["Stripe Checkout + Resend (3.000 emails/mes)"]
    end

    WEB --> JSON
    WEB --> JS
    JS --> EP2 & EP3 & EP5
    CRON1 & CRON2 -->|DATABASE_URL_DIRECT| NEON
    CRON1 & CRON2 --> BOE
    CRON3 -->|commit docs/data/benchmarks_cierre.json| JSON
    BOT -->|DATABASE_URL -pooler| NEON
    EP5 --> AI
    EP3 & EP4 --> EXT
```

### 1.1 Reglas estrictas para mantenerse en Tier Gratuito (0 €/mes)
1. **Separación tráfico público vs. Neon (Protección Scale-to-Zero):**
   - El catálogo público (`/`, `/subastas/<prov>`, `/empleo`, `/licitaciones`, `/ayudas`) y los agregados históricos (`benchmarks_cierre.json`) se sirven **100% desde CDN estático de Vercel**.
   - Neon **nunca** recibe lecturas por visita de página ni por crawling de Googlebot. Solo despierta ante acciones transaccionales (alta de alerta, compra Stripe, auditoría puntual o cron batch 2×/día). Esto mantiene el consumo real estimado en **`< 15 CU-hours/mes`** (límite Free: `100 CU-hours/mes`).
2. **Conexiones Neon Pooled vs. Direct (según buenas prácticas oficiales de Neon):**
   - `DATABASE_URL` (**con `-pooler`**): usado por `bot_cloud.py` en Render con `psycopg_pool.ConnectionPool(min_size=0, max_size=4, max_idle=60)` para permitir que Neon entre en *Scale-to-Zero* tras 5 min de inactividad.
   - `DATABASE_URL_DIRECT` (**sin `-pooler`**): usado exclusivamente para ejecutar migraciones DDL (`migrations/*.sql`) y jobs batch de GitHub Actions.
3. **Presupuesto de almacenamiento Neon (`< 50 MB` sobre límite de `500 MB`):**
   - **Prohibido guardar binarios PDF en PostgreSQL.** Solo se persisten JSONB estructurados (`< 6 KB` por auditoría) y filas numéricas en `historico_cierres` (~`0,8 KB`/fila → `50.000` cierres históricos ocupan solo `~40 MB`).
   - Retención automática en `visitas_web`: purga de filas `> 90 días` en el cron semanal (agregando totales diarios).
4. **Resiliencia a Cold-Start de Neon (`~300–700 ms`):**
   - Todas las llamadas en `database.py` pasan por un decorador `with_neon_retry(retries=1, delay=1.2)` que reintenta ante `OperationalError` / timeout de conexión en frío.

---

## 2. Esquema de Base de Datos PostgreSQL (`migrations/001_init_v2.sql`)

```sql
-- ============================================================================
-- RadarAlertas v2.0 — Esquema Inicial Neon PostgreSQL (Idempotente)
-- Ejecutar siempre contra DATABASE_URL_DIRECT (sin -pooler)
-- ============================================================================

-- 1. TABLAS HEREDADAS (compatibles 100% con bot_cloud.py y bot_alertas.py)
CREATE TABLE IF NOT EXISTS usuarios (
    user_id BIGINT PRIMARY KEY,
    username TEXT DEFAULT '',
    first_name TEXT DEFAULT '',
    suscripcion_activa BOOLEAN DEFAULT FALSE,
    plan TEXT DEFAULT 'free',
    fecha_alta TIMESTAMPTZ DEFAULT NOW(),
    fecha_fin_suscripcion TIMESTAMPTZ,
    stripe_session_id TEXT,
    descargo_guia BOOLEAN DEFAULT FALSE,
    fecha_guia TIMESTAMPTZ,
    retargeting_enviado BOOLEAN DEFAULT FALSE,
    referido_por BIGINT,
    premio_referidos_otorgado BOOLEAN DEFAULT FALSE,
    aviso_renovacion_enviado BOOLEAN DEFAULT FALSE,
    provincia_favorita TEXT
);

CREATE TABLE IF NOT EXISTS alertas_enviadas (
    id_subasta TEXT PRIMARY KEY,
    titulo TEXT,
    precio_salida TEXT,
    fecha_envio TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS visitas_web (
    id BIGSERIAL PRIMARY KEY,
    fecha_hora TIMESTAMPTZ DEFAULT NOW(),
    fecha_dia DATE DEFAULT CURRENT_DATE,
    origen TEXT,
    pagina TEXT,
    dispositivo TEXT,
    user_agent TEXT,
    ip_hash TEXT
);
CREATE INDEX IF NOT EXISTS idx_visitas_dia ON visitas_web (fecha_dia);

CREATE TABLE IF NOT EXISTS referidos (
    id BIGSERIAL PRIMARY KEY,
    inviter_id BIGINT NOT NULL,
    invited_id BIGINT UNIQUE NOT NULL,
    fecha TIMESTAMPTZ DEFAULT NOW(),
    recompensa_entregada BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS pagos_stripe (
    session_id TEXT PRIMARY KEY,
    user_id BIGINT,
    customer_email TEXT,
    amount_total NUMERIC(10, 2),
    currency TEXT DEFAULT 'EUR',
    plan TEXT,
    tipo_producto TEXT DEFAULT 'pro_sub', -- pro_sub | audit_single | audit_pack
    id_subasta TEXT,
    fecha_pago TIMESTAMPTZ DEFAULT NOW(),
    estado TEXT DEFAULT 'completado'
);

CREATE TABLE IF NOT EXISTS cuentas_pro (
    email TEXT PRIMARY KEY,
    access_code TEXT UNIQUE NOT NULL,
    plan TEXT,
    fecha_inicio TIMESTAMPTZ DEFAULT NOW(),
    fecha_fin TIMESTAMPTZ,
    favoritos_json JSONB DEFAULT '[]'::jsonb,
    auditorias_ilimitadas BOOLEAN DEFAULT TRUE,   -- Fair-use anti-abuso: máx. 20 nuevas/día
    auditorias_hoy INTEGER DEFAULT 0,
    ultimo_dia_audit DATE DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS alertas_web (
    id BIGSERIAL PRIMARY KEY,
    destino TEXT NOT NULL,
    canal TEXT NOT NULL DEFAULT 'email',
    provincia TEXT NOT NULL DEFAULT 'todas',
    tipo TEXT NOT NULL DEFAULT 'all',
    presupuesto_max INTEGER DEFAULT 0,
    fecha_creacion TIMESTAMPTZ DEFAULT NOW(),
    activa BOOLEAN DEFAULT TRUE,
    ultimo_envio_dia TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_alertas_web_activas ON alertas_web (activa, canal, tipo);

-- ============================================================================
-- 2. NUEVAS TABLAS V2 (BLOQUE P0)
-- ============================================================================

-- 2.1 Inventario vivo de subastas para detectar transiciones EJ -> CL
CREATE TABLE IF NOT EXISTS subastas_catalogo (
    id_subasta TEXT PRIMARY KEY,
    origen TEXT NOT NULL DEFAULT 'BOE',           -- BOE | TGSS | AEAT | CONCURSAL
    tipo TEXT NOT NULL DEFAULT 'inmueble',        -- inmueble | vehiculo
    subtipo TEXT DEFAULT 'vivienda',
    estado TEXT NOT NULL DEFAULT 'EJ',            -- EJ | CL | SU | CN
    regimen_legal TEXT DEFAULT 'DESCONOCIDO',     -- LO_1_2025 | PRE_2025 | ADMINISTRATIVA_AEAT | NOTARIAL
    provincia TEXT,
    codigo_postal TEXT,
    localidad TEXT,
    referencia_catastral TEXT,
    valor_subasta NUMERIC(14, 2) DEFAULT 0,
    cantidad_reclamada NUMERIC(14, 2) DEFAULT 0,
    deposito_num NUMERIC(14, 2) DEFAULT 0,
    vivienda_habitual TEXT,
    situacion_posesoria TEXT,
    cierre_iso TIMESTAMPTZ,
    first_seen_at TIMESTAMPTZ DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_subastas_estado_cierre ON subastas_catalogo (estado, cierre_iso);

-- 2.2 MOAT: Observatorio Histórico de Precios Reales de Adjudicación
CREATE TABLE IF NOT EXISTS historico_cierres (
    id_subasta TEXT PRIMARY KEY,
    origen TEXT NOT NULL DEFAULT 'BOE',
    tipo TEXT NOT NULL DEFAULT 'inmueble',
    subtipo TEXT DEFAULT 'vivienda',
    provincia TEXT NOT NULL,
    codigo_postal TEXT,
    localidad TEXT,
    regimen_legal TEXT NOT NULL DEFAULT 'PRE_2025',
    estado_final TEXT NOT NULL DEFAULT 'CL',      -- CL (concluida) | CN (cancelada) | SU (suspendida)
    valor_subasta NUMERIC(14, 2) DEFAULT 0,
    cantidad_reclamada NUMERIC(14, 2) DEFAULT 0,
    mejor_postura_final NUMERIC(14, 2) DEFAULT 0,
    pct_adjudicacion NUMERIC(6, 2),               -- mejor_postura_final / valor_subasta * 100
    quedo_desierta BOOLEAN NOT NULL DEFAULT FALSE,
    situacion_posesoria TEXT,
    url_certificado_cierre TEXT,
    fecha_conclusion TIMESTAMPTZ,
    capturado_en TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_hist_prov_sub ON historico_cierres (provincia, subtipo, estado_final);
CREATE INDEX IF NOT EXISTS idx_hist_cp_sub ON historico_cierres (codigo_postal, subtipo);
CREATE INDEX IF NOT EXISTS idx_hist_fecha ON historico_cierres (fecha_conclusion DESC);

-- 2.3 Caché persistente Sede Electrónica del Catastro (TTL 90 días)
CREATE TABLE IF NOT EXISTS catastro_cache (
    referencia_catastral TEXT PRIMARY KEY,
    superficie_m2 NUMERIC(10, 2),
    anio_construccion INTEGER,
    uso_principal TEXT,
    clase TEXT,
    coeficiente_participacion NUMERIC(8, 4),
    direccion_catastral TEXT,
    raw_ok BOOLEAN DEFAULT TRUE,
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ DEFAULT (NOW() + INTERVAL '90 days')
);

-- 2.4 Caché compartida de Auditorías IA de Cargas (evita pagar 2 veces por el mismo PDF)
CREATE TABLE IF NOT EXISTS auditorias_ia_cache (
    id_subasta TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL DEFAULT 'v2.0',
    regimen_json JSONB NOT NULL,
    cargas_timeline_json JSONB NOT NULL,          -- Array cronológico de asientos Art. 674/657
    riesgo_global TEXT NOT NULL,                  -- BAJO | MEDIO | ALTO | CRITICO
    carga_heredada_est NUMERIC(14, 2) DEFAULT 0,
    resumen_ejecutivo TEXT,
    pdfs_leidos_json JSONB DEFAULT '[]'::jsonb,
    modelo_ia TEXT DEFAULT 'gemini-2.5-flash',
    coste_est_eur NUMERIC(8, 4) DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ DEFAULT (NOW() + INTERVAL '30 days')
);

-- 2.5 Pay-per-Audit: Cartera de créditos y derechos de acceso permanentes por expediente
CREATE TABLE IF NOT EXISTS creditos_auditoria (
    email TEXT PRIMARY KEY,
    creditos_disponibles INTEGER NOT NULL DEFAULT 0,
    creditos_consumidos INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS entitlements_auditoria (
    id BIGSERIAL PRIMARY KEY,
    stripe_session_id TEXT UNIQUE NOT NULL,
    email TEXT NOT NULL,
    id_subasta TEXT NOT NULL,
    access_token_hash TEXT NOT NULL,              -- SHA-256 del token entregado al usuario
    tipo_compra TEXT NOT NULL DEFAULT 'audit_single', -- audit_single | audit_pack5 | pro_mensual | credito_usado
    importe_eur NUMERIC(10, 2) NOT NULL DEFAULT 3.90,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_entitlements_lookup ON entitlements_auditoria (id_subasta, email);
```

---

## 3. Diseño Técnico por Módulo

### 3.1 Capa de Base de Datos Dual (`src/telegram_bot/db_adapter.py` + `database.py`)
Para evitar reescribir los 1.007 líneas de `database.py` de golpe sin tests, se introduce un adaptador ligero:
- Si `os.getenv("DATABASE_URL")` empieza por `postgres://` o `postgresql://`: usa `psycopg` v3 (`psycopg[binary,pool]`, ligero y nativo en Python 3.12/3.14 en Render) con `ConnectionPool(min_size=0, max_size=4, max_idle=60, kwargs={"row_factory": dict_row, "connect_timeout": 10})`.
- Si no existe `DATABASE_URL` (tests locales / CI): mantiene `sqlite3` con `row_factory = sqlite3.Row`.
- Helper de compatibilidad `exec_query(sql, params)`: convierte placeholders `?` → `%s` automáticamente cuando corre en Postgres y aplica `with_neon_retry` (1 reintento en frío).
- Añadir `psycopg[binary,pool]>=3.2` a `requirements_bot.txt` y `requirements.txt`.

---

### 3.2 Captura Histórica de Cierres (`src/extractores/capturar_cierres_boe.py`)
1. **Registro de activos (`actualizar_catalogo_web.py`):** en cada ejecución diaria (06:00 y 14:00 UTC), hace `UPSERT` en `subastas_catalogo` con todos los expedientes activos (`estado = 'EJ'`).
2. **Job de cierre (`capturar_cierres_boe.py`, invocado al final del cron diario):**
   - Selecciona en Neon:
     ```sql
     SELECT id_subasta, origen, tipo, subtipo, provincia, codigo_postal, localidad,
            regimen_legal, valor_subasta, cantidad_reclamada, situacion_posesoria
     FROM subastas_catalogo
     WHERE estado = 'EJ' AND cierre_iso <= NOW() - INTERVAL '2 hours'
     ORDER BY cierre_iso ASC
     LIMIT 35;
     ```
   - Para cada expediente (2 hilos respetuosos, `sleep(0.6s)`, timeout duro `45s`):
     1. Lee `detalleSubasta.php?idSub={id}&ver=1`: verifica estado (`Concluida`, `Cancelada`, `Suspendida`) y busca el enlace `verCertificadoCierre`.
     2. Si está `Concluida`, lee `detalleSubasta.php?idSub={id}&ver=5` (Pestaña Pujas): extrae *"Puja más alta"* / *"Sin pujas"*. Si no consta en HTML (caso LO 1/2025 donde solo aparece en el Certificado de Cierre), lee el PDF `verCertificadoCierre` con `pypdf` para extraer la mejor postura final.
     3. Calcula `quedo_desierta = (mejor_postura_final == 0)` y `pct_adjudicacion = round((mejor_postura_final / valor_subasta) * 100, 2)` cuando `valor_subasta > 0` y no quedó desierta.
     4. Inserta en `historico_cierres` (`ON CONFLICT DO UPDATE`) y actualiza `subastas_catalogo.estado = estado_final`.
3. **Compilación de Benchmark Estático (`docs/data/benchmarks_cierre.json`):**
   - Ejecuta 2 queries `GROUP BY` con `PERCENTILE_CONT(0.5)` en Neon (por `(provincia, subtipo)` y `(LEFT(codigo_postal, 3), subtipo)`) y exporta un JSON compacto (`< 30 KB`) que se commitea en `docs/data/benchmarks_cierre.json` para que Vercel lo sirva a `0 ms` sin tocar Neon.

---

### 3.3 Detector de Régimen LO 1/2025 y Matemática Inversa (`src/extractores/regimen_lec.py`)

#### Reglas de clasificación determinista
```python
# Prioridad estricta de reglas en detectar_regimen_legal():
# 1. Prefijo SUB-AT-* -> ADMINISTRATIVA_AEAT (5%, pujas públicas, RGR)
# 2. Prefijo SUB-NV-* / SUB-NE-* -> NOTARIAL (5%, Ley del Notariado)
# 3. Judicial SUB-JA-*:
#    ratio_dep = deposito_num / valor_subasta (si valor_subasta > 0)
#    a) Si tipo == 'inmueble' and ratio_dep >= 0.175 -> LO_1_2025 (confianza: ALTA)
#    b) Si tipo == 'vehiculo' and ratio_dep >= 0.085 -> LO_1_2025 (confianza: ALTA)
#    c) Si texto_edicto/condiciones contiene regex(r"LO\s*1/2025|car[aá]cter\s+secreto|pujas\s+secretas|no\s+se\s+informar[aá].{0,40}pujas|improrrogable") -> LO_1_2025 (confianza: ALTA)
#    d) Si fecha_inicio_ejecucion >= 2025-04-03 -> LO_1_2025 (confianza: MEDIA)
#    e) Si ratio_dep <= 0.06 -> PRE_2025 (confianza: ALTA)
#    f) Fallback -> VERIFICAR_CONDICIONES
```

#### Esquema JSON inyectado en `oportunidades.json` y `/api/auditar`
```json
"regimenLegal": {
  "codigo": "LO_1_2025",
  "etiqueta": "Puja Secreta · 20% (LO 1/2025)",
  "pujaSecreta": true,
  "depositoPct": 20,
  "diasPagoRemate": 20,
  "prorrogable": false,
  "confianza": "ALTA"
}
```

#### Fórmulas de la Calculadora Inversa (en `docs/assets/dossier-engine.js`)
- **Base imponible ITP real (Ley 11/2021):** `base_itp = Math.max(puja, vrc)` → `itp = base_itp * tasa_itp_ccaa`.
- **Costes fijos ocultos estimados:** `costes_ocultos = cargas_anteriores + ibi_4a + comunidad_42m + registro_cancelacion + plusvalia_est + reforma + coste_posesion_meses`.
- **Modo Flipping (despeje iterativo de 2 pasos por la no-linealidad `max(puja, vrc)`):**
  - Caso A (`puja <= vrc`, ITP fijo sobre VRC): `puja_max = valor_venta * (1 - margen_obj - gastos_venta) - costes_ocultos - (vrc * tasa_itp)`
  - Caso B (`puja > vrc`, ITP proporcional a puja): `puja_max = (valor_venta * (1 - margen_obj - gastos_venta) - costes_ocultos) / (1 + tasa_itp)`
  - Se toma el caso consistente con `puja_max <=> vrc`.
- **Modo Alquiler (Yield Neto objetivo `r`):**
  - `ingreso_neto_anual = alquiler_mensual * 12 * 0.82` *(descontando 18% gastos operativos/vacancia/seguro)*
  - `inversion_total_max = ingreso_neto_anual / r`
  - Se despeja `puja_max` restando `costes_ocultos` e `ITP(max(puja, vrc))`.

---

### 3.4 Integración API Catastro (`src/extractores/catastro_client.py`)
- **Endpoint oficial gratuito sin certificado:**
  `GET https://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/OVCCallejero.asmx/Consulta_DNPRC?Provincia=&Municipio=&RC={rc_14_o_20}`
- **Parsing XML (`xml.etree.ElementTree`):**
  - `<bi><debi><sfc>` → `superficie_m2` (float)
  - `<bi><debi><ant>` → `anio_construccion` (int)
  - `<bi><debi><luso>` → `uso_principal` (ej. `Residencial`, `Almacén-Estacionamiento`, `Comercial`)
  - `<bi><debi><cpt>` → `coeficiente_participacion`
  - `<bi><idbi><cn>` → `clase` (`UR` Urbano / `RU` Rústico)
- **Estrategia de caché:** antes de llamar a Catastro, consultar `catastro_cache` en Neon (`WHERE referencia_catastral = %s AND expires_at > NOW()`). Solo llama a `ovc.catastro.meh.es` en cache miss (máx. `5s` timeout, `0` reintentos bloqueantes en batch).

---

### 3.5 Flujo End-to-End Pay-per-Audit IA (`3,90 €` / Pack 5 `12,90 €` / PRO `14,90 €/mes`) y Semáforo Free

```mermaid
sequenceDiagram
    actor U as Comprador (/analizar o Ficha)
    participant FE as Frontend (Vercel)
    participant API as bot_cloud.py (Render)
    participant DB as Neon PostgreSQL
    participant ST as Stripe Checkout
    participant IA as boe_pdf_auditor + Gemini Flash
    participant RS as Resend Email

    U->>FE: Abre ficha o pega SUB-JA-2026-XXXXXX
    FE->>API: GET /api/auditar?id=SUB-JA-... (Preview gratis + Semáforo)
    API-->>FE: Datos BOE + LO 1/2025 + Catastro + Semáforo Free ("2 cargas · Riesgo posesorio")
    U->>FE: Elige 3,90 € (1 ud) | 12,90 € (Pack 5) | 14,90 €/mes (PRO Ilimitado)
    FE->>API: POST /api/checkout/auditoria {id_subasta, email, producto}
    API->>ST: Create Checkout Session (metadata: id_subasta, email, tipo=producto)
    ST-->>FE: Redirect URL Stripe Checkout
    U->>ST: Completa pago
    ST->>API: POST /webhook/stripe (Header: Stripe-Signature HMAC)
    API->>API: Verifica firma Stripe-Signature + idempotencia session_id
    API->>DB: INSERT pagos_stripe + entitlements_auditoria (+ 4 créditos si Pack 5 / activar PRO si 14,90 €)
    API->>DB: SELECT * FROM auditorias_ia_cache WHERE id_subasta=... AND expires_at > NOW()
    alt Cache MISS
        API->>IA: Descarga PDFs BOE -> pypdf / OCR Vision -> Gemini Flash JSON Schema (Cargas cronológicas)
        IA-->>API: JSON estructurado + citas literales por página
        API->>DB: INSERT auditorias_ia_cache (TTL 30d)
    end
    API->>RS: Envía email con enlace permanente (/analizar?id=...&token=...) + saldo de créditos
    ST-->>FE: Redirige a /analizar?id=SUB-...&session_id=cs_...
    FE->>API: GET /api/auditar/desbloqueada?id=...&session_id=...
    API->>DB: Valida entitlement (o consume 1 crédito / valida PRO) + devuelve auditorias_ia_cache
    API-->>FE: Dossier Jurídico-Financiero Completo + Botón PDF
```

*(Además se añade `POST /api/auditar/canjear-credito` para que usuarios con saldo en `creditos_auditoria` del Pack 5 o con `cuentas_pro` activa desbloqueen expedientes en 1 clic sin pasar por Stripe).*

#### Especificación de Seguridad y Control de Costes del Motor IA
1. **Verificación criptográfica obligatoria en `/webhook/stripe`:** validar cabecera `Stripe-Signature` con `HMAC-SHA256(STRIPE_WEBHOOK_SECRET, f"{timestamp}.{raw_body}")` y tolerancia `±300s` (cierra el riesgo de falsificación de webhooks que existía en v1).
2. **Motor Híbrido OCR+LLM (`src/extractores/auditor_ia_cargas.py`):**
   - Usa `pypdf` primero (gratis). Solo si un PDF tiene `< 120 chars/página` (PDF escaneado), renderiza máx. 6 páginas clave a JPEG 150 DPI con `pypdfium2`/`pymupdf` y las envía a **Gemini 2.5 Flash** (`response_mime_type="application/json"` con JSON Schema estricto de asientos cronológicos).
   - **Coste estimado por auditoría no cacheada:** `$0,004 – $0,025` (`< 0,03 €`). Si 2 o más usuarios compran la auditoría del mismo piso, el 2º lee de `auditorias_ia_cache` a **`0,00 €`**.
   - **Aviso legal obligatorio en UI y PDF:** cada asiento incluye cita textual + nº de página del PDF oficial + disclaimer de herramienta de apoyo técnico (no sustituye asesoramiento letrado).

---

## 4. Variables de Entorno Requeridas (Render & GitHub Actions)

| Variable | Dónde | Propósito |
| :--- | :--- | :--- |
| `DATABASE_URL` | Render | Cadena Neon **pooled (`-pooler`)** para `bot_cloud.py` |
| `DATABASE_URL_DIRECT` | GitHub Actions & local | Cadena Neon **directa** para migraciones y ETL batch |
| `STRIPE_SECRET_KEY` | Render | Crear Checkout Sessions dinámicas (`POST /api/checkout/auditoria`) |
| `STRIPE_WEBHOOK_SECRET` | Render | Validar firma HMAC `Stripe-Signature` en `/webhook/stripe` |
| `STRIPE_PRICE_AUDIT_SINGLE` | Render | Price ID de Stripe para Desbloqueo Individual (`3,90 €`) |
| `STRIPE_PRICE_AUDIT_PACK5` | Render | Price ID de Stripe para Pack 5 Auditorías (`12,90 €` · `2,58 €/ud.`) |
| `STRIPE_PRICE_PRO_MONTHLY` | Render | Price ID de Stripe para Suscripción PRO Ilimitada (`14,90 €/mes`) |
| `GEMINI_API_KEY` | Render | Motor OCR+LLM JSON Schema para `auditor_ia_cargas.py` |
| `AUDIT_TOKEN_SECRET` | Render | Secreto HMAC para firmar `access_token` permanentes |

---

## 5. Plan de Ejecución por Sprints Atómicos (Checklist para `*dev`)

### Sprint 1 — Neon PostgreSQL + Captura Histórica de Cierres
* **Archivos a crear/modificar:**
  - `migrations/001_init_v2.sql` *(crear)*
  - `src/telegram_bot/db_adapter.py` *(crear)* + `src/telegram_bot/database.py` *(adaptar a Neon/SQLite dual)*
  - `src/extractores/capturar_cierres_boe.py` *(crear)*
  - `src/extractores/actualizar_catalogo_web.py` *(hacer upsert en `subastas_catalogo` y llamar a `capturar_cierres_boe`)*
  - `requirements_bot.txt` + `requirements.txt` *(añadir `psycopg[binary,pool]`)*
  - `.github/workflows/actualizar_web_diaria.yml` *(inyectar `DATABASE_URL_DIRECT` y commitear `docs/data/benchmarks_cierre.json`)*
* **Verificación obligatoria:**
  - `pytest tests/test_db_adapter.py` (ambos modos: SQLite in-memory y Neon branch de pruebas).
  - Ejecutar `capturar_cierres_boe.py` contra 5 subastas reales cerradas y verificar filas en `historico_cierres` + generación válida de `docs/data/benchmarks_cierre.json`.

### Sprint 2 — Detector LO 1/2025 + Calculadora Inversa + Benchmark UI
* **Archivos a crear/modificar:**
  - `src/extractores/regimen_lec.py` *(crear)*
  - `src/extractores/boe_inmuebles.py`, `boe_vehiculos.py`, `boe_pdf_auditor.py` *(inyectar `regimenLegal`)*
  - `docs/assets/dossier-engine.js` *(badges LO 1/2025, Calculadora Inversa Flip/Alquiler, Semáforo Art. 670 y tarjeta Benchmark Histórico desde `benchmarks_cierre.json`)*
* **Verificación obligatoria:**
  - `pytest tests/test_regimen_lec.py` (≥ 12 casos: 5%, 20%, 10% muebles, AEAT, notarial, texto edicto LO 1/2025, casos límite).
  - Verificación E2E en navegador comprobando cálculo en vivo sin errores de consola.

### Sprint 3 — Cliente Catastro (`Consulta_DNPRC`) + Motor Fiscal VRC/ITP + Afecciones
* **Archivos a crear/modificar:**
  - `src/extractores/catastro_client.py` *(crear con caché `catastro_cache` en Neon)*
  - `src/extractores/boe_inmuebles.py` + `bot_cloud.py` (`_auditar_expediente_web_sync`) *(enriquecer con Catastro)*
  - `docs/assets/dossier-engine.js` *(input VRC + alerta fiscal Ley 11/2021 `max(puja, VRC)` + desglose IBI 4 años, Comunidad 42m, Plusvalía y Registro en UI y PDF)*
* **Verificación obligatoria:**
  - `pytest tests/test_catastro_client.py` (XML real mockeado + 1 test de integración con RC real + verificación de cache hit).
  - Comprobar alerta roja cuando `VRC > Puja` y cálculo correcto del tipo efectivo de ITP por CCAA.

### Sprint 4 — Semáforo Free + Pay-per-Audit (`3,90 €` / Pack 5 `12,90 €` / PRO `14,90 €/mes`) + Motor OCR/LLM
* **Archivos a crear/modificar:**
  - `src/extractores/auditor_ia_cargas.py` *(crear: `pypdf` + fallback visión Gemini Flash + JSON Schema cronológico Art. 674/657 + caché `auditorias_ia_cache`)*
  - `src/telegram_bot/bot_cloud.py` *(añadir `POST /api/checkout/auditoria` con 3 productos, `POST /api/auditar/canjear-credito`, `GET /api/auditar/desbloqueada`, firma HMAC `Stripe-Signature` en `/webhook/stripe`, email Resend de entrega + saldo)*
  - `docs/analizar.html` + `docs/assets/dossier-engine.js` *(Semáforo de Riesgo gratuito en ficha → 3 opciones de desbloqueo `3,90 €` / `12,90 €` / `14,90 €/mes` → polling post-checkout → render cronológico de cargas + PDF)*
* **Verificación obligatoria:**
  - `pytest tests/test_stripe_pay_per_audit.py` (firma HMAC válida/inválida, idempotencia doble webhook, cache hit `0 €`).
  - Prueba completa con **Stripe Test Mode** (tarjeta `4242...`) desde `/analizar` hasta desbloqueo en pantalla + recepción del email Resend.
