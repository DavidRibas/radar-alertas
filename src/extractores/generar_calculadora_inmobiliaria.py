"""
Generador SEO de la Calculadora Inmobiliaria de España (18 páginas estáticas):
  - docs/calculadora-inmobiliaria/index.html   (/calculadora-inmobiliaria)
  - docs/calculadora-inmobiliaria/<ccaa>.html  (17 Comunidades Autónomas)

Calcula en tiempo real (100% cliente JS, 0 coste servidor):
  1. Gastos totales de compra: ITP general / reducido (2ª mano) o IVA/IGIC + AJD (obra nueva),
     Notaría, Registro, Gestoría y Tasación + ahorro mínimo necesario.
  2. Simulador de cuota mensual de hipoteca (importe, plazo, tipo de interés TIN).
  3. Rentabilidad bruta y neta de alquiler (ROI neto sobre inversión total).
Incluye datos estructurados JSON-LD (WebApplication + FAQPage + BreadcrumbList),
enlaces directos a /subastas/<provincia> y /observatorio, y radar-tracker.js.
"""
import html
import json
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"
OUT_DIR = DOCS_DIR / "calculadora-inmobiliaria"
SITE_URL = "https://radaralertas.com"

# Datos fiscales orientativos 2026 por Comunidad Autónoma en España
CCAA_DATA: List[Dict] = [
    {
        "slug": "madrid",
        "nombre": "Comunidad de Madrid",
        "corto": "Madrid",
        "itp": 6.0,
        "itp_reducido": 4.0,
        "nota_reducido": "4% familia numerosa (vivienda habitual); bonificación 10% en cuota para viviendas ≤ 250.000 €.",
        "ajd": 0.75,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Madrid", "madrid")],
    },
    {
        "slug": "cataluna",
        "nombre": "Cataluña",
        "corto": "Cataluña",
        "itp": 10.0,
        "itp_reducido": 5.0,
        "nota_reducido": "5% para menores de 32 años, familias numerosas o discapacidad (con límites de renta); 11% si > 1.000.000 €.",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Barcelona", "barcelona"), ("Tarragona", "tarragona"), ("Girona", "girona"), ("Lleida", "lleida")],
    },
    {
        "slug": "andalucia",
        "nombre": "Andalucía",
        "corto": "Andalucía",
        "itp": 7.0,
        "itp_reducido": 3.5,
        "nota_reducido": "3,5% para menores de 35 años (vivienda habitual ≤ 150.000 €) o familias numerosas (≤ 250.000 €).",
        "ajd": 1.2,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Sevilla", "sevilla"), ("Málaga", "malaga"), ("Cádiz", "cadiz"), ("Granada", "granada"), ("Córdoba", "cordoba"), ("Almería", "almeria"), ("Huelva", "huelva"), ("Jaén", "jaen")],
    },
    {
        "slug": "comunidad-valenciana",
        "nombre": "Comunidad Valenciana",
        "corto": "Valencia",
        "itp": 10.0,
        "itp_reducido": 6.0,
        "nota_reducido": "6% para menores de 35 años en vivienda habitual ≤ 180.000 € (8% en tramo intermedio); 11% si > 1.000.000 €.",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Valencia", "valencia"), ("Alicante", "alicante"), ("Castellón", "castellon")],
    },
    {
        "slug": "pais-vasco",
        "nombre": "País Vasco",
        "corto": "País Vasco",
        "itp": 4.0,
        "itp_reducido": 2.5,
        "nota_reducido": "2,5% para vivienda habitual ≤ 120 m² (según territorio foral: Bizkaia, Gipuzkoa o Álava); 7% en garajes/locales.",
        "ajd": 0.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Vizcaya", "vizcaya"), ("Guipúzcoa", "guipuzcoa"), ("Álava", "alava")],
    },
    {
        "slug": "galicia",
        "nombre": "Galicia",
        "corto": "Galicia",
        "itp": 8.0,
        "itp_reducido": 3.0,
        "nota_reducido": "3% para menores de 36 años, familias numerosas o discapacidad en vivienda habitual (con límite de patrimonio).",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("A Coruña", "a-coruna"), ("Pontevedra", "pontevedra"), ("Lugo", "lugo"), ("Ourense", "ourense")],
    },
    {
        "slug": "castilla-y-leon",
        "nombre": "Castilla y León",
        "corto": "Castilla y León",
        "itp": 8.0,
        "itp_reducido": 4.0,
        "nota_reducido": "4% para menores de 36 años o familias numerosas en vivienda habitual (y hasta 0,01% en municipios rurales).",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Valladolid", "valladolid"), ("Burgos", "burgos"), ("León", "leon"), ("Salamanca", "salamanca"), ("Segovia", "segovia"), ("Ávila", "avila"), ("Palencia", "palencia"), ("Soria", "soria"), ("Zamora", "zamora")],
    },
    {
        "slug": "canarias",
        "nombre": "Canarias",
        "corto": "Canarias",
        "itp": 6.5,
        "itp_reducido": 5.0,
        "nota_reducido": "5% para vivienda habitual (menores de 35 años o renta limitada). En obra nueva aplica IGIC al 7% en vez de IVA.",
        "ajd": 0.75,
        "iva": 7.0,
        "impuesto_nuevo": "IGIC",
        "provincias": [("Las Palmas", "las-palmas"), ("Tenerife", "tenerife")],
    },
    {
        "slug": "castilla-la-mancha",
        "nombre": "Castilla-La Mancha",
        "corto": "Castilla-La Mancha",
        "itp": 9.0,
        "itp_reducido": 5.0,
        "nota_reducido": "5% para menores de 36 años en vivienda habitual ≤ 180.000 € (6% en primera vivienda habitual general).",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Toledo", "toledo"), ("Ciudad Real", "ciudad-real"), ("Albacete", "albacete"), ("Guadalajara", "guadalajara"), ("Cuenca", "cuenca")],
    },
    {
        "slug": "region-de-murcia",
        "nombre": "Región de Murcia",
        "corto": "Murcia",
        "itp": 8.0,
        "itp_reducido": 3.0,
        "nota_reducido": "3% para menores de 35 años o familias numerosas en vivienda habitual ≤ 150.000 € (300.000 € en familia numerosa).",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Murcia", "murcia")],
    },
    {
        "slug": "aragon",
        "nombre": "Aragón",
        "corto": "Aragón",
        "itp": 8.0,
        "itp_reducido": 4.0,
        "nota_reducido": "8% hasta 400.000 € (sube por tramos hasta 10%); bonificaciones para jóvenes, familias numerosas y vivienda rural.",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Zaragoza", "zaragoza"), ("Huesca", "huesca"), ("Teruel", "teruel")],
    },
    {
        "slug": "islas-baleares",
        "nombre": "Islas Baleares",
        "corto": "Baleares",
        "itp": 8.0,
        "itp_reducido": 4.0,
        "nota_reducido": "8% hasta 400.000 € (9% a 13% en tramos superiores); 4% o exención para menores de 30/36 años en primera vivienda.",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Islas Baleares", "baleares")],
    },
    {
        "slug": "extremadura",
        "nombre": "Extremadura",
        "corto": "Extremadura",
        "itp": 8.0,
        "itp_reducido": 4.0,
        "nota_reducido": "8% hasta 360.000 € (sube hasta 11% en tramos altos); 4%–7% reducido en vivienda habitual con límites de valor y renta.",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Badajoz", "badajoz"), ("Cáceres", "caceres")],
    },
    {
        "slug": "asturias",
        "nombre": "Principado de Asturias",
        "corto": "Asturias",
        "itp": 8.0,
        "itp_reducido": 4.0,
        "nota_reducido": "8% hasta 300.000 € (9%–10% en tramos superiores); 4% para menores de 35 años o familias numerosas ≤ 150.000 €.",
        "ajd": 1.2,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Asturias", "asturias")],
    },
    {
        "slug": "navarra",
        "nombre": "Navarra",
        "corto": "Navarra",
        "itp": 6.0,
        "itp_reducido": 5.0,
        "nota_reducido": "5% en vivienda habitual hasta 180.303 € (6% en el resto).",
        "ajd": 0.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Navarra", "navarra")],
    },
    {
        "slug": "cantabria",
        "nombre": "Cantabria",
        "corto": "Cantabria",
        "itp": 9.0,
        "itp_reducido": 4.0,
        "nota_reducido": "9% general (7% vivienda habitual ≤ 200.000 €; 4% jóvenes menores de 36 años y familias numerosas).",
        "ajd": 1.5,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("Cantabria", "cantabria")],
    },
    {
        "slug": "la-rioja",
        "nombre": "La Rioja",
        "corto": "La Rioja",
        "itp": 7.0,
        "itp_reducido": 5.0,
        "nota_reducido": "5% para menores de 36 años y familias numerosas en vivienda habitual (y 3% en municipios pequeños).",
        "ajd": 1.0,
        "iva": 10.0,
        "impuesto_nuevo": "IVA",
        "provincias": [("La Rioja", "la-rioja")],
    },
]

CCAA_BY_SLUG = {c["slug"]: c for c in CCAA_DATA}

BRAND_SVG = """<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12L18.5 5.5"/><circle cx="12" cy="12" r="1.4" fill="currentColor"/></svg>"""


def _render_page(ccaa: Dict = None) -> str:
    is_hub = ccaa is None
    default_ccaa = ccaa or CCAA_BY_SLUG["madrid"]

    if is_hub:
        title = "Calculadora Inmobiliaria 2026: Gastos de Compra, ITP por Comunidad, Hipoteca y Rentabilidad | RadarAlertas"
        meta_desc = "Calcula gratis en 1 segundo todos los gastos de comprar piso en España en 2026: ITP por Comunidad Autónoma, IVA/AJD, notaría, registro, cuota de hipoteca y rentabilidad de alquiler."
        canonical = f"{SITE_URL}/calculadora-inmobiliaria"
        h1 = "Calculadora Inmobiliaria 2026: ITP, Gastos de Compra, Hipoteca y Rentabilidad"
        subtitle = "Calcula el coste real de comprar vivienda en cualquiera de las 17 Comunidades Autónomas, simula tu cuota de hipoteca y comprueba si el piso es rentable para alquilar."
        breadcrumb = [
            {"@type": "ListItem", "position": 1, "name": "Inicio", "item": SITE_URL},
            {"@type": "ListItem", "position": 2, "name": "Calculadora Inmobiliaria", "item": canonical},
        ]
        faqs = [
            (
                "¿Cuánto son los gastos de comprar una vivienda en España en 2026?",
                "En vivienda de segunda mano suelen oscilar entre el 8% y el 12% sobre el precio de compra (ITP según Comunidad Autónoma entre el 4% y el 10%, más notaría, registro y gestoría). En obra nueva se paga el 10% de IVA (7% IGIC en Canarias) más el AJD autonómico (0,5%–1,5%).",
            ),
            (
                "¿Cómo afecta el Valor de Referencia Catastral (VRC) al ITP?",
                "Hacienda calcula el ITP sobre el importe más alto entre el precio escriturado (o puja de adjudicación en subasta) y el Valor de Referencia Catastral oficial. Si compras por debajo del VRC, liquidarás el impuesto sobre el VRC.",
            ),
            (
                "¿Qué ahorro mínimo necesito para comprar piso con hipoteca?",
                "Los bancos suelen financiar hasta el 80% del valor de compraventa o tasación, por lo que necesitas tener ahorrado el 20% de entrada más los gastos e impuestos (en total alrededor del 28%–32% del precio del inmueble).",
            ),
        ]
    else:
        nom = ccaa["nombre"]
        corto = ccaa["corto"]
        title = f"Calculadora ITP y Gastos Comprar Piso en {nom} (2026) | RadarAlertas"
        meta_desc = f"Calcula gratis el ITP en {nom} ({ccaa['itp']}% general / {ccaa['itp_reducido']}% reducido), AJD ({ccaa['ajd']}%), notaría, registro, cuota de hipoteca y rentabilidad de alquiler en 2026."
        canonical = f"{SITE_URL}/calculadora-inmobiliaria/{ccaa['slug']}"
        h1 = f"Calculadora de ITP y Gastos de Compra de Vivienda en {nom} (2026)"
        subtitle = f"ITP general del {ccaa['itp']}% (reducido desde {ccaa['itp_reducido']}%), {ccaa['impuesto_nuevo']} obra nueva del {ccaa['iva']}% y AJD del {ccaa['ajd']}%. Calcula al instante tus gastos totales, hipoteca y rentabilidad neta en {corto}."
        breadcrumb = [
            {"@type": "ListItem", "position": 1, "name": "Inicio", "item": SITE_URL},
            {"@type": "ListItem", "position": 2, "name": "Calculadora Inmobiliaria", "item": f"{SITE_URL}/calculadora-inmobiliaria"},
            {"@type": "ListItem", "position": 3, "name": nom, "item": canonical},
        ]
        faqs = [
            (
                f"¿Cuánto es el ITP en {nom} en 2026?",
                f"El tipo general del Impuesto de Transmisiones Patrimoniales (ITP) en {nom} es del {ccaa['itp']}%. Existen tipos reducidos desde el {ccaa['itp_reducido']}%: {ccaa['nota_reducido']}",
            ),
            (
                f"¿Qué impuestos se pagan por obra nueva en {nom}?",
                f"En vivienda de obra nueva en {nom} se paga el {ccaa['iva']}% de {ccaa['impuesto_nuevo']} más el {ccaa['ajd']}% de Actos Jurídicos Documentados (AJD), además de notaría, registro y gestoría.",
            ),
            (
                f"¿Cómo comprar vivienda más barata en {nom}?",
                f"Además de negociar en el mercado tradicional, puedes consultar viviendas adjudicadas por debajo de mercado en subastas oficiales del BOE en {nom} y verificar sus precios reales de cierre en el Observatorio de RadarAlertas.",
            ),
        ]

    ld_app = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": title,
        "url": canonical,
        "applicationCategory": "FinanceApplication",
        "operatingSystem": "Web",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "inLanguage": "es-ES",
    }, ensure_ascii=False)

    ld_bc = json.dumps({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": breadcrumb,
    }, ensure_ascii=False)

    ld_faq = json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }, ensure_ascii=False)

    ccaa_options_html = "\n".join(
        f'<option value="{c["slug"]}"{" selected" if c["slug"] == default_ccaa["slug"] else ""}>{html.escape(c["nombre"])} (ITP {c["itp"]}%)</option>'
        for c in CCAA_DATA
    )

    ccaa_grid_html = "\n".join(
        f'<a class="ccaa-chip{" active" if (not is_hub and c["slug"] == ccaa["slug"]) else ""}" href="/calculadora-inmobiliaria/{c["slug"]}">'
        f'<span>{html.escape(c["corto"])}</span><strong>ITP {c["itp"]}%</strong></a>'
        for c in CCAA_DATA
    )

    # Enlaces internos a subastas de las provincias de esta CCAA (o top provincias en el hub)
    provs_links = (
        ccaa["provincias"]
        if not is_hub
        else [("Madrid", "madrid"), ("Barcelona", "barcelona"), ("Valencia", "valencia"), ("Sevilla", "sevilla"), ("Málaga", "malaga"), ("Alicante", "alicante"), ("Zaragoza", "zaragoza")]
    )
    provs_html = "\n".join(
        f'<a class="prov-btn" href="/subastas/{slug}">Ver subastas en {html.escape(nombre)} →</a>'
        for nombre, slug in provs_links
    )

    faq_html = "\n".join(
        f'<details class="faq-item"><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>'
        for q, a in faqs
    )

    ccaa_js_map = json.dumps(
        {
            c["slug"]: {
                "nombre": c["nombre"],
                "itp": c["itp"],
                "itp_reducido": c["itp_reducido"],
                "nota_reducido": c["nota_reducido"],
                "ajd": c["ajd"],
                "iva": c["iva"],
                "impuesto_nuevo": c["impuesto_nuevo"],
            }
            for c in CCAA_DATA
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(meta_desc)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:type" content="website">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script defer src="/_vercel/insights/script.js"></script>
  <script type="application/ld+json">{ld_app}</script>
  <script type="application/ld+json">{ld_bc}</script>
  <script type="application/ld+json">{ld_faq}</script>
  <style>
    :root {{ --bg:#F8FAFC; --surface:#FFFFFF; --subtle:#F1F5F9; --ink:#0F172A; --muted:#475569; --border:#E2E8F0; --primary:#1D4ED8; --primary-bg:#EFF6FF; --green:#047857; --green-bg:#ECFDF5; --amber:#92400E; --amber-bg:#FEF3C7; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:'Inter',system-ui,sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; }}
    header {{ background:var(--surface); border-bottom:1px solid var(--border); position:sticky; top:0; z-index:40; }}
    .nav {{ max-width:1120px; margin:0 auto; padding:12px 20px; display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap; }}
    .brand {{ font-weight:800; font-size:1.05rem; color:var(--ink); text-decoration:none; display:flex; align-items:center; gap:9px; }}
    .brand-mark {{ width:28px; height:28px; border-radius:7px; background:#0F172A; color:#FFFFFF; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; }}
    .nav-links {{ display:flex; gap:16px; flex-wrap:wrap; }}
    .nav-links a {{ color:var(--muted); text-decoration:none; font-weight:600; font-size:0.88rem; }}
    .nav-links a:hover, .nav-links a.active {{ color:var(--primary); }}
    .wrap {{ max-width:1120px; margin:0 auto; padding:26px 20px 64px; }}
    .crumb {{ font-size:0.82rem; color:var(--muted); margin-bottom:10px; }}
    .crumb a {{ color:var(--primary); text-decoration:none; font-weight:600; }}
    .badge {{ display:inline-block; background:var(--primary-bg); color:var(--primary); font-weight:700; font-size:0.76rem; padding:4px 10px; border-radius:999px; margin-bottom:10px; }}
    h1 {{ font-size:clamp(1.6rem, 3.2vw, 2.3rem); line-height:1.18; margin:0 0 10px; letter-spacing:-0.02em; }}
    .lead {{ color:var(--muted); font-size:1rem; max-width:820px; margin:0 0 24px; }}
    .grid-main {{ display:grid; grid-template-columns:1.05fr 0.95fr; gap:20px; align-items:start; }}
    @media (max-width:860px) {{ .grid-main {{ grid-template-columns:1fr; }} }}
    .card {{ background:var(--surface); border:1px solid var(--border); border-radius:16px; padding:22px; box-shadow:0 1px 3px rgba(15,23,42,.04); }}
    .card h2 {{ margin:0 0 14px; font-size:1.12rem; }}
    .form-row {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:12px; }}
    @media (max-width:560px) {{ .form-row {{ grid-template-columns:1fr; }} }}
    label {{ display:block; font-size:0.82rem; font-weight:700; color:var(--muted); margin-bottom:5px; }}
    input, select {{ width:100%; padding:10px 12px; border:1px solid var(--border); border-radius:10px; font-size:0.96rem; font-family:inherit; background:#fff; color:var(--ink); }}
    input:focus, select:focus {{ outline:none; border-color:var(--primary); box-shadow:0 0 0 3px rgba(29,78,216,.12); }}
    .seg {{ display:flex; gap:8px; margin-bottom:14px; flex-wrap:wrap; }}
    .seg button {{ flex:1; min-width:130px; padding:9px 12px; border:1px solid var(--border); background:var(--subtle); border-radius:10px; font-weight:700; font-size:0.84rem; cursor:pointer; color:var(--muted); }}
    .seg button.active {{ background:#0F172A; color:#fff; border-color:#0F172A; }}
    .note-box {{ background:var(--amber-bg); color:var(--amber); border-radius:10px; padding:10px 12px; font-size:0.82rem; margin-top:8px; }}
    .kpi-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:16px; }}
    .kpi {{ background:var(--subtle); border-radius:12px; padding:14px; }}
    .kpi.highlight {{ background:#0F172A; color:#fff; }}
    .kpi.highlight .kpi-lbl {{ color:#94A3B8; }}
    .kpi.green {{ background:var(--green-bg); color:var(--green); }}
    .kpi-lbl {{ font-size:0.76rem; font-weight:700; text-transform:uppercase; letter-spacing:0.03em; color:var(--muted); }}
    .kpi-val {{ font-size:1.45rem; font-weight:800; margin-top:4px; }}
    .breakdown {{ width:100%; border-collapse:collapse; font-size:0.9rem; margin-top:6px; }}
    .breakdown td {{ padding:8px 0; border-bottom:1px solid var(--border); }}
    .breakdown td:last-child {{ text-align:right; font-weight:700; }}
    .breakdown tr.total td {{ border-bottom:none; font-size:1rem; padding-top:12px; color:var(--ink); }}
    .cta-banner {{ margin-top:22px; background:linear-gradient(135deg,#0F172A 0%,#1E3A8A 100%); color:#fff; border-radius:16px; padding:22px; }}
    .cta-banner h3 {{ margin:0 0 6px; font-size:1.15rem; }}
    .cta-banner p {{ margin:0 0 14px; color:#CBD5E1; font-size:0.92rem; }}
    .cta-actions {{ display:flex; gap:10px; flex-wrap:wrap; }}
    .btn-primary {{ display:inline-block; background:#38BDF8; color:#0F172A; font-weight:800; text-decoration:none; padding:10px 16px; border-radius:10px; font-size:0.9rem; }}
    .btn-ghost {{ display:inline-block; background:rgba(255,255,255,.12); color:#fff; font-weight:700; text-decoration:none; padding:10px 16px; border-radius:10px; font-size:0.9rem; }}
    .section {{ margin-top:34px; }}
    .section h2 {{ font-size:1.25rem; margin:0 0 12px; }}
    .ccaa-grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(170px, 1fr)); gap:10px; }}
    .ccaa-chip {{ display:flex; justify-content:space-between; align-items:center; background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:10px 12px; text-decoration:none; color:var(--ink); font-size:0.86rem; font-weight:600; }}
    .ccaa-chip strong {{ color:var(--primary); font-size:0.82rem; }}
    .ccaa-chip:hover, .ccaa-chip.active {{ border-color:var(--primary); background:var(--primary-bg); }}
    .prov-wrap {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:10px; }}
    .prov-btn {{ background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:9px 14px; text-decoration:none; color:var(--ink); font-weight:700; font-size:0.86rem; }}
    .prov-btn:hover {{ border-color:var(--primary); color:var(--primary); }}
    .faq-item {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px 16px; margin-bottom:10px; }}
    .faq-item summary {{ font-weight:700; cursor:pointer; font-size:0.95rem; }}
    .faq-item p {{ margin:8px 0 0; color:var(--muted); font-size:0.9rem; }}
    footer {{ margin-top:46px; padding-top:20px; border-top:1px solid var(--border); color:var(--muted); font-size:0.82rem; display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px; }}
    footer a {{ color:var(--muted); text-decoration:none; font-weight:600; }}
  </style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
  <header>
    <nav class="nav">
      <a class="brand" href="/">
        <span class="brand-mark">{BRAND_SVG}</span>
        <span>RadarAlertas</span>
      </a>
      <div class="nav-links">
        <a href="/">Subastas BOE</a>
        <a href="/observatorio">Observatorio</a>
        <a href="/calculadora-inmobiliaria" class="active">Calculadora ITP</a>
        <a href="/curso">Curso Gratis</a>
        <a href="/empleo">Empleo Público</a>
      </div>
    </nav>
  </header>

  <main class="wrap">
    <div class="crumb"><a href="/">Inicio</a> › <a href="/calculadora-inmobiliaria">Calculadora Inmobiliaria</a>{"" if is_hub else f" › {html.escape(ccaa['corto'])}"}</div>
    <span class="badge">HERRAMIENTA GRATUITA · TIPOS FISCALES 2026</span>
    <h1>{html.escape(h1)}</h1>
    <p class="lead">{html.escape(subtitle)}</p>

    <div class="grid-main">
      <!-- PANEL IZQUIERDO: FORMULARIO -->
      <section class="card">
        <h2>1. Datos de la vivienda y financiación</h2>
        <div class="seg" role="tablist">
          <button type="button" id="btnSegunda" class="active" onclick="setTipo('segunda')">Segunda mano (ITP)</button>
          <button type="button" id="btnNueva" onclick="setTipo('nueva')">Obra nueva (IVA/IGIC + AJD)</button>
        </div>

        <div class="form-row">
          <div>
            <label for="ccaaSel">Comunidad Autónoma</label>
            <select id="ccaaSel" onchange="recalcular()">
              {ccaa_options_html}
            </select>
          </div>
          <div>
            <label for="precioInput">Precio de compra (€)</label>
            <input type="number" id="precioInput" value="220000" min="10000" step="5000" oninput="recalcular()">
          </div>
        </div>

        <div class="form-row">
          <div>
            <label for="vrcInput">Valor de Referencia Catastral (€, opcional)</label>
            <input type="number" id="vrcInput" placeholder="Igual al precio si se deja vacío" min="0" step="5000" oninput="recalcular()">
          </div>
          <div id="boxReducido">
            <label for="perfilItp">Tipo de ITP aplicable</label>
            <select id="perfilItp" onchange="recalcular()">
              <option value="general">Tipo general</option>
              <option value="reducido">Tipo reducido (joven / hab. / fam. numerosa)</option>
            </select>
          </div>
        </div>

        <div class="note-box" id="notaFiscal"></div>

        <h2 style="margin-top:20px;">2. Hipoteca y rentabilidad de alquiler (opcional)</h2>
        <div class="form-row">
          <div>
            <label for="pctHipo">Financiación hipoteca (%)</label>
            <input type="number" id="pctHipo" value="80" min="0" max="100" step="5" oninput="recalcular()">
          </div>
          <div>
            <label for="plazoHipo">Plazo (años)</label>
            <input type="number" id="plazoHipo" value="30" min="5" max="40" step="1" oninput="recalcular()">
          </div>
        </div>
        <div class="form-row">
          <div>
            <label for="tinHipo">Tipo de interés TIN (%)</label>
            <input type="number" id="tinHipo" value="2.85" min="0.1" max="12" step="0.05" oninput="recalcular()">
          </div>
          <div>
            <label for="alquilerMes">Alquiler estimado (€/mes)</label>
            <input type="number" id="alquilerMes" value="1100" min="0" step="50" oninput="recalcular()">
          </div>
        </div>
      </section>

      <!-- PANEL DERECHO: RESULTADOS -->
      <section class="card">
        <h2>Resultado al instante</h2>
        <div class="kpi-grid">
          <div class="kpi highlight">
            <div class="kpi-lbl">Coste total con gastos</div>
            <div class="kpi-val" id="resTotal">-</div>
          </div>
          <div class="kpi">
            <div class="kpi-lbl">Ahorro mínimo necesario</div>
            <div class="kpi-val" id="resAhorro">-</div>
          </div>
          <div class="kpi">
            <div class="kpi-lbl">Cuota mensual hipoteca</div>
            <div class="kpi-val" id="resCuota">-</div>
          </div>
          <div class="kpi green">
            <div class="kpi-lbl">Rentabilidad neta anual</div>
            <div class="kpi-val" id="resRoi">-</div>
          </div>
        </div>

        <table class="breakdown">
          <tr><td>Precio de compraventa</td><td id="bPrecio">-</td></tr>
          <tr><td id="bImpLbl">Impuesto ITP</td><td id="bImp">-</td></tr>
          <tr id="rowAjd" style="display:none;"><td id="bAjdLbl">AJD autonómico</td><td id="bAjd">-</td></tr>
          <tr><td>Notaría (estimado)</td><td id="bNotaria">-</td></tr>
          <tr><td>Registro de la Propiedad</td><td id="bRegistro">-</td></tr>
          <tr><td>Gestoría + Tasación</td><td id="bGestoria">-</td></tr>
          <tr class="total"><td>Total gastos e impuestos</td><td id="bGastos">-</td></tr>
        </table>

        <div class="cta-banner">
          <h3>¿Te sale demasiado caro comprar a precio de mercado?</h3>
          <p>En RadarAlertas analizamos viviendas y coches con descuentos reales del 30% al 50% en toda España, con cargas, impuestos y precios reales de cierre ya calculados.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/#planes">Probar 3 informes gratis (sin tarjeta)</a>
            <a class="btn-ghost" href="/observatorio">Ver cierres reales del BOE</a>
          </div>
        </div>
      </section>
    </div>

    <section class="section">
      <h2>Subastas activas con descuento{"" if is_hub else f" en {html.escape(ccaa['nombre'])}"}</h2>
      <p style="color:var(--muted);margin-top:0;">Compara tus números con inmuebles reales publicados actualmente en el BOE:</p>
      <div class="prov-wrap">
        {provs_html}
      </div>
    </section>

    <section class="section">
      <h2>Calculadora de ITP por Comunidad Autónoma (2026)</h2>
      <div class="ccaa-grid">
        {ccaa_grid_html}
      </div>
    </section>

    <section class="section">
      <h2>Preguntas frecuentes sobre impuestos al comprar vivienda</h2>
      {faq_html}
    </section>

    <footer>
      <span>© 2026 RadarAlertas · Datos fiscales orientativos (verifica siempre bonificaciones específicas con tu oficina liquidadora).</span>
      <span><a href="/">Subastas BOE</a> · <a href="/observatorio">Observatorio</a> · <a href="/empleo">Empleo</a> · <a href="/legal">Aviso Legal</a></span>
    </footer>
  </main>

  <script>
    const CCAA_MAP = {ccaa_js_map};
    let tipoCompra = 'segunda';

    function fmtEur(n) {{
      return Math.round(n).toLocaleString('es-ES') + ' €';
    }}

    function setTipo(t) {{
      tipoCompra = t;
      document.getElementById('btnSegunda').classList.toggle('active', t === 'segunda');
      document.getElementById('btnNueva').classList.toggle('active', t === 'nueva');
      document.getElementById('boxReducido').style.display = t === 'segunda' ? 'block' : 'none';
      document.getElementById('rowAjd').style.display = t === 'nueva' ? 'table-row' : 'none';
      recalcular();
    }}

    function recalcular() {{
      const slug = document.getElementById('ccaaSel').value;
      const cfg = CCAA_MAP[slug] || CCAA_MAP['madrid'];
      const precio = Math.max(0, parseFloat(document.getElementById('precioInput').value) || 0);
      const vrc = Math.max(0, parseFloat(document.getElementById('vrcInput').value) || 0);
      const baseImponible = Math.max(precio, vrc);
      const perfil = document.getElementById('perfilItp').value;

      let impPrincipal = 0;
      let ajdVal = 0;
      if (tipoCompra === 'segunda') {{
        const pct = perfil === 'reducido' ? cfg.itp_reducido : cfg.itp;
        impPrincipal = baseImponible * (pct / 100);
        document.getElementById('bImpLbl').textContent = `ITP ${{cfg.nombre}} (${{pct}}% sobre ${{fmtEur(baseImponible)}})`;
        document.getElementById('notaFiscal').innerHTML = `<strong>Nota ${{cfg.nombre}}:</strong> ${{cfg.nota_reducido}}`;
      }} else {{
        impPrincipal = precio * (cfg.iva / 100);
        ajdVal = precio * (cfg.ajd / 100);
        document.getElementById('bImpLbl').textContent = `${{cfg.impuesto_nuevo}} Obra Nueva (${{cfg.iva}}%)`;
        document.getElementById('bAjdLbl').textContent = `AJD ${{cfg.nombre}} (${{cfg.ajd}}%)`;
        document.getElementById('notaFiscal').innerHTML = `<strong>Obra nueva en ${{cfg.nombre}}:</strong> Tributa por ${{cfg.impuesto_nuevo}} (${{cfg.iva}}%) + AJD (${{cfg.ajd}}%).`;
      }}

      const notaria = Math.min(1800, Math.max(550, precio * 0.0045));
      const registro = Math.min(1100, Math.max(350, precio * 0.0025));
      const pctHipo = Math.min(100, Math.max(0, parseFloat(document.getElementById('pctHipo').value) || 0));
      const gestoria = pctHipo > 0 ? 750 : 350; // incluye tasación orientativa si hay hipoteca

      const gastos = impPrincipal + ajdVal + notaria + registro + gestoria;
      const total = precio + gastos;
      const hipoteca = precio * (pctHipo / 100);
      const ahorro = (precio - hipoteca) + gastos;

      // Cuota hipoteca (sistema francés)
      const plazo = Math.max(1, parseFloat(document.getElementById('plazoHipo').value) || 30);
      const tin = Math.max(0.01, parseFloat(document.getElementById('tinHipo').value) || 2.85);
      const r = (tin / 100) / 12;
      const n = plazo * 12;
      const cuota = hipoteca > 0 ? (hipoteca * (r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1)) : 0;

      // Rentabilidad alquiler (descontando ~15% de gastos anuales de IBI, comunidad y seguro)
      const alqMes = Math.max(0, parseFloat(document.getElementById('alquilerMes').value) || 0);
      const alqNetoAnual = alqMes * 12 * 0.85;
      const roiNeto = total > 0 ? (alqNetoAnual / total) * 100 : 0;

      document.getElementById('resTotal').textContent = fmtEur(total);
      document.getElementById('resAhorro').textContent = fmtEur(ahorro);
      document.getElementById('resCuota').textContent = hipoteca > 0 ? (fmtEur(cuota) + '/mes') : 'Sin hipoteca';
      document.getElementById('resRoi').textContent = alqMes > 0 ? (roiNeto.toFixed(2).replace('.', ',') + '% neto') : '—';

      document.getElementById('bPrecio').textContent = fmtEur(precio);
      document.getElementById('bImp').textContent = fmtEur(impPrincipal);
      document.getElementById('bAjd').textContent = fmtEur(ajdVal);
      document.getElementById('bNotaria').textContent = fmtEur(notaria);
      document.getElementById('bRegistro').textContent = fmtEur(registro);
      document.getElementById('bGestoria').textContent = fmtEur(gestoria);
      document.getElementById('bGastos').textContent = fmtEur(gastos) + ' (' + (precio > 0 ? ((gastos / precio) * 100).toFixed(1) : '0') + '%)';
    }}

    recalcular();
  </script>
  <script src="/assets/radar-tracker.js" defer></script>
</body>
</html>
"""


def generar_calculadora_inmobiliaria() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # 1. Hub nacional
    (OUT_DIR / "index.html").write_text(_render_page(None), encoding="utf-8")
    # 2. 17 Comunidades Autónomas
    for c in CCAA_DATA:
        (OUT_DIR / f"{c['slug']}.html").write_text(_render_page(c), encoding="utf-8")
    total = 1 + len(CCAA_DATA)
    print(f"Generadas {total} páginas SEO de Calculadora Inmobiliaria en {OUT_DIR}")
    return total


if __name__ == "__main__":
    generar_calculadora_inmobiliaria()
