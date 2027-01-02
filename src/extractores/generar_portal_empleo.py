# -*- coding: utf-8 -*-
"""
Generador Completo del Portal de Empleo Público (radaralertas.com/empleo).
- Extrae convocatorias ABIERTAS de Acceso Libre del BOE (Sección 2B, últimos 22 días)
  incluyendo Estado, Comunidades, Universidades, Ayuntamientos y Diputaciones.
- Enriquecimiento concurrente vía XML oficial del BOE (plazas, grupo, titulación traducida,
  sueldo orientativo, tasa Modelo 790 + exención paro 0 €, plazo exacto en días hábiles).
- Detecta la provincia española (52 provincias o Estatal) y marca plazas "Sin carrera" y "Bolsas".
- Genera:
    1) docs/data/empleo.json y data/empleo.json
    2) docs/empleo/index.html (/empleo — buscador interactivo completo)
    3) docs/empleo/sin-carrera.html (/empleo/sin-carrera — landing SEO)
    4) docs/empleo/<provincia>.html (páginas SEO para provincias con plazas + top 12 de España)
"""
import concurrent.futures
import datetime
import html
import json
import re
import unicodedata
from pathlib import Path
from typing import Dict, List, Tuple
import requests

from src.extractores.empleo_oposiciones import (
    URL_BOE_API,
    enriquecer_detalle_empleo_boe,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"
EMPLEO_DIR = DOCS_DIR / "empleo"
SITE_URL = "https://radaralertas.com"

# 52 provincias de España (slug, nombre, patrones clave)
PROVINCIAS_EMPLEO: List[Tuple[str, str, List[str]]] = [
    ("madrid", "Madrid", ["madrid", "móstoles", "mostoles", "alcalá de henares", "fuenlabrada", "leganés", "getafe", "alcorcón", "torrejón", "parla", "alcobendas", "las rozas", "pozuelo", "san sebastián de los reyes"]),
    ("barcelona", "Barcelona", ["barcelona", "hospitalet", "badalona", "terrassa", "sabadell", "mataró", "santa coloma", "cornellà", "sant cugat", "manresa", "granollers", "vic", "castelldefels"]),
    ("valencia", "Valencia", ["valencia", "valència", "torrent", "gandía", "gandia", "paterna", "sagunto", "sagunt", "alzira", "mislata", "burjassot", "ontinyent", "xàtiva"]),
    ("sevilla", "Sevilla", ["sevilla", "dos hermanas", "alcalá de guadaíra", "utrera", "mairena", "écija", "los palacios", "la rinconada", "camas", "coria del río"]),
    ("malaga", "Málaga", ["málaga", "malaga", "marbella", "mijas", "vélez-málaga", "fuengirola", "torremolinos", "estepona", "benalmádena", "antequera", "ronda"]),
    ("alicante", "Alicante", ["alicante", "alacant", "elche", "elx", "torrevieja", "orihuela", "benidorm", "alcoy", "alcoi", "eld", "san vicente del raspeig", "denia", "dénia"]),
    ("zaragoza", "Zaragoza", ["zaragoza", "calatayud", "utebo", "ejea de los caballeros", "tarazona"]),
    ("murcia", "Murcia", ["murcia", "cartagena", "lorca", "molina de segura", "alcantarilla", "yecla", "cieza", "águilas", "totana"]),
    ("cadiz", "Cádiz", ["cádiz", "cadiz", "jerez de la frontera", "algeciras", "san fernando", "el puerto de santa maría", "chiclana", "sanlúcar", "la línea", "puerto real"]),
    ("vizcaya", "Vizcaya", ["vizcaya", "bizkaia", "bilbao", "barakaldo", "getxo", "portugalete", "santurtzi", "basauri", "leioa", "durango"]),
    ("a-coruna", "A Coruña", ["a coruña", "la coruña", "santiago de compostela", "ferrol", "narón", "oleiros", "arteixo", "carballo"]),
    ("granada", "Granada", ["granada", "motril", "almuñécar", "armilla", "maracena", "baza", "loja", "guadix"]),
    ("las-palmas", "Las Palmas", ["las palmas", "gran canaria", "telde", "arrecife", "lanzarote", "fuerteventura", "puerto del rosario", "san bartolomé de tirajana"]),
    ("santa-cruz-de-tenerife", "Santa Cruz de Tenerife", ["tenerife", "san cristóbal de la laguna", "arona", "adeje", "la orotava", "puerto de la cruz", "la palma"]),
    ("asturias", "Asturias", ["asturias", "oviedo", "gijón", "gijon", "avilés", "aviles", "siero", "langreo", "mieres"]),
    ("baleares", "Illes Balears", ["baleares", "balears", "palma de mallorca", "mallorca", "ibiza", "eivissa", "menorca", "mahón", "maó", "calvià", "manacor", "inca"]),
    ("pontevedra", "Pontevedra", ["pontevedra", "vigo", "vilagarcía", "redondela", "cangas", "marín", "o porriño"]),
    ("cordoba", "Córdoba", ["córdoba", "cordoba", "lucena", "puente genil", "montilla", "priego de córdoba", "palma del río", "cabra"]),
    ("girona", "Girona", ["girona", "gerona", "figueres", "blanes", "lloret de mar", "olot", "salt", "palafrugell"]),
    ("tarragona", "Tarragona", ["tarragona", "reus", "el vendrell", "cambrils", "tortosa", "salou", "calafell", "valls"]),
    ("toledo", "Toledo", ["toledo", "talavera de la reina", "illescas", "seseña", "torrijos"]),
    ("almeria", "Almería", ["almería", "almeria", "roquetas de mar", "el ejido", "níjar", "vícar", "adra"]),
    ("badajoz", "Badajoz", ["badajoz", "mérida", "merida", "don benito", "almendralejo", "villanueva de la serena", "zafra"]),
    ("navarra", "Navarra", ["navarra", "pamplona", "iruña", "tudela", "barañáin", "estella"]),
    ("guipuzcoa", "Guipúzcoa", ["guipúzcoa", "gipuzkoa", "san sebastián", "donostia", "irún", "errenteria", "eibar", "zarautz"]),
    ("jaen", "Jaén", ["jaén", "jaen", "linares", "andújar", "úbeda", "martos", "alcalá la real", "baeza"]),
    ("castellon", "Castellón", ["castellón", "castelló", "vila-real", "villarreal", "burriana", "la vall d'uixó", "vinaròs", "benicarló", "onda"]),
    ("cantabria", "Cantabria", ["cantabria", "santander", "torrelavega", "castro-urdiales", "camargo", "piélagos"]),
    ("huelva", "Huelva", ["huelva", "lepe", "almonte", "moguer", "isla cristina", "ayamonte"]),
    ("valladolid", "Valladolid", ["valladolid", "laguna de duero", "medina del campo", "arroyo de la encomienda"]),
    ("ciudad-real", "Ciudad Real", ["ciudad real", "puertollano", "tomelloso", "alcázar de san juan", "valdepeñas"]),
    ("leon", "León", ["león", "leon", "ponferrada", "san andrés del rabanedo", "astorga"]),
    ("lleida", "Lleida", ["lleida", "lérida", "tàrrega", "balaguer", "mollerussa"]),
    ("caceres", "Cáceres", ["cáceres", "caceres", "plasencia", "navalmoral de la mata", "coria"]),
    ("albacete", "Albacete", ["albacete", "hellín", "villarrobledo", "almansa"]),
    ("burgos", "Burgos", ["burgos", "miranda de ebro", "aranda de duero"]),
    ("salamanca", "Salamanca", ["salamanca", "béjar", "ciudad rodrigo", "santa marta de tormes"]),
    ("lugo", "Lugo", ["lugo", "monforte de lemos", "viveiro", "vilalba"]),
    ("alava", "Álava", ["álava", "araba", "vitoria", "gasteiz", "llodio"]),
    ("la-rioja", "La Rioja", ["la rioja", "logroño", "calahorra", "arnedo", "haro"]),
    ("ourense", "Ourense", ["ourense", "orense", "o barco", "verín", "carballiño"]),
    ("guadalajara", "Guadalajara", ["guadalajara", "azuqueca de henares", "alovera"]),
    ("huesca", "Huesca", ["huesca", "monzón", "barbastro", "fraga", "jaca"]),
    ("cuenca", "Cuenca", ["cuenca", "tarancón"]),
    ("zamora", "Zamora", ["zamora", "benavente", "toro"]),
    ("palencia", "Palencia", ["palencia", "aguilar de campoo"]),
    ("avila", "Ávila", ["ávila", "avila", "arévalo"]),
    ("segovia", "Segovia", ["segovia", "el espinar", "cuéllar"]),
    ("teruel", "Teruel", ["teruel", "alcañiz"]),
    ("soria", "Soria", ["soria", "almazán"]),
    ("ceuta", "Ceuta", ["ceuta"]),
    ("melilla", "Melilla", ["melilla"]),
]

TOP_SEO_PROVINCIAS = {
    "madrid", "barcelona", "valencia", "sevilla", "malaga", "alicante",
    "zaragoza", "murcia", "cadiz", "vizcaya", "a-coruna", "granada",
}


def _norm(txt: str) -> str:
    s = unicodedata.normalize("NFKD", str(txt or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def detectar_provincia_empleo(titulo: str, organismo: str) -> Tuple[str, str]:
    """Detecta provincia española exacta (o Estatal) a partir del organismo y título del BOE."""
    # Si es un Ministerio / Agencia Estatal sin mención local, es Estatal
    org_n = _norm(organismo)
    tit_n = _norm(titulo)
    full = f"{tit_n} {org_n}"

    # Priorizar menciones explícitas de Ayuntamiento / Diputación / Cabildo / Consell / Universidad
    m_ayto = re.search(r"(?:ayuntamiento|diputacion|cabildo|universidad|concello|ajuntament)\s+de\s+([a-z0-9\-\s]{3,45})", full)
    scope = (m_ayto.group(1) if m_ayto else "") + " " + full

    for slug, nombre, kws in PROVINCIAS_EMPLEO:
        for kw in kws:
            kw_n = _norm(kw)
            if re.search(rf"\b{re.escape(kw_n)}\b", scope):
                # Evitar falso positivo "Ministerio ... Madrid" salvo que sea local/autonómico
                if slug == "madrid" and ("ministerio" in org_n or "administracion general del estado" in org_n) and "ayuntamiento" not in tit_n and "comunidad de madrid" not in tit_n:
                    continue
                return slug, nombre
    return "nacional", "Estatal (toda España)"


def enriquecer_y_clasificar_empleo(conv: Dict) -> Dict:
    """Enriquece con 1 sola petición XML oficial del BOE extrayendo plazas, puesto real, grupo, tasa, plazo y Sin Carrera."""
    from bs4 import BeautifulSoup
    from src.extractores.empleo_oposiciones import (
        URL_BOE_XML,
        _clasificar_grupo_y_salario,
        calcular_fecha_limite_habiles,
        generar_calendar_empleo,
    )

    id_boe = conv.get("id_convocatoria", "")
    fecha_pub = conv.get("fecha_publicacion", "")
    org = conv.get("organismo", "Administración Pública")
    url_html = conv.get("url_html", f"https://www.boe.es/diario_boe/txt.php?id={id_boe}")

    num_plazas = 0
    plazas_resumen = "Plazas de Acceso Libre (ver bases)"
    perfiles_resumen = ""
    puesto_xml = ""
    sistema = "Oposición / Concurso-Oposición"
    tasa_num = 0.0
    tasa_general_fmt = "Según bases"
    tasa_reducida_fmt = "50% Fam. Numerosa"
    plazo_dias = 20
    xml_low = ""

    try:
        rx = requests.get(f"{URL_BOE_XML}{id_boe}", headers={"User-Agent": "Mozilla/5.0"}, timeout=7)
        if rx.status_code == 200 and len(rx.text) > 300:
            txt = BeautifulSoup(rx.text, "html.parser").get_text(" ", strip=True)
            xml_low = txt.lower()

            m_pl = re.search(r"(\d{1,4})\s+plazas?\s+(?:de\s+)?(?:acceso\s+libre|por\s+el\s+sistema|para\s+ingreso|de\s+personal)", txt, re.I)
            if not m_pl:
                m_pl = re.search(r"convoca[^\.\n]{0,140}?(\d{1,4})\s+plazas?", txt, re.I)
            if not m_pl:
                m_pl = re.search(r"\b(\d{1,4})\s+plazas?\b", txt, re.I)
            if m_pl:
                num_plazas = int(m_pl.group(1))
                plazas_resumen = f"{num_plazas} plazas fijas de Acceso Libre" if num_plazas > 1 else "1 plaza de Acceso Libre"

            m_p = re.search(r"(?:una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|\d{1,4})\s+plazas?\s+de\s+([^\.\n;]{4,105})", txt, re.I)
            if m_p:
                puesto_xml = re.sub(r"\s+", " ", m_p.group(1)).strip(" ,;:")
                perfiles_resumen = puesto_xml

            if "concurso-oposición" in xml_low or "concurso oposición" in xml_low:
                sistema = "Concurso-Oposición (Examen + Méritos)"
            elif "concurso de méritos" in xml_low or "mediante el sistema de concurso" in xml_low:
                sistema = "Concurso de Méritos (Sin examen)"
            elif "oposición" in xml_low:
                sistema = "Oposición (Acceso Libre)"

            tasas_vals = []
            for t_str in re.findall(r"(\d{1,2},\d{2})\s*euros", txt, re.I):
                try:
                    val = float(t_str.replace(",", "."))
                    if 4.0 <= val <= 45.0:
                        tasas_vals.append(val)
                except ValueError:
                    pass
            if tasas_vals:
                tasa_num = max(tasas_vals)
                tasa_general_fmt = f"{tasa_num:.2f} €".replace(".", ",")
                tasa_reducida_fmt = f"{round(tasa_num / 2.0, 2):.2f} €".replace(".", ",")

            m_sol = re.search(r"plazo\s+de\s+(veinte|20|quince|15|diez|10)\s+d[ií]as\s+h[aá]biles", xml_low)
            if m_sol:
                vp = m_sol.group(1)
                plazo_dias = 20 if vp in ("veinte", "20") else (15 if vp in ("quince", "15") else 10)

            grupo_of, titulacion, sal_card, sal_detalle = _clasificar_grupo_y_salario(txt, tasa_num)
        else:
            grupo_of, titulacion, sal_card, sal_detalle = _clasificar_grupo_y_salario(conv.get("titulo", ""), 0.0)
    except Exception:
        grupo_of, titulacion, sal_card, sal_detalle = _clasificar_grupo_y_salario(conv.get("titulo", ""), 0.0)

    fecha_lim_es, fecha_lim_iso = calcular_fecha_limite_habiles(fecha_pub, plazo_dias)
    url_cal = generar_calendar_empleo(f"{plazas_resumen} ({org[:25]})", fecha_lim_iso, id_boe, org, url_html)
    conv.update({
        "num_plazas": num_plazas, "plazas_resumen": plazas_resumen, "perfiles_resumen": perfiles_resumen,
        "sistema_selectivo": sistema, "grupo_oficial": grupo_of, "titulacion_requerida": titulacion,
        "salario_card": sal_card, "salario_detalle": sal_detalle, "tasa_general_num": tasa_num,
        "tasa_general_fmt": tasa_general_fmt, "tasa_reducida_fmt": tasa_reducida_fmt,
        "plazo_dias_habiles": plazo_dias, "fecha_limite_exacta": fecha_lim_es,
        "fecha_limite_iso": fecha_lim_iso, "url_calendar": url_cal,
    })

    # Refinar grupo/titulación/sin_carrera sin falsos positivos del texto legal (ej. "procedimiento administrativo")
    rol_blob = f"{conv.get('titulo','')} {conv.get('perfiles_resumen','')}".lower()
    grupo = str(conv.get("grupo_oficial", "")).lower()
    sistema_l = str(conv.get("sistema_selectivo", "")).lower()
    org_l = str(conv.get("organismo", "")).lower()

    es_a1_a2 = (
        any(k in grupo for k in ["a1", "a2", "m3", "m2"])
        or bool(re.search(r"\b(cuerpos\s+docentes\s+universitarios|profesor|catedr[aá]tic|titular\s+de\s+universidad|arquitecto|ingeniero|m[eé]dico|letrado|t[eé]cnico\s+de\s+administraci[oó]n\s+general|psic[oó]logo|trabajador\s+social|enfermer|farmac[eé]utic)\b", rol_blob))
    )
    es_c1 = (not es_a1_a2) and (
        any(k in grupo for k in ["c1", "m1"])
        or bool(re.search(r"\b(subgrupo\s+c1|grupo\s+c1|polic[ií]a\s+local|bombero|agente\s+de\s+polic[ií]a|bachiller|t[eé]cnico\s+auxiliar|escala\s+administrativa|plazas?\s+de\s+administrativ)\b", rol_blob))
    )
    es_c2_ap = (not es_a1_a2) and (
        any(k in grupo for k in ["c2", "e2", "grupo e", "agrup"])
        or bool(re.search(r"\b(subgrupo\s+c2|grupo\s+c2|auxiliar\s+administrativ|auxiliar\s+de\s+|subescala\s+auxiliar|operario|pe[oó]n|conserje|ordenanza|subalterno|celador|conductor|oficial\s+de\s+(?:obras|mantenimiento|servicios|oficios|alba|electri|jardin)|limpiador|limpieza|jardinero|alba[ñn]il|electricista|mec[aá]nico|socorrista|vigilante)\b", rol_blob))
    )

    sin_carrera = bool(es_c2_ap or es_c1)
    if es_a1_a2:
        nivel_slug, nivel_corto = "universitario", "Grado Universitario"
        if "personal público" in grupo:
            conv["grupo_oficial"] = "Grupo A1 / A2"
            conv["titulacion_requerida"] = "Grado Universitario / Doctorado"
            conv["salario_card"] = "+2.400 €/mes"
    elif es_c2_ap:
        nivel_slug, nivel_corto = "eso-fp", "Solo ESO / FP Medio"
        if "personal público" in grupo:
            conv["grupo_oficial"] = "Grupo C2 / AP"
            conv["titulacion_requerida"] = "ESO, Graduado Escolar o FP Grado Medio"
            conv["salario_card"] = "+1.500 €/mes"
    elif es_c1:
        nivel_slug, nivel_corto = "bachiller", "Bachiller / FP Superior"
        if "personal público" in grupo:
            conv["grupo_oficial"] = "Grupo C1"
            conv["titulacion_requerida"] = "Bachiller o Técnico / FP Superior"
            conv["salario_card"] = "+1.850 €/mes"
    else:
        nivel_slug, nivel_corto = "otros", "Ver titulación en BOE"

    es_bolsa = any(k in rol_blob for k in ["bolsa de empleo", "bolsa de trabajo", "interin", "temporal"]) or "sin examen" in sistema_l
    es_local = any(k in org_l for k in ["administración local", "ayuntamiento", "diputación", "cabildo"]) or "ayuntamiento" in rol_blob or "diputación" in rol_blob

    dias_rest = 15
    try:
        dt_lim = datetime.datetime.strptime(conv.get("fecha_limite_iso", ""), "%Y-%m-%d").date()
        dias_rest = (dt_lim - datetime.date.today()).days
    except Exception:
        pass

    prov_slug, prov_nombre = detectar_provincia_empleo(conv.get("titulo", ""), conv.get("organismo", ""))

    raw_tit = re.sub(r"^Resolución de \d{1,2} de [a-z]+ de \d{4},?\s*(de la |del |de )?", "", conv.get("titulo", ""), flags=re.I).strip()
    raw_tit = re.sub(r"\s+", " ", raw_tit)
    if es_local and puesto_xml:
        entidad = raw_tit.split(",")[0].strip()
        puesto_cap = puesto_xml[0].upper() + puesto_xml[1:]
        raw_tit = f"{entidad}: {puesto_cap}"
    if len(raw_tit) > 135:
        raw_tit = raw_tit[:132].rsplit(" ", 1)[0] + "…"
    if raw_tit:
        raw_tit = raw_tit[0].upper() + raw_tit[1:]

    conv.update({
        "titulo_limpio": raw_tit or conv.get("titulo", "Convocatoria Pública BOE"),
        "provincia_slug": prov_slug,
        "provincia_nombre": prov_nombre,
        "sin_carrera": bool(sin_carrera),
        "nivel_slug": nivel_slug,
        "nivel_corto": nivel_corto,
        "es_bolsa": bool(es_bolsa),
        "es_local": bool(es_local),
        "dias_restantes": dias_rest,
    })
    return conv


def extraer_catalogo_empleo_ampliado(dias_atras: int = 20, max_items: int = 90) -> List[Dict]:
    """Escanea los últimos días del BOE (Sección 2B) equilibrando Estado/Universidades + Ayuntamientos y enriquece en paralelo."""
    hoy = datetime.date.today()
    fechas = [(hoy - datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range(0, dias_atras)]

    bloqueadas = [
        "libre designación", "provisión de puesto", "personas aprobadas",
        "relación de aprobados", "corrección de errores", "nombramiento",
        "concurso específico", "concurso de traslados", "tribunal calificador",
        "lista de admitidos", "admitidos y excluidos", "relación definitiva",
        "relación provisional", "relación de aspirantes", "superado la fase",
        "superado el proceso", "aspirantes que han superado", "nombran funcionarios",
        "adjudicación de puesto", "formalización", "emplaza a los interesados",
        "promoción interna", "promocion interna", "declara desiert", "se declara desiert",
        "fecha del primer ejercicio", "fecha de celebración"
    ]

    estatales = []
    locales = []
    vistos = set()

    for f in fechas:
        try:
            r = requests.get(f"{URL_BOE_API}{f}", headers={"Accept": "application/json"}, timeout=10)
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
                    id_boe = it.get("identificador", "")
                    if not id_boe or id_boe in vistos:
                        continue
                    titulo = it.get("titulo", "")
                    tl = titulo.lower()
                    if any(b in tl for b in bloqueadas):
                        continue
                    es_apertura = any(a in tl for a in [
                        "se convoca", "se convocan", "se abre plazo", "bolsa de empleo",
                        "bolsa de trabajo", "convocatoria para proveer", "bases y la convocatoria",
                        "referente a la convocatoria para proveer"
                    ])
                    if not es_apertura:
                        continue
                    vistos.add(id_boe)
                    url_pdf = it.get("url_pdf", {}).get("texto", f"https://www.boe.es/diario_boe/txt.php?id={id_boe}")
                    entry = {
                        "id_convocatoria": id_boe,
                        "organismo": organismo,
                        "titulo": titulo,
                        "fecha_publicacion": f,
                        "url_pdf": url_pdf,
                        "url_html": f"https://www.boe.es/diario_boe/txt.php?id={id_boe}",
                        "es_convocatoria_abierta": True,
                    }
                    if "administración local" in organismo.lower() or "ayuntamiento" in tl or "diputación" in tl:
                        locales.append(entry)
                    else:
                        estatales.append(entry)
        except Exception as e:
            print(f"⚠️ Error sumario BOE empleo {f}: {e}")

        if len(estatales) >= 35 and len(locales) >= 65:
            break

    seleccion = estatales[:35] + locales[: max(0, max_items - min(35, len(estatales)))]
    print(f"📦 Enriqueciendo {len(seleccion)} convocatorias ({min(35,len(estatales))} estatales/univ + {len(seleccion)-min(35,len(estatales))} locales) vía XML BOE...")

    enriquecidas = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(enriquecer_y_clasificar_empleo, seleccion):
            enriquecidas.append(res)

    hoy_iso = hoy.strftime("%Y-%m-%d")
    activas = [x for x in enriquecidas if x.get("fecha_limite_iso", "9999-12-31") >= hoy_iso]
    activas.sort(key=lambda x: (x.get("dias_restantes", 99) > 30, -int(x.get("num_plazas", 0)), x.get("dias_restantes", 99)))
    print(f"✅ Convocatorias de empleo ACTIVAS listas: {len(activas)} (sin carrera: {sum(1 for x in activas if x['sin_carrera'])})")
    return activas


def _shared_css() -> str:
    return """
        :root {
            --bg: #F8FAFC; --surface: #FFFFFF; --surface-subtle: #F1F5F9;
            --border: #E2E8F0; --border-strong: #CBD5E1;
            --ink: #0F172A; --text-secondary: #475569; --text-muted: #64748B;
            --primary: #1D4ED8; --emerald: #059669;
            --success-bg: #ECFDF5; --success-ink: #047857;
            --warning-bg: #FFFBEB; --warning-ink: #92400E;
            --danger-bg: #FEF2F2; --danger-ink: #B91C1C;
            --info-bg: #EFF6FF; --info-ink: #1D4ED8;
        }
        body.theme-dark {
            --bg: #0B1120; --surface: #111827; --surface-subtle: #1E293B;
            --border: #1F2937; --border-strong: #334155;
            --ink: #F8FAFC; --text-secondary: #CBD5E1; --text-muted: #94A3B8;
            --primary: #3B82F6; --emerald: #10B981;
            --success-bg: rgba(16,185,129,0.14); --success-ink: #34D399;
            --warning-bg: rgba(245,158,11,0.14); --warning-ink: #FBBF24;
            --danger-bg: rgba(239,68,68,0.14); --danger-ink: #F87171;
            --info-bg: rgba(59,130,246,0.14); --info-ink: #60A5FA;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        html, body { max-width: 100%; overflow-x: clip; scroll-behavior: smooth; }
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg); color: var(--ink); min-height: 100vh; line-height: 1.55;
            -webkit-font-smoothing: antialiased;
        }
        header {
            position: sticky; top: 0; z-index: 60; height: 64px;
            background: var(--surface); border-bottom: 1px solid var(--border);
            display: flex; align-items: center;
        }
        .nav-wrap {
            width: 100%; max-width: 1200px; margin: 0 auto; padding: 0 20px;
            display: flex; align-items: center; justify-content: space-between; gap: 14px;
        }
        .brand {
            display: inline-flex; align-items: center; gap: 9px; text-decoration: none;
            color: var(--ink); font-weight: 800; font-size: 16px; letter-spacing: -0.02em;
        }
        .brand-mark {
            width: 30px; height: 30px; border-radius: 8px; background: #059669; color: #fff;
            display: inline-flex; align-items: center; justify-content: center;
        }
        .portal-switch {
            display: inline-flex; background: var(--surface-subtle); border: 1px solid var(--border);
            border-radius: 10px; padding: 3px; gap: 3px;
        }
        .portal-tab {
            padding: 6px 12px; border-radius: 7px; font-size: 13px; font-weight: 600;
            text-decoration: none; color: var(--text-secondary); white-space: nowrap;
        }
        .portal-tab.active { background: var(--surface); color: var(--ink); box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
        .nav-links { display: flex; align-items: center; gap: 18px; }
        .nav-link { text-decoration: none; font-size: 13.5px; font-weight: 500; color: var(--text-secondary); white-space: nowrap; }
        .nav-link:hover, .nav-link.active { color: var(--emerald); font-weight: 600; }
        .nav-actions { display: flex; align-items: center; gap: 8px; }
        .icon-btn {
            width: 34px; height: 34px; border-radius: 8px; border: 1px solid var(--border);
            background: var(--surface); color: var(--text-secondary); cursor: pointer;
            display: inline-flex; align-items: center; justify-content: center;
        }
        .btn-alert-nav {
            padding: 8px 13px; border-radius: 8px; background: var(--emerald); color: #fff;
            text-decoration: none; font-size: 13px; font-weight: 700; white-space: nowrap;
        }

        .wrap { max-width: 1180px; margin: 0 auto; padding: 32px 20px 72px; }
        .hero {
            background: var(--surface); border: 1px solid var(--border); border-radius: 20px;
            padding: 30px; margin-bottom: 24px;
        }
        .pill-top {
            display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 999px;
            background: var(--success-bg); color: var(--success-ink); font-size: 12px; font-weight: 700; margin-bottom: 12px;
        }
        h1 { font-size: clamp(26px, 4vw, 38px); font-weight: 800; line-height: 1.15; letter-spacing: -0.025em; margin-bottom: 10px; }
        .hero-sub { color: var(--text-secondary); font-size: 15.5px; max-width: 780px; margin-bottom: 20px; }
        .kpi-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
        .kpi-card {
            background: var(--surface-subtle); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px;
        }
        .kpi-val { font-size: 24px; font-weight: 800; color: var(--ink); line-height: 1.1; }
        .kpi-lbl { font-size: 12px; color: var(--text-muted); margin-top: 4px; font-weight: 500; }

        .controls-box {
            background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
            padding: 18px; margin-bottom: 20px; display: grid; gap: 14px;
        }
        .search-grid { display: grid; grid-template-columns: 1.6fr 1fr 1fr 1fr; gap: 10px; }
        .ctrl-input, .ctrl-select {
            width: 100%; height: 42px; padding: 0 12px; border-radius: 10px;
            border: 1px solid var(--border-strong); background: var(--bg); color: var(--ink);
            font-size: 14px; font-family: inherit;
        }
        .chips-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
        .chip {
            padding: 7px 13px; border-radius: 999px; border: 1px solid var(--border);
            background: var(--surface-subtle); color: var(--text-secondary);
            font-size: 13px; font-weight: 600; cursor: pointer; transition: all 130ms;
        }
        .chip.active, .chip:hover { background: var(--emerald); color: #fff; border-color: var(--emerald); }

        .results-meta {
            display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;
            gap: 10px; margin-bottom: 14px; font-size: 13.5px; color: var(--text-secondary);
        }
        .jobs-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
        .job-card {
            background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
            padding: 20px; display: flex; flex-direction: column; justify-content: space-between; gap: 14px;
            transition: border-color 140ms, transform 140ms;
        }
        .job-card:hover { border-color: var(--emerald); transform: translateY(-1px); }
        .job-badges { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
        .jbadge { font-size: 11.5px; font-weight: 700; padding: 3px 9px; border-radius: 999px; }
        .jb-green { background: var(--success-bg); color: var(--success-ink); }
        .jb-blue { background: var(--info-bg); color: var(--info-ink); }
        .jb-amber { background: var(--warning-bg); color: var(--warning-ink); }
        .jb-red { background: var(--danger-bg); color: var(--danger-ink); }
        .jb-muted { background: var(--surface-subtle); color: var(--text-secondary); }
        .job-org { font-size: 12.5px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.02em; margin-bottom: 4px; }
        .job-title { font-size: 16.5px; font-weight: 800; line-height: 1.3; margin-bottom: 10px; }
        .job-facts {
            display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;
            background: var(--surface-subtle); border-radius: 12px; padding: 11px 12px; font-size: 12.5px;
        }
        .fact-lbl { color: var(--text-muted); display: block; font-size: 11px; font-weight: 600; }
        .fact-val { color: var(--ink); font-weight: 700; }
        .job-checklist {
            border-top: 1px dashed var(--border); padding-top: 10px; font-size: 12.5px; color: var(--text-secondary);
        }
        .job-checklist summary { cursor: pointer; font-weight: 700; color: var(--primary); list-style: none; }
        .job-checklist ol { margin: 8px 0 0 18px; display: grid; gap: 4px; }
        .job-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 4px; }
        .btn-boe {
            flex: 1; text-align: center; padding: 10px 12px; border-radius: 9px;
            background: var(--ink); color: var(--surface); text-decoration: none; font-size: 13px; font-weight: 700;
        }
        body.theme-dark .btn-boe { background: var(--emerald); color: #052E16; }
        .btn-sec {
            padding: 10px 12px; border-radius: 9px; border: 1px solid var(--border-strong);
            background: var(--surface); color: var(--ink); text-decoration: none; font-size: 12.5px; font-weight: 600;
        }

        .alert-box {
            margin-top: 32px; background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            color: #F8FAFC; border-radius: 20px; padding: 28px;
            display: grid; grid-template-columns: 1.2fr 1fr; gap: 22px; align-items: center;
        }
        .alert-box h2 { font-size: 22px; font-weight: 800; margin-bottom: 6px; }
        .alert-box p { color: #CBD5E1; font-size: 14.5px; }
        .alert-form { display: grid; gap: 10px; }
        .alert-form input, .alert-form select {
            height: 42px; padding: 0 12px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.2);
            background: rgba(255,255,255,0.08); color: #fff; font-size: 14px;
        }
        .alert-form select option { color: #0F172A; }
        .alert-form button {
            height: 44px; border: none; border-radius: 10px; background: #10B981; color: #052E16;
            font-weight: 800; font-size: 14.5px; cursor: pointer;
        }
        .alert-msg { font-size: 13px; font-weight: 600; min-height: 18px; color: #34D399; }

        .seo-links-box {
            margin-top: 30px; background: var(--surface); border: 1px solid var(--border);
            border-radius: 16px; padding: 22px;
        }
        .seo-links-box h3 { font-size: 16px; font-weight: 800; margin-bottom: 12px; }
        .prov-pills { display: flex; flex-wrap: wrap; gap: 8px; }
        .prov-pill {
            padding: 6px 12px; border-radius: 999px; border: 1px solid var(--border);
            background: var(--surface-subtle); color: var(--ink); text-decoration: none;
            font-size: 13px; font-weight: 600;
        }
        .prov-pill:hover { border-color: var(--emerald); color: var(--emerald); }

        .cross-subastas {
            margin-top: 22px; padding: 18px 22px; border-radius: 14px;
            background: var(--info-bg); border: 1px solid var(--border);
            display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
        }
        .cross-subastas a { color: var(--primary); font-weight: 800; text-decoration: none; }

        footer {
            border-top: 1px solid var(--border); padding: 28px 20px; text-align: center;
            color: var(--text-muted); font-size: 13px;
        }
        footer a { color: var(--text-secondary); text-decoration: none; margin: 0 10px; }

        @media (max-width: 900px) {
            .nav-links { display: none; }
            .kpi-row { grid-template-columns: repeat(2, 1fr); }
            .search-grid { grid-template-columns: 1fr; }
            .jobs-grid { grid-template-columns: 1fr; }
            .alert-box { grid-template-columns: 1fr; }
        }
    """


def _render_job_card_static(x: Dict) -> str:
    dias = int(x.get("dias_restantes", 15))
    urg_cls = "jb-red" if dias <= 5 else ("jb-amber" if dias <= 10 else "jb-blue")
    urg_txt = f"Cierra en {dias} días" if dias > 1 else ("Cierra mañana" if dias == 1 else "Último día")
    plazas = int(x.get("num_plazas", 0))
    plazas_badge = f"{plazas} plazas" if plazas > 1 else ("1 plaza" if plazas == 1 else "Ver plazas")
    sin_c = '<span class="jbadge jb-green">Sin carrera</span>' if x.get("sin_carrera") else f'<span class="jbadge jb-muted">{html.escape(x.get("nivel_corto", ""))}</span>'
    bolsa = '<span class="jbadge jb-amber">Bolsa / Rápido</span>' if x.get("es_bolsa") else ""
    return f"""
        <article class="job-card">
            <div>
                <div class="job-badges">
                    <span class="jbadge jb-green">{html.escape(plazas_badge)}</span>
                    {sin_c}
                    <span class="jbadge {urg_cls}">{urg_txt}</span>
                    {bolsa}
                    <span class="jbadge jb-muted">{html.escape(x.get("provincia_nombre", "Estatal"))}</span>
                </div>
                <div class="job-org">{html.escape(x.get("organismo", "Administración Pública"))} · {html.escape(x.get("id_convocatoria", ""))}</div>
                <h2 class="job-title">{html.escape(x.get("titulo_limpio", x.get("titulo", "")))}</h2>
                <div class="job-facts">
                    <div><span class="fact-lbl">Estudios requeridos</span><span class="fact-val">{html.escape(x.get("nivel_corto", "Ver BOE"))}</span></div>
                    <div><span class="fact-lbl">Sueldo orientativo</span><span class="fact-val">{html.escape(x.get("salario_card", "+1.600 €/mes"))}</span></div>
                    <div><span class="fact-lbl">Fecha límite estimada</span><span class="fact-val">{html.escape(x.get("fecha_limite_exacta", "Ver bases"))}</span></div>
                    <div><span class="fact-lbl">Tasa / Paro &gt; 1 mes</span><span class="fact-val">{html.escape(x.get("tasa_general_fmt", "Ver BOE"))} (0 € paro)</span></div>
                </div>
            </div>
            <div>
                <details class="job-checklist">
                    <summary>▸ Cómo apuntarte en 3 pasos</summary>
                    <ol>
                        <li>Prepara tu <strong>Cl@ve</strong> o Certificado Digital y copia de tu título ({html.escape(x.get("titulacion_requerida", "ver bases"))}).</li>
                        <li>Revisa las bases oficiales en el BOE y comprueba si estás <strong>exento de tasa (0 €)</strong> por desempleo &gt; 1 mes o discapacidad.</li>
                        <li>Presenta la solicitud online antes del <strong>{html.escape(x.get("fecha_limite_exacta", "cierre"))}</strong> (IPS o Sede del organismo).</li>
                    </ol>
                </details>
                <div class="job-actions">
                    <a href="{html.escape(x.get("url_html", "#"))}" target="_blank" rel="noopener noreferrer" class="btn-boe">Ver convocatoria BOE →</a>
                    <a href="{html.escape(x.get("url_calendar", "#"))}" target="_blank" rel="noopener noreferrer" class="btn-sec" title="Recordatorio 48h antes del cierre">⏰ Recordar</a>
                </div>
            </div>
        </article>"""


def _render_portal_index(items: List[Dict], prov_pages: List[Tuple[str, str, int]], fecha_hoy: str) -> str:
    total_conv = len(items)
    total_plazas = sum(int(x.get("num_plazas", 0)) for x in items)
    total_sin_carrera = sum(1 for x in items if x.get("sin_carrera"))
    total_pronto = sum(1 for x in items if int(x.get("dias_restantes", 99)) <= 7)

    prov_opts = ['<option value="todas">Todas las provincias + Estatal</option>', '<option value="nacional">Estatal (toda España)</option>']
    for slug, nombre, cnt in prov_pages:
        if cnt > 0:
            prov_opts.append(f'<option value="{slug}">{html.escape(nombre)} ({cnt})</option>')

    seo_pills = ['<a class="prov-pill" href="/empleo/sin-carrera">🔥 Plazas sin carrera (ESO / Bachiller)</a>']
    for slug, nombre, cnt in prov_pages:
        seo_pills.append(f'<a class="prov-pill" href="/empleo/{slug}">{html.escape(nombre)} ({cnt})</a>')

    data_json = json.dumps(items, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Empleo Público y Oposiciones Abiertas Hoy en el BOE ({total_conv} activas) | RadarAlertas</title>
    <meta name="description" content="Buscador diario de plazas fijas, bolsas de empleo y oposiciones abiertas en el BOE: filtrado por provincia, sin carrera (ESO/Bachiller/FP), sueldo orientativo y fecha límite exacta.">
    <link rel="canonical" href="{SITE_URL}/empleo">
    <link rel="icon" type="image/png" href="/assets/icon-192.png">
    <meta property="og:site_name" content="RadarAlertas">
    <meta property="og:title" content="Empleo Público y Bolsas Abiertas Hoy en el BOE | RadarAlertas">
    <meta property="og:description" content="{total_conv} convocatorias de acceso libre activas ({total_sin_carrera} sin carrera), traducidas a español claro con plazo límite y exención de tasa 0 €.">
    <meta property="og:type" content="website">
    <meta property="og:url" content="{SITE_URL}/empleo">

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
    <script defer src="/_vercel/insights/script.js"></script>
    <style>{_shared_css()}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
    <header>
        <div class="nav-wrap">
            <a href="/empleo" class="brand">
                <span class="brand-mark">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>
                </span>
                RadarAlertas
            </a>
            <div class="portal-switch" aria-label="Cambiar portal">
                <a href="/" class="portal-tab"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#1D4ED8;margin-right:6px;"></span>Subastas</a>
                <a href="/empleo" class="portal-tab active"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#059669;margin-right:6px;"></span>Empleo</a>
                <a href="/licitaciones" class="portal-tab"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#D97706;margin-right:6px;"></span>Concursos</a>
                <a href="/ayudas" class="portal-tab"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#7C3AED;margin-right:6px;"></span>Ayudas</a>
            </div>
            <nav class="nav-links">
                <a href="/empleo/sin-carrera" class="nav-link">Sin carrera</a>
                <a href="#provincias-empleo" class="nav-link">Por provincia</a>
                <a href="/curso" class="nav-link">Curso Subastas</a>
            </nav>
            <div class="nav-actions">
                <button class="icon-btn" id="themeToggle" title="Cambiar tema" aria-label="Cambiar tema">🌓</button>
                <a href="#alerta-empleo" class="btn-alert-nav">Alerta gratis</a>
            </div>
        </div>
    </header>

    <main class="wrap">
        <section class="hero">
            <span class="pill-top">Actualizado automáticamente hoy ({fecha_hoy}) · Fuente oficial BOE</span>
            <h1>Empleo Público y Bolsas Abiertas en España sin perderte en el BOE</h1>
            <p class="hero-sub">Traducimos las convocatorias oficiales del BOE a lenguaje claro: titulación real (ESO, Bachiller, FP o Grado), rango salarial orientativo, plazo límite en días hábiles y cómo apuntarte con tasa 0 € si estás en paro.</p>
            <div class="kpi-row">
                <div class="kpi-card"><div class="kpi-val">{total_conv}</div><div class="kpi-lbl">Convocatorias abiertas hoy</div></div>
                <div class="kpi-card"><div class="kpi-val">{total_plazas:,}</div><div class="kpi-lbl">Plazas detectadas</div></div>
                <div class="kpi-card"><div class="kpi-val">{total_sin_carrera}</div><div class="kpi-lbl">Plazas sin carrera (ESO/FP/Bach.)</div></div>
                <div class="kpi-card"><div class="kpi-val">{total_pronto}</div><div class="kpi-lbl">Cierran en ≤ 7 días</div></div>
            </div>
        </section>

        <section class="controls-box">
            <div class="search-grid">
                <input type="search" id="qSearch" class="ctrl-input" placeholder="Buscar puesto, ayuntamiento o palabra (ej. auxiliar, bombero, Madrid)..." oninput="renderJobs()">
                <select id="provSel" class="ctrl-select" onchange="renderJobs()">
                    {"".join(prov_opts)}
                </select>
                <select id="nivelSel" class="ctrl-select" onchange="renderJobs()">
                    <option value="todos">Cualquier titulación</option>
                    <option value="sin-carrera">Sin carrera (ESO / Bachiller / FP)</option>
                    <option value="eso-fp">Solo ESO / FP Grado Medio</option>
                    <option value="bachiller">Bachiller / FP Superior (C1)</option>
                    <option value="universitario">Grado Universitario (A1 / A2)</option>
                </select>
                <select id="sortSel" class="ctrl-select" onchange="renderJobs()">
                    <option value="plazas_desc">Ordenar: Más plazas</option>
                    <option value="cierre_asc">Cierre más próximo</option>
                    <option value="recientes">Más recientes en BOE</option>
                </select>
            </div>
            <div class="chips-row">
                <button type="button" class="chip active" data-chip="todas" onclick="setChip('todas', this)">Todas ({total_conv})</button>
                <button type="button" class="chip" data-chip="sin_carrera" onclick="setChip('sin_carrera', this)">Sin carrera ({total_sin_carrera})</button>
                <button type="button" class="chip" data-chip="pronto" onclick="setChip('pronto', this)">Cierran en ≤ 7 días ({total_pronto})</button>
                <button type="button" class="chip" data-chip="local" onclick="setChip('local', this)">Ayuntamientos / Local</button>
                <button type="button" class="chip" data-chip="bolsa" onclick="setChip('bolsa', this)">Bolsas / Sin examen</button>
            </div>
        </section>

        <div class="results-meta">
            <span>Mostrando <strong id="resCount">{total_conv}</strong> convocatorias abiertas de acceso libre</span>
            <span>💡 Si llevas más de 1 mes en el paro, la tasa Modelo 790 suele ser <strong>0,00 €</strong></span>
        </div>

        <section class="jobs-grid" id="jobsGrid"></section>

        <section class="alert-box" id="alerta-empleo">
            <div>
                <h2>Recibe cada mañana las plazas nuevas de tu provincia</h2>
                <p>El BOE no te avisa cuando tu Ayuntamiento abre una bolsa de empleo o plazas sin carrera. Activa la alerta gratuita por email y te avisamos antes de que venza el plazo.</p>
            </div>
            <form class="alert-form" id="empleoAlertForm">
                <select id="alertaProv">
                    <option value="nacional">Toda España / Estatal</option>
                    {"".join(f'<option value="{s}">{html.escape(n)}</option>' for s, n, _ in PROVINCIAS_EMPLEO)}
                </select>
                <input type="email" id="alertaEmail" required placeholder="tu@email.com (baja en 1 clic)">
                <button type="submit" id="btnAlerta">Activar alerta diaria gratis →</button>
                <div class="alert-msg" id="alertaMsg"></div>
            </form>
        </section>

        <section class="seo-links-box" id="provincias-empleo">
            <h3>Explorar empleo público por provincia y acceso</h3>
            <div class="prov-pills">{"".join(seo_pills)}</div>
        </section>

        <div class="cross-subastas">
            <span><strong>¿También te interesan pisos y coches embargados del Estado?</strong> Descubre nuestro radar de subastas judiciales del BOE y el curso visual gratis.</span>
            <a href="/">Ir al Radar de Subastas BOE →</a>
        </div>
    </main>

    <footer>
        <p>© 2026 RadarAlertas · Datos extraídos diariamente del Boletín Oficial del Estado (BOE). Comprueba siempre las bases oficiales antes de presentar instancia.</p>
        <p style="margin-top:8px;">
            <a href="/">Subastas BOE</a>
            <a href="/empleo">Empleo Público</a>
            <a href="/empleo/sin-carrera">Plazas sin carrera</a>
            <a href="/curso">Curso Gratis Subastas</a>
            <a href="/legal">Aviso Legal</a>
        </p>
    </footer>

    <script>
        if (localStorage.getItem('radar_theme') === 'dark') document.body.classList.add('theme-dark');
        document.getElementById('themeToggle').addEventListener('click', () => {{
            document.body.classList.toggle('theme-dark');
            localStorage.setItem('radar_theme', document.body.classList.contains('theme-dark') ? 'dark' : 'light');
        }});

        const EMPLEO_DATA = {data_json};
        let chipActivo = 'todas';

        function esc(s) {{
            return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
        }}

        function setChip(val, btn) {{
            chipActivo = val;
            document.querySelectorAll('.chip').forEach(b => b.classList.remove('active'));
            if (btn) btn.classList.add('active');
            renderJobs();
        }}

        function renderJobs() {{
            const q = (document.getElementById('qSearch').value || '').toLowerCase().trim();
            const prov = document.getElementById('provSel').value;
            const nivel = document.getElementById('nivelSel').value;
            const sort = document.getElementById('sortSel').value;

            let list = EMPLEO_DATA.filter(x => {{
                if (prov !== 'todas' && x.provincia_slug !== prov) return false;
                if (nivel === 'sin-carrera' && !x.sin_carrera) return false;
                if (nivel !== 'todos' && nivel !== 'sin-carrera' && x.nivel_slug !== nivel) return false;
                if (chipActivo === 'sin_carrera' && !x.sin_carrera) return false;
                if (chipActivo === 'pronto' && Number(x.dias_restantes) > 7) return false;
                if (chipActivo === 'local' && !x.es_local) return false;
                if (chipActivo === 'bolsa' && !x.es_bolsa) return false;
                if (q) {{
                    const blob = `${{x.titulo_limpio}} ${{x.organismo}} ${{x.provincia_nombre}} ${{x.grupo_oficial}} ${{x.perfiles_resumen}}`.toLowerCase();
                    if (!blob.includes(q)) return false;
                }}
                return true;
            }});

            list.sort((a, b) => {{
                if (sort === 'cierre_asc') return Number(a.dias_restantes) - Number(b.dias_restantes);
                if (sort === 'recientes') return String(b.fecha_publicacion || '').localeCompare(String(a.fecha_publicacion || ''));
                return (Number(b.num_plazas || 0) - Number(a.num_plazas || 0)) || (Number(a.dias_restantes) - Number(b.dias_restantes));
            }});

            document.getElementById('resCount').textContent = list.length;
            const grid = document.getElementById('jobsGrid');
            if (!list.length) {{
                grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:44px;background:var(--surface);border:1px solid var(--border);border-radius:16px;color:var(--text-secondary);">No hay convocatorias que coincidan con ese filtro hoy. Prueba otra provincia o activa la alerta gratuita abajo para que te avisemos en cuanto salga una.</div>';
                return;
            }}
            grid.innerHTML = list.map(x => {{
                const d = Number(x.dias_restantes);
                const urgCls = d <= 5 ? 'jb-red' : (d <= 10 ? 'jb-amber' : 'jb-blue');
                const urgTxt = d > 1 ? `Cierra en ${{d}} días` : (d === 1 ? 'Cierra mañana' : 'Último día');
                const pl = Number(x.num_plazas || 0);
                const plTxt = pl > 1 ? `${{pl}} plazas` : (pl === 1 ? '1 plaza' : 'Ver plazas');
                const sinC = x.sin_carrera ? '<span class="jbadge jb-green">Sin carrera</span>' : `<span class="jbadge jb-muted">${{esc(x.nivel_corto)}}</span>`;
                const bolsa = x.es_bolsa ? '<span class="jbadge jb-amber">Bolsa / Rápido</span>' : '';
                return `
                <article class="job-card">
                    <div>
                        <div class="job-badges">
                            <span class="jbadge jb-green">${{plTxt}}</span>
                            ${{sinC}}
                            <span class="jbadge ${{urgCls}}">${{urgTxt}}</span>
                            ${{bolsa}}
                            <span class="jbadge jb-muted">${{esc(x.provincia_nombre)}}</span>
                        </div>
                        <div class="job-org">${{esc(x.organismo)}} · ${{esc(x.id_convocatoria)}}</div>
                        <h2 class="job-title">${{esc(x.titulo_limpio)}}</h2>
                        <div class="job-facts">
                            <div><span class="fact-lbl">Estudios requeridos</span><span class="fact-val">${{esc(x.nivel_corto)}}</span></div>
                            <div><span class="fact-lbl">Sueldo orientativo</span><span class="fact-val">${{esc(x.salario_card)}}</span></div>
                            <div><span class="fact-lbl">Fecha límite estimada</span><span class="fact-val">${{esc(x.fecha_limite_exacta)}}</span></div>
                            <div><span class="fact-lbl">Tasa / Paro &gt; 1 mes</span><span class="fact-val">${{esc(x.tasa_general_fmt)}} (0 € paro)</span></div>
                        </div>
                    </div>
                    <div>
                        <details class="job-checklist">
                            <summary>▸ Cómo apuntarte en 3 pasos</summary>
                            <ol>
                                <li>Prepara tu <strong>Cl@ve</strong> o Certificado Digital y tu título (${{esc(x.titulacion_requerida)}}).</li>
                                <li>Comprueba si estás <strong>exento de tasa (0 €)</strong> por desempleo &gt; 1 mes o discapacidad ≥ 33%.</li>
                                <li>Presenta tu instancia online antes del <strong>${{esc(x.fecha_limite_exacta)}}</strong>.</li>
                            </ol>
                        </details>
                        <div class="job-actions">
                            <a href="${{esc(x.url_html)}}" target="_blank" rel="noopener noreferrer" class="btn-boe">Ver convocatoria BOE →</a>
                            <a href="${{esc(x.url_calendar)}}" target="_blank" rel="noopener noreferrer" class="btn-sec" title="Recordatorio 48h antes">⏰ Recordar</a>
                        </div>
                    </div>
                </article>`;
            }}).join('');
        }}

        document.getElementById('empleoAlertForm').addEventListener('submit', async (e) => {{
            e.preventDefault();
            const email = document.getElementById('alertaEmail').value.trim();
            const prov = document.getElementById('alertaProv').value;
            const msg = document.getElementById('alertaMsg');
            const btn = document.getElementById('btnAlerta');
            btn.disabled = true;
            msg.textContent = 'Activando alerta...';
            try {{
                const res = await fetch('https://radar-alertas-bot.onrender.com/api/alertas', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ destino: email, canal: 'email', provincia: prov === 'nacional' ? 'todas' : prov, tipo: 'empleo', presupuesto_max: 0 }})
                }});
                if (res.ok) {{
                    msg.textContent = '✓ ¡Alerta de Empleo Público activada! Revisa tu bandeja cada mañana.';
                    document.getElementById('alertaEmail').value = '';
                }} else {{
                    msg.textContent = '⚠️ No se pudo guardar ahora. Inténtalo en unos segundos.';
                }}
            }} catch (_) {{
                msg.textContent = '⚠️ Servidor despertando, inténtalo de nuevo en 5 segundos.';
            }} finally {{
                btn.disabled = false;
            }}
        }});

        renderJobs();
    </script>
<script src="/assets/radar-tracker.js" defer></script>
</body>
</html>
"""


def _render_seo_subpage(slug: str, title: str, h1: str, lead: str, items: List[Dict], fecha_hoy: str) -> str:
    canonical = f"{SITE_URL}/empleo/{slug}"
    cards = "\n".join(_render_job_card_static(x) for x in items[:30]) if items else (
        '<div style="grid-column:1/-1;padding:34px;background:var(--surface);border:1px solid var(--border);border-radius:16px;text-align:center;color:var(--text-secondary);">'
        'Hoy no hay convocatorias locales cerrando en esta provincia dentro del BOE, pero las plazas <strong>Estatales</strong> permiten trabajar en toda España. '
        '<a href="/empleo" style="color:var(--emerald);font-weight:700;">Ver todas las convocatorias abiertas hoy →</a></div>'
    )
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)} | RadarAlertas</title>
    <meta name="description" content="{html.escape(lead)}">
    <link rel="canonical" href="{canonical}">
    <link rel="icon" type="image/png" href="/assets/icon-192.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
    <script defer src="/_vercel/insights/script.js"></script>
    <style>{_shared_css()}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
    <header>
        <div class="nav-wrap">
            <a href="/empleo" class="brand">
                <span class="brand-mark">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>
                </span>
                RadarAlertas
            </a>
            <div class="portal-switch">
                <a href="/" class="portal-tab">Subastas BOE</a>
                <a href="/empleo" class="portal-tab active">Empleo Público</a>
            </div>
            <div class="nav-actions">
                <a href="/empleo" class="btn-alert-nav">Ver buscador completo</a>
            </div>
        </div>
    </header>
    <main class="wrap">
        <p style="font-size:13px;color:var(--text-muted);margin-bottom:14px;"><a href="/" style="color:var(--text-secondary);text-decoration:none;">Inicio</a> › <a href="/empleo" style="color:var(--text-secondary);text-decoration:none;">Empleo Público</a> › {html.escape(h1)}</p>
        <section class="hero">
            <span class="pill-top">Actualizado hoy ({fecha_hoy}) · {len(items)} convocatorias activas</span>
            <h1>{html.escape(h1)}</h1>
            <p class="hero-sub">{html.escape(lead)}</p>
        </section>
        <section class="jobs-grid">
            {cards}
        </section>
        <div class="cross-subastas" style="margin-top:28px;">
            <span><strong>¿Quieres filtrar por todas las provincias o activar alertas gratis por email?</strong></span>
            <a href="/empleo#alerta-empleo">Ir al buscador y alertas de Empleo Público →</a>
        </div>
    </main>
    <footer>
        <p>© 2026 RadarAlertas · <a href="/empleo">Empleo Público</a> · <a href="/">Subastas BOE</a> · <a href="/curso">Curso Gratis</a> · <a href="/legal">Aviso Legal</a></p>
    </footer>
<script src="/assets/radar-tracker.js" defer></script>
</body>
</html>
"""


def _cargar_json_previo(rutas) -> List[Dict]:
    for p in rutas:
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, list) and len(data) > 0:
                    return data
            except Exception:
                pass
    return []


def generar_portal_empleo_completo(dias_atras: int = 20, max_items: int = 90) -> List[str]:
    """Ejecuta extracción + genera JSON + portal /empleo + /empleo/sin-carrera + páginas provinciales. Devuelve URLs SEO."""
    EMPLEO_DIR.mkdir(parents=True, exist_ok=True)
    items = extraer_catalogo_empleo_ampliado(dias_atras=dias_atras, max_items=max_items)
    if not items:
        previos = _cargar_json_previo((DOCS_DIR / "data" / "empleo.json", BASE_DIR / "data" / "empleo.json"))
        if previos:
            print(f"⚠️ Empleo BOE devolvió 0 convocatorias hoy (festivo/incidencia); conservando {len(previos)} vigentes del catálogo anterior.")
            items = previos
    fecha_hoy = datetime.date.today().strftime("%d/%m/%Y")

    for d_out in (DOCS_DIR / "data", BASE_DIR / "data"):
        d_out.mkdir(parents=True, exist_ok=True)
        (d_out / "empleo.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    # Agrupar por provincia para subpáginas SEO
    por_prov: Dict[str, List[Dict]] = {}
    for it in items:
        por_prov.setdefault(it["provincia_slug"], []).append(it)

    prov_pages: List[Tuple[str, str, int]] = []
    for slug, nombre, _ in PROVINCIAS_EMPLEO:
        cnt = len(por_prov.get(slug, []))
        if cnt > 0 or slug in TOP_SEO_PROVINCIAS:
            prov_pages.append((slug, nombre, cnt))
    prov_pages.sort(key=lambda x: (-x[2], x[1]))

    # 1. Portal principal /empleo
    (EMPLEO_DIR / "index.html").write_text(_render_portal_index(items, prov_pages, fecha_hoy), encoding="utf-8")

    # 2. Landing SEO /empleo/sin-carrera
    sin_carrera_items = [x for x in items if x.get("sin_carrera")]
    (EMPLEO_DIR / "sin-carrera.html").write_text(
        _render_seo_subpage(
            "sin-carrera",
            f"Oposiciones y Plazas Públicas Sin Carrera Abiertas Hoy ({len(sin_carrera_items)})",
            "Plazas Públicas y Oposiciones Sin Carrera (ESO, Bachiller y FP)",
            "Convocatorias oficiales abiertas hoy en el BOE que no exigen título universitario: grupos C1, C2 y Agrupaciones Profesionales con sueldo orientativo y fecha límite.",
            sin_carrera_items,
            fecha_hoy,
        ),
        encoding="utf-8",
    )

    seo_urls = [
        f"{SITE_URL}/empleo",
        f"{SITE_URL}/empleo/sin-carrera",
    ]

    # 3. Subpáginas SEO provinciales
    for slug, nombre, cnt in prov_pages:
        p_items = por_prov.get(slug, [])
        (EMPLEO_DIR / f"{slug}.html").write_text(
            _render_seo_subpage(
                slug,
                f"Empleo Público y Oposiciones en {nombre} ({cnt} abiertas hoy)",
                f"Empleo Público y Bolsas Abiertas en {nombre}",
                f"Convocatorias oficiales de Ayuntamientos, Diputación y organismos públicos en {nombre} abiertas en el BOE, con titulación traducida y plazo límite.",
                p_items,
                fecha_hoy,
            ),
            encoding="utf-8",
        )
        seo_urls.append(f"{SITE_URL}/empleo/{slug}")

    print(f"🚀 Portal /empleo generado: {len(items)} convocatorias, {len(seo_urls)} páginas SEO en docs/empleo/")
    return seo_urls


if __name__ == "__main__":
    generar_portal_empleo_completo()
