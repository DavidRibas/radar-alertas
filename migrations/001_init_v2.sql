-- ============================================================================
-- RadarAlertas v2.0 — Migración Inicial Neon PostgreSQL (Idempotente)
-- Ejecutar siempre contra DATABASE_URL_DIRECT (sin sufijo -pooler)
-- ============================================================================

-- 1. TABLAS HEREDADAS (tipos 100% compatibles con database.py legacy y v2)
CREATE TABLE IF NOT EXISTS usuarios (
    user_id BIGINT PRIMARY KEY,
    username TEXT DEFAULT '',
    first_name TEXT DEFAULT '',
    suscripcion_activa INTEGER DEFAULT 0,
    plan TEXT DEFAULT 'free',
    fecha_alta TEXT,
    fecha_fin_suscripcion TEXT,
    stripe_session_id TEXT,
    descargo_guia INTEGER DEFAULT 0,
    fecha_guia TEXT,
    retargeting_enviado INTEGER DEFAULT 0,
    referido_por BIGINT,
    premio_referidos_otorgado INTEGER DEFAULT 0,
    aviso_renovacion_enviado INTEGER DEFAULT 0,
    provincia_favorita TEXT
);

CREATE TABLE IF NOT EXISTS alertas_enviadas (
    id_subasta TEXT PRIMARY KEY,
    titulo TEXT,
    precio_salida TEXT,
    fecha_envio TEXT
);

CREATE TABLE IF NOT EXISTS visitas_web (
    id BIGSERIAL PRIMARY KEY,
    fecha_hora TEXT,
    fecha_dia TEXT,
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
    fecha TEXT,
    recompensa_entregada INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS pagos_stripe (
    session_id TEXT PRIMARY KEY,
    user_id BIGINT,
    customer_email TEXT,
    amount_total DOUBLE PRECISION,
    currency TEXT DEFAULT 'EUR',
    plan TEXT,
    tipo_producto TEXT DEFAULT 'pro_sub',
    id_subasta TEXT,
    fecha_pago TEXT,
    estado TEXT DEFAULT 'completado'
);

CREATE TABLE IF NOT EXISTS cuentas_pro (
    email TEXT PRIMARY KEY,
    access_code TEXT UNIQUE NOT NULL,
    plan TEXT,
    fecha_inicio TEXT,
    fecha_fin TEXT,
    favoritos_json TEXT DEFAULT '[]',
    auditorias_ilimitadas INTEGER DEFAULT 1,
    auditorias_hoy INTEGER DEFAULT 0,
    ultimo_dia_audit TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS alertas_web (
    id BIGSERIAL PRIMARY KEY,
    destino TEXT NOT NULL,
    canal TEXT NOT NULL DEFAULT 'email',
    provincia TEXT NOT NULL DEFAULT 'todas',
    tipo TEXT NOT NULL DEFAULT 'all',
    presupuesto_max INTEGER DEFAULT 0,
    fecha_creacion TEXT,
    activa INTEGER DEFAULT 1,
    ultimo_envio_dia TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_alertas_web_activas ON alertas_web (activa, canal, tipo);

-- ============================================================================
-- 2. NUEVAS TABLAS V2 (BLOQUE P0 — MOAT HISTÓRICO, CATASTRO Y PAY-PER-AUDIT)
-- ============================================================================

-- 2.1 Inventario vivo de subastas para detectar transiciones EJ -> CL / SU / CN
CREATE TABLE IF NOT EXISTS subastas_catalogo (
    id_subasta TEXT PRIMARY KEY,
    origen TEXT NOT NULL DEFAULT 'BOE',
    tipo TEXT NOT NULL DEFAULT 'inmueble',
    subtipo TEXT DEFAULT 'vivienda',
    estado TEXT NOT NULL DEFAULT 'EJ',
    regimen_legal TEXT DEFAULT 'DESCONOCIDO',
    provincia TEXT,
    codigo_postal TEXT,
    localidad TEXT,
    referencia_catastral TEXT,
    valor_subasta DOUBLE PRECISION DEFAULT 0,
    cantidad_reclamada DOUBLE PRECISION DEFAULT 0,
    deposito_num DOUBLE PRECISION DEFAULT 0,
    vivienda_habitual TEXT,
    situacion_posesoria TEXT,
    cierre_iso TEXT,
    first_seen_at TIMESTAMPTZ DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_subastas_estado_cierre ON subastas_catalogo (estado, cierre_iso);

-- 2.2 MOAT: Observatorio Histórico de Precios Reales de Adjudicación BOE
CREATE TABLE IF NOT EXISTS historico_cierres (
    id_subasta TEXT PRIMARY KEY,
    origen TEXT NOT NULL DEFAULT 'BOE',
    tipo TEXT NOT NULL DEFAULT 'inmueble',
    subtipo TEXT DEFAULT 'vivienda',
    provincia TEXT NOT NULL,
    codigo_postal TEXT,
    localidad TEXT,
    regimen_legal TEXT NOT NULL DEFAULT 'PRE_2025',
    estado_final TEXT NOT NULL DEFAULT 'CL',
    valor_subasta DOUBLE PRECISION DEFAULT 0,
    cantidad_reclamada DOUBLE PRECISION DEFAULT 0,
    mejor_postura_final DOUBLE PRECISION DEFAULT 0,
    pct_adjudicacion DOUBLE PRECISION,
    quedo_desierta INTEGER NOT NULL DEFAULT 0,
    situacion_posesoria TEXT,
    url_certificado_cierre TEXT,
    fecha_conclusion TEXT,
    capturado_en TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_hist_prov_sub ON historico_cierres (provincia, subtipo, estado_final);
CREATE INDEX IF NOT EXISTS idx_hist_cp_sub ON historico_cierres (codigo_postal, subtipo);
CREATE INDEX IF NOT EXISTS idx_hist_fecha ON historico_cierres (fecha_conclusion DESC);

-- 2.3 Caché persistente Sede Electrónica del Catastro (TTL 90 días)
CREATE TABLE IF NOT EXISTS catastro_cache (
    referencia_catastral TEXT PRIMARY KEY,
    superficie_m2 DOUBLE PRECISION,
    anio_construccion INTEGER,
    uso_principal TEXT,
    clase TEXT,
    coeficiente_participacion DOUBLE PRECISION,
    direccion_catastral TEXT,
    raw_ok INTEGER DEFAULT 1,
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ DEFAULT (NOW() + INTERVAL '90 days')
);

-- 2.4 Caché compartida de Auditorías IA de Cargas (TTL 30 días, coste marginal 0 €)
CREATE TABLE IF NOT EXISTS auditorias_ia_cache (
    id_subasta TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL DEFAULT 'v2.0',
    regimen_json JSONB NOT NULL,
    cargas_timeline_json JSONB NOT NULL,
    riesgo_global TEXT NOT NULL,
    carga_heredada_est DOUBLE PRECISION DEFAULT 0,
    resumen_ejecutivo TEXT,
    pdfs_leidos_json JSONB DEFAULT '[]'::jsonb,
    modelo_ia TEXT DEFAULT 'gemini-2.5-flash',
    coste_est_eur DOUBLE PRECISION DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ DEFAULT (NOW() + INTERVAL '30 days')
);

-- 2.5 Pay-per-Audit: Cartera de créditos (Pack 5) y entitlements permanentes (3,90 € / PRO)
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
    access_token_hash TEXT NOT NULL,
    tipo_compra TEXT NOT NULL DEFAULT 'audit_single',
    importe_eur DOUBLE PRECISION NOT NULL DEFAULT 3.90,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_entitlements_lookup ON entitlements_auditoria (id_subasta, email);

-- 2.6 Verificación antifraude de 3 desbloqueos gratis por email (código 6 dígitos)
CREATE TABLE IF NOT EXISTS trial_verificaciones (
    email_canon TEXT PRIMARY KEY,
    email_original TEXT NOT NULL,
    codigo_hash TEXT NOT NULL,
    ip_hash TEXT DEFAULT '',
    verificado INTEGER NOT NULL DEFAULT 0,
    intentos INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_trial_ip ON trial_verificaciones (ip_hash, verificado);

-- 2.7 Watchlist de expedientes (recordatorio automático 24h antes del cierre)
CREATE TABLE IF NOT EXISTS watchlist_subastas (
    id BIGSERIAL PRIMARY KEY,
    email TEXT NOT NULL,
    id_subasta TEXT NOT NULL,
    titulo TEXT DEFAULT '',
    cierre_iso TEXT DEFAULT '',
    notificado_24h INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (email, id_subasta)
);
CREATE INDEX IF NOT EXISTS idx_watchlist_pendientes ON watchlist_subastas (notificado_24h, cierre_iso);

-- 2.8 Captación de leads B2B cualificados (Abogado subastas, Broker hipotecario, Posesión)
CREATE TABLE IF NOT EXISTS leads_b2b (
    id BIGSERIAL PRIMARY KEY,
    email TEXT NOT NULL,
    telefono TEXT DEFAULT '',
    nombre TEXT DEFAULT '',
    servicio TEXT NOT NULL,
    id_subasta TEXT DEFAULT '',
    provincia TEXT DEFAULT '',
    valor_subasta DOUBLE PRECISION DEFAULT 0,
    notas TEXT DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'nuevo',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_leads_b2b_estado ON leads_b2b (estado, servicio);

-- 2.9 Efecto Red: Radar de Campo colaborativo (+1 crédito gratis al aportar reporte)
CREATE TABLE IF NOT EXISTS radar_campo_notas (
    id BIGSERIAL PRIMARY KEY,
    id_subasta TEXT NOT NULL,
    email TEXT NOT NULL,
    estado_fachada TEXT DEFAULT '',
    ocupacion_observada TEXT DEFAULT '',
    comentario TEXT NOT NULL,
    verificado INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (id_subasta, email)
);
CREATE INDEX IF NOT EXISTS idx_radar_campo_sub ON radar_campo_notas (id_subasta, verificado);

-- 2.10 Efecto Red: Tablón de Cesiones de Remate (Art. 647.3 LEC)
CREATE TABLE IF NOT EXISTS cesiones_remate (
    id BIGSERIAL PRIMARY KEY,
    id_subasta TEXT NOT NULL,
    provincia TEXT NOT NULL,
    titulo TEXT NOT NULL,
    precio_cesion DOUBLE PRECISION NOT NULL DEFAULT 0,
    valor_mercado DOUBLE PRECISION DEFAULT 0,
    email_cedente TEXT NOT NULL,
    telefono_cedente TEXT DEFAULT '',
    notas TEXT DEFAULT '',
    publicado INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_cesiones_pub ON cesiones_remate (publicado, created_at DESC);
