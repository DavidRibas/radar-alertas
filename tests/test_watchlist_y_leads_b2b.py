"""
Tests unitarios para Watchlist 24h (`watchlist_subastas`) y Captación B2B (`leads_b2b`).
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.telegram_bot import database, db_adapter


@pytest.fixture()
def bd_sqlite_aislada(tmp_path, monkeypatch):
    db_file = tmp_path / "test_watch_b2b.db"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECT", raising=False)
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)
    monkeypatch.setattr(database, "DB_PATH", db_file)
    monkeypatch.setattr(db_adapter, "DEFAULT_SQLITE_PATH", db_file)
    database.inicializar_bd()
    return db_file


def test_watchlist_registro_pendientes_24h_y_marcado(bd_sqlite_aislada):
    cierre_pronto = (datetime.now() + timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%S")
    cierre_lejano = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%S")

    assert database.registrar_watchlist_subasta("inv@ejemplo.es", "SUB-JA-2026-111111", "Piso Madrid", cierre_pronto)["ok"] is True
    assert database.registrar_watchlist_subasta("inv@ejemplo.es", "SUB-JA-2026-222222", "Chalet Valencia", cierre_lejano)["ok"] is True
    # Idempotente
    assert database.registrar_watchlist_subasta("inv@ejemplo.es", "SUB-JA-2026-111111", "Piso Madrid", cierre_pronto)["ok"] is True

    pend = database.obtener_watchlist_pendientes_24h()
    assert len(pend) == 1
    assert pend[0]["id_subasta"] == "SUB-JA-2026-111111"

    database.marcar_watchlist_notificado(pend[0]["id"])
    assert database.obtener_watchlist_pendientes_24h() == []


def test_registrar_lead_b2b_devuelve_id_real(bd_sqlite_aislada):
    lid = database.registrar_lead_b2b(
        email="comprador@ejemplo.es",
        servicio="financiacion",
        telefono="600123123",
        id_subasta="SUB-JA-2026-267614",
        provincia="tarragona",
        valor_subasta=151775.26,
    )
    assert isinstance(lid, int) and lid >= 1
