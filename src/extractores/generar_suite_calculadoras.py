"""
Generador de la Suite Completa de Calculadoras SEO de RadarAlertas (0 €/mes · 100% cliente JS):
  - /calculadoras                        (Hub central de las 8 calculadoras)
  - /calculadora-puja-subasta            (Subastas BOE: puja máxima rentable, LO 1/2025 20%, Art. 670 LEC)
  - /calculadora-hipoteca                (Hipoteca 2026 + sueldo necesario / ratio endeudamiento 35%)
  - /calculadora-plusvalia-municipal     (Plusvalía Municipal 2026: método objetivo vs método real)
  - /calculadora-transferencia-coche     (Transferencia coche 2ª mano: ITP por CCAA + Tasa DGT 55,70 €)
  - /calculadora-sueldo-funcionario      (Sueldo bruto/neto funcionario 2026: A1, A2, B, C1, C2 + trienios)
  - /calculadora-baja-temeraria          (Licitaciones LCSP: umbral baja temeraria Art. 85 RGLCAP)
  - /calculadora-irpf-ayudas             (Ayudas BDNS: impacto estimado en IRPF al cobrar una subvención)

Todas incluyen JSON-LD (WebApplication + FAQPage + BreadcrumbList), enlaces internos a cada vertical
de RadarAlertas, diseño unificado oficial #0F172A y /assets/radar-tracker.js.
"""
import html
import json
from pathlib import Path
from typing import Dict, List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"
SITE_URL = "https://radaralertas.com"

BRAND_SVG = """<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12L18.5 5.5"/><circle cx="12" cy="12" r="1.4" fill="currentColor"/></svg>"""

SUITE_ITEMS = [
    ("calculadora-inmobiliaria", "Calculadora ITP y Gastos Vivienda", "ITP por las 17 CCAA, IVA/AJD, notaría, registro y rentabilidad.", "Inmuebles", "#1D4ED8"),
    ("calculadora-puja-subasta", "Calculadora Puja Máxima Subasta BOE", "Depósito LO 1/2025 (20%), tramos Art. 670 LEC y margen neto.", "Subastas BOE", "#0F172A"),
    ("calculadora-hipoteca", "Calculadora Hipoteca y Sueldo Necesario", "Cuota mensual, intereses totales y ratio de esfuerzo salarial.", "Inmuebles", "#2563EB"),
    ("calculadora-subrogacion-hipoteca", "Calculadora Cambio / Subrogación Hipoteca", "Cuánto ahorras al mes y en total cambiando tu hipoteca de banco.", "Inmuebles", "#1E40AF"),
    ("calculadora-rentabilidad-alquiler", "Calculadora Rentabilidad Alquiler + IRPF", "ROI neto, cashflow mensual y reducción IRPF 50%-90% Ley Vivienda.", "Inversión", "#047857"),
    ("calculadora-plusvalia-municipal", "Calculadora Plusvalía Municipal 2026", "Compara método objetivo vs. ganancia real (elige el más barato).", "Inmuebles", "#0284C7"),
    ("calculadora-herencias", "Calculadora Herencias y Sucesiones (17 CCAA)", "Impuesto de Sucesiones por Comunidad Autónoma y bonificaciones 2026.", "Herencias", "#4338CA"),
    ("calculadora-transferencia-coche", "Calculadora Transferencia Coche (17 CCAA)", "ITP de vehículos por Comunidad Autónoma + tasa oficial DGT (55,70 €).", "Vehículos", "#0D9488"),
    ("calculadora-sueldo-funcionario", "Calculadora Sueldo Funcionario 2026", "Grupos A1, A2, B, C1 y C2: sueldo base, trienios y neto aprox.", "Empleo Público", "#059669"),
    ("calculadora-sueldo-neto", "Calculadora Sueldo Neto e IRPF 2026", "Bruto a neto (12/14 pagas), IRPF, Seg. Social y cuota hipoteca máx.", "Nómina · IRPF", "#047857"),
    ("test-riesgo-subasta", "Test: ¿Es segura esta subasta BOE?", "7 preguntas rápidas con semáforo de riesgo antes de consignar.", "Subastas BOE", "#DC2626"),
    ("calculadora-paro", "Calculadora de Paro SEPE 2026", "Cuánto cobrarás al mes (70% / 60%), topes por hijos y meses de paro.", "Empleo", "#0F766E"),
    ("calculadora-baja-temeraria", "Calculadora Baja Temeraria Licitaciones", "Umbral de oferta anormalmente baja (Art. 85 RGLCAP / LCSP).", "Concursos", "#D97706"),
    ("calculadora-irpf-ayudas", "Calculadora IRPF Subvenciones y Ayudas", "Estima cuánto tributa en tu Renta una ayuda pública o bono.", "Ayudas BDNS", "#7C3AED"),
    ("calculadora-dias-habiles", "Calculadora de Días Hábiles España", "Plazos 20d LO 1/2025, 30d ITP y 40d BOE sin fines de semana ni festivos.", "Plazos Oficiales", "#334155"),
    ("comprobador-etiqueta-dgt-zbe", "Comprobador Etiqueta DGT y ZBE 2026", "Descubre tu distintivo (0/ECO/C/B) y restricciones ZBE en España.", "Vehículos · DGT", "#0891B2"),
    ("contrato-compraventa-coche", "Contrato Compraventa Coche (PDF Gratis)", "Genera y descarga tu contrato entre particulares listo para firmar.", "Documento Gratis", "#0F766E"),
    ("contrato-arras-vivienda", "Contrato Arras Penitenciales (Art. 1454 CC)", "Genera gratis tu contrato de arras para vivienda listo para PDF.", "Documento Gratis", "#1D4ED8"),
    ("escrito-juzgado-subasta-boe", "Escrito al Juzgado Subasta BOE", "Plantilla para devolución de depósito (Art. 652) o posesión (Art. 675).", "Subastas BOE", "#0F172A"),
]

COMMON_CSS = """
    :root { --bg:#F8FAFC; --surface:#FFFFFF; --subtle:#F1F5F9; --ink:#0F172A; --muted:#475569; --border:#E2E8F0; --primary:#1D4ED8; --primary-bg:#EFF6FF; --green:#047857; --green-bg:#ECFDF5; --amber:#92400E; --amber-bg:#FEF3C7; --red:#B91C1C; --red-bg:#FEF2F2; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:'Inter',system-ui,sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; }
    header { background:var(--surface); border-bottom:1px solid var(--border); position:sticky; top:0; z-index:40; }
    .nav { max-width:1120px; margin:0 auto; padding:12px 20px; display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap; }
    .brand { font-weight:800; font-size:1.05rem; color:var(--ink); text-decoration:none; display:flex; align-items:center; gap:9px; }
    .brand-mark { width:28px; height:28px; border-radius:7px; background:#0F172A; color:#FFFFFF; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; }
    .nav-links { display:flex; gap:14px; flex-wrap:wrap; }
    .nav-links a { color:var(--muted); text-decoration:none; font-weight:600; font-size:0.86rem; }
    .nav-links a:hover, .nav-links a.active { color:var(--primary); }
    .wrap { max-width:1120px; margin:0 auto; padding:26px 20px 64px; }
    .crumb { font-size:0.82rem; color:var(--muted); margin-bottom:10px; }
    .crumb a { color:var(--primary); text-decoration:none; font-weight:600; }
    .badge { display:inline-block; background:var(--primary-bg); color:var(--primary); font-weight:700; font-size:0.75rem; padding:4px 10px; border-radius:999px; margin-bottom:10px; text-transform:uppercase; }
    h1 { font-size:clamp(1.6rem, 3.2vw, 2.25rem); line-height:1.18; margin:0 0 10px; letter-spacing:-0.02em; }
    .lead { color:var(--muted); font-size:1rem; max-width:820px; margin:0 0 24px; }
    .grid-main { display:grid; grid-template-columns:1.02fr 0.98fr; gap:20px; align-items:start; }
    @media (max-width:860px) { .grid-main { grid-template-columns:1fr; } }
    .card { background:var(--surface); border:1px solid var(--border); border-radius:16px; padding:22px; box-shadow:0 1px 3px rgba(15,23,42,.04); }
    .card h2 { margin:0 0 14px; font-size:1.1rem; }
    .form-row { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:12px; }
    @media (max-width:560px) { .form-row { grid-template-columns:1fr; } }
    label { display:block; font-size:0.82rem; font-weight:700; color:var(--muted); margin-bottom:5px; }
    input, select, textarea { width:100%; padding:10px 12px; border:1px solid var(--border); border-radius:10px; font-size:0.95rem; font-family:inherit; background:#fff; color:var(--ink); }
    input:focus, select:focus, textarea:focus { outline:none; border-color:var(--primary); box-shadow:0 0 0 3px rgba(29,78,216,.12); }
    .kpi-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:16px; }
    .kpi { background:var(--subtle); border-radius:12px; padding:14px; }
    .kpi.highlight { background:#0F172A; color:#fff; }
    .kpi.highlight .kpi-lbl { color:#94A3B8; }
    .kpi.green { background:var(--green-bg); color:var(--green); }
    .kpi.amber { background:var(--amber-bg); color:var(--amber); }
    .kpi.red { background:var(--red-bg); color:var(--red); }
    .kpi-lbl { font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.03em; color:var(--muted); }
    .kpi-val { font-size:1.38rem; font-weight:800; margin-top:4px; }
    .breakdown { width:100%; border-collapse:collapse; font-size:0.9rem; }
    .breakdown td { padding:8px 0; border-bottom:1px solid var(--border); }
    .breakdown td:last-child { text-align:right; font-weight:700; }
    .breakdown tr.total td { border-bottom:none; font-size:1rem; padding-top:12px; }
    .note-box { background:var(--amber-bg); color:var(--amber); border-radius:10px; padding:10px 12px; font-size:0.83rem; margin-top:10px; }
    .cta-banner { margin-top:20px; background:linear-gradient(135deg,#0F172A 0%,#1E3A8A 100%); color:#fff; border-radius:16px; padding:20px; }
    .cta-banner h3 { margin:0 0 6px; font-size:1.1rem; }
    .cta-banner p { margin:0 0 14px; color:#CBD5E1; font-size:0.9rem; }
    .cta-actions { display:flex; gap:10px; flex-wrap:wrap; }
    .btn-primary { display:inline-block; background:#38BDF8; color:#0F172A; font-weight:800; text-decoration:none; padding:10px 15px; border-radius:10px; font-size:0.88rem; }
    .btn-ghost { display:inline-block; background:rgba(255,255,255,.12); color:#fff; font-weight:700; text-decoration:none; padding:10px 15px; border-radius:10px; font-size:0.88rem; }
    .section { margin-top:34px; }
    .section h2 { font-size:1.22rem; margin:0 0 12px; }
    .suite-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(250px, 1fr)); gap:12px; }
    .suite-card { display:flex; flex-direction:column; gap:6px; background:var(--surface); border:1px solid var(--border); border-radius:14px; padding:16px; text-decoration:none; color:var(--ink); transition:border-color .15s, transform .15s; }
    .suite-card:hover { border-color:var(--primary); transform:translateY(-2px); }
    .suite-tag { font-size:0.72rem; font-weight:800; text-transform:uppercase; letter-spacing:0.04em; }
    .suite-title { font-weight:800; font-size:0.98rem; }
    .suite-desc { font-size:0.84rem; color:var(--muted); }
    .faq-item { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px 16px; margin-bottom:10px; }
    .faq-item summary { font-weight:700; cursor:pointer; font-size:0.95rem; }
    .faq-item p { margin:8px 0 0; color:var(--muted); font-size:0.9rem; }
    footer { margin-top:46px; padding-top:20px; border-top:1px solid var(--border); color:var(--muted); font-size:0.82rem; display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px; }
    footer a { color:var(--muted); text-decoration:none; font-weight:600; }
"""


def _other_calcs_html(exclude_slug: str = "") -> str:
    cards = []
    for slug, title, desc, cat, col in SUITE_ITEMS:
        if slug == exclude_slug:
            continue
        cards.append(
            f'<a class="suite-card" href="/{slug}">'
            f'<span class="suite-tag" style="color:{col};">{html.escape(cat)}</span>'
            f'<span class="suite-title">{html.escape(title)}</span>'
            f'<span class="suite-desc">{html.escape(desc)}</span></a>'
        )
    return "\n".join(cards)


def _wrap_page(
    slug: str,
    title: str,
    meta_desc: str,
    badge: str,
    h1: str,
    lead: str,
    body_html: str,
    script_js: str,
    faqs: List[Tuple[str, str]],
    is_hub: bool = False,
) -> str:
    canonical = f"{SITE_URL}/{slug}"
    bc_items = [{"@type": "ListItem", "position": 1, "name": "Inicio", "item": SITE_URL}]
    if not is_hub:
        bc_items.append({"@type": "ListItem", "position": 2, "name": "Calculadoras", "item": f"{SITE_URL}/calculadoras"})
        bc_items.append({"@type": "ListItem", "position": 3, "name": h1, "item": canonical})
    else:
        bc_items.append({"@type": "ListItem", "position": 2, "name": "Calculadoras", "item": canonical})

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
    ld_bc = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": bc_items}, ensure_ascii=False)
    ld_faq = json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs],
    }, ensure_ascii=False)

    faq_html = "\n".join(f'<details class="faq-item"><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>' for q, a in faqs)
    crumb_html = (
        '<a href="/">Inicio</a> › Calculadoras'
        if is_hub
        else f'<a href="/">Inicio</a> › <a href="/calculadoras">Calculadoras</a> › {html.escape(badge)}'
    )
    more_section = "" if is_hub else f"""
    <section class="section">
      <h2>Más calculadoras gratuitas en RadarAlertas</h2>
      <div class="suite-grid">{_other_calcs_html(slug)}</div>
    </section>
    """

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
  <style>{COMMON_CSS}</style>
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
        <a href="/">Subastas</a>
        <a href="/observatorio">Observatorio</a>
        <a href="/calculadoras" class="active">Calculadoras</a>
        <a href="/empleo">Empleo</a>
        <a href="/licitaciones">Concursos</a>
        <a href="/ayudas">Ayudas</a>
      </div>
    </nav>
  </header>
  <main class="wrap">
    <div class="crumb">{crumb_html}</div>
    <span class="badge">{html.escape(badge)}</span>
    <h1>{html.escape(h1)}</h1>
    <p class="lead">{html.escape(lead)}</p>
    {body_html}
    {more_section}
    <section class="section">
      <h2>Preguntas frecuentes</h2>
      {faq_html}
    </section>
    <footer>
      <span>© 2026 RadarAlertas · Cálculos orientativos según normativa española vigente en 2026.</span>
      <span><a href="/">Subastas BOE</a> · <a href="/observatorio">Observatorio</a> · <a href="/calculadoras">Calculadoras</a> · <a href="/legal">Aviso Legal</a></span>
    </footer>
  </main>
  <script>{script_js}</script>
  <script src="/assets/radar-tracker.js" defer></script>
</body>
</html>
"""


def _build_hub() -> str:
    body = f"""
    <section class="suite-grid">
      {_other_calcs_html("")}
    </section>
    <div class="cta-banner" style="margin-top:28px;">
      <h3>¿Buscas oportunidades reales con descuento en toda España?</h3>
      <p>Consulta subastas judiciales y de Hacienda, empleo público, licitaciones y ayudas actualizadas cada día en RadarAlertas.</p>
      <div class="cta-actions">
        <a class="btn-primary" href="/#planes">Ver promo 1 año PRO gratis →</a>
        <a class="btn-ghost" href="/observatorio">Observatorio de cierres BOE</a>
      </div>
    </div>
    """
    faqs = [
        ("¿Son gratuitas todas las calculadoras de RadarAlertas?", "Sí, las 8 calculadoras (y las 17 versiones autonómicas de ITP) son 100% gratuitas, sin registro obligatorio y funcionan al instante desde el móvil o el ordenador."),
        ("¿Están actualizadas a la normativa española de 2026?", "Sí, incorporan los tipos autonómicos de ITP/AJD, la tasa oficial de la DGT (55,70 €), los tramos de la LO 1/2025 en subastas BOE, los coeficientes de Plusvalía Municipal y el Art. 85 RGLCAP de licitaciones."),
    ]
    return _wrap_page(
        "calculadoras",
        "Calculadoras Gratuitas 2026: ITP, Hipoteca, Subastas BOE, Coches, Funcionarios y Licitaciones | RadarAlertas",
        "Suite gratuita de calculadoras financieras y legales para España en 2026: ITP por Comunidad Autónoma, puja máxima en subastas BOE, hipoteca, plusvalía municipal, transferencia de coche, sueldo de funcionario, baja temeraria e IRPF de ayudas.",
        "SUITE GRATUITA 2026",
        "Calculadoras Gratuitas de Vivienda, Subastas, Coches, Empleo y Licitaciones",
        "Herramientas prácticas, instantáneas y sin registro para tomar decisiones con números reales antes de comprar, pujar, opositar o licitar en España.",
        body,
        "",
        faqs,
        is_hub=True,
    )


def _build_puja_subasta() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos del expediente BOE</h2>
        <div class="form-row">
          <div><label for="valSub">Valor de subasta BOE (€)</label><input type="number" id="valSub" value="200000" step="5000" oninput="calc()"></div>
          <div><label for="valMerc">Valor real de mercado reformado (€)</label><input type="number" id="valMerc" value="230000" step="5000" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="regSel">Régimen legal</label>
            <select id="regSel" onchange="calc()">
              <option value="lo2025">LO 1/2025 (Depósito 20% · Puja secreta)</option>
              <option value="pre2025">Anterior Pre-2025 / AEAT (Depósito 5%)</option>
            </select>
          </div>
          <div><label for="itpPct">ITP Comunidad Autónoma (%)</label><input type="number" id="itpPct" value="7" step="0.5" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="cargas">Cargas preferentes + IBI/Comunidad (€)</label><input type="number" id="cargas" value="6000" step="1000" oninput="calc()"></div>
          <div><label for="reforma">Reforma + Desocupación estimada (€)</label><input type="number" id="reforma" value="20000" step="1000" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="margenObj">Margen / Beneficio objetivo (%)</label><input type="number" id="margenObj" value="20" step="1" oninput="calc()"></div>
          <div><label for="vrc">Valor Referencia Catastral (€, opcional)</label><input type="number" id="vrc" placeholder="Si supera la puja" step="5000" oninput="calc()"></div>
        </div>
      </section>
      <section class="card">
        <h2>Tu estrategia de puja segura</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Puja máxima rentable</div><div class="kpi-val" id="kPuja">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Depósito obligatorio BOE</div><div class="kpi-val" id="kDep">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">% sobre valor subasta</div><div class="kpi-val" id="kPct">-</div></div>
          <div class="kpi amber"><div class="kpi-lbl">Semáforo Art. 670 LEC</div><div class="kpi-val" id="kLec">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>ITP estimado (sobre mayor puja/VRC + cargas)</td><td id="bItp">-</td></tr>
          <tr><td>Cargas preferentes + IBI/Comunidad</td><td id="bCarg">-</td></tr>
          <tr><td>Reforma, registro, notaría y posesión</td><td id="bRef">-</td></tr>
          <tr class="total"><td>Inversión total todo incluido</td><td id="bTot">-</td></tr>
        </table>
        <div class="note-box" id="kNota"></div>
        <div class="cta-banner">
          <h3>¿Quieres ver a qué precio cierran de verdad las subastas en tu provincia?</h3>
          <p>Compara tu puja máxima con cierres reales verificados del BOE antes de consignar un euro.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/observatorio">Ver Observatorio BOE gratis →</a>
            <a class="btn-ghost" href="/">Explorar subastas activas</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const valSub=Math.max(1,+document.getElementById('valSub').value||0);
      const valMerc=Math.max(0,+document.getElementById('valMerc').value||0);
      const reg=document.getElementById('regSel').value;
      const itp=(+document.getElementById('itpPct').value||7)/100;
      const cargas=Math.max(0,+document.getElementById('cargas').value||0);
      const ref=Math.max(0,+document.getElementById('reforma').value||0);
      const margen=(+document.getElementById('margenObj').value||20)/100;
      const vrc=Math.max(0,+document.getElementById('vrc').value||0);
      const gastosFijos=2200;
      const techoTotal=valMerc/(1+margen);
      let pujaMax=Math.max(0,(techoTotal-cargas*(1+itp)-ref-gastosFijos)/(1+itp));
      if(vrc>pujaMax){
        pujaMax=Math.max(0,techoTotal-(vrc+cargas)*itp-cargas-ref-gastosFijos);
      }
      const dep=reg==='lo2025'?valSub*0.20:valSub*0.05;
      const pct=(pujaMax/valSub)*100;
      const baseItp=Math.max(pujaMax,vrc)+cargas;
      const itpEur=baseItp*itp;
      const invTot=pujaMax+itpEur+cargas+ref+gastosFijos;
      let lec='🔴 < 50% (Riesgo mejora)';
      if(pct>=70) lec='🟢 ≥ 70% (Firme)';
      else if(pct>=50) lec='🟡 50–69% (Trámite)';
      document.getElementById('kPuja').textContent=fmt(pujaMax);
      document.getElementById('kDep').textContent=fmt(dep);
      document.getElementById('kPct').textContent=pct.toFixed(1)+'%';
      document.getElementById('kLec').textContent=lec;
      document.getElementById('bItp').textContent=fmt(itpEur);
      document.getElementById('bCarg').textContent=fmt(cargas);
      document.getElementById('bRef').textContent=fmt(ref+gastosFijos);
      document.getElementById('bTot').textContent=fmt(invTot);
      document.getElementById('kNota').textContent=reg==='lo2025'
        ?'Régimen LO 1/2025: depósito obligatorio del 20% (mín. 1.000 €), pujas secretas y plazo de 20 días hábiles para consignar el resto.'
        :'Régimen anterior / AEAT: depósito del 5%, pujas públicas y 40 días hábiles en judicial (15 días en AEAT).';
    }
    calc();
    """
    faqs = [
        ("¿Cuánto depósito exige la nueva ley LO 1/2025 en subastas judiciales?", "En procedimientos iniciados desde abril de 2025 bajo la LO 1/2025, el depósito para inmuebles sube del 5% al 20% del valor de subasta (10% en muebles), con pujas secretas y sin prórroga de última hora."),
        ("¿Qué significa el umbral del 70% del Art. 670 LEC?", "Si tu puja alcanza o supera el 70% del valor de subasta, la adjudicación queda aprobada directamente a tu favor. Por debajo del 70% (y especialmente por debajo del 50%), el deudor o el ejecutante pueden presentar mejora de postura."),
    ]
    return _wrap_page(
        "calculadora-puja-subasta",
        "Calculadora de Puja Máxima en Subastas BOE (LO 1/2025 y Art. 670 LEC) | RadarAlertas",
        "Calcula tu puja máxima rentable en subastas judiciales del BOE y AEAT: depósito obligatorio del 20% (LO 1/2025), semáforo Art. 670 LEC, ITP sobre VRC, cargas preferentes y reforma.",
        "SUBASTAS BOE · LO 1/2025",
        "Calculadora de Puja Máxima Rentable en Subastas BOE",
        "Calcula al instante cuánto puedes pujar sin perder dinero descontando ITP, Valor de Referencia Catastral, cargas anteriores, reforma y tu margen objetivo.",
        body, js, faqs,
    )


def _build_hipoteca() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Parámetros de tu hipoteca</h2>
        <div class="form-row">
          <div><label for="hPrecio">Precio de la vivienda (€)</label><input type="number" id="hPrecio" value="240000" step="5000" oninput="calc()"></div>
          <div><label for="hEntrada">Ahorros / Entrada que aportas (€)</label><input type="number" id="hEntrada" value="72000" step="2000" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="hPlazo">Plazo (años)</label><input type="number" id="hPlazo" value="30" min="5" max="40" oninput="calc()"></div>
          <div><label for="hTin">Tipo de interés TIN (%)</label><input type="number" id="hTin" value="2.75" step="0.05" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="hGastosPct">Gastos + Impuestos compra (%)</label><input type="number" id="hGastosPct" value="10" step="0.5" oninput="calc()"></div>
          <div><label for="hIngresos">Ingresos netos mensuales hogar (€)</label><input type="number" id="hIngresos" value="3200" step="100" oninput="calc()"></div>
        </div>
      </section>
      <section class="card">
        <h2>Resultado y viabilidad bancaria</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Cuota mensual</div><div class="kpi-val" id="kCuota">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Importe a financiar</div><div class="kpi-val" id="kFin">-</div></div>
          <div class="kpi green" id="boxEsf"><div class="kpi-lbl">Esfuerzo salarial</div><div class="kpi-val" id="kEsf">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Sueldo neto recomendado</div><div class="kpi-val" id="kSueldo">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Gastos e impuestos estimados</td><td id="bGast">-</td></tr>
          <tr><td>Porcentaje financiado (LTV)</td><td id="bLtv">-</td></tr>
          <tr><td>Intereses totales al final del plazo</td><td id="bInt">-</td></tr>
          <tr class="total"><td>Total devuelto al banco</td><td id="bTot">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Quieres saber tus impuestos exactos por Comunidad Autónoma?</h3>
          <p>Calcula el ITP exacto de tu comunidad o busca viviendas con descuento real en subasta.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-inmobiliaria">Calculadora ITP por CCAA →</a>
            <a class="btn-ghost" href="/">Ver viviendas en subasta</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const precio=Math.max(0,+document.getElementById('hPrecio').value||0);
      const entrada=Math.max(0,+document.getElementById('hEntrada').value||0);
      const plazo=Math.max(1,+document.getElementById('hPlazo').value||30);
      const tin=Math.max(0.01,+document.getElementById('hTin').value||2.75);
      const gPct=(+document.getElementById('hGastosPct').value||10)/100;
      const ing=Math.max(1,+document.getElementById('hIngresos').value||1);
      const gastos=precio*gPct;
      const hipo=Math.max(0,precio+gastos-entrada);
      const r=(tin/100)/12, n=plazo*12;
      const cuota=hipo>0?(hipo*(r*Math.pow(1+r,n))/(Math.pow(1+r,n)-1)):0;
      const totBanco=cuota*n;
      const ints=Math.max(0,totBanco-hipo);
      const ltv=precio>0?(hipo/precio)*100:0;
      const esf=(cuota/ing)*100;
      const sueldoRec=cuota/0.35;
      document.getElementById('kCuota').textContent=fmt(cuota)+'/mes';
      document.getElementById('kFin').textContent=fmt(hipo);
      document.getElementById('kEsf').textContent=esf.toFixed(1)+'%';
      document.getElementById('kSueldo').textContent=fmt(sueldoRec)+'/mes';
      document.getElementById('bGast').textContent=fmt(gastos);
      document.getElementById('bLtv').textContent=ltv.toFixed(1)+'%'+(ltv>80?' (⚠️ >80%)':' (OK)');
      document.getElementById('bInt').textContent=fmt(ints);
      document.getElementById('bTot').textContent=fmt(totBanco);
      const box=document.getElementById('boxEsf');
      box.className='kpi '+(esf<=35?'green':(esf<=42?'amber':'red'));
    }
    calc();
    """
    faqs = [
        ("¿Qué porcentaje de mi sueldo puede ir a la hipoteca?", "El Banco de España y la mayoría de bancos fijan el límite de endeudamiento seguro en el 30%–35% de los ingresos netos mensuales del hogar."),
        ("¿Cuánto dinero hay que tener ahorrado para una hipoteca al 80%?", "Necesitas el 20% del precio del piso no financiado más entre un 8% y un 12% de impuestos y gastos (en torno al 30% del precio total)."),
    ]
    return _wrap_page(
        "calculadora-hipoteca",
        "Calculadora de Hipoteca 2026 y Sueldo Necesario (Cuota, Intereses y Endeudamiento) | RadarAlertas",
        "Calcula tu cuota mensual de hipoteca en España en 2026, intereses totales, LTV y el sueldo neto mínimo recomendado por los bancos.",
        "HIPOTECA Y VIABILIDAD 2026",
        "Calculadora de Hipoteca y Sueldo Necesario (2026)",
        "Simula al instante tu cuota mensual, el total de intereses y comprueba si cumples el límite del 35% de endeudamiento que piden los bancos.",
        body, js, faqs,
    )


def _build_plusvalia() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos de la venta o herencia</h2>
        <div class="form-row">
          <div><label for="pCompra">Valor de adquisición (€)</label><input type="number" id="pCompra" value="150000" step="5000" oninput="calc()"></div>
          <div><label for="pVenta">Valor de transmisión / venta (€)</label><input type="number" id="pVenta" value="220000" step="5000" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="pSuelo">Valor catastral del suelo (€)</label><input type="number" id="pSuelo" value="55000" step="2000" oninput="calc()"></div>
          <div><label for="pPctSuelo">% valor del suelo sobre catastral total</label><input type="number" id="pPctSuelo" value="45" min="1" max="100" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="pAnos">Años en propiedad (0 a 20+)</label><input type="number" id="pAnos" value="8" min="0" max="30" oninput="calc()"></div>
          <div><label for="pTipo">Tipo municipal del Ayuntamiento (% máx. 30%)</label><input type="number" id="pTipo" value="29" min="1" max="30" step="0.5" oninput="calc()"></div>
        </div>
      </section>
      <section class="card">
        <h2>Comparativa: elige el método más barato</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Cuota más barata a pagar</div><div class="kpi-val" id="kMin">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Ahorro frente al otro método</div><div class="kpi-val" id="kAhorro">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Método Objetivo (coef.)</div><div class="kpi-val" id="kObj">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Método Real (ganancia)</div><div class="kpi-val" id="kReal">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Ganancia patrimonial total</td><td id="bGan">-</td></tr>
          <tr><td>Coeficiente estatal aplicado</td><td id="bCoef">-</td></tr>
          <tr><td>Base imponible Objetivo vs. Real</td><td id="bBases">-</td></tr>
        </table>
        <div class="note-box" id="kNota"></div>
        <div class="cta-banner">
          <h3>¿Vas a reinvertir el dinero en otra vivienda?</h3>
          <p>Calcula el ITP de tu próxima compra o descubre pisos con margen real en subasta.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-inmobiliaria">Calculadora ITP Compra →</a>
            <a class="btn-ghost" href="/observatorio">Observatorio de cierres BOE</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    const COEF={0:0.15,1:0.15,2:0.14,3:0.15,4:0.17,5:0.18,6:0.19,7:0.18,8:0.15,9:0.12,10:0.10,11:0.09,12:0.09,13:0.09,14:0.09,15:0.10,16:0.13,17:0.17,18:0.23,19:0.29,20:0.40};
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const comp=Math.max(0,+document.getElementById('pCompra').value||0);
      const vent=Math.max(0,+document.getElementById('pVenta').value||0);
      const suelo=Math.max(0,+document.getElementById('pSuelo').value||0);
      const pctS=Math.min(100,Math.max(1,+document.getElementById('pPctSuelo').value||45))/100;
      const anos=Math.min(20,Math.max(0,Math.floor(+document.getElementById('pAnos').value||0)));
      const tipo=Math.min(30,Math.max(1,+document.getElementById('pTipo').value||29))/100;
      const gan=vent-comp;
      const coef=COEF[anos]??0.40;
      if(gan<=0){
        document.getElementById('kMin').textContent='0 € (Exento)';
        document.getElementById('kAhorro').textContent='Sin ganancia';
        document.getElementById('kObj').textContent='0 €';
        document.getElementById('kReal').textContent='0 €';
        document.getElementById('bGan').textContent=fmt(gan);
        document.getElementById('bCoef').textContent=coef.toFixed(2);
        document.getElementById('bBases').textContent='0 € / 0 €';
        document.getElementById('kNota').textContent='Al no existir incremento de valor (vendes igual o por debajo del precio de compra), la operación NO está sujeta a Plusvalía Municipal (solo debes presentar la declaración acreditándolo).';
        return;
      }
      const baseObj=suelo*coef;
      const baseReal=gan*pctS;
      const cuotaObj=baseObj*tipo;
      const cuotaReal=baseReal*tipo;
      const minC=Math.min(cuotaObj,cuotaReal);
      const ahorro=Math.abs(cuotaObj-cuotaReal);
      const ganador=cuotaObj<=cuotaReal?'Método Objetivo':'Método Real';
      document.getElementById('kMin').textContent=fmt(minC);
      document.getElementById('kAhorro').textContent=fmt(ahorro);
      document.getElementById('kObj').textContent=fmt(cuotaObj);
      document.getElementById('kReal').textContent=fmt(cuotaReal);
      document.getElementById('bGan').textContent=fmt(gan);
      document.getElementById('bCoef').textContent=coef.toFixed(2)+' ('+anos+' años)';
      document.getElementById('bBases').textContent=fmt(baseObj)+' / '+fmt(baseReal);
      document.getElementById('kNota').textContent='Te conviene elegir el '+ganador+': por ley tienes derecho a tributar por el método que arroje una base imponible menor.';
    }
    calc();
    """
    faqs = [
        ("¿Quién paga la Plusvalía Municipal al vender un piso?", "En una compraventa la paga el vendedor (salvo que el vendedor sea no residente fiscal en España). En una herencia o donación la paga quien recibe el inmueble."),
        ("¿Puedo elegir entre el método objetivo y el real?", "Sí, tras la reforma del IIVTNU el contribuyente tiene derecho a elegir el método que resulte más favorable, y si vendes con pérdidas no pagas Plusvalía Municipal."),
    ]
    return _wrap_page(
        "calculadora-plusvalia-municipal",
        "Calculadora de Plusvalía Municipal 2026 (Método Objetivo vs. Real) | RadarAlertas",
        "Calcula gratis la Plusvalía Municipal en España en 2026 comparando automáticamente el método objetivo y el método de ganancia real para pagar lo mínimo legal.",
        "PLUSVALÍA MUNICIPAL 2026",
        "Calculadora de Plusvalía Municipal 2026 (Objetivo vs. Real)",
        "Compara en un segundo los dos métodos legales del impuesto municipal (IIVTNU) y descubre cuál te sale más barato al vender o heredar.",
        body, js, faqs,
    )


def _build_transferencia_coche() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos del vehículo y comprador</h2>
        <div class="form-row">
          <div>
            <label for="cCcaa">Comunidad Autónoma del comprador</label>
            <select id="cCcaa" onchange="calc()">
              <option value="4">Comunidad de Madrid (4%)</option>
              <option value="5">Cataluña (5%)</option>
              <option value="4">Andalucía (4% · 8% si >15 CVF)</option>
              <option value="6">Comunidad Valenciana (6%)</option>
              <option value="4">País Vasco (4%)</option>
              <option value="8">Galicia (8%)</option>
              <option value="5">Castilla y León (5%)</option>
              <option value="5.5">Canarias (5,5%)</option>
              <option value="6">Castilla-La Mancha (6%)</option>
              <option value="4">Región de Murcia (4%)</option>
              <option value="4">Aragón (4%)</option>
              <option value="4">Islas Baleares (4%)</option>
              <option value="6">Extremadura (6%)</option>
              <option value="4">Asturias (4%)</option>
              <option value="4">Navarra (4%)</option>
              <option value="8">Cantabria (8%)</option>
              <option value="4">La Rioja (4%)</option>
            </select>
          </div>
          <div><label for="cPrecio">Precio de compra o valor Hacienda (€)</label><input type="number" id="cPrecio" value="12000" step="500" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="cEdad">Antigüedad del vehículo (tablas BOE)</label>
            <select id="cEdad" onchange="calc()">
              <option value="1.00">Menos de 1 año (100%)</option>
              <option value="0.84">1 a 2 años (84%)</option>
              <option value="0.67">2 a 3 años (67%)</option>
              <option value="0.56">3 a 4 años (56%)</option>
              <option value="0.47">4 a 5 años (47%)</option>
              <option value="0.39" selected>5 a 6 años (39%)</option>
              <option value="0.34">6 a 7 años (34%)</option>
              <option value="0.28">7 a 8 años (28%)</option>
              <option value="0.24">8 a 9 años (24%)</option>
              <option value="0.19">9 a 10 años (19%)</option>
              <option value="0.17">10 a 11 años (17%)</option>
              <option value="0.13">11 a 12 años (13%)</option>
              <option value="0.10">Más de 12 años (10%)</option>
            </select>
          </div>
          <div>
            <label for="cGest">¿Lo haces por tu cuenta o gestoría?</label>
            <select id="cGest" onchange="calc()">
              <option value="0">Por mi cuenta en DGT (0 € gestoría)</option>
              <option value="75">Con gestoría online (~75 €)</option>
            </select>
          </div>
        </div>
      </section>
      <section class="card">
        <h2>Coste total del cambio de nombre</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Total transferencia</div><div class="kpi-val" id="kTot">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">ITP autonómico (Mod. 620)</div><div class="kpi-val" id="kItp">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Tasa oficial DGT</div><div class="kpi-val">55,70 €</div></div>
          <div class="kpi"><div class="kpi-lbl">Base orientativa tablas</div><div class="kpi-val" id="kBase">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Impuesto ITP autonómico</td><td id="bItp">-</td></tr>
          <tr><td>Tasa cambio titularidad DGT</td><td>55,70 €</td></tr>
          <tr><td>Informe completo DGT (recomendado antes de pagar)</td><td>8,67 €</td></tr>
          <tr><td>Gestoría (opcional)</td><td id="bGest">-</td></tr>
          <tr class="total"><td>Total estimado cambio de titularidad</td><td id="bTot">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Buscas coches con descuento real en subastas oficiales?</h3>
          <p>En RadarAlertas rastreamos vehículos embargados y de subasta pública en toda España con matrícula, año e impuestos estimados.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/#catalogo">Ver vehículos en subasta →</a>
            <a class="btn-ghost" href="/curso/coches-embargados-boe">Guía coches embargados gratis</a>
          </div>
        </div>
      </section>
    </div>
    <section class="section">
      <h2>Transferencia de coche por Comunidad Autónoma (2026)</h2>
      <div class="suite-grid" style="grid-template-columns:repeat(auto-fill,minmax(175px,1fr));">
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/madrid"><strong>Madrid · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/cataluna"><strong>Cataluña · ITP 5%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/andalucia"><strong>Andalucía · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/comunidad-valenciana"><strong>Valencia · ITP 6%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/galicia"><strong>Galicia · ITP 8%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/pais-vasco"><strong>País Vasco · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/castilla-y-leon"><strong>Castilla y León · 5%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/canarias"><strong>Canarias · 5,5%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/castilla-la-mancha"><strong>Castilla-La Mancha · 6%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/region-de-murcia"><strong>Murcia · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/aragon"><strong>Aragón · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/islas-baleares"><strong>Baleares · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/extremadura"><strong>Extremadura · 6%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/asturias"><strong>Asturias · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/navarra"><strong>Navarra · ITP 4%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/cantabria"><strong>Cantabria · ITP 8%</strong></a>
        <a class="suite-card" style="padding:10px 12px;" href="/calculadora-transferencia-coche/la-rioja"><strong>La Rioja · ITP 4%</strong></a>
      </div>
    </section>
    """
    js = """
    function fmt(n){return n.toLocaleString('es-ES',{minimumFractionDigits:2,maximumFractionDigits:2})+' €';}
    function calc(){
      const itpPct=(+document.getElementById('cCcaa').value||4)/100;
      const precio=Math.max(0,+document.getElementById('cPrecio').value||0);
      const dep=+document.getElementById('cEdad').value||0.39;
      const gest=+document.getElementById('cGest').value||0;
      const dgt=55.70;
      const itp=precio*itpPct;
      const tot=itp+dgt+gest;
      document.getElementById('kTot').textContent=fmt(tot);
      document.getElementById('kItp').textContent=fmt(itp);
      document.getElementById('kBase').textContent=Math.round(dep*100)+'% valor nuevo';
      document.getElementById('bItp').textContent=fmt(itp);
      document.getElementById('bGest').textContent=fmt(gest);
      document.getElementById('bTot').textContent=fmt(tot);
    }
    calc();
    """
    faqs = [
        ("¿Cuánto cuesta la tasa de la DGT para cambiar un coche de nombre?", "La tasa oficial de transferencia de vehículos de la DGT es de 55,70 € (27,85 € en ciclomotores). A eso se suma el ITP de la Comunidad Autónoma del comprador."),
        ("¿Sobre qué valor se paga el ITP de un coche de segunda mano?", "Hacienda aplica el tipo de tu comunidad sobre el valor más alto entre el precio que figure en el contrato de compraventa y el valor venal oficial de las tablas del Ministerio de Hacienda según los años del coche."),
    ]
    return _wrap_page(
        "calculadora-transferencia-coche",
        "Calculadora Transferencia de Coche 2026: ITP por CCAA + Tasa DGT | RadarAlertas",
        "Calcula cuánto cuesta cambiar de nombre un coche de segunda mano en España en 2026: ITP por Comunidad Autónoma, tasa oficial DGT (55,70 €) y depreciación por antigüedad.",
        "VEHÍCULOS · DGT 2026",
        "Calculadora de Transferencia de Coche de Segunda Mano (2026)",
        "Calcula al instante cuánto pagarás de ITP autonómico y tasa de la DGT para cambiar un vehículo de titular en cualquier Comunidad Autónoma.",
        body, js, faqs,
    )


def _build_sueldo_funcionario() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Grupo profesional y complementos</h2>
        <div class="form-row">
          <div>
            <label for="fGrupo">Grupo / Subgrupo (AGE 2026)</label>
            <select id="fGrupo" onchange="presetGrupo()">
              <option value="A1">Grupo A1 (Grado / Licenciatura)</option>
              <option value="A2">Grupo A2 (Grado / Diplomatura)</option>
              <option value="B">Grupo B (Técnico Superior FP)</option>
              <option value="C1" selected>Grupo C1 (Bachillerato / Técnico)</option>
              <option value="C2">Grupo C2 (ESO / Auxiliar Admin.)</option>
            </select>
          </div>
          <div><label for="fTrienios">Trienios cumplidos (cada 3 años)</label><input type="number" id="fTrienios" value="1" min="0" max="15" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="fDestino">Complemento de Destino (€/mes)</label><input type="number" id="fDestino" value="440" step="20" oninput="calc()"></div>
          <div><label for="fEspec">Complemento Específico (€/mes)</label><input type="number" id="fEspec" value="380" step="20" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="fIrpf">Retención IRPF estimada (%)</label><input type="number" id="fIrpf" value="16" min="2" max="45" step="0.5" oninput="calc()"></div>
          <div>
            <label for="fPagas">Distribución pagas</label>
            <select id="fPagas" onchange="calc()">
              <option value="14">14 pagas (12 + 2 extras)</option>
              <option value="12">12 pagas prorrateadas</option>
            </select>
          </div>
        </div>
      </section>
      <section class="card">
        <h2>Estimación salarial 2026</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Sueldo neto mensual</div><div class="kpi-val" id="kNeto">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Bruto anual total</div><div class="kpi-val" id="kBrutoA">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Neto anual total</div><div class="kpi-val" id="kNetoA">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Plus por trienios/mes</div><div class="kpi-val" id="kTri">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Sueldo base mensual</td><td id="bBase">-</td></tr>
          <tr><td>Complemento Destino + Específico</td><td id="bComp">-</td></tr>
          <tr><td>Retención IRPF + Seg. Social / MUFACE (~6,5%)</td><td id="bRet">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Buscas oposiciones abiertas ahora mismo en tu provincia?</h3>
          <p>Consulta gratis todas las convocatorias de empleo público del BOE, incluyendo plazas sin carrera universitaria (C1 y C2).</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/empleo">Ver plazas de Empleo Público →</a>
            <a class="btn-ghost" href="/empleo/sin-carrera">Oposiciones sin carrera</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    const GRUPOS={
      A1:{base:1350,tri:51.9,dest:780,esp:650,irpf:22},
      A2:{base:1165,tri:42.3,dest:620,esp:500,irpf:19},
      B:{base:1020,tri:37.1,dest:510,esp:430,irpf:17},
      C1:{base:875,tri:32.0,dest:440,esp:380,irpf:16},
      C2:{base:730,tri:21.8,dest:360,esp:310,irpf:13}
    };
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function presetGrupo(){
      const g=GRUPOS[document.getElementById('fGrupo').value]||GRUPOS.C1;
      document.getElementById('fDestino').value=g.dest;
      document.getElementById('fEspec').value=g.esp;
      document.getElementById('fIrpf').value=g.irpf;
      calc();
    }
    function calc(){
      const g=GRUPOS[document.getElementById('fGrupo').value]||GRUPOS.C1;
      const triN=Math.max(0,+document.getElementById('fTrienios').value||0);
      const dest=Math.max(0,+document.getElementById('fDestino').value||0);
      const esp=Math.max(0,+document.getElementById('fEspec').value||0);
      const irpf=(+document.getElementById('fIrpf').value||16)/100;
      const pagas=+document.getElementById('fPagas').value||14;
      const triMes=triN*g.tri;
      const brutoMes=g.base+triMes+dest+esp;
      const extra=(g.base*0.78)+triMes+dest+esp;
      const brutoAnual=brutoMes*12+extra*2;
      const ss=0.065;
      const netoAnual=brutoAnual*(1-irpf-ss);
      const netoMes=netoAnual/pagas;
      document.getElementById('kNeto').textContent=fmt(netoMes)+'/mes';
      document.getElementById('kBrutoA').textContent=fmt(brutoAnual);
      document.getElementById('kNetoA').textContent=fmt(netoAnual);
      document.getElementById('kTri').textContent=fmt(triMes);
      document.getElementById('bBase').textContent=fmt(g.base);
      document.getElementById('bComp').textContent=fmt(dest+esp);
      document.getElementById('bRet').textContent='-'+fmt(brutoAnual*(irpf+ss))+'/año';
    }
    calc();
    """
    faqs = [
        ("¿Cuánto cobra un auxiliar administrativo (C2) o administrativo (C1) en 2026?", "Un funcionario C2 suele moverse entre 1.250 € y 1.500 € netos/mes (en 14 pagas), y un C1 entre 1.450 € y 1.800 € netos/mes según el complemento específico del ministerio, comunidad o ayuntamiento."),
        ("¿Cómo suben los trienios?", "Cada 3 años de antigüedad en la Administración pública se consolida un nuevo trienio que se suma a las 12 nóminas ordinarias y a las 2 pagas extra."),
    ]
    return _wrap_page(
        "calculadora-sueldo-funcionario",
        "Calculadora de Sueldo Neto de Funcionario 2026 (A1, A2, B, C1 y C2) | RadarAlertas",
        "Calcula cuánto cobra un funcionario en España en 2026 según grupo (A1, A2, B, C1, C2), trienios, complemento de destino, específico e IRPF.",
        "EMPLEO PÚBLICO 2026",
        "Calculadora de Sueldo Neto de Funcionario (Grupos A1 a C2)",
        "Estima tu nómina mensual y bruto anual en la Administración Pública con trienios y complementos, y descubre qué convocatorias están abiertas hoy.",
        body, js, faqs,
    )


def _build_baja_temeraria() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Ofertas presentadas en la licitación</h2>
        <div class="form-row">
          <div><label for="lPbl">Presupuesto Base de Licitación sin IVA (€)</label><input type="number" id="lPbl" value="100000" step="1000" oninput="calc()"></div>
          <div><label for="lMia">Tu oferta propuesta sin IVA (€)</label><input type="number" id="lMia" value="76000" step="1000" oninput="calc()"></div>
        </div>
        <label for="lOtras">Ofertas de los demás licitadores (separadas por comas, en €)</label>
        <textarea id="lOtras" rows="3" oninput="calc()">88000, 85000, 91000, 84000</textarea>
        <div class="note-box">Aplica la regla oficial del <strong>Art. 85 del RGLCAP</strong> (criterio precio como único criterio de adjudicación en LCSP).</div>
      </section>
      <section class="card">
        <h2>Análisis de oferta anormalmente baja</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Umbral baja temeraria</div><div class="kpi-val" id="kUmb">-</div></div>
          <div class="kpi green" id="boxEst"><div class="kpi-lbl">Estado de tu oferta</div><div class="kpi-val" id="kEst">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Media de ofertas</div><div class="kpi-val" id="kMed">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Tu baja sobre PBL</div><div class="kpi-val" id="kBaja">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Número total de licitadores</td><td id="bN">-</td></tr>
          <tr><td>Regla Art. 85 RGLCAP aplicada</td><td id="bRegla">-</td></tr>
          <tr><td>Margen respecto al umbral temerario</td><td id="bMarg">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Buscas licitaciones y contratos públicos abiertos hoy?</h3>
          <p>Consulta contratos públicos filtrados y alertas gratuitas para empresas y autónomos.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/licitaciones">Ver Licitaciones abiertas →</a>
            <a class="btn-ghost" href="/ayudas">Ver Ayudas para empresas</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const pbl=Math.max(1,+document.getElementById('lPbl').value||100000);
      const mia=Math.max(0,+document.getElementById('lMia').value||0);
      const raw=(document.getElementById('lOtras').value||'').split(/[,;\\n]+/).map(x=>parseFloat(x.trim())).filter(x=>!isNaN(x)&&x>0);
      const all=[mia,...raw].filter(x=>x>0);
      const n=all.length;
      const media=all.reduce((a,b)=>a+b,0)/Math.max(1,n);
      let umbral=0, regla='';
      if(n===1){ umbral=pbl*0.75; regla='1 licitador: baja > 25% PBL'; }
      else if(n===2){ const otra=raw[0]||mia; umbral=otra*0.80; regla='2 licitadores: > 20% inferior a la otra'; }
      else if(n===3){ umbral=Math.min(media*0.90, pbl*0.75); regla='3 licitadores: > 10% inferior a la media'; }
      else {
        const filtradas=all.filter(x=>x<=media*1.10);
        const media2=(filtradas.length?filtradas:all).reduce((a,b)=>a+b,0)/Math.max(1,(filtradas.length?filtradas:all).length);
        umbral=media2*0.90;
        regla='4+ licitadores: > 10% inferior a media depurada';
      }
      const temeraria=mia<umbral;
      const bajaPct=((pbl-mia)/pbl)*100;
      const diff=mia-umbral;
      document.getElementById('kUmb').textContent=fmt(umbral);
      document.getElementById('kEst').textContent=temeraria?'⚠️ EN BAJA TEMERARIA':'✅ OFERTA ADMITIDA';
      document.getElementById('boxEst').className='kpi '+(temeraria?'red':'green');
      document.getElementById('kMed').textContent=fmt(media);
      document.getElementById('kBaja').textContent=bajaPct.toFixed(1)+'%';
      document.getElementById('bN').textContent=n+' ofertas';
      document.getElementById('bRegla').textContent=regla;
      document.getElementById('bMarg').textContent=(diff>=0?'+':'')+fmt(diff);
    }
    calc();
    """
    faqs = [
        ("¿Qué pasa si mi oferta incurre en baja temeraria?", "No quedas excluido automáticamente: la Mesa de Contratación debe darte audiencia (Art. 149 LCSP) para que justifiques con números reales la viabilidad de tu precio."),
        ("¿Sirve esta fórmula para todas las licitaciones?", "Aplica la regla por defecto del Art. 85 del RGLCAP cuando el precio es el único criterio. Si el pliego (PCAP) establece varios criterios, revisa siempre la fórmula específica del pliego."),
    ]
    return _wrap_page(
        "calculadora-baja-temeraria",
        "Calculadora de Baja Temeraria en Licitaciones (Art. 85 RGLCAP / LCSP) | RadarAlertas",
        "Calcula gratis el umbral de oferta anormalmente baja o baja temeraria en licitaciones públicas de España según el artículo 85 del RGLCAP.",
        "LICITACIONES · LCSP",
        "Calculadora de Baja Temeraria en Licitaciones Públicas",
        "Comprueba en segundos si tu oferta económica entra en presunción de anormalidad según el número de licitadores y el Art. 85 del RGLCAP.",
        body, js, faqs,
    )


def _build_irpf_ayudas() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos de tu subvención o ayuda pública</h2>
        <div class="form-row">
          <div><label for="aImporte">Importe de la ayuda recibida (€)</label><input type="number" id="aImporte" value="3000" step="250" oninput="calc()"></div>
          <div><label for="aBase">Tu base liquidable anual habitual (€)</label><input type="number" id="aBase" value="24000" step="1000" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="aTipo">Tipo de ayuda</label>
            <select id="aTipo" onchange="calc()">
              <option value="general">Bono Alquiler Joven / Compra vivienda / MOVES / Placas (Base General)</option>
              <option value="exenta">Beca pública de estudios / Ayuda exenta por ley (0%)</option>
            </select>
          </div>
          <div>
            <label for="aFrac">¿Se puede imputar en 4 años?</label>
            <select id="aFrac" onchange="calc()">
              <option value="1">Todo en un solo año (regla general)</option>
              <option value="4">Fraccionada en 4 años (ej. ayudas eficiencia/defectos estructurales)</option>
            </select>
          </div>
        </div>
      </section>
      <section class="card">
        <h2>Impacto estimado en tu Declaración de la Renta</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Ayuda neta que te queda</div><div class="kpi-val" id="kNeta">-</div></div>
          <div class="kpi amber"><div class="kpi-lbl">IRPF estimado a pagar</div><div class="kpi-val" id="kIrpf">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Tipo marginal aplicado</div><div class="kpi-val" id="kMarg">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Obligación de declarar</div><div class="kpi-val" id="kDecl">-</div></div>
        </div>
        <div class="note-box" id="kNota"></div>
        <div class="cta-banner">
          <h3>¿Quieres ver qué ayudas y subvenciones están abiertas hoy?</h3>
          <p>Consulta gratis nuestro radar diario de convocatorias de la BDNS para vivienda, autónomos y familias.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/ayudas">Ver Ayudas Públicas abiertas →</a>
            <a class="btn-ghost" href="/empleo">Ver Empleo Público</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    const TRAMOS=[[12450,0.19],[20200,0.24],[35200,0.30],[60000,0.37],[300000,0.45],[1e12,0.47]];
    function cuota(b){
      let prev=0, tot=0;
      for(const [lim,t] of TRAMOS){
        if(b>prev){ tot+=(Math.min(b,lim)-prev)*t; prev=lim; }
      }
      return tot;
    }
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const imp=Math.max(0,+document.getElementById('aImporte').value||0);
      const base=Math.max(0,+document.getElementById('aBase').value||0);
      const tipo=document.getElementById('aTipo').value;
      const frac=+document.getElementById('aFrac').value||1;
      if(tipo==='exenta'){
        document.getElementById('kNeta').textContent=fmt(imp);
        document.getElementById('kIrpf').textContent='0 €';
        document.getElementById('kMarg').textContent='0% (Exenta)';
        document.getElementById('kDecl').textContent='No computa';
        document.getElementById('kNota').textContent='Las becas públicas regladas y ciertas ayudas de eficiencia energética en vivienda habitual están exentas en IRPF.';
        return;
      }
      const impAnio=imp/frac;
      const irpfAnio=cuota(base+impAnio)-cuota(base);
      const irpfTotal=irpfAnio*frac;
      const marg=imp>0?(irpfTotal/imp)*100:0;
      document.getElementById('kNeta').textContent=fmt(imp-irpfTotal);
      document.getElementById('kIrpf').textContent=fmt(irpfTotal);
      document.getElementById('kMarg').textContent=marg.toFixed(1)+'%';
      document.getElementById('kDecl').textContent=imp>1000?'Sí (> 1.000 €)':'Revisar ingresos';
      document.getElementById('kNota').textContent=imp>1000
        ?'Ojo: recibir más de 1.000 € en ganancias patrimoniales / subvenciones no exentas obliga a presentar la Declaración de la Renta aunque cobres menos de 22.000 €.'
        :'La subvención tributa como ganancia patrimonial en tu base general del IRPF del año en que la cobras efectivamente.';
    }
    calc();
    """
    faqs = [
        ("¿El Bono Alquiler Joven o el Plan MOVES tributan en la Renta?", "Sí, salvo exención expresa en la ley, la mayoría de ayudas públicas (Bono Alquiler Joven, Plan MOVES, ayudas compra vivienda) tributan como ganancia patrimonial en la base general del IRPF del año en que las cobras."),
        ("¿Me obliga a hacer la Renta cobrar una subvención de más de 1.000 €?", "Sí, en general percibir subvenciones no exentas por importe superior a 1.000 € anuales obliga a presentar la declaración del IRPF."),
    ]
    return _wrap_page(
        "calculadora-irpf-ayudas",
        "Calculadora IRPF de Subvenciones y Ayudas Públicas 2026 | RadarAlertas",
        "Calcula cuánto tendrás que pagar en la Declaración de la Renta (IRPF) al cobrar una subvención pública en España (Bono Alquiler Joven, Plan MOVES, ayudas vivienda).",
        "AYUDAS Y SUBVENCIONES",
        "Calculadora de Tributación IRPF de Subvenciones y Ayudas (2026)",
        "Descubre cuánto te queda limpio después de Hacienda al cobrar una ayuda pública y si te obliga a presentar la Declaración de la Renta.",
        body, js, faqs,
    )


def generar_suite_calculadoras() -> int:
    pages = {
        "calculadoras": _build_hub(),
        "calculadora-puja-subasta": _build_puja_subasta(),
        "calculadora-hipoteca": _build_hipoteca(),
        "calculadora-plusvalia-municipal": _build_plusvalia(),
        "calculadora-transferencia-coche": _build_transferencia_coche(),
        "calculadora-sueldo-funcionario": _build_sueldo_funcionario(),
        "calculadora-baja-temeraria": _build_baja_temeraria(),
        "calculadora-irpf-ayudas": _build_irpf_ayudas(),
    }
    for slug, html_content in pages.items():
        out_dir = DOCS_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(html_content, encoding="utf-8")
    print(f"Generadas {len(pages)} páginas de la Suite de Calculadoras SEO en {DOCS_DIR}")
    return len(pages)


if __name__ == "__main__":
    generar_suite_calculadoras()
