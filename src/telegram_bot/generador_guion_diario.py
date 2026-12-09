# -*- coding: utf-8 -*-
"""
Fábrica Automática de Guiones Diarios «¿Chollo o Trampa?» para Telegram Privado (ADMIN).
Coste: 0,00 €/mes.
- Selecciona del catálogo vivo (oportunidades.json) un inmueble REAL abierto con Certificación de Cargas PDF
  (auditado en directo con boe_pdf_auditor.py para sacar hallazgos literales reales).
- Añade 1 alternativa viral del día (Vehículo embargado o Empleo Acceso Libre).
- Genera: gancho de 3 segundos, guión cronometrado de 25 s para grabar pantalla en /analizar,
  copy + hashtags listos para TikTok, Instagram Reels, Facebook y Pinterest.
"""
import html as html_lib
import json
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SITE_URL = "https://radaralertas.com"


def _cargar_catalogo() -> List[Dict]:
    for p in (BASE_DIR / "docs" / "data" / "oportunidades.json", BASE_DIR / "data" / "oportunidades.json"):
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, list) and data:
                    return data
            except Exception:
                pass
    return []


def _seleccionar_inmueble_con_pdf(catalogo: List[Dict], evitar_ids: Optional[set] = None) -> Tuple[Optional[Dict], Optional[Dict]]:
    """
    Busca entre los mejores inmuebles abiertos del catálogo uno que tenga Certificación de Cargas
    o Edicto PDF real con hallazgos literales (probando hasta 8 candidatos en ~5-8s).
    """
    from src.extractores.boe_pdf_auditor import auditar_documentos_boe

    evitar_ids = evitar_ids or set()
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    candidatos = [
        x for x in catalogo
        if x.get("tipo") == "inmueble"
        and str(x.get("expedienteReal") or "").startswith("SUB-")
        and str(x.get("cierreIso") or "2099") > ahora_iso
        and x.get("expedienteReal") not in evitar_ids
    ]
    # Priorizar buenos descuentos y precios llamativos (10.000€ - 120.000€)
    def _score_video(it: Dict) -> tuple:
        dos = it.get("dossier") or {}
        sal = float(dos.get("salidaNum") or 0)
        ah = int(it.get("ahorroNum") or 0)
        en_rango = 1 if (5000 <= sal <= 120000) else 0
        es_viv = 1 if (it.get("subtipo") == "vivienda") else 0
        return (en_rango, es_viv, ah)

    candidatos.sort(key=_score_video, reverse=True)
    pool = candidatos[:18]
    random.shuffle(pool)

    mejor_item = None
    mejor_aud = None
    for cand in pool[:8]:
        exp = str(cand.get("expedienteReal") or "")
        try:
            aud = auditar_documentos_boe(exp, cand.get("dossier") or {})
        except Exception:
            continue
        hallazgos = aud.get("hallazgosPdf") or []
        pdfs = int(aud.get("pdfsAnalizados") or 0)
        if pdfs >= 2 and len(hallazgos) >= 1:
            return cand, aud
        if mejor_item is None or (pdfs > int((mejor_aud or {}).get("pdfsAnalizados") or 0)):
            mejor_item, mejor_aud = cand, aud

    if mejor_item:
        return mejor_item, mejor_aud
    return (candidatos[0], None) if candidatos else (None, None)


def generar_pack_guion_diario(evitar_ids: Optional[set] = None) -> Dict:
    """Genera el pack completo del vídeo del día listo para enviar por Telegram en HTML."""
    catalogo = _cargar_catalogo()
    inm, aud = _seleccionar_inmueble_con_pdf(catalogo, evitar_ids=evitar_ids)

    vehiculos = [x for x in catalogo if x.get("tipo") == "vehiculo"]
    empleos = [x for x in catalogo if x.get("tipo") == "empleo"]
    bonus_veh = random.choice(vehiculos[:6]) if vehiculos else None
    bonus_emp = random.choice(empleos[:5]) if empleos else None

    if not inm:
        return {
            "ok": False,
            "expediente": "",
            "mensaje_html": "⚠️ No se encontraron inmuebles abiertos en el catálogo local para generar el guión de hoy.",
        }

    exp = str(inm.get("expedienteReal") or "")
    dos = inm.get("dossier") or {}
    titulo = str(inm.get("titulo") or "Inmueble en subasta BOE")
    ubicacion = str(inm.get("ubicacion") or "España")
    prov_slug = str(inm.get("provincia") or "madrid")
    prov_bonita = ubicacion.split("•")[0].strip() if "•" in ubicacion else prov_slug.title()
    salida = str(inm.get("precioBoe") or dos.get("salidaFmt") or "Ver BOE")
    tasacion = str(inm.get("precioMercado") or dos.get("tasacionFmt") or "Ver BOE")
    ahorro_num = int(inm.get("ahorroNum") or 0)
    deposito = str(dos.get("depositoFmt") or "5% BOE")
    itp_lbl = str(dos.get("ccaaLabel") or "ITP autonómico")
    url_analizar = f"{SITE_URL}/analizar?id={exp}"
    url_prov = f"{SITE_URL}/subastas/{prov_slug}"

    # Determinar ángulo real según los hallazgos del PDF
    hallazgos = (aud or {}).get("hallazgosPdf") or []
    semaforo = (aud or {}).get("semaforo") or "ambar"
    pdfs_leidos = int((aud or {}).get("pdfsAnalizados") or 0)
    pags_leidas = int((aud or {}).get("paginasAnalizadas") or 0)
    idufir = (aud or {}).get("idufir") or dos.get("idufir") or "No consta"
    juzgado_nom = ((aud or {}).get("juzgado") or {}).get("nombre") or "Juzgado del expediente"

    if hallazgos:
        h0 = hallazgos[0]
        angulo_pdf = f"{h0.get('titulo', 'Hallazgo en PDF')}: «{str(h0.get('extracto', ''))[:120]}»"
        es_trampa = semaforo == "rojo" or any(h.get("nivel") == "danger" for h in hallazgos)
    else:
        angulo_pdf = f"Sin cargas preferentes citadas en el resumen · Confirmar Nota Simple ({itp_lbl})."
        es_trampa = False

    if es_trampa:
        gancho = f"«Este inmueble en {prov_bonita} sale por {salida} (-{ahorro_num}%), pero mira lo que esconde en el PDF del Juzgado…»"
        cierre_veredicto = "Aquí es donde pierde dinero quien puja solo mirando el precio. Por eso siempre hay que leer la Certificación de Cargas."
    else:
        gancho = f"«{salida} por un inmueble tasado en {tasacion} en {prov_bonita} (-{ahorro_num}%). ¿Chollo real o trampa del BOE?»"
        cierre_veredicto = f"Depósito reembolsable {deposito}, ITP {itp_lbl} y cero comisiones de inmobiliaria."

    esc = html_lib.escape
    bloques = [
        f"🎬 <b>GUIÓN DEL DÍA · RADARALERTAS ({datetime.now().strftime('%d/%m/%Y')})</b>",
        f"📌 <b>Expediente elegido:</b> <code>{esc(exp)}</code>",
        f"🏠 <b>{esc(titulo)}</b> ({esc(ubicacion)})",
        f"💶 Salida: <b>{esc(salida)}</b> · Tasación: {esc(tasacion)} (<b>-{ahorro_num}%</b>) · Depósito: {esc(deposito)}",
        f"📄 Auditoría PDF: <b>{pdfs_leidos} PDF(s) / {pags_leidas} págs.</b> · CRU: <code>{esc(idufir)}</code>",
        f"🔎 <b>Dato clave extraído del PDF:</b> {esc(angulo_pdf)}",
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        "🎙️ <b>GUIÓN 25 SEGUNDOS (Graba pantalla en móvil)</b>",
        f"• <b>0–3 s (Gancho):</b> {esc(gancho)}",
        f"• <b>3–10 s (Prueba):</b> Enseña la ficha en <code>subastas.boe.es</code> con tasación {esc(tasacion)} y salida {esc(salida)}.",
        f"• <b>10–19 s (El giro):</b> Pegas el código en <b>radaralertas.com/analizar</b> → en 2 s lee el PDF del Juzgado ({esc(juzgado_nom[:42])}), saca el ITP ({esc(itp_lbl)}) y el semáforo de cargas.",
        f"• <b>19–25 s (CTA):</b> {esc(cierre_veredicto)} Comenta tu provincia y te paso el enlace, o analiza cualquier subasta gratis en <b>radaralertas.com/analizar</b>.",
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        "📝 <b>COPY LISTO (TikTok / Reels / Facebook / Pinterest)</b>",
        f"¿Chollo o trampa del BOE en {esc(prov_bonita)}? 👀\n"
        f"Salida {esc(salida)} vs tasación oficial {esc(tasacion)} (-{ahorro_num}%).\n"
        f"Antes de pujar a ciegas, pasa cualquier enlace por 👉 radaralertas.com/analizar (gratis: lee el PDF de Cargas, saca el ITP y el teléfono del Juzgado).\n"
        f"👇 Comenta tu provincia y te respondo con las subastas activas hoy.\n"
        f"#subastasboe #subastasjudiciales #invertireninmuebles #oportunidadinmobiliaria #{esc(prov_slug.replace('-', ''))}",
        "",
        f"🔗 <b>Abrir directo para grabar pantalla:</b>\n{esc(url_analizar)}",
        f"🗺️ <b>Enlace para responder comentarios de {esc(prov_bonita)}:</b>\n{esc(url_prov)}",
    ]

    # Añadir alternativa rápida (Vehículo o Empleo) para un segundo vídeo si quiere
    extras = []
    if bonus_veh:
        v_exp = bonus_veh.get("expedienteReal", "")
        extras.append(
            f"🚗 <b>Alternativa Vehículo:</b> {esc(bonus_veh.get('titulo'))} · Salida <b>{esc(bonus_veh.get('precioBoe'))}</b> "
            f"(Tasación {esc(bonus_veh.get('precioMercado'))}, {esc(bonus_veh.get('ahorro'))}) → {SITE_URL}/analizar?id={esc(v_exp)}"
        )
    if bonus_emp:
        extras.append(
            f"💼 <b>Alternativa Empleo Viral:</b> {esc(bonus_emp.get('titulo'))} ({esc(bonus_emp.get('precioBoe'))}) → {SITE_URL}/?cat=empleo"
        )
    if extras:
        bloques.append("")
        bloques.append("⚡ <b>IDEAS EXTRA DE HOY:</b>")
        bloques.extend(extras)

    return {
        "ok": True,
        "expediente": exp,
        "url_analizar": url_analizar,
        "pdfs_leidos": pdfs_leidos,
        "hallazgos_count": len(hallazgos),
        "mensaje_html": "\n".join(bloques),
    }


if __name__ == "__main__":
    pack = generar_pack_guion_diario()
    print(f"OK={pack['ok']} | EXP={pack['expediente']} | PDFs={pack.get('pdfs_leidos')} | Hallazgos={pack.get('hallazgos_count')}")
    print(pack["mensaje_html"][:1200])
