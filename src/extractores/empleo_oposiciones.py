"""
Extractor Oficial Inteligente de Empleo Público y Oposiciones (BOE Sección 2B).
1. Filtra estrictamente convocatorias de ACCESO LIBRE abiertas a cualquier ciudadano
   (descarta traslados internos de libre designación, listas de ya aprobados y correcciones).
2. Descarga y analiza el XML oficial completo del BOE (0,00 €) para extraer:
   - Nº exacto de plazas y perfiles convocados
   - Grupo profesional, titulación requerida y franja salarial orientativa (14 pagas)
   - Sistema selectivo real (Oposición / Concurso-Oposición / Concurso de Méritos)
   - Tasa Modelo 790 exacta + cálculo de exención 0,00 € (paro > 1 mes / discapacidad / familia numerosa)
   - Fecha límite EXACTA calculada en días hábiles reales (saltando fines de semana y festivos nacionales)
"""
import datetime
import re
import urllib.parse
import warnings
from typing import Dict, List, Optional
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

URL_BOE_API = "https://www.boe.es/datosabiertos/api/boe/sumario/"
URL_BOE_XML = "https://www.boe.es/diario_boe/xml.php?id="

# Festivos nacionales de España (Art. 30 Ley 39/2015 para cómputo de días hábiles)
FESTIVOS_NACIONALES = {
    "2026-01-01", "2026-01-06", "2026-04-03", "2026-05-01",
    "2026-08-15", "2026-10-12", "2026-11-01", "2026-12-06",
    "2026-12-08", "2026-12-25",
    "2027-01-01", "2027-01-06", "2027-03-26", "2027-05-01",
    "2027-08-15", "2027-10-12", "2027-11-01", "2027-12-06",
    "2027-12-08", "2027-12-25",
}


def calcular_fecha_limite_habiles(fecha_pub_yyyymmdd: str, dias_habiles: int = 20) -> tuple:
    """Calcula la fecha límite exacta sumando días hábiles desde el día siguiente a la publicación BOE."""
    try:
        cur = datetime.datetime.strptime(str(fecha_pub_yyyymmdd), "%Y%m%d").date()
    except Exception:
        cur = datetime.date.today()

    contados = 0
    while contados < dias_habiles:
        cur += datetime.timedelta(days=1)
        if cur.weekday() < 5 and cur.strftime("%Y-%m-%d") not in FESTIVOS_NACIONALES:
            contados += 1
    return cur.strftime("%d/%m/%Y"), cur.strftime("%Y-%m-%d")


def generar_calendar_empleo(titulo: str, fecha_limite_iso: str, id_boe: str, organismo: str, url_html: str) -> str:
    """Genera alarma en Google Calendar 48 horas antes del cierre real del plazo de solicitud."""
    try:
        dt_lim = datetime.datetime.strptime(fecha_limite_iso, "%Y-%m-%d")
        alerta_dt = dt_lim - datetime.timedelta(days=2)
    except Exception:
        alerta_dt = datetime.datetime.now() + datetime.timedelta(days=14)
    start_dt = alerta_dt.replace(hour=9, minute=0, second=0)
    end_dt = alerta_dt.replace(hour=10, minute=0, second=0)
    fmt = "%Y%m%dT%H%M%SZ"
    dates_param = f"{start_dt.strftime(fmt)}/{end_dt.strftime(fmt)}"
    t_enc = urllib.parse.quote_plus(f"⏰ Últimos 2 días solicitud BOE: {titulo[:36]}")
    d_enc = urllib.parse.quote_plus(
        f"Convocatoria de Empleo Público ({organismo}).\n"
        f"Expediente: {id_boe}\n"
        f"Fecha límite estimada: {fecha_limite_iso}\n"
        f"Portal Inscripción IPS: https://ips.redsara.es/IPSC/secure/buscarConvocatorias\n"
        f"Texto oficial BOE: {url_html}"
    )
    return f"https://calendar.google.com/calendar/render?action=TEMPLATE&text={t_enc}&dates={dates_param}&details={d_enc}"


def _clasificar_grupo_y_salario(texto: str, tasa_num: float) -> tuple:
    """Devuelve (grupo_label, titulacion_label, salario_card, salario_rango_detalle).
    Prioriza la tasa oficial Modelo 790 (fijada por ley según subgrupo) y luego el texto del BOE."""
    if tasa_num >= 28.0:
        return ("Grupo A1", "Grado Universitario, Licenciatura o Máster", "+2.800 €/mes", "2.800 – 3.400 €/mes brutos orientativos (14 pagas)")
    if 20.0 <= tasa_num < 28.0:
        return ("Grupo A2", "Grado Universitario, Diplomatura o Ing. Técnica", "+2.200 €/mes", "2.200 – 2.650 €/mes brutos orientativos (14 pagas)")
    if 13.5 <= tasa_num < 20.0:
        return ("Grupo C1", "Bachiller o Técnico / Técnico Superior FP", "+1.850 €/mes", "1.850 – 2.150 €/mes brutos orientativos (14 pagas)")
    if 9.0 <= tasa_num < 13.5:
        return ("Grupo C2", "ESO, Graduado Escolar o FP Grado Medio", "+1.550 €/mes", "1.550 – 1.850 €/mes brutos orientativos (14 pagas)")
    if 4.0 <= tasa_num < 9.0:
        return ("Grupo E / Agrup. Prof.", "Certificado Escolaridad / ESO (sin carrera)", "+1.450 €/mes", "1.450 – 1.700 €/mes brutos orientativos (14 pagas)")

    tl = texto.lower()
    if re.search(r"\b(subgrupo\s+a1|grupo\s+a1|grupo\s+profesional\s+m3)\b", tl):
        return ("Grupo A1 / M3", "Grado Universitario, Licenciatura o Máster", "+2.800 €/mes", "2.800 – 3.400 €/mes brutos orientativos (14 pagas)")
    if re.search(r"\b(subgrupo\s+a2|grupo\s+a2|grupo\s+profesional\s+m2|titulado.{0,12}medio)\b", tl):
        return ("Grupo A2 / M2", "Grado Universitario, Diplomatura o Ing. Técnica", "+2.200 €/mes", "2.200 – 2.650 €/mes brutos orientativos (14 pagas)")
    if re.search(r"\b(subgrupo\s+c1|grupo\s+c1|grupo\s+profesional\s+m1|bachiller)\b", tl):
        return ("Grupo C1 / M1", "Bachiller o Técnico Superior de FP", "+1.850 €/mes", "1.850 – 2.150 €/mes brutos orientativos (14 pagas)")
    if re.search(r"\b(subgrupo\s+c2|grupo\s+c2|grupo\s+profesional\s+e2|educaci[oó]n secundaria|graduado en eso)\b", tl):
        return ("Grupo C2 / E2", "ESO, Graduado Escolar o FP Grado Medio", "+1.550 €/mes", "1.550 – 1.850 €/mes brutos orientativos (14 pagas)")
    return ("Personal Público (Estatal)", "Consultar titulación exacta en Base 2 del BOE", "+1.900 €/mes", "1.700 – 2.300 €/mes brutos orientativos (14 pagas)")


def enriquecer_detalle_empleo_boe(conv: Dict) -> Dict:
    """Descarga el XML oficial del BOE y extrae plazas, tasas, grupo, titulación, sistema y fecha límite exacta."""
    id_boe = conv.get("id_convocatoria", "")
    fecha_pub = conv.get("fecha_publicacion", "")
    org = conv.get("organismo", "Administración del Estado")
    url_html = conv.get("url_html", f"https://www.boe.es/diario_boe/txt.php?id={id_boe}")

    num_plazas = 0
    plazas_resumen = "Plazas de Acceso Libre (ver bases)"
    perfiles_resumen = ""
    sistema = "Oposición / Concurso-Oposición (ver bases)"
    tasa_num = 0.0
    tasa_general_fmt = "Según Modelo 790 (ver bases)"
    tasa_reducida_fmt = "50% Familia Numerosa General"
    plazo_dias = 20

    try:
        rx = requests.get(f"{URL_BOE_XML}{id_boe}", headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if rx.status_code == 200 and len(rx.text) > 500:
            txt = BeautifulSoup(rx.text, "html.parser").get_text(" ", strip=True)
            tl = txt.lower()

            # 1. Número de plazas de acceso libre
            m_pl = re.search(r"(\d{1,4})\s+plazas?\s+(?:de\s+)?(?:acceso\s+libre|por\s+el\s+sistema|para\s+ingreso|de\s+personal)", txt, re.I)
            if not m_pl:
                m_pl = re.search(r"convoca[^\.\n]{0,140}?(\d{1,4})\s+plazas?", txt, re.I)
            if not m_pl:
                m_pl = re.search(r"\b(\d{1,4})\s+plazas?\b", txt, re.I)
            if m_pl:
                num_plazas = int(m_pl.group(1))
                plazas_resumen = f"{num_plazas} plazas fijas de Acceso Libre" if num_plazas > 1 else "1 plaza de Acceso Libre"

            # Extracto breve de perfiles/categorías si aparecen justo tras "plazas de acceso libre"
            m_perf = re.search(r"plazas?\s+de\s+acceso\s+libre\s*[:,\-]\s*([^\.]{15,260})", txt, re.I)
            if m_perf:
                raw_perf = re.sub(r"\s+", " ", m_perf.group(1)).strip(" ,;:")
                if len(raw_perf) > 145:
                    cut = raw_perf[:145]
                    last_sep = max(cut.rfind(","), cut.rfind(";"))
                    raw_perf = (cut[:last_sep] if last_sep > 45 else cut.rsplit(" ", 1)[0]).strip(" ,;:") + " (+ otros perfiles en resolución)"
                perfiles_resumen = raw_perf

            # 2. Sistema selectivo real
            if "concurso-oposición" in tl or "concurso oposición" in tl:
                sistema = "Concurso-Oposición (Examen + Méritos)"
            elif "concurso de méritos" in tl or "mediante el sistema de concurso" in tl:
                sistema = "🟢 Concurso de Méritos (Sin examen)"
            elif "oposición" in tl:
                sistema = "Oposición (Acceso Libre)"

            # 3. Tasa Modelo 790 exacta
            tasas_raw = re.findall(r"(\d{1,2},\d{2})\s*euros", txt, re.I)
            tasas_vals = []
            for t_str in tasas_raw:
                try:
                    val = float(t_str.replace(",", "."))
                    if 4.0 <= val <= 45.0:
                        tasas_vals.append(val)
                except ValueError:
                    pass
            if tasas_vals:
                tasa_num = max(tasas_vals)
                tasa_general_fmt = f"{tasa_num:.2f} €".replace(".", ",")
                tasa_red = round(tasa_num / 2.0, 2)
                tasa_reducida_fmt = f"{tasa_red:.2f} €".replace(".", ",")

            # 4. Días hábiles de plazo de SOLICITUDES (evitar confundir con 10 días de subsanación)
            m_sol = re.search(r"plazo\s+de\s+(veinte|20|quince|15|diez|10)\s+d[ií]as\s+h[aá]biles\s+(?:contados|a\s+partir|siguientes|desde)", tl)
            if m_sol:
                val_p = m_sol.group(1)
                plazo_dias = 20 if val_p in ("veinte", "20") else (15 if val_p in ("quince", "15") else 10)
            elif re.search(r"\b(veinte|20)\s+d[ií]as\s+h[aá]biles\b", tl):
                plazo_dias = 20
            elif re.search(r"\b(quince|15)\s+d[ií]as\s+h[aá]biles\b", tl):
                plazo_dias = 15
            else:
                plazo_dias = 20

            grupo, titulacion, sal_card, sal_detalle = _clasificar_grupo_y_salario(txt, tasa_num)
        else:
            grupo, titulacion, sal_card, sal_detalle = _clasificar_grupo_y_salario(conv.get("titulo", ""), 0.0)
    except Exception as e:
        print(f"⚠️ No se pudo leer XML de {id_boe}: {e}")
        grupo, titulacion, sal_card, sal_detalle = _clasificar_grupo_y_salario(conv.get("titulo", ""), 0.0)

    fecha_lim_es, fecha_lim_iso = calcular_fecha_limite_habiles(fecha_pub, plazo_dias)
    url_cal = generar_calendar_empleo(
        titulo=f"{plazas_resumen} ({org[:25]})",
        fecha_limite_iso=fecha_lim_iso,
        id_boe=id_boe,
        organismo=org,
        url_html=url_html
    )

    conv.update({
        "num_plazas": num_plazas,
        "plazas_resumen": plazas_resumen,
        "perfiles_resumen": perfiles_resumen,
        "sistema_selectivo": sistema,
        "grupo_oficial": grupo,
        "titulacion_requerida": titulacion,
        "salario_card": sal_card,
        "salario_detalle": sal_detalle,
        "tasa_general_num": tasa_num,
        "tasa_general_fmt": tasa_general_fmt,
        "tasa_reducida_fmt": tasa_reducida_fmt,
        "plazo_dias_habiles": plazo_dias,
        "fecha_limite_exacta": fecha_lim_es,
        "fecha_limite_iso": fecha_lim_iso,
        "exencion_tasa": "0,00 € (EXENTO) para demandantes de empleo > 1 mes, discapacidad ≥ 33% o familia numerosa especial.",
        "url_calendar": url_cal,
    })
    return conv


def obtener_empleo_publico_reciente(fecha: str = None, max_enriquecer: int = 4) -> List[Dict]:
    """Extrae convocatorias ABIERTAS de ACCESO LIBRE del BOE y las enriquece leyendo el XML oficial."""
    if not fecha:
        fecha = datetime.date.today().strftime("%Y%m%d")

    abiertas_reales = []
    respaldo_otras = []
    dt = datetime.datetime.strptime(fecha, "%Y%m%d")
    fechas_a_probar = [(dt - datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range(0, 12)]

    bloqueadas = [
        "libre designación", "provisión de puesto", "personas aprobadas",
        "relación de aprobados", "corrección de errores", "nombramiento",
        "concurso específico", "concurso de traslados", "tribunal calificador",
        "lista de admitidos", "admitidos y excluidos", "relación definitiva",
        "relación provisional", "relación de aspirantes", "superado la fase",
        "superado el proceso", "aspirantes que han superado", "nombran funcionarios",
        "adjudicación de puesto", "formalización", "emplaza a los interesados",
        "convocado por resolución", "convocadas por resolución", "convocado por orden",
        "promoción interna", "promocion interna", "declara desiert", "se declara desiert"
    ]
    claves_libre = [
        "acceso libre", "convoca proceso selectivo", "convoca el proceso selectivo",
        "convocan pruebas selectivas", "convoca concurso-oposición",
        "bolsa de empleo", "bolsa de trabajo", "ingreso, por el sistema general"
    ]

    for f in fechas_a_probar:
        url = f"{URL_BOE_API}{f}"
        try:
            r = requests.get(url, headers={"Accept": "application/json"}, timeout=10)
            if r.status_code != 200:
                continue
            diarios = r.json().get("data", {}).get("sumario", {}).get("diario", [])
            if not diarios:
                continue
            secciones = diarios[0].get("seccion", [])
            s2b = next((s for s in secciones if s.get("codigo") == "2B"), None)
            if not s2b:
                continue

            depts = s2b.get("departamento", [])
            if isinstance(depts, dict):
                depts = [depts]

            for dep in depts:
                organismo = dep.get("nombre", "Administración Pública")
                items = dep.get("item", [])
                if isinstance(items, dict):
                    items = [items]

                if not items and "epigrafe" in dep:
                    epis = dep.get("epigrafe", [])
                    if isinstance(epis, dict):
                        epis = [epis]
                    for ep in epis:
                        ep_items = ep.get("item", [])
                        if isinstance(ep_items, dict):
                            ep_items = [ep_items]
                        items.extend(ep_items)

                for it in items:
                    titulo = it.get("titulo", "")
                    id_boe = it.get("identificador", "")
                    url_pdf = it.get("url_pdf", {}).get("texto", f"https://www.boe.es/diario_boe/txt.php?id={id_boe}")
                    url_html = f"https://www.boe.es/diario_boe/txt.php?id={id_boe}"
                    t_low = titulo.lower()

                    if any(b in t_low for b in bloqueadas):
                        continue
                    # Exigir que sea apertura real de convocatoria (evitar listas/actos de procesos antiguos)
                    es_apertura = any(a in t_low for a in [
                        "se convoca", "se convocan", "se abre plazo", "bolsa de empleo", "bolsa de trabajo"
                    ])
                    if not es_apertura:
                        continue

                    entry = {
                        "id_convocatoria": id_boe,
                        "organismo": organismo,
                        "titulo": titulo,
                        "fecha_publicacion": f,
                        "url_pdf": url_pdf,
                        "url_html": url_html,
                        "es_convocatoria_abierta": True
                    }
                    if any(k in t_low for k in claves_libre):
                        abiertas_reales.append(entry)
                    elif "convoca" in t_low and ("plaza" in t_low or "oposici" in t_low or "concurso" in t_low):
                        respaldo_otras.append(entry)

            if len(abiertas_reales) >= max(max_enriquecer * 4, 16):
                break
        except Exception as e:
            print(f"⚠️ Error al consultar empleo BOE para fecha {f}: {e}")

    pool = max(max_enriquecer * 3, 14)
    seleccion = (abiertas_reales + respaldo_otras)[:pool]
    print(f"📦 Analizando {len(seleccion)} convocatorias ABIERTAS de Acceso Libre ({len(abiertas_reales)} acceso libre directas) vía XML BOE...")

    enriquecidas = [enriquecer_detalle_empleo_boe(c) for c in seleccion]
    hoy_iso = datetime.date.today().strftime("%Y-%m-%d")
    enriquecidas = [x for x in enriquecidas if x.get("fecha_limite_iso", "9999-12-31") >= hoy_iso]
    # Ordenar priorizando las convocatorias abiertas con mayor número de plazas reales
    enriquecidas.sort(key=lambda x: x.get("num_plazas", 0), reverse=True)
    return enriquecidas[:max_enriquecer]


if __name__ == "__main__":
    print("🔍 Probando Extractor Inteligente de Empleo Público BOE (Acceso Libre + XML)...")
    empleos = obtener_empleo_publico_reciente(max_enriquecer=4)
    for em in empleos:
        print("\n" + "=" * 60)
        print(f"🏛️ {em['organismo']} | {em['id_convocatoria']}")
        print(f"👥 {em['plazas_resumen']} | {em['grupo_oficial']} | {em['salario_card']}")
        print(f"🎓 Titulación: {em['titulacion_requerida']}")
        print(f"📝 Sistema: {em['sistema_selectivo']}")
        print(f"💶 Tasa 790: {em['tasa_general_fmt']} (Fam. Num: {em['tasa_reducida_fmt']} | Paro: 0,00 €)")
        print(f"⏰ Fecha límite EXACTA ({em['plazo_dias_habiles']} días hábiles): {em['fecha_limite_exacta']}")
        if em["perfiles_resumen"]:
            print(f"🔧 Perfiles: {em['perfiles_resumen'][:120]}")
