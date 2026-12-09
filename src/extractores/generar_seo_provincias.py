# -*- coding: utf-8 -*-
"""
Generador Automático de Páginas SEO Estáticas por Provincia (52 provincias de España)
+ Índice Nacional /subastas + Sitemap XML actualizado para Google Search Console.
Coste: 0,00 €/mes. Se ejecuta automáticamente al final de actualizar_catalogo_web.py.
"""
import html
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"
SUBASTAS_DIR = DOCS_DIR / "subastas"
SITE_URL = "https://radaralertas.com"


def _esc(val) -> str:
    return html.escape(str(val or ""), quote=True)


def _fmt_eur(num) -> str:
    try:
        return f"{int(round(float(num))):,} €".replace(",", ".")
    except Exception:
        return "Consultar BOE"


COMMON_CSS = """
:root { --bg:#060913; --card:rgba(17,25,45,0.88); --border:rgba(255,255,255,0.1); --text:#f8fafc; --muted:#94a3b8; }
* { box-sizing:border-box; margin:0; padding:0; }
html, body { max-width:100%; overflow-x:clip; }
body { font-family:'Inter',-apple-system,sans-serif; background:var(--bg); background-image:radial-gradient(circle at 18% 0%,rgba(56,189,248,0.13),transparent 45%),radial-gradient(circle at 82% 8%,rgba(16,185,129,0.11),transparent 45%); color:var(--text); min-height:100vh; line-height:1.55; }
header { position:sticky; top:0; z-index:40; background:rgba(6,9,19,0.92); backdrop-filter:blur(12px); border-bottom:1px solid var(--border); padding:12px 16px; }
.nav { max-width:1120px; margin:0 auto; display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; }
.brand { display:inline-flex; align-items:center; gap:8px; text-decoration:none; color:#fff; font-family:'Space Grotesk',sans-serif; font-weight:800; font-size:17px; }
.brand-ico { width:28px; height:28px; border-radius:8px; background:linear-gradient(135deg,#2563eb,#10b981); display:inline-flex; align-items:center; justify-content:center; font-size:14px; }
.nav-r { display:flex; gap:8px; flex-wrap:wrap; }
.nbtn { text-decoration:none; font-size:12px; font-weight:700; padding:6px 12px; border-radius:999px; border:1px solid var(--border); color:#e2e8f0; background:rgba(255,255,255,0.05); }
.nbtn.green { border-color:rgba(16,185,129,0.45); color:#34d399; background:rgba(16,185,129,0.12); }
.wrap { max-width:1120px; margin:0 auto; padding:26px 16px 56px; }
.crumb { font-size:12.5px; color:var(--muted); margin-bottom:14px; }
.crumb a { color:#38bdf8; text-decoration:none; }
h1 { font-family:'Space Grotesk',sans-serif; font-size:clamp(26px,4.5vw,40px); font-weight:900; line-height:1.12; margin-bottom:10px; }
.lead { color:#cbd5e1; font-size:15px; max-width:780px; margin-bottom:18px; }
.kpi-row { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin:18px 0 26px; }
.kpi { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:14px 16px; }
.kpi-l { font-size:11.5px; color:var(--muted); text-transform:uppercase; font-weight:700; }
.kpi-v { font-size:21px; font-weight:900; color:#34d399; margin-top:4px; }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:16px; }
.card { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:18px; display:flex; flex-direction:column; justify-content:space-between; gap:12px; }
.card-top { display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; font-size:11.5px; }
.pill { padding:3px 9px; border-radius:999px; font-weight:800; font-size:11px; }
.pill-blue { background:rgba(56,189,248,0.15); color:#38bdf8; border:1px solid rgba(56,189,248,0.35); }
.pill-green { background:rgba(16,185,129,0.15); color:#34d399; border:1px solid rgba(16,185,129,0.35); }
.pill-amber { background:rgba(245,158,11,0.15); color:#fbbf24; border:1px solid rgba(245,158,11,0.35); }
.card h2 { font-size:16px; font-weight:800; line-height:1.3; color:#fff; }
.loc { font-size:12.5px; color:var(--muted); }
.prices { display:grid; grid-template-columns:1fr 1fr; gap:8px; background:rgba(6,9,19,0.55); border:1px solid rgba(255,255,255,0.06); border-radius:10px; padding:10px 12px; }
.plbl { font-size:10.5px; color:var(--muted); text-transform:uppercase; font-weight:700; }
.pval { font-size:17px; font-weight:900; color:#34d399; }
.pval.m { color:#e2e8f0; font-size:15px; }
.meta { font-size:12px; color:#cbd5e1; display:flex; flex-direction:column; gap:4px; }
.cta { display:block; text-align:center; padding:10px 14px; border-radius:10px; background:linear-gradient(135deg,#2563eb,#1d4ed8); color:#fff; text-decoration:none; font-weight:800; font-size:13px; }
.alert-box { margin:30px 0; background:linear-gradient(135deg,rgba(16,185,129,0.12),rgba(37,99,235,0.12)); border:1px solid rgba(56,189,248,0.35); border-radius:18px; padding:22px; }
.alert-form { display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; }
.alert-form input { flex:1; min-width:190px; padding:11px 14px; border-radius:10px; border:1px solid var(--border); background:rgba(6,9,19,0.8); color:#fff; font-size:14px; }
.alert-form button { padding:11px 18px; border-radius:10px; border:none; background:#10b981; color:#052e16; font-weight:900; font-size:13.5px; cursor:pointer; }
.seo-sec { margin-top:34px; background:var(--card); border:1px solid var(--border); border-radius:16px; padding:22px; }
.seo-sec h2 { font-family:'Space Grotesk',sans-serif; font-size:20px; margin-bottom:10px; }
.seo-sec p, .seo-sec li { color:#cbd5e1; font-size:14px; margin-bottom:8px; }
.seo-sec ul { padding-left:18px; }
.prov-links { display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }
.prov-chip { text-decoration:none; padding:6px 11px; border-radius:999px; background:rgba(255,255,255,0.05); border:1px solid var(--border); color:#cbd5e1; font-size:12.5px; font-weight:700; }
.prov-chip:hover { border-color:#38bdf8; color:#38bdf8; }
.prov-chip strong { color:#34d399; }
footer { border-top:1px solid var(--border); text-align:center; padding:24px 16px; color:var(--muted); font-size:12.5px; margin-top:36px; }
footer a { color:#94a3b8; text-decoration:none; margin:0 8px; }
@media (max-width:600px) { .grid { grid-template-columns:1fr; } .kpi-row { grid-template-columns:1fr 1fr; } }
"""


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
        + f" ITP {ccaa_label}, Catastro, Street View y auditoría PDF del Juzgado gratis."
    )
    canonical = f"{SITE_URL}/subastas/{slug}"

    # Schema.org ItemList + BreadcrumbList + FAQPage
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
        derecho = _esc(it.get("derechoBadge") or "📋 Verificar Derecho en Edicto")
        subt = _esc(it.get("subtipoLabel") or "🏠 Inmueble")
        ahorro_txt = _esc(it.get("ahorro") or "BOE ACTIVA")
        dep_fmt = _esc(dos.get("depositoFmt") or "Ver BOE")
        cierre = _esc(dos.get("fechaFin") or "En celebración")
        viv_hab = _esc(dos.get("viviendaHabitual") or "No consta")
        cards_html += f"""
        <article class="card">
          <div>
            <div class="card-top">
              <span class="pill pill-blue">{subt}</span>
              <span class="pill pill-amber">{ahorro_txt}</span>
            </div>
            <h2 style="margin-top:8px;">{_esc(it.get('titulo'))}</h2>
            <div class="loc">📍 {_esc(it.get('ubicacion'))}</div>
          </div>
          <div class="prices">
            <div><div class="plbl">Salida BOE</div><div class="pval">{_esc(it.get('precioBoe'))}</div></div>
            <div><div class="plbl">Tasación Oficial</div><div class="pval m">{_esc(it.get('precioMercado'))}</div></div>
          </div>
          <div class="meta">
            <div>⚖️ {derecho}</div>
            <div>🏦 Depósito: <strong>{dep_fmt}</strong> · Viv. habitual: <strong>{viv_hab}</strong></div>
            <div>⏰ Cierre: {cierre}</div>
          </div>
          <a class="cta" href="{url_audit}">🔎 Auditar Edicto PDF + Juzgado Gratis →</a>
        </article>
        """

    if not cards_html:
        cards_html = f"""
        <div class="card" style="grid-column:1/-1;text-align:center;padding:28px;">
          <h2>Hoy no hay subastas destacadas filtradas en {_esc(nombre)}</h2>
          <p class="loc" style="margin:8px auto 16px;max-width:560px;">Rastreamos subastas.boe.es dos veces al día (07:00 y 15:00). Activa abajo tu alerta gratuita por Email o Telegram para enterarte el primer minuto en cuanto salga un piso, garaje o finca en {_esc(nombre)}.</p>
          <a class="cta" style="max-width:340px;margin:0 auto;" href="/">⚡ Ver todas las subastas activas en España →</a>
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
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&family=Space+Grotesk:wght@700;800&display=swap" rel="stylesheet">
  <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
  <script defer src="/_vercel/insights/script.js"></script>
  <script type="application/ld+json">{ld_json}</script>
  <style>{COMMON_CSS}</style>
</head>
<body>
  <header>
    <div class="nav">
      <a href="/" class="brand"><span class="brand-ico">⚡</span> RadarAlertas</a>
      <div class="nav-r">
        <a href="/subastas" class="nbtn">🗺️ 52 Provincias</a>
        <a href="/analizar" class="nbtn green">🔎 Analizar BOE</a>
        <a href="/guia" class="nbtn">📘 Guía LEC</a>
        <a href="/?prov={_esc(slug)}" class="nbtn" style="border-color:rgba(245,158,11,0.45);color:#fbbf24;">⚡ Abrir en Mapa</a>
      </div>
    </div>
  </header>
  <main class="wrap">
    <nav class="crumb"><a href="/">Inicio</a> › <a href="/subastas">Subastas BOE España</a> › <strong>{_esc(nombre)}</strong></nav>
    <h1>Subastas Judiciales del BOE en {_esc(nombre)} Hoy</h1>
    <p class="lead">Listado actualizado el <strong>{_esc(fecha_hoy)}</strong> directamente desde <code>subastas.boe.es</code>. Incluye viviendas, garajes, locales y solares en {_esc(nombre)} con cálculo automático de ITP ({_esc(ccaa_label)}), detección de indivisos, datos del Juzgado y auditoría PDF gratuita.</p>

    <div class="kpi-row">
      <div class="kpi"><div class="kpi-l">Activas en {_esc(nombre)}</div><div class="kpi-v">{n}</div></div>
      <div class="kpi"><div class="kpi-l">Salida más baja</div><div class="kpi-v">{_fmt_eur(min_salida) if min_salida > 0 else 'Ver alertas'}</div></div>
      <div class="kpi"><div class="kpi-l">Mayor descuento</div><div class="kpi-v">{f'-{max_ahorro}%' if max_ahorro > 0 else 'BOE'}</div></div>
      <div class="kpi"><div class="kpi-l">ITP {_esc(ccaa_label.split('(')[0].strip())}</div><div class="kpi-v">{itp_num}%</div></div>
    </div>

    <div class="grid">{cards_html}</div>

    <section class="alert-box">
      <h2 style="font-family:'Space Grotesk',sans-serif;font-size:20px;margin-bottom:6px;">🔔 Recibe por Email los nuevos chollos del BOE en {_esc(nombre)}</h2>
      <p style="font-size:13.5px;color:#cbd5e1;">Gratis a las 09:30 h cada mañana cuando salga una subasta nueva en {_esc(nombre)}. Baja en 1 clic (RGPD), sin necesidad de instalar Telegram.</p>
      <form class="alert-form" onsubmit="enviarAlertaProv(event)">
        <input type="email" id="provAlertEmail" required placeholder="tu@email.com">
        <input type="number" id="provAlertMax" placeholder="Presupuesto máx. € (opcional)" min="0" step="5000" style="max-width:230px;">
        <button type="submit" id="provAlertBtn">Activar Alerta Gratis →</button>
      </form>
      <div id="provAlertRes" style="display:none;margin-top:12px;font-size:13.5px;color:#34d399;font-weight:700;"></div>
    </section>

    <section class="seo-sec">
      <h2>Guía rápida para comprar en subasta judicial en {_esc(nombre)}</h2>
      <ul>
        <li><strong>Impuesto ITP ({_esc(ccaa_label)}):</strong> tipo general orientativo del <strong>{itp_num}%</strong> sobre el valor de adjudicación/referencia (Modelo 600 en 30 días hábiles).</li>
        <li><strong>Notaría 0 €:</strong> el Decreto de Adjudicación del Juzgado sustituye a la escritura notarial; solo pagas inscripción en el Registro (~450 €).</li>
        <li><strong>Cargas anteriores vs. posteriores:</strong> las cargas posteriores se cancelan gratis por Mandamiento Judicial (Art. 674 LEC). Comprueba siempre en Nota Simple (~9 €) que no haya hipoteca anterior ni más de 4 años de IBI/Comunidad pendientes.</li>
        <li><strong>Revisa antes el Edicto PDF y el Juzgado:</strong> pulsa en cualquier ficha arriba para leer el edicto oficial `BOE-B` y ver el teléfono directo del Juzgado en <a href="/analizar" style="color:#38bdf8;">/analizar</a>.</li>
      </ul>
      <h3 style="font-size:15px;margin:18px 0 8px;">Otras provincias de España con subastas activas hoy:</h3>
      <div class="prov-links">{provs_rel}</div>
    </section>
  </main>
  <footer>
    <p>© 2026 RadarAlertas • Datos públicos del Portal de Subastas del BOE actualizados diariamente.</p>
    <p style="margin-top:8px;">
      <a href="/">Catálogo España</a> ·
      <a href="/subastas">52 Provincias</a> ·
      <a href="/analizar">Analizar BOE</a> ·
      <a href="/guia">Guía LEC & FAQs</a> ·
      <a href="/legal">Aviso Legal y Privacidad</a>
    </p>
  </footer>
  <script>
    async function enviarAlertaProv(e) {{
      e.preventDefault();
      const email = document.getElementById('provAlertEmail').value.trim();
      const pmax = parseInt(document.getElementById('provAlertMax').value || '0', 10) || 0;
      const btn = document.getElementById('provAlertBtn');
      const res = document.getElementById('provAlertRes');
      btn.disabled = true; btn.textContent = '⏳ Guardando...';
      try {{
        const r = await fetch('https://radar-alertas-bot-du2p.onrender.com/api/alertas', {{
          method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ provincia: '{_esc(slug)}', tipo: 'inmueble', presupuesto_max: pmax, destino: email, canal: 'email_seo' }})
        }});
        const d = await r.json();
        res.style.display = 'block';
        res.innerHTML = d.ok
          ? '✅ Alerta activada para {_esc(nombre)} (' + d.coincidencias_hoy + ' activas hoy). <a href="' + d.telegram_link + '" target="_blank" rel="noopener noreferrer" style="color:#38bdf8;margin-left:8px;">Activar también en Telegram →</a>'
          : '❌ No se pudo guardar ahora. Inténtalo de nuevo.';
      }} catch (err) {{
        res.style.display = 'block'; res.style.color = '#fbbf24';
        res.textContent = '⚠️ Error de conexión temporal. Reintenta en unos segundos.';
      }} finally {{
        btn.disabled = false; btn.textContent = 'Activar Alerta Gratis →';
      }}
    }}
  </script>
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
            <strong style="font-size:15.5px;color:#fff;">{_esc(nombre)}</strong>
            <span class="pill {badge_cls}">{cnt} activas</span>
          </div>
          <div style="font-size:12px;color:#94a3b8;">ITP {_esc(ccaa)} · Ver subastas BOE →</div>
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
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&family=Space+Grotesk:wght@700;800&display=swap" rel="stylesheet">
  <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
  <script defer src="/_vercel/insights/script.js"></script>
  <style>{COMMON_CSS}</style>
</head>
<body>
  <header>
    <div class="nav">
      <a href="/" class="brand"><span class="brand-ico">⚡</span> RadarAlertas</a>
      <div class="nav-r">
        <a href="/" class="nbtn">← Catálogo España</a>
        <a href="/analizar" class="nbtn green">🔎 Analizar BOE</a>
        <a href="/guia" class="nbtn">📘 Guía LEC</a>
      </div>
    </div>
  </header>
  <main class="wrap">
    <nav class="crumb"><a href="/">Inicio</a> › <strong>Subastas por Provincia (52 Provincias)</strong></nav>
    <h1>Subastas Judiciales del BOE en las 52 Provincias de España</h1>
    <p class="lead">Actualizado el <strong>{_esc(fecha_hoy)}</strong> · <strong>{total_inm} inmuebles activos</strong> repartidos en <strong>{con_activas} provincias</strong> con ITP autonómico, geocodificación municipal y alertas por Email gratis.</p>
    <input type="search" id="provFilter" placeholder="🔎 Filtrar provincia o comunidad (ej. Madrid, Valencia, Andalucía...)" oninput="filtrarProvs()" style="width:100%;max-width:460px;padding:11px 15px;border-radius:12px;border:1px solid var(--border);background:rgba(15,23,42,0.9);color:#fff;font-size:14px;margin-bottom:20px;">
    <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(240px,1fr));">{tarjetas}</div>
  </main>
  <footer>
    <p>© 2026 RadarAlertas • Radar oficial de subastas del BOE en las 52 provincias de España.</p>
    <p style="margin-top:8px;"><a href="/">Catálogo</a> · <a href="/analizar">Analizar BOE</a> · <a href="/guia">Guía LEC</a> · <a href="/legal">Aviso Legal</a></p>
  </footer>
  <script>
    function filtrarProvs() {{
      const q = (document.getElementById('provFilter').value || '').toLowerCase().trim();
      document.querySelectorAll('.pcard').forEach(el => {{
        el.style.display = (!q || el.dataset.name.includes(q)) ? '' : 'none';
      }});
    }}
  </script>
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

    # Ordenar fichas dentro de cada provincia por mayor descuento y menor salida
    for sl in por_prov:
        por_prov[sl].sort(key=lambda x: (-(x.get("ahorroNum") or 0), float((x.get("dossier") or {}).get("salidaNum") or 9e9)))

    # Construir lista única de las 52 provincias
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

    # Regenerar docs/sitemap.xml completo (57 URLs)
    urls = [
        (f"{SITE_URL}/", "daily", "1.0"),
        (f"{SITE_URL}/subastas", "daily", "0.9"),
        (f"{SITE_URL}/analizar", "weekly", "0.9"),
        (f"{SITE_URL}/guia", "weekly", "0.8"),
        (f"{SITE_URL}/legal", "monthly", "0.3"),
    ]
    for slug, _, _, _, cnt in provs_ordenadas:
        prio = "0.8" if cnt > 0 else "0.6"
        urls.append((f"{SITE_URL}/subastas/{slug}", "daily", prio))

    sm_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, freq, prio in urls:
        sm_lines.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod_iso}</lastmod><changefreq>{freq}</changefreq><priority>{prio}</priority></url>")
    sm_lines.append("</urlset>\n")
    (DOCS_DIR / "sitemap.xml").write_text("\n".join(sm_lines), encoding="utf-8")

    print(f"🌐 Generadas {len(provs_meta)} páginas SEO /subastas/<provincia> + /subastas + sitemap.xml ({len(urls)} URLs).")
    return len(provs_meta)


if __name__ == "__main__":
    generar_paginas_seo_provincias()
