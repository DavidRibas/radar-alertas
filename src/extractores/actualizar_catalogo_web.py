"""
Compilador Automático del Catálogo Web de RadarAlertas (BOE / DGT / BDNS / Empleo Público).
Ejecuta los extractores oficiales, filtra las mejores oportunidades activas,
conserva el dossier pericial completo (dirección, Catastro, Street View, ocupación,
fianza 5%, puja máxima recomendada, ROI alquiler, calendario y enlaces oficiales),
y compila el archivo JSON optimizado que alimenta la Web App y el Mapa Interactivo.
"""
import os
import sys
import json
import re
import random
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Catálogo completo de las 52 provincias de España (CP2 -> slug, nombre, lat, lng, itp_pct, ccaa_label)
PROVINCIAS_52_CP = {
    "01": ("alava", "Álava", 42.8467, -2.6716, 0.04, "País Vasco (4%)"),
    "02": ("albacete", "Albacete", 38.9943, -1.8585, 0.09, "Castilla-La Mancha (9%)"),
    "03": ("alicante", "Alicante", 38.3452, -0.4810, 0.10, "Comunidad Valenciana (10%)"),
    "04": ("almeria", "Almería", 36.8340, -2.4637, 0.07, "Andalucía (7%)"),
    "05": ("avila", "Ávila", 40.6567, -4.6812, 0.08, "Castilla y León (8%)"),
    "06": ("badajoz", "Badajoz", 38.8794, -6.9707, 0.08, "Extremadura (8%)"),
    "07": ("baleares", "Islas Baleares", 39.5696, 2.6502, 0.08, "Islas Baleares (8%)"),
    "08": ("barcelona", "Barcelona", 41.3879, 2.1699, 0.10, "Cataluña (10%)"),
    "09": ("burgos", "Burgos", 42.3439, -3.6969, 0.08, "Castilla y León (8%)"),
    "10": ("caceres", "Cáceres", 39.4753, -6.3724, 0.08, "Extremadura (8%)"),
    "11": ("cadiz", "Cádiz", 36.5271, -6.2886, 0.07, "Andalucía (7%)"),
    "12": ("castellon", "Castellón", 39.9864, -0.0513, 0.10, "Comunidad Valenciana (10%)"),
    "13": ("ciudad-real", "Ciudad Real", 38.9848, -3.9274, 0.09, "Castilla-La Mancha (9%)"),
    "14": ("cordoba", "Córdoba", 37.8882, -4.7794, 0.07, "Andalucía (7%)"),
    "15": ("a-coruna", "A Coruña", 43.3623, -8.4115, 0.08, "Galicia (8%)"),
    "16": ("cuenca", "Cuenca", 40.0704, -2.1374, 0.09, "Castilla-La Mancha (9%)"),
    "17": ("girona", "Girona", 41.9794, 2.8214, 0.10, "Cataluña (10%)"),
    "18": ("granada", "Granada", 37.1773, -3.5986, 0.07, "Andalucía (7%)"),
    "19": ("guadalajara", "Guadalajara", 40.6337, -3.1674, 0.09, "Castilla-La Mancha (9%)"),
    "20": ("guipuzcoa", "Guipúzcoa", 43.3183, -1.9812, 0.04, "País Vasco (4%)"),
    "21": ("huelva", "Huelva", 37.2614, -6.9447, 0.07, "Andalucía (7%)"),
    "22": ("huesca", "Huesca", 42.1401, -0.4089, 0.08, "Aragón (8%)"),
    "23": ("jaen", "Jaén", 37.7796, -3.7849, 0.07, "Andalucía (7%)"),
    "24": ("leon", "León", 42.5987, -5.5671, 0.08, "Castilla y León (8%)"),
    "25": ("lleida", "Lleida", 41.6176, 0.6200, 0.10, "Cataluña (10%)"),
    "26": ("la-rioja", "La Rioja", 42.4627, -2.4450, 0.07, "La Rioja (7%)"),
    "27": ("lugo", "Lugo", 43.0097, -7.5567, 0.08, "Galicia (8%)"),
    "28": ("madrid", "Madrid", 40.4168, -3.7038, 0.06, "Comunidad de Madrid (6%)"),
    "29": ("malaga", "Málaga", 36.7213, -4.4214, 0.07, "Andalucía (7%)"),
    "30": ("murcia", "Murcia", 37.9922, -1.1307, 0.08, "Región de Murcia (8%)"),
    "31": ("navarra", "Navarra", 42.8125, -1.6458, 0.06, "Navarra (6%)"),
    "32": ("ourense", "Ourense", 42.3358, -7.8639, 0.08, "Galicia (8%)"),
    "33": ("asturias", "Asturias", 43.3619, -5.8494, 0.08, "Asturias (8%)"),
    "34": ("palencia", "Palencia", 42.0096, -4.5288, 0.08, "Castilla y León (8%)"),
    "35": ("las-palmas", "Las Palmas", 28.1248, -15.4300, 0.065, "Canarias (6,5%)"),
    "36": ("pontevedra", "Pontevedra", 42.4310, -8.6444, 0.08, "Galicia (8%)"),
    "37": ("salamanca", "Salamanca", 40.9701, -5.6635, 0.08, "Castilla y León (8%)"),
    "38": ("tenerife", "S.C. Tenerife", 28.4636, -16.2518, 0.065, "Canarias (6,5%)"),
    "39": ("cantabria", "Cantabria", 43.4623, -3.8099, 0.09, "Cantabria (9%)"),
    "40": ("segovia", "Segovia", 40.9429, -4.1088, 0.08, "Castilla y León (8%)"),
    "41": ("sevilla", "Sevilla", 37.3891, -5.9845, 0.07, "Andalucía (7%)"),
    "42": ("soria", "Soria", 41.7665, -2.4790, 0.08, "Castilla y León (8%)"),
    "43": ("tarragona", "Tarragona", 41.1189, 1.2445, 0.10, "Cataluña (10%)"),
    "44": ("teruel", "Teruel", 40.3456, -1.1065, 0.08, "Aragón (8%)"),
    "45": ("toledo", "Toledo", 39.8628, -4.0273, 0.09, "Castilla-La Mancha (9%)"),
    "46": ("valencia", "Valencia", 39.4699, -0.3763, 0.10, "Comunidad Valenciana (10%)"),
    "47": ("valladolid", "Valladolid", 41.6523, -4.7245, 0.08, "Castilla y León (8%)"),
    "48": ("vizcaya", "Vizcaya", 43.2630, -2.9350, 0.04, "País Vasco (4%)"),
    "49": ("zamora", "Zamora", 41.5035, -5.7468, 0.08, "Castilla y León (8%)"),
    "50": ("zaragoza", "Zaragoza", 41.6488, -0.8891, 0.08, "Aragón (8%)"),
    "51": ("ceuta", "Ceuta", 35.8894, -5.3213, 0.06, "Ceuta (6%)"),
    "52": ("melilla", "Melilla", 35.2923, -2.9381, 0.06, "Melilla (6%)"),
}

COORDENADAS_PROVINCIAS = {v[0]: (v[2], v[3]) for v in PROVINCIAS_52_CP.values()}
COORDENADAS_PROVINCIAS["nacional"] = (40.4300, -3.7000)

ITP_POR_PROVINCIA = {v[0]: (v[4], v[5]) for v in PROVINCIAS_52_CP.values()}
NOMBRE_BONITO_PROVINCIA = {v[0]: v[1] for v in PROVINCIAS_52_CP.values()}
NOMBRE_BONITO_PROVINCIA["nacional"] = "Nacional"


def _limpiar_ascii_prov(texto: str) -> str:
    p = (texto or "").strip().lower()
    for k, v in {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n"}.items():
        p = p.replace(k, v)
    return p


def resolver_provincia_espana(prov_raw: str = "", cp: str = "", fallback_cod: str = "") -> tuple:
    """Devuelve (slug, nombre_bonito, lat, lng, itp_pct, ccaa_label) usando CP exacto o nombre."""
    cp_clean = re.sub(r"\D", "", str(cp or ""))
    if len(cp_clean) >= 2 and cp_clean[:2] in PROVINCIAS_52_CP:
        return PROVINCIAS_52_CP[cp_clean[:2]]
    if fallback_cod and fallback_cod in PROVINCIAS_52_CP:
        return PROVINCIAS_52_CP[fallback_cod]
    p = _limpiar_ascii_prov(prov_raw)
    alias = {
        "bizkaia": "48", "bilbao": "48", "gipuzkoa": "20", "donostia": "20", "san sebastian": "20",
        "araba": "01", "vitoria": "01", "illes balears": "07", "palma": "07", "mallorca": "07", "ibiza": "07",
        "coruna": "15", "la coruna": "15", "a coruna": "15", "ourense": "32", "orense": "32",
        "girona": "17", "gerona": "17", "lleida": "25", "lerida": "25", "castello": "12",
        "alacant": "03", "valencia": "46", "tenerife": "38", "santa cruz": "38", "gran canaria": "35",
        "las palmas": "35", "rioja": "26", "oviedo": "33", "gijon": "33", "santander": "39",
        "pamplona": "31", "logrono": "26", "vigo": "36", "ciudad real": "13",
    }
    for k, cod in alias.items():
        if k in p:
            return PROVINCIAS_52_CP[cod]
    for cod, info in PROVINCIAS_52_CP.items():
        if info[0].replace("-", " ") in p or _limpiar_ascii_prov(info[1]) in p:
            return info
    return ("nacional", "España", 40.4168, -3.7038, 0.08, "ITP Medio España (8%)")


def fmt_eur(num: float) -> str:
    try:
        return f"{round(float(num)):,.0f} €".replace(",", ".")
    except Exception:
        return "0 €"


def normalizar_slug_provincia(provincia: str, cp: str = "") -> str:
    return resolver_provincia_espana(provincia, cp)[0]


def obtener_coordenadas(provincia: str, ciudad: str = "") -> tuple:
    info = resolver_provincia_espana(provincia)
    return (info[2], info[3])


def generar_calendar_generico(titulo: str, detalle: str, dias_plazo: int = 12) -> str:
    end_dt = datetime.now() + timedelta(days=dias_plazo)
    end_dt = end_dt.replace(hour=10, minute=0, second=0, microsecond=0)
    start_dt = end_dt - timedelta(hours=1)
    fmt = "%Y%m%dT%H%M%SZ"
    dates_param = f"{start_dt.strftime(fmt)}/{end_dt.strftime(fmt)}"
    t_enc = urllib.parse.quote_plus(f"⏰ Revisar plazo BOE: {titulo[:42]}")
    d_enc = urllib.parse.quote_plus(detalle)
    return f"https://calendar.google.com/calendar/render?action=TEMPLATE&text={t_enc}&dates={dates_param}&details={d_enc}"


def formatear_fecha_boe(fecha_yyyymmdd: str) -> str:
    s = str(fecha_yyyymmdd or "").strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[6:8]}/{s[4:6]}/{s[0:4]}"
    return s or "Publicación reciente"


def asignar_foto_y_badge_vehiculo(titulo: str, marca: str = "", modelo: str = "") -> tuple[str, str]:
    """Asigna la foto específica según carrocería (furgoneta, SUV, berlina) y marca real del vehículo."""
    texto = f"{titulo} {marca} {modelo}".lower()
    if any(k in texto for k in ["furgon", "furgón", "transit", "berlingo", "kangoo", "partner", "caddy", "doblo", "jumper", "ducato", "sprinter", "vito", "van", "camion", "camión", "mixto"]):
        return "assets/templates/coche_furgoneta_comercial.jpg", "🚐 COMERCIAL / VAN"
    elif any(k in texto for k in ["x5", "x3", "x1", "q5", "q7", "q3", "tiguan", "touareg", "tucson", "sportage", "cayenne", "macan", "cx-5", "cx5", "qashqai", "rav4", "kuga", "suv", "4x4", "todoterreno", "xdrive"]):
        return "assets/templates/coche_mazda_cx5.jpg", "🚙 SUV / 4X4"
    elif "mercedes" in texto:
        return "assets/templates/coche_mercedes_b200.jpg", "⭐ MERCEDES-BENZ"
    elif "bmw" in texto:
        return "assets/templates/coche_bmw_serie3.jpg", "🚗 BMW"
    elif "audi" in texto:
        return "assets/templates/coche_audi_sport.jpg", "🚗 AUDI"
    elif "citroen" in texto or "citroën" in texto or "aircross" in texto:
        return "assets/templates/coche_citroen_c5.jpg", "🚗 CITROËN"
    elif "hyundai" in texto or "atos" in texto or "i30" in texto or "i20" in texto:
        return "assets/templates/coche_hyundai_atos.jpg", "🚗 HYUNDAI"
    else:
        return "assets/templates/vehiculo_coche_oficial.jpg", "🚗 VEHÍCULO BOE"


def asignar_foto_y_badge_inmueble(titulo: str, localidad: str = "", provincia: str = "", subtipo: str = "") -> tuple[str, str]:
    """Asigna la foto específica priorizando SIEMPRE el subtipo real del bien antes que localidad o palabras sueltas."""
    sub = (subtipo or "").lower().strip()
    desc_txt = (titulo or "").lower()
    loc_txt = f"{localidad} {provincia}".lower()

    # 1. Prioridad absoluta al subtipo real del bien (evita garajes/solares con foto de chalet o edificio)
    if sub in ("garaje", "aparcamiento") or re.search(r"\b(garaje|aparcamiento|plaza de parking|cochera)\b", desc_txt):
        return "assets/templates/inmueble_garaje.jpg", "🅿️ PLAZA DE GARAJE"
    if sub == "trastero" or re.search(r"\b(trastero|cuarto trastero)\b", desc_txt):
        return "assets/templates/inmueble_trastero.jpg", "📦 TRASTERO"
    if sub in ("nave", "industrial") or re.search(r"\b(nave industrial|nave|almacén industrial|logística)\b", desc_txt):
        return "assets/templates/inmueble_nave_industrial.jpg", "🏭 NAVE INDUSTRIAL"
    if sub in ("local", "oficina") or re.search(r"\b(local comercial|oficina|despacho|planta baja comercial)\b", desc_txt):
        return "assets/templates/inmueble_local_comercial.jpg", "🏪 LOCAL COMERCIAL"
    if sub in ("terreno", "solar", "rustico", "finca") or re.search(r"\b(finca rústica|finca rustica|solar|terreno|parcela rústica|parcela rustica|tierra de secano|olivar|regadío)\b", desc_txt):
        return "assets/templates/inmueble_terreno_rustico.jpg", "🌾 SOLAR / FINCA"

    # 2. Viviendas: solo chalet/ático si aparece en la descripción del inmueble (nunca en el nombre del pueblo)
    if re.search(r"\b(ático|atico|solárium|solarium)\b", desc_txt):
        return "assets/templates/inmueble_atico_terraza.jpg", "🌇 ÁTICO"
    if re.search(r"\b(chalet|vivienda unifamiliar|adosado|pareado)\b", desc_txt):
        return "assets/templates/inmueble_chalet_piscina.jpg", "🏡 VIVIENDA UNIFAMILIAR"
    if "eixample" in loc_txt or "barcelona" in loc_txt:
        return "assets/templates/inmueble_eixample_bcn.jpg", "🏢 RESIDENCIAL BARCELONA"
    if "valencia" in loc_txt or "torrent" in loc_txt:
        return "assets/templates/inmueble_valencia_edificio.jpg", "🏢 RESIDENCIAL MEDITERRÁNEO"
    if "sevilla" in loc_txt:
        return "assets/templates/inmueble_sevilla_casco.jpg", "🏘️ VIVIENDA ANDALUCÍA"
    if "madrid" in loc_txt:
        return "assets/templates/inmueble_madrid_residencial.jpg", "🏢 RESIDENCIAL MADRID"
    return "assets/templates/fachada_edificio.jpg", "🏢 VIVIENDA / EDIFICIO"


def limpiar_fecha_fin(fecha_raw: str) -> str:
    s = str(fecha_raw or "").strip()
    s = re.sub(r"\s*\(ISO:.*?\)", "", s).strip()
    return s or "Consultar en BOE"


def etiqueta_deposito_boe(deposito_num: float, tasacion_num: float, deposito_fmt: str) -> str:
    dep_txt = deposito_fmt or "Ver BOE"
    if tasacion_num > 0 and deposito_num > 0:
        pct = round((deposito_num / tasacion_num) * 100)
        if 1 <= pct <= 50:
            return f"Depósito BOE ({pct}%): {dep_txt}"
    return f"Depósito BOE: {dep_txt}"


def compilar_catalogo_web():
    print("🚀 Iniciando compilación de oportunidades oficiales + dossiers completos para la Web App...")
    oportunidades_finales = []

    # 1. Escaneo NACIONAL INCREMENTAL de Inmuebles del BOE (52 provincias, objetivo 250-500 activos)
    try:
        from src.extractores.boe_inmuebles import buscar_subastas_inmuebles, filtrar_mejores_chollos
        from datetime import timezone
        ids_vistos = set()
        conteo_prov = {}

        # Fase 0: Caché incremental — conservar subastas ya analizadas que siguen ABIERTAS hoy
        # y archivar las recién finalizadas en cerradas_recientes.json (prueba social con datos públicos reales del BOE)
        ahora_iso = (datetime.now() + timedelta(hours=2)).isoformat(timespec="seconds")
        cache_path = BASE_DIR / "docs" / "data" / "oportunidades.json"
        cerradas_path = BASE_DIR / "docs" / "data" / "cerradas_recientes.json"
        cerradas_map = {}
        if cerradas_path.exists():
            try:
                for ce in json.loads(cerradas_path.read_text(encoding="utf-8")):
                    if ce.get("expedienteReal"):
                        cerradas_map[str(ce["expedienteReal"])] = ce
            except Exception:
                pass

        reutilizados = 0
        vehiculos_cache = []
        empleos_cache = []
        ayudas_cache = []
        hoy_ymd = datetime.now().strftime("%Y-%m-%d")
        if cache_path.exists():
            try:
                prev_cat = json.loads(cache_path.read_text(encoding="utf-8"))
                for it in prev_cat:
                    tipo_it = it.get("tipo")
                    exp_id = str(it.get("expedienteReal") or "").strip()
                    if not exp_id:
                        continue
                    if tipo_it == "inmueble":
                        cierre = str(it.get("cierreIso") or "2099-12-31T23:59:59")
                        if exp_id in ids_vistos:
                            continue
                        if cierre > ahora_iso and it.get("derechoTipo") and it.get("subtipo"):
                            ids_vistos.add(exp_id)
                            pslug = it.get("provincia") or "madrid"
                            conteo_prov[pslug] = conteo_prov.get(pslug, 0) + 1
                            oportunidades_finales.append(it)
                            reutilizados += 1
                        elif cierre <= ahora_iso and cierre != "2099-12-31T23:59:59" and int(it.get("ahorroNum") or 0) >= 25:
                            dos = it.get("dossier") or {}
                            cerradas_map[exp_id] = {
                                "expedienteReal": exp_id,
                                "titulo": it.get("titulo", "Inmueble BOE"),
                                "ubicacion": it.get("ubicacion", "España"),
                                "provincia": it.get("provincia", ""),
                                "subtipoLabel": re.sub(r"^[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\s]+", "", str(it.get("subtipoLabel") or "Inmueble")).strip(),
                                "precioMercado": it.get("precioMercado", ""),
                                "precioBoe": it.get("precioBoe", ""),
                                "ahorro": it.get("ahorro", ""),
                                "ahorroNum": int(it.get("ahorroNum") or 0),
                                "cierreIso": cierre,
                                "fechaFin": dos.get("fechaFin") or cierre[:10],
                                "enlaceBoeReal": it.get("enlaceBoeReal") or f"https://subastas.boe.es/detalleSubasta.php?idSub={exp_id}&ver=1",
                            }
                    elif tipo_it == "vehiculo":
                        cierre_v = str(it.get("cierreIso") or "2099-12-31T23:59:59")
                        if cierre_v > ahora_iso:
                            vehiculos_cache.append(it)
                    elif tipo_it == "empleo":
                        lim_iso = str((it.get("dossier") or {}).get("fechaLimiteIso") or "2099-12-31")
                        if lim_iso >= hoy_ymd:
                            empleos_cache.append(it)
                    elif tipo_it == "ayuda":
                        ayudas_cache.append(it)
            except Exception as err_cache:
                print(f"⚠️ No se pudo leer caché incremental previa: {err_cache}")
        print(f"♻️ Fase 0 (Incremental): {reutilizados} inmuebles | {len(vehiculos_cache)} veh. | {len(empleos_cache)} emp. | {len(ayudas_cache)} ayudas en caché | {len(cerradas_map)} cerradas archivadas.")

        def _agregar_inmueble_al_catalogo(item: dict, fallback_cod: str = ""):
            id_sub = item.get("id_subasta", "BOE-INM")
            if id_sub in ids_vistos:
                return False
            ids_vistos.add(id_sub)

            cp_item = item.get("codigo_postal", "")
            prov_slug, prov_bonito, base_lat, base_lng, itp_pct, ccaa_label = resolver_provincia_espana(
                item.get("provincia", ""), cp_item, fallback_cod=fallback_cod
            )
            conteo_prov[prov_slug] = conteo_prov.get(prov_slug, 0) + 1

            ahorro_pct = float(item.get("ahorro_porcentaje") or 0)
            tit = item.get("titulo", f"Inmueble en Subasta Judicial en {prov_bonito}")
            loc = item.get("localidad", prov_bonito)
            desc_inm = item.get("descripcion", "")

            tasacion_num = float(item.get("valor_referencia") or 0)
            salida_num = float(item.get("precio_salida") or 0)
            deposito_num = float(item.get("deposito_num") or 0)

            itp_est = round(salida_num * itp_pct)
            gastos_reg = 450
            coste_total_salida = round(salida_num + itp_est + gastos_reg)
            margen_neto_salida = max(0, round(tasacion_num - coste_total_salida))

            if tasacion_num > 0:
                techo_base = round(tasacion_num * 0.65)
                puja_max_num = max(round(salida_num), techo_base if salida_num < techo_base else round(tasacion_num * 0.78))
            else:
                puja_max_num = round(salida_num)

            from src.extractores.geocoder_es import geocodificar_municipio_es
            lat, lng = geocodificar_municipio_es(
                localidad=loc, provincia=prov_bonito, cp=cp_item,
                fallback_lat=base_lat, fallback_lng=base_lng, permitir_red=True
            )
            subtipo_slug = item.get("subtipo", "vivienda")
            subtipo_label = item.get("subtipo_label", "🏠 Vivienda")
            foto_especifica, badge_visual = asignar_foto_y_badge_inmueble(f"{tit} {desc_inm}", loc, prov_bonito, subtipo_slug)

            derecho_tipo = item.get("derecho_tipo", "verificar_edicto")
            derecho_badge = item.get("derecho_badge", "📋 Verificar Derecho en Edicto")
            cierre_iso = item.get("cierre_iso", "2099-12-31T23:59:59")

            oportunidades_finales.append({
                "id": f"INM-{id_sub}",
                "tipo": "inmueble",
                "subtipo": subtipo_slug,
                "subtipoLabel": subtipo_label,
                "derechoTipo": derecho_tipo,
                "derechoBadge": derecho_badge,
                "regimenLegal": item.get("regimen_legal"),
                "cierreIso": cierre_iso,
                "provincia": prov_slug,
                "titulo": tit,
                "ubicacion": f"{prov_bonito} • {loc}",
                "specs": [
                    etiqueta_deposito_boe(deposito_num, tasacion_num, item.get('deposito', 'Ver BOE')),
                    subtipo_label,
                    item.get("score_badge", "⭐ Auditado BOE"),
                    derecho_badge
                ],
                "precioMercado": item.get("valor_referencia_formato", "Consulte Tasación"),
                "precioBoe": item.get("precio_salida_formato", "0 €"),
                "ahorro": f"-{ahorro_pct:.0f}% DESCUENTO" if ahorro_pct > 0 else "CHOLLO BOE",
                "ahorroNum": int(round(ahorro_pct)),
                "legal": f"{derecho_badge} • Cargas posteriores canceladas Art. 674 LEC",
                "img": foto_especifica,
                "badgeVisual": badge_visual,
                "tag": "SUBASTA JUDICIAL BOE",
                "tagClass": "tag-boe",
                "expedienteReal": id_sub,
                "enlaceBoeReal": item.get("url_oficial", f"https://subastas.boe.es/detalleSubasta.php?idSub={id_sub}&ver=1"),
                "desbloqueado": False,
                "lat": round(lat, 4),
                "lng": round(lng, 4),
                "dossier": {
                    "score": item.get("score_oportunidad", 7.5),
                    "scoreBadge": item.get("score_badge", "⭐ 7.5/10 (Auditado BOE)"),
                    "subtipo": subtipo_slug,
                    "subtipoLabel": subtipo_label,
                    "derechoTipo": derecho_tipo,
                    "derechoBadge": derecho_badge,
                    "viviendaHabitual": item.get("vivienda_habitual", "No consta"),
                    "idufir": item.get("idufir", "No consta"),
                    "inscripcionRegistral": item.get("inscripcion_registral", ""),
                    "anuncioBoe": item.get("anuncio_boe", ""),
                    "superficieM2": item.get("superficie_m2", "No consta en resumen"),
                    "cierreIso": cierre_iso,
                    "direccion": item.get("direccion", f"{loc}, {prov_bonito}"),
                    "localidad": loc,
                    "codigoPostal": cp_item,
                    "referenciaCatastral": item.get("referencia_catastral", "No consta en edicto"),
                    "descripcion": desc_inm,
                    "situacionPosesoria": item.get("situacion_posesoria", "⚪ No especificada en edicto (consultar juzgado)"),
                    "visitable": item.get("visitable", "No consta"),
                    "tasacionNum": round(tasacion_num),
                    "tasacionFmt": item.get("valor_referencia_formato", fmt_eur(tasacion_num)),
                    "salidaNum": round(salida_num),
                    "salidaFmt": item.get("precio_salida_formato", fmt_eur(salida_num)),
                    "depositoNum": round(deposito_num),
                    "depositoFmt": item.get("deposito", fmt_eur(deposito_num)),
                    "ahorroPct": int(round(ahorro_pct)),
                    "itpPct": itp_pct,
                    "ccaaLabel": ccaa_label,
                    "itpEstimadoFmt": fmt_eur(itp_est),
                    "costeTotalSalidaFmt": fmt_eur(coste_total_salida),
                    "margenNetoSalidaFmt": fmt_eur(margen_neto_salida),
                    "pujaMaximaNum": puja_max_num,
                    "pujaMaximaFmt": fmt_eur(puja_max_num),
                    "alquilerEstimadoMes": item.get("alquiler_estimado_mes", 0),
                    "roiAlquiler": item.get("roi_alquiler", 0.0),
                    "cantidadReclamada": item.get("cantidad_reclamada", "Consultar en BOE"),
                    "tramosPujas": item.get("tramos_pujas", "Consultar en BOE"),
                    "tipoSubasta": item.get("tipo_subasta", "Judicial en vía de apremio"),
                    "fechaFin": limpiar_fecha_fin(item.get("fecha_fin", "Consultar en BOE")),
                    "urlMaps": item.get("url_maps", ""),
                    "urlCatastro": item.get("url_catastro") or "",
                    "urlIdealista": item.get("url_idealista", ""),
                    "urlCalendar": item.get("url_calendar", ""),
                    "urlBoe": item.get("url_oficial", f"https://subastas.boe.es/detalleSubasta.php?idSub={id_sub}&ver=1")
                }
            })
            return True

        # Fase A: Barrido nacional amplio (500 IDs en 1 sola consulta, saltando las ya cacheadas)
        cap_total_inm = int(os.getenv("BOE_CAP_INMUEBLES", "650"))
        max_nuevas_fase_a = int(os.getenv("BOE_MAX_NUEVAS", "120"))
        max_seg_fase_a = int(os.getenv("BOE_MAX_SEGUNDOS", "180"))
        faltan_hasta_cap = max(0, cap_total_inm - len(ids_vistos))
        objetivo_a = min(max_nuevas_fase_a, faltan_hasta_cap)

        if objetivo_a > 0:
            print(f"🇪🇸 Fase A: Barrido nacional incremental (objetivo +{objetivo_a} nuevas hasta {cap_total_inm} activas)...")
            ids_nacional = [i for i in buscar_subastas_inmuebles(provincia_cod="", limite=500) if i not in ids_vistos]
            if ids_nacional:
                mejores_nac = filtrar_mejores_chollos(
                    ids_nacional[:max(objetivo_a * 2, 140)],
                    max_resultados=objetivo_a,
                    min_valor=18000.0,
                    min_ahorro=20,
                    max_por_provincia=28,
                    max_segundos=max_seg_fase_a
                )
                for item in mejores_nac:
                    _agregar_inmueble_al_catalogo(item)

        # Fase B: Garantizar cobertura en las 52 provincias de España (priorizando las que tienen 0–1 fichas)
        max_prov_refuerzo = int(os.getenv("BOE_MAX_PROV_REFUERZO", "24"))
        prov_reforzadas = 0
        # Orden: primero grandes capitales, luego el resto de las 52 provincias con menos fichas
        orden_52 = sorted(
            PROVINCIAS_52_CP.keys(),
            key=lambda c: (conteo_prov.get(PROVINCIAS_52_CP[c][0], 0), c)
        )
        for cod_prov in orden_52:
            if len(ids_vistos) >= cap_total_inm or prov_reforzadas >= max_prov_refuerzo:
                break
            slug_p = PROVINCIAS_52_CP[cod_prov][0]
            min_obj = 3 if cod_prov in ("28","08","46","41","29","03","30","50","11","18","48","33","15","07") else 2
            faltan = min_obj - conteo_prov.get(slug_p, 0)
            if faltan <= 0:
                continue
            prov_reforzadas += 1
            try:
                print(f"📡 Refuerzo provincial {PROVINCIAS_52_CP[cod_prov][1]} ({cod_prov}) — faltan {faltan}...")
                ids_p = [i for i in buscar_subastas_inmuebles(provincia_cod=cod_prov, limite=10) if i not in ids_vistos]
                if ids_p:
                    extras = filtrar_mejores_chollos(ids_p[:8], max_resultados=faltan, min_valor=15000.0, min_ahorro=15, max_segundos=18)
                    for item in extras:
                        _agregar_inmueble_al_catalogo(item, fallback_cod=cod_prov)
            except Exception as err:
                print(f"⚠️ Error refuerzo {slug_p}: {err}")

        # Fase C (P1): Refuerzo dedicado de Subastas Agencia Tributaria (AEAT) y Subastas Notariales
        try:
            from src.extractores.subastas_aeat_notarial import extraer_subastas_aeat_y_notariales
            extras_fuentes = extraer_subastas_aeat_y_notariales(ids_vistos, max_aeat=10, max_notarial=6, max_segundos=22)
            for item in extras_fuentes:
                _agregar_inmueble_al_catalogo(item)
        except Exception as err_fuentes:
            print(f"⚠️ Aviso refuerzo AEAT/Notarial: {err_fuentes}")

        print(f"🗺️ Cobertura nacional inmuebles: {len(ids_vistos)} subastas activas en {len(conteo_prov)} provincias de España.")
    except Exception as e:
        print(f"⚠️ Error general en extractor de inmuebles: {e}")

    # 2. Extraer Vehículos Embargados del BOE (Caché incremental hasta 35 activos)
    try:
        from src.extractores.boe_vehiculos import buscar_subastas_vehiculos, filtrar_mejores_vehiculos
        veh_vistos = set()
        veh_finales = []
        for vc in locals().get("vehiculos_cache", []):
            ev = str(vc.get("expedienteReal") or "")
            if ev and ev not in veh_vistos:
                veh_vistos.add(ev)
                veh_finales.append(vc)

        cap_veh = 35
        faltan_veh = max(0, cap_veh - len(veh_finales))
        print(f"🚗 Rastreando vehículos embargados del BOE (caché: {len(veh_finales)}, objetivo nuevos: +{faltan_veh})...")
        if faltan_veh > 0:
            ids_v = [i for i in buscar_subastas_vehiculos(limite=60) if i not in veh_vistos]
            if ids_v:
                mejores_v = filtrar_mejores_vehiculos(ids_v[:45], max_resultados=min(22, faltan_veh))
                for v in mejores_v:
                    id_sub = v.get("id_subasta", "BOE-VEH")
                    if id_sub in veh_vistos:
                        continue
                    veh_vistos.add(id_sub)
                    ahorro_pct = float(v.get("ahorro_porcentaje") or 0)
                    marca = v.get("marca", "Vehículo")
                    modelo = v.get("modelo", "")
                    titulo_veh = f"{marca} {modelo}".strip() or v.get("titulo", "Turismo Embargado")
                    prov_raw = v.get("provincia") or "España"
                    prov_slug = normalizar_slug_provincia(prov_raw)
                    deposito_lugar = v.get("deposito_lugar") or "Depósito judicial"

                    tasacion_num = float(v.get("valor_referencia") or 0)
                    salida_num = float(v.get("precio_salida") or 0)
                    deposito_num = float(v.get("deposito_num") or 0)

                    if tasacion_num > 0:
                        techo_v = round(tasacion_num * 0.62)
                        puja_max_v = max(round(salida_num), techo_v if salida_num < techo_v else round(tasacion_num * 0.75))
                    else:
                        puja_max_v = round(salida_num)
                    coste_est_v = round(salida_num * 1.04 + 250)
                    margen_reventa_v = max(0, round(tasacion_num - coste_est_v))

                    lat, lng = obtener_coordenadas(prov_slug)
                    lat += random.uniform(-0.05, 0.05)
                    lng += random.uniform(-0.05, 0.05)

                    foto_coche, badge_coche = asignar_foto_y_badge_vehiculo(titulo_veh, marca, modelo)
                    m_iso_v = re.search(r"ISO:\s*([0-9T:\-]+)", str(v.get("fecha_fin") or ""))
                    cierre_v_iso = m_iso_v.group(1)[:19] if m_iso_v else (datetime.now() + timedelta(days=14)).isoformat(timespec="seconds")

                    veh_finales.append({
                        "id": f"VEH-{id_sub}",
                        "tipo": "vehiculo",
                        "regimenLegal": v.get("regimen_legal"),
                        "cierreIso": cierre_v_iso,
                        "provincia": prov_slug,
                        "titulo": titulo_veh,
                        "ubicacion": f"{prov_raw.title()} • {deposito_lugar[:36]}",
                        "specs": [
                            etiqueta_deposito_boe(deposito_num, tasacion_num, v.get('deposito', 'Ver BOE')),
                            v.get("score_badge", "⭐ Auditado BOE"),
                            f"Visitable: {v.get('visitable', 'Consultar')}",
                            "Cancelación Precintos DGT"
                        ],
                        "precioMercado": v.get("valor_referencia_formato", "Consulte Valor"),
                        "precioBoe": v.get("precio_salida_formato", "Desde 500 €"),
                        "ahorro": f"-{ahorro_pct:.0f}% DESCUENTO" if ahorro_pct > 0 else "CHOLLO BOE",
                        "ahorroNum": int(round(ahorro_pct)),
                        "legal": "DGT: 0,00 € • Precintos y embargos cancelados por Mandamiento Judicial",
                        "img": foto_coche,
                        "badgeVisual": badge_coche,
                        "tag": "SUBASTA VEHÍCULO BOE",
                        "tagClass": "tag-dgt",
                        "expedienteReal": id_sub,
                        "enlaceBoeReal": v.get("url_oficial", f"https://subastas.boe.es/detalleSubasta.php?idSub={id_sub}&ver=1"),
                        "desbloqueado": False,
                        "lat": round(lat, 4),
                        "lng": round(lng, 4),
                        "dossier": {
                            "score": v.get("score_oportunidad", 7.0),
                            "scoreBadge": v.get("score_badge", "⭐ 7.0/10 (Auditado BOE)"),
                            "marca": marca,
                            "modelo": modelo or "Ver descripción oficial",
                            "matricula": v.get("matricula", "No consta"),
                            "bastidor": v.get("bastidor", "No consta"),
                            "fechaMatriculacion": v.get("fecha_matriculacion", "No consta"),
                            "provincia": prov_raw,
                            "depositoLugar": deposito_lugar,
                            "visitable": v.get("visitable", "Consultar"),
                            "cargas": v.get("cargas", "Sin cargas preferentes conocidas"),
                            "descripcion": v.get("descripcion", ""),
                            "tasacionNum": round(tasacion_num),
                            "tasacionFmt": v.get("valor_referencia_formato", fmt_eur(tasacion_num)),
                            "salidaNum": round(salida_num),
                            "salidaFmt": v.get("precio_salida_formato", fmt_eur(salida_num)),
                            "depositoNum": round(deposito_num),
                            "depositoFmt": v.get("deposito", fmt_eur(deposito_num)),
                            "ahorroPct": int(round(ahorro_pct)),
                            "pujaMaximaNum": puja_max_v,
                            "pujaMaximaFmt": fmt_eur(puja_max_v),
                            "margenReventaFmt": fmt_eur(margen_reventa_v),
                            "cantidadReclamada": v.get("cantidad_reclamada", "Consultar en BOE"),
                            "tramosPujas": v.get("tramos_pujas", "Consultar en BOE"),
                            "fechaFin": limpiar_fecha_fin(v.get("fecha_fin", "Consultar en BOE")),
                            "urlMaps": v.get("url_maps", ""),
                            "urlCochesNet": v.get("url_coches_net", ""),
                            "urlCalendar": v.get("url_calendar", ""),
                            "urlBoe": v.get("url_oficial", f"https://subastas.boe.es/detalleSubasta.php?idSub={id_sub}&ver=1")
                        }
                    })
        oportunidades_finales.extend(veh_finales[:cap_veh])
        print(f"🚗 Vehículos activos finales en catálogo: {min(len(veh_finales), cap_veh)}")
    except Exception as e:
        print(f"⚠️ Error general en extractor de vehículos: {e}")

    # 3. Extraer Empleo Público y Convocatorias de ACCESO LIBRE del BOE (Caché incremental hasta 20 activos)
    empleo_real_count = 0
    try:
        from src.extractores.empleo_oposiciones import obtener_empleo_publico_reciente
        emp_vistos = set()
        emp_finales = []
        for ec in locals().get("empleos_cache", []):
            ee = str(ec.get("expedienteReal") or "")
            if ee and ee not in emp_vistos:
                emp_vistos.add(ee)
                emp_finales.append(ec)
        print(f"💼 Rastreando convocatorias ABIERTAS de Acceso Libre del BOE (caché: {len(emp_finales)})...")
        convs = obtener_empleo_publico_reciente(max_enriquecer=14)

        def _fmt_org_es(texto: str) -> str:
            preps = {"de", "del", "la", "las", "los", "y", "e", "en", "para", "por", "a", "el"}
            palabras = texto.strip().lower().split()
            out = []
            for idx, w in enumerate(palabras):
                out.append(w if (idx > 0 and w in preps) else w.capitalize())
            return " ".join(out) or "Administración del Estado"

        if convs:
            for c in convs[:14]:
                id_conv = c.get("id_convocatoria", "BOE-EMP")
                if id_conv in emp_vistos:
                    continue
                emp_vistos.add(id_conv)
                org_raw = c.get("organismo", "Administración del Estado")
                org_fmt = _fmt_org_es(org_raw)
                tit_full = c.get("titulo", f"Convocatoria de Plazas en {org_fmt}")
                fecha_fmt = formatear_fecha_boe(c.get("fecha_publicacion", ""))
                url_pdf = c.get("url_pdf", f"https://www.boe.es/diario_boe/txt.php?id={id_conv}")
                url_html = c.get("url_html", f"https://www.boe.es/diario_boe/txt.php?id={id_conv}")

                num_plazas = int(c.get("num_plazas") or 0)
                plazas_res = c.get("plazas_resumen") or "Plazas Fijas Acceso Libre"
                perfiles_res = c.get("perfiles_resumen") or ""
                grupo_of = c.get("grupo_oficial") or "Grupo C1 / C2"
                grupo_corto = grupo_of.split("(")[0].strip()
                tit_req = c.get("titulacion_requerida") or "Consultar bases oficiales"
                sal_card = c.get("salario_card") or "+1.850 €/mes"
                sal_det = c.get("salario_detalle") or "1.850 – 2.200 €/mes (14 pagas)"
                sistema = c.get("sistema_selectivo") or "Oposición / Concurso-Oposición"
                tasa_num = float(c.get("tasa_general_num") or 0.0)
                tasa_gen = c.get("tasa_general_fmt") or "Consultar bases"
                tasa_red = c.get("tasa_reducida_fmt") or "50% reducción"
                plazo_dias = int(c.get("plazo_dias_habiles") or 20)
                fecha_lim = c.get("fecha_limite_exacta") or "20 días hábiles"
                fecha_lim_iso = c.get("fecha_limite_iso") or ""
                exencion = c.get("exencion_tasa") or "0,00 € (EXENTO) para demandantes de empleo > 1 mes, discapacidad ≥ 33% o familia numerosa especial."
                url_cal = c.get("url_calendar") or generar_calendar_generico(
                    f"Solicitud Empleo BOE {id_conv}",
                    f"Convocatoria oficial: {org_fmt}\nExpediente: {id_conv}\nTexto BOE: {url_html}",
                    dias_plazo=10
                )

                if num_plazas > 0:
                    titulo_card = f"{num_plazas} Plazas Fijas Acceso Libre · {grupo_corto}"
                    ahorro_tag = f"{num_plazas} PLAZAS"
                else:
                    titulo_card = f"Acceso Libre · {grupo_corto} ({org_fmt[:32]})"
                    ahorro_tag = "+14 PAGAS"

                tit_chip = tit_req.split(",")[0].split("(")[0].strip().rstrip("/ ").strip()[:24].rstrip("/ ").strip()
                if "certificado escolaridad" in tit_req.lower():
                    tit_chip = "Sin carrera / ESO"
                elif "eso" in tit_req.lower() and "fp" in tit_req.lower():
                    tit_chip = "ESO / FP Medio"
                elif "grado universitario" in tit_req.lower():
                    tit_chip = "Grado Univ."
                sis_chip = sistema.split("(")[0].strip()
                tasa_chip = f"Tasa {tasa_gen} (0 € paro)" if tasa_num > 0 else "Exento en paro > 1 mes"

                lat, lng = obtener_coordenadas("madrid")
                lat += random.uniform(-0.03, 0.03)
                lng += random.uniform(-0.03, 0.03)

                emp_finales.append({
                    "id": f"EMP-{id_conv}",
                    "tipo": "empleo",
                    "provincia": "nacional",
                    "titulo": titulo_card,
                    "ubicacion": f"Nacional • {org_fmt[:36]}",
                    "specs": [
                        f"{grupo_corto} · {tit_chip}",
                        f"Límite exacto: {fecha_lim}",
                        tasa_chip,
                        sis_chip
                    ],
                    "precioMercado": "SMI 1.184 €",
                    "precioBoe": sal_card,
                    "ahorro": ahorro_tag,
                    "ahorroNum": 0,
                    "legal": f"Resolución Oficial {id_conv} • Acceso Libre BOE • Cierre {fecha_lim}",
                    "img": "assets/templates/empleo_oficial_estado.jpg",
                    "badgeVisual": "💼 ACCESO LIBRE BOE",
                    "tag": "ACCESO LIBRE BOE",
                    "tagClass": "tag-empleo",
                    "expedienteReal": id_conv,
                    "enlaceBoeReal": url_pdf,
                    "desbloqueado": False,
                    "lat": round(lat, 4),
                    "lng": round(lng, 4),
                    "dossier": {
                        "organismo": org_fmt,
                        "descripcionCompleta": tit_full,
                        "fechaPublicacion": fecha_fmt,
                        "numPlazas": num_plazas,
                        "plazasResumen": plazas_res,
                        "perfilesResumen": perfiles_res,
                        "grupoOficial": grupo_of,
                        "titulacionRequerida": tit_req,
                        "salarioDetalle": sal_det,
                        "sistemaSelectivo": sistema,
                        "tasaGeneralNum": tasa_num,
                        "tasaGeneralFmt": tasa_gen,
                        "tasaReducidaFmt": tasa_red,
                        "plazoDiasHabiles": plazo_dias,
                        "fechaLimiteExacta": fecha_lim,
                        "fechaLimiteIso": fecha_lim_iso,
                        "exencionTasa": exencion,
                        "plazoInfo": f"Fecha límite exacta calculada: {fecha_lim} ({plazo_dias} días hábiles desde {fecha_fmt}, excluyendo fines de semana y festivos nacionales).",
                        "urlHtmlBoe": url_html,
                        "urlPdfOficial": url_pdf,
                        "urlSedeInscripcion": "https://ips.redsara.es/IPSC/secure/buscarConvocatorias",
                        "urlCalendar": url_cal
                    }
                })
        # Empleo público vive ahora en su portal independiente /empleo (docs/data/empleo.json)
        empleo_real_count = 2
        print("💼 Empleo público separado al portal dedicado /empleo (no se mezcla en Subastas).")
    except Exception as e:
        print(f"⚠️ Error rastreando empleo público: {e}")

    # 4. Extraer Licitaciones Públicas ABIERTAS del BOE (Sección V.A)
    try:
        from src.extractores.licitaciones_contratos import obtener_licitaciones_recientes
        print("📑 Rastreando licitaciones públicas abiertas del BOE...")
        lics = obtener_licitaciones_recientes()
        if lics:
            for l in lics[:3]:
                id_lic = l.get("id_licitacion", "BOE-LIC")
                org_lic = l.get("organismo", "Administración Pública")
                tit_full = l.get("titulo", f"Licitación Pública en {org_lic}")
                tit_short = tit_full[:87] + "..." if len(tit_full) > 90 else tit_full
                fecha_fmt = formatear_fecha_boe(l.get("fecha_publicacion", ""))
                url_pdf = l.get("url_pdf", f"https://www.boe.es/diario_boe/txt.php?id={id_lic}")
                url_html = l.get("url_html", f"https://www.boe.es/diario_boe/txt.php?id={id_lic}")

                lat, lng = obtener_coordenadas("madrid")
                lat += random.uniform(-0.04, 0.04)
                lng += random.uniform(-0.04, 0.04)

                oportunidades_finales.append({
                    "id": f"LIC-{id_lic}",
                    "tipo": "licitacion",
                    "provincia": "nacional",
                    "titulo": tit_short,
                    "ubicacion": f"Nacional • {org_lic.title()[:34]}",
                    "specs": [
                        f"Publicado: {fecha_fmt}",
                        "Licitación Abierta BOE",
                        "Cobro Regulado por Ley",
                        "Pliego Oficial PDF"
                    ],
                    "precioMercado": "Concurso Público",
                    "precioBoe": "Pliego BOE",
                    "ahorro": "ABIERTA BOE",
                    "ahorroNum": 0,
                    "legal": f"Expediente Oficial {id_lic} • Contratación del Sector Público",
                    "img": "assets/templates/licitacion_obras_publicas.jpg",
                    "badgeVisual": "📋 CONTRATO PÚBLICO",
                    "tag": "LICITACIÓN BOE",
                    "tagClass": "tag-licit",
                    "expedienteReal": id_lic,
                    "enlaceBoeReal": url_pdf,
                    "desbloqueado": False,
                    "lat": round(lat, 4),
                    "lng": round(lng, 4),
                    "dossier": {
                        "organismo": org_lic,
                        "descripcionCompleta": tit_full,
                        "fechaPublicacion": fecha_fmt,
                        "urlHtmlBoe": url_html,
                        "urlPdfOficial": url_pdf,
                        "urlPlataformaContratacion": "https://contrataciondelestado.es/wps/portal/licitaciones",
                        "urlCalendar": generar_calendar_generico(
                            f"Licitación BOE {id_lic}",
                            f"Órgano de contratación: {org_lic}\nExpediente: {id_lic}\nTexto BOE: {url_html}",
                            dias_plazo=7
                        )
                    }
                })
    except Exception as e:
        print(f"⚠️ Error rastreando licitaciones: {e}")

    # 5. Extraer Ayudas y Subvenciones Reales Competitivas (BDNS + Respaldo Oficial BOE + Caché incremental hasta 18)
    try:
        from src.extractores.ayudas_subvenciones import (
            obtener_convocatorias_recientes,
            filtrar_mejores_ayudas,
            obtener_ayudas_desde_boe,
        )
        ay_vistos = set()
        ay_finales = []
        for ac in locals().get("ayudas_cache", []):
            ea = str(ac.get("expedienteReal") or "")
            if ea and ea not in ay_vistos:
                ay_vistos.add(ea)
                ay_finales.append(ac)

        print(f"💰 Rastreando ayudas y subvenciones competitivas (BDNS / BOE, caché: {len(ay_finales)})...")
        ayudas_raw = obtener_convocatorias_recientes(max_paginas=3)
        ayudas_filtradas = filtrar_mejores_ayudas(ayudas_raw, max_resultados=10) if ayudas_raw else []
        if len(ayudas_filtradas) < 8:
            print("ℹ️ Complementando ayudas con extractos oficiales abiertos del BOE (últimos 12 días)...")
            extras_boe = obtener_ayudas_desde_boe(max_resultados=12 - len(ayudas_filtradas))
            ids_f = set(str(x.get("id_convocatoria") or "") for x in ayudas_filtradas)
            for eb in extras_boe:
                if str(eb.get("id_convocatoria") or "") not in ids_f:
                    ayudas_filtradas.append(eb)
        if ayudas_filtradas:
            for a in ayudas_filtradas:
                num_conv = str(a.get("id_convocatoria") or "BDNS")
                es_boe_directo = num_conv.startswith("BOE-")
                desc_full = a.get("titulo", "Convocatoria oficial de subvención pública")
                desc_short = desc_full[:87] + "..." if len(desc_full) > 90 else desc_full
                org_a = a.get("organismo") or "Estado"
                pres_fmt = a.get("presupuesto_formato", "Subvención")
                ben_str = a.get("beneficiarios") or "Autónomos, Empresas y Particulares"
                fecha_fin = str(a.get("fecha_fin") or "Según bases oficiales")
                url_bdns = a.get("url_oficial_directa") or (
                    f"https://www.boe.es/diario_boe/txt.php?id={num_conv}"
                    if es_boe_directo
                    else f"https://www.infosubvenciones.es/bdnstrans/GE/es/convocatorias/{num_conv}"
                )
                sede = a.get("sede_electronica") or url_bdns
                url_bases = a.get("url_bases") or ""
                exp_code = num_conv if es_boe_directo else f"BDNS-{num_conv}"
                if exp_code in ay_vistos:
                    continue
                ay_vistos.add(exp_code)

                lat, lng = obtener_coordenadas(str(org_a))
                lat += random.uniform(-0.04, 0.04)
                lng += random.uniform(-0.04, 0.04)

                ay_finales.append({
                    "id": f"AYU-{exp_code}",
                    "tipo": "ayuda",
                    "provincia": "nacional",
                    "titulo": desc_short,
                    "ubicacion": f"Oficial • {str(org_a).title()[:34]}",
                    "specs": [
                        f"Partida: {pres_fmt}",
                        "Fondo Perdido / Oficial",
                        f"Plazo: {fecha_fin[:26]}",
                        "Tramitación Sede Oficial"
                    ],
                    "precioMercado": "Crédito Bancario",
                    "precioBoe": pres_fmt,
                    "ahorro": "FONDO PERDIDO",
                    "ahorroNum": 0,
                    "legal": f"Convocatoria Oficial {exp_code} • Extracto Oficial BOE / BDNS",
                    "img": "assets/templates/ayuda_fondos_europeos.jpg",
                    "badgeVisual": "🇪🇺 SUBVENCIÓN OFICIAL",
                    "tag": "SUBVENCIÓN PÚBLICA",
                    "tagClass": "tag-ayuda",
                    "expedienteReal": exp_code,
                    "enlaceBoeReal": url_bdns,
                    "desbloqueado": False,
                    "lat": round(lat, 4),
                    "lng": round(lng, 4),
                    "dossier": {
                        "organismo": str(org_a),
                        "descripcionCompleta": desc_full,
                        "finalidad": a.get("descripcion_finalidad", desc_full),
                        "presupuestoFormato": pres_fmt,
                        "beneficiarios": ben_str,
                        "fechaFin": fecha_fin,
                        "esFondoPerdido": bool(a.get("es_fondo_perdido", True)),
                        "sedeElectronica": sede,
                        "urlBases": url_bases,
                        "urlBdns": url_bdns,
                        "urlCalendar": generar_calendar_generico(
                            f"Subvención {exp_code}",
                            f"Organismo: {org_a}\nExpediente: {exp_code}\nEnlace oficial: {url_bdns}",
                            dias_plazo=10
                        )
                    }
                })
        elif ayudas_raw:
            added_a = 0
            for a in ayudas_raw:
                desc_full = a.get("descripcion", "Convocatoria oficial de subvención pública")
                if "nominativa" in desc_full.lower():
                    continue
                num_conv = str(a.get("numeroConvocatoria") or a.get("id") or "BDNS")
                desc_short = desc_full[:87] + "..." if len(desc_full) > 90 else desc_full
                org_a = a.get("nivel2") or a.get("nivel1") or "Estado"
                url_bdns = f"https://www.infosubvenciones.es/bdnstrans/GE/es/convocatorias/{num_conv}"
                lat, lng = obtener_coordenadas(str(org_a))
                lat += random.uniform(-0.04, 0.04)
                lng += random.uniform(-0.04, 0.04)
                ay_finales.append({
                    "id": f"AYU-BDNS-{num_conv}",
                    "tipo": "ayuda",
                    "provincia": "nacional",
                    "titulo": desc_short,
                    "ubicacion": f"Oficial • {str(org_a).title()[:34]}",
                    "specs": ["Fondo Perdido / Subvención", "Registro Oficial BDNS", "Sin Devolución", "Tramitación Sede"],
                    "precioMercado": "Financiación Bancaria",
                    "precioBoe": "Subvención",
                    "ahorro": "FONDO PERDIDO",
                    "ahorroNum": 0,
                    "legal": f"Convocatoria Oficial BDNS Nº {num_conv} • Base de Datos Nacional de Subvenciones",
                    "img": "assets/templates/ayuda_fondos_europeos.jpg",
                    "badgeVisual": "🇪🇺 SUBVENCIÓN BDNS",
                    "tag": "SUBVENCIÓN PÚBLICA",
                    "tagClass": "tag-ayuda",
                    "expedienteReal": f"BDNS-{num_conv}",
                    "enlaceBoeReal": url_bdns,
                    "desbloqueado": False,
                    "lat": round(lat, 4),
                    "lng": round(lng, 4),
                    "dossier": {
                        "organismo": str(org_a),
                        "descripcionCompleta": desc_full,
                        "finalidad": desc_full,
                        "presupuestoFormato": "Consultar en BDNS",
                        "beneficiarios": "Consultar bases oficiales",
                        "fechaFin": "Según convocatoria oficial",
                        "esFondoPerdido": True,
                        "sedeElectronica": url_bdns,
                        "urlBases": "",
                        "urlBdns": url_bdns,
                        "urlCalendar": generar_calendar_generico(
                            f"Subvención BDNS-{num_conv}",
                            f"Organismo: {org_a}\nFicha BDNS: {url_bdns}",
                            dias_plazo=10
                        )
                    }
                })
                added_a += 1
                if added_a >= 8:
                    break
        oportunidades_finales.extend(ay_finales[:18])
        print(f"💰 Ayudas y subvenciones activas en catálogo: {min(len(ay_finales), 18)}")
    except Exception as e:
        print(f"⚠️ Error rastreando ayudas BDNS: {e}")

    # 6. Oportunidad verificada de respaldo en BOE (ID real verificado HTTP 200)
    chollos_estrella = [
        {
            "id": "EMP-EXTERIORES-01",
            "tipo": "empleo",
            "provincia": "nacional",
            "titulo": "Convocatoria Oficial BOE · Plazas de Personal y Empleo Público",
            "ubicacion": "Nacional / Madrid • Administración General del Estado",
            "specs": ["14 Pagas Oficiales", "Tabla Salarial BOE", "Convocatoria Oficial", "Texto Oficial Verificado"],
            "precioMercado": "SMI 1.134 €",
            "precioBoe": "+2.150 €/mes",
            "ahorro": "+14 PAGAS",
            "ahorroNum": 0,
            "legal": "Resolución Oficial BOE-A-2026-24529 • Boletín Oficial del Estado",
            "img": "assets/templates/empleo_oficial_estado.jpg",
            "badgeVisual": "💼 CONVOCATORIA BOE",
            "tag": "EMPLEO PÚBLICO",
            "tagClass": "tag-empleo",
            "expedienteReal": "BOE-A-2026-24529",
            "enlaceBoeReal": "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-24529",
            "desbloqueado": False,
            "lat": 40.4168,
            "lng": -3.7038,
            "dossier": {
                "organismo": "Administración General del Estado",
                "descripcionCompleta": "Resolución oficial publicada en el Boletín Oficial del Estado (BOE-A-2026-24529) sobre proceso selectivo y plazas de personal público.",
                "fechaPublicacion": "Convocatoria verificada BOE",
                "plazoInfo": "Revisa el plazo exacto y la titulación requerida en el texto oficial del BOE antes de registrar tu solicitud en IPS.",
                "urlHtmlBoe": "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-24529",
                "urlPdfOficial": "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-24529",
                "urlSedeInscripcion": "https://ips.redsara.es/IPSC/secure/buscarConvocatorias",
                "urlCalendar": generar_calendar_generico(
                    "Convocatoria Empleo BOE-A-2026-24529",
                    "Texto oficial BOE: https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-24529",
                    dias_plazo=10
                )
            }
        }
    ]

    if empleo_real_count < 2:
        ids_existentes = set(x["expedienteReal"] for x in oportunidades_finales)
        for c in chollos_estrella:
            if c["expedienteReal"] not in ids_existentes:
                oportunidades_finales.append(c)

    # Rotación diaria automática (Opción A): cada día elige 1 muestra GRATIS distinta por vertical
    # y rota la cabecera del catálogo para que la portada se vea siempre fresca y viva.
    # Filtrar portada principal para que sea 100% Subastas BOE (Inmuebles + Vehículos);
    # Empleo, Licitaciones y Ayudas tienen sus propios portales independientes (/empleo, /licitaciones, /ayudas).
    oportunidades_finales = [it for it in oportunidades_finales if it.get("tipo") in ("inmueble", "vehiculo")]
    import random as _rnd
    dia_seed = datetime.now().date().toordinal()
    orden_verticales = ("inmueble", "vehiculo")
    por_tipo = {t: [] for t in orden_verticales}
    otros = []
    for it in oportunidades_finales:
        it["esGratis"] = False
        it["desbloqueado"] = False
        t = it.get("tipo", "")
        if t in por_tipo:
            por_tipo[t].append(it)
        else:
            otros.append(it)

    gratis_top = []
    elegidos_ids = set()
    for idx_v, t in enumerate(orden_verticales):
        lista_t = por_tipo[t]
        if not lista_t:
            continue
        # Elegir entre los mejores candidatos del vertical rotando por día
        pool = lista_t[: min(25, len(lista_t))]
        elegido = pool[(dia_seed + idx_v * 3) % len(pool)]
        elegido["esGratis"] = True
        elegido["desbloqueado"] = True
        gratis_top.append(elegido)
        elegidos_ids.add(id(elegido))

    resto_cat = [it for it in oportunidades_finales if id(it) not in elegidos_ids]
    # Rotación diaria determinista en el bloque visible superior para variar tarjetas #6-#60 cada día
    rng_dia = _rnd.Random(dia_seed)
    top_n = min(60, len(resto_cat))
    bloque_top = resto_cat[:top_n]
    rng_dia.shuffle(bloque_top)
    resto_cat = bloque_top + resto_cat[top_n:]
    oportunidades_finales = gratis_top + resto_cat

    # Inyectar régimen legal determinista (LO 1/2025 vs Pre-2025 vs AEAT vs Notarial) en todas las fichas
    try:
        from src.extractores.regimen_lec import enriquecer_item_catalogo_regimen
        for it in oportunidades_finales:
            if not isinstance(it.get("regimenLegal"), dict) or not it["regimenLegal"].get("codigo"):
                enriquecer_item_catalogo_regimen(it)
            elif isinstance(it.get("dossier"), dict) and "regimenLegal" not in it["dossier"]:
                it["dossier"]["regimenLegal"] = it["regimenLegal"]
    except Exception as e_reg:
        print(f"⚠️ Aviso inyectando regimenLegal: {e_reg}")

    # Enriquecer con Catastro oficial (Consulta_DNPRC cacheado en Neon) y Costes Ocultos estimados
    try:
        from src.extractores.catastro_client import enriquecer_catalogo_catastro_y_costes
        res_cat = enriquecer_catalogo_catastro_y_costes(oportunidades_finales, max_red=30, max_segundos=25)
        print(f"🏛️ Catastro & Costes Ocultos: {res_cat['enriquecidos_catastro']} fichas con Catastro ({res_cat['consultas_red_catastro']} nuevas red) | {res_cat['enriquecidos_costes']} costes ocultos ({res_cat['duracion_seg']}s)")
    except Exception as e_cat:
        print(f"⚠️ Aviso enriqueciendo Catastro/Costes Ocultos: {e_cat}")

    # Enriquecer con AVM propio (0 €), Índice de Riesgo Posesorio Art. 675 y Ficha Técnico-Fiscal Vehículos
    try:
        from src.extractores.valoracion_y_posesion import enriquecer_catalogo_avm_y_posesion
        res_avm = enriquecer_catalogo_avm_y_posesion(oportunidades_finales)
        print(f"📈 AVM, Posesión y Vehículos: {res_avm['inmuebles_avm_posesion']} inmuebles | {res_avm['vehiculos_fiscal']} vehículos")
    except Exception as e_avm:
        print(f"⚠️ Aviso enriqueciendo AVM/Posesión: {e_avm}")

    print(f"✅ Total de oportunidades listas para la web: {len(oportunidades_finales)} ({len(gratis_top)} muestras gratis arriba)")
    try:
        from src.extractores.geocoder_es import guardar_cache_geo
        guardar_cache_geo()
    except Exception:
        pass

    # Guardar en docs/data/oportunidades.json, data/oportunidades.json y cerradas_recientes.json
    cerradas_ordenadas = sorted(
        list(locals().get("cerradas_map", {}).values()),
        key=lambda x: (str(x.get("cierreIso") or ""), int(x.get("ahorroNum") or 0)),
        reverse=True,
    )[:12]
    for out_dir in [BASE_DIR / "docs" / "data", BASE_DIR / "data"]:
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / "oportunidades.json"
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(oportunidades_finales, f, ensure_ascii=False, indent=2)
        print(f"📁 Catálogo generado con éxito en: {out_file}")
        if cerradas_ordenadas:
            cerr_file = out_dir / "cerradas_recientes.json"
            with open(cerr_file, "w", encoding="utf-8") as fc:
                json.dump(cerradas_ordenadas, fc, ensure_ascii=False, indent=2)
            print(f"🏛️ Histórico de {len(cerradas_ordenadas)} subastas cerradas guardado en: {cerr_file}")

    # Sincronizar solo las primeras 20 fichas inline en index.html (arranque ultra-ligero; el resto carga en <80ms vía oportunidades.json)
    inline_json_str = json.dumps(oportunidades_finales[:20], ensure_ascii=False, indent=8)
    for html_path in [BASE_DIR / "docs" / "index.html", BASE_DIR / "index.html"]:
        if html_path.exists():
            txt = html_path.read_text(encoding="utf-8")
            txt, n_rep = re.subn(
                r"let OPORTUNIDADES\s*=\s*\[.*?\];",
                lambda _: f"let OPORTUNIDADES = {inline_json_str};",
                txt,
                count=1,
                flags=re.S
            )
            if n_rep == 1:
                html_path.write_text(txt, encoding="utf-8")
                print(f"🔄 Sincronizado array inline OPORTUNIDADES en: {html_path.name}")

    # Regenerar automáticamente el Portal de Empleo Público /empleo + subpáginas SEO
    try:
        from src.extractores.generar_portal_empleo import generar_portal_empleo_completo
        generar_portal_empleo_completo(dias_atras=20, max_items=90)
    except Exception as e_emp:
        print(f"⚠️ Aviso generando portal de empleo público: {e_emp}")

    # Regenerar automáticamente los Portales Especializados /licitaciones y /ayudas
    try:
        from src.extractores.generar_portales_especiales import generar_portales_licitaciones_y_ayudas
        generar_portales_licitaciones_y_ayudas()
    except Exception as e_esp:
        print(f"⚠️ Aviso generando portales licitaciones/ayudas: {e_esp}")

    # Capturar cierres históricos del BOE (Observatorio de Adjudicaciones v2) y compilar benchmarks_cierre.json
    try:
        from src.extractores.capturar_cierres_boe import ejecutar_captura_cierres
        ejecutar_captura_cierres(oportunidades_activas=oportunidades_finales, max_lote=25, max_segundos=45)
    except Exception as e_cie:
        print(f"⚠️ Aviso capturando cierres históricos BOE: {e_cie}")

    # Regenerar página pública SEO /observatorio con los cierres acumulados
    try:
        from src.extractores.generar_observatorio_seo import generar_pagina_observatorio
        generar_pagina_observatorio()
    except Exception as e_obs:
        print(f"⚠️ Aviso generando página SEO /observatorio: {e_obs}")

    # Regenerar automáticamente las 52 páginas SEO estáticas /subastas/<provincia> + /subastas + sitemap.xml
    try:
        from src.extractores.generar_seo_provincias import generar_paginas_seo_provincias
        generar_paginas_seo_provincias(oportunidades_finales)
    except Exception as e_seo:
        print(f"⚠️ Aviso generando páginas SEO provinciales: {e_seo}")

    return oportunidades_finales


if __name__ == "__main__":
    compilar_catalogo_web()
