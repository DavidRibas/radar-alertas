"""
Tests unitarios e integración para Sprint 4:
- Verificación HMAC `Stripe-Signature` (válida, manipulada, expirada).
- Semáforo de Riesgo Gratuito (BAJO / MEDIO / ALTO).
- Caché compartida `auditorias_ia_cache` (coste marginal 0 € en 2ª consulta).
- Cartera Pack 5 (`creditos_auditoria`), canje atómico de créditos, idempotencia `entitlements_auditoria`
  y acceso ilimitado PRO (fair-use 20/día).
"""
import hashlib
import hmac
import sys
import time
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.extractores import auditor_ia_cargas as aud
from src.telegram_bot import database, db_adapter


@pytest.fixture()
def bd_sqlite_aislada(tmp_path, monkeypatch):
    db_file = tmp_path / "test_sprint4.db"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECT", raising=False)
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(database, "DB_PATH", db_file)
    monkeypatch.setattr(db_adapter, "DEFAULT_SQLITE_PATH", db_file)
    database.inicializar_bd()
    return db_file


def test_verificar_firma_stripe_hmac_valida_manipulada_y_expirada():
    secret = "whsec_test_radaralertas_2026"
    body = b'{"id":"evt_1","type":"checkout.session.completed"}'
    ahora = 1765000000
    sig_ok = hmac.new(secret.encode(), f"{ahora}.".encode() + body, hashlib.sha256).hexdigest()
    header_ok = f"t={ahora},v1={sig_ok}"

    assert aud.verificar_firma_stripe(body, header_ok, secret, ahora_ts=ahora + 10) is True
    # Manipulada -> rechazada
    assert aud.verificar_firma_stripe(body + b" ", header_ok, secret, ahora_ts=ahora + 10) is False
    # Expirada (>300s) -> rechazada
    assert aud.verificar_firma_stripe(body, header_ok, secret, ahora_ts=ahora + 600) is False
    # Sin cabecera -> rechazada
    assert aud.verificar_firma_stripe(body, "", secret, ahora_ts=ahora) is False


def test_semaforo_riesgo_gratuito_detecta_indiviso_ocupacion_y_lo2025():
    item_alto = {
        "expedienteReal": "SUB-JA-2026-267614",
        "derechoTipo": "indiviso",
        "regimenLegal": {"codigo": "LO_1_2025", "depositoPct": 20},
        "dossier": {"situacionPosesoria": "🔴 Con contrato de arrendamiento previo"},
    }
    sem = aud.construir_semaforo_riesgo_gratuito(item_alto)
    assert sem["nivel"] == "ALTO"
    assert sem["numAlertas"] >= 2

    item_bajo = {
        "expedienteReal": "SUB-JA-2026-111111",
        "derechoTipo": "pleno_dominio",
        "regimenLegal": {"codigo": "PRE_2025", "depositoPct": 5},
        "dossier": {"situacionPosesoria": "🟢 Libre de ocupantes (Desocupada)"},
    }
    sem_ok = aud.construir_semaforo_riesgo_gratuito(item_bajo)
    assert sem_ok["nivel"] == "BAJO"


def test_auditoria_ia_cache_compartida_coste_cero(bd_sqlite_aislada):
    datos_mock = {
        "regimenLegal": {"codigo": "LO_1_2025", "depositoPct": 20},
        "dossier": {
            "situacionPosesoria": "🟢 Libre de ocupantes",
            "auditoriaPdf": {
                "semaforo": "verde",
                "cargasResumen": "Sin cargas anteriores relevantes detectadas.",
                "hallazgosPdf": [{"titulo": "Carga ejecutada", "fuente": "Edicto", "nivel": "ok", "extracto": "Hipoteca única."}],
                "documentos": [],
            },
        },
    }
    # 1ª vez -> Cache MISS -> guarda en auditorias_ia_cache
    r1 = aud.generar_auditoria_ia_estructurada("SUB-JA-2026-900001", datos_boe=datos_mock)
    assert r1["from_cache"] is False
    assert r1["riesgo_global"] == "BAJO"
    assert "disclaimer_legal" in r1

    # 2ª vez (otro usuario) -> Cache HIT -> 0 € coste marginal
    r2 = aud.generar_auditoria_ia_estructurada("SUB-JA-2026-900001")
    assert r2["from_cache"] is True
    assert r2["resumen_ejecutivo"] == r1["resumen_ejecutivo"]


def test_pack5_creditos_canje_atomico_y_pro_ilimitado(bd_sqlite_aislada):
    email = "inversor@radaralertas.com"
    assert database.abonar_creditos_auditoria(email, 5) == 5

    tok = aud.generar_access_token(email, "SUB-JA-2026-555555")
    tok_h = aud.hash_access_token(tok)

    # Canje 1 -> baja a 4 créditos y crea entitlement permanente
    c1 = database.consumir_credito_auditoria(email, "SUB-JA-2026-555555", tok_h)
    assert c1["ok"] is True
    assert c1["creditos_restantes"] == 4

    # Re-abrir el mismo expediente NO vuelve a descontar crédito
    c1_bis = database.consumir_credito_auditoria(email, "SUB-JA-2026-555555", tok_h)
    assert c1_bis["ok"] is True
    assert c1_bis["motivo"] == "ya_desbloqueado"
    assert c1_bis["creditos_restantes"] == 4

    # Verificar entitlement por token_hash y por email
    assert database.verificar_entitlement_auditoria("SUB-JA-2026-555555", token_hash=tok_h) is not None
    assert database.verificar_entitlement_auditoria("SUB-JA-2026-555555", email=email) is not None

    # Usuario PRO desbloquea sin consumir créditos
    email_pro = "pro@radaralertas.com"
    database.crear_o_renovar_cuenta_pro(email_pro, "Plan PRO Mensual (14,90 €/mes)", dias=30)
    cp = database.consumir_credito_auditoria(email_pro, "SUB-JA-2026-777777", aud.hash_access_token("t_pro"))
    assert cp["ok"] is True
    assert cp["motivo"] == "pro_ilimitado"
    assert cp["es_pro"] is True
