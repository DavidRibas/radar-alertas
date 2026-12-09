"""
Geocodificador real de municipios españoles para RadarAlertas (0,00 €/mes).
Usa OpenStreetMap Nominatim con caché persistente en data/geo_cache.json:
una vez geocodificado un municipio (ej. Jumilla, Sueca, Fuengirola),
se resuelve en 0 ms sin volver a consultar la red.
"""
import json
import random
import time
from pathlib import Path
from typing import Tuple
import requests

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CACHE_PATH = BASE_DIR / "data" / "geo_cache.json"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {
    "User-Agent": "RadarAlertas-BOE-Map/2.0 (https://radaralertas.com; contacto@radaralertas.com)"
}

_GEO_CACHE = None
_LAST_REQ_TS = 0.0


def _cargar_cache() -> dict:
    global _GEO_CACHE
    if _GEO_CACHE is not None:
        return _GEO_CACHE
    if CACHE_PATH.exists():
        try:
            _GEO_CACHE = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(_GEO_CACHE, dict):
                return _GEO_CACHE
        except Exception:
            pass
    _GEO_CACHE = {}
    return _GEO_CACHE


def guardar_cache_geo():
    if _GEO_CACHE is None:
        return
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(
            json.dumps(_GEO_CACHE, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8"
        )
    except Exception:
        pass


def geocodificar_municipio_es(
    localidad: str,
    provincia: str,
    cp: str = "",
    fallback_lat: float = 40.4168,
    fallback_lng: float = -3.7038,
    permitir_red: bool = True
) -> Tuple[float, float]:
    """Devuelve (lat, lng) reales del municipio español + pequeño jitter (~600m) para no apilar pines idénticos."""
    global _LAST_REQ_TS
    cache = _cargar_cache()
    loc_c = (localidad or "").strip()
    prov_c = (provincia or "").strip()
    cp_c = (cp or "").strip()

    # Clave limpia normalizada
    clave = f"{loc_c.lower()}|{prov_c.lower()}"
    if not loc_c or loc_c.lower() in ("españa", "espana", "nacional", "depósito judicial", "área metropolitana"):
        return (
            round(fallback_lat + random.uniform(-0.025, 0.025), 4),
            round(fallback_lng + random.uniform(-0.025, 0.025), 4),
        )

    if clave in cache:
        lat, lng = cache[clave]
        return (
            round(lat + random.uniform(-0.005, 0.005), 4),
            round(lng + random.uniform(-0.005, 0.005), 4),
        )

    if permitir_red:
        # Respetar política de Nominatim (~1 req/seg)
        ahora = time.time()
        espera = 1.05 - (ahora - _LAST_REQ_TS)
        if espera > 0:
            time.sleep(espera)
        _LAST_REQ_TS = time.time()

        queries = []
        if cp_c and len(cp_c) == 5 and cp_c.isdigit():
            queries.append(f"{cp_c}, {loc_c}, España")
        queries.append(f"{loc_c}, {prov_c}, España" if prov_c else f"{loc_c}, España")

        for q in queries:
            try:
                r = requests.get(
                    NOMINATIM_URL,
                    params={"q": q, "format": "json", "countrycodes": "es", "limit": 1},
                    headers=HEADERS,
                    timeout=6,
                )
                if r.status_code == 200:
                    arr = r.json()
                    if arr:
                        lat = float(arr[0]["lat"])
                        lng = float(arr[0]["lon"])
                        # Validar caja geográfica de España (Península + Baleares + Canarias + Ceuta/Melilla)
                        if 27.4 <= lat <= 44.0 and -18.5 <= lng <= 4.7:
                            cache[clave] = [round(lat, 5), round(lng, 5)]
                            if len(cache) % 20 == 0:
                                guardar_cache_geo()
                            return (
                                round(lat + random.uniform(-0.005, 0.005), 4),
                                round(lng + random.uniform(-0.005, 0.005), 4),
                            )
            except Exception:
                break

    return (
        round(fallback_lat + random.uniform(-0.025, 0.025), 4),
        round(fallback_lng + random.uniform(-0.025, 0.025), 4),
    )
