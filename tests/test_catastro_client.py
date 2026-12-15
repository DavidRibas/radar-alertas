"""
Tests unitarios e integración para el Cliente Catastro (`Consulta_DNPRC`), caché Neon/SQLite
y Estimador de Costes Ocultos / Afecciones (Sprint 3).
"""
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.extractores import catastro_client as cat
from src.telegram_bot import database, db_adapter


XML_DNPRC_URBANO_SAMPLE = """<?xml version="1.0" encoding="utf-8"?>
<consulta_dnp xmlns="http://www.catastro.meh.es/">
  <control><cudnp>1</cudnp><cucons>1</cucons></control>
  <bico>
    <bi>
      <idbi>
        <cn>UR</cn>
        <rc><pc1>9872023</pc1><pc2>VH5797S</pc2><car>0001</car><cc1>W</cc1><cc2>X</cc2></rc>
      </idbi>
      <ldt>CL MAYOR 12 Es:1 Pl:03 Pt:02 28013 MADRID (MADRID)</ldt>
      <debi>
        <luso>Residencial</luso>
        <sfc>94</sfc>
        <cpt>4,25</cpt>
        <ant>1978</ant>
      </debi>
    </bi>
  </bico>
</consulta_dnp>
"""

XML_DNPRC_ERROR_SAMPLE = """<?xml version="1.0" encoding="utf-8"?>
<consulta_dnp xmlns="http://www.catastro.meh.es/">
  <control><cudnp>0</cudnp><cuerr>1</cuerr></control>
  <lerr><err><cod>43</cod><des>NO EXISTE INMUEBLE CON LA REFERENCIA CATASTRAL INDICADA</des></err></lerr>
</consulta_dnp>
"""


@pytest.fixture()
def bd_sqlite_aislada(tmp_path, monkeypatch):
    db_file = tmp_path / "test_catastro_v2.db"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECT", raising=False)
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)
    monkeypatch.setattr(database, "DB_PATH", db_file)
    monkeypatch.setattr(db_adapter, "DEFAULT_SQLITE_PATH", db_file)
    database.inicializar_bd()
    return db_file


def test_normalizar_referencia_catastral():
    assert cat.normalizar_referencia_catastral("9872023 VH5797S 0001 WX") == "9872023VH5797S0001WX"
    assert cat.normalizar_referencia_catastral("9872023VH5797S") == "9872023VH5797S"
    assert cat.normalizar_referencia_catastral("No consta en edicto") == ""
    assert cat.normalizar_referencia_catastral("12345") == ""


def test_parsear_xml_dnprc_urbano_y_error():
    res = cat.parsear_xml_dnprc(XML_DNPRC_URBANO_SAMPLE, rc="9872023VH5797S0001WX")
    assert res is not None
    assert res["superficie_m2"] == 94.0
    assert res["anio_construccion"] == 1978
    assert res["uso_principal"] == "Residencial"
    assert res["clase"] == "UR"
    assert res["clase_label"] == "Urbano"
    assert res["coeficiente_participacion"] == pytest.approx(4.25)
    assert "CL MAYOR 12" in res["direccion_catastral"]

    assert cat.parsear_xml_dnprc(XML_DNPRC_ERROR_SAMPLE, rc="0000000XX0000X0000XX") is None


def test_catastro_cache_hit_sin_llamada_red(bd_sqlite_aislada, monkeypatch):
    llamadas_red = {"n": 0}

    class FakeResp:
        status_code = 200
        text = XML_DNPRC_URBANO_SAMPLE

    def fake_get(*args, **kwargs):
        llamadas_red["n"] += 1
        return FakeResp()

    monkeypatch.setattr(cat.requests, "get", fake_get)

    # 1ª llamada -> Cache MISS -> 1 petición HTTP y guarda en catastro_cache
    r1 = cat.consultar_catastro_por_rc("9872023VH5797S0001WX", usar_cache=True, permitir_red=True)
    assert r1 is not None
    assert r1["superficie_m2"] == 94.0
    assert r1["from_cache"] is False
    assert llamadas_red["n"] == 1

    # 2ª llamada -> Cache HIT -> 0 peticiones HTTP adicionales
    r2 = cat.consultar_catastro_por_rc("9872023VH5797S0001WX", usar_cache=True, permitir_red=True)
    assert r2 is not None
    assert r2["superficie_m2"] == 94.0
    assert r2["from_cache"] is True
    assert llamadas_red["n"] == 1


def test_estimar_costes_ocultos_por_subtipo_y_m2():
    viv = cat.estimar_costes_ocultos_inmueble(
        tasacion_num=200000, salida_num=100000, subtipo="vivienda", superficie_m2=100, anio_construccion=1985
    )
    assert viv["ibi4AniosEst"] > 1000
    assert viv["comunidad42mEst"] == 2310
    assert viv["registroCancelacionEst"] == 450
    assert viv["totalAfeccionesEst"] == viv["ibi4AniosEst"] + 2310 + 450
    assert viv["eurM2Salida"] == 1000
    assert viv["eurM2Tasacion"] == 2000

    terr = cat.estimar_costes_ocultos_inmueble(tasacion_num=80000, salida_num=30000, subtipo="terreno")
    assert terr["comunidad42mEst"] == 0
    assert terr["registroCancelacionEst"] == 450
