"""
Tests unitarios del Detector de Régimen LO 1/2025, Calculadora Inversa y Semáforo Art. 670 LEC (Sprint 2).
Cubre >= 14 casos deterministas: 20% inmuebles, 10% vehículos, 5% pre-2025, AEAT, Notarial,
texto explícito BOE, fechas límite, casos ambiguos y matemática inversa con VRC (Ley 11/2021).
"""
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.extractores.regimen_lec import (
    calcular_puja_maxima_inversa,
    detectar_regimen_legal,
    enriquecer_item_catalogo_regimen,
    evaluar_semaforo_art670,
)


def test_lo_1_2025_inmueble_por_deposito_20pct():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-267614",
        tipo="inmueble",
        valor_subasta=151775.26,
        deposito_num=30355.05,
        tipo_subasta="JUDICIAL EN VÍA DE APREMIO",
    )
    assert reg["codigo"] == "LO_1_2025"
    assert reg["pujaSecreta"] is True
    assert reg["depositoPct"] == 20
    assert reg["diasPagoRemate"] == 20
    assert reg["prorrogable"] is False
    assert reg["confianza"] == "ALTA"


def test_lo_1_2025_vehiculo_por_deposito_10pct():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-300001",
        tipo="vehiculo",
        valor_subasta=20000.0,
        deposito_num=2000.0,
        tipo_subasta="JUDICIAL EN VÍA DE APREMIO",
    )
    assert reg["codigo"] == "LO_1_2025"
    assert reg["pujaSecreta"] is True
    assert reg["depositoPct"] == 10
    assert reg["diasPagoRemate"] == 10
    assert reg["confianza"] == "ALTA"


def test_lo_1_2025_por_texto_aviso_boe_sin_deposito():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-267614",
        tipo="inmueble",
        valor_subasta=0,
        deposito_num=0,
        texto_condiciones="ADVERTENCIA: todas las pujas son secretas y no existe posibilidad de prórroga de dicho plazo.",
    )
    assert reg["codigo"] == "LO_1_2025"
    assert reg["confianza"] == "ALTA"
    assert reg["pujaSecreta"] is True


def test_lo_1_2025_por_texto_edicto_mencion_ley():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-400002",
        tipo="inmueble",
        texto_condiciones="Subasta sujeta a la reforma de la LO 1/2025 de eficiencia judicial.",
    )
    assert reg["codigo"] == "LO_1_2025"
    assert reg["confianza"] == "ALTA"


def test_pre_2025_inmueble_por_deposito_5pct():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-268716",
        tipo="inmueble",
        valor_subasta=83090.76,
        deposito_num=4154.53,
        tipo_subasta="JUDICIAL EN VÍA DE APREMIO",
    )
    assert reg["codigo"] == "PRE_2025"
    assert reg["pujaSecreta"] is False
    assert reg["depositoPct"] == 5
    assert reg["diasPagoRemate"] == 40
    assert reg["prorrogable"] is True
    assert reg["confianza"] == "ALTA"


def test_pre_2025_vehiculo_por_deposito_5pct():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-269999",
        tipo="vehiculo",
        valor_subasta=18000.0,
        deposito_num=900.0,
    )
    assert reg["codigo"] == "PRE_2025"
    assert reg["depositoPct"] == 5
    assert reg["diasPagoRemate"] == 10
    assert reg["prorrogable"] is True


def test_pre_2025_por_aviso_puja_publica_prorroga_24h():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-258858",
        tipo="inmueble",
        texto_condiciones="la puja más alta realizada ha sido pública y ha existido posibilidad de prórroga hasta un máximo de 24 horas",
    )
    assert reg["codigo"] == "PRE_2025"
    assert reg["pujaSecreta"] is False
    assert reg["confianza"] == "ALTA"


def test_aeat_por_prefijo_y_tipo():
    reg = detectar_regimen_legal(
        id_subasta="SUB-AT-2026-26R4186001577",
        tipo="inmueble",
        valor_subasta=125127.32,
        deposito_num=6256.36,
        tipo_subasta="AGENCIA TRIBUTARIA",
    )
    assert reg["codigo"] == "ADMINISTRATIVA_AEAT"
    assert reg["depositoPct"] == 5
    assert reg["diasPagoRemate"] == 15
    assert reg["pujaSecreta"] is False


def test_notarial_por_prefijo_nv_y_ne():
    r1 = detectar_regimen_legal(id_subasta="SUB-NV-2026-1001", tipo="inmueble")
    r2 = detectar_regimen_legal(id_subasta="SUB-NE-2026-1002", tipo="inmueble")
    assert r1["codigo"] == "NOTARIAL"
    assert r2["codigo"] == "NOTARIAL"
    assert r1["depositoPct"] == 5


def test_heuristica_fecha_post_abril_2025_confianza_media():
    reg = detectar_regimen_legal(
        id_subasta="SUB-JA-2026-500001",
        tipo="inmueble",
        fecha_inicio_iso="2026-11-10T18:00:00",
    )
    assert reg["codigo"] == "LO_1_2025"
    assert reg["confianza"] == "MEDIA"


def test_fallback_verificar_condiciones_sin_datos():
    reg = detectar_regimen_legal(id_subasta="SUB-OT-2024-001", tipo="inmueble")
    assert reg["codigo"] == "VERIFICAR_CONDICIONES"
    assert reg["confianza"] == "BAJA"
    assert reg["pujaSecreta"] is None


def test_enriquecer_item_catalogo_inyecta_regimen_en_raiz_y_dossier():
    item = {
        "expedienteReal": "SUB-JA-2026-267614",
        "tipo": "inmueble",
        "dossier": {"tasacionNum": 200000, "depositoNum": 40000, "tipoSubasta": "Judicial en vía de apremio"},
    }
    reg = enriquecer_item_catalogo_regimen(item)
    assert reg["codigo"] == "LO_1_2025"
    assert item["regimenLegal"]["codigo"] == "LO_1_2025"
    assert item["dossier"]["regimenLegal"]["depositoPct"] == 20


def test_semaforo_art670_tres_tramos():
    ok = evaluar_semaforo_art670(140000, 200000)
    warn = evaluar_semaforo_art670(110000, 200000, es_vivienda_habitual=True)
    danger = evaluar_semaforo_art670(80000, 200000)
    assert ok["nivel"] == "ok" and ok["pct_valor_subasta"] == 70.0
    assert warn["nivel"] == "warn" and warn["pct_valor_subasta"] == 55.0
    assert danger["nivel"] == "danger" and danger["pct_valor_subasta"] == 40.0


def test_calculadora_inversa_flip_y_alquiler_con_vrc_superior():
    # Flipping sin VRC: venta 200.000, margen 20%, gastos venta 4% => presupuesto 152.000
    # costes ocultos 12.000, ITP 10% => puja = (152.000 - 12.000) / 1.10 = 127.273
    res_sin_vrc = calcular_puja_maxima_inversa(
        modo="flip",
        valor_mercado=200000,
        tasa_itp=0.10,
        vrc=0,
        costes_ocultos=12000,
        margen_obj=0.20,
        gastos_venta=0.04,
    )
    assert res_sin_vrc["puja_maxima"] == 127273
    assert res_sin_vrc["alerta_vrc"] is False

    # Flipping con VRC = 160.000 (> puja): ITP fijo = 16.000 => puja = 152.000 - 12.000 - 16.000 = 124.000
    res_con_vrc = calcular_puja_maxima_inversa(
        modo="flip",
        valor_mercado=200000,
        tasa_itp=0.10,
        vrc=160000,
        costes_ocultos=12000,
        margen_obj=0.20,
        gastos_venta=0.04,
    )
    assert res_con_vrc["puja_maxima"] == 124000
    assert res_con_vrc["itp_real"] == 16000
    assert res_con_vrc["alerta_vrc"] is True

    # Alquiler: 1.000 €/mes * 12 * 0.82 = 9.840 €/año; yield 7% => inversión max 140.571 €
    res_alq = calcular_puja_maxima_inversa(
        modo="alquiler",
        alquiler_mensual=1000,
        tasa_itp=0.06,
        vrc=0,
        costes_ocultos=10000,
        yield_neto_obj=0.07,
    )
    assert res_alq["puja_maxima"] > 120000
    assert res_alq["alerta_vrc"] is False
