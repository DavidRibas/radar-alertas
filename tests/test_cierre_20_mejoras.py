"""
Tests unitarios del cierre 20/20:
- AVM propio (0 €) por provincia + Catastro.
- Índice de Riesgo Posesorio Art. 675 LEC (libre vs ocupada vs arrendada).
- Estimación de año por matrícula española + ficha técnico-fiscal de vehículos.
- Radar de Campo colaborativo (+1 crédito gratis en Neon/SQLite) y Tablón de Cesiones de Remate.
"""
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.extractores.valoracion_y_posesion import (
    calcular_riesgo_posesorio,
    enriquecer_vehiculo_fiscal_tecnico,
    estimar_anio_por_matricula,
    estimar_avm_inmueble,
)
from src.telegram_bot import database, db_adapter


@pytest.fixture()
def bd_sqlite_aislada(tmp_path, monkeypatch):
    db_file = tmp_path / "test_cierre_20.db"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECT", raising=False)
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)
    monkeypatch.setattr(database, "DB_PATH", db_file)
    monkeypatch.setattr(db_adapter, "DEFAULT_SQLITE_PATH", db_file)
    database.inicializar_bd()
    return db_file


def test_avm_y_riesgo_posesorio_art675():
    avm = estimar_avm_inmueble(provincia="madrid", subtipo="vivienda", superficie_m2=80, anio_construccion=2005, tasacion_boe=280000)
    assert avm["disponible"] is True
    assert avm["valorMin"] < avm["valorCentral"] < avm["valorMax"]
    assert avm["confianza"] == "MEDIA-ALTA"

    libre = calcular_riesgo_posesorio("🟢 Libre de ocupantes (Desocupada)", "No", "madrid", 100000)
    okupa = calcular_riesgo_posesorio("🔴 Con contrato de arrendamiento previo", "Sí", "madrid", 100000)
    assert libre["nivel"] == "BAJO" and libre["mesesMax"] <= 4
    assert okupa["nivel"] == "ALTO" and okupa["mesesMax"] > libre["mesesMax"]
    assert okupa["costeTotalEsperaEst"] > libre["costeTotalEsperaEst"]


def test_vehiculo_anio_matricula_y_ficha_fiscal():
    assert estimar_anio_por_matricula("1234 LBC") == 2019
    assert estimar_anio_por_matricula("9876MZZ") == 2022
    assert estimar_anio_por_matricula("No consta") is None

    it = {"dossier": {"matricula": "4567 KLM", "salidaNum": 10000, "tasacionNum": 18000}}
    f = enriquecer_vehiculo_fiscal_tecnico(it)
    assert f["anioEstimadoMatricula"] == 2017
    assert f["itpVehiculoEst"] == 500
    assert f["cancelacionPrecintosDgt"] == 0


def test_radar_campo_premia_credito_y_cesiones_remate(bd_sqlite_aislada):
    r1 = database.registrar_nota_radar_campo("SUB-JA-2026-267614", "campo@ejemplo.es", "Fachada en buen estado, edificio con ascensor.")
    assert r1["ok"] is True and r1["credito_ganado"] is True
    assert database.obtener_saldo_creditos("campo@ejemplo.es")["creditos_disponibles"] == 1

    # 2ª nota mismo usuario y expediente -> no duplica crédito
    r2 = database.registrar_nota_radar_campo("SUB-JA-2026-267614", "campo@ejemplo.es", "Otra nota duplicada del mismo piso.")
    assert r2["ok"] is True and r2["credito_ganado"] is False
    assert database.obtener_saldo_creditos("campo@ejemplo.es")["creditos_disponibles"] == 1

    notas = database.obtener_notas_radar_campo("SUB-JA-2026-267614")
    assert len(notas) == 1

    cid = database.publicar_cesion_remate("SUB-JA-2026-267614", "Tarragona", "Piso 100 m²", 82000, "cedente@ejemplo.es", 150000)
    assert cid >= 1
    assert len(database.listar_cesiones_remate()) == 1
