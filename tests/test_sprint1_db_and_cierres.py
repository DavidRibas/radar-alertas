"""
Tests unitarios e integración local de Sprint 1 (Persistencia Dual Neon/SQLite + Capturador de Cierres BOE).
Se ejecutan 100% offline en SQLite temporal aislado (sin tocar producción ni requerir red).
"""
import os
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.telegram_bot import db_adapter, database
from src.extractores import capturar_cierres_boe as cierres


@pytest.fixture()
def bd_sqlite_aislada(tmp_path, monkeypatch):
    """Aísla cada test en una BD SQLite limpia sin DATABASE_URL PostgreSQL."""
    db_file = tmp_path / "test_radar_v2.db"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECT", raising=False)
    monkeypatch.setattr(database, "DB_PATH", db_file)
    monkeypatch.setattr(db_adapter, "DEFAULT_SQLITE_PATH", db_file)
    database.inicializar_bd()
    return db_file


def test_traducir_placeholders_pg_y_like():
    sql = "SELECT * FROM alertas_web WHERE destino LIKE '%@%.%' AND provincia = ? AND presupuesto_max <= ?"
    pg = db_adapter.traducir_placeholders_pg(sql, escape_percent=True)
    assert pg == "SELECT * FROM alertas_web WHERE destino LIKE '%%@%%.%%' AND provincia = %s AND presupuesto_max <= %s"

    # Un '?' dentro de literal entre comillas simples no debe convertirse
    sql2 = "SELECT 'estado?' AS lbl FROM usuarios WHERE user_id = ?"
    assert db_adapter.traducir_placeholders_pg(sql2, escape_percent=True) == "SELECT 'estado?' AS lbl FROM usuarios WHERE user_id = %s"

    # Sin parámetros, no escapa '%'
    sql3 = "SELECT COUNT(*) FROM alertas_web WHERE destino LIKE '%@%.%'"
    assert db_adapter.traducir_placeholders_pg(sql3, escape_percent=False) == sql3


def test_dual_row_compatibilidad_sqlite_row():
    row = db_adapter.DualRow(["id", "email", "activa"], [7, "inv@ejemplo.es", 1])
    assert row[0] == 7
    assert row["email"] == "inv@ejemplo.es"
    assert row["activa"] == 1
    assert "email" in row
    assert dict(row) == {"id": 7, "email": "inv@ejemplo.es", "activa": 1}


def test_migracion_sql_001_contiene_tablas_legacy_y_v2():
    sql_path = BASE_DIR / "migrations" / "001_init_v2.sql"
    assert sql_path.exists()
    sql_txt = sql_path.read_text(encoding="utf-8")
    for tabla in (
        "usuarios",
        "alertas_enviadas",
        "visitas_web",
        "referidos",
        "pagos_stripe",
        "cuentas_pro",
        "alertas_web",
        "subastas_catalogo",
        "historico_cierres",
        "catastro_cache",
        "auditorias_ia_cache",
        "creditos_auditoria",
        "entitlements_auditoria",
    ):
        assert f"CREATE TABLE IF NOT EXISTS {tabla}" in sql_txt


def test_operaciones_legacy_no_regresion(bd_sqlite_aislada):
    # Usuarios Telegram
    database.registrar_o_actualizar_usuario(123456, "inversor_es", "David")
    database.activar_suscripcion_vip(123456, "PRO Mensual", 30)
    est = database.obtener_estado_usuario(123456)
    assert est is not None and est["suscripcion_activa"] == 1

    # Pagos Stripe y Cuentas PRO
    database.registrar_pago_stripe("cs_test_1", 123456, "david@radaralertas.com", 14.90, "EUR", "PRO Mensual")
    code = database.crear_o_renovar_cuenta_pro("david@radaralertas.com", "Plan PRO Mensual", 30)
    assert code.startswith("PRO-")
    cuenta = database.verificar_cuenta_pro(email="david@radaralertas.com")
    assert cuenta is not None
    assert cuenta["access_code"] == code

    # Alertas Web con RETURNING id
    alerta_id = database.registrar_alerta_web("lead@ejemplo.es", "email", "madrid", "inmueble", 120000)
    assert isinstance(alerta_id, int) and alerta_id >= 1
    alerta = database.obtener_alerta_web_por_id(alerta_id)
    assert alerta is not None and alerta["destino"] == "lead@ejemplo.es"
    activas = database.obtener_alertas_email_activas("2026-12-15")
    assert any(a["id"] == alerta_id for a in activas)

    # Visitas y métricas globales/embudo sin errores SQL
    database.registrar_visita_web("seo_google", "/subastas/madrid", "movil", "UA", "hash1")
    metricas = database.obtener_metricas_globales()
    assert metricas["total_usuarios"] == 1
    assert metricas["vip_activos"] == 1
    embudo = database.obtener_metricas_embudo_admin(dias=7)
    assert embudo["resumen"]["alertas_email_activas"] >= 1
    assert embudo["resumen"]["pagos_count"] == 1


def test_v2_inventario_cierres_y_benchmarks(bd_sqlite_aislada):
    muestra_activas = [
        {
            "expedienteReal": "SUB-JA-2026-100001",
            "tipo": "inmueble",
            "subtipo": "vivienda",
            "provincia": "madrid",
            "ubicacion": "Madrid • Madrid",
            "titulo": "Vivienda en Madrid (28018)",
            "cierreIso": "2025-01-01T18:00:00",  # Ya vencida -> pendiente de cierre
            "dossier": {
                "tasacionNum": 200000,
                "depositoNum": 40000,
                "cantidadReclamada": "95.000,50 €",
                "codigoPostal": "28018",
                "referenciaCatastral": "1234567VK4713S0001AB",
                "viviendaHabitual": "Sí",
                "situacionPosesoria": "Sin ocupantes",
            },
        },
        {
            "expedienteReal": "SUB-JA-2026-100002",
            "tipo": "inmueble",
            "subtipo": "vivienda",
            "provincia": "madrid",
            "ubicacion": "Madrid • Getafe",
            "cierreIso": "2099-12-31T18:00:00",  # Futura -> sigue activa
            "dossier": {"tasacionNum": 150000, "depositoNum": 30000, "codigoPostal": "28901"},
        },
    ]
    n_up = database.upsert_subastas_catalogo(muestra_activas)
    assert n_up == 2

    pendientes = database.obtener_subastas_pendientes_cierre(limite=10, horas_margen=2)
    assert len(pendientes) == 1
    assert pendientes[0]["id_subasta"] == "SUB-JA-2026-100001"
    assert pendientes[0]["cantidad_reclamada"] == pytest.approx(95000.50)

    # Registrar 3 cierres en Madrid (2 con puja: 60% y 80% -> mediana 70%, 1 desierta -> 33.3% desiertas)
    for reg in (
        {
            "id_subasta": "SUB-JA-2026-100001",
            "provincia": "madrid",
            "codigo_postal": "28018",
            "subtipo": "vivienda",
            "regimen_legal": "LO_1_2025",
            "estado_final": "CL",
            "valor_subasta": 200000,
            "mejor_postura_final": 120000,
            "pct_adjudicacion": 60.0,
            "quedo_desierta": False,
            "fecha_conclusion": "2026-12-14T18:00:00",
        },
        {
            "id_subasta": "SUB-JA-2026-100003",
            "provincia": "madrid",
            "codigo_postal": "28019",
            "subtipo": "vivienda",
            "regimen_legal": "PRE_2025",
            "estado_final": "CL",
            "valor_subasta": 100000,
            "mejor_postura_final": 80000,
            "pct_adjudicacion": 80.0,
            "quedo_desierta": False,
            "fecha_conclusion": "2026-12-13T18:00:00",
        },
        {
            "id_subasta": "SUB-JA-2026-100004",
            "provincia": "madrid",
            "codigo_postal": "28018",
            "subtipo": "vivienda",
            "regimen_legal": "LO_1_2025",
            "estado_final": "CL",
            "valor_subasta": 150000,
            "mejor_postura_final": 0.0,
            "pct_adjudicacion": 0.0,
            "quedo_desierta": True,
            "fecha_conclusion": "2026-12-12T18:00:00",
        },
        {
            "id_subasta": "SUB-JA-2026-100005",
            "provincia": "madrid",
            "codigo_postal": "28018",
            "subtipo": "vivienda",
            "regimen_legal": "LO_1_2025",
            "estado_final": "CN",  # Cancelada: NO entra en benchmarks CL
            "valor_subasta": 150000,
            "mejor_postura_final": 0.0,
            "pct_adjudicacion": None,
            "quedo_desierta": False,
            "fecha_conclusion": "2026-12-11T18:00:00",
        },
    ):
        database.guardar_cierre_historico(reg)

    # La subasta cerrada ya no aparece como pendiente EJ
    assert database.obtener_subastas_pendientes_cierre(limite=10, horas_margen=2) == []

    bench = database.calcular_benchmarks_cierre()
    assert bench["total_cierres_registrados"] == 3
    mad = bench["por_provincia"]["madrid|vivienda"]
    assert mad["n"] == 3
    assert mad["n_con_puja"] == 2
    assert mad["mediana_pct_adjudicacion"] == 70.0
    assert mad["pct_desiertas"] == 33.3
    assert "280|vivienda" in bench["por_cp3"]
    assert "LO_1_2025" in bench["por_regimen"]
    assert len(bench["ultimos_cierres"]) == 3


def test_parser_boe_ver1_y_ver5_lo_1_2025_con_puja():
    html_v1 = """
    <div class="caja gris aviso">
      ADVERTENCIA: durante el plazo de ejecución de esta subasta, todas las pujas han sido secretas y no ha existido posibilidad de prórroga de dicho plazo.
    </div>
    <div class="caja gris aviso">
      LA SUBASTA HA CONCLUIDO SU PERIODO DE PUJAS.
      <a href="./verCertificadoCierre.php?idSub=SUB-JA-2026-267614">Certificado de cierre</a>
    </div>
    <table>
      <tr><th>Identificador</th><td>SUB-JA-2026-267614</td></tr>
      <tr><th>Tipo de subasta</th><td>JUDICIAL EN VÍA DE APREMIO</td></tr>
      <tr><th>Fecha de inicio</th><td>03-11-2026 18:00:00 CET (ISO: 2026-11-03T18:00:00+01:00)</td></tr>
      <tr><th>Fecha de conclusión</th><td>14-12-2026 19:35:13 CET (ISO: 2026-12-14T19:35:13+01:00)</td></tr>
      <tr><th>Cantidad reclamada</th><td>48.774,00 €</td></tr>
      <tr><th>Valor subasta</th><td>151.775,26 €</td></tr>
      <tr><th>Importe del depósito</th><td>30.355,05 €</td></tr>
    </table>
    """
    info1 = cierres.parsear_estado_y_cierre_ver1(html_v1, "SUB-JA-2026-267614")
    assert info1["estado_final"] == "CL"
    assert info1["regimen_legal"] == "LO_1_2025"
    assert info1["valor_subasta"] == pytest.approx(151775.26)
    assert info1["deposito_num"] == pytest.approx(30355.05)
    assert info1["url_certificado_cierre"] == "https://subastas.boe.es/verCertificadoCierre.php?idSub=SUB-JA-2026-267614"

    html_v5 = """
    <div id="idBloqueDatos8">
      <h4>Puja máxima de la subasta</h4>
      <div class="caja invisible"><p><strong class="destaca">76.050,00 €</strong></p></div>
    </div>
    """
    info5 = cierres.parsear_puja_ver5(html_v5)
    assert info5["puja_encontrada"] is True
    assert info5["quedo_desierta"] is False
    assert info5["mejor_postura_final"] == pytest.approx(76050.0)


def test_parser_boe_ver5_desierta_y_ver1_cancelada():
    html_v5_desierta = """
    <div id="idBloqueDatos8">
      <h4>Puja máxima de la subasta</h4>
      <div class="caja invisible"><p>La subasta no ha recibido pujas.</p></div>
    </div>
    """
    info5 = cierres.parsear_puja_ver5(html_v5_desierta)
    assert info5["puja_encontrada"] is True
    assert info5["quedo_desierta"] is True
    assert info5["mejor_postura_final"] == 0.0

    html_v1_cn = """
    <div class="caja gris aviso">LA SUBASTA HA SIDO CANCELADA POR LA AUTORIDAD GESTORA.</div>
    <table><tr><th>Tipo de subasta</th><td>JUDICIAL EN VÍA DE APREMIO</td></tr></table>
    """
    info_cn = cierres.parsear_estado_y_cierre_ver1(html_v1_cn, "SUB-JA-2026-999999")
    assert info_cn["estado_final"] == "CN"

    # Certificado PDF fallback
    pdf_txt = "Certificado de cierre oficial. La mejor postura alcanzada asciende a 112.400,00 €."
    res_pdf = cierres.parsear_texto_certificado_cierre(pdf_txt)
    assert res_pdf["puja_encontrada"] is True
    assert res_pdf["mejor_postura_final"] == pytest.approx(112400.0)


def test_parser_boe_ver5_multilote_vacio_y_con_pujas():
    html_multi_vacio = """
    <div id="idBloqueDatos8">
      <h4>Pujas máximas</h4>
      <table>
        <tbody>
          <tr><td headers="lote">1</td><td headers="cantidad"></td></tr>
          <tr><td headers="lote">2</td><td headers="cantidad"></td></tr>
        </tbody>
      </table>
    </div>
    """
    r_vacio = cierres.parsear_puja_ver5(html_multi_vacio)
    assert r_vacio["puja_encontrada"] is True
    assert r_vacio["quedo_desierta"] is True
    assert r_vacio["mejor_postura_final"] == 0.0

    html_multi_pujas = """
    <div id="idBloqueDatos8">
      <h4>Pujas máximas</h4>
      <table>
        <tbody>
          <tr><td headers="lote">1</td><td headers="cantidad">45.000,00 €</td></tr>
          <tr><td headers="lote">2</td><td headers="cantidad">15.500,00 €</td></tr>
        </tbody>
      </table>
    </div>
    """
    r_pujas = cierres.parsear_puja_ver5(html_multi_pujas)
    assert r_pujas["puja_encontrada"] is True
    assert r_pujas["quedo_desierta"] is False
    assert r_pujas["mejor_postura_final"] == pytest.approx(60500.0)
