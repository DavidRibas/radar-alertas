"""
Generador de la Página Pública SEO: Observatorio de Adjudicaciones BOE (`/observatorio`)
=======================================================================================
Compila los datos reales acumulados en `docs/data/benchmarks_cierre.json` (alimentado por
Neon PostgreSQL `historico_cierres`) en una página estática SEO Editorial Light servida a
0 € desde Vercel CDN, diseñada para posicionar por búsquedas de alta intención:
  - "a qué precio se adjudican las subastas del BOE"
  - "porcentaje adjudicación subastas judiciales España"
  - "subastas LO 1/2025 puja secreta resultados reales"
"""
import html as _html
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

SITE_URL = "https://radaralertas.com"


def _esc(val) -> str:
    return _html.escape(str(val or ""), quote=True)


def _fmt_eur(num) -> str:
    try:
        n = round(float(num or 0))
        return f"{n:,} €".replace(",", ".")
    except Exception:
        return "0 €"


def _regimen_badge(code: str) -> tuple[str, str]:
    c = (code or "").upper()
    if c == "LO_1_2025":
        return ("🔒 LO 1/2025 · 20% Secreta", "pill-amber")
    if c in ("AEAT_5PCT", "ADMINISTRATIVA_AEAT"):
        return ("🏛️ AEAT · 5%", "pill-purple")
    if c == "NOTARIAL":
        return ("📜 Notarial · 5%", "pill-slate")
    if c == "PRE_2025":
        return ("🔓 Pre-2025 · 5% Pública", "pill-blue")
    return ("⚖️ BOE", "pill-slate")


def render_observatorio_html(bench: Dict, fecha_hoy: str = "") -> str:
    fecha_hoy = fecha_hoy or datetime.now().strftime("%d/%m/%Y")
    total_cl = int(bench.get("total_cierres_registrados") or 0)
    glob = bench.get("global") or {}
    viv = glob.get("vivienda") or {}
    por_reg = bench.get("por_regimen") or {}
    por_prov = bench.get("por_provincia") or {}
    ultimos = bench.get("ultimos_cierres") or []

    med_viv = viv.get("mediana_pct_adjudicacion")
    med_viv_txt = f"{med_viv:.1f}%" if med_viv is not None else "En cálculo"
    des_viv_txt = f"{viv.get('pct_desiertas', 0.0):.1f}%" if viv else "—"

    lo25 = por_reg.get("LO_1_2025") or {}
    pre25 = por_reg.get("PRE_2025") or {}
    aeat = por_reg.get("AEAT_5PCT") or por_reg.get("ADMINISTRATIVA_AEAT") or {}

    def _reg_card(titulo: str, sub: str, st: Dict, cls: str) -> str:
        n = int(st.get("n") or 0)
        med = st.get("mediana_pct_adjudicacion")
        med_s = f"{med:.1f}%" if med is not None else "—"
        des_s = f"{st.get('pct_desiertas', 0.0):.1f}%" if n > 0 else "—"
        return f"""
        <div class="reg-card {cls}">
          <div class="reg-top"><strong>{_esc(titulo)}</strong><span class="reg-n">{n} cierres</span></div>
          <div class="reg-sub">{_esc(sub)}</div>
          <div class="reg-metrics">
            <div><span class="mlbl">Mediana adjudicación</span><strong class="mval">{_esc(med_s)}</strong></div>
            <div><span class="mlbl">Desiertas</span><strong class="mval">{_esc(des_s)}</strong></div>
          </div>
        </div>
        """

    reg_cards_html = (
        _reg_card("LO 1/2025 (Puja Secreta · 20%)", "Sin prórroga final · 20 días pago remate", lo25, "reg-amber")
        + _reg_card("Régimen Pre-2025 (Puja Pública · 5%)", "Prórroga hasta 24h · 40 días pago remate", pre25, "reg-blue")
        + _reg_card("Agencia Tributaria (AEAT · 5%)", "Subasta administrativa RGR · 15 días", aeat, "reg-purple")
    )

    # Filas de últimos cierres reales
    rows_cierres = ""
    provs_disponibles = set()
    for c in ultimos:
        sid = str(c.get("id_subasta") or "")
        prov = str(c.get("provincia") or "espana").lower()
        provs_disponibles.add(prov)
        loc = str(c.get("localidad") or prov.title())
        sub = str(c.get("subtipo") or "inmueble").capitalize()
        reg_lbl, reg_cls = _regimen_badge(str(c.get("regimen_legal") or ""))
        val_s = _fmt_eur(c.get("valor_subasta"))
        desierta = bool(c.get("quedo_desierta"))
        puja_s = "Desierta (0 pujas)" if desierta else _fmt_eur(c.get("mejor_postura_final"))
        pct = c.get("pct_adjudicacion")
        if desierta:
            pct_html = '<span class="pill pill-slate">0% · Desierta</span>'
        elif pct is not None and float(pct) <= 70.0:
            pct_html = f'<span class="pill pill-green">{float(pct):.1f}%</span>'
        elif pct is not None and float(pct) <= 105.0:
            pct_html = f'<span class="pill pill-blue">{float(pct):.1f}%</span>'
        elif pct is not None:
            pct_html = f'<span class="pill pill-amber">{float(pct):.1f}%</span>'
        else:
            pct_html = '<span class="pill pill-slate">—</span>'
        fecha_c = str(c.get("fecha_conclusion") or "")[:10]
        url_boe = f"https://subastas.boe.es/detalleSubasta.php?idSub={_esc(sid)}&ver=5"
        rows_cierres += f"""
        <tr data-prov="{_esc(prov)}" data-reg="{_esc(c.get('regimen_legal') or '')}">
          <td><a href="{url_boe}" target="_blank" rel="noopener noreferrer" class="exp-link">{_esc(sid)} ↗</a><div class="td-sub">{_esc(fecha_c)}</div></td>
          <td><strong>{_esc(loc)}</strong><div class="td-sub">{_esc(sub)} · CP {_esc(c.get('codigo_postal') or '—')}</div></td>
          <td><span class="pill {reg_cls}">{reg_lbl}</span></td>
          <td class="num">{val_s}</td>
          <td class="num"><strong>{puja_s}</strong></td>
          <td class="num">{pct_html}</td>
        </tr>
        """

    # Tabla agregada por provincia
    prov_rows = ""
    prov_items = [
        (k.split("|")[0], v)
        for k, v in por_prov.items()
        if k.endswith("|all") and int(v.get("n") or 0) > 0
    ]
    prov_items.sort(key=lambda kv: (-int(kv[1].get("n") or 0), kv[0]))
    for slug_p, st in prov_items[:30]:
        med = st.get("mediana_pct_adjudicacion")
        med_s = f"{med:.1f}%" if med is not None else "Desierta"
        rango = f"{st['min_pct']:.1f}% – {st['max_pct']:.1f}%" if (st.get("min_pct") is not None and st.get("max_pct") is not None) else "—"
        prov_rows += f"""
        <tr>
          <td><a href="/subastas/{_esc(slug_p)}" class="exp-link">{_esc(slug_p.replace('-', ' ').title())}</a></td>
          <td class="num">{int(st.get('n') or 0)}</td>
          <td class="num"><strong>{_esc(med_s)}</strong></td>
          <td class="num">{float(st.get('pct_desiertas') or 0):.1f}%</td>
          <td class="num">{_esc(rango)}</td>
        </tr>
        """

    opt_provs = "".join(
        f'<option value="{_esc(p)}">{_esc(p.replace("-", " ").title())}</option>'
        for p in sorted(provs_disponibles)
    )

    ld_dataset = json.dumps({
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "Observatorio de Precios Reales de Adjudicación de Subastas del BOE en España",
        "description": "Histórico verificable de precios de cierre, porcentaje sobre valor de subasta y tasa de subastas desiertas en subastas.boe.es, segmentado por provincia y régimen LO 1/2025 vs Pre-2025.",
        "url": f"{SITE_URL}/observatorio",
        "creator": {"@type": "Organization", "name": "RadarAlertas", "url": SITE_URL},
        "temporalCoverage": "2026/..",
        "spatialCoverage": "ES",
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by/4.0/",
    }, ensure_ascii=False)

    ld_faq = json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "¿A qué porcentaje de la tasación se adjudican realmente las subastas del BOE en España?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f"Según los cierres reales registrados en el Observatorio de RadarAlertas, la mediana actual en vivienda se sitúa en el {med_viv_txt} del valor de subasta, con grandes diferencias entre capitales de alta competencia y subastas bajo el nuevo régimen LO 1/2025 de puja secreta y depósito del 20%."
                }
            },
            {
                "@type": "Question",
                "name": "¿Cómo afecta la LO 1/2025 (puja secreta y depósito del 20%) al precio final de adjudicación?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Al exigir un depósito cuatro veces mayor (20% frente al 5% anterior) y eliminar las pujas públicas y la prórroga de 24 horas, reduce el número de postores especulativos y evita las guerras de pujas en los últimos minutos."
                }
            }
        ]
    }, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Observatorio de Subastas BOE 2026: Precios Reales de Adjudicación | RadarAlertas</title>
  <meta name="description" content="Consulta a qué precio real se adjudican las subastas judiciales del BOE y AEAT en España. Datos verificados de cierres, % sobre valor de subasta, desiertas y comparativa LO 1/2025 vs Pre-2025.">
  <link rel="canonical" href="{SITE_URL}/observatorio">
  <meta property="og:title" content="Observatorio de Precios Reales de Subastas del BOE | RadarAlertas">
  <meta property="og:description" content="Precios reales de adjudicación, tasa de desiertas y comparativa LO 1/2025 (20% secreta) vs Pre-2025 (5% pública) actualizados cada día.">
  <meta property="og:url" content="{SITE_URL}/observatorio">
  <meta property="og:type" content="website">
  <link rel="icon" type="image/png" href="/assets/icon-192.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
  <script defer src="/_vercel/insights/script.js"></script>
  <script type="application/ld+json">{ld_dataset}</script>
  <script type="application/ld+json">{ld_faq}</script>
  <style>
    :root {{ --bg:#F8FAFC; --surface:#FFFFFF; --subtle:#F1F5F9; --ink:#0F172A; --muted:#475569; --border:#E2E8F0; --primary:#1D4ED8; --green:#047857; --green-bg:#ECFDF5; --amber:#92400E; --amber-bg:#FEF3C7; --purple:#6B21A8; --purple-bg:#F3E8FF; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:'Inter',system-ui,sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; }}
    header {{ background:var(--surface); border-bottom:1px solid var(--border); position:sticky; top:0; z-index:40; }}
    .nav {{ max-width:1120px; margin:0 auto; padding:12px 20px; display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap; }}
    .brand {{ font-weight:800; font-size:1.05rem; color:var(--ink); text-decoration:none; display:flex; align-items:center; gap:9px; }}
    .brand-mark {{ width:28px; height:28px; border-radius:7px; background:#0F172A; color:#FFFFFF; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; }}
    .nav-links {{ display:flex; gap:16px; flex-wrap:wrap; }}
    .nav-links a {{ text-decoration:none; font-size:0.88rem; font-weight:600; color:var(--muted); }}
    .nav-links a.active, .nav-links a:hover {{ color:var(--primary); }}
    .wrap {{ max-width:1120px; margin:0 auto; padding:28px 20px 64px; }}
    .crumb {{ font-size:0.82rem; color:var(--muted); margin-bottom:12px; }}
    .crumb a {{ color:var(--muted); text-decoration:none; }}
    h1 {{ font-size:clamp(1.7rem, 3vw, 2.35rem); line-height:1.18; letter-spacing:-0.025em; margin:0 0 10px; }}
    .lead {{ font-size:1rem; color:var(--muted); max-width:780px; margin:0 0 24px; }}
    .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:14px; margin-bottom:24px; }}
    .kpi {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:16px 18px; }}
    .kpi-l {{ font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.04em; color:var(--muted); }}
    .kpi-v {{ font-size:1.6rem; font-weight:800; margin-top:4px; font-variant-numeric:tabular-nums; }}
    .kpi-v.blue {{ color:var(--primary); }}
    .kpi-v.green {{ color:var(--green); }}
    .reg-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:14px; margin-bottom:28px; }}
    .reg-card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:16px; border-top:4px solid var(--primary); }}
    .reg-card.reg-amber {{ border-top-color:#D97706; }}
    .reg-card.reg-purple {{ border-top-color:#7C3AED; }}
    .reg-top {{ display:flex; justify-content:space-between; align-items:center; gap:8px; font-size:0.92rem; }}
    .reg-n {{ font-size:0.74rem; font-weight:700; padding:2px 8px; border-radius:999px; background:var(--subtle); color:var(--muted); }}
    .reg-sub {{ font-size:0.8rem; color:var(--muted); margin:4px 0 12px; }}
    .reg-metrics {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
    .mlbl {{ display:block; font-size:0.72rem; color:var(--muted); text-transform:uppercase; font-weight:600; }}
    .mval {{ font-size:1.25rem; font-weight:800; font-variant-numeric:tabular-nums; }}
    .panel {{ background:var(--surface); border:1px solid var(--border); border-radius:14px; padding:20px; margin-bottom:24px; }}
    .panel-hdr {{ display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; margin-bottom:14px; }}
    .panel-hdr h2 {{ margin:0; font-size:1.15rem; }}
    .filters {{ display:flex; gap:8px; flex-wrap:wrap; }}
    select {{ padding:7px 10px; border-radius:8px; border:1px solid #CBD5E1; font-size:0.84rem; background:#fff; color:var(--ink); font-weight:600; }}
    .tbl-wrap {{ overflow-x:auto; }}
    table {{ width:100%; border-collapse:collapse; font-size:0.86rem; }}
    th {{ text-align:left; font-size:0.73rem; text-transform:uppercase; letter-spacing:0.04em; color:var(--muted); padding:10px 10px; border-bottom:1px solid var(--border); }}
    td {{ padding:11px 10px; border-bottom:1px solid var(--border); vertical-align:middle; }}
    th.num, td.num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
    .td-sub {{ font-size:0.74rem; color:var(--muted); margin-top:2px; }}
    .exp-link {{ color:var(--primary); font-weight:700; text-decoration:none; }}
    .exp-link:hover {{ text-decoration:underline; }}
    .pill {{ display:inline-block; padding:3px 9px; border-radius:999px; font-size:0.74rem; font-weight:700; white-space:nowrap; }}
    .pill-green {{ background:var(--green-bg); color:var(--green); }}
    .pill-blue {{ background:#EFF6FF; color:var(--primary); }}
    .pill-amber {{ background:var(--amber-bg); color:var(--amber); }}
    .pill-purple {{ background:var(--purple-bg); color:var(--purple); }}
    .pill-slate {{ background:var(--subtle); color:var(--muted); }}
    .alert-box {{ background:linear-gradient(135deg,#0F172A,#1E3A8A); color:#fff; border-radius:14px; padding:24px; margin-bottom:24px; }}
    .alert-box h2 {{ margin:0 0 6px; font-size:1.25rem; }}
    .alert-box p {{ margin:0 0 14px; color:#CBD5E1; font-size:0.9rem; }}
    .alert-form {{ display:flex; gap:10px; flex-wrap:wrap; }}
    .alert-form input, .alert-form select {{ flex:1 1 180px; padding:10px 12px; border-radius:8px; border:none; font-size:0.88rem; }}
    .alert-form button {{ padding:10px 18px; border-radius:8px; border:none; background:#10B981; color:#fff; font-weight:700; font-size:0.88rem; cursor:pointer; }}
    .cta-row {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:14px; }}
    .btn-primary {{ display:inline-flex; align-items:center; gap:6px; padding:10px 16px; border-radius:8px; background:var(--primary); color:#fff; font-weight:700; font-size:0.88rem; text-decoration:none; }}
    .btn-sec {{ display:inline-flex; align-items:center; gap:6px; padding:10px 16px; border-radius:8px; background:var(--surface); color:var(--ink); border:1px solid #CBD5E1; font-weight:700; font-size:0.88rem; text-decoration:none; }}
    footer {{ text-align:center; font-size:0.8rem; color:var(--muted); padding:24px 16px; border-top:1px solid var(--border); }}
  </style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
  <header>
    <div class="nav">
      <a href="/" class="brand"><span class="brand-mark"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 12l5-5"/><circle cx="12" cy="12" r="2"/></svg></span> RadarAlertas</a>
      <nav class="nav-links">
        <a href="/">Subastas Activas</a>
        <a href="/observatorio" class="active">Observatorio Cierres</a>
        <a href="/analizar">Analizar BOE</a>
        <a href="/subastas">52 Provincias</a>
        <a href="/curso">Curso Gratis</a>
        <a href="/guia">Guía LEC</a>
      </nav>
    </div>
  </header>

  <main class="wrap">
    <nav class="crumb"><a href="/">Inicio</a> › <strong>Observatorio de Adjudicaciones BOE</strong></nav>
    <h1>Observatorio de Precios Reales de Subastas del BOE</h1>
    <p class="lead">¿A qué porcentaje del valor de subasta se adjudican realmente los pisos, garajes y fincas en España? Capturamos cada día el resultado oficial al cierre en <code>subastas.boe.es</code> (actualizado el <strong>{_esc(fecha_hoy)}</strong>) para que pujes con datos reales, no a ciegas.</p>

    <div class="kpi-grid">
      <div class="kpi"><div class="kpi-l">Cierres Reales Analizados</div><div class="kpi-v blue">{total_cl}</div></div>
      <div class="kpi"><div class="kpi-l">Mediana Adjudicación Vivienda</div><div class="kpi-v green">{_esc(med_viv_txt)}</div></div>
      <div class="kpi"><div class="kpi-l">Viviendas Desiertas (0 pujas)</div><div class="kpi-v">{_esc(des_viv_txt)}</div></div>
      <div class="kpi"><div class="kpi-l">Frecuencia de Captura</div><div class="kpi-v">2× / día</div></div>
    </div>

    <div class="reg-grid">
      {reg_cards_html}
    </div>

    <div class="panel">
      <div class="panel-hdr">
        <h2>Últimos Cierres Oficiales Verificados en el BOE</h2>
        <div class="filters">
          <select id="obsProv" onchange="filtrarObs()">
            <option value="">Todas las provincias</option>
            {opt_provs}
          </select>
          <select id="obsReg" onchange="filtrarObs()">
            <option value="">Todos los regímenes</option>
            <option value="LO_1_2025">🔒 LO 1/2025 (20% Secreta)</option>
            <option value="PRE_2025">🔓 Pre-2025 (5% Pública)</option>
            <option value="AEAT_5PCT">🏛️ AEAT (5%)</option>
          </select>
        </div>
      </div>
      <div class="tbl-wrap">
        <table id="obsTable">
          <thead>
            <tr>
              <th>Expediente BOE</th>
              <th>Ubicación y Tipo</th>
              <th>Régimen Legal</th>
              <th class="num">Valor Subasta</th>
              <th class="num">Mejor Puja Final</th>
              <th class="num">% s/ Valor</th>
            </tr>
          </thead>
          <tbody>
            {rows_cierres or '<tr><td colspan="6" style="text-align:center;color:#64748B;">Recopilando cierres oficiales del BOE...</td></tr>'}
          </tbody>
        </table>
      </div>
      <div class="cta-row">
        <a href="/" class="btn-primary">Ver subastas activas hoy →</a>
        <a href="/analizar" class="btn-sec">🔎 Auditar un expediente SUB-... gratis</a>
      </div>
    </div>

    <div class="panel">
      <div class="panel-hdr">
        <h2>Resumen por Provincia (Cierres Acumulados)</h2>
      </div>
      <div class="tbl-wrap">
        <table>
          <thead>
            <tr>
              <th>Provincia</th>
              <th class="num">Cierres (n)</th>
              <th class="num">Mediana % Adjudicación</th>
              <th class="num">% Desiertas</th>
              <th class="num">Rango Observado</th>
            </tr>
          </thead>
          <tbody>
            {prov_rows or '<tr><td colspan="5" style="text-align:center;color:#64748B;">Sin datos provinciales aún.</td></tr>'}
          </tbody>
        </table>
      </div>
    </div>

    <div class="alert-box">
      <h2>🔔 Recibe alertas gratis de nuevas subastas en tu provincia</h2>
      <p>Te enviamos un aviso por email cuando detectemos subastas con descuento real o cierres relevantes en tu zona (sin spam, baja en 1 clic).</p>
      <form class="alert-form" onsubmit="enviarAlertaObs(event)">
        <input id="obsEmail" type="email" required placeholder="tu@email.com" />
        <input id="obsProvAlert" type="text" placeholder="Provincia (ej. Madrid, Valencia, todas)" value="todas" />
        <button type="submit" id="obsBtn">Activar alerta gratis →</button>
      </form>
      <div id="obsAlertMsg" style="margin-top:10px;font-size:0.84rem;font-weight:600;"></div>
    </div>
  </main>

  <footer>
    RadarAlertas.com · Datos abiertos verificables del Portal de Subastas del BOE (subastas.boe.es). Herramienta informativa; comprueba siempre el edicto y la certificación de cargas oficial.
  </footer>

  <script>
    function filtrarObs() {{
      const p = (document.getElementById('obsProv').value || '').toLowerCase();
      const r = (document.getElementById('obsReg').value || '').toUpperCase();
      document.querySelectorAll('#obsTable tbody tr').forEach(function (tr) {{
        const mp = !p || (tr.getAttribute('data-prov') || '') === p;
        const mr = !r || (tr.getAttribute('data-reg') || '').toUpperCase() === r;
        tr.style.display = (mp && mr) ? '' : 'none';
      }});
    }}
    async function enviarAlertaObs(ev) {{
      ev.preventDefault();
      const btn = document.getElementById('obsBtn');
      const msg = document.getElementById('obsAlertMsg');
      const email = (document.getElementById('obsEmail').value || '').trim();
      const prov = (document.getElementById('obsProvAlert').value || 'todas').trim().toLowerCase();
      btn.disabled = true;
      btn.textContent = 'Activando...';
      try {{
        const r = await fetch('https://radar-alertas-bot.onrender.com/api/alertas', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ destino: email, canal: 'email', provincia: prov, tipo: 'inmueble', presupuesto_max: 0 }})
        }});
        const d = await r.json();
        if (d && d.ok) {{
          msg.style.color = '#6EE7B7';
          msg.textContent = '✅ Alerta activada correctamente. Revisa tu bandeja de entrada.';
        }} else {{
          msg.style.color = '#FCA5A5';
          msg.textContent = (d && d.error) || 'No se pudo activar la alerta.';
        }}
      }} catch (e) {{
        msg.style.color = '#FCA5A5';
        msg.textContent = 'Error de conexión. Inténtalo en unos segundos.';
      }} finally {{
        btn.disabled = false;
        btn.textContent = 'Activar alerta gratis →';
      }}
    }}
  </script>
  <script src="/assets/radar-tracker.js" defer></script>
</body>
</html>
"""


def generar_pagina_observatorio() -> Path:
    """Lee `docs/data/benchmarks_cierre.json` y genera `docs/observatorio/index.html` y `observatorio/index.html`."""
    bench_path = BASE_DIR / "docs" / "data" / "benchmarks_cierre.json"
    if bench_path.exists():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
    else:
        bench = {"total_cierres_registrados": 0, "global": {}, "por_regimen": {}, "por_provincia": {}, "ultimos_cierres": []}

    html_out = render_observatorio_html(bench)
    for out_dir in (BASE_DIR / "docs" / "observatorio", BASE_DIR / "observatorio"):
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(html_out, encoding="utf-8")

    destino = BASE_DIR / "docs" / "observatorio" / "index.html"
    print(f"📊 Página SEO Observatorio generada en {destino} ({bench.get('total_cierres_registrados', 0)} cierres).")
    return destino


if __name__ == "__main__":
    generar_pagina_observatorio()
