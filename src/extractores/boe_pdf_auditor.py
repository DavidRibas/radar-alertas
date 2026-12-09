"""
Auditor Jurídico-Documental del BOE (Edicto + Pestañas ver=1/2/3 + PDFs oficiales con pypdf).
Coste: 0,00 €/mes.
Extrae y audita:
- Tipo de derecho real (100% Pleno Dominio vs Cuota Indivisa / Nuda Propiedad / Usufructo)
- Subtipo exacto de inmueble (Vivienda, Garaje/Trastero, Local/Nave, Suelo/Finca)
- Vivienda habitual (regla Art. 671 LEC: 70% vs 50%)
- IDUFIR / CRU e Inscripción Registral (para pedir Nota Simple en 30s)
- Autoridad Gestora / Juzgado exacto (pestaña ver=2)
- Anuncio oficial BOE-B (XML + PDF oficial) y lectura con pypdf de PDFs adjuntos públicos
- Semáforo de riesgos reales (cargas preferentes, ocupación, indiviso, fianza atípica, superficie m2)
"""
import io
import re
import warnings
from typing import Dict, List, Tuple
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
}


def detectar_derecho_legal(texto: str) -> Tuple[str, str]:
    """Detecta con rigor jurídico si es 100% Pleno Dominio, Cuota Indivisa, Nuda Propiedad o Usufructo."""
    t = (texto or "").lower()
    if re.search(
        r"\b(mitad\s+indivisa|cuota\s+indivisa|parte\s+indivisa|proindiviso|participaci[oó]n\s+indivisa|"
        r"\d+\s*/\s*\d+\s*(?:ava|parte|participaci)|50\s*%\s*(?:indivis|de\s+pleno|del\s+pleno)|"
        r"25\s*%\s*(?:indivis|de\s+pleno)|33(?:,\d+)?\s*%\s*(?:indivis|de\s+pleno))\b",
        t,
    ):
        return ("indiviso", "⚠️ Cuota Indivisa (Revisar)")
    if re.search(r"\bnuda\s+propiedad\b", t):
        return ("nuda_propiedad", "⚠️ Nuda Propiedad")
    if re.search(r"\busufructo\b", t):
        return ("usufructo", "⚠️ Usufructo")
    if re.search(r"\b(100\s*%\s*(?:del\s+)?pleno\s+dominio|totalidad\s+del\s+pleno\s+dominio|pleno\s+dominio)\b", t):
        return ("pleno_dominio", "✓ 100% Pleno Dominio")
    return ("verificar_edicto", "📋 Verificar Derecho en Edicto")


def clasificar_subtipo_inmueble(titulo: str = "", descripcion: str = "") -> Tuple[str, str]:
    """Clasifica un inmueble en vivienda | garaje | local_nave | suelo."""
    t = f"{titulo} {descripcion}".lower()
    if re.search(r"\b(plaza\s+de\s+garaje|garaje|aparcamiento|estacionamiento|trastero)\b", t) and not re.search(
        r"\b(vivienda|piso|apartamento|chalet|casa|unifamiliar|atico|ático|duplex|dúplex)\b", t
    ):
        return ("garaje", "🅿️ Garaje / Trastero")
    if re.search(r"\b(nave\s+industrial|nave\b|local\s+comercial|oficina|almac[eé]n|taller|industrial|comercial)\b", t) and not re.search(
        r"\b(vivienda|piso|apartamento|chalet|casa\s+habitaci)\b", t
    ):
        return ("local_nave", "🏢 Local / Nave")
    if re.search(r"\b(solar|parcela|terreno|finca\s+r[uú]stica|r[uú]stica|suelo\s+urbano|tierra\s+de\s+labor|olivar|secano|regad[ií]o)\b", t) and not re.search(
        r"\b(vivienda|piso|apartamento|chalet|casa|edificio\s+de\s+viviendas)\b", t
    ):
        return ("suelo", "🌾 Suelo / Finca")
    if re.search(r"\b(vivienda|piso|apartamento|chalet|casa|unifamiliar|adosad|atico|ático|duplex|dúplex|estudio|planta\s+alta|planta\s+baja|puerta)\b", t):
        return ("vivienda", "🏠 Vivienda")
    return ("vivienda", "🏠 Inmueble Urbano")


def extraer_superficie_m2(texto: str) -> str:
    """Extrae superficie construida o útil en m² si aparece en la descripción o edicto."""
    m = re.search(r"(\d{2,4}(?:[.,]\d{1,2})?)\s*(?:m2|m²|metros?\s+cuadrados?)", texto or "", re.I)
    if m:
        return f"{m.group(1).replace('.', ',')} m²"
    return "No consta en resumen"


def _extraer_texto_pdf_url(pdf_url: str, max_pages: int = 8) -> str:
    """Descarga un PDF público oficial del BOE y extrae su texto con pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    try:
        r = requests.get(pdf_url, headers=HEADERS, timeout=(5, 10))
        if r.status_code != 200 or not r.content.startswith(b"%PDF"):
            return ""
        reader = PdfReader(io.BytesIO(r.content))
        parts = []
        for pg in reader.pages[:max_pages]:
            txt = pg.extract_text() or ""
            if txt.strip():
                parts.append(txt.strip())
        return "\n".join(parts)
    except Exception:
        return ""


def auditar_documentos_boe(id_subasta: str, datos_base: Dict = None) -> Dict:
    """
    Realiza una auditoría jurídica y documental completa leyendo:
    - Autoridad gestora (ver=2)
    - Enlaces a documentos PDF públicos en ver=1/ver=3
    - Anuncio oficial BOE-B (XML + PDF oficial)
    - Análisis de cargas, derecho real, vivienda habitual, IDUFIR, superficie y semáforo de riesgo.
    """
    datos_base = datos_base or {}
    juzgado_nombre = ""
    juzgado_dir = ""
    juzgado_tel = ""
    juzgado_email = ""
    anuncio_boe = str(datos_base.get("anuncio_boe") or "").strip()
    pdf_links: List[Dict] = []
    texto_acumulado = " ".join([
        str(datos_base.get("descripcion") or ""),
        str(datos_base.get("inscripcion_registral") or ""),
        str(datos_base.get("cargas") or ""),
        str(datos_base.get("situacion_posesoria_raw") or ""),
    ])

    # 1. Leer Pestaña 2 (Autoridad Gestora / Juzgado exacto)
    try:
        r2 = requests.get(
            f"https://subastas.boe.es/detalleSubasta.php?idSub={id_subasta}&ver=2",
            headers=HEADERS,
            timeout=(5, 7),
        )
        if r2.status_code == 200:
            s2 = BeautifulSoup(r2.text, "html.parser")
            d2 = {}
            for tr in s2.find_all("tr"):
                th, td = tr.find("th"), tr.find("td")
                if th and td:
                    d2[th.get_text(strip=True).lower()] = td.get_text(" ", strip=True)
            juzgado_nombre = d2.get("descripción") or d2.get("autoridad gestora") or ""
            juzgado_dir = d2.get("dirección") or ""
            juzgado_tel = d2.get("teléfono") or ""
            juzgado_email = d2.get("correo electrónico") or ""
    except Exception:
        pass

    # 2. Comprobar anuncio BOE-B oficial (XML + PDF oficial público)
    url_pdf_anuncio = ""
    texto_anuncio = ""
    if not anuncio_boe:
        try:
            r1 = requests.get(
                f"https://subastas.boe.es/detalleSubasta.php?idSub={id_subasta}&ver=1",
                headers=HEADERS,
                timeout=(5, 7),
            )
            if r1.status_code == 200:
                m_an = re.search(r"BOE-B-\d{4}-\d+", r1.text)
                if m_an:
                    anuncio_boe = m_an.group(0)
                s1 = BeautifulSoup(r1.text, "html.parser")
                for a in s1.find_all("a", href=True):
                    h = a["href"]
                    if ".pdf" in h.lower() or "descargadocumento" in h.lower():
                        full_u = h if h.startswith("http") else f"https://subastas.boe.es/{h.lstrip('./')}"
                        pdf_links.append({"titulo": a.get_text(" ", strip=True) or "Documento BOE PDF", "url": full_u})
        except Exception:
            pass

    if anuncio_boe and anuncio_boe.startswith("BOE-B-"):
        try:
            rx = requests.get(f"https://www.boe.es/diario_boe/xml.php?id={anuncio_boe}", headers=HEADERS, timeout=(5, 7))
            if rx.status_code == 200 and len(rx.text) > 150:
                sx = BeautifulSoup(rx.text, "html.parser")
                up = sx.find("url_pdf")
                if up and up.get_text(strip=True):
                    url_pdf_anuncio = up.get_text(strip=True)
                    if url_pdf_anuncio.startswith("/"):
                        url_pdf_anuncio = "https://www.boe.es" + url_pdf_anuncio
                    pdf_links.insert(0, {"titulo": f"Edicto Oficial BOE ({anuncio_boe})", "url": url_pdf_anuncio})
                tx = sx.find("texto")
                if tx:
                    texto_anuncio = tx.get_text(" ", strip=True)
                    texto_acumulado += " " + texto_anuncio
        except Exception:
            pass

    # 3. Extraer texto con pypdf de hasta 2 PDFs públicos encontrados (si hay anexos o edicto)
    pdfs_leidos = 0
    for pl in pdf_links[:2]:
        txt_pdf = _extraer_texto_pdf_url(pl["url"], max_pages=6)
        if txt_pdf:
            pdfs_leidos += 1
            texto_acumulado += " " + txt_pdf

    # 4. Motor de Auditoría Jurídica sobre todo el texto documental recopilado
    derecho_tipo, derecho_badge = detectar_derecho_legal(texto_acumulado)
    superficie = extraer_superficie_m2(texto_acumulado)
    tl = texto_acumulado.lower()

    alertas = []
    nivel_riesgo = "verde"

    # Riesgo 1: Tipo de derecho
    if derecho_tipo in ("indiviso", "nuda_propiedad", "usufructo"):
        nivel_riesgo = "rojo"
        alertas.append(f"🔴 {derecho_badge}: NO se subasta el 100% libre; revisa antes de depositar fianza.")
    elif derecho_tipo == "pleno_dominio":
        alertas.append("🟢 Derecho confirmado en texto oficial: 100% Pleno Dominio.")
    else:
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("🟡 Derecho exacto no explícito en resumen: confirma 100% Pleno Dominio en la Nota Simple.")

    # Riesgo 2: Vivienda habitual (Art. 671 LEC)
    viv_hab = str(datos_base.get("vivienda_habitual") or "").strip()
    if viv_hab.lower() in ("sí", "si"):
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("🟡 Vivienda habitual (Sí): aplica protección Art. 671 LEC (70% en adjudicación al acreedor) y mayor probabilidad de ocupante.")
    elif viv_hab.lower() == "no":
        alertas.append("🟢 No consta como vivienda habitual (trámite de adjudicación más ágil al 50% LEC).")

    # Riesgo 3: Cargas anteriores / preferentes
    if re.search(r"(carga\s+preferente|hipoteca\s+anterior|subsistente|anotaci[oó]n\s+preventiva\s+anterior|cargas\s+anteriores\s+que\s+subsist)", tl):
        nivel_riesgo = "rojo"
        alertas.append("🔴 Posibles cargas anteriores/subsistentes mencionadas en el documento: pide Nota Simple obligatoria antes de pujar.")
    elif re.search(r"(libre\s+de\s+cargas|sin\s+cargas\s+anteriores|no\s+constan\s+cargas\s+preferentes)", tl):
        alertas.append("🟢 El documento indica ausencia de cargas preferentes conocidas (las posteriores se cancelan Art. 674 LEC).")
    else:
        alertas.append("ℹ️ Recuerda pedir Nota Simple (~9 € en Registradores) para confirmar que no haya hipotecas anteriores a la ejecutada + IBI/Comunidad (últimos 4 años).")

    # Riesgo 4: Ocupación / Arrendamiento
    sit_raw = str(datos_base.get("situacion_posesoria_raw") or "").lower()
    if "arrend" in sit_raw or "inquilin" in sit_raw or re.search(r"\b(arrendatario|contrato\s+de\s+arrendamiento|inquilino)\b", tl):
        nivel_riesgo = "rojo"
        alertas.append("🔴 Indicio de arrendamiento/inquilino: revisa fecha de contrato y duración legal antes de pujar.")
    elif "ocupad" in sit_raw or "ejecutad" in sit_raw:
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("🟡 Ocupación indicada: requerirá solicitud de lanzamiento judicial (Art. 675 LEC).")
    elif any(k in sit_raw for k in ("libre", "desocupad", "vac")):
        alertas.append("🟢 Inmueble declarado desocupado / libre de ocupantes.")
    else:
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("🟡 Posesión no especificada en el edicto: comprueba el buzón/vecinos o consulta al juzgado.")

    # Riesgo 5: Depósito atípico (> 5%)
    tas_num = float(datos_base.get("valor_referencia") or datos_base.get("tasacionNum") or 0)
    dep_num = float(datos_base.get("deposito_num") or datos_base.get("depositoNum") or 0)
    if tas_num > 0 and dep_num > 0:
        dep_pct = round((dep_num / tas_num) * 100)
        if dep_pct > 7:
            if nivel_riesgo == "verde":
                nivel_riesgo = "ambar"
            alertas.append(f"🟡 Depósito elevado ({dep_pct}% en vez del 5% habitual): tendrás bloqueados {int(round(dep_num)):,} € durante la subasta.".replace(",", "."))

    semaforo_label = {
        "verde": "🟢 Riesgo Bajo — Expediente Limpio (Verificar Nota Simple)",
        "ambar": "🟡 Revisión Recomendada — Leer Puntos Clave Abajo",
        "rojo": "🔴 Alerta Crítica — Riesgo Jurídico Detectado",
    }[nivel_riesgo]

    return {
        "semaforo": nivel_riesgo,
        "semaforoLabel": semaforo_label,
        "derechoTipo": derecho_tipo,
        "derechoBadge": derecho_badge,
        "superficieM2": superficie,
        "viviendaHabitual": viv_hab or "No consta",
        "idufir": str(datos_base.get("idufir") or "No consta"),
        "inscripcionRegistral": str(datos_base.get("inscripcion_registral") or "")[:240],
        "anuncioBoe": anuncio_boe or "No consta",
        "urlPdfAnuncio": url_pdf_anuncio,
        "pdfsAnalizados": pdfs_leidos,
        "documentos": pdf_links[:4],
        "juzgado": {
            "nombre": juzgado_nombre or "Consultar en subastas.boe.es (Pestaña 2)",
            "direccion": juzgado_dir,
            "telefono": juzgado_tel,
            "email": juzgado_email,
        },
        "alertas": alertas,
        "resumenEdicto": texto_anuncio[:320] if texto_anuncio else "",
        "urlRegistradores": "https://sede.registradores.org/site/invitado/propiedad/busqueda",
    }
