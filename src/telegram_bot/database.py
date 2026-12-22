"""
Capa de persistencia dual (Neon PostgreSQL en producción + SQLite local en desarrollo/tests).
Gestiona usuarios, membresías, alertas, inventario vivo y el Observatorio Histórico de Cierres.
"""
import os
import json
import sqlite3
import statistics
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict

from src.telegram_bot.db_adapter import (
    es_postgres,
    obtener_conexion_dual,
    ejecutar_migraciones_postgres,
)

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "radar_usuarios.db"
DB_PATH.parent.mkdir(exist_ok=True)

def obtener_conexion():
    return obtener_conexion_dual(DB_PATH)

def inicializar_bd():
    """Crea las tablas necesarias (v1 + v2) en Neon PostgreSQL o SQLite local."""
    if es_postgres():
        try:
            ejecutar_migraciones_postgres()
            print("✅ Esquema v2 inicializado/verificado en Neon PostgreSQL.")
            return
        except Exception as e:
            print(f"⚠️ Error ejecutando migraciones en Neon PostgreSQL: {e}")
            raise

    conn = obtener_conexion()
    cursor = conn.cursor()

    # 1. Tabla de usuarios y suscripciones
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        suscripcion_activa INTEGER DEFAULT 0,
        plan TEXT DEFAULT 'free',
        fecha_alta TEXT,
        fecha_fin_suscripcion TEXT,
        stripe_session_id TEXT
    );
    """)

    # 2. Tabla de histórico de alertas enviadas
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alertas_enviadas (
        id_subasta TEXT PRIMARY KEY,
        titulo TEXT,
        precio_salida TEXT,
        fecha_envio TEXT
    );
    """)

    # 3. Tabla de analítica y visitas web
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visitas_web (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha_hora TEXT,
        fecha_dia TEXT,
        origen TEXT,
        pagina TEXT,
        dispositivo TEXT,
        user_agent TEXT,
        ip_hash TEXT
    );
    """)

    # Columnas opcionales para retargeting inteligente y referidos
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN descargo_guia INTEGER DEFAULT 0;")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN fecha_guia TEXT;")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN retargeting_enviado INTEGER DEFAULT 0;")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN referido_por INTEGER DEFAULT NULL;")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN premio_referidos_otorgado INTEGER DEFAULT 0;")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN aviso_renovacion_enviado INTEGER DEFAULT 0;")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN provincia_favorita TEXT;")
    except Exception:
        pass

    # 4. Tabla de referidos y afiliados virales
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS referidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        inviter_id INTEGER,
        invited_id INTEGER UNIQUE,
        fecha TEXT,
        recompensa_entregada INTEGER DEFAULT 0
    );
    """)

    # 3. Tabla de pagos y transacciones de Stripe
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pagos_stripe (
        session_id TEXT PRIMARY KEY,
        user_id INTEGER,
        customer_email TEXT,
        amount_total REAL,
        currency TEXT,
        plan TEXT,
        fecha_pago TEXT,
        estado TEXT DEFAULT 'completado'
    );
    """)

    # 5. Tabla de cuentas PRO multi-dispositivo y favoritos sincronizados
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cuentas_pro (
        email TEXT PRIMARY KEY,
        access_code TEXT UNIQUE,
        plan TEXT,
        fecha_inicio TEXT,
        fecha_fin TEXT,
        favoritos_json TEXT DEFAULT '[]',
        auditorias_ilimitadas INTEGER DEFAULT 1,
        auditorias_hoy INTEGER DEFAULT 0,
        ultimo_dia_audit TEXT DEFAULT ''
    );
    """)
    for col_pro in (
        "ALTER TABLE cuentas_pro ADD COLUMN auditorias_ilimitadas INTEGER DEFAULT 1;",
        "ALTER TABLE cuentas_pro ADD COLUMN auditorias_hoy INTEGER DEFAULT 0;",
        "ALTER TABLE cuentas_pro ADD COLUMN ultimo_dia_audit TEXT DEFAULT '';",
    ):
        try:
            cursor.execute(col_pro)
        except Exception:
            pass

    # 6. Tabla de alertas personalizadas creadas desde la web
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alertas_web (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        destino TEXT,
        canal TEXT,
        provincia TEXT,
        tipo TEXT,
        presupuesto_max INTEGER DEFAULT 0,
        fecha_creacion TEXT,
        activa INTEGER DEFAULT 1,
        ultimo_envio_dia TEXT DEFAULT ''
    );
    """)
    for col_sql in [
        "ALTER TABLE alertas_web ADD COLUMN activa INTEGER DEFAULT 1;",
        "ALTER TABLE alertas_web ADD COLUMN ultimo_envio_dia TEXT DEFAULT '';"
    ]:
        try:
            cursor.execute(col_sql)
        except Exception:
            pass

    # --- TABLAS V2 (Paridad completa SQLite <-> Neon PostgreSQL) ---
    cursor.execute("""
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
        valor_subasta REAL DEFAULT 0,
        cantidad_reclamada REAL DEFAULT 0,
        deposito_num REAL DEFAULT 0,
        vivienda_habitual TEXT,
        situacion_posesoria TEXT,
        cierre_iso TEXT,
        first_seen_at TEXT,
        last_seen_at TEXT
    );
    """)
    cursor.execute("""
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
        valor_subasta REAL DEFAULT 0,
        cantidad_reclamada REAL DEFAULT 0,
        mejor_postura_final REAL DEFAULT 0,
        pct_adjudicacion REAL,
        quedo_desierta INTEGER NOT NULL DEFAULT 0,
        situacion_posesoria TEXT,
        url_certificado_cierre TEXT,
        fecha_conclusion TEXT,
        capturado_en TEXT
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS catastro_cache (
        referencia_catastral TEXT PRIMARY KEY,
        superficie_m2 REAL,
        anio_construccion INTEGER,
        uso_principal TEXT,
        clase TEXT,
        coeficiente_participacion REAL,
        direccion_catastral TEXT,
        raw_ok INTEGER DEFAULT 1,
        fetched_at TEXT,
        expires_at TEXT
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS auditorias_ia_cache (
        id_subasta TEXT PRIMARY KEY,
        schema_version TEXT NOT NULL DEFAULT 'v2.0',
        regimen_json TEXT NOT NULL,
        cargas_timeline_json TEXT NOT NULL,
        riesgo_global TEXT NOT NULL,
        carga_heredada_est REAL DEFAULT 0,
        resumen_ejecutivo TEXT,
        pdfs_leidos_json TEXT DEFAULT '[]',
        modelo_ia TEXT DEFAULT 'gemini-2.5-flash',
        coste_est_eur REAL DEFAULT 0,
        created_at TEXT,
        expires_at TEXT
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS creditos_auditoria (
        email TEXT PRIMARY KEY,
        creditos_disponibles INTEGER NOT NULL DEFAULT 0,
        creditos_consumidos INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS entitlements_auditoria (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        stripe_session_id TEXT UNIQUE NOT NULL,
        email TEXT NOT NULL,
        id_subasta TEXT NOT NULL,
        access_token_hash TEXT NOT NULL,
        tipo_compra TEXT NOT NULL DEFAULT 'audit_single',
        importe_eur REAL NOT NULL DEFAULT 3.90,
        created_at TEXT
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trial_verificaciones (
        email_canon TEXT PRIMARY KEY,
        email_original TEXT NOT NULL,
        codigo_hash TEXT NOT NULL,
        ip_hash TEXT DEFAULT '',
        verificado INTEGER NOT NULL DEFAULT 0,
        intentos INTEGER NOT NULL DEFAULT 0,
        created_at TEXT,
        expires_at TEXT
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS watchlist_subastas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL,
        id_subasta TEXT NOT NULL,
        titulo TEXT DEFAULT '',
        cierre_iso TEXT DEFAULT '',
        notificado_24h INTEGER NOT NULL DEFAULT 0,
        created_at TEXT,
        UNIQUE (email, id_subasta)
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leads_b2b (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL,
        telefono TEXT DEFAULT '',
        nombre TEXT DEFAULT '',
        servicio TEXT NOT NULL,
        id_subasta TEXT DEFAULT '',
        provincia TEXT DEFAULT '',
        valor_subasta REAL DEFAULT 0,
        notas TEXT DEFAULT '',
        estado TEXT NOT NULL DEFAULT 'nuevo',
        created_at TEXT
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS radar_campo_notas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_subasta TEXT NOT NULL,
        email TEXT NOT NULL,
        estado_fachada TEXT DEFAULT '',
        ocupacion_observada TEXT DEFAULT '',
        comentario TEXT NOT NULL,
        verificado INTEGER NOT NULL DEFAULT 1,
        created_at TEXT,
        UNIQUE (id_subasta, email)
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cesiones_remate (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_subasta TEXT NOT NULL,
        provincia TEXT NOT NULL,
        titulo TEXT NOT NULL,
        precio_cesion REAL NOT NULL DEFAULT 0,
        valor_mercado REAL DEFAULT 0,
        email_cedente TEXT NOT NULL,
        telefono_cedente TEXT DEFAULT '',
        notas TEXT DEFAULT '',
        publicado INTEGER NOT NULL DEFAULT 1,
        created_at TEXT
    );
    """)

    conn.commit()
    conn.close()
    print("✅ Base de datos SQLite (esquema v2 completo) inicializada en data/radar_usuarios.db")

def registrar_o_actualizar_usuario(user_id: int, username: Optional[str], first_name: str):
    """Guarda al usuario al hacer /start si no existía."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    ahora = datetime.now().isoformat()
    cursor.execute("""
    INSERT INTO usuarios (user_id, username, first_name, fecha_alta)
    VALUES (?, ?, ?, ?)
    ON CONFLICT(user_id) DO UPDATE SET
        username=excluded.username,
        first_name=excluded.first_name;
    """, (user_id, username or "", first_name, ahora))
    conn.commit()
    conn.close()

def activar_suscripcion_vip(user_id: int, plan: str = "mensual_15e", dias: int = 30):
    """Activa el pase VIP por 30 días tras confirmar el pago."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    fecha_fin = (datetime.now() + timedelta(days=dias)).isoformat()
    cursor.execute("""
    UPDATE usuarios
    SET suscripcion_activa = 1, plan = ?, fecha_fin_suscripcion = ?, aviso_renovacion_enviado = 0
    WHERE user_id = ?;
    """, (plan, fecha_fin, user_id))
    conn.commit()
    conn.close()
    print(f"⭐ Suscripción VIP activada para el usuario {user_id} hasta {fecha_fin}")

def desactivar_suscripcion_vip(user_id: int):
    """Cancela el acceso VIP (por baja voluntaria o fallo de pago)."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE usuarios
    SET suscripcion_activa = 0, plan = 'free'
    WHERE user_id = ?;
    """, (user_id,))
    conn.commit()
    conn.close()
    print(f"❌ Suscripción VIP cancelada para el usuario {user_id}")

def obtener_estado_usuario(user_id: int) -> Optional[Dict]:
    """Consulta si el usuario es VIP y cuándo le caduca la suscripción."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE user_id = ?;", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def registrar_alerta_enviada(id_subasta: str, titulo: str, precio_salida: str):
    """Marca una subasta como ya notificada para no duplicarla."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    ahora = datetime.now().isoformat()
    cursor.execute("""
    INSERT INTO alertas_enviadas (id_subasta, titulo, precio_salida, fecha_envio)
    VALUES (?, ?, ?, ?)
    ON CONFLICT (id_subasta) DO NOTHING;
    """, (id_subasta, titulo, precio_salida, ahora))
    conn.commit()
    conn.close()

def registrar_descarga_guia(user_id: int):
    """Registra la fecha en que el usuario descargó la guía para retargeting."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    ahora = datetime.now().isoformat()
    cursor.execute("""
    UPDATE usuarios 
    SET descargo_guia = 1, fecha_guia = ?
    WHERE user_id = ?;
    """, (ahora, user_id))
    conn.commit()
    conn.close()

def obtener_usuarios_para_retargeting() -> List[Dict]:
    """Busca usuarios que descargaron la guía hace más de 20h, no son VIP y no recibieron retargeting."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    limite_iso = (datetime.now() - timedelta(hours=20)).isoformat()
    cursor.execute("""
    SELECT user_id, username, first_name 
    FROM usuarios 
    WHERE descargo_guia = 1 
      AND suscripcion_activa = 0 
      AND retargeting_enviado = 0
      AND fecha_guia IS NOT NULL
      AND fecha_guia <= ?;
    """, (limite_iso,))
    filas = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return filas

def marcar_retargeting_enviado(user_id: int):
    """Marca que el usuario ya recibió el mensaje de seguimiento para no molestarle más."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE usuarios 
    SET retargeting_enviado = 1 
    WHERE user_id = ?;
    """, (user_id,))
    conn.commit()
    conn.close()

def registrar_pago_stripe(session_id: str, user_id: Optional[int], email: str, amount: float, currency: str, plan: str):
    """Guarda en SQLite la confirmación del pago recibido vía Webhook de Stripe."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    ahora = datetime.now().isoformat()
    cursor.execute("""
    INSERT INTO pagos_stripe (session_id, user_id, customer_email, amount_total, currency, plan, fecha_pago, estado)
    VALUES (?, ?, ?, ?, ?, ?, ?, 'completado')
    ON CONFLICT (session_id) DO UPDATE SET
        user_id=excluded.user_id,
        customer_email=excluded.customer_email,
        amount_total=excluded.amount_total,
        currency=excluded.currency,
        plan=excluded.plan,
        fecha_pago=excluded.fecha_pago,
        estado='completado';
    """, (session_id, user_id, email, amount, currency, plan, ahora))
    conn.commit()
    conn.close()

def registrar_referido(inviter_id: int, invited_id: int) -> Dict:
    """
    Registra que un nuevo usuario (invited_id) se unió gracias a (inviter_id).
    Evita auto-invitaciones y duplicados.
    Retorna el estado de la operación y el total acumulado por el invitador.
    """
    if inviter_id == invited_id:
        return {"valido": False, "motivo": "auto_invitacion"}

    conn = obtener_conexion()
    cursor = conn.cursor()

    # Comprobar si ya existe en la tabla de referidos
    cursor.execute("SELECT inviter_id FROM referidos WHERE invited_id = ?;", (invited_id,))
    existe = cursor.fetchone()
    if existe:
        conn.close()
        return {"valido": False, "motivo": "ya_referido"}

    ahora = datetime.now().isoformat()
    try:
        cursor.execute("""
        INSERT INTO referidos (inviter_id, invited_id, fecha, recompensa_entregada)
        VALUES (?, ?, ?, 0);
        """, (inviter_id, invited_id, ahora))

        cursor.execute("""
        UPDATE usuarios SET referido_por = ? WHERE user_id = ?;
        """, (inviter_id, invited_id))

        # Contar cuántos referidos lleva el invitador
        cursor.execute("SELECT COUNT(*) FROM referidos WHERE inviter_id = ?;", (inviter_id,))
        total_referidos = cursor.fetchone()[0]

        cursor.execute("SELECT premio_referidos_otorgado FROM usuarios WHERE user_id = ?;", (inviter_id,))
        fila_user = cursor.fetchone()
        premio_otorgado = (fila_user[0] == 1) if fila_user else False

        conn.commit()
        conn.close()

        desbloquea_premio = (total_referidos >= 3) and (not premio_otorgado)

        return {
            "valido": True,
            "total_referidos": total_referidos,
            "desbloquea_premio": desbloquea_premio
        }
    except Exception as e:
        conn.close()
        return {"valido": False, "motivo": str(e)}

def obtener_estadisticas_referidos(user_id: int) -> Dict:
    """Devuelve los referidos conseguidos por un usuario y si ya ha cobrado su mes VIP gratis."""
    conn = obtener_conexion()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM referidos WHERE inviter_id = ?;", (user_id,))
    total = cursor.fetchone()[0]

    cursor.execute("SELECT premio_referidos_otorgado, suscripcion_activa, fecha_fin_suscripcion FROM usuarios WHERE user_id = ?;", (user_id,))
    row = cursor.fetchone()
    premio = False
    vip_activo = False
    fecha_fin = None
    if row:
        premio = bool(row[0])
        vip_activo = bool(row[1])
        fecha_fin = row[2]

    conn.close()
    return {
        "total_referidos": total,
        "premio_otorgado": premio,
        "faltan": max(0, 3 - total),
        "vip_activo": vip_activo,
        "fecha_fin": fecha_fin
    }

def marcar_premio_referidos_entregado(user_id: int):
    """Marca en la ficha del usuario que ya se le entregó su mes gratis por referidos."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET premio_referidos_otorgado = 1 WHERE user_id = ?;", (user_id,))
    cursor.execute("UPDATE referidos SET recompensa_entregada = 1 WHERE inviter_id = ?;", (user_id,))
    conn.commit()
    conn.close()

def obtener_usuarios_para_recordatorio_renovacion() -> List[Dict]:
    """Devuelve usuarios activos cuya suscripción vence en los próximos 3 días y no han sido avisados."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    ahora = datetime.now()
    limite_aviso = (ahora + timedelta(days=3)).isoformat()
    ahora_iso = ahora.isoformat()

    cursor.execute("""
    SELECT user_id, first_name, username, plan, fecha_fin_suscripcion
    FROM usuarios
    WHERE suscripcion_activa = 1
      AND fecha_fin_suscripcion <= ?
      AND fecha_fin_suscripcion > ?
      AND (aviso_renovacion_enviado = 0 OR aviso_renovacion_enviado IS NULL);
    """, (limite_aviso, ahora_iso))

    filas = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return filas

def marcar_aviso_renovacion_enviado(user_id: int):
    """Marca que ya se avisó al usuario sobre el vencimiento próximo de su suscripción."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET aviso_renovacion_enviado = 1 WHERE user_id = ?;", (user_id,))
    conn.commit()
    conn.close()

def procesar_suscripciones_vencidas() -> List[Dict]:
    """Detecta suscripciones que han llegado a su fecha fin y las pasa a estado inactivo."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    ahora_iso = datetime.now().isoformat()
    cursor.execute("""
    SELECT user_id, first_name, username, plan
    FROM usuarios
    WHERE suscripcion_activa = 1
      AND fecha_fin_suscripcion < ?;
    """, (ahora_iso,))
    vencidos = [dict(row) for row in cursor.fetchall()]

    if vencidos:
        cursor.execute("""
        UPDATE usuarios
        SET suscripcion_activa = 0
        WHERE suscripcion_activa = 1
          AND fecha_fin_suscripcion < ?;
        """, (ahora_iso,))
        conn.commit()
    conn.close()
    return vencidos

def guardar_provincia_favorita(user_id: int, provincia: str):
    """Guarda la provincia preferida del usuario para enviarle alertas personalizadas."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE usuarios 
        SET provincia_favorita = ?
        WHERE user_id = ?;
    """, (provincia, user_id))
    conn.commit()
    conn.close()

def obtener_provincia_favorita(user_id: int) -> Optional[str]:
    """Obtiene la provincia configurada por el usuario."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT provincia_favorita FROM usuarios WHERE user_id = ?;", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row and row[0] else None

def obtener_usuarios_por_provincia(provincia: str) -> List[int]:
    """Devuelve los IDs de los usuarios que han activado alertas para esa provincia."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT user_id FROM usuarios 
        WHERE LOWER(provincia_favorita) = LOWER(?);
    """, (provincia,))
    filas = cursor.fetchall()
    conn.close()
    return [f[0] for f in filas]

def ya_fue_enviada(id_subasta: str) -> bool:
    """Comprueba si una subasta ya se envió a los canales."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM alertas_enviadas WHERE id_subasta = ?;", (id_subasta,))
    existe = cursor.fetchone() is not None
    conn.close()
    return existe

def obtener_metricas_globales() -> Dict:
    """Calcula las métricas operativas del negocio para el comando /stats del administrador."""
    conn = obtener_conexion()
    cursor = conn.cursor()

    hoy_str = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("SELECT COUNT(*) FROM usuarios;")
    total_usuarios = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM usuarios WHERE SUBSTR(COALESCE(fecha_alta, ''), 1, 10) = ?;", (hoy_str,))
    usuarios_hoy = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM usuarios WHERE suscripcion_activa = 1;")
    vip_activos = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM alertas_enviadas;")
    total_alertas = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM alertas_enviadas WHERE SUBSTR(COALESCE(fecha_envio, ''), 1, 10) = ?;", (hoy_str,))
    alertas_hoy = cursor.fetchone()[0]

    cursor.execute("SELECT plan, COUNT(*) FROM usuarios WHERE suscripcion_activa = 1 GROUP BY plan;")
    desglose_planes = {row[0]: row[1] for row in cursor.fetchall()}

    conn.close()

    return {
        "total_usuarios": total_usuarios,
        "usuarios_hoy": usuarios_hoy,
        "vip_activos": vip_activos,
        "total_alertas": total_alertas,
        "alertas_hoy": alertas_hoy,
        "desglose_planes": desglose_planes
    }

_CACHE_NUBE_VISITAS = None
_CACHE_NUBE_TS = 0.0
_LAST_CLOUD_SYNC_TS = 0.0

def _cargar_estado_nube_telegram() -> Dict:
    """Recupera el contador persistente desde la nube de Telegram (language_code='zu') para sobrevivir a despliegues de Render."""
    global _CACHE_NUBE_VISITAS, _CACHE_NUBE_TS
    import time as _time
    ahora_ts = _time.time()
    if _CACHE_NUBE_VISITAS is not None and (_CACHE_NUBE_VISITAS or (ahora_ts - _CACHE_NUBE_TS) < 60):
        return _CACHE_NUBE_VISITAS
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not token or token == "TU_TOKEN_AQUI":
        _CACHE_NUBE_VISITAS = {}
        _CACHE_NUBE_TS = ahora_ts
        return _CACHE_NUBE_VISITAS
    try:
        import urllib.request
        url = f"https://api.telegram.org/bot{token}/getMyDescription?language_code=zu"
        with urllib.request.urlopen(url, timeout=5) as r:
            data = json.loads(r.read().decode("utf-8"))
            desc = (data.get("result") or {}).get("description") or ""
            if desc.startswith("{"):
                _CACHE_NUBE_VISITAS = json.loads(desc)
                _CACHE_NUBE_TS = ahora_ts
                return _CACHE_NUBE_VISITAS
    except Exception:
        pass
    _CACHE_NUBE_TS = ahora_ts
    return _CACHE_NUBE_VISITAS or {}

def _guardar_estado_nube_telegram(estado: Dict):
    """Guarda el resumen de visitas en la nube de Telegram de forma asíncrona y limitada en frecuencia para no bloquear ni superar rate limits."""
    global _CACHE_NUBE_VISITAS, _LAST_CLOUD_SYNC_TS
    import time as _time, threading as _threading
    _CACHE_NUBE_VISITAS = estado
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not token or token == "TU_TOKEN_AQUI":
        return
    ahora_ts = _time.time()
    if (ahora_ts - _LAST_CLOUD_SYNC_TS) < 12:
        return
    _LAST_CLOUD_SYNC_TS = ahora_ts
    payload_str = json.dumps(estado, separators=(",", ":"))[:510]

    def _sync():
        try:
            import urllib.request
            body = json.dumps({"description": payload_str, "language_code": "zu"}).encode("utf-8")
            req = urllib.request.Request(
                f"https://api.telegram.org/bot{token}/setMyDescription",
                data=body,
                headers={"Content-Type": "application/json"},
            )
            urllib.request.urlopen(req, timeout=5).read()
        except Exception:
            pass

    _threading.Thread(target=_sync, daemon=True).start()

def registrar_visita_web(origen: str = "directo", pagina: str = "/", dispositivo: str = "movil", user_agent: str = "", ip_hash: str = ""):
    """Registra una visita en la web de forma anónima y la respalda en la nube de Telegram para no perderla en despliegues."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    ahora = datetime.now()
    fecha_hora = ahora.isoformat()
    fecha_dia = ahora.strftime("%Y-%m-%d")
    cursor.execute("""
        INSERT INTO visitas_web (fecha_hora, fecha_dia, origen, pagina, dispositivo, user_agent, ip_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (fecha_hora, fecha_dia, origen[:50], pagina[:100], dispositivo[:50], user_agent[:250], ip_hash[:64]))
    conn.commit()
    conn.close()

    # Sincronizar con el respaldo persistente en la nube
    try:
        est = dict(_cargar_estado_nube_telegram())
        if est.get("d") != fecha_dia:
            est = {"d": fecha_dia, "h": 0, "u": 0, "t": int(est.get("t", 0)), "o": {}, "p": {}}
        est["h"] = int(est.get("h", 0)) + 1
        est["u"] = int(est.get("u", 0)) + 1
        est["t"] = int(est.get("t", 0)) + 1
        orig_key = origen[:20] or "directo"
        disp_key = dispositivo[:15] or "Móvil"
        orig_map = dict(est.get("o") or {})
        disp_map = dict(est.get("p") or {})
        orig_map[orig_key] = int(orig_map.get(orig_key, 0)) + 1
        disp_map[disp_key] = int(disp_map.get(disp_key, 0)) + 1
        est["o"] = dict(sorted(orig_map.items(), key=lambda kv: kv[1], reverse=True)[:4])
        est["p"] = dict(sorted(disp_map.items(), key=lambda kv: kv[1], reverse=True)[:4])
        _guardar_estado_nube_telegram(est)
    except Exception:
        pass

def obtener_metricas_visitas() -> Dict:
    """Calcula las métricas de visitas web del día de hoy y totales combinando SQLite + respaldo en la nube de Telegram."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    hoy = datetime.now().strftime("%Y-%m-%d")

    cursor.execute("SELECT count(*) FROM visitas_web WHERE fecha_dia = ?", (hoy,))
    visitas_hoy = cursor.fetchone()[0]

    cursor.execute("SELECT count(DISTINCT ip_hash) FROM visitas_web WHERE fecha_dia = ? AND ip_hash != ''", (hoy,))
    unicas_hoy = cursor.fetchone()[0]

    cursor.execute("SELECT count(*) FROM visitas_web")
    visitas_sesion = cursor.fetchone()[0]

    acumulado_base = 0
    try:
        hist_file = Path(__file__).resolve().parent / "visitas_historico.json"
        if hist_file.exists():
            with open(hist_file, "r", encoding="utf-8") as hf:
                data_h = json.load(hf)
                acumulado_base = data_h.get("acumulado_base", acumulado_base)
    except Exception:
        pass

    visitas_total = acumulado_base + visitas_sesion

    cursor.execute("""
        SELECT origen, count(*) as c FROM visitas_web
        WHERE fecha_dia = ?
        GROUP BY origen ORDER BY c DESC LIMIT 5
    """, (hoy,))
    origenes_hoy = {row["origen"]: row["c"] for row in cursor.fetchall()}

    cursor.execute("""
        SELECT dispositivo, count(*) as c FROM visitas_web
        WHERE fecha_dia = ?
        GROUP BY dispositivo ORDER BY c DESC LIMIT 5
    """, (hoy,))
    dispositivos_hoy = {row["dispositivo"]: row["c"] for row in cursor.fetchall()}

    conn.close()

    # Fusionar con el respaldo persistente de la nube de Telegram si SQLite se reinició
    try:
        est = _cargar_estado_nube_telegram()
        if est:
            visitas_total = max(visitas_total, int(est.get("t", 0)))
            if est.get("d") == hoy:
                if int(est.get("h", 0)) > visitas_hoy:
                    visitas_hoy = int(est.get("h", 0))
                    unicas_hoy = max(unicas_hoy, int(est.get("u", visitas_hoy)))
                    if not origenes_hoy and est.get("o"):
                        origenes_hoy = dict(est.get("o"))
                    if not dispositivos_hoy and est.get("p"):
                        dispositivos_hoy = dict(est.get("p"))
    except Exception:
        pass

    return {
        "visitas_hoy": visitas_hoy,
        "unicas_hoy": unicas_hoy if unicas_hoy > 0 else visitas_hoy,
        "visitas_total": visitas_total,
        "origenes_hoy": origenes_hoy,
        "dispositivos_hoy": dispositivos_hoy
    }


def crear_o_renovar_cuenta_pro(email: str, plan: str = "Plan PRO Mensual", dias: int = 30) -> str:
    """Crea o renueva una cuenta PRO multi-dispositivo vinculada al email de compra en Stripe."""
    import hashlib
    email_norm = (email or "").strip().lower()
    if not email_norm:
        return ""
    h = hashlib.sha256(f"RADAR_PRO_2026:{email_norm}".encode()).hexdigest().upper()
    code = f"PRO-{h[:4]}-{h[4:8]}"
    ahora = datetime.now()
    fin = ahora + timedelta(days=dias)
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT favoritos_json FROM cuentas_pro WHERE email = ?", (email_norm,))
    row = cursor.fetchone()
    favs = row["favoritos_json"] if row else "[]"
    cursor.execute("""
        INSERT INTO cuentas_pro (email, access_code, plan, fecha_inicio, fecha_fin, favoritos_json)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT (email) DO UPDATE SET
            access_code=excluded.access_code,
            plan=excluded.plan,
            fecha_inicio=excluded.fecha_inicio,
            fecha_fin=excluded.fecha_fin,
            favoritos_json=excluded.favoritos_json
    """, (email_norm, code, plan, ahora.isoformat(), fin.isoformat(), favs))
    conn.commit()
    conn.close()
    return code


def _verificar_email_en_stripe_live(email_norm: str) -> Optional[Dict]:
    """Consulta en vivo a Stripe API (si STRIPE_SECRET_KEY está configurada) para sobrevivir a reinicios de Render."""
    sk = (os.getenv("STRIPE_SECRET_KEY") or "").strip()
    if not sk or not email_norm or "@" not in email_norm:
        return None
    try:
        import urllib.request, urllib.parse, base64
        auth = base64.b64encode(f"{sk}:".encode()).decode()
        headers = {"Authorization": f"Basic {auth}"}
        q = urllib.parse.urlencode({"email": email_norm, "limit": 3})
        req = urllib.request.Request(f"https://api.stripe.com/v1/customers?{q}", headers=headers)
        with urllib.request.urlopen(req, timeout=6) as r:
            custs = json.loads(r.read().decode("utf-8")).get("data") or []
        for c in custs:
            cid = c.get("id")
            if not cid:
                continue
            rs = urllib.request.Request(f"https://api.stripe.com/v1/subscriptions?customer={cid}&status=active&limit=3", headers=headers)
            with urllib.request.urlopen(rs, timeout=6) as r2:
                subs = json.loads(r2.read().decode("utf-8")).get("data") or []
            if subs:
                code = crear_o_renovar_cuenta_pro(email_norm, "Plan PRO (Verificado Stripe)", dias=35)
                return {"email": email_norm, "access_code": code, "plan": "Plan PRO Activo", "fecha_fin": (datetime.now() + timedelta(days=35)).strftime("%d/%m/%Y"), "favoritos": []}
    except Exception:
        pass
    return None


def verificar_cuenta_pro(email: str = "", codigo: str = "") -> Optional[Dict]:
    """Valida el acceso PRO multi-dispositivo por email de Stripe o código PRO-XXXX-YYYY."""
    email_norm = (email or "").strip().lower()
    cod_norm = (codigo or "").strip().upper()
    conn = obtener_conexion()
    cursor = conn.cursor()
    row = None
    if email_norm:
        cursor.execute("SELECT * FROM cuentas_pro WHERE email = ?", (email_norm,))
        row = cursor.fetchone()
    if not row and cod_norm:
        cursor.execute("SELECT * FROM cuentas_pro WHERE access_code = ?", (cod_norm,))
        row = cursor.fetchone()
    if row:
        conn.close()
        try:
            fin_dt = datetime.fromisoformat(row["fecha_fin"])
            if fin_dt >= datetime.now():
                favs = json.loads(row["favoritos_json"] or "[]")
                return {
                    "email": row["email"],
                    "access_code": row["access_code"],
                    "plan": row["plan"],
                    "fecha_fin": fin_dt.strftime("%d/%m/%Y"),
                    "favoritos": favs if isinstance(favs, list) else []
                }
        except Exception:
            pass
        return None

    # Comprobar pagos_stripe locales (>= 4 € = PRO Mensual o Anual)
    if email_norm:
        cursor.execute(
            "SELECT plan, amount_total, fecha_pago FROM pagos_stripe WHERE LOWER(customer_email) = ? AND amount_total >= 4.0 ORDER BY fecha_pago DESC LIMIT 1",
            (email_norm,)
        )
        prow = cursor.fetchone()
        conn.close()
        if prow:
            dias = 365 if (prow["amount_total"] or 0) >= 50.0 else 30
            code = crear_o_renovar_cuenta_pro(email_norm, prow["plan"] or "Plan PRO", dias=dias)
            return {
                "email": email_norm,
                "access_code": code,
                "plan": prow["plan"] or "Plan PRO",
                "fecha_fin": (datetime.now() + timedelta(days=dias)).strftime("%d/%m/%Y"),
                "favoritos": []
            }
    else:
        conn.close()

    # Fallback en vivo contra Stripe API si está configurada
    if email_norm:
        return _verificar_email_en_stripe_live(email_norm)
    return None


def guardar_favoritos_cuenta(email: str, favoritos: list) -> list:
    email_norm = (email or "").strip().lower()
    fav_clean = [str(x)[:60] for x in (favoritos or []) if x][:80]
    if not email_norm:
        return fav_clean
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE cuentas_pro SET favoritos_json = ? WHERE email = ?", (json.dumps(fav_clean), email_norm))
    conn.commit()
    conn.close()
    return fav_clean


def registrar_alerta_web(destino: str, canal: str, provincia: str, tipo: str, presupuesto_max: int = 0) -> int:
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO alertas_web (destino, canal, provincia, tipo, presupuesto_max, fecha_creacion, activa, ultimo_envio_dia)
        VALUES (?, ?, ?, ?, ?, ?, 1, '')
        RETURNING id
    """, (destino[:120], canal[:30], provincia[:40], tipo[:30], int(presupuesto_max or 0), datetime.now().isoformat()))
    row_id = cursor.fetchone()
    alerta_id = int(row_id[0]) if row_id else int(cursor.lastrowid or 0)
    conn.commit()
    conn.close()
    return alerta_id


def obtener_alerta_web_por_id(alerta_id: int) -> Optional[Dict]:
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM alertas_web WHERE id = ?", (int(alerta_id),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def obtener_alertas_email_activas(fecha_hoy: str = "") -> List[Dict]:
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM alertas_web
        WHERE COALESCE(activa, 1) = 1
          AND destino LIKE '%@%.%'
          AND COALESCE(ultimo_envio_dia, '') != ?
        ORDER BY id ASC
        LIMIT 90
    """, (fecha_hoy,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def marcar_alerta_email_enviada(alerta_id: int, fecha_dia: str):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE alertas_web SET ultimo_envio_dia = ? WHERE id = ?", (fecha_dia, int(alerta_id)))
    conn.commit()
    conn.close()


def desactivar_alerta_web(alerta_id: int) -> bool:
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE alertas_web SET activa = 0 WHERE id = ?", (int(alerta_id),))
    changed = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return changed


def obtener_metricas_embudo_admin(dias: int = 7) -> Dict:
    """Agrega el embudo completo de conversión (visitas por red, /analizar, PDFs, alertas email, PRO y Telegram) para /admin y resumen nocturno."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    hoy_dt = datetime.now()
    hoy = hoy_dt.strftime("%Y-%m-%d")
    desde = (hoy_dt - timedelta(days=max(1, dias - 1))).strftime("%Y-%m-%d")

    def _safe_one(sql, params=(), default=0):
        try:
            cursor.execute(sql, params)
            r = cursor.fetchone()
            return r[0] if r and r[0] is not None else default
        except Exception:
            return default

    visitas_hoy = int(_safe_one("SELECT COUNT(*) FROM visitas_web WHERE fecha_dia = ?", (hoy,), 0))
    unicas_hoy = int(_safe_one("SELECT COUNT(DISTINCT ip_hash) FROM visitas_web WHERE fecha_dia = ?", (hoy,), 0))
    visitas_7d = int(_safe_one("SELECT COUNT(*) FROM visitas_web WHERE fecha_dia >= ?", (desde,), 0))
    unicas_7d = int(_safe_one("SELECT COUNT(DISTINCT ip_hash) FROM visitas_web WHERE fecha_dia >= ?", (desde,), 0))

    auditorias_hoy = int(_safe_one(
        "SELECT COUNT(*) FROM visitas_web WHERE fecha_dia = ? AND (LOWER(origen) LIKE '%analizar%' OR LOWER(pagina) LIKE '%/analizar%' OR UPPER(pagina) LIKE 'SUB-%')",
        (hoy,), 0
    ))
    auditorias_7d = int(_safe_one(
        "SELECT COUNT(*) FROM visitas_web WHERE fecha_dia >= ? AND (LOWER(origen) LIKE '%analizar%' OR LOWER(pagina) LIKE '%/analizar%' OR UPPER(pagina) LIKE 'SUB-%')",
        (desde,), 0
    ))
    pdfs_7d = int(_safe_one(
        "SELECT COUNT(*) FROM visitas_web WHERE fecha_dia >= ? AND LOWER(origen) LIKE 'dossier_pdf%'",
        (desde,), 0
    ))
    compras_evt_7d = int(_safe_one(
        "SELECT COUNT(*) FROM visitas_web WHERE fecha_dia >= ? AND LOWER(origen) LIKE '%compra_confirmada%'",
        (desde,), 0
    ))

    # Evolución diaria últimos N días
    serie_diaria = []
    try:
        cursor.execute("""
            SELECT fecha_dia, COUNT(*) as visitas, COUNT(DISTINCT ip_hash) as unicas
            FROM visitas_web WHERE fecha_dia >= ?
            GROUP BY fecha_dia ORDER BY fecha_dia ASC
        """, (desde,))
        mapa_dias = {r["fecha_dia"]: (int(r["visitas"]), int(r["unicas"])) for r in cursor.fetchall()}
    except Exception:
        mapa_dias = {}
    for i in range(dias - 1, -1, -1):
        d_str = (hoy_dt - timedelta(days=i)).strftime("%Y-%m-%d")
        v_d, u_d = mapa_dias.get(d_str, (0, 0))
        serie_diaria.append({"dia": d_str, "visitas": v_d, "unicas": u_d})

    # Orígenes (7 días)
    origenes_7d = []
    try:
        cursor.execute("""
            SELECT origen, COUNT(*) as c FROM visitas_web
            WHERE fecha_dia >= ?
            GROUP BY origen ORDER BY c DESC LIMIT 12
        """, (desde,))
        origenes_7d = [{"origen": r["origen"] or "directo", "count": int(r["c"])} for r in cursor.fetchall()]
    except Exception:
        pass

    # Páginas más visitadas (7 días)
    paginas_7d = []
    try:
        cursor.execute("""
            SELECT pagina, COUNT(*) as c FROM visitas_web
            WHERE fecha_dia >= ?
            GROUP BY pagina ORDER BY c DESC LIMIT 10
        """, (desde,))
        paginas_7d = [{"pagina": r["pagina"] or "/", "count": int(r["c"])} for r in cursor.fetchall()]
    except Exception:
        pass

    # Dispositivos (7 días)
    dispositivos_7d = []
    try:
        cursor.execute("""
            SELECT dispositivo, COUNT(*) as c FROM visitas_web
            WHERE fecha_dia >= ?
            GROUP BY dispositivo ORDER BY c DESC LIMIT 6
        """, (desde,))
        dispositivos_7d = [{"dispositivo": r["dispositivo"] or "Otro", "count": int(r["c"])} for r in cursor.fetchall()]
    except Exception:
        pass

    # Alertas por Email
    alertas_email_activas = int(_safe_one(
        "SELECT COUNT(*) FROM alertas_web WHERE COALESCE(activa, 1) = 1 AND destino LIKE '%@%.%'", (), 0
    ))
    alertas_email_hoy = int(_safe_one(
        "SELECT COUNT(*) FROM alertas_web WHERE destino LIKE '%@%.%' AND SUBSTR(fecha_creacion, 1, 10) = ?", (hoy,), 0
    ))
    alertas_por_provincia = []
    try:
        cursor.execute("""
            SELECT provincia, COUNT(*) as c FROM alertas_web
            WHERE COALESCE(activa, 1) = 1
            GROUP BY provincia ORDER BY c DESC LIMIT 10
        """)
        alertas_por_provincia = [{"provincia": r["provincia"] or "todas", "count": int(r["c"])} for r in cursor.fetchall()]
    except Exception:
        pass

    ultimas_alertas = []
    try:
        cursor.execute("""
            SELECT id, destino, canal, provincia, tipo, presupuesto_max, fecha_creacion, COALESCE(activa,1) as activa
            FROM alertas_web ORDER BY id DESC LIMIT 20
        """)
        for r in cursor.fetchall():
            dest = str(r["destino"] or "")
            if "@" in dest:
                u_p, dom_p = dest.split("@", 1)
                dest_mask = (u_p[:2] + "***@" + dom_p) if len(u_p) > 2 else ("***@" + dom_p)
            else:
                dest_mask = dest[:18]
            ultimas_alertas.append({
                "id": r["id"],
                "destino": dest_mask,
                "canal": r["canal"],
                "provincia": r["provincia"],
                "tipo": r["tipo"],
                "presupuesto_max": int(r["presupuesto_max"] or 0),
                "fecha": str(r["fecha_creacion"] or "")[:16].replace("T", " "),
                "activa": bool(r["activa"]),
            })
    except Exception:
        pass

    # Cuentas PRO, Pagos Stripe y Usuarios Telegram
    cuentas_pro = int(_safe_one("SELECT COUNT(*) FROM cuentas_pro", (), 0))
    pagos_total_eur = float(_safe_one("SELECT COALESCE(SUM(amount_total), 0) FROM pagos_stripe", (), 0.0))
    pagos_count = int(_safe_one("SELECT COUNT(*) FROM pagos_stripe", (), 0))
    usuarios_tg = int(_safe_one("SELECT COUNT(*) FROM usuarios", (), 0))
    vips_tg = int(_safe_one("SELECT COUNT(*) FROM usuarios WHERE suscripcion_activa = 1", (), 0))

    conn.close()

    base_vis = obtener_metricas_visitas()
    return {
        "generado_en": hoy_dt.strftime("%d/%m/%Y %H:%M"),
        "fecha_hoy": hoy,
        "resumen": {
            "visitas_hoy": max(visitas_hoy, int(base_vis.get("visitas_hoy") or 0)),
            "unicas_hoy": max(unicas_hoy, int(base_vis.get("unicas_hoy") or 0)),
            "visitas_total": int(base_vis.get("visitas_total") or visitas_7d),
            "visitas_7d": visitas_7d,
            "unicas_7d": unicas_7d,
            "auditorias_hoy": auditorias_hoy,
            "auditorias_7d": auditorias_7d,
            "pdfs_7d": pdfs_7d,
            "compras_evt_7d": compras_evt_7d,
            "alertas_email_activas": alertas_email_activas,
            "alertas_email_hoy": alertas_email_hoy,
            "cuentas_pro": cuentas_pro,
            "pagos_count": pagos_count,
            "pagos_total_eur": round(pagos_total_eur, 2),
            "usuarios_tg": usuarios_tg,
            "vips_tg": vips_tg,
        },
        "serie_diaria": serie_diaria,
        "origenes_7d": origenes_7d,
        "paginas_7d": paginas_7d,
        "dispositivos_7d": dispositivos_7d,
        "alertas_por_provincia": alertas_por_provincia,
        "ultimas_alertas": ultimas_alertas,
    }


# ============================================================================
# REPOSITORIO V2: INVENTARIO VIVO + OBSERVATORIO HISTÓRICO DE CIERRES (MOAT)
# ============================================================================

def _parsear_eur_float(val) -> float:
    if val is None or isinstance(val, bool):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or "no consta" in s.lower() or "consultar" in s.lower():
        return 0.0
    import re as _re
    s_clean = _re.sub(r"[^\d,\.]", "", s)
    if not s_clean:
        return 0.0
    if "," in s_clean:
        s_clean = s_clean.replace(".", "").replace(",", ".")
    elif s_clean.count(".") > 1 or (s_clean.count(".") == 1 and len(s_clean.split(".")[1]) == 3):
        s_clean = s_clean.replace(".", "")
    try:
        return float(s_clean)
    except ValueError:
        return 0.0


def upsert_subastas_catalogo(items: List[Dict]) -> int:
    """Registra o actualiza las subastas activas (estado='EJ') para vigilar su cierre posterior."""
    if not items:
        return 0
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    count = 0
    for it in items:
        id_sub = str(it.get("expedienteReal") or it.get("id_subasta") or "").strip()
        if not id_sub or not id_sub.startswith("SUB-"):
            continue
        dos = it.get("dossier") or {}
        val_sub = _parsear_eur_float(dos.get("tasacionNum") or it.get("valor_referencia") or it.get("precioMercado"))
        dep_num = _parsear_eur_float(dos.get("depositoNum") or it.get("deposito_num") or dos.get("depositoFmt"))
        cant_rec = _parsear_eur_float(dos.get("cantidadReclamadaNum") or dos.get("cantidadReclamada") or it.get("cantidad_reclamada"))
        reg = (it.get("regimenLegal") or {}).get("codigo") or it.get("regimen_legal") or "DESCONOCIDO"
        cp = str(dos.get("codigoPostal") or it.get("codigo_postal") or "").strip()
        if not cp:
            import re as _re
            m_cp = _re.search(r"\b(\d{5})\b", f"{it.get('titulo', '')} {dos.get('direccion', '')} {dos.get('ubicacionExacta', '')}")
            cp = m_cp.group(1) if m_cp else ""
        ref_cat = str(dos.get("referenciaCatastral") or dos.get("refCatastral") or it.get("referencia_catastral") or "").strip()
        if "no consta" in ref_cat.lower():
            ref_cat = ""
        cursor.execute("""
            INSERT INTO subastas_catalogo (
                id_subasta, origen, tipo, subtipo, estado, regimen_legal,
                provincia, codigo_postal, localidad, referencia_catastral,
                valor_subasta, cantidad_reclamada, deposito_num,
                vivienda_habitual, situacion_posesoria, cierre_iso,
                first_seen_at, last_seen_at
            )
            VALUES (?, 'BOE', ?, ?, 'EJ', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (id_subasta) DO UPDATE SET
                subtipo=excluded.subtipo,
                regimen_legal=CASE WHEN excluded.regimen_legal != 'DESCONOCIDO' THEN excluded.regimen_legal ELSE subastas_catalogo.regimen_legal END,
                codigo_postal=CASE WHEN excluded.codigo_postal != '' THEN excluded.codigo_postal ELSE subastas_catalogo.codigo_postal END,
                referencia_catastral=CASE WHEN excluded.referencia_catastral != '' THEN excluded.referencia_catastral ELSE subastas_catalogo.referencia_catastral END,
                valor_subasta=CASE WHEN excluded.valor_subasta > 0 THEN excluded.valor_subasta ELSE subastas_catalogo.valor_subasta END,
                cantidad_reclamada=CASE WHEN excluded.cantidad_reclamada > 0 THEN excluded.cantidad_reclamada ELSE subastas_catalogo.cantidad_reclamada END,
                deposito_num=CASE WHEN excluded.deposito_num > 0 THEN excluded.deposito_num ELSE subastas_catalogo.deposito_num END,
                cierre_iso=excluded.cierre_iso,
                last_seen_at=excluded.last_seen_at
        """, (
            id_sub,
            str(it.get("tipo") or "inmueble"),
            str(it.get("subtipo") or "vivienda"),
            str(reg),
            str(it.get("provincia") or "espana").lower(),
            cp,
            str(it.get("ubicacion") or "")[:120],
            ref_cat[:40],
            val_sub,
            cant_rec,
            dep_num,
            str(dos.get("viviendaHabitual") or it.get("vivienda_habitual") or "")[:40],
            str(dos.get("situacionPosesoria") or it.get("situacion_posesoria") or "")[:140],
            str(it.get("cierreIso") or it.get("cierre_iso") or "2099-12-31T23:59:59"),
            ahora,
            ahora,
        ))
        count += 1
    conn.commit()
    conn.close()
    return count


def obtener_ids_cierres_existentes() -> set:
    """Devuelve el conjunto de id_subasta ya capturados en historico_cierres para evitar re-consultas."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT id_subasta FROM historico_cierres")
    ids = {str(r[0]) for r in cursor.fetchall()}
    conn.close()
    return ids


def obtener_subastas_pendientes_cierre(limite: int = 35, horas_margen: int = 2) -> List[Dict]:
    """Devuelve subastas en estado 'EJ' cuya fecha de cierre ya venció hace al menos horas_margen."""
    corte_iso = (datetime.now() - timedelta(hours=horas_margen)).strftime("%Y-%m-%dT%H:%M:%S")
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_subasta, origen, tipo, subtipo, provincia, codigo_postal, localidad,
               regimen_legal, valor_subasta, cantidad_reclamada, deposito_num,
               situacion_posesoria, cierre_iso
        FROM subastas_catalogo
        WHERE estado = 'EJ'
          AND cierre_iso IS NOT NULL
          AND cierre_iso != ''
          AND cierre_iso <= ?
        ORDER BY cierre_iso ASC
        LIMIT ?
    """, (corte_iso, int(limite)))
    filas = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return filas


def guardar_cierre_historico(reg: Dict):
    """Guarda idempotentemente el resultado oficial de una subasta cerrada en historico_cierres."""
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO historico_cierres (
            id_subasta, origen, tipo, subtipo, provincia, codigo_postal, localidad,
            regimen_legal, estado_final, valor_subasta, cantidad_reclamada,
            mejor_postura_final, pct_adjudicacion, quedo_desierta,
            situacion_posesoria, url_certificado_cierre, fecha_conclusion, capturado_en
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (id_subasta) DO UPDATE SET
            estado_final=excluded.estado_final,
            mejor_postura_final=excluded.mejor_postura_final,
            pct_adjudicacion=excluded.pct_adjudicacion,
            quedo_desierta=excluded.quedo_desierta,
            url_certificado_cierre=excluded.url_certificado_cierre,
            fecha_conclusion=excluded.fecha_conclusion,
            capturado_en=excluded.capturado_en
    """, (
        str(reg["id_subasta"]),
        str(reg.get("origen") or "BOE"),
        str(reg.get("tipo") or "inmueble"),
        str(reg.get("subtipo") or "vivienda"),
        str(reg.get("provincia") or "espana").lower(),
        str(reg.get("codigo_postal") or ""),
        str(reg.get("localidad") or "")[:120],
        str(reg.get("regimen_legal") or "PRE_2025"),
        str(reg.get("estado_final") or "CL"),
        float(reg.get("valor_subasta") or 0),
        float(reg.get("cantidad_reclamada") or 0),
        float(reg.get("mejor_postura_final") or 0),
        float(reg["pct_adjudicacion"]) if reg.get("pct_adjudicacion") is not None else None,
        1 if reg.get("quedo_desierta") else 0,
        str(reg.get("situacion_posesoria") or "")[:140],
        str(reg.get("url_certificado_cierre") or ""),
        str(reg.get("fecha_conclusion") or ahora),
        ahora,
    ))
    cursor.execute(
        "UPDATE subastas_catalogo SET estado = ?, last_seen_at = ? WHERE id_subasta = ?",
        (str(reg.get("estado_final") or "CL"), ahora, str(reg["id_subasta"])),
    )
    conn.commit()
    conn.close()


def calcular_benchmarks_cierre() -> Dict:
    """
    Compila agregados estadísticos (mediana % adjudicación, % desiertas, n muestras)
    agrupados por (provincia, subtipo), (cp3, subtipo) y régimen legal (LO_1_2025 vs PRE_2025)
    para exportar a docs/data/benchmarks_cierre.json (servido por Vercel CDN a 0 €).
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_subasta, provincia, codigo_postal, localidad, subtipo, estado_final,
               valor_subasta, mejor_postura_final, pct_adjudicacion, quedo_desierta,
               regimen_legal, fecha_conclusion
        FROM historico_cierres
        WHERE estado_final = 'CL'
        ORDER BY fecha_conclusion DESC
    """)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()

    def _agg(grupos: Dict[str, List[Dict]]) -> Dict[str, Dict]:
        res = {}
        for k, lst in grupos.items():
            n = len(lst)
            desiertas = sum(1 for x in lst if int(x.get("quedo_desierta") or 0) == 1)
            pcts = [
                float(x["pct_adjudicacion"])
                for x in lst
                if x.get("pct_adjudicacion") is not None
                and int(x.get("quedo_desierta") or 0) == 0
                and float(x["pct_adjudicacion"]) > 0
            ]
            res[k] = {
                "n": n,
                "n_con_puja": len(pcts),
                "pct_desiertas": round((desiertas / n) * 100, 1) if n else 0.0,
                "mediana_pct_adjudicacion": round(statistics.median(pcts), 1) if pcts else None,
                "min_pct": round(min(pcts), 1) if pcts else None,
                "max_pct": round(max(pcts), 1) if pcts else None,
            }
        return res

    por_prov: Dict[str, List[Dict]] = {}
    por_cp3: Dict[str, List[Dict]] = {}
    por_global: Dict[str, List[Dict]] = {}
    por_regimen: Dict[str, List[Dict]] = {}

    for r in rows:
        prov = str(r.get("provincia") or "espana").lower()
        sub = str(r.get("subtipo") or "vivienda").lower()
        cp = str(r.get("codigo_postal") or "").strip()
        reg = str(r.get("regimen_legal") or "DESCONOCIDO").upper()
        por_prov.setdefault(f"{prov}|{sub}", []).append(r)
        por_prov.setdefault(f"{prov}|all", []).append(r)
        por_global.setdefault(sub, []).append(r)
        por_regimen.setdefault(reg, []).append(r)
        if len(cp) >= 3 and cp[:3].isdigit():
            por_cp3.setdefault(f"{cp[:3]}|{sub}", []).append(r)

    ultimos_cierres = [
        {
            "id_subasta": r.get("id_subasta"),
            "provincia": r.get("provincia"),
            "codigo_postal": r.get("codigo_postal") or "",
            "localidad": r.get("localidad") or "",
            "subtipo": r.get("subtipo") or "inmueble",
            "regimen_legal": r.get("regimen_legal") or "DESCONOCIDO",
            "valor_subasta": round(float(r.get("valor_subasta") or 0), 2),
            "mejor_postura_final": round(float(r.get("mejor_postura_final") or 0), 2),
            "pct_adjudicacion": float(r["pct_adjudicacion"]) if r.get("pct_adjudicacion") is not None else None,
            "quedo_desierta": bool(int(r.get("quedo_desierta") or 0)),
            "fecha_conclusion": str(r.get("fecha_conclusion") or "")[:19],
        }
        for r in rows[:15]
    ]

    return {
        "generado_en": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "total_cierres_registrados": len(rows),
        "global": _agg(por_global),
        "por_regimen": _agg(por_regimen),
        "por_provincia": _agg(por_prov),
        "por_cp3": _agg(por_cp3),
        "ultimos_cierres": ultimos_cierres,
    }


# ============================================================================
# REPOSITORIO V2: CACHÉ PERSISTENTE CATASTRO (TTL 90 DÍAS EN NEON / SQLITE)
# ============================================================================

def obtener_catastro_cache(referencia_catastral: str) -> Optional[Dict]:
    """Recupera datos catastrales en caché si aún no han caducado."""
    rc = (referencia_catastral or "").strip().upper()
    if not rc:
        return None
    ahora_iso = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT referencia_catastral, superficie_m2, anio_construccion,
               uso_principal, clase, coeficiente_participacion,
               direccion_catastral, raw_ok, fetched_at, expires_at
        FROM catastro_cache
        WHERE referencia_catastral = ?
    """, (rc,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    exp = str(d.get("expires_at") or "")
    if exp and exp[:19] < ahora_iso[:19]:
        return None
    d["raw_ok"] = bool(int(d.get("raw_ok") or 0))
    d["from_cache"] = True
    return d


def guardar_catastro_cache(reg: Dict, ttl_dias: int = 90):
    """Guarda idempotentemente la respuesta del Catastro en catastro_cache."""
    rc = str(reg.get("referencia_catastral") or "").strip().upper()
    if not rc:
        return
    ahora = datetime.now()
    exp = ahora + timedelta(days=max(1, int(ttl_dias)))
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO catastro_cache (
            referencia_catastral, superficie_m2, anio_construccion,
            uso_principal, clase, coeficiente_participacion,
            direccion_catastral, raw_ok, fetched_at, expires_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (referencia_catastral) DO UPDATE SET
            superficie_m2=excluded.superficie_m2,
            anio_construccion=excluded.anio_construccion,
            uso_principal=excluded.uso_principal,
            clase=excluded.clase,
            coeficiente_participacion=excluded.coeficiente_participacion,
            direccion_catastral=excluded.direccion_catastral,
            raw_ok=excluded.raw_ok,
            fetched_at=excluded.fetched_at,
            expires_at=excluded.expires_at
    """, (
        rc,
        float(reg["superficie_m2"]) if reg.get("superficie_m2") is not None else None,
        int(reg["anio_construccion"]) if reg.get("anio_construccion") is not None else None,
        str(reg.get("uso_principal") or "")[:80],
        str(reg.get("clase") or "")[:20],
        float(reg["coeficiente_participacion"]) if reg.get("coeficiente_participacion") is not None else None,
        str(reg.get("direccion_catastral") or "")[:220],
        1 if reg.get("raw_ok", True) else 0,
        ahora.isoformat(),
        exp.isoformat(),
    ))
    conn.commit()
    conn.close()


# ============================================================================
# REPOSITORIO V2 (SPRINT 4): AUDITORÍAS IA CACHE + CRÉDITOS PACK 5 + ENTITLEMENTS
# ============================================================================

def pago_stripe_ya_procesado(session_id: str) -> bool:
    """Comprueba idempotencia de un checkout.session.completed por session_id."""
    if not session_id:
        return False
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM pagos_stripe WHERE session_id = ?", (str(session_id),))
    existe = cursor.fetchone() is not None
    conn.close()
    return existe


def obtener_auditoria_ia_cache(id_subasta: str) -> Optional[Dict]:
    """Devuelve la auditoría IA estructurada en caché si no ha caducado (coste marginal 0 €)."""
    sid = str(id_subasta or "").strip().upper()
    if not sid:
        return None
    ahora_iso = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_subasta, schema_version, regimen_json, cargas_timeline_json,
               riesgo_global, carga_heredada_est, resumen_ejecutivo,
               pdfs_leidos_json, modelo_ia, coste_est_eur, created_at, expires_at
        FROM auditorias_ia_cache
        WHERE id_subasta = ?
    """, (sid,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    exp = str(d.get("expires_at") or "")
    if exp and exp[:19] < ahora_iso[:19]:
        return None

    def _loads(val, default):
        if isinstance(val, (dict, list)):
            return val
        try:
            return json.loads(val) if val else default
        except Exception:
            return default

    return {
        "id_subasta": d["id_subasta"],
        "schema_version": d.get("schema_version") or "v2.0",
        "regimen": _loads(d.get("regimen_json"), {}),
        "cargas_timeline": _loads(d.get("cargas_timeline_json"), []),
        "riesgo_global": d.get("riesgo_global") or "MEDIO",
        "carga_heredada_est": float(d.get("carga_heredada_est") or 0),
        "resumen_ejecutivo": d.get("resumen_ejecutivo") or "",
        "pdfs_leidos": _loads(d.get("pdfs_leidos_json"), []),
        "modelo_ia": d.get("modelo_ia") or "hibrido-pypdf",
        "coste_est_eur": float(d.get("coste_est_eur") or 0),
        "from_cache": True,
    }


def guardar_auditoria_ia_cache(reg: Dict, ttl_dias: int = 30):
    """Persiste una auditoría IA estructurada en auditorias_ia_cache (TTL 30 días)."""
    sid = str(reg.get("id_subasta") or "").strip().upper()
    if not sid:
        return
    ahora = datetime.now()
    exp = ahora + timedelta(days=max(1, int(ttl_dias)))
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO auditorias_ia_cache (
            id_subasta, schema_version, regimen_json, cargas_timeline_json,
            riesgo_global, carga_heredada_est, resumen_ejecutivo,
            pdfs_leidos_json, modelo_ia, coste_est_eur, created_at, expires_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (id_subasta) DO UPDATE SET
            schema_version=excluded.schema_version,
            regimen_json=excluded.regimen_json,
            cargas_timeline_json=excluded.cargas_timeline_json,
            riesgo_global=excluded.riesgo_global,
            carga_heredada_est=excluded.carga_heredada_est,
            resumen_ejecutivo=excluded.resumen_ejecutivo,
            pdfs_leidos_json=excluded.pdfs_leidos_json,
            modelo_ia=excluded.modelo_ia,
            coste_est_eur=excluded.coste_est_eur,
            created_at=excluded.created_at,
            expires_at=excluded.expires_at
    """, (
        sid,
        str(reg.get("schema_version") or "v2.0"),
        json.dumps(reg.get("regimen") or {}, ensure_ascii=False),
        json.dumps(reg.get("cargas_timeline") or [], ensure_ascii=False),
        str(reg.get("riesgo_global") or "MEDIO"),
        float(reg.get("carga_heredada_est") or 0),
        str(reg.get("resumen_ejecutivo") or ""),
        json.dumps(reg.get("pdfs_leidos") or [], ensure_ascii=False),
        str(reg.get("modelo_ia") or "hibrido-pypdf"),
        float(reg.get("coste_est_eur") or 0),
        ahora.isoformat(),
        exp.isoformat(),
    ))
    conn.commit()
    conn.close()


def obtener_saldo_creditos(email: str) -> Dict:
    """Devuelve créditos disponibles del Pack 5 y si el email tiene Plan PRO activo."""
    email_norm = (email or "").strip().lower()
    if not email_norm:
        return {"email": "", "creditos_disponibles": 0, "creditos_consumidos": 0, "es_pro": False}
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT creditos_disponibles, creditos_consumidos FROM creditos_auditoria WHERE email = ?",
        (email_norm,),
    )
    row = cursor.fetchone()
    conn.close()
    pro = verificar_cuenta_pro(email=email_norm)
    return {
        "email": email_norm,
        "creditos_disponibles": int(row["creditos_disponibles"]) if row else 0,
        "creditos_consumidos": int(row["creditos_consumidos"]) if row else 0,
        "es_pro": pro is not None,
    }


def abonar_creditos_auditoria(email: str, cantidad: int) -> int:
    """Suma créditos de auditoría (Pack 5) a un email y devuelve el nuevo saldo."""
    email_norm = (email or "").strip().lower()
    if not email_norm or int(cantidad) <= 0:
        return 0
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO creditos_auditoria (email, creditos_disponibles, creditos_consumidos, updated_at)
        VALUES (?, ?, 0, ?)
        ON CONFLICT (email) DO UPDATE SET
            creditos_disponibles = creditos_auditoria.creditos_disponibles + excluded.creditos_disponibles,
            updated_at = excluded.updated_at
    """, (email_norm, int(cantidad), ahora))
    cursor.execute("SELECT creditos_disponibles FROM creditos_auditoria WHERE email = ?", (email_norm,))
    r = cursor.fetchone()
    conn.commit()
    conn.close()
    return int(r[0]) if r else int(cantidad)


def registrar_entitlement_auditoria(
    stripe_session_id: str,
    email: str,
    id_subasta: str,
    access_token_hash: str,
    tipo_compra: str = "audit_single",
    importe_eur: float = 3.90,
) -> bool:
    """Registra de forma idempotente el derecho de acceso permanente a una auditoría."""
    email_norm = (email or "").strip().lower()
    sid = str(id_subasta or "").strip().upper()
    if not stripe_session_id or not email_norm or not sid:
        return False
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO entitlements_auditoria (
            stripe_session_id, email, id_subasta, access_token_hash,
            tipo_compra, importe_eur, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (stripe_session_id) DO NOTHING
    """, (
        str(stripe_session_id),
        email_norm,
        sid,
        str(access_token_hash),
        str(tipo_compra),
        float(importe_eur),
        ahora,
    ))
    inserted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return inserted


def verificar_entitlement_auditoria(
    id_subasta: str,
    session_id: str = "",
    email: str = "",
    token_hash: str = "",
) -> Optional[Dict]:
    """Comprueba si existe acceso legítimo por session_id, token_hash, email+id_subasta o Plan PRO."""
    sid = str(id_subasta or "").strip().upper()
    email_norm = (email or "").strip().lower()
    if not sid:
        return None
    conn = obtener_conexion()
    cursor = conn.cursor()
    row = None
    if session_id:
        cursor.execute(
            "SELECT * FROM entitlements_auditoria WHERE stripe_session_id = ? AND id_subasta = ?",
            (str(session_id), sid),
        )
        row = cursor.fetchone()
    if not row and token_hash:
        cursor.execute(
            "SELECT * FROM entitlements_auditoria WHERE access_token_hash = ? AND id_subasta = ?",
            (str(token_hash), sid),
        )
        row = cursor.fetchone()
    if not row and email_norm:
        cursor.execute(
            "SELECT * FROM entitlements_auditoria WHERE email = ? AND id_subasta = ? ORDER BY id DESC LIMIT 1",
            (email_norm, sid),
        )
        row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    if email_norm and verificar_cuenta_pro(email=email_norm):
        return {
            "email": email_norm,
            "id_subasta": sid,
            "tipo_compra": "pro_mensual",
            "importe_eur": 0.0,
        }
    return None


def consumir_credito_auditoria(email: str, id_subasta: str, token_hash: str) -> Dict:
    """
    Canjea 1 crédito de Pack 5 (o acceso PRO ilimitado con límite fair-use de 20/día)
    y crea el entitlement permanente para `id_subasta`.
    """
    email_norm = (email or "").strip().lower()
    sid = str(id_subasta or "").strip().upper()
    if not email_norm or not sid:
        return {"ok": False, "error": "Faltan email o id_subasta."}

    existente = verificar_entitlement_auditoria(sid, email=email_norm)
    if existente and existente.get("tipo_compra") != "pro_mensual":
        saldo = obtener_saldo_creditos(email_norm)
        return {
            "ok": True,
            "motivo": "ya_desbloqueado",
            "creditos_restantes": saldo["creditos_disponibles"],
            "es_pro": saldo["es_pro"],
        }

    pro = verificar_cuenta_pro(email=email_norm)
    if pro:
        hoy = datetime.now().strftime("%Y-%m-%d")
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT auditorias_hoy, ultimo_dia_audit FROM cuentas_pro WHERE email = ?",
            (email_norm,),
        )
        prow = cursor.fetchone()
        usadas_hoy = int(prow["auditorias_hoy"] or 0) if (prow and prow["ultimo_dia_audit"] == hoy) else 0
        if usadas_hoy >= 20:
            conn.close()
            return {"ok": False, "error": "Has alcanzado el límite diario fair-use de 20 auditorías PRO. Vuelve mañana."}
        cursor.execute(
            "UPDATE cuentas_pro SET auditorias_hoy = ?, ultimo_dia_audit = ? WHERE email = ?",
            (usadas_hoy + 1, hoy, email_norm),
        )
        conn.commit()
        conn.close()
        registrar_entitlement_auditoria(
            stripe_session_id=f"pro_{email_norm}_{sid}",
            email=email_norm,
            id_subasta=sid,
            access_token_hash=token_hash,
            tipo_compra="pro_mensual",
            importe_eur=0.0,
        )
        return {"ok": True, "motivo": "pro_ilimitado", "creditos_restantes": -1, "es_pro": True}

    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE creditos_auditoria
        SET creditos_disponibles = creditos_disponibles - 1,
            creditos_consumidos = creditos_consumidos + 1,
            updated_at = ?
        WHERE email = ? AND creditos_disponibles >= 1
    """, (ahora, email_norm))
    if cursor.rowcount <= 0:
        conn.close()
        return {"ok": False, "error": "No tienes créditos disponibles en este email."}
    cursor.execute("SELECT creditos_disponibles FROM creditos_auditoria WHERE email = ?", (email_norm,))
    r_sal = cursor.fetchone()
    restantes = int(r_sal[0]) if r_sal else 0
    conn.commit()
    conn.close()

    registrar_entitlement_auditoria(
        stripe_session_id=f"cred_{email_norm}_{sid}_{int(datetime.now().timestamp())}",
        email=email_norm,
        id_subasta=sid,
        access_token_hash=token_hash,
        tipo_compra="credito_usado",
        importe_eur=2.58,
    )
    return {"ok": True, "motivo": "credito_consumido", "creditos_restantes": restantes, "es_pro": False}


# ============================================================================
# SISTEMA SEGURO DE 3 DESBLOQUEOS GRATIS (ANTIFRAUDE EMAIL + IP + OTP 6 DÍGITOS)
# ============================================================================

_DOMINIOS_DESECHABLES = {
    "yopmail.com", "yopmail.fr", "mailinator.com", "guerrillamail.com", "guerrillamail.org",
    "10minutemail.com", "10minutemail.net", "tempmail.com", "temp-mail.org", "sharklasers.com",
    "trashmail.com", "dispostable.com", "maildrop.cc", "getnada.com", "mohmal.com",
    "throwawaymail.com", "fakeinbox.com", "mintemail.com", "emailondeck.com", "burnermail.io",
}


def normalizar_email_antifraude(email: str) -> tuple[str, str]:
    """
    Devuelve (email_canonico, error_str).
    Bloquea correos desechables y normaliza alias '+' y puntos en Gmail/Googlemail
    para impedir que una misma persona reclame múltiples veces los 3 desbloqueos gratis.
    """
    raw = (email or "").strip().lower()
    if not raw or "@" not in raw or "." not in raw.split("@")[-1] or len(raw) > 120:
        return "", "Introduce un email válido."
    local, _, dom = raw.partition("@")
    if not local or not dom:
        return "", "Introduce un email válido."
    if dom in _DOMINIOS_DESECHABLES or any(dom.endswith("." + d) for d in _DOMINIOS_DESECHABLES):
        return "", "No se admiten correos temporales o desechables. Usa tu email habitual."
    if dom in ("gmail.com", "googlemail.com"):
        local = local.split("+", 1)[0].replace(".", "")
        dom = "gmail.com"
    else:
        local = local.split("+", 1)[0]
    return f"{local}@{dom}", ""


def iniciar_trial_verificacion(email: str, codigo_otp: str, ip_hash: str = "") -> Dict:
    """Registra una solicitud de código OTP de 6 dígitos aplicando límites antifraude por email e IP."""
    import hashlib as _hl

    canon, err = normalizar_email_antifraude(email)
    if err:
        return {"ok": False, "error": err}

    ahora = datetime.utcnow()
    exp = ahora + timedelta(minutes=15)
    cod_hash = _hl.sha256(f"RADAR_OTP_2026:{canon}:{codigo_otp}".encode("utf-8")).hexdigest()

    conn = obtener_conexion()
    cursor = conn.cursor()

    # 1. ¿Este email canónico ya reclamó sus 3 desbloqueos gratis?
    cursor.execute("SELECT verificado FROM trial_verificaciones WHERE email_canon = ?", (canon,))
    row = cursor.fetchone()
    if row and int(row["verificado"] or 0) == 1:
        conn.close()
        return {"ok": False, "ya_reclamado": True, "error": "Este email ya activó sus 3 desbloqueos gratis. Introduce tu email arriba para usar tus créditos restantes."}

    # 2. Límite anti-abuso por IP: máximo 2 cuentas trial verificadas desde la misma IP
    if ip_hash:
        cursor.execute(
            "SELECT COUNT(*) FROM trial_verificaciones WHERE ip_hash = ? AND verificado = 1",
            (ip_hash[:64],),
        )
        n_ip = int(cursor.fetchone()[0] or 0)
        if n_ip >= 2:
            conn.close()
            return {"ok": False, "error": "Ya se han activado el máximo de cuentas de prueba permitidas desde esta conexión."}

    cursor.execute("""
        INSERT INTO trial_verificaciones (email_canon, email_original, codigo_hash, ip_hash, verificado, intentos, created_at, expires_at)
        VALUES (?, ?, ?, ?, 0, 0, ?, ?)
        ON CONFLICT (email_canon) DO UPDATE SET
            email_original=excluded.email_original,
            codigo_hash=excluded.codigo_hash,
            ip_hash=excluded.ip_hash,
            intentos=0,
            created_at=excluded.created_at,
            expires_at=excluded.expires_at
    """, (canon, email.strip().lower(), cod_hash, (ip_hash or "")[:64], ahora.isoformat(), exp.isoformat()))
    conn.commit()
    conn.close()
    return {"ok": True, "email_canon": canon}


PLAZAS_PROMO_FUNDADOR = int(os.getenv("PLAZAS_PROMO_FUNDADOR", "45"))


def obtener_estado_promo_fundador() -> Dict:
    """Devuelve el estado real en tiempo real de la ronda de 45 plazas (1 año PRO gratis)."""
    total = max(0, int(os.getenv("PLAZAS_PROMO_FUNDADOR", str(PLAZAS_PROMO_FUNDADOR))))
    ocupadas = 0
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM cuentas_pro WHERE plan LIKE ?", ("Plan Fundador%",))
        row = cursor.fetchone()
        ocupadas = int(row[0] or 0) if row else 0
        conn.close()
    except Exception:
        ocupadas = 0
    restantes = max(0, total - ocupadas)
    return {
        "ok": True,
        "activa": restantes > 0,
        "total": total,
        "ocupadas": ocupadas,
        "restantes": restantes,
        "dias_gratis": 365,
    }


def confirmar_trial_verificacion(email: str, codigo_otp: str, creditos_gratis: int = 3) -> Dict:
    """Valida el código de 6 dígitos (máx. 5 intentos, 15 min) y activa 1 año PRO gratis si quedan plazas fundador (o 3 desbloqueos gratis)."""
    import hashlib as _hl
    import hmac as _hmac

    canon, err = normalizar_email_antifraude(email)
    if err:
        return {"ok": False, "error": err}
    cod_clean = "".join(ch for ch in str(codigo_otp or "") if ch.isdigit())
    if len(cod_clean) != 6:
        return {"ok": False, "error": "El código debe tener exactamente 6 dígitos."}

    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trial_verificaciones WHERE email_canon = ?", (canon,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "No hay ningún código pendiente para este email. Solicita uno primero."}

    d = dict(row)
    if int(d.get("verificado") or 0) == 1:
        conn.close()
        saldo = obtener_saldo_creditos(email)
        return {"ok": True, "ya_verificado": True, "creditos_disponibles": saldo["creditos_disponibles"]}

    if int(d.get("intentos") or 0) >= 5:
        conn.close()
        return {"ok": False, "error": "Demasiados intentos fallidos. Solicita un nuevo código."}

    exp_raw = d.get("expires_at")
    exp_str = exp_raw.isoformat() if hasattr(exp_raw, "isoformat") else str(exp_raw or "")
    exp_norm = exp_str.strip().replace(" ", "T")[:19]
    ahora_utc_str = datetime.utcnow().isoformat()[:19]
    if exp_norm and exp_norm < ahora_utc_str:
        conn.close()
        return {"ok": False, "error": "El código ha caducado (15 min). Solicita uno nuevo."}

    esperado = _hl.sha256(f"RADAR_OTP_2026:{canon}:{cod_clean}".encode("utf-8")).hexdigest()
    if not _hmac.compare_digest(esperado, str(d.get("codigo_hash") or "")):
        cursor.execute("UPDATE trial_verificaciones SET intentos = intentos + 1 WHERE email_canon = ?", (canon,))
        conn.commit()
        conn.close()
        return {"ok": False, "error": "Código incorrecto. Revisa el email e inténtalo de nuevo."}

    # Marcar verificado de forma atómica (evita race condition de doble abono)
    cursor.execute(
        "UPDATE trial_verificaciones SET verificado = 1 WHERE email_canon = ? AND verificado = 0",
        (canon,),
    )
    changed = cursor.rowcount > 0
    conn.commit()
    conn.close()

    if changed:
        email_clean = email.strip().lower()
        nuevo_saldo = abonar_creditos_auditoria(email_clean, creditos_gratis)
        promo = obtener_estado_promo_fundador()
        if promo.get("activa"):
            access_code = crear_o_renovar_cuenta_pro(
                email_clean,
                plan="Plan Fundador 1 Año Gratis",
                dias=365,
            )
            return {
                "ok": True,
                "promo_fundador_1_ano": True,
                "access_code": access_code,
                "plazas_restantes": max(0, int(promo["restantes"]) - 1),
                "creditos_disponibles": nuevo_saldo,
                "email": email_clean,
            }
        return {"ok": True, "promo_fundador_1_ano": False, "creditos_disponibles": nuevo_saldo, "email": email_clean}

    saldo = obtener_saldo_creditos(email)
    return {"ok": True, "ya_verificado": True, "creditos_disponibles": saldo["creditos_disponibles"]}


# ============================================================================
# REPOSITORIO P1/P2: WATCHLIST (AVISO 24H) + LEADS B2B CUALIFICADOS
# ============================================================================

def registrar_watchlist_subasta(email: str, id_subasta: str, titulo: str = "", cierre_iso: str = "") -> Dict:
    """Guarda un expediente en seguimiento para avisar 24h antes de su cierre."""
    email_norm = (email or "").strip().lower()
    sid = str(id_subasta or "").strip().upper()
    if not email_norm or "@" not in email_norm or not sid:
        return {"ok": False, "error": "Indica un email válido y un expediente."}
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO watchlist_subastas (email, id_subasta, titulo, cierre_iso, notificado_24h, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
        ON CONFLICT (email, id_subasta) DO UPDATE SET
            titulo=CASE WHEN excluded.titulo != '' THEN excluded.titulo ELSE watchlist_subastas.titulo END,
            cierre_iso=CASE WHEN excluded.cierre_iso != '' THEN excluded.cierre_iso ELSE watchlist_subastas.cierre_iso END
    """, (email_norm[:120], sid[:40], str(titulo or "")[:180], str(cierre_iso or "")[:32], ahora))
    conn.commit()
    conn.close()
    return {"ok": True, "email": email_norm, "id_subasta": sid}


def obtener_watchlist_pendientes_24h() -> List[Dict]:
    """Devuelve seguimientos cuyo cierre ocurre en las próximas 28 horas y aún no han sido avisados."""
    ahora = datetime.now()
    limite = (ahora + timedelta(hours=28)).strftime("%Y-%m-%dT%H:%M:%S")
    ahora_iso = ahora.strftime("%Y-%m-%dT%H:%M:%S")
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, email, id_subasta, titulo, cierre_iso
        FROM watchlist_subastas
        WHERE notificado_24h = 0
          AND cierre_iso != ''
          AND cierre_iso <= ?
          AND cierre_iso >= ?
        ORDER BY cierre_iso ASC
        LIMIT 50
    """, (limite, ahora_iso))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def marcar_watchlist_notificado(watch_id: int):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE watchlist_subastas SET notificado_24h = 1 WHERE id = ?", (int(watch_id),))
    conn.commit()
    conn.close()


def registrar_lead_b2b(
    email: str,
    servicio: str,
    telefono: str = "",
    nombre: str = "",
    id_subasta: str = "",
    provincia: str = "",
    valor_subasta: float = 0.0,
    notas: str = "",
) -> int:
    """Registra un lead cualificado B2B (abogado / financiacion / posesion) en Neon/SQLite."""
    email_norm = (email or "").strip().lower()
    if not email_norm or "@" not in email_norm:
        return 0
    serv_norm = str(servicio or "abogado").strip().lower()[:40]
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO leads_b2b (email, telefono, nombre, servicio, id_subasta, provincia, valor_subasta, notas, estado, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'nuevo', ?)
        RETURNING id
    """, (
        email_norm[:120],
        str(telefono or "")[:30],
        str(nombre or "")[:80],
        serv_norm,
        str(id_subasta or "").strip().upper()[:40],
        str(provincia or "")[:40],
        float(valor_subasta or 0),
        str(notas or "")[:400],
        ahora,
    ))
    row = cursor.fetchone()
    lead_id = int(row[0]) if row else int(cursor.lastrowid or 0)
    conn.commit()
    conn.close()
    return lead_id


# ============================================================================
# REPOSITORIO EFECTO RED: RADAR DE CAMPO + TABLÓN DE CESIONES DE REMATE
# ============================================================================

def registrar_nota_radar_campo(
    id_subasta: str,
    email: str,
    comentario: str,
    estado_fachada: str = "",
    ocupacion_observada: str = "",
) -> Dict:
    """Guarda una nota colaborativa de visita de campo y premia con +1 crédito gratis (1 vez por expediente)."""
    sid = str(id_subasta or "").strip().upper()
    em = (email or "").strip().lower()
    com = str(comentario or "").strip()
    if not sid or not em or "@" not in em or len(com) < 12:
        return {"ok": False, "error": "Indica email válido y un comentario de al menos 12 caracteres."}
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO radar_campo_notas (id_subasta, email, estado_fachada, ocupacion_observada, comentario, verificado, created_at)
        VALUES (?, ?, ?, ?, ?, 1, ?)
        ON CONFLICT (id_subasta, email) DO NOTHING
    """, (sid[:40], em[:120], str(estado_fachada or "")[:60], str(ocupacion_observada or "")[:60], com[:400], ahora))
    nuevo = cursor.rowcount > 0
    conn.commit()
    conn.close()
    credito_ganado = False
    if nuevo:
        abonar_creditos_auditoria(em, 1)
        credito_ganado = True
    return {"ok": True, "nuevo": nuevo, "credito_ganado": credito_ganado}


def obtener_notas_radar_campo(id_subasta: str) -> List[Dict]:
    sid = str(id_subasta or "").strip().upper()
    if not sid:
        return []
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, estado_fachada, ocupacion_observada, comentario, created_at
        FROM radar_campo_notas
        WHERE id_subasta = ? AND verificado = 1
        ORDER BY id DESC
        LIMIT 15
    """, (sid,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def publicar_cesion_remate(
    id_subasta: str,
    provincia: str,
    titulo: str,
    precio_cesion: float,
    email_cedente: str,
    valor_mercado: float = 0.0,
    telefono_cedente: str = "",
    notas: str = "",
) -> int:
    sid = str(id_subasta or "").strip().upper()
    em = (email_cedente or "").strip().lower()
    if not sid or not em or "@" not in em or float(precio_cesion or 0) <= 0:
        return 0
    ahora = datetime.now().isoformat()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO cesiones_remate (
            id_subasta, provincia, titulo, precio_cesion, valor_mercado,
            email_cedente, telefono_cedente, notas, publicado, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        RETURNING id
    """, (
        sid[:40], str(provincia or "España")[:40], str(titulo or f"Cesión {sid}")[:140],
        float(precio_cesion), float(valor_mercado or 0), em[:120],
        str(telefono_cedente or "")[:30], str(notas or "")[:400], ahora,
    ))
    row = cursor.fetchone()
    cid = int(row[0]) if row else int(cursor.lastrowid or 0)
    conn.commit()
    conn.close()
    return cid


def listar_cesiones_remate(limite: int = 30) -> List[Dict]:
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, id_subasta, provincia, titulo, precio_cesion, valor_mercado, notas, created_at
        FROM cesiones_remate
        WHERE publicado = 1
        ORDER BY id DESC
        LIMIT ?
    """, (int(limite),))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


if __name__ == "__main__":
    inicializar_bd()
