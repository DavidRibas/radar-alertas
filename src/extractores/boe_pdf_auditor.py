"""
Auditor Jurídico-Documental del BOE (Edicto + Certificación de Dominio y Cargas + PDFs del Juzgado con pypdf).
Coste: 0,00 €/mes.
Extrae y audita en tiempo real:
- Todos los PDFs públicos adjuntos por el Juzgado en ver=1 / ver=3 (verDocumento.php) + Edicto oficial BOE-B
- Lectura real con pypdf de hasta 3 PDFs (priorizando Certificación de Dominio y Cargas y Edicto Judicial)
- Hallazgos literales extraídos de los PDFs (hipotecas, embargos, anotaciones, ocupación, arrendamientos, cuotas, CRU/IDUFIR, m²)
- Tipo de derecho real (100% Pleno Dominio vs Cuota Indivisa / Nuda Propiedad / Usufructo)
- Autoridad Gestora / Juzgado exacto (pestaña ver=2) y semáforo jurídico de riesgos.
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
        return ("indiviso", "Cuota Indivisa (Revisar)")
    if re.search(r"\bnuda\s+propiedad\b", t):
        return ("nuda_propiedad", "Nuda Propiedad")
    if re.search(r"\busufructo\b", t):
        return ("usufructo", "Usufructo")
    if re.search(r"\b(100\s*%\s*(?:del\s+)?pleno\s+dominio|totalidad\s+del\s+pleno\s+dominio|pleno\s+dominio)\b", t):
        return ("pleno_dominio", "100% Pleno Dominio")
    return ("verificar_edicto", "Verificar Derecho en Edicto")


def clasificar_subtipo_inmueble(titulo: str = "", descripcion: str = "") -> Tuple[str, str]:
    """Clasifica un inmueble en vivienda | garaje | local_nave | suelo."""
    t = f"{titulo} {descripcion}".lower()
    if re.search(r"\b(plaza\s+de\s+garaje|garaje|aparcamiento|estacionamiento|trastero)\b", t) and not re.search(
        r"\b(vivienda|piso|apartamento|chalet|casa|unifamiliar|atico|ático|duplex|dúplex)\b",
    ):
        return ("garaje", "Garaje / Trastero")
    if re.search(r"\b(nave\s+industrial|nave\b|local\s+comercial|oficina|almac[eé]n|taller|industrial|comercial)\b", t) and not re.search(
        r"\b(vivienda|piso|apartamento|chalet|casa\s+habitaci)\b",
    ):
        return ("local_nave", "Local / Nave")
    if re.search(r"\b(solar|parcela|terreno|finca\s+r[uú]stica|r[uú]stica|suelo\s+urbano|tierra\s+de\s+labor|olivar|secano|regad[ií]o)\b", t) and not re.search(
        r"\b(vivienda|piso|apartamento|chalet|casa|edificio\s+de\s+viviendas)\b",
    ):
        return ("suelo", "Suelo / Finca")
    if re.search(r"\b(vivienda|piso|apartamento|chalet|casa|unifamiliar|adosad|atico|ático|duplex|dúplex|estudio|planta\s+alta|planta\s+baja|puerta)\b", t):
        return ("vivienda", "Vivienda")
    return ("vivienda", "Inmueble Urbano")


def extraer_superficie_m2(texto: str) -> str:
    """Extrae superficie construida o útil en m² si aparece en la descripción o edicto."""
    m = re.search(r"(\d{2,4}(?:[.,]\d{1,2})?)\s*(?:m2|m²|metros?\s+cuadrados?)", texto or "", re.I)
    if m:
        return f"{m.group(1).replace('.', ',')} m²"
    return "No consta en resumen"


def _extraer_cru_idufir(texto: str) -> str:
    m = re.search(r"\b(?:CRU|IDUFIR|C[ÓO]DIGO\s+REGISTRAL\s+[ÚU]NICO)\s*[:º°n.\-\s]*(\d{14})\b", texto or "", re.I)
    if m:
        return m.group(1)
    return ""


def _clasificar_doc(titulo: str, url: str) -> Tuple[int, str, str]:
    """Devuelve (prioridad, tipo, etiqueta_limpia) para ordenar qué PDFs leer primero."""
    tl = f"{titulo} {url}".lower()
    if "vercertificadocierre" in tl or "certificado de cierre" in tl:
        return (99, "cierre", "Certificado de Cierre BOE")
    if "contiene las condiciones" in tl or "condiciones que rigen la subasta" in tl or "condiciones generales" in tl:
        return (6, "condiciones", "Condiciones Generales de la Subasta (BOE)")
    if any(k in tl for k in ("carga", "dominio", "certificaci", "nota simple", "registral")):
        clean = titulo if len(titulo) > 4 else "Certificación de Dominio y Cargas"
        return (1, "cargas", clean[:90])
    if any(k in tl for k in ("edicto", "decreto", "auto ", "anuncio")):
        clean = titulo if len(titulo) > 4 else "Edicto del Juzgado"
        return (2, "edicto", clean[:90])
    if any(k in tl for k in ("pericial", "tasaci", "valoraci", "catastr", "plano", "foto")):
        clean = titulo if len(titulo) > 4 else "Informe Pericial / Valoración"
        return (3, "pericial", clean[:90])
    if "boe.es/boe/" in tl or "boe-b-" in tl:
        return (4, "boe_b", titulo[:90] or "Edicto Oficial BOE-B")
    return (5, "anexo", titulo[:90] or "Documento Adjunto del Juzgado")


def _extraer_links_pdf_html(html_text: str) -> List[Dict]:
    """Extrae todos los enlaces a documentos PDF públicos adjuntos en ver=1 o ver=3 de subastas.boe.es."""
    soup = BeautifulSoup(html_text, "html.parser")
    encontrados = []
    vistos = set()

    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        hl = href.lower()
        if not any(k in hl for k in ("verdocumento.php", "descargadocumento", ".pdf")):
            continue
        if "vercertificadocierre" in hl:
            continue

        full_u = href if href.startswith("http") else f"https://subastas.boe.es/{href.lstrip('./')}"
        if full_u in vistos:
            continue
        vistos.add(full_u)

        titulo = a.get_text(" ", strip=True)
        if not titulo or titulo.lower() in ("pdf", "ver", "descargar", "documento", "ver documento"):
            titulo = (a.get("title") or a.get("aria-label") or "").strip()
        if not titulo or titulo.lower() in ("pdf", "ver", "descargar", "documento", "ver documento"):
            tr = a.find_parent("tr")
            if tr:
                th = tr.find("th")
                if th:
                    titulo = th.get_text(" ", strip=True)
            if not titulo:
                li = a.find_parent("li")
                if li:
                    titulo = li.get_text(" ", strip=True)

        titulo = re.sub(r"\s+", " ", (titulo or "Documento Oficial del Juzgado")).strip()
        prio, tipo, clean = _clasificar_doc(titulo, full_u)
        encontrados.append({
            "titulo": clean,
            "url": full_u,
            "tipo": tipo,
            "prioridad": prio,
            "leido": False,
        })
    return encontrados


def _extraer_texto_pdf_url(pdf_url: str, max_pages: int = 8, max_bytes: int = 3_500_000) -> Tuple[str, int]:
    """Descarga un PDF público oficial del BOE/Juzgado y extrae su texto con pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return ("", 0)
    try:
        r = requests.get(pdf_url, headers=HEADERS, timeout=(5, 10), stream=True)
        if r.status_code != 200:
            return ("", 0)
        chunks = []
        total = 0
        for chunk in r.iter_content(chunk_size=65536):
            if not chunk:
                continue
            chunks.append(chunk)
            total += len(chunk)
            if total > max_bytes:
                break
        data = b"".join(chunks)
        if not data.startswith(b"%PDF"):
            return ("", 0)
        reader = PdfReader(io.BytesIO(data))
        total_pages = len(reader.pages)
        parts = []
        for pg in reader.pages[:max_pages]:
            try:
                txt = pg.extract_text() or ""
            except Exception:
                txt = ""
            if txt.strip():
                parts.append(txt.strip())
        return ("\n".join(parts), total_pages)
    except Exception:
        return ("", 0)


def _limpiar_fragmento(texto: str, start: int, end: int, radio: int = 95) -> str:
    """Recorta un fragmento limpio alrededor de una coincidencia en texto PDF."""
    ini = max(0, start - radio)
    fin = min(len(texto), end + radio + 35)
    frag = re.sub(r"\s+", " ", texto[ini:fin]).strip()
    if ini > 0:
        frag = "…" + frag
    if fin < len(texto):
        frag = frag + "…"
    return frag[:230]


def _extraer_hallazgos_pdf(docs_leidos: List[Tuple[str, str, str]]) -> Tuple[List[Dict], Dict]:
    """
    Analiza el texto real de los PDFs leídos (Certificación de Cargas, Edicto Judicial, BOE-B)
    y extrae hallazgos literales verificables para el inversor.
    """
    hallazgos: List[Dict] = []
    claves_vistas = set()
    flags = {
        "tiene_cargas_pdf": False,
        "libre_cargas_pdf": False,
        "tiene_arrendamiento_pdf": False,
        "libre_ocupantes_pdf": False,
        "ocupado_pdf": False,
        "menciones_cargas": 0,
        "cru_detectado": "",
    }

    def add_hallazgo(clave: str, fuente: str, nivel: str, titulo: str, extracto: str):
        if clave in claves_vistas or len(hallazgos) >= 6:
            return
        claves_vistas.add(clave)
        hallazgos.append({
            "fuente": fuente,
            "nivel": nivel,
            "titulo": titulo,
            "extracto": extracto,
        })

    for fuente, tipo_doc, texto in docs_leidos:
        if not texto or len(texto) < 40:
            continue
        clean_txt = re.sub(r"[ \t]+", " ", texto)

        if not flags["cru_detectado"]:
            cru = _extraer_cru_idufir(clean_txt)
            if cru:
                flags["cru_detectado"] = cru

        # 1. Libre de cargas explícito
        m_libre = re.search(
            r"(libre\s+de\s+cargas|sin\s+cargas\s+(?:ni\s+grav[aá]menes|anteriores)|no\s+constan\s+cargas\s+(?:anteriores|preferentes|vigentes))",
            clean_txt,
            re.I,
        )
        if m_libre:
            flags["libre_cargas_pdf"] = True
            add_hallazgo(
                "libre_cargas",
                fuente,
                "ok",
                "Mención de ausencia de cargas",
                _limpiar_fragmento(clean_txt, m_libre.start(), m_libre.end()),
            )

        # 2. Hipotecas / Cargas / Embargos / Anotaciones en Certificación o Edicto
        patrones_carga = [
            (
                "hipoteca",
                "Hipoteca citada en documento",
                r"(hipoteca\s+(?:a\s+favor|constituida|anterior|preferente|subsistente|inscripci[oó]n|por\s+importe|en\s+garant[ií]a)[^\n]{0,90})",
            ),
            (
                "embargo",
                "Anotación de embargo / carga",
                r"(anotaci[oó]n\s+preventiva\s+de\s+embargo[^\n]{0,90}|embargo\s+a\s+favor\s+de[^\n]{0,80})",
            ),
            (
                "cargas_sub",
                "Cargas anteriores o subsistentes",
                r"(cargas\s+(?:anteriores|preferentes)\s+(?:que\s+)?subsist[^\n]{0,90}|subsistir[aá]n\s+las\s+cargas[^\n]{0,80})",
            ),
            (
                "servidumbre",
                "Servidumbre / Afección registral",
                r"(servidumbre\s+(?:de\s+paso|permanente|de\s+luces)|condici[oó]n\s+resolutoria|afecci[oó]n\s+fiscal[^\n]{0,70})",
            ),
        ]
        for clave, tit, pat in patrones_carga:
            m = re.search(pat, clean_txt, re.I)
            if m:
                flags["menciones_cargas"] += 1
                if clave in ("hipoteca", "cargas_sub"):
                    flags["tiene_cargas_pdf"] = True
                nivel = "danger" if clave == "cargas_sub" else "warn"
                add_hallazgo(
                    f"carga_{clave}",
                    fuente,
                    nivel,
                    tit,
                    _limpiar_fragmento(clean_txt, m.start(), m.end()),
                )

        # 3. Situación posesoria / ocupación / arrendamiento en Edicto o Certificación
        m_libre_arr = re.search(
            r"(libre\s+de\s+(?:arrendatarios?|inquilinos?|ocupantes?)|sin\s+(?:arrendatarios?|inquilinos?|ocupantes?)|no\s+arrendad[oa]|desocupad[oa]|no\s+consta\s+ocupaci[oó]n)",
            clean_txt,
            re.I,
        )
        m_arr = re.search(r"(?<!libre de )(?<!sin )(\barrendatario\b|contrato\s+de\s+arrendamiento|arrendad[oa]\s+a|\binquilin[oa]\b)", clean_txt, re.I)
        if m_libre_arr:
            flags["libre_ocupantes_pdf"] = True
            add_hallazgo(
                "desocupado",
                fuente,
                "ok",
                "Declaración de finca libre de ocupantes/arrendatarios",
                _limpiar_fragmento(clean_txt, m_libre_arr.start(), m_libre_arr.end()),
            )
        elif m_arr:
            # Verificar que en los 28 caracteres previos no haya negación ("libre de", "sin", "no existe")
            ctx_prev = clean_txt[max(0, m_arr.start() - 32):m_arr.start()].lower()
            if not re.search(r"(libre\s+de|sin\s+|no\s+(?:existe|consta|hay|tiene|estar))", ctx_prev):
                flags["tiene_arrendamiento_pdf"] = True
                add_hallazgo(
                    "arrendamiento",
                    fuente,
                    "danger",
                    "Referencia a arrendamiento / inquilino",
                    _limpiar_fragmento(clean_txt, m_arr.start(), m_arr.end()),
                )
        else:
            m_ocup = re.search(r"(ocupad[oa]\s+por|vivienda\s+habitual\s+del\s+ejecutado|terceros?\s+ocupantes?)", clean_txt, re.I)
            if m_ocup:
                flags["ocupado_pdf"] = True
                add_hallazgo(
                    "ocupado",
                    fuente,
                    "warn",
                    "Indicio de ocupación en expediente",
                    _limpiar_fragmento(clean_txt, m_ocup.start(), m_ocup.end()),
                )

        # 4. Derecho real / Titularidad literal en Certificación (ignorando citas genéricas de la LEC)
        m_der = re.search(
            r"(mitad\s+indivisa|cuota\s+indivisa|nuda\s+propiedad|usufructo|100\s*%\s+del\s+pleno\s+dominio|totalidad\s+del\s+pleno\s+dominio)",
            clean_txt,
            re.I,
        )
        if m_der:
            frag_der = _limpiar_fragmento(clean_txt, m_der.start(), m_der.end())
            if not re.search(r"hubiere\s+adquirido\s+solamente|apartado\s+anterior|art[ií]culo\s+\d+", frag_der, re.I):
                txt_m = m_der.group(0).lower()
                es_alerta = any(k in txt_m for k in ("indivis", "nuda", "usufructo"))
                add_hallazgo(
                    "derecho_real",
                    fuente,
                    "danger" if es_alerta else "ok",
                    "Derecho real / titularidad literal",
                    frag_der,
                )

        # 5. Superficie / Finca registral
        m_sup = re.search(
            r"(superficie\s+(?:construida|útil|total|solar)[^\n]{0,70}\d+(?:[.,]\d+)?\s*(?:m2|m²|metros?\s+cuadrados?))",
            clean_txt,
            re.I,
        )
        if m_sup:
            add_hallazgo(
                "superficie",
                fuente,
                "info",
                "Superficie registral / catastral",
                _limpiar_fragmento(clean_txt, m_sup.start(), m_sup.end(), radio=45),
            )

    return hallazgos, flags


def auditar_documentos_boe(id_subasta: str, datos_base: Dict = None) -> Dict:
    """
    Realiza una auditoría jurídica y documental completa leyendo en vivo:
    - Autoridad gestora / Juzgado exacto (ver=2)
    - Todos los PDFs adjuntos por el Juzgado en ver=1 y ver=3 (Certificación de Cargas, Edicto, Valoración)
    - Anuncio oficial BOE-B (XML + PDF oficial)
    - Lectura real con pypdf de hasta 3 PDFs + extracción de hallazgos literales + semáforo de riesgo.
    """
    datos_base = datos_base or {}
    juzgado_nombre = ""
    juzgado_dir = ""
    juzgado_tel = ""
    juzgado_email = ""
    anuncio_boe = str(datos_base.get("anuncio_boe") or datos_base.get("anuncioBoe") or "").strip()
    pdf_links: List[Dict] = []
    vistos_urls = set()

    texto_acumulado = " ".join([
        str(datos_base.get("descripcion") or ""),
        str(datos_base.get("inscripcion_registral") or datos_base.get("inscripcionRegistral") or ""),
        str(datos_base.get("cargas") or ""),
        str(datos_base.get("situacion_posesoria_raw") or datos_base.get("situacionPosesoria") or ""),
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

    # 2. SIEMPRE leer Pestaña 1 (ver=1) para capturar PDFs adjuntos del Juzgado (verDocumento.php) y anuncio BOE-B
    try:
        r1 = requests.get(
            f"https://subastas.boe.es/detalleSubasta.php?idSub={id_subasta}&ver=1",
            headers=HEADERS,
            timeout=(5, 8),
        )
        if r1.status_code == 200:
            if not anuncio_boe:
                m_an = re.search(r"BOE-B-\d{4}-\d+", r1.text)
                if m_an:
                    anuncio_boe = m_an.group(0)
            for item_doc in _extraer_links_pdf_html(r1.text):
                if item_doc["url"] not in vistos_urls:
                    vistos_urls.add(item_doc["url"])
                    pdf_links.append(item_doc)
    except Exception:
        pass

    # 2b. Si no había PDFs adjuntos en ver=1, revisar ver=3 (Bienes / Lotes a veces llevan anexos propios)
    if not pdf_links:
        try:
            r3 = requests.get(
                f"https://subastas.boe.es/detalleSubasta.php?idSub={id_subasta}&ver=3",
                headers=HEADERS,
                timeout=(5, 7),
            )
            if r3.status_code == 200:
                for item_doc in _extraer_links_pdf_html(r3.text):
                    if item_doc["url"] not in vistos_urls:
                        vistos_urls.add(item_doc["url"])
                        pdf_links.append(item_doc)
        except Exception:
            pass

    # 3. Comprobar anuncio BOE-B oficial (XML + PDF oficial público)
    url_pdf_anuncio = ""
    texto_anuncio = ""
    if anuncio_boe and anuncio_boe.startswith("BOE-B-"):
        try:
            rx = requests.get(
                f"https://www.boe.es/diario_boe/xml.php?id={anuncio_boe}",
                headers=HEADERS,
                timeout=(5, 7),
            )
            if rx.status_code == 200 and len(rx.text) > 150:
                sx = BeautifulSoup(rx.text, "html.parser")
                up = sx.find("url_pdf")
                if up and up.get_text(strip=True):
                    url_pdf_anuncio = up.get_text(strip=True)
                    if url_pdf_anuncio.startswith("/"):
                        url_pdf_anuncio = "https://www.boe.es" + url_pdf_anuncio
                    if url_pdf_anuncio not in vistos_urls:
                        vistos_urls.add(url_pdf_anuncio)
                        pdf_links.append({
                            "titulo": f"Edicto Oficial BOE ({anuncio_boe})",
                            "url": url_pdf_anuncio,
                            "tipo": "boe_b",
                            "prioridad": 4,
                            "leido": False,
                        })
                tx = sx.find("texto")
                if tx:
                    texto_anuncio = tx.get_text(" ", strip=True)
                    texto_acumulado += " " + texto_anuncio
        except Exception:
            pass

    # Ordenar por prioridad jurídica: Certificación de Cargas (1) -> Edicto Juzgado (2) -> Pericial (3) -> BOE-B (4)
    pdf_links.sort(key=lambda x: x.get("prioridad", 9))

    # 4. Extraer texto con pypdf de hasta 3 PDFs oficiales sustantivos (omitiendo condiciones genéricas BOE)
    pdfs_leidos = 0
    paginas_leidas = 0
    docs_leidos: List[Tuple[str, str, str]] = []
    if texto_anuncio:
        docs_leidos.append((f"Anuncio {anuncio_boe}", "boe_b", texto_anuncio))

    pdfs_objetivo = [pl for pl in pdf_links if pl.get("tipo") != "condiciones"][:3]
    for pl in pdfs_objetivo:
        txt_pdf, n_pages = _extraer_texto_pdf_url(pl["url"], max_pages=8)
        if txt_pdf:
            pdfs_leidos += 1
            paginas_leidas += min(n_pages, 8)
            pl["leido"] = True
            pl["paginas"] = n_pages
            texto_acumulado += "\n" + txt_pdf
            docs_leidos.append((pl["titulo"], pl["tipo"], txt_pdf))

    # 5. Extraer hallazgos literales verificables de los PDFs
    hallazgos_pdf, pdf_flags = _extraer_hallazgos_pdf(docs_leidos)

    # 6. Motor de Auditoría Jurídica sobre todo el expediente + PDFs leídos
    derecho_tipo, derecho_badge = detectar_derecho_legal(texto_acumulado)
    superficie = extraer_superficie_m2(texto_acumulado)
    idufir_final = str(datos_base.get("idufir") or "").strip()
    if (not idufir_final or idufir_final.lower().startswith("no consta")) and pdf_flags.get("cru_detectado"):
        idufir_final = pdf_flags["cru_detectado"]
    if not idufir_final:
        idufir_final = "No consta"

    tl = texto_acumulado.lower()
    alertas = []
    nivel_riesgo = "verde"

    # Riesgo 1: Tipo de derecho
    if derecho_tipo in ("indiviso", "nuda_propiedad", "usufructo"):
        nivel_riesgo = "rojo"
        alertas.append(f"ALERTA DERECHO ({derecho_badge}): NO se subasta el 100% libre; revisa antes de depositar fianza.")
    elif derecho_tipo == "pleno_dominio":
        alertas.append("Derecho confirmado en documentación oficial: 100% Pleno Dominio.")
    else:
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("Derecho exacto no explícito en resumen: confirma 100% Pleno Dominio en la Certificación o Nota Simple.")

    # Riesgo 2: Vivienda habitual (Art. 671 LEC)
    viv_hab = str(datos_base.get("vivienda_habitual") or datos_base.get("viviendaHabitual") or "").strip()
    if viv_hab.lower() in ("sí", "si"):
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("Vivienda habitual (Sí): aplica protección Art. 671 LEC (70% en adjudicación al acreedor) y mayor probabilidad de ocupante.")
    elif viv_hab.lower() == "no":
        alertas.append("No consta como vivienda habitual (trámite de adjudicación más ágil al 50% LEC).")

    # Riesgo 3: Cargas anteriores / preferentes (cruce de HTML + Certificación de Cargas PDF)
    tiene_cargas_sub = bool(
        re.search(r"(carga\s+preferente|hipoteca\s+anterior|subsistente|anotaci[oó]n\s+preventiva\s+anterior|cargas\s+anteriores\s+que\s+subsist)", tl)
    )
    if tiene_cargas_sub:
        nivel_riesgo = "rojo"
        alertas.append("Posibles cargas anteriores/subsistentes detectadas en los documentos: revisa los extractos y confirma importe vigente con Nota Simple.")
    elif pdf_flags["menciones_cargas"] > 0:
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append(
            f"La Certificación/Edicto menciona {pdf_flags['menciones_cargas']} carga(s) o gravamen(es) registrales: comprueba abajo cuál es la ejecutada (las posteriores se cancelan Art. 674 LEC)."
        )
    elif pdf_flags["libre_cargas_pdf"] or re.search(r"(libre\s+de\s+cargas|sin\s+cargas\s+anteriores|no\s+constan\s+cargas\s+preferentes)", tl):
        alertas.append("El documento indica ausencia de cargas preferentes conocidas (las posteriores se cancelan por Art. 674 LEC).")
    else:
        alertas.append("Solicita Nota Simple (~9 € en Registradores) para confirmar ausencia de hipotecas anteriores + recibos de IBI y Comunidad (últimos 4 años).")

    # Riesgo 4: Ocupación / Arrendamiento
    sit_raw = str(datos_base.get("situacion_posesoria_raw") or datos_base.get("situacionPosesoria") or "").lower()
    if (
        "arrend" in sit_raw
        or "inquilin" in sit_raw
        or pdf_flags["tiene_arrendamiento_pdf"]
    ):
        nivel_riesgo = "rojo"
        alertas.append("Indicio de arrendamiento/inquilino en el expediente: revisa fecha de contrato y vigencia legal antes de pujar.")
    elif "ocupad" in sit_raw or "ejecutad" in sit_raw or pdf_flags["ocupado_pdf"]:
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("Posible ocupación indicada: requerirá solicitud de lanzamiento judicial (Art. 675 LEC).")
    elif pdf_flags["libre_ocupantes_pdf"] or any(k in sit_raw for k in ("libre", "desocupad", "vac")):
        alertas.append("Inmueble declarado desocupado / libre de ocupantes o arrendatarios en el expediente.")
    else:
        if nivel_riesgo == "verde":
            nivel_riesgo = "ambar"
        alertas.append("Posesión no especificada en el edicto: conviene verificar físicamente en la finca o consultar al juzgado.")

    # Riesgo 5: Depósito atípico (> 7%)
    tas_num = float(datos_base.get("valor_referencia") or datos_base.get("tasacionNum") or 0)
    dep_num = float(datos_base.get("deposito_num") or datos_base.get("depositoNum") or 0)
    if tas_num > 0 and dep_num > 0:
        dep_pct = round((dep_num / tas_num) * 100)
        if dep_pct > 7:
            if nivel_riesgo == "verde":
                nivel_riesgo = "ambar"
            alertas.append(f"Depósito elevado ({dep_pct}% en vez del 5% habitual): tendrás bloqueados {int(round(dep_num)):,} € durante la subasta.".replace(",", "."))

    semaforo_label = {
        "verde": "Riesgo Bajo — Expediente Limpio (Verificar Nota Simple)",
        "ambar": "Revisión Recomendada — Leer Puntos Clave y Extractos PDF",
        "rojo": "Alerta Crítica — Riesgo Jurídico Detectado en Documentos",
    }[nivel_riesgo]

    docs_limpios = [
        {
            "titulo": d["titulo"],
            "url": d["url"],
            "tipo": d["tipo"],
            "leido": bool(d.get("leido")),
            "paginas": d.get("paginas", 0),
        }
        for d in pdf_links[:6]
    ]

    if pdf_flags["menciones_cargas"] > 0:
        cargas_resumen = f"{pdf_flags['menciones_cargas']} mención(es) de cargas/gravámenes extraídas de los PDFs oficiales"
    elif pdf_flags["libre_cargas_pdf"]:
        cargas_resumen = "El documento oficial menciona ausencia de cargas anteriores"
    elif pdfs_leidos > 0:
        cargas_resumen = f"{pdfs_leidos} PDF(s) oficial(es) auditados sin mención literal de cargas subsistentes"
    else:
        cargas_resumen = "Sin PDF adjunto descargable; verificar Nota Simple registral"

    return {
        "semaforo": nivel_riesgo,
        "semaforoLabel": semaforo_label,
        "derechoTipo": derecho_tipo,
        "derechoBadge": derecho_badge,
        "superficieM2": superficie,
        "viviendaHabitual": viv_hab or "No consta",
        "idufir": idufir_final,
        "inscripcionRegistral": str(datos_base.get("inscripcion_registral") or datos_base.get("inscripcionRegistral") or "")[:240],
        "anuncioBoe": anuncio_boe or "No consta",
        "urlPdfAnuncio": url_pdf_anuncio,
        "pdfsAnalizados": pdfs_leidos,
        "paginasAnalizadas": paginas_leidas,
        "documentos": docs_limpios,
        "hallazgosPdf": hallazgos_pdf,
        "cargasResumen": cargas_resumen,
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
