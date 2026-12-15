"""
Tests antifraude del sistema seguro de 3 desbloqueos gratuitos con verificación OTP de 6 dígitos.
"""
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.telegram_bot import database, db_adapter


@pytest.fixture()
def bd_sqlite_aislada(tmp_path, monkeypatch):
    db_file = tmp_path / "test_trial.db"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECT", raising=False)
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)
    monkeypatch.setattr(database, "DB_PATH", db_file)
    monkeypatch.setattr(db_adapter, "DEFAULT_SQLITE_PATH", db_file)
    database.inicializar_bd()
    return db_file


def test_normalizar_email_antifraude_gmail_y_desechables():
    c1, e1 = database.normalizar_email_antifraude("J.Perez+test1@gmail.com")
    c2, e2 = database.normalizar_email_antifraude("jperez+otro@googlemail.com")
    assert e1 == "" and e2 == ""
    assert c1 == "jperez@gmail.com"
    assert c1 == c2

    _, err_temp = database.normalizar_email_antifraude("hacker@yopmail.com")
    assert "desechables" in err_temp.lower()


def test_flujo_completo_3_desbloqueos_y_bloqueo_doble_reclamo(bd_sqlite_aislada):
    # 1. Solicitar OTP
    r_ini = database.iniciar_trial_verificacion("j.perez+1@gmail.com", "482910", ip_hash="ip_a")
    assert r_ini["ok"] is True

    # 2. Código incorrecto falla y suma intentos
    r_mal = database.confirmar_trial_verificacion("j.perez+1@gmail.com", "000000")
    assert r_mal["ok"] is False

    # 3. Código correcto abona exactamente 3 créditos
    r_ok = database.confirmar_trial_verificacion("j.perez+1@gmail.com", "482910", creditos_gratis=3)
    assert r_ok["ok"] is True
    assert r_ok["creditos_disponibles"] == 3

    # 4. Intentar reclamar de nuevo con alias Gmail (+2 o puntos) queda BLOQUEADO
    r_dup = database.iniciar_trial_verificacion("jperez+2@gmail.com", "111222", ip_hash="ip_b")
    assert r_dup["ok"] is False
    assert r_dup.get("ya_reclamado") is True


def test_limite_por_ip_max_2_cuentas_trial(bd_sqlite_aislada):
    for i, em in enumerate(("uno@empresa.es", "dos@empresa.es")):
        assert database.iniciar_trial_verificacion(em, "123456", ip_hash="ip_shared")["ok"] is True
        assert database.confirmar_trial_verificacion(em, "123456", creditos_gratis=3)["ok"] is True

    # La 3ª cuenta desde la misma IP es rechazada
    r3 = database.iniciar_trial_verificacion("tres@empresa.es", "654321", ip_hash="ip_shared")
    assert r3["ok"] is False
    assert "máximo" in r3["error"].lower()
