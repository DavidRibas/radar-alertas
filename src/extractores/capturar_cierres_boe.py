"""
Capturador Histórico de Cierres del BOE y Compilador de Benchmarks (Observatorio v2).
====================================================================================
Al cerrar una subasta en subastas.boe.es (estado EJ -> CL/CN/SU), el Portal de
Subastas elimina el expediente de las búsquedas públicas activas, pero conserva
accesible su detalle (`ver=1`), su pestaña de pujas (`ver=5`, con la puja máxima
o la mención "La subasta no ha recibido pujas") y el PDF `verCertificadoCierre.php`.

Este módulo:
1. Registra las subastas activas del catálogo diario en `subastas_catalogo` (Neon/SQLite).
2. Detecta subastas vencidas (en `subastas_catalogo` y en `docs/data/cerradas_recientes.json`)
   que aún no constan en `historico_cierres`.
3. Consulta respetuosamente `ver=1`, `ver=5` (y `verCertificadoCierre.php` si procede)
   para extraer: estado final (CL/CN/SU), régimen legal (LO_1_2025 vs PRE_2025 vs AEAT),
   mejor postura final, % de adjudicación sobre valor subasta y bandera `quedo_desierta`.
4. Persiste cada cierre de forma idempotente en `historico_cierres` y compila los
   agregados estadísticos a `docs/data/benchmarks_cierre.json` (servido gratis por Vercel CDN).
"""
import io
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

BOE_BASE_URL = "https://subastas.boe.es/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9",
}


def limpiar_precio_eur(texto: str) -> float:
    """Convierte importes estilo BOE ('151.775,26 €', '76.050 €', '0,00 €') en float."""
    if not texto:
        return 0.0
    t_low = str(texto).strip().lower()
    if any(k in t_low for k in ("no consta", "sin puja", "sin tramos", "consultar")):
        return 0.0
    m = re.search(r"(\d[\d\.]*,\d{1,2}|\d[\d\.]*)", str(texto))
    if not m:
        return 0.0
    num_str = m.group(1)
    if "," in num_str:
        num_str = num_str.replace(".", "").replace(",", ".")
    elif num_str.count(".") > 1 or (num_str.count(".") == 1 and len(num_str.split(".")[1]) == 3):
        num_str = num_str.replace(".", "")
    try:
        return float(num_str)
    except ValueError:
        return 0.0


def normalizar_subtipo(subtipo: str = "", subtipo_label: str = "", titulo: str = "") -> str:
    """Normaliza el subtipo del activo a una taxonomía estable para los benchmarks."""
    s = f"{subtipo} {subtipo_label}".lower().strip()
    if not s:
        s = (titulo or "").lower()
    if any(k in s for k in ("vehiculo", "vehículo", "coche", "furgon", "moto", "camion")):
        return "vehiculo"
    if any(k in s for k in ("garaje", "aparcamiento", "parking", "cochera")):
        return "garaje"
    if "trastero" in s:
        return "trastero"
    if any(k in s for k in ("nave", "industrial", "almacen", "almacén")):
        return "nave"
    if any(k in s for k in ("local", "oficina", "comercial")):
        return "local"
    if any(k in s for k in ("terreno", "solar", "suelo", "finca", "rustic", "rústic", "parcela")):
        return "terreno"
    if any(k in s for k in ("vivienda", "piso", "chalet", "atico", "ático", "casa", "residencial", "urbano")):
        return "vivienda"
    return "inmueble"


def detectar_regimen_desde_html(
    texto_avisos: str = "",
    tipo_subasta: str = "",
    valor_subasta: float = 0.0,
    deposito_num: float = 0.0,
    fecha_inicio_iso: str = "",
) -> str:
    """
    Detecta el régimen legal de la subasta cruzando aviso explícito del BOE + ratio de depósito:
    - LO_1_2025: pujas secretas sin prórroga + depósito 20% (inmuebles judiciales tras 03/04/2025)
    - AEAT_5PCT: subasta administrativa de la Agencia Tributaria
    - NOTARIAL: subasta notarial
    - PRE_2025: puja pública con prórroga hasta 24h + depósito 5%
    """
    av = (texto_avisos or "").lower()
    tipo_low = (tipo_subasta or "").lower()

    if "agencia tributaria" in tipo_low:
        return "AEAT_5PCT"
    if "notarial" in tipo_low:
        return "NOTARIAL"

    if (
        "pujas han sido secretas" in av
        or "pujas son secretas" in av
        or "no ha existido posibilidad de prórroga" in av
        or "no existe posibilidad de prórroga" in av
    ):
        return "LO_1_2025"

    if valor_subasta > 0 and deposito_num > 0:
        ratio = deposito_num / valor_subasta
        if 0.17 <= ratio <= 0.23:
            return "LO_1_2025"
        if 0.03 <= ratio <= 0.08:
            return "PRE_2025"

    if (
        "puja más alta realizada ha sido pública" in av
        or "puja más alta realizada es pública" in av
        or "prórroga hasta un máximo de 24 horas" in av
    ):
        return "PRE_2025"

    if fecha_inicio_iso and fecha_inicio_iso >= "2025-04-03" and "judicial" in tipo_low:
        return "LO_1_2025"

    return "DESCONOCIDO"


def _extraer_fecha_iso(texto: str) -> str:
    if not texto:
        return ""
    m_iso = re.search(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})", texto)
    if m_iso:
        return m_iso.group(1)
    m_es = re.search(r"(\d{2})-(\d{2})-(\d{4})\s+(\d{2}):(\d{2})(?::(\d{2}))?", texto)
    if m_es:
        d, mo, y, h, mi, sec = m_es.groups()
        return f"{y}-{mo}-{d}T{h}:{mi}:{sec or '00'}"
    return ""


def _absolutizar_url_boe(href: str) -> str:
    h = (href or "").strip()
    if not h:
        return ""
    if h.startswith("http://") or h.startswith("https://"):
        return h
    h = h.lstrip("./")
    return f"{BOE_BASE_URL}{h}"


def parsear_estado_y_cierre_ver1(html_text: str, id_subasta: str = "") -> Dict:
    """
    Parsea la pestaña `ver=1` (Información general) de una subasta del BOE para determinar
    su estado real (CL/CN/SU/EJ), régimen legal, importes oficiales y enlace al certificado de cierre.
    """
    soup = BeautifulSoup(html_text or "", "html.parser")
    datos: Dict[str, str] = {}
    for tr in soup.find_all("tr"):
        th, td = tr.find("th"), tr.find("td")
        if th and td:
            datos[th.get_text(" ", strip=True).lower()] = td.get_text(" ", strip=True)

    avisos_parts: List[str] = []
    for box in soup.select("div.aviso, div.alerta, div.caja"):
        txt = box.get_text(" ", strip=True)
        if txt and len(txt) < 600:
            avisos_parts.append(txt)
    texto_avisos = " | ".join(avisos_parts)
    av_low = texto_avisos.lower()

    # Detectar estado final del expediente
    if any(k in av_low for k in ("ha sido cancelada", "subasta cancelada", "cancelada por la autoridad")):
        estado_final = "CN"
    elif any(k in av_low for k in ("está suspendida", "ha sido suspendida", "subasta suspendida")):
        estado_final = "SU"
    elif any(
        k in av_low
        for k in (
            "la subasta ha concluido",
            "ha concluido su periodo de pujas",
            "subasta concluida",
            "subasta finalizada",
            "finalización de la subasta",
        )
    ):
        estado_final = "CL"
    else:
        estado_final = "EJ"

    # Buscar enlace al Certificado de cierre
    url_cert = ""
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "vercertificadocierre" in href.lower():
            url_cert = _absolutizar_url_boe(href)
            break

    valor_subasta = limpiar_precio_eur(datos.get("valor subasta", ""))
    tasacion = limpiar_precio_eur(datos.get("tasación", "") or datos.get("valor de tasación", ""))
    cantidad_reclamada = limpiar_precio_eur(datos.get("cantidad reclamada", ""))
    deposito_num = limpiar_precio_eur(datos.get("importe del depósito", ""))
    tipo_subasta = datos.get("tipo de subasta", "")
    fecha_inicio_iso = _extraer_fecha_iso(datos.get("fecha de inicio", ""))
    fecha_conclusion_iso = _extraer_fecha_iso(datos.get("fecha de conclusión", ""))
    lotes_raw = datos.get("lotes", "")

    valor_ref = valor_subasta if valor_subasta > 0 else tasacion
    regimen_legal = detectar_regimen_desde_html(
        texto_avisos=texto_avisos,
        tipo_subasta=tipo_subasta,
        valor_subasta=valor_ref,
        deposito_num=deposito_num,
        fecha_inicio_iso=fecha_inicio_iso,
    )

    return {
        "id_subasta": id_subasta or datos.get("identificador", ""),
        "estado_final": estado_final,
        "tipo_subasta": tipo_subasta,
        "valor_subasta": valor_subasta,
        "tasacion": tasacion,
        "valor_referencia": valor_ref,
        "cantidad_reclamada": cantidad_reclamada,
        "deposito_num": deposito_num,
        "regimen_legal": regimen_legal,
        "fecha_inicio": fecha_inicio_iso,
        "fecha_conclusion": fecha_conclusion_iso,
        "url_certificado_cierre": url_cert,
        "tiene_lotes": bool(lotes_raw and "sin lotes" not in lotes_raw.lower()),
        "texto_avisos": texto_avisos[:400],
    }


def parsear_puja_ver5(html_text: str) -> Dict:
    """
    Parsea la pestaña `ver=5` (Pujas) de una subasta concluida del BOE.
    Soporta tanto el bloque estándar `#idBloqueDatos8` como tablas multi-lote.
    """
    soup = BeautifulSoup(html_text or "", "html.parser")

    url_cert = ""
    for a in soup.find_all("a", href=True):
        if "vercertificadocierre" in a["href"].lower():
            url_cert = _absolutizar_url_boe(a["href"])
            break

    avisos_txt = " | ".join(
        el.get_text(" ", strip=True)
        for el in soup.select("div.aviso, div.alerta")
        if el.get_text(" ", strip=True)
    )

    bloque_puja = soup.find(id="idBloqueDatos8")
    if bloque_puja:
        # 1. Caso subasta multi-lote: tabla oficial con <td headers="cantidad">
        celdas_cant = bloque_puja.select('td[headers="cantidad"]')
        if celdas_cant:
            importes_lotes = [limpiar_precio_eur(td.get_text(" ", strip=True)) for td in celdas_cant]
            importes_pos = [v for v in importes_lotes if v > 0]
            if importes_pos:
                return {
                    "mejor_postura_final": round(sum(importes_pos), 2),
                    "quedo_desierta": False,
                    "puja_encontrada": True,
                    "es_multilote": True,
                    "url_certificado_cierre": url_cert,
                    "avisos_txt": avisos_txt[:350],
                }
            # Todas las celdas de importe de puja están vacías -> ningún lote recibió pujas
            return {
                "mejor_postura_final": 0.0,
                "quedo_desierta": True,
                "puja_encontrada": True,
                "es_multilote": True,
                "url_certificado_cierre": url_cert,
                "avisos_txt": avisos_txt[:350],
            }

        # 2. Caso subasta estándar sin lotes
        txt_bloque = bloque_puja.get_text(" ", strip=True)
        low_b = txt_bloque.lower()
        if any(k in low_b for k in ("no ha recibido pujas", "sin pujas", "no se han realizado pujas")):
            return {
                "mejor_postura_final": 0.0,
                "quedo_desierta": True,
                "puja_encontrada": True,
                "url_certificado_cierre": url_cert,
                "avisos_txt": avisos_txt[:350],
            }
        strong = bloque_puja.find("strong", class_="destaca") or bloque_puja.find("strong")
        if strong:
            val = limpiar_precio_eur(strong.get_text(" ", strip=True))
            if val > 0:
                return {
                    "mejor_postura_final": val,
                    "quedo_desierta": False,
                    "puja_encontrada": True,
                    "url_certificado_cierre": url_cert,
                    "avisos_txt": avisos_txt[:350],
                }
        m_eur = re.search(r"(\d[\d\.]*(?:,\d{1,2})?)\s*€", txt_bloque)
        if m_eur:
            val = limpiar_precio_eur(m_eur.group(1))
            if val > 0:
                return {
                    "mejor_postura_final": val,
                    "quedo_desierta": False,
                    "puja_encontrada": True,
                    "url_certificado_cierre": url_cert,
                    "avisos_txt": avisos_txt[:350],
                }

    # Fallback: buscar texto completo de la pestaña (p.ej. subastas con lotes o variaciones HTML)
    full_txt = soup.get_text(" ", strip=True)
    full_low = full_txt.lower()

    if any(k in full_low for k in ("la subasta no ha recibido pujas", "no se han realizado pujas", "sin pujas")):
        return {
            "mejor_postura_final": 0.0,
            "quedo_desierta": True,
            "puja_encontrada": True,
            "url_certificado_cierre": url_cert,
            "avisos_txt": avisos_txt[:350],
        }

    m_puja = re.search(
        r"(?:puja\s+m[aá]xima\s+de\s+la\s+subasta|puja\s+m[aá]s\s+alta|mejor\s+postura)\D{0,40}(\d[\d\.]*,\d{2}\s*€?)",
        full_txt,
        re.IGNORECASE,
    )
    if m_puja:
        val = limpiar_precio_eur(m_puja.group(1))
        if val > 0:
            return {
                "mejor_postura_final": val,
                "quedo_desierta": False,
                "puja_encontrada": True,
                "url_certificado_cierre": url_cert,
                "avisos_txt": avisos_txt[:350],
            }

    # Multi-lote: sumar pujas destacadas si hubiera tabla de lotes con importes
    pujas_lotes = [
        limpiar_precio_eur(td.get_text(" ", strip=True))
        for td in soup.select("table td strong, table td.destaca")
        if "€" in td.get_text(" ", strip=True)
    ]
    pujas_lotes = [p for p in pujas_lotes if p > 0]
    if pujas_lotes:
        return {
            "mejor_postura_final": round(sum(pujas_lotes), 2),
            "quedo_desierta": False,
            "puja_encontrada": True,
            "url_certificado_cierre": url_cert,
            "avisos_txt": avisos_txt[:350],
        }

    return {
        "mejor_postura_final": 0.0,
        "quedo_desierta": False,
        "puja_encontrada": False,
        "url_certificado_cierre": url_cert,
        "avisos_txt": avisos_txt[:350],
    }


def parsear_texto_certificado_cierre(pdf_text: str) -> Dict:
    """Extrae la mejor postura final o estado desierta desde el texto de `verCertificadoCierre.php`."""
    txt = (pdf_text or "").strip()
    low = txt.lower()
    if not txt:
        return {"mejor_postura_final": 0.0, "quedo_desierta": False, "puja_encontrada": False}

    if any(
        k in low
        for k in (
            "no ha recibido pujas",
            "no se han realizado pujas",
            "sin pujas",
            "ha quedado desierta",
            "sin postores",
        )
    ):
        return {"mejor_postura_final": 0.0, "quedo_desierta": True, "puja_encontrada": True}

    patrones = [
        r"(?:mejor\s+postura|puja\s+m[aá]s\s+alta|puja\s+m[aá]xima|importe\s+de\s+la\s+puja)\D{0,60}(\d[\d\.]*,\d{2})\s*€?",
        r"(\d[\d\.]*,\d{2})\s*(?:€|euros)\s*(?:correspondiente\s+a\s+la\s+puja|como\s+mejor\s+postura)",
    ]
    for pat in patrones:
        m = re.search(pat, txt, re.IGNORECASE)
        if m:
            val = limpiar_precio_eur(m.group(1))
            if val > 0:
                return {"mejor_postura_final": val, "quedo_desierta": False, "puja_encontrada": True}

    return {"mejor_postura_final": 0.0, "quedo_desierta": False, "puja_encontrada": False}


def extraer_postura_certificado_pdf(pdf_url: str, session: Optional[requests.Session] = None) -> Optional[Dict]:
    """Descarga y lee en memoria el PDF oficial `verCertificadoCierre.php` con pypdf."""
    if not pdf_url:
        return None
    cli = session or requests
    try:
        resp = cli.get(pdf_url, headers=HEADERS, timeout=(6, 10))
        if resp.status_code != 200 or not resp.content:
            return None
        content_type = (resp.headers.get("Content-Type") or "").lower()
        if "pdf" not in content_type and not resp.content[:5].startswith(b"%PDF"):
            # A veces el BOE devuelve una página HTML resumen en vez de PDF
            return parsear_texto_certificado_cierre(BeautifulSoup(resp.text, "html.parser").get_text(" ", strip=True))
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(resp.content))
        texto = "\n".join((p.extract_text() or "") for p in reader.pages[:4])
        return parsear_texto_certificado_cierre(texto)
    except Exception:
        return None


def _extraer_cp_y_ubicacion_ver3(id_subasta: str, session: Optional[requests.Session] = None) -> Dict:
    """Consulta opcionalmente `ver=3` si falta el código postal o la localidad de la subasta cerrada."""
    cli = session or requests
    try:
        r = cli.get(f"{BOE_BASE_URL}detalleSubasta.php?idSub={id_subasta}&ver=3", headers=HEADERS, timeout=(5, 7))
        if r.status_code != 200:
            return {}
        soup = BeautifulSoup(r.text, "html.parser")
        datos = {}
        for tr in soup.find_all("tr"):
            th, td = tr.find("th"), tr.find("td")
            if th and td:
                datos[th.get_text(" ", strip=True).lower()] = td.get_text(" ", strip=True)
        return {
            "codigo_postal": re.sub(r"\D", "", datos.get("código postal", ""))[:5],
            "localidad": datos.get("localidad", "").strip(),
            "situacion_posesoria": datos.get("situación posesoria", "").strip(),
            "descripcion": datos.get("descripción", "").strip(),
        }
    except Exception:
        return {}


def inspeccionar_cierre_subasta(meta: Dict, session: Optional[requests.Session] = None) -> Optional[Dict]:
    """
    Inspecciona en el BOE el resultado oficial de una subasta vencida (`ver=1` + `ver=5` + PDF opcional).
    Devuelve None si la subasta sigue en celebración (`EJ`) o si hay error temporal de red.
    """
    id_sub = str(meta.get("id_subasta") or meta.get("expedienteReal") or "").strip()
    if not id_sub:
        return None

    cli = session or requests.Session()
    try:
        r1 = cli.get(f"{BOE_BASE_URL}detalleSubasta.php?idSub={id_sub}&ver=1", headers=HEADERS, timeout=(6, 9))
        if r1.status_code != 200:
            return None
        info1 = parsear_estado_y_cierre_ver1(r1.text, id_subasta=id_sub)
    except Exception:
        return None

    estado = info1["estado_final"]
    if estado == "EJ":
        # Sigue abierta (posible prórroga 24h en régimen pre-2025): no marcar como cerrada todavía
        return None

    valor_sub = info1["valor_referencia"] or float(meta.get("valor_subasta") or 0)
    cant_rec = info1["cantidad_reclamada"] or float(meta.get("cantidad_reclamada") or 0)
    regimen = info1["regimen_legal"]
    if regimen == "DESCONOCIDO" and meta.get("regimen_legal") and meta.get("regimen_legal") != "DESCONOCIDO":
        regimen = str(meta["regimen_legal"])

    cp = str(meta.get("codigo_postal") or "").strip()
    if not cp:
        m_cp = re.search(r"\b(\d{5})\b", f"{meta.get('titulo', '')} {meta.get('localidad', '')}")
        cp = m_cp.group(1) if m_cp else ""

    localidad = str(meta.get("localidad") or meta.get("ubicacion") or "").strip()
    situacion_pos = str(meta.get("situacion_posesoria") or "").strip()
    subtipo = normalizar_subtipo(
        str(meta.get("subtipo") or ""),
        str(meta.get("subtipoLabel") or ""),
        str(meta.get("titulo") or ""),
    )
    url_cert = info1["url_certificado_cierre"]

    # Si es cancelada o suspendida, guardamos el estado sin consultar pujas
    if estado in ("CN", "SU"):
        return {
            "id_subasta": id_sub,
            "origen": str(meta.get("origen") or "BOE"),
            "tipo": str(meta.get("tipo") or ("vehiculo" if subtipo == "vehiculo" else "inmueble")),
            "subtipo": subtipo,
            "provincia": str(meta.get("provincia") or "espana").lower(),
            "codigo_postal": cp,
            "localidad": localidad[:120],
            "regimen_legal": regimen,
            "estado_final": estado,
            "valor_subasta": round(valor_sub, 2),
            "cantidad_reclamada": round(cant_rec, 2),
            "mejor_postura_final": 0.0,
            "pct_adjudicacion": None,
            "quedo_desierta": False,
            "situacion_posesoria": situacion_pos[:140],
            "url_certificado_cierre": url_cert,
            "fecha_conclusion": info1["fecha_conclusion"] or str(meta.get("cierre_iso") or meta.get("cierreIso") or ""),
        }

    # Estado CL (Concluida): leer pestaña de pujas ver=5
    mejor_postura = 0.0
    quedo_desierta = False
    puja_encontrada = False
    try:
        r5 = cli.get(f"{BOE_BASE_URL}detalleSubasta.php?idSub={id_sub}&ver=5", headers=HEADERS, timeout=(6, 9))
        if r5.status_code == 200:
            info5 = parsear_puja_ver5(r5.text)
            mejor_postura = info5["mejor_postura_final"]
            quedo_desierta = info5["quedo_desierta"]
            puja_encontrada = info5["puja_encontrada"]
            if not url_cert and info5["url_certificado_cierre"]:
                url_cert = info5["url_certificado_cierre"]
            if regimen == "DESCONOCIDO" and info5.get("avisos_txt"):
                regimen = detectar_regimen_desde_html(
                    texto_avisos=info5["avisos_txt"],
                    tipo_subasta=info1["tipo_subasta"],
                    valor_subasta=valor_sub,
                    deposito_num=info1["deposito_num"],
                )
    except Exception:
        pass

    # Fallback PDF Certificado de Cierre si ver=5 no expuso el importe final
    if not puja_encontrada and url_cert:
        pdf_res = extraer_postura_certificado_pdf(url_cert, session=cli)
        if pdf_res and pdf_res.get("puja_encontrada"):
            mejor_postura = pdf_res["mejor_postura_final"]
            quedo_desierta = pdf_res["quedo_desierta"]
            puja_encontrada = True

    # Enriquecer CP / situación posesoria solo si faltan
    if not cp or not situacion_pos:
        extra3 = _extraer_cp_y_ubicacion_ver3(id_sub, session=cli)
        if not cp and extra3.get("codigo_postal"):
            cp = extra3["codigo_postal"]
        if not localidad and extra3.get("localidad"):
            localidad = extra3["localidad"]
        if not situacion_pos and extra3.get("situacion_posesoria"):
            situacion_pos = extra3["situacion_posesoria"]

    # Calcular % de adjudicación sobre valor de subasta (usando valor_subasta preferente si > 0)
    base_pct = info1["valor_subasta"] if info1["valor_subasta"] > 0 else valor_sub
    pct_adj: Optional[float] = None
    if quedo_desierta:
        pct_adj = 0.0
    elif mejor_postura > 0 and base_pct > 0:
        pct_adj = round((mejor_postura / base_pct) * 100.0, 1)

    return {
        "id_subasta": id_sub,
        "origen": str(meta.get("origen") or "BOE"),
        "tipo": str(meta.get("tipo") or ("vehiculo" if subtipo == "vehiculo" else "inmueble")),
        "subtipo": subtipo,
        "provincia": str(meta.get("provincia") or "espana").lower(),
        "codigo_postal": cp,
        "localidad": localidad[:120],
        "regimen_legal": regimen,
        "estado_final": "CL",
        "valor_subasta": round(base_pct, 2),
        "cantidad_reclamada": round(cant_rec, 2),
        "mejor_postura_final": round(mejor_postura, 2),
        "pct_adjudicacion": pct_adj,
        "quedo_desierta": bool(quedo_desierta),
        "situacion_posesoria": situacion_pos[:140],
        "url_certificado_cierre": url_cert,
        "fecha_conclusion": info1["fecha_conclusion"] or str(meta.get("cierre_iso") or meta.get("cierreIso") or ""),
    }


def _cargar_candidatas_cerradas_json(ids_existentes: set) -> List[Dict]:
    """Lee `docs/data/cerradas_recientes.json` para sembrar cierres reales pendientes de capturar."""
    ruta = BASE_DIR / "docs" / "data" / "cerradas_recientes.json"
    if not ruta.exists():
        return []
    try:
        items = json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return []
    candidatas: List[Dict] = []
    for it in items:
        id_sub = str(it.get("expedienteReal") or it.get("id_subasta") or "").strip()
        if not id_sub or not id_sub.startswith("SUB-") or id_sub in ids_existentes:
            continue
        m_cp = re.search(r"\b(\d{5})\b", str(it.get("titulo") or ""))
        candidatas.append({
            "id_subasta": id_sub,
            "origen": "BOE",
            "tipo": "inmueble",
            "subtipo": normalizar_subtipo("", str(it.get("subtipoLabel") or ""), str(it.get("titulo") or "")),
            "subtipoLabel": str(it.get("subtipoLabel") or ""),
            "titulo": str(it.get("titulo") or ""),
            "provincia": str(it.get("provincia") or "espana").lower(),
            "codigo_postal": m_cp.group(1) if m_cp else "",
            "localidad": str(it.get("ubicacion") or ""),
            "valor_subasta": limpiar_precio_eur(str(it.get("precioMercado") or "")),
            "cierre_iso": str(it.get("cierreIso") or ""),
        })
    return candidatas


def exportar_benchmarks_json(benchmarks: Optional[Dict] = None) -> Path:
    """Exporta `benchmarks_cierre.json` en `docs/data/` y `data/` para consumo estático en Vercel CDN."""
    from src.telegram_bot.database import calcular_benchmarks_cierre

    datos = benchmarks if benchmarks is not None else calcular_benchmarks_cierre()
    ultimo_path = BASE_DIR / "docs" / "data" / "benchmarks_cierre.json"
    for out_dir in (BASE_DIR / "docs" / "data", BASE_DIR / "data"):
        out_dir.mkdir(parents=True, exist_ok=True)
        destino = out_dir / "benchmarks_cierre.json"
        destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        ultimo_path = destino
    return BASE_DIR / "docs" / "data" / "benchmarks_cierre.json"


def ejecutar_captura_cierres(
    oportunidades_activas: Optional[List[Dict]] = None,
    max_lote: int = 25,
    max_segundos: int = 45,
) -> Dict:
    """
    Flujo completo del Observatorio de Cierres (Sprint 1):
    1) Inicializa esquema (Neon PostgreSQL si hay DATABASE_URL, SQLite en fallback).
    2) Hace upsert del catálogo activo en `subastas_catalogo`.
    3) Detecta subastas vencidas (BD + `cerradas_recientes.json`) aún no registradas.
    4) Consulta `ver=1` + `ver=5` (y certificado PDF si aplica) con concurrencia respetuosa.
    5) Guarda resultados en `historico_cierres` y compila `docs/data/benchmarks_cierre.json`.
    """
    from src.telegram_bot.database import (
        calcular_benchmarks_cierre,
        guardar_cierre_historico,
        inicializar_bd,
        obtener_ids_cierres_existentes,
        obtener_subastas_pendientes_cierre,
        upsert_subastas_catalogo,
    )
    from src.telegram_bot.db_adapter import es_postgres

    t0 = time.monotonic()
    inicializar_bd()

    # 1. Upsert catálogo activo en subastas_catalogo
    activas = oportunidades_activas
    if activas is None:
        cat_path = BASE_DIR / "docs" / "data" / "oportunidades.json"
        if cat_path.exists():
            try:
                activas = json.loads(cat_path.read_text(encoding="utf-8"))
            except Exception:
                activas = []
        else:
            activas = []

    activas_upsertadas = upsert_subastas_catalogo(activas or [])

    # 2. Reunir candidatas vencidas no capturadas todavía
    ids_ya_capturados = obtener_ids_cierres_existentes()
    pendientes_bd = [
        p for p in obtener_subastas_pendientes_cierre(limite=max_lote, horas_margen=2)
        if p.get("id_subasta") not in ids_ya_capturados
    ]
    ids_en_cola = {p["id_subasta"] for p in pendientes_bd}
    semilla_json = [
        c for c in _cargar_candidatas_cerradas_json(ids_ya_capturados)
        if c["id_subasta"] not in ids_en_cola
    ]
    candidatas = (pendientes_bd + semilla_json)[:max_lote]

    motor = "Neon PostgreSQL" if es_postgres() else "SQLite local"
    print(
        f"📊 Observatorio Cierres ({motor}): {activas_upsertadas} activas en inventario | "
        f"{len(candidatas)} cerradas candidatas ({len(ids_ya_capturados)} ya en histórico)."
    )

    capturados = 0
    desiertas = 0
    canceladas = 0
    siguen_abiertas = 0

    if candidatas:
        def _worker(meta_item: Dict) -> Optional[Dict]:
            time.sleep(0.35)  # Respeto de cortesía a subastas.boe.es
            return inspeccionar_cierre_subasta(meta_item)

        ex = ThreadPoolExecutor(max_workers=2)
        futuros = {ex.submit(_worker, c): c for c in candidatas}
        try:
            for fut in as_completed(futuros, timeout=max(10, max_segundos)):
                if (time.monotonic() - t0) > max_segundos:
                    break
                try:
                    res = fut.result(timeout=2)
                except Exception:
                    continue
                if not res:
                    siguen_abiertas += 1
                    continue
                guardar_cierre_historico(res)
                capturados += 1
                if res["estado_final"] in ("CN", "SU"):
                    canceladas += 1
                elif res["quedo_desierta"]:
                    desiertas += 1
        except TimeoutError:
            print(f"⏱️ Límite de {max_segundos}s alcanzado capturando cierres BOE; guardando lote parcial.")
        finally:
            ex.shutdown(wait=False, cancel_futures=True)

    benchmarks = calcular_benchmarks_cierre()
    ruta_json = exportar_benchmarks_json(benchmarks)

    resumen = {
        "motor_bd": motor,
        "activas_upsertadas": activas_upsertadas,
        "candidatas_revisadas": len(candidatas),
        "cierres_capturados": capturados,
        "desiertas_capturadas": desiertas,
        "canceladas_capturadas": canceladas,
        "siguen_abiertas_o_skip": siguen_abiertas,
        "total_historico_cl": int(benchmarks.get("total_cierres_registrados") or 0),
        "ruta_benchmarks": str(ruta_json),
        "duracion_seg": round(time.monotonic() - t0, 1),
    }
    print(
        f"🏛️ Observatorio Cierres listo en {resumen['duracion_seg']}s: "
        f"+{capturados} cierres nuevos ({desiertas} desiertas, {canceladas} canc/susp) | "
        f"Total CL histórico: {resumen['total_historico_cl']} -> {ruta_json.name}"
    )
    return resumen


if __name__ == "__main__":
    ejecutar_captura_cierres()
