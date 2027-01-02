# -*- coding: utf-8 -*-
"""
Generador Automático de Páginas SEO Estáticas por Provincia (52 provincias de España)
+ Índice Nacional /subastas + Sitemap XML actualizado para Google Search Console.
Diseño: RadarAlertas Editorial Light (consistente con Stitch Design System + Dark Mode opcional).
Coste: 0,00 €/mes. Se ejecuta automáticamente al final de actualizar_catalogo_web.py.
"""
import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"
SUBASTAS_DIR = DOCS_DIR / "subastas"
SITE_URL = "https://radaralertas.com"


def _esc(val) -> str:
    return html.escape(str(val or ""), quote=True)


def _strip_emoji_prefix(val: str) -> str:
    return re.sub(r"^[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\s]+", "", str(val or "")).strip()


def _fmt_eur(num) -> str:
    try:
        return f"{int(round(float(num))):,} €".replace(",", ".")
    except Exception:
        return "Consultar BOE"


COMMON_CSS = """
:root {
  --bg:#F8FAFC; --surface:#FFFFFF; --surface-subtle:#F1F5F9;
  --border:#E2E8F0; --border-strong:#CBD5E1;
  --ink:#0F172A; --text-secondary:#475569; --text-muted:#64748B;
  --primary:#1D4ED8; --primary-hover:#1E40AF;
  --success-bg:#ECFDF5; --success-ink:#047857;
  --warning-bg:#FFFBEB; --warning-ink:#92400E;
  --info-bg:#EFF6FF; --info-ink:#1D4ED8;
}
body.theme-dark {
  --bg:#0B1120; --surface:#111827; --surface-subtle:#1E293B;
  --border:#1F2937; --border-strong:#334155;
  --ink:#F8FAFC; --text-secondary:#CBD5E1; --text-muted:#94A3B8;
  --primary:#3B82F6; --primary-hover:#2563EB;
  --success-bg:rgba(16,185,129,0.14); --success-ink:#34D399;
  --warning-bg:rgba(245,158,11,0.14); --warning-ink:#FBBF24;
  --info-bg:rgba(59,130,246,0.14); --info-ink:#60A5FA;
}
* { box-sizing:border-box; margin:0; padding:0; }
html, body { max-width:100%; overflow-x:clip; }
body { font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif; background:var(--bg); color:var(--ink); min-height:100vh; line-height:1.55; -webkit-font-smoothing:antialiased; }
header { position:sticky; top:0; z-index:50; height:64px; background:var(--surface); border-bottom:1px solid var(--border); display:flex; align-items:center; }
.nav { width:100%; max-width:1180px; margin:0 auto; padding:0 20px; display:flex; align-items:center; justify-content:space-between; gap:14px; }
.brand { display:inline-flex; align-items:center; gap:9px; text-decoration:none; color:var(--ink); font-weight:800; font-size:16.5px; letter-spacing:-0.02em; }
.brand-ico { width:30px; height:30px; border-radius:8px; background:var(--primary); color:#fff; display:inline-flex; align-items:center; justify-content:center; }
.nav-links { display:flex; align-items:center; gap:20px; }
.nav-link { text-decoration:none; font-size:14px; font-weight:500; color:var(--text-secondary); }
.nav-link:hover, .nav-link.active { color:var(--primary); font-weight:600; }
.nav-r { display:flex; gap:8px; align-items:center; }
.icon-btn { width:34px; height:34px; border-radius:8px; border:1px solid var(--border); background:var(--surface); color:var(--text-secondary); cursor:pointer; display:inline-flex; align-items:center; justify-content:center; }
.nbtn-primary { text-decoration:none; font-size:13px; font-weight:600; padding:8px 14px; border-radius:8px; background:var(--primary); color:#fff; white-space:nowrap; }
.nbtn-primary:hover { background:var(--primary-hover); }
.wrap { max-width:1180px; margin:0 auto; padding:28px 20px 60px; }
.crumb { font-size:13px; color:var(--text-muted); margin-bottom:14px; }
.crumb a { color:var(--primary); text-decoration:none; font-weight:500; }
h1 { font-size:clamp(26px,4vw,38px); font-weight:800; line-height:1.15; letter-spacing:-0.025em; margin-bottom:10px; }
.lead { color:var(--text-secondary); font-size:15px; max-width:780px; margin-bottom:20px; }
.kpi-row { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin:18px 0 26px; }
.kpi { background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:15px 16px; }
.kpi-l { font-size:11.5px; color:var(--text-muted); text-transform:uppercase; font-weight:600; letter-spacing:0.03em; }
.kpi-v { font-size:22px; font-weight:800; color:var(--ink); margin-top:4px; font-variant-numeric:tabular-nums; }
.kpi-v.green { color:var(--success-ink); }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(310px,1fr)); gap:16px; }
.card { background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:18px; display:flex; flex-direction:column; justify-content:space-between; gap:12px; transition:border-color 0.15s, box-shadow 0.15s; }
.card:hover { border-color:var(--border-strong); box-shadow:0 4px 12px rgba(15,23,42,0.06); }
.card-top { display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; }
.pill { padding:3px 9px; border-radius:6px; font-weight:600; font-size:11.5px; }
.pill-blue { background:var(--info-bg); color:var(--info-ink); border:1px solid #BFDBFE; }
.pill-green { background:var(--success-bg); color:var(--success-ink); border:1px solid #A7F3D0; }
.pill-amber { background:var(--warning-bg); color:var(--warning-ink); border:1px solid #FDE68A; }
.card h2 { font-size:15.5px; font-weight:700; line-height:1.35; color:var(--ink); margin-top:8px; }
.loc { font-size:13px; color:var(--text-muted); margin-top:2px; }
.prices { display:grid; grid-template-columns:1fr 1fr; gap:8px; background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-variant-numeric:tabular-nums; }
.plbl { font-size:10.5px; color:var(--text-muted); text-transform:uppercase; font-weight:600; letter-spacing:0.03em; }
.pval { font-size:17px; font-weight:800; color:var(--ink); margin-top:2px; }
.pval.m { color:var(--text-secondary); font-size:14.5px; font-weight:600; }
.meta { font-size:12.5px; color:var(--text-secondary); display:flex; flex-direction:column; gap:4px; }
.cta { display:block; text-align:center; padding:10px 14px; border-radius:8px; background:var(--primary); color:#fff; text-decoration:none; font-weight:600; font-size:13.5px; }
.cta:hover { background:var(--primary-hover); }
.alert-box { margin:30px 0; background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:24px; }
.alert-form { display:flex; gap:10px; flex-wrap:wrap; margin-top:14px; }
.alert-form input { flex:1; min-width:190px; padding:10px 14px; border-radius:8px; border:1px solid var(--border-strong); background:var(--bg); color:var(--ink); font-size:14px; outline:none; }
.alert-form input:focus { border-color:var(--primary); background:var(--surface); }
.alert-form button { padding:10px 18px; border-radius:8px; border:none; background:var(--primary); color:#fff; font-weight:600; font-size:13.5px; cursor:pointer; }
.alert-form button:hover { background:var(--primary-hover); }
.seo-sec { margin-top:30px; background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:24px; }
.seo-sec h2 { font-size:19px; font-weight:700; margin-bottom:10px; }
.seo-sec p, .seo-sec li { color:var(--text-secondary); font-size:14px; margin-bottom:8px; }
.seo-sec ul { padding-left:18px; }
.prov-links { display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }
.prov-chip { text-decoration:none; padding:6px 11px; border-radius:999px; background:var(--surface-subtle); border:1px solid var(--border); color:var(--text-secondary); font-size:12.5px; font-weight:600; }
.prov-chip:hover { border-color:var(--primary); color:var(--primary); background:var(--info-bg); }
.prov-chip strong { color:var(--ink); }
.pfilter { width:100%; max-width:460px; padding:10px 14px; border-radius:8px; border:1px solid var(--border-strong); background:var(--surface); color:var(--ink); font-size:14px; margin-bottom:20px; outline:none; }
.pfilter:focus { border-color:var(--primary); }
footer { border-top:1px solid var(--border); background:var(--surface); padding:28px 20px; color:var(--text-muted); font-size:13px; margin-top:40px; }
.ft-wrap { max-width:1180px; margin:0 auto; display:flex; justify-content:space-between; gap:16px; flex-wrap:wrap; align-items:center; }
footer a { color:var(--text-secondary); text-decoration:none; margin-right:14px; font-weight:500; }
footer a:hover { color:var(--primary); }
@media (max-width:820px) { .nav-links { display:none; } }
@media (max-width:600px) { .grid { grid-template-columns:1fr; } .kpi-row { grid-template-columns:1fr 1fr; } }
"""

HEADER_BRAND_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 12l5-5"/><circle cx="12" cy="12" r="2"/></svg>'
THEME_ICON_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>'
THEME_SCRIPT = """<script>
try { if (localStorage.getItem('radar_theme') === 'dark') document.body.classList.add('theme-dark'); } catch (e) {}
function alternarTema() {
  const isDark = document.body.classList.toggle('theme-dark');
  try { localStorage.setItem('radar_theme', isDark ? 'dark' : 'light'); } catch (e) {}
}
</script>"""


def _render_provincia_html(
    slug: str,
    nombre: str,
    itp_pct: float,
    ccaa_label: str,
    items: List[Dict],
    otras_provincias: List[tuple],
    fecha_hoy: str,
) -> str:
    itp_num = int(round(itp_pct * 100))
    n = len(items)
    min_salida = min((float((x.get("dossier") or {}).get("salidaNum") or 0) for x in items if (x.get("dossier") or {}).get("salidaNum")), default=0)
    max_ahorro = max((int(x.get("ahorroNum") or 0) for x in items), default=0)

    title = f"Subastas Judiciales BOE en {nombre} Hoy (2026) — {n} Activas | RadarAlertas" if n > 0 else f"Subastas Judiciales BOE en {nombre} Hoy (2026) — Alertas Gratis | RadarAlertas"
    desc = (
        f"Consulta {n} subastas judiciales de pisos, garajes y fincas en {nombre} activas hoy en el BOE"
        + (f" desde {_fmt_eur(min_salida)} (hasta -{max_ahorro}%)." if min_salida > 0 else ".")
        + f" ITP {ccaa_label}, Catastro, Street View y auditoría PDF de Certificación de Cargas gratis."
    )
    canonical = f"{SITE_URL}/subastas/{slug}"

    item_list_elems = []
    for idx, it in enumerate(items[:15], 1):
        exp = it.get("expedienteReal") or ""
        item_list_elems.append({
            "@type": "ListItem",
            "position": idx,
            "name": it.get("titulo", f"Subasta en {nombre}"),
            "url": f"{SITE_URL}/analizar?id={exp}" if exp.startswith("SUB-") else canonical,
        })

    ld_json = json.dumps([
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "RadarAlertas", "item": f"{SITE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": "Subastas por Provincia", "item": f"{SITE_URL}/subastas"},
                {"@type": "ListItem", "position": 3, "name": nombre, "item": canonical},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": f"Subastas Judiciales del BOE en {nombre}",
            "numberOfItems": n,
            "itemListElement": item_list_elems,
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f"¿Qué ITP se paga al comprar un piso de subasta BOE en {nombre}?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"En {nombre} ({ccaa_label}) el tipo general orientativo del Impuesto de Transmisiones Patrimoniales (ITP) para vivienda de segunda mano es del {itp_num}%, liquidable mediante el Modelo 600 en 30 días hábiles tras el Decreto de Adjudicación."
                    },
                },
                {
                    "@type": "Question",
                    "name": f"¿Cómo puedo pujar online en subastas judiciales de {nombre}?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Cualquier persona mayor de edad con DNI/NIE, Certificado Digital o Cl@ve Permanente y cuenta bancaria española puede pujar directamente en subastas.boe.es sin abogado ni procurador, depositando la fianza reembolsable (generalmente 5%)."
                    },
                },
            ],
        },
    ], ensure_ascii=False)

    cards_html = ""
    for it in items[:30]:
        dos = it.get("dossier") or {}
        exp = it.get("expedienteReal") or ""
        url_audit = f"/analizar?id={_esc(exp)}" if exp.startswith("SUB-") else f"/?prov={_esc(slug)}"
        derecho = _esc(_strip_emoji_prefix(it.get("derechoBadge") or "Verificar Derecho en Edicto"))
        subt = _esc(_strip_emoji_prefix(it.get("subtipoLabel") or "Inmueble"))
        ahorro_txt = _esc(it.get("ahorro") or "BOE Activa")
        dep_fmt = _esc(dos.get("depositoFmt") or "Ver BOE")
        cierre = _esc(dos.get("fechaFin") or "En celebración")
        viv_hab = _esc(dos.get("viviendaHabitual") or "No consta")
        cards_html += f"""
        <article class="card">
          <div>
            <div class="card-top">
              <span class="pill pill-blue">{subt}</span>
              <span class="pill pill-green">{ahorro_txt}</span>
            </div>
            <h2>{_esc(it.get('titulo'))}</h2>
            <div class="loc">{_esc(it.get('ubicacion'))}</div>
          </div>
          <div class="prices">
            <div><div class="plbl">Salida BOE</div><div class="pval">{_esc(it.get('precioBoe'))}</div></div>
            <div><div class="plbl">Tasación Oficial</div><div class="pval m">{_esc(it.get('precioMercado'))}</div></div>
          </div>
          <div class="meta">
            <div>Derecho: <strong>{derecho}</strong></div>
            <div>Depósito: <strong>{dep_fmt}</strong> · Viv. habitual: <strong>{viv_hab}</strong></div>
            <div>Cierre: {cierre}</div>
          </div>
          <a class="cta" href="{url_audit}">Auditar Cargas PDF y Juzgado gratis →</a>
        </article>
        """

    if not cards_html:
        cards_html = f"""
        <div class="card" style="grid-column:1/-1;text-align:center;padding:32px;">
          <h2>Hoy no hay subastas destacadas filtradas en {_esc(nombre)}</h2>
          <p class="loc" style="margin:8px auto 16px;max-width:560px;">Rastreamos subastas.boe.es dos veces al día (07:00 y 15:00). Activa abajo tu alerta gratuita por Email para enterarte el primer día en cuanto salga un piso, garaje o finca en {_esc(nombre)}.</p>
          <a class="cta" style="max-width:320px;margin:0 auto;" href="/">Ver todas las subastas activas en España →</a>
        </div>
        """

    provs_rel = "".join(
        f'<a class="prov-chip" href="/subastas/{_esc(s)}">{_esc(nm)} <strong>({cnt})</strong></a>'
        for s, nm, cnt in otras_provincias
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_esc(title)}</title>
  <meta name="description" content="{_esc(desc)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:title" content="{_esc(title)}">
  <meta property="og:description" content="{_esc(desc)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:type" content="website">
  <link rel="icon" type="image/png" href="/assets/icon-192.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
  <script defer src="/_vercel/insights/script.js"></script>
  <script type="application/ld+json">{ld_json}</script>
  <style>{COMMON_CSS}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
  <header>
    <div class="nav">
      <a href="/" class="brand"><span class="brand-ico">{HEADER_BRAND_SVG}</span> RadarAlertas</a>
      <nav class="nav-links">
        <a href="/" class="nav-link">Subastas</a>
        <a href="/analizar" class="nav-link">Analizar BOE</a>
        <a href="/guia" class="nav-link">Guía LEC</a>
        <a href="/subastas" class="nav-link active">52 Provincias</a>
        <a href="/#planes" class="nav-link">Precios</a>
      </nav>
      <div class="nav-r">
        <button onclick="alternarTema()" class="icon-btn" type="button" title="Cambiar tema" aria-label="Cambiar tema">{THEME_ICON_SVG}</button>
        <a href="/?prov={_esc(slug)}" class="nbtn-primary">Abrir en mapa</a>
      </div>
    </div>
  </header>
  <main class="wrap">
    <nav class="crumb"><a href="/">Inicio</a> › <a href="/subastas">Subastas BOE España</a> › <strong>{_esc(nombre)}</strong></nav>
    <h1>Subastas Judiciales del BOE en {_esc(nombre)} Hoy</h1>
    <p class="lead">Listado actualizado el <strong>{_esc(fecha_hoy)}</strong> directamente desde <code>subastas.boe.es</code>. Incluye viviendas, garajes, locales y solares en {_esc(nombre)} con cálculo de ITP ({_esc(ccaa_label)}), detección de indivisos, datos del Juzgado y auditoría PDF de Certificación de Cargas gratuita.</p>

    <div class="kpi-row">
      <div class="kpi"><div class="kpi-l">Activas en {_esc(nombre)}</div><div class="kpi-v">{n}</div></div>
      <div class="kpi"><div class="kpi-l">Salida más baja</div><div class="kpi-v green">{_fmt_eur(min_salida) if min_salida > 0 else 'Ver alertas'}</div></div>
      <div class="kpi"><div class="kpi-l">Mayor descuento</div><div class="kpi-v green">{f'-{max_ahorro}%' if max_ahorro > 0 else 'BOE'}</div></div>
      <div class="kpi"><div class="kpi-l">ITP {_esc(ccaa_label.split('(')[0].strip())}</div><div class="kpi-v">{itp_num}%</div></div>
    </div>

    <div class="grid">{cards_html}</div>

    <section class="alert-box">
      <h2 style="font-size:19px;font-weight:700;margin-bottom:6px;">Recibe por email las nuevas subastas del BOE en {_esc(nombre)}</h2>
      <p style="font-size:14px;color:var(--text-secondary);">Gratis a las 09:30 h cada mañana cuando salga una subasta nueva en {_esc(nombre)}. Baja en 1 clic (RGPD), sin necesidad de instalar Telegram.</p>
      <form class="alert-form" onsubmit="enviarAlertaProv(event)">
        <input type="email" id="provAlertEmail" required placeholder="tu@email.com">
        <input type="number" id="provAlertMax" placeholder="Presupuesto máx. € (opcional)" min="0" step="5000" style="max-width:240px;">
        <button type="submit" id="provAlertBtn">Activar alerta gratis →</button>
      </form>
      <div id="provAlertRes" style="display:none;margin-top:12px;font-size:13.5px;color:var(--success-ink);font-weight:600;"></div>
    </section>

    <section class="seo-sec">
      <h2>Guía rápida para comprar en subasta judicial en {_esc(nombre)}</h2>
      <ul>
        <li><strong>Impuesto ITP ({_esc(ccaa_label)}):</strong> tipo general orientativo del <strong>{itp_num}%</strong> sobre el valor de adjudicación/referencia (Modelo 600 en 30 días hábiles).</li>
        <li><strong>Notaría 0 €:</strong> el Decreto de Adjudicación del Juzgado sustituye a la escritura notarial; solo pagas inscripción en el Registro (~450 €).</li>
        <li><strong>Cargas anteriores vs. posteriores:</strong> las cargas posteriores se cancelan gratis por Mandamiento Judicial (Art. 674 LEC). Comprueba siempre en Nota Simple (~9 €) que no haya hipoteca anterior ni más de 4 años de IBI/Comunidad pendientes.</li>
        <li><strong>Audita el Edicto y la Certificación de Cargas PDF:</strong> pulsa en cualquier ficha arriba para leer los PDFs oficiales del Juzgado y ver su teléfono directo en <a href="/analizar" style="color:var(--primary);font-weight:600;">/analizar</a>.</li>
      </ul>
      <h3 style="font-size:15px;font-weight:700;margin:18px 0 8px;">Otras provincias de España con subastas activas hoy:</h3>
      <div class="prov-links">{provs_rel}</div>
    </section>
  </main>
  <footer>
    <div class="ft-wrap">
      <div>© 2026 RadarAlertas · Datos públicos de subastas.boe.es actualizados diariamente.</div>
      <div>
        <a href="/">Catálogo España</a>
        <a href="/subastas">52 Provincias</a>
        <a href="/analizar">Analizar BOE</a>
        <a href="/guia">Guía LEC</a>
        <a href="/legal">Aviso Legal y Privacidad</a>
      </div>
    </div>
  </footer>
  {THEME_SCRIPT}
  <script>
    async function enviarAlertaProv(e) {{
      e.preventDefault();
      const email = document.getElementById('provAlertEmail').value.trim();
      const pmax = parseInt(document.getElementById('provAlertMax').value || '0', 10) || 0;
      const btn = document.getElementById('provAlertBtn');
      const res = document.getElementById('provAlertRes');
      btn.disabled = true; btn.textContent = 'Guardando…';
      try {{
        const r = await fetch('https://radar-alertas-bot.onrender.com/api/alertas', {{
          method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ provincia: '{_esc(slug)}', tipo: 'inmueble', presupuesto_max: pmax, destino: email, canal: 'email_seo' }})
        }});
        const d = await r.json();
        res.style.display = 'block';
        res.innerHTML = d.ok
          ? 'Alerta activada para {_esc(nombre)} (' + d.coincidencias_hoy + ' activas hoy). <a href="' + d.telegram_link + '" target="_blank" rel="noopener noreferrer" style="color:var(--primary);margin-left:8px;">Activar también en Telegram →</a>'
          : 'No se pudo guardar ahora. Inténtalo de nuevo.';
      }} catch (err) {{
        res.style.display = 'block'; res.style.color = 'var(--warning-ink)';
        res.textContent = 'Error de conexión temporal. Reintenta en unos segundos.';
      }} finally {{
        btn.disabled = false; btn.textContent = 'Activar alerta gratis →';
      }}
    }}
  </script>
  <script src="/assets/radar-tracker.js" defer></script>
</body>
</html>"""


def _render_indice_52_html(resumen_provs: List[tuple], total_inm: int, fecha_hoy: str) -> str:
    con_activas = sum(1 for _, _, _, c in resumen_provs if c > 0)
    tarjetas = ""
    for slug, nombre, ccaa, cnt in resumen_provs:
        badge_cls = "pill-green" if cnt > 0 else "pill-blue"
        tarjetas += f"""
        <a href="/subastas/{_esc(slug)}" class="card pcard" data-name="{_esc(nombre.lower())} {_esc(ccaa.lower())}" style="text-decoration:none;color:inherit;gap:6px;padding:15px 16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <strong style="font-size:15px;color:var(--ink);">{_esc(nombre)}</strong>
            <span class="pill {badge_cls}">{cnt} activas</span>
          </div>
          <div style="font-size:12.5px;color:var(--text-muted);">ITP {_esc(ccaa)} · Ver subastas BOE →</div>
        </a>
        """

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Subastas Judiciales BOE por Provincia en España (52 Provincias) | RadarAlertas</title>
  <meta name="description" content="Directorio oficial actualizado el {_esc(fecha_hoy)} con {total_inm} subastas judiciales del BOE activas en {con_activas} provincias de España. Elige tu provincia y audita gratis.">
  <link rel="canonical" href="{SITE_URL}/subastas">
  <link rel="icon" type="image/png" href="/assets/icon-192.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
  <script defer src="/_vercel/insights/script.js"></script>
  <style>{COMMON_CSS}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5477756783786110" crossorigin="anonymous"></script>
</head>
<body>
  <header>
    <div class="nav">
      <a href="/" class="brand"><span class="brand-ico">{HEADER_BRAND_SVG}</span> RadarAlertas</a>
      <nav class="nav-links">
        <a href="/" class="nav-link">Subastas</a>
        <a href="/analizar" class="nav-link">Analizar BOE</a>
        <a href="/guia" class="nav-link">Guía LEC</a>
        <a href="/subastas" class="nav-link active">52 Provincias</a>
        <a href="/#planes" class="nav-link">Precios</a>
      </nav>
      <div class="nav-r">
        <button onclick="alternarTema()" class="icon-btn" type="button" title="Cambiar tema" aria-label="Cambiar tema">{THEME_ICON_SVG}</button>
        <a href="/#planes" class="nbtn-primary">Plan PRO</a>
      </div>
    </div>
  </header>
  <main class="wrap">
    <nav class="crumb"><a href="/">Inicio</a> › <strong>Subastas por Provincia (52 Provincias)</strong></nav>
    <h1>Subastas Judiciales del BOE en las 52 Provincias de España</h1>
    <p class="lead">Actualizado el <strong>{_esc(fecha_hoy)}</strong> · <strong>{total_inm} inmuebles activos</strong> repartidos en <strong>{con_activas} provincias</strong> con ITP autonómico, geocodificación municipal y alertas por email gratis.</p>
    <input type="search" id="provFilter" class="pfilter" placeholder="Filtrar provincia o comunidad (ej. Madrid, Valencia, Andalucía…)" oninput="filtrarProvs()">
    <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(240px,1fr));">{tarjetas}</div>
  </main>
  <footer>
    <div class="ft-wrap">
      <div>© 2026 RadarAlertas · Radar oficial de subastas del BOE en las 52 provincias de España.</div>
      <div><a href="/">Catálogo</a><a href="/analizar">Analizar BOE</a><a href="/guia">Guía LEC</a><a href="/legal">Aviso Legal</a></div>
    </div>
  </footer>
  {THEME_SCRIPT}
  <script>
    function filtrarProvs() {{
      const q = (document.getElementById('provFilter').value || '').toLowerCase().trim();
      document.querySelectorAll('.pcard').forEach(el => {{
        el.style.display = (!q || el.dataset.name.includes(q)) ? '' : 'none';
      }});
    }}
  </script>
  <script src="/assets/radar-tracker.js" defer></script>
</body>
</html>"""


def generar_paginas_seo_provincias(oportunidades: List[Dict] = None) -> int:
    from src.extractores.actualizar_catalogo_web import PROVINCIAS_52_CP

    if oportunidades is None:
        cat_file = DOCS_DIR / "data" / "oportunidades.json"
        oportunidades = json.loads(cat_file.read_text(encoding="utf-8")) if cat_file.exists() else []

    SUBASTAS_DIR.mkdir(parents=True, exist_ok=True)
    fecha_hoy = datetime.now().strftime("%d/%m/%Y")
    lastmod_iso = datetime.now().strftime("%Y-%m-%d")

    por_prov: Dict[str, List[Dict]] = {}
    total_inm = 0
    for it in oportunidades:
        if it.get("tipo") == "inmueble":
            total_inm += 1
            sl = str(it.get("provincia") or "").strip().lower()
            por_prov.setdefault(sl, []).append(it)

    for sl in por_prov:
        por_prov[sl].sort(key=lambda x: (-(x.get("ahorroNum") or 0), float((x.get("dossier") or {}).get("salidaNum") or 9e9)))

    provs_meta = []
    vistos = set()
    for cod in sorted(PROVINCIAS_52_CP.keys()):
        slug, nombre, _, _, itp_pct, ccaa_label = PROVINCIAS_52_CP[cod]
        if slug in vistos:
            continue
        vistos.add(slug)
        provs_meta.append((slug, nombre, itp_pct, ccaa_label, len(por_prov.get(slug, []))))

    provs_ordenadas = sorted(provs_meta, key=lambda x: (-x[4], x[1]))
    top_relacionadas = [(s, nm, cnt) for s, nm, _, _, cnt in provs_ordenadas[:14]]

    for slug, nombre, itp_pct, ccaa_label, cnt in provs_meta:
        items_p = por_prov.get(slug, [])
        rel = [x for x in top_relacionadas if x[0] != slug][:12]
        html_p = _render_provincia_html(slug, nombre, itp_pct, ccaa_label, items_p, rel, fecha_hoy)
        (SUBASTAS_DIR / f"{slug}.html").write_text(html_p, encoding="utf-8")

    resumen_idx = [(s, nm, ccaa, cnt) for s, nm, _, ccaa, cnt in provs_ordenadas]
    (SUBASTAS_DIR / "index.html").write_text(_render_indice_52_html(resumen_idx, total_inm, fecha_hoy), encoding="utf-8")

    urls = [
        (f"{SITE_URL}/", "daily", "1.0"),
        (f"{SITE_URL}/curso", "weekly", "0.9"),
        (f"{SITE_URL}/curso/como-funciona-subasta-boe", "monthly", "0.9"),
        (f"{SITE_URL}/curso/deposito-5-por-ciento", "monthly", "0.9"),
        (f"{SITE_URL}/curso/cargas-subastas-boe", "monthly", "0.9"),
        (f"{SITE_URL}/curso/pisos-ocupados-subastas", "monthly", "0.9"),
        (f"{SITE_URL}/curso/coches-embargados-boe", "monthly", "0.9"),
        (f"{SITE_URL}/subastas", "daily", "0.9"),
        (f"{SITE_URL}/observatorio", "daily", "0.95"),
        (f"{SITE_URL}/cesiones", "weekly", "0.85"),
        (f"{SITE_URL}/analizar", "weekly", "0.9"),
        (f"{SITE_URL}/guia", "weekly", "0.8"),
        (f"{SITE_URL}/legal", "monthly", "0.3"),
    ]
    for slug, _, _, _, cnt in provs_ordenadas:
        prio = "0.8" if cnt > 0 else "0.6"
        urls.append((f"{SITE_URL}/subastas/{slug}", "daily", prio))

    # Incluir portales especializados (/licitaciones y /ayudas)
    if (DOCS_DIR / "licitaciones" / "index.html").exists():
        urls.append((f"{SITE_URL}/licitaciones", "daily", "0.9"))
    if (DOCS_DIR / "ayudas" / "index.html").exists():
        urls.append((f"{SITE_URL}/ayudas", "daily", "0.9"))

    # Incluir portal de Empleo Público y sus páginas SEO activas
    empleo_dir = DOCS_DIR / "empleo"
    if empleo_dir.exists():
        urls.append((f"{SITE_URL}/empleo", "daily", "0.95"))
        for f_emp in sorted(empleo_dir.glob("*.html")):
            if f_emp.name == "index.html":
                continue
            prio_e = "0.9" if f_emp.stem == "sin-carrera" else "0.75"
            urls.append((f"{SITE_URL}/empleo/{f_emp.stem}", "daily", prio_e))

    # Incluir Calculadora Inmobiliaria (hub + 17 Comunidades Autónomas)
    calc_dir = DOCS_DIR / "calculadora-inmobiliaria"
    if calc_dir.exists() and (calc_dir / "index.html").exists():
        urls.append((f"{SITE_URL}/calculadora-inmobiliaria", "monthly", "0.95"))
        for f_calc in sorted(calc_dir.glob("*.html")):
            if f_calc.name == "index.html":
                continue
            urls.append((f"{SITE_URL}/calculadora-inmobiliaria/{f_calc.stem}", "monthly", "0.85"))

    # Incluir Suite Completa de Calculadoras (/calculadoras + 11 calculadoras verticales + 17 CCAA coche + 17 CCAA herencias)
    for slug_c, prio_c in [
        ("calculadoras", "0.95"),
        ("calculadora-puja-subasta", "0.9"),
        ("calculadora-hipoteca", "0.9"),
        ("calculadora-subrogacion-hipoteca", "0.9"),
        ("calculadora-rentabilidad-alquiler", "0.9"),
        ("calculadora-plusvalia-municipal", "0.9"),
        ("calculadora-herencias", "0.95"),
        ("calculadora-transferencia-coche", "0.95"),
        ("calculadora-sueldo-funcionario", "0.9"),
        ("calculadora-paro", "0.9"),
        ("calculadora-baja-temeraria", "0.85"),
        ("calculadora-irpf-ayudas", "0.85"),
        ("calculadora-dias-habiles", "0.9"),
        ("comprobador-etiqueta-dgt-zbe", "0.9"),
        ("contrato-compraventa-coche", "0.9"),
        ("contrato-arras-vivienda", "0.9"),
        ("escrito-juzgado-subasta-boe", "0.9"),
        ("calculadora-sueldo-neto", "0.95"),
        ("test-riesgo-subasta", "0.9"),
    ]:
        if (DOCS_DIR / slug_c / "index.html").exists():
            urls.append((f"{SITE_URL}/{slug_c}", "monthly", prio_c))

    for parent_slug in ("calculadora-transferencia-coche", "calculadora-herencias"):
        p_dir = DOCS_DIR / parent_slug
        if p_dir.exists():
            for f_sub in sorted(p_dir.glob("*.html")):
                if f_sub.name == "index.html":
                    continue
                urls.append((f"{SITE_URL}/{parent_slug}/{f_sub.stem}", "monthly", "0.85"))

    sm_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, freq, prio in urls:
        sm_lines.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod_iso}</lastmod><changefreq>{freq}</changefreq><priority>{prio}</priority></url>")
    sm_lines.append("</urlset>\n")
    (DOCS_DIR / "sitemap.xml").write_text("\n".join(sm_lines), encoding="utf-8")

    print(f"Generadas {len(provs_meta)} páginas SEO Editorial Light /subastas/<provincia> + /subastas + sitemap.xml ({len(urls)} URLs).")
    return len(provs_meta)


if __name__ == "__main__":
    generar_paginas_seo_provincias()
