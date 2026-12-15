"""
Tests unitarios de Bloque P1:
- Generador SEO /observatorio (render HTML, Schema.org Dataset/FAQPage, filtro LO 1/2025).
- Extractor AEAT + Notarial (`parsear_ids_busqueda_boe` y prefijos SUB-NH / SUB-NN en regimen_lec).
- Generador automático de guiones virales desde benchmarks reales.
"""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.extractores.generar_observatorio_seo import render_observatorio_html
from src.extractores.regimen_lec import detectar_regimen_legal
from src.extractores.subastas_aeat_notarial import parsear_ids_busqueda_boe
from src.video_generator.generar_guiones_observatorio import generar_guiones_desde_benchmarks


SAMPLE_BENCH = {
    "total_cierres_registrados": 2,
    "global": {"vivienda": {"n": 2, "n_con_puja": 1, "pct_desiertas": 50.0, "mediana_pct_adjudicacion": 50.1, "min_pct": 50.1, "max_pct": 50.1}},
    "por_regimen": {"LO_1_2025": {"n": 1, "n_con_puja": 1, "pct_desiertas": 0.0, "mediana_pct_adjudicacion": 50.1}},
    "por_provincia": {"tarragona|all": {"n": 1, "n_con_puja": 1, "pct_desiertas": 0.0, "mediana_pct_adjudicacion": 50.1, "min_pct": 50.1, "max_pct": 50.1}},
    "ultimos_cierres": [
        {
            "id_subasta": "SUB-JA-2026-267614",
            "provincia": "tarragona",
            "codigo_postal": "43340",
            "localidad": "Tarragona • MONTBRIO",
            "subtipo": "vivienda",
            "regimen_legal": "LO_1_2025",
            "valor_subasta": 151775.26,
            "mejor_postura_final": 76050.0,
            "pct_adjudicacion": 50.1,
            "quedo_desierta": False,
            "fecha_conclusion": "2026-12-14T19:35:13",
        },
        {
            "id_subasta": "SUB-AT-2026-26R4186001577",
            "provincia": "granada",
            "codigo_postal": "18230",
            "localidad": "Granada • ATARFE",
            "subtipo": "terreno",
            "regimen_legal": "AEAT_5PCT",
            "valor_subasta": 125127.32,
            "mejor_postura_final": 0.0,
            "pct_adjudicacion": 0.0,
            "quedo_desierta": True,
            "fecha_conclusion": "2026-12-14T18:00:00",
        },
    ],
}


def test_render_observatorio_html_incluye_seo_schema_y_datos():
    html = render_observatorio_html(SAMPLE_BENCH, fecha_hoy="15/12/2026")
    assert '"@type": "Dataset"' in html
    assert '"@type": "FAQPage"' in html
    assert "SUB-JA-2026-267614" in html
    assert "50.1%" in html
    assert "Desierta (0 pujas)" in html
    assert "https://radar-alertas-bot.onrender.com/api/alertas" in html


def test_parsear_ids_busqueda_boe_aeat_y_notarial():
    html = """
    <ul>
      <li class="resultado-busqueda"><a href="detalleSubasta.php?idSub=SUB-AT-2026-26R0886001033&ver=1">Ver</a></li>
      <li class="resultado-busqueda"><a href="detalleSubasta.php?idSub=SUB-NH-2026-1666078&ver=1">Ver</a></li>
      <li class="resultado-busqueda"><a href="detalleSubasta.php?idSub=SUB-NH-2026-1666078&ver=1">Dup</a></li>
    </ul>
    """
    ids = parsear_ids_busqueda_boe(html, limite=10)
    assert ids == ["SUB-AT-2026-26R0886001033", "SUB-NH-2026-1666078"]
    assert detectar_regimen_legal(id_subasta="SUB-NH-2026-1666078")["codigo"] == "NOTARIAL"
    assert detectar_regimen_legal(id_subasta="SUB-NN-2026-1676076")["codigo"] == "NOTARIAL"


def test_generar_guiones_desde_benchmarks():
    md = generar_guiones_desde_benchmarks(SAMPLE_BENCH)
    assert "SUB-JA-2026-267614" in md
    assert "SUB-AT-2026-26R4186001577" in md
    assert "radaralertas.com/observatorio" in md
