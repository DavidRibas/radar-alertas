"""
Extractor Dedicado de Subastas de la Agencia Tributaria (AEAT) y Subastas Notariales (BOE)
==========================================================================================
Amplía la cobertura oficial de RadarAlertas más allá de las subastas judiciales (Juzgados):
  - Agencia Tributaria (SUBASTA.ORIGEN = 'A', prefijo SUB-AT-*): inmuebles embargados por
    Hacienda (depósito 5%, Reglamento General de Recaudación, sin prórroga final, 15 días).
  - Subastas Notariales (SUBASTA.ORIGEN = 'N', prefijos SUB-NH-* / SUB-NN-* / SUB-NV-*):
    ventas extrajudiciales ante Notario (art. 129 LH, menor competencia que juzgados).
"""
import re
import time
from typing import Dict, List, Set

import requests
from bs4 import BeautifulSoup

BOE_SEARCH_URL = "https://subastas.boe.es/subastas_ava.php"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9",
}


def parsear_ids_busqueda_boe(html_text: str, limite: int = 40) -> List[str]:
    """Extrae los IDs `SUB-...` del listado HTML de resultados de `subastas_ava.php`."""
    soup = BeautifulSoup(html_text or "", "html.parser")
    ids: List[str] = []
    vistos: Set[str] = set()
    for item in soup.find_all("li", class_="resultado-busqueda"):
        if len(ids) >= limite:
            break
        a = item.find("a", href=lambda x: x and "idSub=" in x)
        if not a:
            continue
        m = re.search(r"idSub=([A-Z0-9\-]+)", a["href"])
        if m:
            sid = m.group(1)
            if sid not in vistos:
                vistos.add(sid)
                ids.append(sid)
    return ids


def buscar_subastas_por_origen(origen: str = "A", tipo_bien: str = "I", limite: int = 30) -> List[str]:
    """
    Consulta `subastas.boe.es` filtrando por origen oficial:
      - origen='A': Agencia Tributaria (AEAT)
      - origen='N': Notariales
    """
    data = {
        "campo[0]": "SUBASTA.ORIGEN",
        "dato[0]": origen,
        "campo[2]": "SUBASTA.ESTADO.CODIGO",
        "dato[2]": "EJ",
        "page_hits": str(limite),
        "sort_field[0]": "SUBASTA.FECHA_FIN",
        "sort_order[0]": "asc",
        "accion": "Buscar",
    }
    if tipo_bien:
        data["campo[3]"] = "BIEN.TIPO"
        data["dato[3]"] = tipo_bien
    try:
        r = requests.post(BOE_SEARCH_URL, headers=HEADERS, data=data, timeout=12)
        if r.status_code != 200:
            return []
        return parsear_ids_busqueda_boe(r.text, limite=limite)
    except Exception as e:
        print(f"⚠️ Error consultando subastas origen={origen}: {e}")
        return []


def extraer_subastas_aeat_y_notariales(
    ids_vistos: Set[str],
    max_aeat: int = 12,
    max_notarial: int = 6,
    max_segundos: int = 25,
) -> List[Dict]:
    """
    Obtiene fichas detalladas de nuevas subastas activas de AEAT y Notariales que aún
    no estén en `ids_vistos`, respetando un límite duro de tiempo para el cron diario.
    """
    from src.extractores.boe_inmuebles import filtrar_mejores_chollos

    t0 = time.monotonic()
    resultados: List[Dict] = []

    # 1. Subastas Notariales (muy exclusivas y pocas activas a la vez -> prioridad alta)
    ids_not = [i for i in buscar_subastas_por_origen("N", tipo_bien="I", limite=15) if i not in ids_vistos]
    if ids_not and (time.monotonic() - t0) < max_segundos:
        not_items = filtrar_mejores_chollos(
            ids_not[:10],
            max_resultados=max_notarial,
            min_valor=10000.0,
            min_ahorro=0,
            max_segundos=max(8, int(max_segundos / 2)),
        )
        for it in not_items:
            it["origen_fuente"] = "NOTARIAL"
            resultados.append(it)

    # 2. Subastas Agencia Tributaria (AEAT)
    restante = max(5, int(max_segundos - (time.monotonic() - t0)))
    ids_aeat = [i for i in buscar_subastas_por_origen("A", tipo_bien="I", limite=40) if i not in ids_vistos]
    if ids_aeat and restante >= 5:
        aeat_items = filtrar_mejores_chollos(
            ids_aeat[:24],
            max_resultados=max_aeat,
            min_valor=15000.0,
            min_ahorro=15,
            max_segundos=restante,
        )
        for it in aeat_items:
            it["origen_fuente"] = "AEAT"
            resultados.append(it)

    print(
        f"🏛️ Nuevas fuentes oficiales (AEAT + Notarial): +{len(resultados)} fichas "
        f"(Notariales candidatas={len(ids_not)}, AEAT candidatas={len(ids_aeat)}) en {time.monotonic() - t0:.1f}s."
    )
    return resultados
