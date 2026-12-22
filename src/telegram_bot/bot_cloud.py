"""
Servicio en la Nube 24/7 para el Bot de Telegram RadarAlertas.
Incluye servidor HTTP para health-checks y compatibilidad con
plataformas PaaS (Render, Koyeb, Railway, Fly.io, etc.).
"""
import os
import json
import html as html_lib
import asyncio
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from aiohttp import web
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ChatMemberHandler,
    ContextTypes,
    filters
)

from src.telegram_bot.database import (
    inicializar_bd,
    obtener_usuarios_para_retargeting,
    marcar_retargeting_enviado,
    activar_suscripcion_vip,
    registrar_pago_stripe,
    obtener_usuarios_para_recordatorio_renovacion,
    marcar_aviso_renovacion_enviado,
    procesar_suscripciones_vencidas,
    registrar_visita_web,
    obtener_metricas_visitas,
    ya_fue_enviada,
    registrar_alerta_enviada,
    crear_o_renovar_cuenta_pro,
    verificar_cuenta_pro,
    guardar_favoritos_cuenta,
    registrar_alerta_web,
    obtener_alerta_web_por_id,
    obtener_alertas_email_activas,
    marcar_alerta_email_enviada,
    desactivar_alerta_web,
    obtener_metricas_embudo_admin
)
from src.telegram_bot.email_alertas import (
    resend_configurado,
    enviar_email_resend,
    filtrar_coincidencias_catalogo,
    render_email_alerta_html,
    validar_token_baja,
    cargar_catalogo_local
)
from src.telegram_bot.bot_alertas import (
    comando_start,
    comando_stats,
    comando_activar_manual,
    comando_invitar,
    comando_auditar,
    comando_web,
    manejar_callback,
    manejar_mensaje_general,
    manejar_chat_member,
    TELEGRAM_TOKEN,
    CANAL_FREE_LINK,
    CANAL_FREE_ID,
    ADMIN_ID,
    CANAL_VIP_ID,
    CANAL_VEHICULOS_ID,
    CANAL_AYUDAS_ID,
    CANAL_LICITACIONES_ID,
    CANAL_EMPLEO_ID
)

load_dotenv()

app_instance = None

async def handle_ping(request):
    """Endpoint de salud para que la nube y UptimeRobot sepan que el servicio está activo."""
    polling_ok = bool(app_instance and getattr(app_instance, "updater", None) and app_instance.updater.running)
    return web.json_response({
        "status": "online",
        "service": "RadarAlertas Telegram Bot 24/7",
        "version": "v4.3-admin-guion-cache",
        "bot": "@RadarAletasSubastas_bot",
        "polling_active": polling_ok,
        "email_resend_ready": resend_configurado()
    })

async def handle_track_visit(request):
    """Registra una visita anónima desde la web."""
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "*"
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors_headers)

    try:
        ref = request.query.get("ref", "directo")
        pagina = request.query.get("p", "/")
        ua = request.headers.get("User-Agent", "desconocido")

        ua_lower = ua.lower()
        if "iphone" in ua_lower or "ipad" in ua_lower:
            disp = "iOS"
        elif "android" in ua_lower:
            disp = "Android"
        elif "mobile" in ua_lower:
            disp = "Móvil"
        else:
            disp = "Escritorio"

        ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote or "anon"
        import hashlib
        ip_hash = hashlib.sha256(ip.encode()).hexdigest()[:16]

        registrar_visita_web(origen=ref, pagina=pagina, dispositivo=disp, user_agent=ua, ip_hash=ip_hash)
    except Exception as e:
        print(f"Error registrando visita: {e}")

    return web.json_response({"ok": True}, headers=cors_headers)

async def handle_stats_api(request):
    """Devuelve métricas resumidas en JSON para monitoreo rápido."""
    v = obtener_metricas_visitas()
    return web.json_response(
        {"ok": True, "visitas": v},
        headers={"Access-Control-Allow-Origin": "*"}
    )


_AUDIT_CACHE = {}
_AUDIT_RATE = {}


def _fmt_eur_api(val: float) -> str:
    return f"{int(round(val or 0)):,} €".replace(",", ".")


def _limpiar_fecha_api(raw: str) -> str:
    import re as _re
    return _re.sub(r"\s*\(ISO:[^)]+\)", "", str(raw or "Consultar en BOE")).strip()


def _itp_ccaa_desde_texto(txt: str, cp: str = ""):
    cp2 = str(cp or "").strip()[:2]
    cp_map = {
        "28": (0.06, "Madrid (6%)"),
        "08": (0.10, "Cataluña (10%)"), "17": (0.10, "Cataluña (10%)"), "25": (0.10, "Cataluña (10%)"), "43": (0.10, "Cataluña (10%)"),
        "46": (0.10, "C. Valenciana (10%)"), "03": (0.10, "C. Valenciana (10%)"), "12": (0.10, "C. Valenciana (10%)"),
        "41": (0.07, "Andalucía (7%)"), "29": (0.07, "Andalucía (7%)"), "11": (0.07, "Andalucía (7%)"), "18": (0.07, "Andalucía (7%)"),
        "14": (0.07, "Andalucía (7%)"), "21": (0.07, "Andalucía (7%)"), "23": (0.07, "Andalucía (7%)"), "04": (0.07, "Andalucía (7%)"),
        "50": (0.08, "Aragón (8%)"), "22": (0.08, "Aragón (8%)"), "44": (0.08, "Aragón (8%)"),
        "48": (0.04, "País Vasco (4%)"), "01": (0.04, "País Vasco (4%)"), "20": (0.04, "País Vasco (4%)"),
        "31": (0.06, "Navarra (6%)"),
        "35": (0.065, "Canarias (6,5%)"), "38": (0.065, "Canarias (6,5%)"),
        "30": (0.08, "Murcia (8%)"),
        "15": (0.08, "Galicia (8%)"), "36": (0.08, "Galicia (8%)"), "27": (0.08, "Galicia (8%)"), "32": (0.08, "Galicia (8%)"),
        "33": (0.08, "Asturias (8%)"),
        "07": (0.08, "Baleares (8%)"),
        "39": (0.09, "Cantabria (9%)"),
        "26": (0.07, "La Rioja (7%)"),
        "06": (0.08, "Extremadura (8%)"), "10": (0.08, "Extremadura (8%)"),
        "02": (0.09, "Castilla-La Mancha (9%)"), "13": (0.09, "Castilla-La Mancha (9%)"), "16": (0.09, "Castilla-La Mancha (9%)"), "19": (0.09, "Castilla-La Mancha (9%)"), "45": (0.09, "Castilla-La Mancha (9%)"),
        "05": (0.08, "Castilla y León (8%)"), "09": (0.08, "Castilla y León (8%)"), "24": (0.08, "Castilla y León (8%)"), "34": (0.08, "Castilla y León (8%)"), "37": (0.08, "Castilla y León (8%)"), "40": (0.08, "Castilla y León (8%)"), "42": (0.08, "Castilla y León (8%)"), "47": (0.08, "Castilla y León (8%)"), "49": (0.08, "Castilla y León (8%)"),
    }
    if cp2 in cp_map:
        return cp_map[cp2]
    t = (txt or "").lower()
    mapa = [
        (("madrid",), (0.06, "Madrid (6%)")),
        (("barcelona", "girona", "tarragona", "lleida", "catalu"), (0.10, "Cataluña (10%)")),
        (("valencia", "alicante", "castell"), (0.10, "C. Valenciana (10%)")),
        (("sevilla", "malaga", "málaga", "cadiz", "cádiz", "granada", "cordoba", "córdoba", "huelva", "jaen", "almeria", "almería"), (0.07, "Andalucía (7%)")),
        (("zaragoza", "huesca", "teruel", "arag"), (0.08, "Aragón (8%)")),
        (("bilbao", "vizcaya", "bizkaia", "alava", "álava", "guip", "gipuzkoa"), (0.04, "País Vasco (4%)")),
        (("navarra", "pamplona"), (0.06, "Navarra (6%)")),
        (("canarias", "tenerife", "las palmas"), (0.065, "Canarias (6,5%)")),
        (("murcia",), (0.08, "Murcia (8%)")),
        (("galicia", "coruña", "pontevedra", "vigo", "lugo", "ourense"), (0.08, "Galicia (8%)")),
        (("asturias", "oviedo", "gijon", "gijón"), (0.08, "Asturias (8%)")),
        (("baleares", "palma", "mallorca", "ibiza"), (0.08, "Baleares (8%)")),
    ]
    for keys, res in mapa:
        if any(k in t for k in keys):
            return res
    return (0.08, "ITP Medio Est. (8%)")


def _auditar_expediente_web_sync(id_sub: str) -> dict:
    """Audita cualquier expediente oficial del BOE en vivo (incluyendo Edicto PDF + Juzgado) y lo devuelve en formato RadarDossier."""
    from src.extractores.boe_inmuebles import obtener_detalle_subasta
    from src.extractores.boe_vehiculos import obtener_detalle_vehiculo
    from src.extractores.boe_pdf_auditor import auditar_documentos_boe

    # 1. Comprobar primero si ya está auditado en nuestro catálogo local y enriquecer con auditoría PDF/Juzgado en vivo
    try:
        cat_path = Path(__file__).resolve().parent.parent.parent / "docs" / "data" / "oportunidades.json"
        if cat_path.exists():
            cat = json.loads(cat_path.read_text(encoding="utf-8"))
            for it in cat:
                if str(it.get("expedienteReal", "")).upper() == id_sub:
                    copia = dict(it)
                    copia["dossier"] = dict(it.get("dossier") or {})
                    copia["esGratis"] = True
                    copia["desbloqueado"] = True
                    try:
                        aud_pdf = auditar_documentos_boe(id_sub, copia["dossier"])
                        copia["dossier"]["auditoriaPdf"] = aud_pdf
                        if aud_pdf.get("idufir") and aud_pdf["idufir"] != "No consta" and (not copia["dossier"].get("idufir") or copia["dossier"].get("idufir") == "No consta"):
                            copia["dossier"]["idufir"] = aud_pdf["idufir"]
                        if aud_pdf.get("superficieM2") and not str(aud_pdf["superficieM2"]).lower().startswith("no consta") and str(copia["dossier"].get("superficieM2") or "").lower().startswith(("no consta", "")):
                            copia["dossier"]["superficieM2"] = aud_pdf["superficieM2"]
                        if aud_pdf.get("derechoTipo") and aud_pdf["derechoTipo"] != "verificar_edicto" and copia["dossier"].get("derechoTipo") in (None, "", "verificar_edicto"):
                            copia["dossier"]["derechoTipo"] = aud_pdf["derechoTipo"]
                            copia["dossier"]["derechoBadge"] = aud_pdf.get("derechoBadge", copia["dossier"].get("derechoBadge", ""))
                    except Exception:
                        pass
                    return {"ok": True, "source": "catalogo", "item": copia}
    except Exception:
        pass

    # 2. Consultar en directo al portal oficial subastas.boe.es
    det_inm = obtener_detalle_subasta(id_sub)
    det_veh = None
    es_vehiculo = False

    if not det_inm or not det_inm.get("direccion") or det_inm.get("direccion") in ("España", "No consta"):
        det_veh = obtener_detalle_vehiculo(id_sub)
        if det_veh and (det_veh.get("matricula") not in (None, "", "No consta") or det_veh.get("marca") not in (None, "", "Vehículo")):
            es_vehiculo = True
        elif det_veh and not det_inm:
            es_vehiculo = True

    if es_vehiculo and det_veh:
        tas_num = float(det_veh.get("valor_referencia") or 0)
        sal_num = float(det_veh.get("precio_salida") or 0)
        dep_num = float(det_veh.get("deposito_num") or (tas_num * 0.05 if tas_num > 0 else 0))
        ahorro_pct = float(det_veh.get("ahorro_porcentaje") or 0)
        marca = det_veh.get("marca") or "Vehículo"
        modelo = det_veh.get("modelo") or ""
        titulo_v = f"{marca} {modelo}".strip() or f"Vehículo BOE {id_sub}"
        prov_raw = det_veh.get("provincia") or "España"
        dep_lugar = det_veh.get("deposito_lugar") or "Depósito judicial"
        if tas_num > 0:
            techo_v = round(tas_num * 0.62)
            puja_max_v = max(round(sal_num), techo_v if sal_num < techo_v else round(tas_num * 0.75))
        else:
            puja_max_v = round(sal_num)
        margen_v = max(0, round(tas_num - (sal_num * 1.04 + 250)))
        url_boe = det_veh.get("url_oficial") or f"https://subastas.boe.es/detalleSubasta.php?idSub={id_sub}&ver=1"

        return {
            "ok": True,
            "source": "boe_live",
            "item": {
                "id": f"AUD-{id_sub}",
                "tipo": "vehiculo",
                "provincia": prov_raw.lower(),
                "titulo": titulo_v,
                "ubicacion": f"{prov_raw.title()} • {dep_lugar[:36]}",
                "precioMercado": det_veh.get("valor_referencia_formato") or _fmt_eur_api(tas_num),
                "precioBoe": det_veh.get("precio_salida_formato") or _fmt_eur_api(sal_num),
                "ahorro": f"-{ahorro_pct:.0f}% DESCUENTO" if ahorro_pct > 0 else "SUBASTA BOE",
                "img": "assets/templates/vehiculo_coche_oficial.jpg",
                "tag": "AUDITORÍA EN VIVO BOE",
                "expedienteReal": id_sub,
                "enlaceBoeReal": url_boe,
                "esGratis": True,
                "desbloqueado": True,
                "dossier": {
                    "score": det_veh.get("score_oportunidad", 7.5),
                    "scoreBadge": det_veh.get("score_badge", "⭐ Auditado en Vivo BOE"),
                    "marca": marca,
                    "modelo": modelo or "Ver descripción oficial",
                    "matricula": det_veh.get("matricula", "No consta"),
                    "bastidor": det_veh.get("bastidor", "No consta"),
                    "fechaMatriculacion": det_veh.get("fecha_matriculacion", "No consta"),
                    "provincia": prov_raw,
                    "depositoLugar": dep_lugar,
                    "visitable": det_veh.get("visitable", "Consultar"),
                    "cargas": det_veh.get("cargas", "Cancelación por Mandamiento Judicial (DGT)"),
                    "descripcion": det_veh.get("descripcion", ""),
                    "tasacionNum": round(tas_num),
                    "tasacionFmt": det_veh.get("valor_referencia_formato") or _fmt_eur_api(tas_num),
                    "salidaNum": round(sal_num),
                    "salidaFmt": det_veh.get("precio_salida_formato") or _fmt_eur_api(sal_num),
                    "depositoNum": round(dep_num),
                    "depositoFmt": det_veh.get("deposito") or _fmt_eur_api(dep_num),
                    "ahorroPct": int(round(ahorro_pct)),
                    "pujaMaximaNum": puja_max_v,
                    "pujaMaximaFmt": _fmt_eur_api(puja_max_v),
                    "margenReventaFmt": _fmt_eur_api(margen_v),
                    "cantidadReclamada": det_veh.get("cantidad_reclamada", "Consultar en BOE"),
                    "tramosPujas": det_veh.get("tramos_pujas", "Consultar en BOE"),
                    "fechaFin": _limpiar_fecha_api(det_veh.get("fecha_fin", "Consultar en BOE")),
                    "urlMaps": det_veh.get("url_maps", ""),
                    "urlCochesNet": det_veh.get("url_coches_net", ""),
                    "urlCalendar": det_veh.get("url_calendar", ""),
                    "urlBoe": url_boe
                }
            }
        }

    if det_inm and (det_inm.get("valor_referencia", 0) > 0 or det_inm.get("precio_salida", 0) > 0 or det_inm.get("direccion")):
        tas_num = float(det_inm.get("valor_referencia") or 0)
        sal_num = float(det_inm.get("precio_salida") or 0)
        dep_num = float(det_inm.get("deposito_num") or (tas_num * 0.05 if tas_num > 0 else 0))
        ahorro_pct = float(det_inm.get("ahorro_porcentaje") or 0)
        loc = det_inm.get("localidad") or "España"
        cp = det_inm.get("codigo_postal") or ""
        dir_txt = det_inm.get("direccion") or loc
        itp_pct, ccaa_label = _itp_ccaa_desde_texto(f"{dir_txt} {loc}", cp=cp)
        itp_est = round(sal_num * itp_pct)
        coste_tot = round(sal_num + itp_est + 450)
        margen_sal = max(0, round(tas_num - coste_tot))
        if tas_num > 0:
            techo = round(tas_num * 0.65)
            puja_max = max(round(sal_num), techo if sal_num < techo else round(tas_num * 0.78))
        else:
            puja_max = round(sal_num)
        url_boe = det_inm.get("url_oficial") or f"https://subastas.boe.es/detalleSubasta.php?idSub={id_sub}&ver=1"

        aud_pdf_live = auditar_documentos_boe(id_sub, det_inm)
        idufir_final = det_inm.get("idufir", "No consta")
        if (not idufir_final or idufir_final == "No consta") and aud_pdf_live.get("idufir") and aud_pdf_live["idufir"] != "No consta":
            idufir_final = aud_pdf_live["idufir"]
        sup_final = det_inm.get("superficie_m2", "No consta en resumen")
        if (not sup_final or sup_final.lower().startswith("no consta")) and aud_pdf_live.get("superficieM2") and not aud_pdf_live["superficieM2"].lower().startswith("no consta"):
            sup_final = aud_pdf_live["superficieM2"]
        der_tipo_final = det_inm.get("derecho_tipo", "verificar_edicto")
        der_badge_final = det_inm.get("derecho_badge", "Verificar Derecho en Edicto")
        if der_tipo_final == "verificar_edicto" and aud_pdf_live.get("derechoTipo") and aud_pdf_live["derechoTipo"] != "verificar_edicto":
            der_tipo_final = aud_pdf_live["derechoTipo"]
            der_badge_final = aud_pdf_live.get("derechoBadge", der_badge_final)

        return {
            "ok": True,
            "source": "boe_live",
            "item": {
                "id": f"AUD-{id_sub}",
                "tipo": "inmueble",
                "provincia": loc.lower(),
                "titulo": f"Inmueble en {loc}" + (f" ({cp})" if cp else ""),
                "ubicacion": f"{loc} • {ccaa_label.split('(')[0].strip()}",
                "precioMercado": det_inm.get("valor_referencia_formato") or _fmt_eur_api(tas_num),
                "precioBoe": det_inm.get("precio_salida_formato") or _fmt_eur_api(sal_num),
                "ahorro": f"-{ahorro_pct:.0f}% DESCUENTO" if ahorro_pct > 0 else "SUBASTA BOE",
                "img": "assets/templates/fachada_edificio.jpg",
                "tag": "AUDITORÍA EN VIVO BOE",
                "expedienteReal": id_sub,
                "enlaceBoeReal": url_boe,
                "esGratis": True,
                "desbloqueado": True,
                "regimenLegal": det_inm.get("regimen_legal"),
                "dossier": {
                    "regimenLegal": det_inm.get("regimen_legal"),
                    "catastro": det_inm.get("catastro"),
                    "costesOcultosEst": det_inm.get("costes_ocultos_est"),
                    "score": det_inm.get("score_oportunidad", 7.8),
                    "scoreBadge": det_inm.get("score_badge", "Auditado en Vivo BOE"),
                    "direccion": dir_txt,
                    "localidad": loc,
                    "codigoPostal": cp,
                    "referenciaCatastral": det_inm.get("referencia_catastral", "No consta en edicto"),
                    "descripcion": det_inm.get("descripcion", ""),
                    "situacionPosesoria": det_inm.get("situacion_posesoria", "No especificada en edicto (consultar juzgado)"),
                    "visitable": det_inm.get("visitable", "No consta"),
                    "tasacionNum": round(tas_num),
                    "tasacionFmt": det_inm.get("valor_referencia_formato") or _fmt_eur_api(tas_num),
                    "salidaNum": round(sal_num),
                    "salidaFmt": det_inm.get("precio_salida_formato") or _fmt_eur_api(sal_num),
                    "depositoNum": round(dep_num),
                    "depositoFmt": det_inm.get("deposito") or _fmt_eur_api(dep_num),
                    "ahorroPct": int(round(ahorro_pct)),
                    "itpPct": itp_pct,
                    "ccaaLabel": ccaa_label,
                    "itpEstimadoFmt": _fmt_eur_api(itp_est),
                    "costeTotalSalidaFmt": _fmt_eur_api(coste_tot),
                    "margenNetoSalidaFmt": _fmt_eur_api(margen_sal),
                    "pujaMaximaNum": puja_max,
                    "pujaMaximaFmt": _fmt_eur_api(puja_max),
                    "alquilerEstimadoMes": det_inm.get("alquiler_estimado_mes", 0),
                    "roiAlquiler": det_inm.get("roi_alquiler", 0.0),
                    "cantidadReclamada": det_inm.get("cantidad_reclamada", "Consultar en BOE"),
                    "tramosPujas": det_inm.get("tramos_pujas", "Consultar en BOE"),
                    "tipoSubasta": det_inm.get("tipo_subasta", "Subasta Oficial BOE"),
                    "fechaFin": _limpiar_fecha_api(det_inm.get("fecha_fin", "Consultar en BOE")),
                    "urlMaps": det_inm.get("url_maps", ""),
                    "urlCatastro": det_inm.get("url_catastro") or "",
                    "urlIdealista": det_inm.get("url_idealista", ""),
                    "urlCalendar": det_inm.get("url_calendar", ""),
                    "urlBoe": url_boe,
                    "derechoTipo": der_tipo_final,
                    "derechoBadge": der_badge_final,
                    "subtipo": det_inm.get("subtipo", "vivienda"),
                    "subtipoLabel": det_inm.get("subtipo_label", "Vivienda"),
                    "viviendaHabitual": det_inm.get("vivienda_habitual", "No consta"),
                    "idufir": idufir_final,
                    "superficieM2": sup_final,
                    "auditoriaPdf": aud_pdf_live
                }
            }
        }

    return {
        "ok": False,
        "error": f"No encontramos datos públicos activos para {id_sub} en subastas.boe.es. Revisa el código (ej. SUB-JA-2026-263766) o comprueba si la subasta ya concluyó."
    }


async def handle_auditar_api(request):
    """Endpoint público con caché y rate-limit para auditar cualquier código SUB-... del BOE desde la web."""
    import re as _re
    import time as _time
    import hashlib as _hashlib

    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Access-Control-Allow-Headers": "*"
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors_headers)

    raw_id = (request.query.get("id") or "").strip().upper()
    m = _re.search(r"SUB[-_][A-Z]{2}[-_]\d{4}[-_][A-Z0-9]{4,20}", raw_id)
    if not m:
        return web.json_response(
            {"ok": False, "error": "Formato no válido. Pega un código oficial del BOE como SUB-JA-2026-263766 o SUB-AT-2026-26R2886002056."},
            headers=cors_headers
        )
    id_sub = _re.sub(r"[-_]+", "-", m.group(0))

    now = _time.time()
    cached = _AUDIT_CACHE.get(id_sub)
    if cached and (now - cached[0]) < 900:
        return web.json_response(cached[1], headers=cors_headers)

    # Rate limit suave por IP (15 auditorías por hora para evitar abuso)
    ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote or "anon"
    ip_h = _hashlib.sha256(ip.encode()).hexdigest()[:12]
    hist = [ts for ts in _AUDIT_RATE.get(ip_h, []) if now - ts < 3600]
    if len(hist) >= 15:
        return web.json_response(
            {"ok": False, "error": "Has alcanzado el límite de 15 auditorías en vivo por hora. Vuelve en unos minutos o usa el catálogo diario."},
            status=429,
            headers=cors_headers
        )
    hist.append(now)
    _AUDIT_RATE[ip_h] = hist

    try:
        res = await asyncio.to_thread(_auditar_expediente_web_sync, id_sub)
        if res.get("ok"):
            if len(_AUDIT_CACHE) > 120:
                _AUDIT_CACHE.clear()
            _AUDIT_CACHE[id_sub] = (now, res)
        return web.json_response(res, headers=cors_headers)
    except Exception as e:
        print(f"Error en /api/auditar {id_sub}: {e}")
        return web.json_response(
            {"ok": False, "error": "El portal subastas.boe.es tardó demasiado en responder. Inténtalo de nuevo en unos segundos."},
            headers=cors_headers
        )

async def handle_auth_verificar(request):
    """Valida acceso PRO multi-dispositivo por email de compra en Stripe o código PRO-XXXX-YYYY."""
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type"
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors_headers)
    try:
        body = await request.json()
    except Exception:
        body = {}
    email = str(body.get("email") or "").strip()
    codigo = str(body.get("codigo") or "").strip()
    if not email and not codigo:
        return web.json_response({"ok": False, "error": "Introduce tu email de compra en Stripe o tu código PRO."}, headers=cors_headers)
    try:
        cuenta = await asyncio.to_thread(verificar_cuenta_pro, email, codigo)
    except Exception as e:
        print(f"Error en /api/auth/verificar: {e}")
        return web.json_response({"ok": False, "pro": False, "error": "Error temporal comprobando tu suscripción. Reintenta en unos segundos."}, headers=cors_headers)
    if cuenta:
        return web.json_response({"ok": True, "pro": True, **cuenta}, headers=cors_headers)
    return web.json_response(
        {"ok": False, "pro": False, "error": "No encontramos una suscripción PRO activa con esos datos. Usa el mismo email con el que pagaste en Stripe o escribe a @RadarAletasSubastas_bot."},
        headers=cors_headers
    )


async def handle_favoritos_api(request):
    """Sincroniza favoritos en la nube para usuarios PRO."""
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type"
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors_headers)
    try:
        body = await request.json()
    except Exception:
        body = {}
    email = str(body.get("email") or "").strip().lower()
    favs = body.get("favoritos")
    if email and isinstance(favs, list):
        try:
            saved = await asyncio.to_thread(guardar_favoritos_cuenta, email, favs)
            return web.json_response({"ok": True, "favoritos": saved}, headers=cors_headers)
        except Exception as e:
            print(f"Error en /api/favoritos: {e}")
            return web.json_response({"ok": False}, headers=cors_headers)
    return web.json_response({"ok": False}, headers=cors_headers)


async def handle_alertas_web_api(request):
    """Guarda una alerta personalizada por provincia y presupuesto desde la web y genera enlace directo al bot."""
    global app_instance
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type"
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors_headers)
    try:
        body = await request.json()
    except Exception:
        body = {}
    destino = str(body.get("destino") or "").strip()
    canal = str(body.get("canal") or "telegram").strip()
    provincia = str(body.get("provincia") or "todas").strip().lower()
    tipo = str(body.get("tipo") or "all").strip().lower()
    try:
        presupuesto_max = int(float(body.get("presupuesto_max") or 0))
    except Exception:
        presupuesto_max = 0

    alerta_id = await asyncio.to_thread(registrar_alerta_web, destino or "telegram_directo", canal, provincia, tipo, presupuesto_max)

    # Contar cuántas oportunidades activas hoy ya encajan
    cat = cargar_catalogo_local()
    matches = filtrar_coincidencias_catalogo(cat, provincia=provincia, tipo=tipo, presupuesto_max=presupuesto_max, max_items=6)
    coincidencias = 0
    for it in cat:
        ok_p = (provincia in ("", "todas", "all")) or (str(it.get("provincia", "")).lower() == provincia)
        ok_t = (tipo in ("", "all", "todo")) or (it.get("tipo") == tipo)
        sal = float((it.get("dossier") or {}).get("salidaNum") or 0)
        ok_pr = (presupuesto_max <= 0) or (sal <= presupuesto_max)
        if ok_p and ok_t and ok_pr:
            coincidencias += 1

    # Enviar email de confirmación instantánea si indicó correo válido y Resend está activo
    email_enviado = False
    es_email = bool(destino and "@" in destino and "." in destino.split("@")[-1])
    if es_email and resend_configurado():
        try:
            prov_lbl = "Toda España" if provincia in ("", "todas", "all") else provincia.replace("-", " ").title()
            html_mail = render_email_alerta_html(
                alerta_id=alerta_id,
                email=destino,
                provincia=provincia,
                tipo=tipo,
                presupuesto_max=presupuesto_max,
                items=matches,
                es_confirmacion=True,
            )
            res_mail = await asyncio.to_thread(
                enviar_email_resend,
                destino,
                f"✅ Alerta BOE activada en {prov_lbl} ({coincidencias} activas hoy) — RadarAlertas",
                html_mail,
            )
            email_enviado = bool(res_mail.get("ok"))
        except Exception as e:
            print(f"Error enviando confirmación email Resend: {e}")

    import re as _re
    prov_slug_safe = _re.sub(r"[^a-z0-9\-]", "", provincia) or "todas"
    deep_link = f"https://t.me/RadarAletasSubastas_bot?start=alerta_{prov_slug_safe}_{presupuesto_max}"

    if ADMIN_ID and app_instance:
        try:
            pres_txt = f"≤ {presupuesto_max:,} €".replace(",", ".") if presupuesto_max > 0 else "Sin límite"
            await app_instance.bot.send_message(
                chat_id=int(ADMIN_ID),
                text=(
                    f"🔔 *NUEVA ALERTA PERSONALIZADA WEB (#{alerta_id})*\n"
                    f"📍 Provincia: `{provincia}` | Tipo: `{tipo}`\n"
                    f"💶 Presupuesto: `{pres_txt}`\n"
                    f"📩 Contacto: `{destino or 'Bot Telegram'}` ({canal}) | Email enviado: `{'Sí' if email_enviado else 'No'}`"
                ),
                parse_mode="Markdown"
            )
        except Exception:
            pass

    return web.json_response(
        {
            "ok": True,
            "alerta_id": alerta_id,
            "coincidencias_hoy": coincidencias,
            "telegram_link": deep_link,
            "email_enviado": email_enviado,
            "email_registrado": es_email,
            "resend_activo": resend_configurado()
        },
        headers=cors_headers
    )


async def handle_alertas_baja(request):
    """Baja RGPD en 1 clic desde los emails diarios de RadarAlertas."""
    try:
        alerta_id = int(request.query.get("id", "0"))
    except Exception:
        alerta_id = 0
    token = (request.query.get("token") or "").strip()
    alerta = await asyncio.to_thread(obtener_alerta_web_por_id, alerta_id) if alerta_id > 0 else None
    ok = False
    if alerta and validar_token_baja(alerta_id, alerta.get("destino", ""), token):
        ok = await asyncio.to_thread(desactivar_alerta_web, alerta_id)
    html_page = f"""<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
    <title>Baja de Alertas | RadarAlertas</title></head>
    <body style="margin:0;padding:40px 18px;background:#060913;color:#f8fafc;font-family:Inter,sans-serif;text-align:center;">
      <div style="max-width:480px;margin:40px auto;background:#0f172a;border:1px solid #1e293b;border-radius:16px;padding:28px;">
        <div style="font-size:36px;margin-bottom:10px;">{'✅' if ok else 'ℹ️'}</div>
        <h1 style="font-size:20px;margin:0 0 10px;">{'Alerta cancelada correctamente' if ok else 'Enlace de baja ya usado o no válido'}</h1>
        <p style="font-size:14px;color:#94a3b8;margin-bottom:20px;">
          {'No volverás a recibir correos automáticos de esta alerta. Tus datos quedan desactivados conforme al RGPD.' if ok else 'Esta alerta ya estaba desactivada o el enlace ha caducado.'}
        </p>
        <a href="https://radaralertas.com/" style="display:inline-block;padding:10px 18px;background:#2563eb;color:#fff;text-decoration:none;border-radius:10px;font-weight:700;font-size:13.5px;">← Volver a RadarAlertas</a>
      </div>
    </body></html>"""
    return web.Response(text=html_page, content_type="text/html", charset="utf-8")


async def handle_landing_page(request):
    """Sirve la Landing Page oficial en la raíz del servidor."""
    ruta_html = Path(__file__).resolve().parent.parent.parent / "docs" / "index.html"
    if not ruta_html.exists():
        ruta_html = Path(__file__).resolve().parent.parent.parent / "index.html"
    if ruta_html.exists():
        return web.Response(text=ruta_html.read_text(encoding="utf-8"), content_type="text/html")
    return web.json_response({"status": "online", "service": "RadarAlertas Landing"})

_PRECIOS_AUDIT_V2 = {
    "audit_single": {
        "nombre": "Desbloqueo Expediente BOE + Dossier PDF",
        "cents": 100,
        "mode": "payment",
        "interval": None,
        "env_price": "STRIPE_PRICE_AUDIT_SINGLE",
        "fallback_url": "https://buy.stripe.com/14A28sfb0cbNb8P6QJcQU07",
    },
    "pro_mensual": {
        "nombre": "Plan PRO Ilimitado RadarAlertas (9,90 €/mes)",
        "cents": 990,
        "mode": "subscription",
        "interval": "month",
        "env_price": "STRIPE_PRICE_PRO_MONTHLY",
        "fallback_url": "https://buy.stripe.com/14A4gAaUKcbNdgXfnfcQU05",
    },
    "pro_anual": {
        "nombre": "Plan PRO Anual RadarAlertas (69 €/año)",
        "cents": 6900,
        "mode": "subscription",
        "interval": "year",
        "env_price": "STRIPE_PRICE_PRO_ANNUAL",
        "fallback_url": "https://buy.stripe.com/dRm14oe6WcbN90HejbcQU06",
    },
}


def _crear_stripe_checkout_sync(producto: str, id_subasta: str, email: str) -> dict:
    """Crea una Stripe Checkout Session dinámica vía API REST de Stripe (sin dependencias extra)."""
    import urllib.parse as _up
    import urllib.request as _ur
    import base64 as _b64

    cfg = _PRECIOS_AUDIT_V2.get(producto) or _PRECIOS_AUDIT_V2["audit_single"]
    sk = (os.getenv("STRIPE_SECRET_KEY") or "").strip()
    if not sk:
        return {"ok": False, "fallback_url": cfg["fallback_url"], "motivo": "sin_stripe_secret_key"}

    price_id = (os.getenv(cfg["env_price"]) or "").strip()
    id_enc = _up.quote_plus(id_subasta or "")
    success_url = (
        f"https://radaralertas.com/analizar?id={id_enc}&session_id={{CHECKOUT_SESSION_ID}}"
        if id_subasta
        else "https://radaralertas.com/analizar?session_id={CHECKOUT_SESSION_ID}"
    )
    cancel_url = f"https://radaralertas.com/analizar?id={id_enc}" if id_subasta else "https://radaralertas.com/"

    form = {
        "mode": cfg["mode"],
        "success_url": success_url,
        "cancel_url": cancel_url,
        "metadata[tipo]": producto,
        "metadata[id_subasta]": id_subasta,
        "metadata[email]": email,
    }
    if email and "@" in email:
        form["customer_email"] = email
    if price_id:
        form["line_items[0][price]"] = price_id
        form["line_items[0][quantity]"] = "1"
    else:
        form["line_items[0][price_data][currency]"] = "eur"
        form["line_items[0][price_data][unit_amount]"] = str(cfg["cents"])
        form["line_items[0][price_data][product_data][name]"] = (
            f"{cfg['nombre']} ({id_subasta})" if (producto == "audit_single" and id_subasta) else cfg["nombre"]
        )
        if cfg["mode"] == "subscription":
            form["line_items[0][price_data][recurring][interval]"] = cfg.get("interval") or "month"
        form["line_items[0][quantity]"] = "1"

    auth = _b64.b64encode(f"{sk}:".encode()).decode()
    req = _ur.Request(
        "https://api.stripe.com/v1/checkout/sessions",
        data=_up.urlencode(form).encode("utf-8"),
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with _ur.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("url"):
                return {"ok": True, "url": data["url"], "session_id": data.get("id", "")}
    except Exception as e:
        print(f"⚠️ Error creando Stripe Checkout Session ({producto}): {e}")
    return {"ok": False, "fallback_url": cfg["fallback_url"], "motivo": "stripe_api_error"}


async def handle_checkout_auditoria_api(request):
    """POST /api/checkout/auditoria — Crea Checkout Stripe para 3,90 € / Pack 5 12,90 € / PRO 14,90 €."""
    cors = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    producto = str(body.get("producto") or "audit_single").strip().lower()
    if producto not in _PRECIOS_AUDIT_V2:
        producto = "audit_single"
    id_sub = str(body.get("id_subasta") or "").strip().upper()[:40]
    email = str(body.get("email") or "").strip().lower()[:120]
    res = await asyncio.to_thread(_crear_stripe_checkout_sync, producto, id_sub, email)
    return web.json_response(res, headers=cors)


async def handle_promo_fundador_api(request):
    """GET /api/promo/fundador — Devuelve en tiempo real cuántas plazas quedan de las 45 de 1 año PRO gratis."""
    from src.telegram_bot.database import obtener_estado_promo_fundador

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    estado = await asyncio.to_thread(obtener_estado_promo_fundador)
    return web.json_response(estado, headers=cors)


async def handle_trial_solicitar_api(request):
    """POST /api/trial/solicitar — Envía código OTP de 6 dígitos por email (Resend) para activar 1 año PRO gratis (ronda 45 plazas) o 3 desbloqueos."""
    import secrets as _sec
    import hashlib as _hl
    from src.telegram_bot.database import iniciar_trial_verificacion, obtener_estado_promo_fundador

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    email = str(body.get("email") or "").strip().lower()
    ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote or "anon"
    ip_h = _hl.sha256(f"RADAR_TRIAL_IP:{ip}".encode()).hexdigest()[:32]
    codigo = f"{_sec.randbelow(900000) + 100000}"

    res = await asyncio.to_thread(iniciar_trial_verificacion, email, codigo, ip_h)
    if not res.get("ok"):
        return web.json_response(res, status=400, headers=cors)

    if not resend_configurado():
        return web.json_response({"ok": False, "error": "Servicio de verificación por correo temporalmente no disponible."}, status=503, headers=cors)

    promo = await asyncio.to_thread(obtener_estado_promo_fundador)
    es_promo = bool(promo.get("activa"))
    texto_beneficio = (
        "tu plaza de <strong>1 año de Plan PRO 100% GRATIS</strong> (sin tarjeta)"
        if es_promo
        else "tus <strong>3 desbloqueos gratuitos de prueba</strong>"
    )
    asunto = (
        f"🔑 Tu código ({codigo}) para activar 1 año PRO GRATIS en RadarAlertas"
        if es_promo
        else f"🔑 Tu código ({codigo}) para 3 desbloqueos gratis en RadarAlertas"
    )
    cuerpo = (
        "<div style='font-family:Inter,Arial,sans-serif;max-width:480px;margin:0 auto;padding:24px;border:1px solid #E2E8F0;border-radius:12px;'>"
        "<h2 style='margin:0 0 8px;color:#0F172A;'>Tu código de RadarAlertas</h2>"
        f"<p style='color:#475569;font-size:14px;'>Introduce este código en la web para activar {texto_beneficio}:</p>"
        f"<div style='font-size:32px;font-weight:800;letter-spacing:6px;text-align:center;padding:16px;background:#EFF6FF;color:#1D4ED8;border-radius:10px;margin:16px 0;'>{codigo}</div>"
        "<p style='font-size:12px;color:#64748B;'>Caduca en 15 minutos. Si no has solicitado este código, puedes ignorar este correo.</p>"
        "</div>"
    )
    ok_envio = await asyncio.to_thread(enviar_email_resend, email, asunto, cuerpo)
    if not ok_envio:
        return web.json_response({"ok": False, "error": "No se pudo enviar el correo de verificación. Revisa la dirección."}, status=502, headers=cors)
    return web.json_response({"ok": True, "mensaje": "Te hemos enviado un código de 6 dígitos a tu correo."}, headers=cors)


async def handle_trial_verificar_api(request):
    """POST /api/trial/verificar — Valida el OTP de 6 dígitos y activa 1 año PRO gratis (si quedan plazas) o 3 desbloqueos."""
    global app_instance
    from src.telegram_bot.database import confirmar_trial_verificacion

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    email = str(body.get("email") or "").strip().lower()
    codigo = str(body.get("codigo") or "").strip()
    res = await asyncio.to_thread(confirmar_trial_verificacion, email, codigo, 3)
    if res.get("ok") and res.get("promo_fundador_1_ano") and app_instance and ADMIN_CHAT_ID:
        try:
            rest = res.get("plazas_restantes", 0)
            await app_instance.bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=(
                    f"🎉 <b>¡NUEVA PLAZA FUNDADOR (1 AÑO PRO GRATIS)!</b>\n"
                    f"📧 Email: <code>{email}</code>\n"
                    f"🔑 Código: <code>{res.get('access_code', '')}</code>\n"
                    f"🎟️ Plazas restantes: <b>{rest}</b>"
                ),
                parse_mode="HTML",
            )
        except Exception:
            pass
    return web.json_response(res, status=200 if res.get("ok") else 400, headers=cors)


async def handle_watchlist_api(request):
    """POST /api/watchlist — Guarda un expediente en vigilancia (aviso por email 24h antes del cierre)."""
    from src.telegram_bot.database import registrar_watchlist_subasta

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    email = str(body.get("email") or "").strip().lower()
    id_sub = str(body.get("id_subasta") or "").strip().upper()
    titulo = str(body.get("titulo") or "")[:180]
    cierre_iso = str(body.get("cierre_iso") or "")[:32]
    res = await asyncio.to_thread(registrar_watchlist_subasta, email, id_sub, titulo, cierre_iso)
    return web.json_response(res, status=200 if res.get("ok") else 400, headers=cors)


async def handle_lead_b2b_api(request):
    """POST /api/lead-b2b — Capta leads cualificados (abogado, financiación, posesión) y avisa por Telegram al admin."""
    global app_instance
    from src.telegram_bot.database import registrar_lead_b2b

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    email = str(body.get("email") or "").strip().lower()
    servicio = str(body.get("servicio") or "abogado").strip().lower()
    telefono = str(body.get("telefono") or "").strip()
    nombre = str(body.get("nombre") or "").strip()
    id_sub = str(body.get("id_subasta") or "").strip().upper()
    provincia = str(body.get("provincia") or "").strip()
    valor = float(body.get("valor_subasta") or 0)
    notas = str(body.get("notas") or "").strip()

    if not email or "@" not in email:
        return web.json_response({"ok": False, "error": "Introduce un email válido."}, status=400, headers=cors)

    lead_id = await asyncio.to_thread(
        registrar_lead_b2b, email, servicio, telefono, nombre, id_sub, provincia, valor, notas
    )
    if ADMIN_ID and app_instance and lead_id:
        etiquetas = {"abogado": "⚖️ Abogado Subastas", "financiacion": "🏦 Financiación / Broker", "posesion": "🔑 Gestión Posesión / Ocupación"}
        aviso = (
            "🤝 *¡NUEVO LEAD B2B CUALIFICADO!* 🤝\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"📌 *Servicio:* {etiquetas.get(servicio, servicio)}\n"
            f"🏛️ *Expediente:* `{id_sub or 'General'}` ({provincia or 'España'})\n"
            f"💶 *Valor subasta:* {valor:,.0f} €\n"
            f"📧 *Email:* {email}\n"
            f"📱 *Tel:* {telefono or 'No indicado'}\n"
            f"📝 *Notas:* {notas or '—'}\n"
            f"🆔 *Lead ID:* `#{lead_id}`"
        )
        try:
            await app_instance.bot.send_message(chat_id=int(ADMIN_ID), text=aviso, parse_mode="Markdown")
        except Exception:
            pass
    return web.json_response({"ok": True, "lead_id": lead_id, "mensaje": "Solicitud recibida. Un especialista te contactará en menos de 24h laborables."}, headers=cors)


async def tarea_watchlist_24h():
    """Comprueba cada hora los expedientes en watchlist que cierran en <28h y envía recordatorio por email."""
    from src.telegram_bot.database import obtener_watchlist_pendientes_24h, marcar_watchlist_notificado

    while True:
        try:
            if resend_configurado():
                pendientes = await asyncio.to_thread(obtener_watchlist_pendientes_24h)
                for w in pendientes:
                    sid = w["id_subasta"]
                    cuerpo = (
                        f"<h2>⏰ Tu subasta vigilada cierra en menos de 24 horas</h2>"
                        f"<p><strong>Expediente:</strong> {sid} — {w.get('titulo') or ''}</p>"
                        f"<p><strong>Fecha de cierre:</strong> {str(w.get('cierre_iso') or '')[:16].replace('T', ' ')}</p>"
                        f"<p><a href='https://radaralertas.com/analizar?id={sid}' style='display:inline-block;padding:11px 18px;background:#1D4ED8;color:#fff;border-radius:8px;text-decoration:none;font-weight:700;'>Revisar Dossier y Puja Máxima →</a></p>"
                    )
                    ok = await asyncio.to_thread(
                        enviar_email_resend,
                        w["email"],
                        f"⏰ Aviso 24h: cierra la subasta {sid} en el BOE",
                        cuerpo,
                    )
                    if ok:
                        await asyncio.to_thread(marcar_watchlist_notificado, w["id"])
        except Exception as e:
            print(f"⚠️ Error en tarea_watchlist_24h: {e}")
        await asyncio.sleep(3600)


async def handle_radar_campo_api(request):
    """GET/POST /api/radar-campo — Notas colaborativas de campo (+1 crédito gratis al aportar)."""
    from src.telegram_bot.database import obtener_notas_radar_campo, registrar_nota_radar_campo

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    if request.method == "GET":
        sid = (request.query.get("id") or "").strip().upper()
        notas = await asyncio.to_thread(obtener_notas_radar_campo, sid)
        return web.json_response({"ok": True, "id_subasta": sid, "notas": notas}, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    res = await asyncio.to_thread(
        registrar_nota_radar_campo,
        str(body.get("id_subasta") or ""),
        str(body.get("email") or ""),
        str(body.get("comentario") or ""),
        str(body.get("estado_fachada") or ""),
        str(body.get("ocupacion_observada") or ""),
    )
    return web.json_response(res, status=200 if res.get("ok") else 400, headers=cors)


async def handle_cesiones_api(request):
    """GET/POST /api/cesiones — Tablón de Cesiones de Remate (Art. 647.3 LEC)."""
    global app_instance
    from src.telegram_bot.database import listar_cesiones_remate, publicar_cesion_remate

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    if request.method == "GET":
        items = await asyncio.to_thread(listar_cesiones_remate, 30)
        return web.json_response({"ok": True, "cesiones": items}, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    cid = await asyncio.to_thread(
        publicar_cesion_remate,
        str(body.get("id_subasta") or ""),
        str(body.get("provincia") or "España"),
        str(body.get("titulo") or ""),
        float(body.get("precio_cesion") or 0),
        str(body.get("email") or ""),
        float(body.get("valor_mercado") or 0),
        str(body.get("telefono") or ""),
        str(body.get("notas") or ""),
    )
    if not cid:
        return web.json_response({"ok": False, "error": "Revisa expediente, email y precio de cesión."}, status=400, headers=cors)
    if ADMIN_ID and app_instance:
        try:
            await app_instance.bot.send_message(
                chat_id=int(ADMIN_ID),
                text=f"🔁 *Nueva Cesión de Remate #{cid}*\nExpediente: `{body.get('id_subasta')}`\nProvincia: {body.get('provincia')}\nPrecio: {body.get('precio_cesion')} €\nEmail: {body.get('email')}",
                parse_mode="Markdown",
            )
        except Exception:
            pass
    return web.json_response({"ok": True, "id": cid, "mensaje": "Cesión publicada en el tablón."}, headers=cors)


async def handle_api_v1_observatorio(request):
    """GET /api/v1/observatorio — API JSON privada B2B Data-as-a-Service protegida por X-API-Key."""
    from src.telegram_bot.database import calcular_benchmarks_cierre

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS", "Access-Control-Allow-Headers": "X-API-Key, Content-Type"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)

    claves_validas = {k.strip() for k in (os.getenv("B2B_API_KEYS") or "").split(",") if k.strip()}
    api_key = (request.headers.get("X-API-Key") or request.query.get("api_key") or "").strip()
    if not claves_validas or api_key not in claves_validas:
        return web.json_response(
            {"ok": False, "error": "API B2B bajo licencia comercial. Solicita tu clave de acceso en https://radaralertas.com/cesiones"},
            status=401,
            headers=cors,
        )

    bench = await asyncio.to_thread(calcular_benchmarks_cierre)
    prov = (request.query.get("provincia") or "").strip().lower()
    if prov:
        filtrado = {k: v for k, v in (bench.get("por_provincia") or {}).items() if k.startswith(prov + "|")}
        return web.json_response({"ok": True, "version": "v1", "provincia": prov, "benchmarks": filtrado, "total_observatorio": bench.get("total_cierres_registrados", 0)}, headers=cors)
    return web.json_response({"ok": True, "version": "v1", **bench}, headers=cors)


async def handle_creditos_api(request):
    """GET /api/creditos?email=... — Consulta créditos Pack 5 y estado PRO del usuario."""
    from src.telegram_bot.database import obtener_saldo_creditos

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS", "Access-Control-Allow-Headers": "*"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    email = (request.query.get("email") or "").strip().lower()
    saldo = await asyncio.to_thread(obtener_saldo_creditos, email)
    return web.json_response({"ok": True, **saldo}, headers=cors)


async def handle_canjear_credito_api(request):
    """POST /api/auditar/canjear-credito — Canjea 1 crédito Pack 5 o acceso PRO sin pasar por Stripe."""
    from src.telegram_bot.database import consumir_credito_auditoria
    from src.extractores.auditor_ia_cargas import generar_access_token, hash_access_token, generar_auditoria_ia_estructurada

    cors = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    try:
        body = await request.json()
    except Exception:
        body = {}
    email = str(body.get("email") or "").strip().lower()
    id_sub = str(body.get("id_subasta") or "").strip().upper()
    if not email or "@" not in email or not id_sub:
        return web.json_response({"ok": False, "error": "Indica un email válido y un expediente SUB-..."}, status=400, headers=cors)

    tok = generar_access_token(email, id_sub, session_id="credito")
    res_canje = await asyncio.to_thread(consumir_credito_auditoria, email, id_sub, hash_access_token(tok))
    if not res_canje.get("ok"):
        return web.json_response(res_canje, status=402, headers=cors)

    aud_ia = await asyncio.to_thread(generar_auditoria_ia_estructurada, id_sub)
    return web.json_response(
        {"ok": True, "token": tok, **res_canje, "auditoria": aud_ia},
        headers=cors,
    )


async def handle_auditoria_desbloqueada_api(request):
    """GET /api/auditar/desbloqueada?id=SUB-...&session_id=...&token=...&email=..."""
    from src.telegram_bot.database import verificar_entitlement_auditoria, obtener_saldo_creditos
    from src.extractores.auditor_ia_cargas import hash_access_token, generar_auditoria_ia_estructurada

    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS", "Access-Control-Allow-Headers": "*"}
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    id_sub = (request.query.get("id") or "").strip().upper()
    session_id = (request.query.get("session_id") or "").strip()
    token = (request.query.get("token") or "").strip()
    email = (request.query.get("email") or "").strip().lower()
    tok_h = hash_access_token(token) if token else ""

    ent = await asyncio.to_thread(verificar_entitlement_auditoria, id_sub, session_id, email, tok_h)
    if not ent:
        return web.json_response({"ok": False, "desbloqueada": False}, status=403, headers=cors)

    aud_ia = await asyncio.to_thread(generar_auditoria_ia_estructurada, id_sub)
    saldo = await asyncio.to_thread(obtener_saldo_creditos, ent.get("email") or email)
    return web.json_response(
        {
            "ok": True,
            "desbloqueada": True,
            "tipo_compra": ent.get("tipo_compra", "audit_single"),
            "creditos_restantes": saldo.get("creditos_disponibles", 0),
            "es_pro": saldo.get("es_pro", False),
            "auditoria": aud_ia,
        },
        headers=cors,
    )


async def handle_stripe_webhook(request):
    """Procesa las notificaciones automáticas de pago de Stripe con verificación HMAC e idempotencia."""
    global app_instance
    from src.extractores.auditor_ia_cargas import (
        verificar_firma_stripe,
        generar_access_token,
        hash_access_token,
        generar_auditoria_ia_estructurada,
    )
    from src.telegram_bot.database import (
        pago_stripe_ya_procesado,
        abonar_creditos_auditoria,
        registrar_entitlement_auditoria,
    )

    try:
        raw_body = await request.read()
        wh_secret = (os.getenv("STRIPE_WEBHOOK_SECRET") or "").strip()
        if wh_secret:
            sig_hdr = request.headers.get("Stripe-Signature", "")
            if not verificar_firma_stripe(raw_body, sig_hdr, wh_secret):
                print("🚫 Webhook Stripe rechazado: firma Stripe-Signature inválida.")
                return web.json_response({"status": "error", "message": "Invalid signature"}, status=400)

        payload = json.loads(raw_body.decode("utf-8"))
        event_type = payload.get("type")

        if event_type == "checkout.session.completed":
            session = payload.get("data", {}).get("object", {})
            session_id = session.get("id", "")
            if session_id and pago_stripe_ya_procesado(session_id):
                return web.json_response({"status": "already_processed", "session_id": session_id})

            metadata = session.get("metadata") or {}
            tipo_meta = str(metadata.get("tipo") or "").strip().lower()
            id_sub_meta = str(metadata.get("id_subasta") or "").strip().upper()
            client_ref = session.get("client_reference_id")
            customer_email = (
                (session.get("customer_details") or {}).get("email")
                or session.get("customer_email")
                or metadata.get("email")
                or "desconocido"
            ).strip().lower()
            amount_total = session.get("amount_total", 0) / 100.0
            currency = session.get("currency", "eur").upper()

            es_anual = amount_total >= 50.0
            es_pack5 = (tipo_meta == "audit_pack5")
            es_audit_single = (tipo_meta == "audit_single")
            es_pro = (tipo_meta == "pro_mensual") or (not es_pack5 and not es_audit_single and amount_total >= 4.0)
            dias_suscripcion = 365 if es_anual else 30

            if es_pack5:
                plan_nombre = "Pack 5 Auditorías IA (12,90 €)"
            elif es_audit_single:
                plan_nombre = f"Auditoría IA Expediente ({id_sub_meta or 'BOE'} · 3,90 €)"
            elif es_anual:
                plan_nombre = "Plan PRO Anual (69 €/año)"
            elif es_pro:
                plan_nombre = "Plan PRO Mensual (14,90 €/mes)"
            else:
                plan_nombre = "Desbloqueo Expediente (Pago único)"

            uid_int = int(client_ref) if client_ref and str(client_ref).isdigit() else None

            # 1. Registrar pago idempotente + activar PRO / Pack 5 / Entitlement
            registrar_pago_stripe(session_id, uid_int, customer_email, amount_total, currency, plan_nombre)
            codigo_pro = ""
            creditos_saldo = 0
            enlace_permanente = ""

            if es_pro and customer_email and customer_email != "desconocido":
                codigo_pro = crear_o_renovar_cuenta_pro(customer_email, plan_nombre, dias=dias_suscripcion)

            if customer_email and customer_email != "desconocido":
                if es_pack5:
                    abonar_n = 4 if id_sub_meta else 5
                    creditos_saldo = abonar_creditos_auditoria(customer_email, abonar_n)
                if id_sub_meta:
                    tok = generar_access_token(customer_email, id_sub_meta, session_id=session_id)
                    registrar_entitlement_auditoria(
                        stripe_session_id=session_id,
                        email=customer_email,
                        id_subasta=id_sub_meta,
                        access_token_hash=hash_access_token(tok),
                        tipo_compra=tipo_meta or ("pro_mensual" if es_pro else "audit_single"),
                        importe_eur=amount_total,
                    )
                    enlace_permanente = f"https://radaralertas.com/analizar?id={id_sub_meta}&token={tok}"
                    # Pre-calentar caché de auditoría IA en segundo plano
                    asyncio.create_task(asyncio.to_thread(generar_auditoria_ia_estructurada, id_sub_meta))

                # Enviar email de entrega permanente vía Resend
                if resend_configurado() and (es_audit_single or es_pack5 or es_pro):
                    cuerpo_html = (
                        f"<h2>¡Gracias por tu compra en RadarAlertas!</h2>"
                        f"<p><strong>Producto:</strong> {plan_nombre}</p>"
                        + (f"<p><a href='{enlace_permanente}' style='display:inline-block;padding:12px 18px;background:#1D4ED8;color:#fff;border-radius:8px;text-decoration:none;font-weight:700;'>Abrir Dossier Completo {id_sub_meta} →</a></p>" if enlace_permanente else "")
                        + (f"<p><strong>Créditos restantes en tu email:</strong> {creditos_saldo} auditorías (sin caducidad).</p>" if es_pack5 else "")
                        + (f"<p><strong>Tu código de acceso PRO multi-dispositivo:</strong> <code>{codigo_pro}</code></p>" if codigo_pro else "")
                        + "<p style='font-size:12px;color:#64748B;'>Guarda este correo: tus enlaces y créditos quedan vinculados permanentemente a este email.</p>"
                    )
                    asyncio.create_task(
                        asyncio.to_thread(
                            enviar_email_resend,
                            customer_email,
                            f"✅ Tu acceso en RadarAlertas: {plan_nombre}",
                            cuerpo_html,
                        )
                    )

            es_pack_total = es_pro

            # 2. Si tenemos el ID de Telegram del usuario, activar y entregar accesos automáticamente
            if uid_int and app_instance:
                activar_suscripcion_vip(uid_int, plan=plan_nombre, dias=dias_suscripcion)

                botones_canales = []
                canales_a_entregar = [
                    ("🏠 Canal Subastas Inmuebles", CANAL_VIP_ID),
                    ("🚗 Canal Vehículos Embargados", CANAL_VEHICULOS_ID),
                    ("💰 Canal Ayudas y Subvenciones", CANAL_AYUDAS_ID),
                    ("📑 Canal Licitaciones Públicas", CANAL_LICITACIONES_ID),
                    ("💼 Canal Empleo y Oposiciones", CANAL_EMPLEO_ID)
                ] if es_pack_total else [("⭐ Tu Canal VIP Seleccionado", CANAL_VIP_ID)]

                for nombre_ch, cid in canales_a_entregar:
                    try:
                        inv = await app_instance.bot.create_chat_invite_link(
                            chat_id=cid,
                            member_limit=1,
                            name=f"VIP_{uid_int}"
                        )
                        botones_canales.append([InlineKeyboardButton(f"👉 Entrar a {nombre_ch}", url=inv.invite_link)])
                    except Exception as err:
                        print(f"Error generando enlace para {nombre_ch}: {err}")

                mensaje_usuario = (
                    "🎉 *¡PAGO CONFIRMADO CON ÉXITO!* 🎉\n"
                    "━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"¡Bienvenido a *RadarAlertas VIP*! Tu suscripción ({plan_nombre}) está **activa por 30 días**.\n\n"
                    "👇 *Toca los botones para unirte a tus canales privados:*\n"
                    "_(Son enlaces exclusivos de 1 solo uso generados para ti)_"
                )
                try:
                    await app_instance.bot.send_message(
                        chat_id=uid_int,
                        text=mensaje_usuario,
                        parse_mode="Markdown",
                        reply_markup=InlineKeyboardMarkup(botones_canales)
                    )
                    print(f"✅ Usuario {uid_int} activado automáticamente tras pago de {amount_total} €.")
                except Exception as e_send:
                    print(f"No se pudo enviar mensaje al usuario {uid_int}: {e_send}")

            # 3. Notificar inmediatamente al Administrador (David)
            if ADMIN_ID and app_instance:
                aviso_admin = (
                    "💰 *¡NUEVO PAGO RECIBIDO EN STRIPE!* 💰\n"
                    "━━━━━━━━━━━━━━━━━━━━\n"
                    f"💶 *Importe:* {amount_total:.2f} {currency}\n"
                    f"📦 *Plan:* {plan_nombre}\n"
                    f"📧 *Email Cliente:* {customer_email}\n"
                    f"🔑 *Código Acceso Web PRO:* `{codigo_pro or 'N/A (puntual 1 €)'}`\n"
                    f"🆔 *Telegram User ID:* `{client_ref or 'Directo Web'}`\n"
                    "━━━━━━━━━━━━━━━━━━━━\n"
                    "🟢 *Estado:* Activado y entregado automáticamente."
                )
                try:
                    await app_instance.bot.send_message(
                        chat_id=int(ADMIN_ID),
                        text=aviso_admin,
                        parse_mode="Markdown"
                    )
                except Exception as e_admin:
                    print(f"No se pudo avisar a admin: {e_admin}")

        return web.json_response({"status": "received", "event": event_type})
    except Exception as e:
        print(f"❌ Error en webhook Stripe: {e}")
        return web.json_response({"status": "error", "message": str(e)}, status=400)

async def tarea_retargeting_periodica(app):
    """Revisa periódicamente si hay usuarios que descargaron la guía hace 24h para enviarles un seguimiento."""
    print("🔁 Motor de retargeting automático iniciado...")
    while True:
        try:
            await asyncio.sleep(1800)  # Cada 30 minutos
            pendientes = obtener_usuarios_para_retargeting()
            for u in pendientes:
                uid = u["user_id"]
                nombre = u.get("first_name", "amigo")
                msg = (
                    f"👋 ¡Hola {nombre}! ¿Qué te pareció la Guía Oficial de Subastas y Embargos del BOE?\n\n"
                    "Esperamos que te haya resultado útil para entender cómo funciona la auditoría de cargas y los depósitos oficiales.\n\n"
                    "📊 *Actualización de hoy:*\n"
                    "Nuestro radar acaba de detectar nuevas subastas de inmuebles y vehículos con más del 50% de descuento.\n\n"
                    "Si quieres recibir los expedientes completos con referencias catastrales, matrículas y enlaces judiciales directos:"
                )
                teclado = [
                    [InlineKeyboardButton("⭐ Activar Plan PRO (9,90 €/mes)", callback_data="pagar_vip")],
                    [InlineKeyboardButton("📢 Ver Alertas en Directo (Gratis)", url=CANAL_FREE_LINK)]
                ]
                try:
                    await app.bot.send_message(
                        chat_id=uid,
                        text=msg,
                        parse_mode="Markdown",
                        reply_markup=InlineKeyboardMarkup(teclado)
                    )
                    marcar_retargeting_enviado(uid)
                    print(f"🎯 Retargeting enviado a usuario {uid} ({nombre})")
                except Exception as e:
                    print(f"No se pudo enviar retargeting a {uid}: {e}")
                    marcar_retargeting_enviado(uid)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print("Error en bucle de retargeting:", e)

async def tarea_renovaciones_periodica(app):
    """Revisa periódicamente si hay suscripciones VIP próximas a caducar (3 días) o recién vencidas."""
    print("🔁 Motor de renovaciones automáticas y anti-churn iniciado...")
    while True:
        try:
            await asyncio.sleep(3600)  # Cada 1 hora
            # 1. Avisar a usuarios cuyo VIP vence en menos de 72 horas
            proximos = obtener_usuarios_para_recordatorio_renovacion()
            for u in proximos:
                uid = u["user_id"]
                nombre = u.get("first_name", "amigo")
                plan = u.get("plan", "VIP")
                fecha_fin_str = str(u.get("fecha_fin_suscripcion", ""))[:10]

                msg = (
                    f"⏰ *Aviso de Renovación de Suscripción VIP*\n\n"
                    f"Hola {nombre}, te recordamos que tu suscripción *{plan}* vence el próximo *{fecha_fin_str}* (en menos de 3 días).\n\n"
                    "Para seguir recibiendo los expedientes completos del BOE, coches embargados y ayudas directas sin interrupciones, "
                    "puedes renovar con un solo clic:"
                )
                teclado = [
                    [InlineKeyboardButton("⭐ Renovar mi Suscripción VIP", callback_data="pagar_vip")],
                    [InlineKeyboardButton("👥 Ganar Mes Gratis Invitando Amigos", callback_data="menu_referidos")]
                ]
                try:
                    await app.bot.send_message(
                        chat_id=uid,
                        text=msg,
                        parse_mode="Markdown",
                        reply_markup=InlineKeyboardMarkup(teclado)
                    )
                    marcar_aviso_renovacion_enviado(uid)
                    print(f"⏰ Recordatorio de renovación enviado a usuario {uid} ({nombre})")
                except Exception as e_user:
                    print(f"No se pudo enviar aviso de renovación a {uid}: {e_user}")
                    marcar_aviso_renovacion_enviado(uid)

            # 2. Gestionar suscripciones que han llegado a su fecha de vencimiento
            vencidos = procesar_suscripciones_vencidas()
            for v in vencidos:
                uid = v["user_id"]
                nombre = v.get("first_name", "amigo")
                msg_vencido = (
                    f"⚠️ *Tu Suscripción VIP ha finalizado*\n\n"
                    f"Hola {nombre}, tu acceso a los canales VIP de RadarAlertas ha expirado.\n\n"
                    "Si deseas reactivar tus alertas para no perderte los chollos y subastas de esta semana:"
                )
                teclado = [
                    [InlineKeyboardButton("⭐ Reactivar mi Pase VIP", callback_data="pagar_vip")],
                    [InlineKeyboardButton("📢 Ver Alertas en Directo (Gratis)", url=CANAL_FREE_LINK)]
                ]
                try:
                    await app.bot.send_message(
                        chat_id=uid,
                        text=msg_vencido,
                        parse_mode="Markdown",
                        reply_markup=InlineKeyboardMarkup(teclado)
                    )
                    print(f"🔒 Notificación de vencimiento enviada a {uid}")
                except Exception as e_v:
                    print(f"No se pudo notificar vencimiento a {uid}: {e_v}")
        except asyncio.CancelledError:
            break
        except Exception as e:
            print("Error en bucle de renovaciones:", e)

def _construir_caption_html(item: dict, etiqueta_cabecera: str) -> str:
    tipo = item.get("tipo", "inmueble")
    iconos = {
        "inmueble": "🏠",
        "vehiculo": "🚗",
        "ayuda": "💰",
        "licitacion": "📑",
        "empleo": "💼",
    }
    icono = iconos.get(tipo, "🚨")
    titulo = html_lib.escape(str(item.get("titulo", "Oportunidad Destacada")))
    precio_salida = html_lib.escape(str(item.get("precioBoe", "Consultar")))
    precio_mercado = html_lib.escape(str(item.get("precioMercado", "Consultar")))
    ahorro = html_lib.escape(str(item.get("ahorro", "Gran Descuento")))
    ubicacion = html_lib.escape(str(item.get("ubicacion", "España")))
    legal = html_lib.escape(str(item.get("legal", "0,00 € cargas previas (Art. 674 LEC)")))
    cab = html_lib.escape(etiqueta_cabecera)

    return (
        f"🚨 <b>{cab}</b> {icono}\n\n"
        f"📌 <b>Detalle:</b> {titulo}\n"
        f"📍 <b>Ubicación:</b> {ubicacion}\n"
        f"🏷️ <b>Destacado:</b> <b>{ahorro}</b>\n\n"
        f"📊 <b>Referencia / Mercado:</b> {precio_mercado}\n"
        f"🎯 <b>Importe / Salida:</b> <b>{precio_salida}</b>\n"
        f"🛡️ <b>Verificación:</b> {legal}\n\n"
        f"👇 <i>Accede al expediente oficial y ficha completa en RadarAlertas:</i>"
    )

async def emitir_alertas_canales(app, forzar: bool = False) -> dict:
    """Emite la alerta diaria correspondiente en el Canal Gratuito y en los 5 Canales VIP."""
    resultados = {}
    ahora = datetime.now()
    fecha_clave = ahora.strftime("%Y-%m-%d")
    dia_ano = ahora.timetuple().tm_yday

    ruta_cat = Path(__file__).resolve().parent.parent.parent / "docs" / "data" / "oportunidades.json"
    if not ruta_cat.exists():
        ruta_cat = Path(__file__).resolve().parent.parent.parent / "data" / "oportunidades.json"
    if not ruta_cat.exists():
        return {"error": "No se encontró oportunidades.json"}

    with open(ruta_cat, "r", encoding="utf-8") as f:
        catalogo = json.load(f)
    if not catalogo:
        return {"error": "Catálogo vacío"}

    # 1. Canal Gratuito (1 oportunidad destacada del catálogo global)
    envios = [
        ("FREE", CANAL_FREE_ID or os.getenv("TELEGRAM_CANAL_FREE_ID"), catalogo[dia_ano % len(catalogo)], "CHOLLO DEL DÍA AUDITADO POR EL RADAR")
    ]

    # 2. Los 5 Canales VIP por vertical
    mapa_vip = [
        ("VIP_INMUEBLES", CANAL_VIP_ID or os.getenv("TELEGRAM_CANAL_VIP_ID"), "inmueble", "ALERTA VIP • SUBASTA INMUEBLE BOE"),
        ("VIP_VEHICULOS", CANAL_VEHICULOS_ID or os.getenv("TELEGRAM_CANAL_VEHICULOS_ID"), "vehiculo", "ALERTA VIP • VEHÍCULO DE SUBASTA"),
        ("VIP_AYUDAS", CANAL_AYUDAS_ID or os.getenv("TELEGRAM_CANAL_AYUDAS_ID"), "ayuda", "ALERTA VIP • AYUDA / SUBVENCIÓN OFICIAL"),
        ("VIP_LICITACIONES", CANAL_LICITACIONES_ID or os.getenv("TELEGRAM_CANAL_LICITACIONES_ID"), "licitacion", "ALERTA VIP • LICITACIÓN PÚBLICA"),
        ("VIP_EMPLEO", CANAL_EMPLEO_ID or os.getenv("TELEGRAM_CANAL_EMPLEO_ID"), "empleo", "ALERTA VIP • EMPLEO PÚBLICO BOE"),
    ]
    for clave, cid, tipo_filtro, cabecera in mapa_vip:
        subset = [x for x in catalogo if x.get("tipo") == tipo_filtro]
        if subset and cid:
            item_v = subset[dia_ano % len(subset)]
            envios.append((clave, cid, item_v, cabecera))

    base_root = Path(__file__).resolve().parent.parent.parent
    for clave, cid, item, cabecera in envios:
        if not cid:
            resultados[clave] = "sin_canal_id"
            continue
        id_alerta = f"{clave}-{item.get('id', 'item')}-{fecha_clave}"
        if not forzar and ya_fue_enviada(id_alerta):
            resultados[clave] = "ya_enviada_hoy"
            continue

        caption = _construir_caption_html(item, cabecera)
        teclado = [
            [InlineKeyboardButton("⚡ Ver Ficha Completa en RadarAlertas 🌐", url=f"https://radaralertas.com/?ref=telegram_{clave.lower()}")],
            [InlineKeyboardButton("🧮 Simulador de Cargas y Rentabilidad", url="https://radaralertas.com/#calculadora")]
        ]

        img_rel = item.get("img", "")
        img_path = base_root / "docs" / img_rel if img_rel else None
        if img_path and not img_path.exists():
            img_path = base_root / img_rel

        try:
            if img_path and img_path.exists() and img_path.is_file():
                with open(img_path, "rb") as foto:
                    await app.bot.send_photo(
                        chat_id=cid,
                        photo=foto,
                        caption=caption,
                        parse_mode="HTML",
                        reply_markup=InlineKeyboardMarkup(teclado)
                    )
            else:
                await app.bot.send_message(
                    chat_id=cid,
                    text=caption,
                    parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup(teclado)
                )
            registrar_alerta_enviada(id_alerta, item.get("titulo", ""), item.get("precioBoe", ""))
            resultados[clave] = f"ENVIADA ({item.get('id')})"
            print(f"✅ Alerta enviada a {clave} ({cid}): {item.get('titulo')}")
            await asyncio.sleep(1.5)
        except Exception as e_send:
            resultados[clave] = f"ERROR: {e_send}"
            print(f"❌ Error enviando a {clave} ({cid}): {e_send}")

    return resultados

async def ejecutar_auditoria_salud(app):
    """Audita los 5 sistemas críticos en vivo y devuelve (todo_ok, mensaje_html)."""
    import urllib.request
    checks = []
    todo_ok = True

    def _chk(url):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "RadarAlertas-Bot/1.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                return True, r.status
        except Exception as e:
            return False, str(e)[:45]

    for label, url in [
        ("Web radaralertas.com", "https://radaralertas.com"),
        ("Vercel Web Analytics", "https://radaralertas.com/_vercel/insights/script.js"),
        ("Catálogo oportunidades.json", "https://radaralertas.com/data/oportunidades.json"),
    ]:
        ok, info = await asyncio.to_thread(_chk, url)
        if not ok:
            todo_ok = False
        checks.append(f"{'🟢' if ok else '🔴'} <b>{label}</b>: {html_lib.escape(str(info))}")

    v = obtener_metricas_visitas()
    checks.append(f"🟢 <b>Contador visitas</b>: hoy={v['visitas_hoy']} | total={v['visitas_total']}")

    canales_ok = 0
    miembros_free = "?"
    for idx, cid in enumerate([CANAL_FREE_ID, CANAL_VIP_ID, CANAL_VEHICULOS_ID, CANAL_AYUDAS_ID, CANAL_LICITACIONES_ID, CANAL_EMPLEO_ID]):
        try:
            await app.bot.get_chat(cid)
            canales_ok += 1
            if idx == 0:
                miembros_free = await app.bot.get_chat_member_count(cid)
        except Exception:
            pass

    if canales_ok < 6:
        todo_ok = False
    checks.append(
        f"{'🟢' if canales_ok == 6 else '🔴'} <b>Canales Telegram</b>: {canales_ok}/6 conectados (Canal Free: {miembros_free} suscriptores)"
    )

    return todo_ok, "\n".join(checks)

async def comando_salud(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ejecuta un diagnóstico en vivo de todos los sistemas (Web, Vercel Analytics, Catálogo, Render y Canales)."""
    user = update.effective_user
    if str(user.id) != str(ADMIN_ID):
        await update.message.reply_text("⛔ Comando exclusivo para el administrador.")
        return

    await update.message.reply_text("🔍 Auditando todos los sistemas en vivo...")
    _, cuerpo = await ejecutar_auditoria_salud(context.application)
    await update.message.reply_text(
        "🛡️ <b>ESTADO DEL SISTEMA RADARALERTAS</b>\n\n" + cuerpo,
        parse_mode="HTML"
    )

async def tarea_vigilancia_salud(app):
    """Vigila el sistema cada hora (alerta solo si algo falla) y envía 1 parte diario automático a las 09:05 AM Madrid."""
    print("🛡️ Motor automático de vigilancia de salud 24/7 iniciado...")
    await asyncio.sleep(90)
    ultimo_chequeo_hora = 0.0
    ultima_alerta_fallo = 0.0
    while True:
        try:
            ahora_utc = datetime.utcnow()
            ahora_ts = ahora_utc.timestamp()
            fecha_clave = ahora_utc.strftime("%Y-%m-%d")

            # 1. Parte matutino diario automático (08:05 - 08:25 UTC = 09:05 - 09:25 Madrid)
            if ADMIN_ID and ahora_utc.hour == 8 and 5 <= ahora_utc.minute <= 25:
                id_parte = f"SALUD-DIARIA-{fecha_clave}"
                if not ya_fue_enviada(id_parte):
                    todo_ok, cuerpo = await ejecutar_auditoria_salud(app)
                    cab = "☀️ <b>PARTE DIARIO RADARALERTAS (09:05)</b>" if todo_ok else "⚠️ <b>PARTE DIARIO CON INCIDENCIAS</b>"
                    await app.bot.send_message(
                        chat_id=int(ADMIN_ID),
                        text=f"{cab}\n\n{cuerpo}",
                        parse_mode="HTML"
                    )
                    registrar_alerta_enviada(id_parte, "Parte diario salud", "OK" if todo_ok else "WARN")
                    ultimo_chequeo_hora = ahora_ts

            # 2. Vigilancia silenciosa cada hora: solo avisa si detecta un fallo
            elif ADMIN_ID and (ahora_ts - ultimo_chequeo_hora) >= 3600:
                ultimo_chequeo_hora = ahora_ts
                todo_ok, cuerpo = await ejecutar_auditoria_salud(app)
                if not todo_ok and (ahora_ts - ultima_alerta_fallo) >= 10800:
                    await app.bot.send_message(
                        chat_id=int(ADMIN_ID),
                        text=f"🚨 <b>ALERTA AUTOMÁTICA: FALLO DETECTADO</b>\n\n{cuerpo}",
                        parse_mode="HTML"
                    )
                    ultima_alerta_fallo = ahora_ts

            await asyncio.sleep(600)  # Revisión ligera cada 10 minutos
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error en tarea_vigilancia_salud: {e}")
            await asyncio.sleep(1800)

def _obtener_clave_admin() -> str:
    """Clave privada para /admin y /api/admin/embudo (usa ADMIN_PANEL_KEY o deriva una clave estable de ADMIN_ID + TOKEN)."""
    env_k = (os.getenv("ADMIN_PANEL_KEY") or "").strip()
    if env_k:
        return env_k
    import hashlib
    semilla = f"RADAR_ADMIN_2026:{ADMIN_ID or '0'}:{(TELEGRAM_TOKEN or '')[:14]}"
    return "RA-" + hashlib.sha256(semilla.encode()).hexdigest()[:16].upper()


def _formatear_resumen_embudo_telegram(data: dict) -> str:
    r = data.get("resumen") or {}
    origs = data.get("origenes_7d") or []
    provs = data.get("alertas_por_provincia") or []
    top_orig = ", ".join(f"{html_lib.escape(str(o['origen']))} ({o['count']})" for o in origs[:5]) or "Sin tráfico aún"
    top_prov = ", ".join(f"{html_lib.escape(str(p['provincia']))} ({p['count']})" for p in provs[:5]) or "Sin alertas aún"
    return (
        f"📊 <b>EMBUDO RADARALERTAS · {html_lib.escape(str(data.get('generado_en', '')))}</b>\n\n"
        f"👀 <b>Visitas hoy:</b> {r.get('visitas_hoy', 0)} ({r.get('unicas_hoy', 0)} únicas)\n"
        f"📈 <b>Últimos 7 días:</b> {r.get('visitas_7d', 0)} visitas ({r.get('unicas_7d', 0)} únicas) · Total histórico: {r.get('visitas_total', 0)}\n"
        f"🔎 <b>Auditorías /analizar:</b> {r.get('auditorias_hoy', 0)} hoy · {r.get('auditorias_7d', 0)} (7d)\n"
        f"📄 <b>PDFs descargados (7d):</b> {r.get('pdfs_7d', 0)}\n"
        f"📧 <b>Alertas Email activas:</b> {r.get('alertas_email_activas', 0)} (+{r.get('alertas_email_hoy', 0)} hoy)\n"
        f"⭐ <b>Cuentas PRO / Telegram:</b> {r.get('cuentas_pro', 0)} PRO · {r.get('usuarios_tg', 0)} usuarios TG ({r.get('vips_tg', 0)} VIP) · {r.get('pagos_total_eur', 0):.2f} €\n\n"
        f"🌐 <b>Top orígenes (7d):</b> {top_orig}\n"
        f"🗺️ <b>Top provincias alertas:</b> {top_prov}"
    )


async def handle_admin_embudo_api(request):
    """Endpoint privado protegido por clave para el panel /admin de analítica y embudo."""
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Access-Control-Allow-Headers": "*"
    }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors_headers)

    key = (request.query.get("key") or request.headers.get("X-Admin-Key") or "").strip()
    if not key or key != _obtener_clave_admin():
        return web.json_response({"ok": False, "error": "Clave de administrador inválida."}, status=401, headers=cors_headers)

    try:
        dias = min(30, max(1, int(request.query.get("dias") or 7)))
    except Exception:
        dias = 7

    try:
        data = await asyncio.to_thread(obtener_metricas_embudo_admin, dias)
        cat = cargar_catalogo_local()
        from collections import Counter
        por_tipo = dict(Counter(x.get("tipo", "otro") for x in cat))
        polling_ok = bool(app_instance and getattr(app_instance, "updater", None) and app_instance.updater.running)
        return web.json_response({
            "ok": True,
            "embudo": data,
            "catalogo": {"total": len(cat), "por_tipo": por_tipo},
            "sistema": {
                "version": "v4.3-admin-guion-cache",
                "polling_active": polling_ok,
                "email_resend_ready": resend_configurado(),
            }
        }, headers=cors_headers)
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=500, headers=cors_headers)


async def comando_guion_diario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Genera al instante el guión de vídeo «¿Chollo o Trampa?» del día leyendo PDFs reales de Certificación de Cargas."""
    user = update.effective_user
    if str(user.id) != str(ADMIN_ID):
        await update.message.reply_text("⛔ Comando exclusivo para el administrador.")
        return
    await update.message.reply_text("🎬 Buscando la mejor subasta abierta con Certificación de Cargas PDF y redactando tu guión…")
    try:
        from src.telegram_bot.generador_guion_diario import generar_pack_guion_diario
        pack = await asyncio.to_thread(generar_pack_guion_diario)
        await update.message.reply_text(pack["mensaje_html"], parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        await update.message.reply_text(f"⚠️ No se pudo generar el guión ahora: {e}")


async def comando_embudo_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Envía el informe del embudo (tráfico, /analizar, emails, PRO) al admin."""
    user = update.effective_user
    if str(user.id) != str(ADMIN_ID):
        await update.message.reply_text("⛔ Comando exclusivo para el administrador.")
        return
    data = await asyncio.to_thread(obtener_metricas_embudo_admin, 7)
    txt = _formatear_resumen_embudo_telegram(data)
    url_panel = f"https://radaralertas.com/admin?key={_obtener_clave_admin()}"
    await update.message.reply_text(
        txt + f"\n\n🔐 <b>Abrir panel visual privado:</b>\n{url_panel}",
        parse_mode="HTML",
        disable_web_page_preview=True,
    )


async def tarea_guion_diario_admin(app):
    """Envía automáticamente cada mañana (08:30 Madrid / 07:30 UTC) el guión del vídeo del día al Telegram privado del admin."""
    print("🎬 Fábrica diaria de guiones de vídeo (08:30 Madrid / 07:30 UTC) iniciada...")
    await asyncio.sleep(50)
    while True:
        try:
            ahora_utc = datetime.utcnow()
            if ADMIN_ID and ahora_utc.hour == 7 and ahora_utc.minute >= 25:
                hoy = ahora_utc.strftime("%Y-%m-%d")
                clave_id = f"GUION-DIA-{hoy}"
                if not ya_fue_enviada(clave_id):
                    from src.telegram_bot.generador_guion_diario import generar_pack_guion_diario
                    pack = await asyncio.to_thread(generar_pack_guion_diario)
                    if pack.get("ok"):
                        await app.bot.send_message(
                            chat_id=int(ADMIN_ID),
                            text=pack["mensaje_html"],
                            parse_mode="HTML",
                            disable_web_page_preview=True,
                        )
                        registrar_alerta_enviada(clave_id, f"Guión {pack.get('expediente', '')}", "OK")
                await asyncio.sleep(3600)
            else:
                await asyncio.sleep(900)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error en tarea_guion_diario_admin: {e}")
            await asyncio.sleep(1800)


async def tarea_resumen_embudo_nocturno(app):
    """Envía cada noche a las 21:30 Madrid (20:30 UTC) el resumen del embudo y conversiones al Telegram privado del admin."""
    print("📊 Monitor nocturno de embudo y conversiones (21:30 Madrid / 20:30 UTC) iniciado...")
    await asyncio.sleep(60)
    while True:
        try:
            ahora_utc = datetime.utcnow()
            if ADMIN_ID and ahora_utc.hour == 20 and ahora_utc.minute >= 25:
                hoy = ahora_utc.strftime("%Y-%m-%d")
                clave_id = f"EMBUDO-NOCHE-{hoy}"
                if not ya_fue_enviada(clave_id):
                    data = await asyncio.to_thread(obtener_metricas_embudo_admin, 7)
                    txt = _formatear_resumen_embudo_telegram(data)
                    url_panel = f"https://radaralertas.com/admin?key={_obtener_clave_admin()}"
                    await app.bot.send_message(
                        chat_id=int(ADMIN_ID),
                        text=f"🌙 <b>RESUMEN NOCTURNO DE EMBUDO</b>\n\n{txt}\n\n🔐 Panel: {url_panel}",
                        parse_mode="HTML",
                        disable_web_page_preview=True,
                    )
                    registrar_alerta_enviada(clave_id, "Resumen embudo nocturno", "OK")
                await asyncio.sleep(3600)
            else:
                await asyncio.sleep(900)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error en tarea_resumen_embudo_nocturno: {e}")
            await asyncio.sleep(1800)


async def comando_emitir_ahora(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Permite al administrador forzar el envío de alertas diarias a todos los canales."""
    user = update.effective_user
    if str(user.id) != str(ADMIN_ID):
        await update.message.reply_text("⛔ Comando exclusivo para el administrador.")
        return
    await update.message.reply_text("🚀 Emitiendo alertas en los 6 canales de Telegram...")
    res = await emitir_alertas_canales(context.application, forzar=True)
    lineas = [f"• <b>{k}</b>: {html_lib.escape(str(v))}" for k, v in res.items()]
    await update.message.reply_text("📡 <b>Resultado de emisión:</b>\n\n" + "\n".join(lineas), parse_mode="HTML")

async def tarea_publicar_chollo_diario(app):
    """Emite las alertas diarias en los 6 canales SOLO en la ventana de las 09:00 AM Madrid (08:00 UTC) para evitar duplicados tras despliegues."""
    print("📢 Motor autónomo de emisión diaria (ventana 09:00 AM Madrid / 08:00 UTC) iniciado...")
    await asyncio.sleep(30)
    while True:
        try:
            ahora_utc = datetime.utcnow()
            if ahora_utc.hour == 8:  # 08:00-08:59 UTC = 09:00-09:59 CET (Madrid)
                res = await emitir_alertas_canales(app, forzar=False)
                print(f"📡 Ciclo diario 09:00 completado: {res}")
                await asyncio.sleep(3600)
            else:
                await asyncio.sleep(1200)  # Comprobar cada 20 minutos sin enviar fuera de hora
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error en tarea_publicar_chollo_diario: {e}")
            await asyncio.sleep(1800)

async def tarea_enviar_emails_diarios(app):
    """Envía el resumen diario personalizado por Email (Resend) a las 09:30 AM Madrid (08:30 UTC)."""
    print("📧 Motor autónomo de alertas diarias por Email (Resend) iniciado...")
    await asyncio.sleep(45)
    while True:
        try:
            ahora_utc = datetime.utcnow()
            if ahora_utc.hour == 8 and ahora_utc.minute >= 25 and resend_configurado():
                hoy = ahora_utc.strftime("%Y-%m-%d")
                alertas = await asyncio.to_thread(obtener_alertas_email_activas, hoy)
                if alertas:
                    cat = cargar_catalogo_local()
                    enviados = 0
                    for al in alertas:
                        matches = filtrar_coincidencias_catalogo(
                            cat,
                            provincia=al.get("provincia", "todas"),
                            tipo=al.get("tipo", "all"),
                            presupuesto_max=int(al.get("presupuesto_max") or 0),
                            max_items=6,
                        )
                        if not matches:
                            await asyncio.to_thread(marcar_alerta_email_enviada, al["id"], hoy)
                            continue
                        prov_lbl = "España" if al.get("provincia") in ("", "todas", "all") else str(al.get("provincia")).replace("-", " ").title()
                        html_mail = render_email_alerta_html(
                            alerta_id=al["id"],
                            email=al["destino"],
                            provincia=al.get("provincia", "todas"),
                            tipo=al.get("tipo", "all"),
                            presupuesto_max=int(al.get("presupuesto_max") or 0),
                            items=matches,
                            es_confirmacion=False,
                        )
                        res = await asyncio.to_thread(
                            enviar_email_resend,
                            al["destino"],
                            f"🔔 {len(matches)} chollos BOE hoy en {prov_lbl} — RadarAlertas",
                            html_mail,
                        )
                        if res.get("ok"):
                            enviados += 1
                            await asyncio.to_thread(marcar_alerta_email_enviada, al["id"], hoy)
                        await asyncio.sleep(0.7)
                    print(f"📧 Resumen diario Resend completado: {enviados}/{len(alertas)} emails enviados.")
                    if enviados > 0 and ADMIN_ID:
                        try:
                            await app.bot.send_message(
                                chat_id=int(ADMIN_ID),
                                text=f"📧 *Resumen diario Email (Resend)*: `{enviados}` correos enviados hoy ({hoy}).",
                                parse_mode="Markdown"
                            )
                        except Exception:
                            pass
                await asyncio.sleep(3600)
            else:
                await asyncio.sleep(900)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error en tarea_enviar_emails_diarios: {e}")
            await asyncio.sleep(1800)


async def tarea_mantener_polling_telegram(app):
    """Mantiene vivo el bucle de escucha de Telegram y lo auto-reconecta tras un 502 de Telegram o solapamiento de despliegue en Render."""
    print("⏳ Esperando 10s tras abrir puerto HTTP para que Render cierre el contenedor anterior...")
    await asyncio.sleep(10)
    inicializado = False
    while True:
        try:
            if not inicializado:
                await app.initialize()
                await app.start()
                inicializado = True
            if not app.updater.running:
                print("🔌 Conectando / Reconectando polling con api.telegram.org...")
                await app.updater.start_polling(
                    allowed_updates=Update.ALL_TYPES,
                    bootstrap_retries=-1,
                    drop_pending_updates=False,
                )
                print("✅ Bot de Telegram escuchando mensajes activamente (v3.0-shield)...")
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"⚠️ Error en polling Telegram (reintentando en 15s): {e}")
        await asyncio.sleep(15)

async def main():
    inicializar_bd()

    if not TELEGRAM_TOKEN or TELEGRAM_TOKEN == "TU_TOKEN_AQUI":
        print("❌ Error: TELEGRAM_BOT_TOKEN no configurado en variables de entorno.")
        return

    print("🚀 Iniciando Bot Telegram RadarAlertas en modo Nube 24/7 (v3.0-shield)...")

    # 1. Configurar aplicación Telegram
    global app_instance
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).connect_timeout(15.0).read_timeout(20.0).build()
    app_instance = app

    app.add_handler(CommandHandler("start", comando_start))
    app.add_handler(CommandHandler("web", comando_web))
    app.add_handler(CommandHandler("app", comando_web))
    app.add_handler(CommandHandler("calculadora", comando_web))
    app.add_handler(CommandHandler("stats", comando_stats))
    app.add_handler(CommandHandler("salud", comando_salud))
    app.add_handler(CommandHandler("embudo", comando_embudo_admin))
    app.add_handler(CommandHandler("admin", comando_embudo_admin))
    app.add_handler(CommandHandler("emitir_ahora", comando_emitir_ahora))
    app.add_handler(CommandHandler("activar", comando_activar_manual))
    app.add_handler(CommandHandler("invitar", comando_invitar))
    app.add_handler(CommandHandler("referidos", comando_invitar))
    app.add_handler(CommandHandler("auditar", comando_auditar))
    app.add_handler(CallbackQueryHandler(manejar_callback))
    app.add_handler(ChatMemberHandler(manejar_chat_member, ChatMemberHandler.MY_CHAT_MEMBER))
    app.add_handler(MessageHandler(filters.ALL, manejar_mensaje_general))

    # 2. Arrancar PRIMERO el servidor web HTTP para que Render pase el health-check al instante y cierre el contenedor antiguo sin conflicto
    puerto = int(os.getenv("PORT", 8080))
    server = web.Application()
    server.router.add_get("/", handle_landing_page)
    server.router.add_get("/index.html", handle_landing_page)
    server.router.add_get("/ping", handle_ping)
    server.router.add_get("/healthz", handle_ping)
    server.router.add_get("/api/visita", handle_track_visit)
    server.router.add_post("/api/visita", handle_track_visit)
    server.router.add_route("OPTIONS", "/api/visita", handle_track_visit)
    server.router.add_get("/api/stats", handle_stats_api)
    server.router.add_get("/api/admin/embudo", handle_admin_embudo_api)
    server.router.add_route("OPTIONS", "/api/admin/embudo", handle_admin_embudo_api)
    server.router.add_get("/api/auditar", handle_auditar_api)
    server.router.add_route("OPTIONS", "/api/auditar", handle_auditar_api)
    server.router.add_post("/api/checkout/auditoria", handle_checkout_auditoria_api)
    server.router.add_route("OPTIONS", "/api/checkout/auditoria", handle_checkout_auditoria_api)
    server.router.add_get("/api/promo/fundador", handle_promo_fundador_api)
    server.router.add_route("OPTIONS", "/api/promo/fundador", handle_promo_fundador_api)
    server.router.add_post("/api/trial/solicitar", handle_trial_solicitar_api)
    server.router.add_route("OPTIONS", "/api/trial/solicitar", handle_trial_solicitar_api)
    server.router.add_post("/api/trial/verificar", handle_trial_verificar_api)
    server.router.add_route("OPTIONS", "/api/trial/verificar", handle_trial_verificar_api)
    server.router.add_post("/api/watchlist", handle_watchlist_api)
    server.router.add_route("OPTIONS", "/api/watchlist", handle_watchlist_api)
    server.router.add_post("/api/lead-b2b", handle_lead_b2b_api)
    server.router.add_route("OPTIONS", "/api/lead-b2b", handle_lead_b2b_api)
    server.router.add_get("/api/radar-campo", handle_radar_campo_api)
    server.router.add_post("/api/radar-campo", handle_radar_campo_api)
    server.router.add_route("OPTIONS", "/api/radar-campo", handle_radar_campo_api)
    server.router.add_get("/api/cesiones", handle_cesiones_api)
    server.router.add_post("/api/cesiones", handle_cesiones_api)
    server.router.add_route("OPTIONS", "/api/cesiones", handle_cesiones_api)
    server.router.add_get("/api/v1/observatorio", handle_api_v1_observatorio)
    server.router.add_route("OPTIONS", "/api/v1/observatorio", handle_api_v1_observatorio)
    server.router.add_get("/api/creditos", handle_creditos_api)
    server.router.add_route("OPTIONS", "/api/creditos", handle_creditos_api)
    server.router.add_post("/api/auditar/canjear-credito", handle_canjear_credito_api)
    server.router.add_route("OPTIONS", "/api/auditar/canjear-credito", handle_canjear_credito_api)
    server.router.add_get("/api/auditar/desbloqueada", handle_auditoria_desbloqueada_api)
    server.router.add_route("OPTIONS", "/api/auditar/desbloqueada", handle_auditoria_desbloqueada_api)
    server.router.add_post("/api/auth/verificar", handle_auth_verificar)
    server.router.add_route("OPTIONS", "/api/auth/verificar", handle_auth_verificar)
    server.router.add_post("/api/favoritos", handle_favoritos_api)
    server.router.add_route("OPTIONS", "/api/favoritos", handle_favoritos_api)
    server.router.add_post("/api/alertas", handle_alertas_web_api)
    server.router.add_route("OPTIONS", "/api/alertas", handle_alertas_web_api)
    server.router.add_get("/api/alertas/baja", handle_alertas_baja)
    server.router.add_post("/webhook/stripe", handle_stripe_webhook)

    assets_dir = Path(__file__).resolve().parent.parent.parent / "assets"
    if assets_dir.exists():
        server.router.add_static("/assets", path=str(assets_dir), name="assets")

    runner = web.AppRunner(server)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", puerto)
    await site.start()
    print(f"🌍 Servidor Web de salud activo en http://0.0.0.0:{puerto}")

    # 3. Lanzar motor de auto-reconexión de Telegram y tareas en segundo plano
    asyncio.create_task(tarea_mantener_polling_telegram(app))
    asyncio.create_task(tarea_retargeting_periodica(app))
    asyncio.create_task(tarea_renovaciones_periodica(app))
    asyncio.create_task(tarea_publicar_chollo_diario(app))
    asyncio.create_task(tarea_enviar_emails_diarios(app))
    asyncio.create_task(tarea_vigilancia_salud(app))
    asyncio.create_task(tarea_resumen_embudo_nocturno(app))
    asyncio.create_task(tarea_watchlist_24h())

    try:
        # Mantener en ejecución indefinida
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        print("Cerrando servicios...")
        await app.updater.stop()
        await app.stop()
        await app.shutdown()
        await runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
