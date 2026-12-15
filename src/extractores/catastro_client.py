"""
Cliente Oficial Sede Electrónica del Catastro (`Consulta_DNPRC`) + Estimador de Costes Ocultos
==============================================================================================
Consulta el servicio público y gratuito de la Dirección General del Catastro (sin certificado
digital) para obtener los datos físicos reales de un inmueble a partir de su Referencia Catastral
(14 o 20 caracteres): superficie construida (m²), año de construcción, uso principal, clase
(UR/RU), coeficiente de participación y dirección catastral oficial.

Todas las respuestas se cachean 90 días en `catastro_cache` (Neon PostgreSQL / SQLite fallback)
para responder en 0 ms en consultas repetidas y respetar el servicio público del Catastro.
"""
import re
import xml.etree.ElementTree as ET
from typing import Dict, Optional

import requests

CATASTRO_DNPRC_URL = (
    "https://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/"
    "OVCCallejero.asmx/Consulta_DNPRC"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "application/xml, text/xml, */*",
}


def normalizar_referencia_catastral(rc_raw: str) -> str:
    """Limpia y valida una Referencia Catastral española (14 o 20 caracteres alfanuméricos)."""
    if not rc_raw:
        return ""
    s = str(rc_raw).strip().upper()
    if any(k in s.lower() for k in ("no consta", "consultar", "edicto", "sin ref")):
        return ""
    limpio = re.sub(r"[^A-Z0-9]", "", s)
    if len(limpio) in (14, 18, 20):
        return limpio
    # A veces el edicto trae texto extra antes/después de la RC de 20 chars
    m20 = re.search(r"\b([0-9]{7}[A-Z]{2}[0-9]{4}[A-Z][0-9]{4}[A-Z]{2})\b", s)
    if m20:
        return m20.group(1)
    m14 = re.search(r"\b([0-9]{7}[A-Z]{2}[0-9]{4}[A-Z])\b", s)
    if m14:
        return m14.group(1)
    return ""


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _find_first_text(elem: ET.Element, tag_name: str) -> str:
    for node in elem.iter():
        if _local_name(node.tag).lower() == tag_name.lower():
            if node.text and node.text.strip():
                return node.text.strip()
    return ""


def _parse_float_es(txt: str) -> Optional[float]:
    if not txt:
        return None
    clean = re.sub(r"[^\d,\.]", "", str(txt).strip())
    if not clean:
        return None
    if "," in clean:
        clean = clean.replace(".", "").replace(",", ".")
    try:
        return float(clean)
    except ValueError:
        return None


def _parse_int_safe(txt: str) -> Optional[int]:
    if not txt:
        return None
    m = re.search(r"(\d{4})", str(txt))
    if not m:
        return None
    val = int(m.group(1))
    return val if 1500 <= val <= 2100 else None


def parsear_xml_dnprc(xml_text: str, rc: str = "") -> Optional[Dict]:
    """
    Parsea la respuesta XML oficial de `Consulta_DNPRC` (agnóstico a namespaces).
    Soporta tanto un inmueble único (`<bico><bi>`) como fincas multi-unidad (`<lrcdnp>`).
    Devuelve None si el XML contiene error (`<lerr>`) o no incluye datos físicos válidos.
    """
    if not xml_text or "<" not in xml_text:
        return None
    try:
        root = ET.fromstring(xml_text.strip().encode("utf-8"))
    except ET.ParseError:
        return None

    # Comprobar si el Catastro devolvió error explícito (<lerr><err><des>)
    err_desc = _find_first_text(root, "des")
    cudnp = _find_first_text(root, "cudnp")
    if err_desc and (not cudnp or cudnp == "0"):
        return None

    # Localizar nodo principal <bi> (bien inmueble) o primer <rcdnp>
    bi_node = None
    for node in root.iter():
        if _local_name(node.tag).lower() == "bi":
            bi_node = node
            break

    target = bi_node if bi_node is not None else root
    sfc_txt = _find_first_text(target, "sfc")
    ant_txt = _find_first_text(target, "ant")
    luso_txt = _find_first_text(target, "luso")
    cpt_txt = _find_first_text(target, "cpt")
    cn_txt = _find_first_text(target, "cn")
    ldt_txt = _find_first_text(target, "ldt")

    # Si no había <sfc> en <debi>, intentar sumar superficies construidas de <lcons>/<cons>/<dfcons>/<stl>
    sfc = _parse_float_es(sfc_txt)
    if sfc is None or sfc <= 0:
        stl_vals = []
        for node in root.iter():
            if _local_name(node.tag).lower() == "stl" and node.text:
                v = _parse_float_es(node.text)
                if v and v > 0:
                    stl_vals.append(v)
        if stl_vals:
            sfc = round(sum(stl_vals), 2)

    anio = _parse_int_safe(ant_txt)
    cpt = _parse_float_es(cpt_txt)
    clase = (cn_txt or "").strip().upper()
    if clase == "UR":
        clase_label = "Urbano"
    elif clase == "RU":
        clase_label = "Rústico"
    else:
        clase_label = clase or ""

    if sfc is None and anio is None and not luso_txt and not ldt_txt:
        return None

    return {
        "referencia_catastral": rc,
        "superficie_m2": round(sfc, 1) if sfc is not None else None,
        "anio_construccion": anio,
        "uso_principal": luso_txt or "",
        "clase": clase or "",
        "clase_label": clase_label,
        "coeficiente_participacion": round(cpt, 4) if cpt is not None else None,
        "direccion_catastral": ldt_txt or "",
        "raw_ok": True,
        "from_cache": False,
    }


def consultar_catastro_por_rc(
    rc_raw: str,
    usar_cache: bool = True,
    permitir_red: bool = True,
    session: Optional[requests.Session] = None,
) -> Optional[Dict]:
    """
    Obtiene los datos físicos oficiales del Catastro para una Referencia Catastral:
    1. Consulta `catastro_cache` (Neon PostgreSQL / SQLite, TTL 90 días).
    2. En cache miss (y si permitir_red=True), llama a `Consulta_DNPRC` (timeout 5s).
    3. Guarda el resultado en `catastro_cache` (90 días si OK, 7 días si sin datos).
    """
    rc = normalizar_referencia_catastral(rc_raw)
    if not rc:
        return None

    if usar_cache:
        try:
            from src.telegram_bot.database import obtener_catastro_cache

            cached = obtener_catastro_cache(rc)
            if cached is not None:
                if not cached.get("raw_ok"):
                    return None
                if cached.get("clase") == "UR":
                    cached["clase_label"] = "Urbano"
                elif cached.get("clase") == "RU":
                    cached["clase_label"] = "Rústico"
                else:
                    cached["clase_label"] = cached.get("clase") or ""
                return cached
        except Exception:
            pass

    if not permitir_red:
        return None

    cli = session or requests
    try:
        r = cli.get(
            CATASTRO_DNPRC_URL,
            params={"Provincia": "", "Municipio": "", "RC": rc},
            headers=HEADERS,
            timeout=(4, 6),
        )
        if r.status_code != 200 or not r.text:
            return None
        parsed = parsear_xml_dnprc(r.text, rc=rc)
    except Exception:
        return None

    if usar_cache:
        try:
            from src.telegram_bot.database import guardar_catastro_cache

            if parsed:
                guardar_catastro_cache(parsed, ttl_dias=90)
            else:
                guardar_catastro_cache({"referencia_catastral": rc, "raw_ok": False}, ttl_dias=7)
        except Exception:
            pass

    return parsed


def estimar_costes_ocultos_inmueble(
    tasacion_num: float = 0.0,
    salida_num: float = 0.0,
    subtipo: str = "vivienda",
    superficie_m2: Optional[float] = None,
    anio_construccion: Optional[int] = None,
) -> Dict:
    """
    Estima el desglose orientativo de costes ocultos y afecciones reales en una subasta
    inmobiliaria española:
      - IBI pendiente (afección legal hasta 4 años + año en curso, Art. 78 LGT).
      - Comunidad de propietarios (afección real año en curso + 3 anteriores = 42 meses, Art. 9.1.e LPH).
      - Inscripción registral y cancelación de cargas posteriores (Art. 674 LEC).
      - Ratios de precio/m² cuando se conoce la superficie catastral oficial.
    """
    sub = (subtipo or "vivienda").lower().strip()
    tas = max(0.0, float(tasacion_num or 0.0))
    sal = max(0.0, float(salida_num or 0.0))

    # 1. IBI orientativo (afección 4 ejercicios)
    if sub in ("garaje", "trastero"):
        ibi_anual = max(45.0, min(180.0, round(tas * 0.003))) if tas > 0 else 75.0
        comunidad_mes = 18.0
    elif sub in ("terreno", "solar", "rustico", "finca"):
        ibi_anual = max(60.0, min(600.0, round(tas * 0.002))) if tas > 0 else 120.0
        comunidad_mes = 0.0
    elif sub in ("nave", "local", "oficina"):
        ibi_anual = max(180.0, min(1400.0, round(tas * 0.0032))) if tas > 0 else 350.0
        comunidad_mes = 45.0
    else:
        # Vivienda estándar: valor catastral ~45% tasación * tipo medio 0.65% ≈ 0.29% tasación/año
        ibi_anual = max(160.0, min(1100.0, round(tas * 0.0029))) if tas > 0 else 320.0
        comunidad_mes = 55.0

    ibi_4_anios = round(ibi_anual * 4)
    comunidad_42m = round(comunidad_mes * 42)
    registro_cancelacion = 450
    total_afecciones = ibi_4_anios + comunidad_42m + registro_cancelacion

    # 2. Ratios €/m² si hay superficie catastral real
    sup = float(superficie_m2) if (superficie_m2 is not None and float(superficie_m2) > 0) else None
    eur_m2_salida = round(sal / sup) if (sup and sal > 0) else None
    eur_m2_tasacion = round(tas / sup) if (sup and tas > 0) else None

    return {
        "ibiAnualEst": round(ibi_anual),
        "ibi4AniosEst": ibi_4_anios,
        "comunidadMesEst": round(comunidad_mes),
        "comunidad42mEst": comunidad_42m,
        "registroCancelacionEst": registro_cancelacion,
        "plusvaliaNota": "IIVTNU (Plusvalía municipal): en adjudicación judicial la asume el ejecutado (salvo pacto); tenla en cuenta al revender.",
        "totalAfeccionesEst": total_afecciones,
        "eurM2Salida": eur_m2_salida,
        "eurM2Tasacion": eur_m2_tasacion,
        "antiguedadAnios": (2026 - int(anio_construccion)) if anio_construccion else None,
    }


def enriquecer_catalogo_catastro_y_costes(
    items: list,
    max_red: int = 30,
    max_segundos: int = 25,
) -> Dict:
    """
    Enriquece el catálogo de inmuebles con:
      1) Datos físicos oficiales del Catastro (`m²`, año, uso, clase) desde `catastro_cache`
         (Neon/SQLite) y hasta `max_red` consultas respetuosas nuevas a `Consulta_DNPRC`.
      2) Desglose orientativo de `costesOcultosEst` (IBI 4 años, Comunidad 42m, Registro, €/m²).
    """
    import time as _time

    t0 = _time.monotonic()
    consultas_red = 0
    enriquecidos_cat = 0
    enriquecidos_costes = 0
    session = requests.Session()

    for it in items:
        if it.get("tipo") != "inmueble":
            continue
        dos = it.get("dossier")
        if not isinstance(dos, dict):
            continue

        cat_data = dos.get("catastro")
        rc = normalizar_referencia_catastral(dos.get("referenciaCatastral") or "")
        if (not isinstance(cat_data, dict) or not cat_data.get("superficie_m2")) and rc:
            puede_red = (consultas_red < max_red) and ((_time.monotonic() - t0) < max_segundos)
            res = consultar_catastro_por_rc(rc, usar_cache=True, permitir_red=puede_red, session=session)
            if res:
                if not res.get("from_cache"):
                    consultas_red += 1
                    _time.sleep(0.15)
                cat_data = {
                    "referenciaCatastral": res.get("referencia_catastral", rc),
                    "superficieM2": res.get("superficie_m2"),
                    "anioConstruccion": res.get("anio_construccion"),
                    "usoPrincipal": res.get("uso_principal") or "",
                    "clase": res.get("clase") or "",
                    "claseLabel": res.get("clase_label") or "",
                    "coeficiente": res.get("coeficiente_participacion"),
                    "direccionCatastral": res.get("direccion_catastral") or "",
                }
                dos["catastro"] = cat_data
                if res.get("superficie_m2"):
                    dos["superficieM2"] = f"{round(float(res['superficie_m2'])):d} m² (Catastro)"
                enriquecidos_cat += 1

        sup_num = None
        anio_num = None
        if isinstance(cat_data, dict):
            sup_num = cat_data.get("superficieM2")
            anio_num = cat_data.get("anioConstruccion")
        dos["costesOcultosEst"] = estimar_costes_ocultos_inmueble(
            tasacion_num=float(dos.get("tasacionNum") or 0),
            salida_num=float(dos.get("salidaNum") or 0),
            subtipo=str(dos.get("subtipo") or it.get("subtipo") or "vivienda"),
            superficie_m2=sup_num,
            anio_construccion=anio_num,
        )
        enriquecidos_costes += 1

    return {
        "enriquecidos_catastro": enriquecidos_cat,
        "consultas_red_catastro": consultas_red,
        "enriquecidos_costes": enriquecidos_costes,
        "duracion_seg": round(_time.monotonic() - t0, 1),
    }
