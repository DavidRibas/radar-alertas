"""
Generador de la Expansión SEO de Calculadoras de RadarAlertas (38 páginas estáticas · 0 €/mes):
  1. Transferencia de Coche por las 17 Comunidades Autónomas:
     docs/calculadora-transferencia-coche/<ccaa>.html
  2. Impuesto de Sucesiones y Herencias (Hub + 17 Comunidades Autónomas):
     docs/calculadora-herencias/index.html + docs/calculadora-herencias/<ccaa>.html
  3. Tres calculadoras nacionales de alto volumen conectadas a cada vertical:
     - docs/calculadora-rentabilidad-alquiler/index.html   (Alquiler + IRPF Ley Vivienda 50%-90%)
     - docs/calculadora-subrogacion-hipoteca/index.html    (Ahorro al cambiar tu hipoteca de banco)
     - docs/calculadora-paro/index.html                    (Prestación SEPE 2026 -> /empleo)
"""
import html
import json
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"
SITE_URL = "https://radaralertas.com"

from src.extractores.generar_suite_calculadoras import BRAND_SVG, COMMON_CSS, _wrap_page

# Datos fiscales 2026 por CCAA para ITP Vehículos y Sucesiones (orientativos)
CCAA_FISCAL: List[Dict] = [
    {"slug": "madrid", "nombre": "Comunidad de Madrid", "corto": "Madrid", "itp_coche": 4.0, "nota_coche": "Tipo general del 4% en Modelo 620. Sin recargo por potencia fiscal.", "bonif_g12": 99.0, "bonif_g3": 25.0, "red_g2": 16000, "nota_her": "Bonificación del 99% en cuota para hijos, cónyuges y padres (Grupos I y II) y 25% para hermanos/sobrinos."},
    {"slug": "cataluna", "nombre": "Cataluña", "corto": "Cataluña", "itp_coche": 5.0, "nota_coche": "Tipo general del 5% (exento si el vehículo tiene >10 años y valor <40.000 €, salvo históricos/lujo).", "bonif_g12": 60.0, "bonif_g3": 0.0, "red_g2": 100000, "nota_her": "Reducción de 100.000 € por hijo/cónyuge (99% bonificación para cónyuge; bonificación progresiva decreciente según base para hijos)."},
    {"slug": "andalucia", "nombre": "Andalucía", "corto": "Andalucía", "itp_coche": 4.0, "nota_coche": "4% tipo general; sube al 8% en turismos y todoterrenos con más de 15 caballos fiscales (CVF).", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 1000000, "nota_her": "Reducción autonómica de 1.000.000 € por heredero y bonificación del 99% para Grupos I y II."},
    {"slug": "comunidad-valenciana", "nombre": "Comunidad Valenciana", "corto": "Valencia", "itp_coche": 6.0, "nota_coche": "6% general (8% si supera 20.000 € o >2.000 cc con menos de 12 años; cuota fija reducida en vehículos antiguos).", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 100000, "nota_her": "Reducción de 100.000 € + bonificación del 99% en cuota para cónyuges, hijos y padres (Grupos I y II)."},
    {"slug": "pais-vasco", "nombre": "País Vasco", "corto": "País Vasco", "itp_coche": 4.0, "nota_coche": "Tipo general del 4% en las tres Haciendas Forales (Bizkaia, Gipuzkoa y Álava).", "bonif_g12": 90.0, "bonif_g3": 0.0, "red_g2": 400000, "nota_her": "Exención hasta 400.000 € por heredero directo (hijos/cónyuge) en normativa foral; tipo reducido del 1,5% sobre el exceso."},
    {"slug": "galicia", "nombre": "Galicia", "corto": "Galicia", "itp_coche": 8.0, "nota_coche": "Tipo general del 8% en vehículos de segunda mano (uno de los más altos de España; 3% en vehículos de bajas emisiones).", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 1000000, "nota_her": "Reducción de hasta 1.000.000 € por heredero en Grupos I y II (prácticamente exento para hijos y cónyuge)."},
    {"slug": "castilla-y-leon", "nombre": "Castilla y León", "corto": "Castilla y León", "itp_coche": 5.0, "nota_coche": "5% general; sube al 8% en vehículos con potencia superior a 15 CVF.", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 400000, "nota_her": "Reducción de 400.000 € + bonificación del 99% en cuota para cónyuges, descendientes y ascendientes."},
    {"slug": "canarias", "nombre": "Canarias", "corto": "Canarias", "itp_coche": 5.5, "nota_coche": "Tipo general del 5,5% (cuotas fijas reducidas para vehículos con más de 10 años de antigüedad).", "bonif_g12": 99.9, "bonif_g3": 99.9, "red_g2": 23125, "nota_her": "Bonificación del 99,9% en cuota para Grupos I, II y también Grupo III (hermanos, tíos y sobrinos)."},
    {"slug": "castilla-la-mancha", "nombre": "Castilla-La Mancha", "corto": "Castilla-La Mancha", "itp_coche": 6.0, "nota_coche": "Tipo general del 6% en Modelo 620.", "bonif_g12": 95.0, "bonif_g3": 0.0, "red_g2": 16000, "nota_her": "Bonificación del 100% hasta 175.000 € y entre el 80% y 95% en tramos superiores para Grupos I y II."},
    {"slug": "region-de-murcia", "nombre": "Región de Murcia", "corto": "Murcia", "itp_coche": 4.0, "nota_coche": "Tipo general del 4% (con cuotas fijas bonificadas para coches de más de 12 años).", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 16000, "nota_her": "Bonificación del 99% en cuota para cónyuges, hijos y padres (Grupos I y II)."},
    {"slug": "aragon", "nombre": "Aragón", "corto": "Aragón", "itp_coche": 4.0, "nota_coche": "Tipo general del 4% (exento en vehículos de >10 años con cilindrada ≤1.000 cc; cuotas fijas en otros tramos).", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 500000, "nota_her": "Reducción de hasta 500.000 € por heredero directo + bonificación del 99% en vivienda habitual y Grupos I/II."},
    {"slug": "islas-baleares", "nombre": "Islas Baleares", "corto": "Baleares", "itp_coche": 4.0, "nota_coche": "4% general; sube al 8% en vehículos de más de 15 CVF.", "bonif_g12": 100.0, "bonif_g3": 25.0, "red_g2": 25000, "nota_her": "Bonificación del 100% en cuota para Grupos I y II (y 25%–50% para Grupo III según parentesco)."},
    {"slug": "extremadura", "nombre": "Extremadura", "corto": "Extremadura", "itp_coche": 6.0, "nota_coche": "Tipo general del 6% en Modelo 620.", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 500000, "nota_her": "Bonificación del 99% en cuota para Grupos I y II (hijos, cónyuges y padres)."},
    {"slug": "asturias", "nombre": "Principado de Asturias", "corto": "Asturias", "itp_coche": 4.0, "nota_coche": "4% general; sube al 8% en vehículos de más de 15 CVF.", "bonif_g12": 0.0, "bonif_g3": 0.0, "red_g2": 300000, "nota_her": "Reducción autonómica de 300.000 € por heredero directo (Grupos I y II); a partir de 300.000 € aplica tarifa progresiva."},
    {"slug": "navarra", "nombre": "Navarra", "corto": "Navarra", "itp_coche": 4.0, "nota_coche": "Tipo general del 4% en Hacienda Foral de Navarra (exento en vehículos antiguos de escaso valor).", "bonif_g12": 95.0, "bonif_g3": 0.0, "red_g2": 250000, "nota_her": "Exención hasta 250.000 € para cónyuge (0,8% exceso) y tipos reducidos del 2% al 16% para hijos en régimen foral."},
    {"slug": "cantabria", "nombre": "Cantabria", "corto": "Cantabria", "itp_coche": 8.0, "nota_coche": "Tipo general del 8% en transmisiones de vehículos usados (4% en furgonetas industriales / especiales).", "bonif_g12": 100.0, "bonif_g3": 0.0, "red_g2": 50000, "nota_her": "Bonificación del 100% en cuota para cónyuges, hijos y padres (Grupos I y II)."},
    {"slug": "la-rioja", "nombre": "La Rioja", "corto": "La Rioja", "itp_coche": 4.0, "nota_coche": "Tipo general del 4% en Modelo 620.", "bonif_g12": 99.0, "bonif_g3": 0.0, "red_g2": 16000, "nota_her": "Bonificación del 99% en cuota para Grupos I y II (hijos, cónyuges y padres)."},
]


def _render_coche_ccaa(c: Dict) -> str:
    nom = c["nombre"]
    corto = c["corto"]
    chips = "\n".join(
        f'<a class="suite-card" style="padding:10px 12px;flex-direction:row;justify-content:space-between;align-items:center;" href="/calculadora-transferencia-coche/{x["slug"]}">'
        f'<strong>{html.escape(x["corto"])}</strong><span style="color:var(--primary);font-weight:700;font-size:0.84rem;">ITP {x["itp_coche"]}%</span></a>'
        for x in CCAA_FISCAL
    )
    body = f"""
    <div class="grid-main">
      <section class="card">
        <h2>Datos de la transferencia en {html.escape(nom)}</h2>
        <div class="form-row">
          <div><label for="cPrecio">Precio de compra o valor tablas Hacienda (€)</label><input type="number" id="cPrecio" value="12000" step="500" oninput="calc()"></div>
          <div><label for="cItp">Tipo ITP en {html.escape(corto)} (%)</label><input type="number" id="cItp" value="{c['itp_coche']}" step="0.5" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="cEdad">Antigüedad del coche (tablas BOE)</label>
            <select id="cEdad" onchange="calc()">
              <option value="100">Menos de 1 año (100%)</option>
              <option value="84">1 a 2 años (84%)</option>
              <option value="67">2 a 3 años (67%)</option>
              <option value="56">3 a 4 años (56%)</option>
              <option value="47">4 a 5 años (47%)</option>
              <option value="39" selected>5 a 6 años (39%)</option>
              <option value="34">6 a 7 años (34%)</option>
              <option value="28">7 a 8 años (28%)</option>
              <option value="24">8 a 9 años (24%)</option>
              <option value="19">9 a 10 años (19%)</option>
              <option value="17">10 a 11 años (17%)</option>
              <option value="13">11 a 12 años (13%)</option>
              <option value="10">Más de 12 años (10%)</option>
            </select>
          </div>
          <div>
            <label for="cGest">Trámite</label>
            <select id="cGest" onchange="calc()">
              <option value="0">Por mi cuenta en DGT (0 € gestoría)</option>
              <option value="75">Con gestoría online (~75 €)</option>
            </select>
          </div>
        </div>
        <div class="note-box"><strong>Normativa {html.escape(nom)}:</strong> {html.escape(c['nota_coche'])}</div>
      </section>
      <section class="card">
        <h2>Coste total en {html.escape(corto)}</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Total cambio nombre</div><div class="kpi-val" id="kTot">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">ITP {html.escape(corto)}</div><div class="kpi-val" id="kItp">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Tasa oficial DGT</div><div class="kpi-val">55,70 €</div></div>
          <div class="kpi"><div class="kpi-lbl">Depreciación tablas</div><div class="kpi-val" id="kDep">39%</div></div>
        </div>
        <table class="breakdown">
          <tr><td>ITP autonómico (Modelo 620)</td><td id="bItp">-</td></tr>
          <tr><td>Tasa transferencia DGT</td><td>55,70 €</td></tr>
          <tr><td>Informe completo DGT (recomendado)</td><td>8,67 €</td></tr>
          <tr><td>Gestoría (opcional)</td><td id="bGest">-</td></tr>
          <tr class="total"><td>Total estimado</td><td id="bTot">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Buscas coches con descuento real en {html.escape(corto)}?</h3>
          <p>Consulta vehículos de subastas oficiales del BOE con matrícula, año e impuestos ya estimados.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/#catalogo">Ver vehículos en subasta →</a>
            <a class="btn-ghost" href="/curso/coches-embargados-boe">Guía coches embargados</a>
          </div>
        </div>
      </section>
    </div>
    <section class="section">
      <h2>Transferencia de coche en otras Comunidades Autónomas</h2>
      <div class="suite-grid" style="grid-template-columns:repeat(auto-fill,minmax(175px,1fr));">{chips}</div>
    </section>
    """
    js = """
    function fmt(n){return n.toLocaleString('es-ES',{minimumFractionDigits:2,maximumFractionDigits:2})+' €';}
    function calc(){
      const precio=Math.max(0,+document.getElementById('cPrecio').value||0);
      const itpPct=Math.max(0,+document.getElementById('cItp').value||0)/100;
      const dep=+document.getElementById('cEdad').value||39;
      const gest=+document.getElementById('cGest').value||0;
      const itp=precio*itpPct;
      const tot=itp+55.70+gest;
      document.getElementById('kTot').textContent=fmt(tot);
      document.getElementById('kItp').textContent=fmt(itp);
      document.getElementById('kDep').textContent=dep+'%';
      document.getElementById('bItp').textContent=fmt(itp);
      document.getElementById('bGest').textContent=fmt(gest);
      document.getElementById('bTot').textContent=fmt(tot);
    }
    calc();
    """
    faqs = [
        (f"¿Cuánto es el ITP para transferir un coche en {nom} en 2026?", f"El tipo general en {nom} es del {c['itp_coche']}%. {c['nota_coche']}"),
        (f"¿Qué tasa cobra la DGT aparte del ITP en {corto}?", "La tasa oficial de la DGT es idéntica en toda España: 55,70 € para turismos y motos (27,85 € en ciclomotores)."),
    ]
    return _wrap_page(
        f"calculadora-transferencia-coche/{c['slug']}",
        f"Calculadora Transferencia de Coche en {nom} (2026): ITP {c['itp_coche']}% + DGT | RadarAlertas",
        f"Calcula cuánto cuesta cambiar de nombre un coche de segunda mano en {nom} en 2026: ITP del {c['itp_coche']}%, tasa DGT (55,70 €) y tablas de Hacienda.",
        f"ITP COCHES · {corto.upper()}",
        f"Calculadora de Transferencia de Coche en {nom} (2026)",
        f"Calcula el ITP del {c['itp_coche']}% en {nom} más la tasa oficial de la DGT (55,70 €) para cambiar un vehículo de titular al instante.",
        body, js, faqs,
    )


def _render_herencia(c: Dict = None) -> str:
    is_hub = c is None
    def_c = c or CCAA_FISCAL[0]
    opts = "\n".join(
        f'<option value="{x["slug"]}"{" selected" if x["slug"] == def_c["slug"] else ""}>{html.escape(x["nombre"])}</option>'
        for x in CCAA_FISCAL
    )
    chips = "\n".join(
        f'<a class="suite-card" style="padding:10px 12px;flex-direction:row;justify-content:space-between;align-items:center;" href="/calculadora-herencias/{x["slug"]}">'
        f'<strong>{html.escape(x["corto"])}</strong><span style="color:var(--green);font-weight:700;font-size:0.8rem;">Bonif. {int(x["bonif_g12"])}%</span></a>'
        for x in CCAA_FISCAL
    )
    cmap_js = json.dumps(
        {x["slug"]: {"nombre": x["nombre"], "b12": x["bonif_g12"], "b3": x["bonif_g3"], "red2": x["red_g2"], "nota": x["nota_her"]} for x in CCAA_FISCAL},
        ensure_ascii=False,
    )
    body = f"""
    <div class="grid-main">
      <section class="card">
        <h2>Datos de la herencia</h2>
        <div class="form-row">
          <div><label for="hCcaa">Comunidad Autónoma del fallecido</label><select id="hCcaa" onchange="calc()">{opts}</select></div>
          <div><label for="hValor">Valor neto heredado por persona (€)</label><input type="number" id="hValor" value="180000" step="5000" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="hGrupo">Parentesco con el fallecido</label>
            <select id="hGrupo" onchange="calc()">
              <option value="g2" selected>Grupo I/II: Hijo, cónyuge o padre/madre</option>
              <option value="g3">Grupo III: Hermano, sobrino o tío</option>
              <option value="g4">Grupo IV: Primo o sin parentesco</option>
            </select>
          </div>
          <div><label for="hViv">¿Incluye vivienda habitual? (€, red. 95%)</label><input type="number" id="hViv" value="0" step="5000" oninput="calc()"></div>
        </div>
        <div class="note-box" id="hNota"></div>
      </section>
      <section class="card">
        <h2>Impuesto de Sucesiones estimado</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Cuota final estimada</div><div class="kpi-val" id="kCuota">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Ahorro por bonificación CCAA</div><div class="kpi-val" id="kBonif">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Base liquidable</div><div class="kpi-val" id="kBase">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Tipo efectivo real</div><div class="kpi-val" id="kTipo">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Reducción por parentesco / CCAA</td><td id="bRed">-</td></tr>
          <tr><td>Reducción vivienda habitual (95% máx. 122.606 €)</td><td id="bViv">-</td></tr>
          <tr><td>Cuota íntegra antes de bonificación</td><td id="bInt">-</td></tr>
          <tr class="total"><td>Total estimado a ingresar (Mod. 650)</td><td id="bTot">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Vas a heredar o vender un inmueble?</h3>
          <p>Calcula también la Plusvalía Municipal (objetiva vs. real) y el ITP de compra/venta.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-plusvalia-municipal">Calculadora Plusvalía Municipal →</a>
            <a class="btn-ghost" href="/calculadora-inmobiliaria">Calculadora ITP Vivienda</a>
          </div>
        </div>
      </section>
    </div>
    <section class="section">
      <h2>Impuesto de Sucesiones por Comunidad Autónoma (2026)</h2>
      <div class="suite-grid" style="grid-template-columns:repeat(auto-fill,minmax(175px,1fr));">{chips}</div>
    </section>
    """
    js = f"""
    const HMAP={cmap_js};
    const TARIFA=[[7993,0.0765],[15980,0.085],[23968,0.0935],[31956,0.102],[39943,0.1105],[47930,0.119],[55918,0.1275],[63905,0.136],[71893,0.1445],[79880,0.153],[119757,0.1615],[159634,0.187],[239389,0.2125],[398777,0.255],[797555,0.2975],[1e12,0.34]];
    function cuotaTarifa(b){{let p=0,t=0;for(const [l,r] of TARIFA){{if(b>p){{t+=(Math.min(b,l)-p)*r;p=l;}}}}return t;}}
    function fmt(n){{return Math.round(n).toLocaleString('es-ES')+' €';}}
    function calc(){{
      const slug=document.getElementById('hCcaa').value;
      const cfg=HMAP[slug]||HMAP.madrid;
      const val=Math.max(0,+document.getElementById('hValor').value||0);
      const grp=document.getElementById('hGrupo').value;
      const viv=Math.min(val,Math.max(0,+document.getElementById('hViv').value||0));
      const redPar=grp==='g2'?cfg.red2:(grp==='g3'?7993:0);
      const redViv=grp==='g2'?Math.min(122606,viv*0.95):0;
      const base=Math.max(0,val-redPar-redViv);
      const mult=grp==='g2'?1.0:(grp==='g3'?1.5882:2.0);
      const cInt=cuotaTarifa(base)*mult;
      const bonPct=grp==='g2'?cfg.b12:(grp==='g3'?cfg.b3:0);
      const ahorro=cInt*(bonPct/100);
      const cFin=Math.max(0,cInt-ahorro);
      const eff=val>0?(cFin/val)*100:0;
      document.getElementById('kCuota').textContent=fmt(cFin);
      document.getElementById('kBonif').textContent=fmt(ahorro)+' ('+bonPct+'%)';
      document.getElementById('kBase').textContent=fmt(base);
      document.getElementById('kTipo').textContent=eff.toFixed(2)+'%';
      document.getElementById('bRed').textContent='-'+fmt(redPar);
      document.getElementById('bViv').textContent='-'+fmt(redViv);
      document.getElementById('bInt').textContent=fmt(cInt);
      document.getElementById('bTot').textContent=fmt(cFin);
      document.getElementById('hNota').innerHTML='<strong>'+cfg.nombre+':</strong> '+cfg.nota;
    }}
    calc();
    """
    if is_hub:
        return _wrap_page(
            "calculadora-herencias",
            "Calculadora Impuesto de Sucesiones y Herencias 2026 por Comunidad Autónoma | RadarAlertas",
            "Calcula gratis cuánto se paga por heredar una casa o dinero en España en 2026 según Comunidad Autónoma, parentesco y bonificaciones vigentes.",
            "SUCESIONES Y HERENCIAS 2026",
            "Calculadora de Impuesto de Sucesiones y Herencias por CCAA (2026)",
            "Estima al instante cuánto pagarás de Impuesto de Sucesiones en cualquiera de las 17 Comunidades Autónomas aplicando reducciones y bonificaciones vigentes.",
            body, js,
            [
                ("¿Dónde se paga el Impuesto de Sucesiones?", "Se liquida en la Comunidad Autónoma donde el fallecido tuvo su residencia habitual durante los últimos 5 años, independientemente de dónde vivan los herederos o estén los pisos."),
                ("¿Qué plazo hay para liquidar una herencia?", "El plazo general es de 6 meses desde el fallecimiento (prorrogable otros 6 meses si se solicita dentro de los primeros 5 meses)."),
            ],
        )
    nom = c["nombre"]
    return _wrap_page(
        f"calculadora-herencias/{c['slug']}",
        f"Calculadora Impuesto de Sucesiones y Herencias en {nom} (2026) | RadarAlertas",
        f"Calcula cuánto se paga por heredar en {nom} en 2026: reducciones por hijo/cónyuge, bonificación autonómica ({int(c['bonif_g12'])}%) y cuota final estimada.",
        f"HERENCIAS · {c['corto'].upper()}",
        f"Calculadora de Herencias e Impuesto de Sucesiones en {nom} (2026)",
        f"Estima al instante cuánto pagarás al heredar una vivienda o dinero en {nom} con las reducciones y bonificaciones fiscales de 2026.",
        body, js,
        [
            (f"¿Cuánto se paga de Impuesto de Sucesiones en {nom} en 2026?", c["nota_her"]),
            (f"¿Hay que pagar también Plusvalía Municipal al heredar un piso en {c['corto']}?", "Sí, además del Impuesto de Sucesiones (autonómico), al heredar inmuebles urbanos hay que presentar la Plusvalía Municipal en el Ayuntamiento donde esté el piso."),
        ],
    )


def _build_rentabilidad_alquiler() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos de la inversión en alquiler</h2>
        <div class="form-row">
          <div><label for="rPrecio">Precio compra + impuestos + reforma (€)</label><input type="number" id="rPrecio" value="180000" step="5000" oninput="calc()"></div>
          <div><label for="rAlq">Alquiler mensual (€/mes)</label><input type="number" id="rAlq" value="950" step="50" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="rGastos">Gastos anuales (IBI, comunidad, seguros, €)</label><input type="number" id="rGastos" value="1400" step="100" oninput="calc()"></div>
          <div><label for="rCuota">Cuota hipoteca mensual (0 € si al contado)</label><input type="number" id="rCuota" value="520" step="20" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="rRed">Reducción IRPF Ley de Vivienda</label>
            <select id="rRed" onchange="calc()">
              <option value="0.50" selected>50% (Vivienda habitual general)</option>
              <option value="0.60">60% (Vivienda rehabilitada)</option>
              <option value="0.70">70% (Jóvenes 18-35 en zona tensionada)</option>
              <option value="0.90">90% (Bajada renta >5% en zona tensionada)</option>
              <option value="0">0% (Alquiler temporal / turístico / local)</option>
            </select>
          </div>
          <div><label for="rIrpf">Tu tramo marginal IRPF (%)</label><input type="number" id="rIrpf" value="30" step="1" oninput="calc()"></div>
        </div>
      </section>
      <section class="card">
        <h2>Rentabilidad real después de impuestos</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Rentabilidad neta anual</div><div class="kpi-val" id="kNeta">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Cashflow mensual libre</div><div class="kpi-val" id="kCash">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Rentabilidad bruta</div><div class="kpi-val" id="kBruta">-</div></div>
          <div class="kpi amber"><div class="kpi-lbl">IRPF anual estimado</div><div class="kpi-val" id="kIrpf">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Ingresos brutos anuales</td><td id="bIng">-</td></tr>
          <tr><td>Gastos deducibles (IBI, comunidad, amortiz. 3%)</td><td id="bGast">-</td></tr>
          <tr><td>Rendimiento neto tras reducción IRPF</td><td id="bBase">-</td></tr>
          <tr class="total"><td>Beneficio neto anual (sin cuota hipoteca)</td><td id="bBen">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Quieres subir tu rentabilidad del 5% al 9%?</h3>
          <p>La clave de la rentabilidad está en el precio de compra: analiza viviendas con descuento del 30%–50% en el BOE.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/">Explorar subastas de vivienda →</a>
            <a class="btn-ghost" href="/observatorio">Ver precios reales de cierre</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const inv=Math.max(1,+document.getElementById('rPrecio').value||1);
      const alq=Math.max(0,+document.getElementById('rAlq').value||0);
      const gast=Math.max(0,+document.getElementById('rGastos').value||0);
      const cuota=Math.max(0,+document.getElementById('rCuota').value||0);
      const red=+document.getElementById('rRed').value||0;
      const irpfPct=(+document.getElementById('rIrpf').value||30)/100;
      const ingA=alq*12;
      const amort=inv*0.60*0.03; // 3% amortización orientativa del valor construcción
      const rNetoFiscal=Math.max(0,ingA-gast-amort);
      const baseIrpf=rNetoFiscal*(1-red);
      const irpfEur=baseIrpf*irpfPct;
      const benNeto=ingA-gast-irpfEur;
      const bruta=(ingA/inv)*100;
      const neta=(benNeto/inv)*100;
      const cashMes=(benNeto/12)-cuota;
      document.getElementById('kNeta').textContent=neta.toFixed(2)+'%';
      document.getElementById('kBruta').textContent=bruta.toFixed(2)+'%';
      document.getElementById('kIrpf').textContent=fmt(irpfEur)+'/año';
      document.getElementById('kCash').textContent=(cashMes>=0?'+':'')+fmt(cashMes)+'/mes';
      document.getElementById('bIng').textContent=fmt(ingA);
      document.getElementById('bGast').textContent='-'+fmt(gast+amort);
      document.getElementById('bBase').textContent=fmt(baseIrpf);
      document.getElementById('bBen').textContent=fmt(benNeto);
    }
    calc();
    """
    return _wrap_page(
        "calculadora-rentabilidad-alquiler",
        "Calculadora de Rentabilidad de Alquiler + IRPF 2026 (Ley de Vivienda) | RadarAlertas",
        "Calcula la rentabilidad bruta, neta, cashflow mensual e IRPF real de un piso en alquiler en España con las reducciones del 50% al 90% de la Ley de Vivienda.",
        "INVERSIÓN EN ALQUILER 2026",
        "Calculadora de Rentabilidad de Alquiler e IRPF (2026)",
        "Comprueba el rendimiento neto real y el cashflow mensual de tu piso de inversión aplicando amortización y reducciones del IRPF.",
        body, js,
        [
            ("¿Qué rentabilidad neta se considera buena en España?", "Entre un 5% y un 6,5% neto es una operación estándar en capitales; por encima del 7%–9% neto suele requerir comprar con descuento (reforma integral o subasta judicial)."),
            ("¿Qué gastos puedo deducir en el IRPF del alquiler?", "IBI, comunidad, seguros de hogar/impago, reparaciones, intereses de la hipoteca y el 3% anual de amortización del valor de construcción."),
        ],
    )


def _build_subrogacion_hipoteca() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Tu hipoteca actual vs. nueva oferta</h2>
        <div class="form-row">
          <div><label for="sCap">Capital pendiente actual (€)</label><input type="number" id="sCap" value="160000" step="5000" oninput="calc()"></div>
          <div><label for="sAnos">Años que te quedan por pagar</label><input type="number" id="sAnos" value="22" min="1" max="35" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="sTinAct">Tu tipo de interés actual (%)</label><input type="number" id="sTinAct" value="3.85" step="0.05" oninput="calc()"></div>
          <div><label for="sTinNew">Tipo del nuevo banco (%)</label><input type="number" id="sTinNew" value="2.55" step="0.05" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div><label for="sCom">Comisión subrogación / cancelación (%)</label><input type="number" id="sCom" value="0.25" step="0.05" oninput="calc()"></div>
          <div><label for="sTas">Coste tasación nueva (€)</label><input type="number" id="sTas" value="350" step="50" oninput="calc()"></div>
        </div>
      </section>
      <section class="card">
        <h2>¿Te compensa cambiar de banco?</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Ahorro mensual</div><div class="kpi-val" id="kMes">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Ahorro neto total</div><div class="kpi-val" id="kTot">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Coste del cambio</div><div class="kpi-val" id="kCoste">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Amortizas el cambio en</div><div class="kpi-val" id="kAmort">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Tu cuota mensual actual</td><td id="bAct">-</td></tr>
          <tr><td>Tu nueva cuota estimada</td><td id="bNew">-</td></tr>
          <tr class="total"><td>Ahorro bruto en intereses</td><td id="bInt">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Pensando en comprar una segunda vivienda o invertir?</h3>
          <p>Calcula tus gastos de compra por Comunidad Autónoma o revisa pisos con descuento en el BOE.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-inmobiliaria">Calculadora ITP Compra →</a>
            <a class="btn-ghost" href="/">Ver subastas activas</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    function cuota(c,tin,anos){const r=(tin/100)/12,n=anos*12;return c>0?(c*(r*Math.pow(1+r,n))/(Math.pow(1+r,n)-1)):0;}
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const cap=Math.max(1,+document.getElementById('sCap').value||0);
      const anos=Math.max(1,+document.getElementById('sAnos').value||20);
      const t1=Math.max(0.05,+document.getElementById('sTinAct').value||3.85);
      const t2=Math.max(0.05,+document.getElementById('sTinNew').value||2.55);
      const com=(+document.getElementById('sCom').value||0)/100;
      const tas=Math.max(0,+document.getElementById('sTas').value||0);
      const c1=cuota(cap,t1,anos), c2=cuota(cap,t2,anos);
      const ahorroMes=c1-c2;
      const ahorroBruto=ahorroMes*anos*12;
      const coste=cap*com+tas;
      const ahorroNeto=ahorroBruto-coste;
      const mesesAmort=ahorroMes>0?Math.ceil(coste/ahorroMes):999;
      document.getElementById('kMes').textContent=(ahorroMes>=0?'+':'')+fmt(ahorroMes)+'/mes';
      document.getElementById('kTot').textContent=fmt(ahorroNeto);
      document.getElementById('kCoste').textContent=fmt(coste);
      document.getElementById('kAmort').textContent=ahorroMes>0?(mesesAmort+' meses'):'No compensa';
      document.getElementById('bAct').textContent=fmt(c1)+'/mes';
      document.getElementById('bNew').textContent=fmt(c2)+'/mes';
      document.getElementById('bInt').textContent=fmt(ahorroBruto);
    }
    calc();
    """
    return _wrap_page(
        "calculadora-subrogacion-hipoteca",
        "Calculadora de Subrogación de Hipoteca 2026: ¿Cuánto Ahorras Cambiando de Banco? | RadarAlertas",
        "Calcula gratis cuánto ahorras al mes y en total al cambiar tu hipoteca de banco (subrogación), descontando tasación y comisión.",
        "SUBROGACIÓN HIPOTECA 2026",
        "Calculadora de Cambio / Subrogación de Hipoteca (2026)",
        "Descubre en segundos cuánto baja tu cuota mensual, en cuántos meses recuperas los gastos del cambio y cuántos miles de euros ahorras en intereses.",
        body, js,
        [
            ("¿Qué gastos paga el cliente al subrogar una hipoteca?", "Por la Ley Hipotecaria (LCCI), el cliente solo paga la nueva tasación (~300–450 €) y la comisión de subrogación si existiera en escritura; notaría, registro y gestoría los asume el nuevo banco."),
            ("¿A partir de qué bajada de interés compensa cambiar de banco?", "En general, si te quedan más de 10 años de hipoteca y bajas al menos 0,50%–0,75% el TIN, recuperas el coste de tasación en menos de 6 meses."),
        ],
    )


def _build_paro_sepe() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Tus cotizaciones en los últimos 6 años</h2>
        <div class="form-row">
          <div><label for="pBase">Base reguladora media últimos 180 días (€/mes)</label><input type="number" id="pBase" value="1950" step="50" oninput="calc()"></div>
          <div><label for="pMeses">Meses cotizados sin paro previo (12 a 72)</label><input type="number" id="pMeses" value="36" min="12" max="72" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="pHijos">Hijos menores de 26 años a cargo</label>
            <select id="pHijos" onchange="calc()">
              <option value="0" selected>Sin hijos a cargo</option>
              <option value="1">1 hijo a cargo</option>
              <option value="2">2 o más hijos a cargo</option>
            </select>
          </div>
          <div><label for="pIrpf">Retención IRPF orientativa (%)</label><input type="number" id="pIrpf" value="6" min="0" max="35" oninput="calc()"></div>
        </div>
        <div class="note-box">Aplica los tramos oficiales del SEPE: <strong>70%</strong> los primeros 180 días (6 meses) y <strong>60%</strong> a partir del día 181, con topes mínimos y máximos según IPREM.</div>
      </section>
      <section class="card">
        <h2>Prestación estimada de paro (SEPE)</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Meses 1 a 6 (bruto)</div><div class="kpi-val" id="kM1">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Desde mes 7 (bruto)</div><div class="kpi-val" id="kM7">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Duración del paro</div><div class="kpi-val" id="kDur">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Neto aprox. primeros 6m</div><div class="kpi-val" id="kNeto">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Tope máximo SEPE aplicable (según hijos)</td><td id="bMax">-</td></tr>
          <tr><td>Tope mínimo SEPE aplicable</td><td id="bMin">-</td></tr>
          <tr><td>Descuento Seg. Social (~4,7% sobre base)</td><td id="bSs">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Aprovechas esta etapa para conseguir una plaza fija?</h3>
          <p>Consulta gratis todas las convocatorias de Empleo Público abiertas hoy en el BOE (incluyendo plazas sin carrera universitaria).</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/empleo">Ver Empleo Público abierto →</a>
            <a class="btn-ghost" href="/empleo/sin-carrera">Oposiciones sin carrera</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    const TOPES={0:[560,1225],1:[749,1400],2:[749,1575]};
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const base=Math.max(0,+document.getElementById('pBase').value||0);
      const mesesCot=Math.max(0,+document.getElementById('pMeses').value||0);
      const hijos=+document.getElementById('pHijos').value||0;
      const irpf=(+document.getElementById('pIrpf').value||6)/100;
      const [tmin,tmax]=TOPES[hijos]||TOPES[0];
      const durMeses=mesesCot<12?0:Math.min(24,Math.floor(mesesCot/6)*2);
      const b1=Math.min(tmax,Math.max(tmin,base*0.70));
      const b7=Math.min(tmax,Math.max(tmin,base*0.60));
      const ss=base*0.047;
      const neto1=Math.max(0,b1-ss-(b1*irpf));
      document.getElementById('kM1').textContent=durMeses>0?(fmt(b1)+'/mes'):'0 € (<12m)';
      document.getElementById('kM7').textContent=durMeses>6?(fmt(b7)+'/mes'):'—';
      document.getElementById('kDur').textContent=durMeses+' meses';
      document.getElementById('kNeto').textContent=durMeses>0?(fmt(neto1)+'/mes'):'0 €';
      document.getElementById('bMax').textContent=fmt(tmax)+'/mes';
      document.getElementById('bMin').textContent=fmt(tmin)+'/mes';
      document.getElementById('bSs').textContent='-'+fmt(ss)+'/mes';
    }
    calc();
    """
    return _wrap_page(
        "calculadora-paro",
        "Calculadora de Paro SEPE 2026: Cuánto Cobraré y Durante Cuántos Meses | RadarAlertas",
        "Calcula gratis cuánto cobrarás de prestación por desempleo (SEPE) en España en 2026: primeros 6 meses al 70%, desde mes 7 al 60%, topes por hijos y duración.",
        "PRESTACIÓN SEPE · EMPLEO",
        "Calculadora de Paro (SEPE 2026): Cuantía y Meses",
        "Calcula al instante cuánto cobrarás de desempleo según tu base de cotización, tus hijos a cargo y los meses cotizados en los últimos 6 años.",
        body, js,
        [
            ("¿Cuántos meses hace falta cotizar para tener derecho a paro?", "Un mínimo de 360 días (12 meses) en los últimos 6 años, lo que da derecho a 4 meses de prestación contributiva (hasta un máximo de 24 meses si tienes 6 años cotizados)."),
            ("¿Cuándo baja el paro del 70% al 60%?", "Durante los primeros 180 días (6 meses) cobras el 70% de tu base reguladora; a partir del día 181 pasa al 60%, siempre respetando los topes mínimo y máximo según hijos."),
        ],
    )


def generar_calculadoras_expansion() -> int:
    count = 0
    # 1. 17 CCAA Transferencia de Coche
    coche_dir = DOCS_DIR / "calculadora-transferencia-coche"
    coche_dir.mkdir(parents=True, exist_ok=True)
    for c in CCAA_FISCAL:
        (coche_dir / f"{c['slug']}.html").write_text(_render_coche_ccaa(c), encoding="utf-8")
        count += 1

    # 2. Hub + 17 CCAA Herencias
    her_dir = DOCS_DIR / "calculadora-herencias"
    her_dir.mkdir(parents=True, exist_ok=True)
    (her_dir / "index.html").write_text(_render_herencia(None), encoding="utf-8")
    count += 1
    for c in CCAA_FISCAL:
        (her_dir / f"{c['slug']}.html").write_text(_render_herencia(c), encoding="utf-8")
        count += 1

    # 3. 3 Nacionales
    for slug, fn in [
        ("calculadora-rentabilidad-alquiler", _build_rentabilidad_alquiler),
        ("calculadora-subrogacion-hipoteca", _build_subrogacion_hipoteca),
        ("calculadora-paro", _build_paro_sepe),
    ]:
        d = DOCS_DIR / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(fn(), encoding="utf-8")
        count += 1

    print(f"Generadas {count} páginas de expansión SEO de Calculadoras en {DOCS_DIR}")
    return count


if __name__ == "__main__":
    generar_calculadoras_expansion()
