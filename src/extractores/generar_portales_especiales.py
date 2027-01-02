# -*- coding: utf-8 -*-
"""
Generador de Portales Especializados de RadarAlertas:
  1. /licitaciones (Color Ámbar #D97706 + Logo Contrato) -> Trabajos a concurso público (BOE Sección 5A)
  2. /ayudas       (Color Violeta #7C3AED + Logo Subvención) -> Ayudas y Subvenciones abiertas (API BDNS)
Coste: 0,00 €/mes. Se ejecuta automáticamente en el cron diario.
"""
import concurrent.futures
import datetime
import html
import json
import re
from pathlib import Path
from typing import Dict, List
import requests
from bs4 import BeautifulSoup

from src.extractores.generar_portal_empleo import detectar_provincia_empleo

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"
LICIT_DIR = DOCS_DIR / "licitaciones"
AYUDAS_DIR = DOCS_DIR / "ayudas"
SITE_URL = "https://radaralertas.com"

URL_BOE_API = "https://www.boe.es/datosabiertos/api/boe/sumario/"
URL_BOE_XML = "https://www.boe.es/diario_boe/xml.php?id="
URL_BDNS_BUSQ = "https://www.infosubvenciones.es/bdnstrans/api/convocatorias/busqueda"
URL_BDNS_DET = "https://www.infosubvenciones.es/bdnstrans/api/convocatorias"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def _fmt_eur(val: float) -> str:
    if not val or val <= 0:
        return "Consultar pliego"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.2f} M€".replace(".", ",")
    return f"{int(round(val)):,} €".replace(",", ".")


def _clasificar_sector_licitacion(txt: str) -> tuple:
    t = txt.lower()
    if any(k in t for k in ["obra", "reforma", "construc", "rehabilit", "asfalt", "paviment", "edific", "arquitect", "albañil", "fontaner"]):
        return "obras", "Obras y Reformas"
    if any(k in t for k in ["informátic", "informatic", "software", "ciberseguridad", "licencia", "desarrollo web", "nube", "cloud", "telecom", "datos", "tic"]):
        return "tech", "Informática y Tech"
    if any(k in t for k in ["limpieza", "mantenimiento", "jardiner", "seguridad", "vigilancia", "climatiz", "ascensor", "conservación"]):
        return "mantenimiento", "Limpieza y Mantenimiento"
    if any(k in t for k in ["transporte", "vehículo", "vehiculo", "logística", "mudanza", "mensajer", "flota", "autobús"]):
        return "transporte", "Transporte y Vehículos"
    if any(k in t for k in ["suministro", "adquisición", "equipamiento", "mobiliario", "material", "vestuario", "energía"]):
        return "suministros", "Suministros"
    return "servicios", "Consultoría y Servicios"


def _enriquecer_licitacion_xml(item: Dict) -> Dict:
    id_boe = item["id_licitacion"]
    importe = 0.0
    plazo_txt = "Consultar pliego"
    try:
        r = requests.get(f"{URL_BOE_XML}{id_boe}", headers=HEADERS, timeout=7)
        if r.status_code == 200 and len(r.text) > 300:
            txt = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
            # Buscar valor estimado o importe de licitación
            m_imp = re.search(r"(?:valor\s+estimado|importe\s+total|presupuesto\s+base)[^\d]{0,45}([\d\.]+(?:,\d{2})?)\s*(?:euros|€)", txt, re.I)
            if not m_imp:
                m_imp = re.search(r"([\d\.]{5,15}(?:,\d{2})?)\s*(?:euros|€)", txt, re.I)
            if m_imp:
                raw_n = m_imp.group(1).replace(".", "").replace(",", ".")
                try:
                    val = float(raw_n)
                    if 1000 <= val <= 500_000_000:
                        importe = val
                except ValueError:
                    pass
            m_plz = re.search(r"(?:hasta\s+las\s+[\d:]+\s+horas\s+del\s+|plazo[^\.\n]{0,35}?)(\d{1,2}\s+de\s+[a-z]+\s+de\s+202\d|\d{2}/\d{2}/202\d)", txt, re.I)
            if m_plz:
                plazo_txt = m_plz.group(1).strip()
    except Exception:
        pass

    sector_slug, sector_lbl = _clasificar_sector_licitacion(item["titulo"])
    prov_slug, prov_nombre = detectar_provincia_empleo(item["titulo"], item["organismo"])
    es_pyme = (0 < importe <= 120_000) or (importe == 0 and sector_slug in ("obras", "mantenimiento", "tech", "servicios"))

    tit = re.sub(r"^Anuncio de licitación de:\s*", "", item["titulo"], flags=re.I).strip()
    if len(tit) > 145:
        tit = tit[:142].rsplit(" ", 1)[0] + "…"

    item.update({
        "titulo_limpio": tit,
        "sector_slug": sector_slug,
        "sector_label": sector_lbl,
        "provincia_slug": prov_slug,
        "provincia_nombre": prov_nombre,
        "importe_num": round(importe, 2),
        "importe_fmt": _fmt_eur(importe),
        "es_pyme": bool(es_pyme),
        "plazo_limite": plazo_txt,
    })
    return item


def extraer_licitaciones_portal(dias_atras: int = 12, max_items: int = 60) -> List[Dict]:
    hoy = datetime.date.today()
    fechas = [(hoy - datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range(0, dias_atras)]
    candidatos = []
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
            s5a = next((s for s in secciones if s.get("codigo") == "5A"), None)
            if not s5a:
                continue
            depts = s5a.get("departamento", [])
            if isinstance(depts, dict):
                depts = [depts]
            for dep in depts:
                org = dep.get("nombre", "Administración Pública")
                items = dep.get("item", [])
                if isinstance(items, dict):
                    items = [items]
                for it in items:
                    id_boe = it.get("identificador", "")
                    if not id_boe or id_boe in vistos:
                        continue
                    tit = it.get("titulo", "")
                    tl = tit.lower()
                    if ("licitación" not in tl and "licitacion" not in tl) or any(b in tl for b in ["formalización", "formalizacion", "adjudicación", "adjudicacion", "desierto", "corrección"]):
                        continue
                    vistos.add(id_boe)
                    candidatos.append({
                        "id_licitacion": id_boe,
                        "organismo": org,
                        "titulo": tit,
                        "fecha_publicacion": f,
                        "url_html": f"https://www.boe.es/diario_boe/txt.php?id={id_boe}",
                        "url_pdf": it.get("url_pdf", {}).get("texto", f"https://www.boe.es/diario_boe/txt.php?id={id_boe}"),
                    })
        except Exception as e:
            print(f"⚠️ Error sumario BOE 5A {f}: {e}")
        if len(candidatos) >= max_items:
            break

    seleccion = candidatos[:max_items]
    print(f"📋 Enriqueciendo {len(seleccion)} licitaciones reales (BOE 5A)...", flush=True)
    res_list = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(_enriquecer_licitacion_xml, c) for c in seleccion]
        try:
            for f in concurrent.futures.as_completed(futs, timeout=28):
                try:
                    res_list.append(f.result(timeout=1))
                except Exception:
                    pass
        except concurrent.futures.TimeoutError:
            pass
    res_list.sort(key=lambda x: (not x["es_pyme"], x["importe_num"] == 0, -x["importe_num"]))
    print(f"✅ Licitaciones listas: {len(res_list)} (Pyme/Autónomos: {sum(1 for x in res_list if x['es_pyme'])})")
    return res_list


def _clasificar_perfil_ayuda(txt: str) -> tuple:
    t = txt.lower()
    if any(k in t for k in ["autónom", "autonom", "pyme", "empresa", "emprend", "comercio", "digitaliz", "industria", "contratación", "export"]):
        return "autonomos", "Autónomos y Pymes"
    if any(k in t for k in ["vivienda", "alquiler", "joven", "jóven", "rehabilit", "eficiencia energética", "solar", "autoconsumo"]):
        return "vivienda", "Vivienda y Jóvenes"
    if any(k in t for k in ["agricul", "ganader", "pesca", "rural", "agrari", "olivar", "viñedo", "forestal"]):
        return "agro", "Agro y Medio Rural"
    if any(k in t for k in ["beca", "estudian", "universit", "investig", "cultura", "deporte", "formación", "i+d"]):
        return "becas", "Becas, Cultura e I+D"
    return "familias", "Familias y Ciudadanos"


def _fetch_bdns_detail(c: Dict):
    num_conv = c.get("numeroConvocatoria")
    if not num_conv:
        return None
    try:
        r = requests.get(URL_BDNS_DET, params={"numConv": num_conv, "vpd": "GE"}, headers=HEADERS, timeout=7)
        if r.status_code != 200:
            return None
        det = r.json()
        if not det.get("abierto", False):
            return None
        fecha_fin = str(det.get("fechaFinSolicitud") or "")[:10]
        if len(fecha_fin) == 10 and fecha_fin.count("-") == 2:
            try:
                if datetime.date.fromisoformat(fecha_fin) < datetime.date.today():
                    return None
            except ValueError:
                pass
        desc = str(det.get("descripcion") or c.get("descripcion") or "").strip()
        fin = str(det.get("descripcionFinalidad") or "").strip()
        blob = f"{desc} {fin}".lower()
        if any(b in blob for b in ["nominativa", "concesión directa", "subvención directa", "convenio", "cofradía", "hermandad"]):
            return None
        pres = float(det.get("presupuestoTotal") or 0)
        org_d = det.get("organo") or {}
        org = org_d.get("nivel2") or org_d.get("nivel3") or org_d.get("nivel1") or "Administración Pública"
        ambito = org_d.get("nivel1") or "España"
        perfil_slug, perfil_lbl = _clasificar_perfil_ayuda(f"{desc} {fin} {org}")
        tit = desc[:145].rsplit(" ", 1)[0] + "…" if len(desc) > 145 else desc
        return {
            "id_ayuda": f"BDNS-{num_conv}",
            "num_conv": str(num_conv),
            "titulo_limpio": tit or "Subvención Pública Oficial",
            "organismo": str(org),
            "ambito": str(ambito),
            "perfil_slug": perfil_slug,
            "perfil_label": perfil_lbl,
            "presupuesto_num": pres,
            "presupuesto_fmt": _fmt_eur(pres),
            "fecha_fin": fecha_fin or "Ver convocatoria",
            "url_oficial": f"https://www.infosubvenciones.es/bdnstrans/GE/es/convocatorias/{num_conv}",
        }
    except Exception:
        return None


def extraer_ayudas_portal(max_items: int = 50) -> List[Dict]:
    hoy = datetime.date.today()
    por_id: Dict[str, Dict] = {}

    # 1. Cargar caché previa de ayudas abiertas y no caducadas (evita caer a 3 en días flojos de BDNS)
    prev_path = DOCS_DIR / "data" / "ayudas.json"
    if prev_path.exists():
        try:
            for prev in json.loads(prev_path.read_text(encoding="utf-8")):
                ff = str(prev.get("fecha_fin") or "")[:10]
                if len(ff) == 10 and ff.count("-") == 2:
                    try:
                        if datetime.date.fromisoformat(ff) < hoy:
                            continue
                    except ValueError:
                        pass
                aid = prev.get("id_ayuda")
                if aid:
                    por_id[aid] = prev
        except Exception:
            pass

    # 2. Escanear 6 páginas recientes de BDNS (150 convocatorias) en paralelo
    raw = []
    for page in range(6):
        try:
            r = requests.get(URL_BDNS_BUSQ, params={"page": page, "size": 25}, headers=HEADERS, timeout=7)
            if r.status_code == 200:
                raw.extend(r.json().get("content", []))
        except Exception as e:
            print(f"⚠️ Error BDNS página {page}: {e}")
            break

    print(f"💶 Analizando {min(len(raw), 80)} convocatorias BDNS en paralelo (caché vigente: {len(por_id)})...", flush=True)
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=8)
    try:
        futs = [ex.submit(_fetch_bdns_detail, c) for c in raw[:80]]
        for f in concurrent.futures.as_completed(futs, timeout=22):
            try:
                res = f.result(timeout=1)
                if res:
                    por_id[res["id_ayuda"]] = res
            except Exception:
                pass
    except concurrent.futures.TimeoutError:
        pass
    finally:
        ex.shutdown(wait=False, cancel_futures=True)

    abiertas = list(por_id.values())
    abiertas.sort(key=lambda x: -float(x.get("presupuesto_num") or 0))
    abiertas = abiertas[:max_items]
    print(f"✅ Ayudas y Subvenciones ABIERTAS listas: {len(abiertas)}", flush=True)
    return abiertas


def _portal_switcher_html(active_portal: str) -> str:
    tabs = [
        ("subastas", "/", "Subastas", "#1D4ED8"),
        ("empleo", "/empleo", "Empleo", "#059669"),
        ("licitaciones", "/licitaciones", "Concursos", "#D97706"),
        ("ayudas", "/ayudas", "Ayudas", "#7C3AED"),
    ]
    out = ['<div class="portal-switch" aria-label="Cambiar portal">']
    for key, href, lbl, col in tabs:
        act = " active" if key == active_portal else ""
        out.append(f'<a href="{href}" class="portal-tab{act}"><span class="pdot" style="background:{col};"></span>{lbl}</a>')
    out.append("</div>")
    return "".join(out)


def _base_css(accent: str, accent_bg: str, accent_ink: str) -> str:
    return f"""
        :root {{
            --bg: #F8FAFC; --surface: #FFFFFF; --surface-subtle: #F1F5F9;
            --border: #E2E8F0; --border-strong: #CBD5E1;
            --ink: #0F172A; --text-secondary: #475569; --text-muted: #64748B;
            --accent: {accent}; --accent-bg: {accent_bg}; --accent-ink: {accent_ink};
            --primary: #1D4ED8;
        }}
        body.theme-dark {{
            --bg: #0B1120; --surface: #111827; --surface-subtle: #1E293B;
            --border: #1F2937; --border-strong: #334155;
            --ink: #F8FAFC; --text-secondary: #CBD5E1; --text-muted: #94A3B8;
            --accent-bg: rgba(255,255,255,0.08); --accent-ink: #F8FAFC;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        html, body {{ max-width: 100%; overflow-x: clip; scroll-behavior: smooth; }}
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg); color: var(--ink); min-height: 100vh; line-height: 1.55;
            -webkit-font-smoothing: antialiased;
        }}
        header {{
            position: sticky; top: 0; z-index: 60; height: 64px;
            background: var(--surface); border-bottom: 1px solid var(--border);
            display: flex; align-items: center;
        }}
        .nav-wrap {{
            width: 100%; max-width: 1200px; margin: 0 auto; padding: 0 20px;
            display: flex; align-items: center; justify-content: space-between; gap: 12px;
        }}
        .brand {{
            display: inline-flex; align-items: center; gap: 9px; text-decoration: none;
            color: var(--ink); font-weight: 800; font-size: 16px; letter-spacing: -0.02em;
        }}
        .brand-mark {{
            width: 32px; height: 32px; border-radius: 9px; background: var(--accent); color: #fff;
            display: inline-flex; align-items: center; justify-content: center;
        }}
        .portal-switch {{
            display: inline-flex; background: var(--surface-subtle); border: 1px solid var(--border);
            border-radius: 10px; padding: 3px; gap: 3px; overflow-x: auto;
        }}
        .portal-tab {{
            display: inline-flex; align-items: center; gap: 6px; padding: 6px 11px; border-radius: 7px;
            font-size: 13px; font-weight: 600; text-decoration: none; color: var(--text-secondary); white-space: nowrap;
        }}
        .portal-tab.active {{ background: var(--surface); color: var(--ink); box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
        .pdot {{ width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }}
        .nav-actions {{ display: flex; align-items: center; gap: 8px; }}
        .icon-btn {{
            width: 34px; height: 34px; border-radius: 8px; border: 1px solid var(--border);
            background: var(--surface); color: var(--text-secondary); cursor: pointer;
            display: inline-flex; align-items: center; justify-content: center;
        }}
        .btn-accent-nav {{
            padding: 8px 13px; border-radius: 8px; background: var(--accent); color: #fff;
            text-decoration: none; font-size: 13px; font-weight: 700; white-space: nowrap;
        }}

        .wrap {{ max-width: 1180px; margin: 0 auto; padding: 32px 20px 72px; }}
        .hero {{
            background: var(--surface); border: 1px solid var(--border); border-top: 4px solid var(--accent);
            border-radius: 20px; padding: 30px; margin-bottom: 24px;
        }}
        .pill-top {{
            display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 999px;
            background: var(--accent-bg); color: var(--accent-ink); font-size: 12px; font-weight: 700; margin-bottom: 12px;
        }}
        h1 {{ font-size: clamp(26px, 4vw, 38px); font-weight: 800; line-height: 1.15; letter-spacing: -0.025em; margin-bottom: 10px; }}
        .hero-sub {{ color: var(--text-secondary); font-size: 15.5px; max-width: 780px; margin-bottom: 20px; }}
        .kpi-row {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }}
        .kpi-card {{ background: var(--surface-subtle); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; }}
        .kpi-val {{ font-size: 24px; font-weight: 800; color: var(--ink); line-height: 1.1; }}
        .kpi-lbl {{ font-size: 12px; color: var(--text-muted); margin-top: 4px; font-weight: 500; }}

        .controls-box {{
            background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
            padding: 18px; margin-bottom: 20px; display: grid; gap: 14px;
        }}
        .search-grid {{ display: grid; grid-template-columns: 1.6fr 1fr 1fr; gap: 10px; }}
        .ctrl-input, .ctrl-select {{
            width: 100%; height: 42px; padding: 0 12px; border-radius: 10px;
            border: 1px solid var(--border-strong); background: var(--bg); color: var(--ink);
            font-size: 14px; font-family: inherit;
        }}
        .chips-row {{ display: flex; flex-wrap: wrap; gap: 8px; }}
        .chip {{
            padding: 7px 13px; border-radius: 999px; border: 1px solid var(--border);
            background: var(--surface-subtle); color: var(--text-secondary);
            font-size: 13px; font-weight: 600; cursor: pointer;
        }}
        .chip.active, .chip:hover {{ background: var(--accent); color: #fff; border-color: var(--accent); }}

        .cards-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }}
        .item-card {{
            background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
            padding: 20px; display: flex; flex-direction: column; justify-content: space-between; gap: 14px;
            transition: border-color 140ms, transform 140ms;
        }}
        .item-card:hover {{ border-color: var(--accent); transform: translateY(-1px); }}
        .badges {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }}
        .b {{ font-size: 11.5px; font-weight: 700; padding: 3px 9px; border-radius: 999px; }}
        .b-acc {{ background: var(--accent-bg); color: var(--accent-ink); }}
        .b-muted {{ background: var(--surface-subtle); color: var(--text-secondary); }}
        .org {{ font-size: 12px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; margin-bottom: 4px; }}
        .title {{ font-size: 16px; font-weight: 800; line-height: 1.32; margin-bottom: 10px; }}
        .facts {{
            display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;
            background: var(--surface-subtle); border-radius: 12px; padding: 11px 12px; font-size: 12.5px;
        }}
        .flbl {{ color: var(--text-muted); display: block; font-size: 11px; font-weight: 600; }}
        .fval {{ color: var(--ink); font-weight: 700; }}
        .checklist {{ border-top: 1px dashed var(--border); padding-top: 10px; font-size: 12.5px; color: var(--text-secondary); }}
        .checklist summary {{ cursor: pointer; font-weight: 700; color: var(--accent); list-style: none; }}
        .checklist ol {{ margin: 8px 0 0 18px; display: grid; gap: 4px; }}
        .actions {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }}
        .btn-main {{
            flex: 1; text-align: center; padding: 10px 12px; border-radius: 9px;
            background: var(--accent); color: #fff; text-decoration: none; font-size: 13px; font-weight: 700;
        }}
        .btn-sec {{
            padding: 10px 12px; border-radius: 9px; border: 1px solid var(--border-strong);
            background: var(--surface); color: var(--ink); text-decoration: none; font-size: 12.5px; font-weight: 600;
        }}

        .alert-box {{
            margin-top: 32px; background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            color: #F8FAFC; border-radius: 20px; padding: 28px;
            display: grid; grid-template-columns: 1.2fr 1fr; gap: 22px; align-items: center;
        }}
        .alert-box h2 {{ font-size: 22px; font-weight: 800; margin-bottom: 6px; }}
        .alert-box p {{ color: #CBD5E1; font-size: 14.5px; }}
        .alert-form {{ display: grid; gap: 10px; }}
        .alert-form input {{
            height: 42px; padding: 0 12px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.2);
            background: rgba(255,255,255,0.08); color: #fff; font-size: 14px;
        }}
        .alert-form button {{
            height: 44px; border: none; border-radius: 10px; background: var(--accent); color: #fff;
            font-weight: 800; font-size: 14.5px; cursor: pointer;
        }}
        .alert-msg {{ font-size: 13px; font-weight: 600; min-height: 18px; color: #34D399; }}

        footer {{ border-top: 1px solid var(--border); padding: 28px 20px; text-align: center; color: var(--text-muted); font-size: 13px; }}
        footer a {{ color: var(--text-secondary); text-decoration: none; margin: 0 10px; }}

        @media (max-width: 900px) {{
            .kpi-row, .search-grid, .cards-grid, .alert-box {{ grid-template-columns: 1fr; }}
            .btn-accent-nav {{ display: none; }}
        }}
    """


def render_licitaciones_portal(items: List[Dict], fecha_hoy: str) -> str:
    n_tot = len(items)
    n_pyme = sum(1 for x in items if x["es_pyme"])
    n_obras = sum(1 for x in items if x["sector_slug"] == "obras")
    logo_svg = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="9" y1="15" x2="15" y2="15"/><line x1="9" y1="11" x2="12" y2="11"/></svg>'
    data_json = json.dumps(items, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Licitaciones y Trabajos a Concurso Público Abiertos Hoy ({n_tot}) | RadarAlertas</title>
    <meta name="description" content="Buscador diario de trabajos y contratos públicos a concurso en el BOE y PLACE para autónomos y pymes: obras, limpieza, informática, suministros y servicios.">
    <link rel="canonical" href="{SITE_URL}/licitaciones">
    <link rel="icon" type="image/png" href="/assets/icon-192.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
    <script defer src="/_vercel/insights/script.js"></script>
    <style>{_base_css('#D97706', '#FFFBEB', '#92400E')}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
    <header>
        <div class="nav-wrap">
            <a href="/licitaciones" class="brand">
                <span class="brand-mark">{logo_svg}</span>
                RadarConcursos
            </a>
            {_portal_switcher_html("licitaciones")}
            <div class="nav-actions">
                <button class="icon-btn" id="themeToggle" title="Cambiar tema">🌓</button>
                <a href="#alerta-licit" class="btn-accent-nav">Alerta gratis</a>
            </div>
        </div>
    </header>
    <main class="wrap">
        <section class="hero">
            <span class="pill-top">Actualizado hoy ({fecha_hoy}) · BOE Sección 5A &amp; Contratación Pública</span>
            <h1>Trabajos a Concurso Público y Licitaciones para Pymes y Autónomos</h1>
            <p class="hero-sub">Contratos oficiales de obras, reformas, limpieza, informática, suministros y servicios abiertos hoy en España, filtrados por gremio y presupuesto para que no te pierdas oportunidades en PLACE.</p>
            <div class="kpi-row">
                <div class="kpi-card"><div class="kpi-val">{n_tot}</div><div class="kpi-lbl">Licitaciones abiertas hoy</div></div>
                <div class="kpi-card"><div class="kpi-val">{n_pyme}</div><div class="kpi-lbl">Accesibles Pymes / Autónomos</div></div>
                <div class="kpi-card"><div class="kpi-val">{n_obras}</div><div class="kpi-lbl">Obras y Reformas</div></div>
            </div>
        </section>

        <section class="controls-box">
            <div class="search-grid">
                <input type="search" id="qSearch" class="ctrl-input" placeholder="Buscar gremio, organismo o ciudad (ej. limpieza, obra, informática)..." oninput="render()">
                <select id="sectorSel" class="ctrl-select" onchange="render()">
                    <option value="todos">Todos los gremios</option>
                    <option value="obras">Obras y Reformas</option>
                    <option value="mantenimiento">Limpieza y Mantenimiento</option>
                    <option value="tech">Informática y Tech</option>
                    <option value="suministros">Suministros y Material</option>
                    <option value="transporte">Transporte y Vehículos</option>
                    <option value="servicios">Consultoría y Servicios</option>
                </select>
                <select id="sortSel" class="ctrl-select" onchange="render()">
                    <option value="pyme">Ordenar: Destacados Pyme</option>
                    <option value="imp_asc">Menor presupuesto</option>
                    <option value="imp_desc">Mayor presupuesto</option>
                </select>
            </div>
            <div class="chips-row">
                <button type="button" class="chip active" onclick="setChip('todos',this)">Todos ({n_tot})</button>
                <button type="button" class="chip" onclick="setChip('pyme',this)">Accesibles Pymes ({n_pyme})</button>
                <button type="button" class="chip" onclick="setChip('obras',this)">Obras y Reformas</button>
                <button type="button" class="chip" onclick="setChip('tech',this)">Informática / Tech</button>
                <button type="button" class="chip" onclick="setChip('mantenimiento',this)">Limpieza y Mantenimiento</button>
            </div>
        </section>

        <p style="font-size:13.5px;color:var(--text-secondary);margin-bottom:14px;">Mostrando <strong id="cnt">{n_tot}</strong> concursos públicos abiertos</p>
        <section class="cards-grid" id="grid"></section>

        <section class="alert-box" id="alerta-licit">
            <div>
                <h2>Recibe los concursos nuevos de tu sector cada mañana</h2>
                <p>Evita entrar cada día a buscar en el BOE o PLACE. Te avisamos gratis por email en cuanto salga un contrato público nuevo.</p>
            </div>
            <form class="alert-form" id="alertForm">
                <input type="email" id="alEmail" required placeholder="tu@empresa.com (baja en 1 clic)">
                <button type="submit" id="alBtn">Activar alerta de licitaciones gratis →</button>
                <div class="alert-msg" id="alMsg"></div>
            </form>
        </section>
    </main>
    <footer>
        <p>© 2026 RadarAlertas · <a href="/">Subastas BOE</a> · <a href="/empleo">Empleo Público</a> · <a href="/licitaciones">Concursos</a> · <a href="/ayudas">Ayudas</a> · <a href="/legal">Aviso Legal</a></p>
    </footer>
    <script>
        if (localStorage.getItem('radar_theme') === 'dark') document.body.classList.add('theme-dark');
        document.getElementById('themeToggle').addEventListener('click', () => {{
            document.body.classList.toggle('theme-dark');
            localStorage.setItem('radar_theme', document.body.classList.contains('theme-dark') ? 'dark' : 'light');
        }});
        const DATA = {data_json};
        let chip = 'todos';
        const esc = s => String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
        function setChip(v, b) {{ chip = v; document.querySelectorAll('.chip').forEach(x=>x.classList.remove('active')); b.classList.add('active'); render(); }}
        function render() {{
            const q = (document.getElementById('qSearch').value||'').toLowerCase().trim();
            const sec = document.getElementById('sectorSel').value;
            const sort = document.getElementById('sortSel').value;
            let list = DATA.filter(x => {{
                if (sec !== 'todos' && x.sector_slug !== sec) return false;
                if (chip === 'pyme' && !x.es_pyme) return false;
                if (['obras','tech','mantenimiento'].includes(chip) && x.sector_slug !== chip) return false;
                if (q && !`${{x.titulo_limpio}} ${{x.organismo}} ${{x.sector_label}} ${{x.provincia_nombre}}`.toLowerCase().includes(q)) return false;
                return true;
            }});
            if (sort === 'imp_asc') list.sort((a,b)=>(a.importe_num||9e12)-(b.importe_num||9e12));
            if (sort === 'imp_desc') list.sort((a,b)=>(b.importe_num||0)-(a.importe_num||0));
            document.getElementById('cnt').textContent = list.length;
            document.getElementById('grid').innerHTML = list.map(x => `
                <article class="item-card">
                    <div>
                        <div class="badges">
                            <span class="b b-acc">${{esc(x.sector_label)}}</span>
                            ${{x.es_pyme ? '<span class="b b-muted">Apto Pyme / Autónomo</span>' : ''}}
                            <span class="b b-muted">${{esc(x.provincia_nombre)}}</span>
                        </div>
                        <div class="org">${{esc(x.organismo)}} · ${{esc(x.id_licitacion)}}</div>
                        <h2 class="title">${{esc(x.titulo_limpio)}}</h2>
                        <div class="facts">
                            <div><span class="flbl">Valor estimado / Presupuesto</span><span class="fval">${{esc(x.importe_fmt)}}</span></div>
                            <div><span class="flbl">Plazo / Publicación</span><span class="fval">${{esc(x.plazo_limite)}}</span></div>
                        </div>
                    </div>
                    <div>
                        <details class="checklist">
                            <summary>▸ Cómo presentarte en 3 pasos</summary>
                            <ol>
                                <li>Abre el anuncio oficial del BOE y descarga los pliegos en <strong>contrataciondelestado.es (PLACE)</strong>.</li>
                                <li>Comprueba la solvencia técnica/económica y prepara tu certificado digital de empresa o autónomo.</li>
                                <li>Sube tu oferta telemática antes de la fecha límite del pliego.</li>
                            </ol>
                        </details>
                        <div class="actions">
                            <a href="${{esc(x.url_html)}}" target="_blank" rel="noopener noreferrer" class="btn-main">Ver anuncio oficial BOE →</a>
                            <a href="https://contrataciondelestado.es/" target="_blank" rel="noopener noreferrer" class="btn-sec">Portal PLACE</a>
                        </div>
                    </div>
                </article>`).join('') || '<div style="grid-column:1/-1;text-align:center;padding:40px;color:var(--text-secondary);">No hay licitaciones con ese filtro hoy.</div>';
        }}
        document.getElementById('alertForm').addEventListener('submit', async e => {{
            e.preventDefault();
            const email = document.getElementById('alEmail').value.trim();
            const msg = document.getElementById('alMsg');
            msg.textContent = 'Activando alerta...';
            try {{
                const r = await fetch('https://radar-alertas-bot.onrender.com/api/alertas', {{
                    method:'POST', headers:{{'Content-Type':'application/json'}},
                    body: JSON.stringify({{destino: email, canal: 'email', provincia:'todas', tipo:'licitacion', presupuesto_max:0}})
                }});
                msg.textContent = r.ok ? '✓ ¡Alerta de licitaciones activada!' : '⚠️ Inténtalo en unos segundos.';
            }} catch(_) {{ msg.textContent = '⚠️ Servidor despertando, reintenta en 5s.'; }}
        }});
        render();
    </script>
    <script src="/assets/radar-tracker.js" defer></script>
</body>
</html>
"""


def render_ayudas_portal(items: List[Dict], fecha_hoy: str) -> str:
    n_tot = len(items)
    n_aut = sum(1 for x in items if x["perfil_slug"] == "autonomos")
    n_viv = sum(1 for x in items if x["perfil_slug"] == "vivienda")
    logo_svg = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><circle cx="12" cy="12" r="9"/><path d="M14.5 9.5a3.5 3.5 0 0 0-5.5 2.5 3.5 3.5 0 0 0 5.5 2.5"/><line x1="7" y1="10.5" x2="13" y2="10.5"/><line x1="7" y1="13.5" x2="13" y2="13.5"/></svg>'
    data_json = json.dumps(items, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ayudas y Subvenciones Públicas Abiertas Hoy ({n_tot}) | RadarAlertas</title>
    <meta name="description" content="Buscador diario de subvenciones y ayudas a fondo perdido abiertas en España (BDNS): autónomos, pymes, alquiler jóvenes, familias, agro y becas.">
    <link rel="canonical" href="{SITE_URL}/ayudas">
    <link rel="icon" type="image/png" href="/assets/icon-192.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
    <script defer src="/_vercel/insights/script.js"></script>
    <style>{_base_css('#7C3AED', '#F5F3FF', '#5B21B6')}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
    <header>
        <div class="nav-wrap">
            <a href="/ayudas" class="brand">
                <span class="brand-mark">{logo_svg}</span>
                RadarAyudas
            </a>
            {_portal_switcher_html("ayudas")}
            <div class="nav-actions">
                <button class="icon-btn" id="themeToggle" title="Cambiar tema">🌓</button>
                <a href="#alerta-ayuda" class="btn-accent-nav">Alerta gratis</a>
            </div>
        </div>
    </header>
    <main class="wrap">
        <section class="hero">
            <span class="pill-top">Actualizado hoy ({fecha_hoy}) · Base de Datos Nacional de Subvenciones (BDNS)</span>
            <h1>Subvenciones y Ayudas Públicas Abiertas Hoy en España</h1>
            <p class="hero-sub">Ayudas a fondo perdido con plazo abierto filtradas por beneficiario (autónomos, vivienda, familias, agro y becas), con presupuesto total y enlace directo al expediente oficial de Hacienda (BDNS).</p>
            <div class="kpi-row">
                <div class="kpi-card"><div class="kpi-val">{n_tot}</div><div class="kpi-lbl">Subvenciones abiertas hoy</div></div>
                <div class="kpi-card"><div class="kpi-val">{n_aut}</div><div class="kpi-lbl">Autónomos y Pymes</div></div>
                <div class="kpi-card"><div class="kpi-val">{n_viv}</div><div class="kpi-lbl">Vivienda y Jóvenes</div></div>
            </div>
        </section>

        <section class="controls-box">
            <div class="search-grid">
                <input type="search" id="qSearch" class="ctrl-input" placeholder="Buscar ayuda, comunidad o tema (ej. alquiler, autónomo, solar, beca)..." oninput="render()">
                <select id="perfilSel" class="ctrl-select" onchange="render()">
                    <option value="todos">Todos los perfiles</option>
                    <option value="autonomos">Autónomos y Pymes</option>
                    <option value="vivienda">Vivienda y Jóvenes</option>
                    <option value="familias">Familias y Ciudadanos</option>
                    <option value="agro">Agro y Medio Rural</option>
                    <option value="becas">Becas, Cultura e I+D</option>
                </select>
                <select id="sortSel" class="ctrl-select" onchange="render()">
                    <option value="pres_desc">Ordenar: Mayor dotación</option>
                    <option value="fecha_asc">Cierre más próximo</option>
                </select>
            </div>
            <div class="chips-row">
                <button type="button" class="chip active" onclick="setChip('todos',this)">Todas ({n_tot})</button>
                <button type="button" class="chip" onclick="setChip('autonomos',this)">Autónomos y Pymes ({n_aut})</button>
                <button type="button" class="chip" onclick="setChip('vivienda',this)">Vivienda y Jóvenes ({n_viv})</button>
                <button type="button" class="chip" onclick="setChip('familias',this)">Familias</button>
                <button type="button" class="chip" onclick="setChip('becas',this)">Becas e I+D</button>
            </div>
        </section>

        <p style="font-size:13.5px;color:var(--text-secondary);margin-bottom:14px;">Mostrando <strong id="cnt">{n_tot}</strong> ayudas y subvenciones con plazo abierto</p>
        <section class="cards-grid" id="grid"></section>

        <section class="alert-box" id="alerta-ayuda">
            <div>
                <h2>Muchas ayudas se agotan por orden de llegada</h2>
                <p>Activa la alerta gratuita por email y recibe cada mañana las nuevas subvenciones abiertas antes de que se acabe el fondo.</p>
            </div>
            <form class="alert-form" id="alertForm">
                <input type="email" id="alEmail" required placeholder="tu@email.com (baja en 1 clic)">
                <button type="submit" id="alBtn">Activar alerta de ayudas gratis →</button>
                <div class="alert-msg" id="alMsg"></div>
            </form>
        </section>
    </main>
    <footer>
        <p>© 2026 RadarAlertas · <a href="/">Subastas BOE</a> · <a href="/empleo">Empleo Público</a> · <a href="/licitaciones">Concursos</a> · <a href="/ayudas">Ayudas</a> · <a href="/legal">Aviso Legal</a></p>
    </footer>
    <script>
        if (localStorage.getItem('radar_theme') === 'dark') document.body.classList.add('theme-dark');
        document.getElementById('themeToggle').addEventListener('click', () => {{
            document.body.classList.toggle('theme-dark');
            localStorage.setItem('radar_theme', document.body.classList.contains('theme-dark') ? 'dark' : 'light');
        }});
        const DATA = {data_json};
        let chip = 'todos';
        const esc = s => String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
        function setChip(v, b) {{ chip = v; document.querySelectorAll('.chip').forEach(x=>x.classList.remove('active')); b.classList.add('active'); render(); }}
        function render() {{
            const q = (document.getElementById('qSearch').value||'').toLowerCase().trim();
            const pf = document.getElementById('perfilSel').value;
            const sort = document.getElementById('sortSel').value;
            let list = DATA.filter(x => {{
                if (pf !== 'todos' && x.perfil_slug !== pf) return false;
                if (chip !== 'todos' && x.perfil_slug !== chip) return false;
                if (q && !`${{x.titulo_limpio}} ${{x.organismo}} ${{x.ambito}} ${{x.perfil_label}}`.toLowerCase().includes(q)) return false;
                return true;
            }});
            if (sort === 'fecha_asc') list.sort((a,b)=>String(a.fecha_fin||'2099').localeCompare(String(b.fecha_fin||'2099')));
            if (sort === 'pres_desc') list.sort((a,b)=>(b.presupuesto_num||0)-(a.presupuesto_num||0));
            document.getElementById('cnt').textContent = list.length;
            document.getElementById('grid').innerHTML = list.map(x => `
                <article class="item-card">
                    <div>
                        <div class="badges">
                            <span class="b b-acc">${{esc(x.perfil_label)}}</span>
                            <span class="b b-muted">${{esc(x.ambito)}}</span>
                            <span class="b b-muted">${{esc(x.id_ayuda)}}</span>
                        </div>
                        <div class="org">${{esc(x.organismo)}}</div>
                        <h2 class="title">${{esc(x.titulo_limpio)}}</h2>
                        <div class="facts">
                            <div><span class="flbl">Dotación total</span><span class="fval">${{esc(x.presupuesto_fmt)}}</span></div>
                            <div><span class="flbl">Fin de plazo</span><span class="fval">${{esc(x.fecha_fin)}}</span></div>
                        </div>
                    </div>
                    <div>
                        <details class="checklist">
                            <summary>▸ Cómo solicitarla en 3 pasos</summary>
                            <ol>
                                <li>Abre la ficha oficial de la BDNS y verifica que cumples los requisitos de beneficiario.</li>
                                <li>Ten al día tu certificado digital / Cl@ve y estar al corriente con Hacienda y Seguridad Social.</li>
                                <li>Presenta la solicitud telemática en la sede electrónica antes del <strong>${{esc(x.fecha_fin)}}</strong>.</li>
                            </ol>
                        </details>
                        <div class="actions">
                            <a href="${{esc(x.url_oficial)}}" target="_blank" rel="noopener noreferrer" class="btn-main">Ver ficha oficial BDNS →</a>
                        </div>
                    </div>
                </article>`).join('') || '<div style="grid-column:1/-1;text-align:center;padding:40px;color:var(--text-secondary);">No hay subvenciones con ese filtro hoy.</div>';
        }}
        document.getElementById('alertForm').addEventListener('submit', async e => {{
            e.preventDefault();
            const email = document.getElementById('alEmail').value.trim();
            const msg = document.getElementById('alMsg');
            msg.textContent = 'Activando alerta...';
            try {{
                const r = await fetch('https://radar-alertas-bot.onrender.com/api/alertas', {{
                    method:'POST', headers:{{'Content-Type':'application/json'}},
                    body: JSON.stringify({{destino: email, canal: 'email', provincia:'todas', tipo:'ayuda', presupuesto_max:0}})
                }});
                msg.textContent = r.ok ? '✓ ¡Alerta de subvenciones activada!' : '⚠️ Inténtalo en unos segundos.';
            }} catch(_) {{ msg.textContent = '⚠️ Servidor despertando, reintenta en 5s.'; }}
        }});
        render();
    </script>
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


def generar_portales_licitaciones_y_ayudas():
    LICIT_DIR.mkdir(parents=True, exist_ok=True)
    AYUDAS_DIR.mkdir(parents=True, exist_ok=True)
    fecha_hoy = datetime.date.today().strftime("%d/%m/%Y")

    licits = extraer_licitaciones_portal(dias_atras=12, max_items=60)
    if not licits:
        prev_l = _cargar_json_previo((DOCS_DIR / "data" / "licitaciones.json", BASE_DIR / "data" / "licitaciones.json"))
        if prev_l:
            print(f"⚠️ Licitaciones devolvió 0 resultados hoy (festivo/incidencia); conservando {len(prev_l)} vigentes.")
            licits = prev_l

    ayudas = extraer_ayudas_portal(max_items=55)
    if not ayudas:
        prev_a = _cargar_json_previo((DOCS_DIR / "data" / "ayudas.json", BASE_DIR / "data" / "ayudas.json"))
        if prev_a:
            print(f"⚠️ Ayudas devolvió 0 resultados hoy (festivo/incidencia); conservando {len(prev_a)} vigentes.")
            ayudas = prev_a

    for d_out in (DOCS_DIR / "data", BASE_DIR / "data"):
        d_out.mkdir(parents=True, exist_ok=True)
        (d_out / "licitaciones.json").write_text(json.dumps(licits, ensure_ascii=False, indent=2), encoding="utf-8")
        (d_out / "ayudas.json").write_text(json.dumps(ayudas, ensure_ascii=False, indent=2), encoding="utf-8")

    (LICIT_DIR / "index.html").write_text(render_licitaciones_portal(licits, fecha_hoy), encoding="utf-8")
    (AYUDAS_DIR / "index.html").write_text(render_ayudas_portal(ayudas, fecha_hoy), encoding="utf-8")
    print(f"🚀 Portales generados: /licitaciones ({len(licits)}) + /ayudas ({len(ayudas)})")


if __name__ == "__main__":
    generar_portales_licitaciones_y_ayudas()
