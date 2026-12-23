"""
Generador de las 5 Herramientas Interactivas Estrella de RadarAlertas (0 €/mes · 100% cliente JS):
  1. /contrato-compraventa-coche   — Generador de contrato entre particulares (copiar + imprimir PDF)
  2. /contrato-arras-vivienda      — Generador de contrato de arras penitenciales Art. 1454 CC
  3. /escrito-juzgado-subasta-boe  — Generador de escrito al LAJ (devolución depósito / posesión Art. 675)
  4. /comprobador-etiqueta-dgt-zbe — Comprobador de etiqueta DGT (0/ECO/C/B/Sin) y restricciones ZBE 2026
  5. /calculadora-dias-habiles     — Calculadora de plazos y días hábiles España 2026-2027 (judicial/admin)
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = BASE_DIR / "docs"

from src.extractores.generar_suite_calculadoras import _wrap_page

PRINT_HELPER_JS = """
function copiarDoc(id, btnId){
  const el=document.getElementById(id);
  if(!el)return;
  navigator.clipboard.writeText(el.innerText).then(()=>{
    const b=document.getElementById(btnId);
    if(b){const old=b.textContent;b.textContent='✅ Copiado al portapapeles';setTimeout(()=>b.textContent=old,2200);}
  }).catch(()=>{alert('Selecciona y copia el texto manualmente.');});
}
function imprimirDoc(id, titulo){
  const el=document.getElementById(id);
  if(!el)return;
  const w=window.open('','_blank','width=820,height=900');
  w.document.write('<!DOCTYPE html><html><head><meta charset="utf-8"><title>'+titulo+'</title><style>body{font-family:Georgia,serif;line-height:1.6;padding:42px;color:#111;max-width:740px;margin:0 auto;white-space:pre-wrap;font-size:13.5px;}</style></head><body>'+el.innerText.replace(/</g,'&lt;')+'</body></html>');
  w.document.close();
  w.focus();
  w.print();
}
"""


def _build_contrato_coche() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos de la compraventa</h2>
        <div class="form-row">
          <div><label for="vNom">Nombre completo vendedor</label><input id="vNom" value="Juan García López" oninput="gen()"></div>
          <div><label for="vDni">DNI / NIE vendedor</label><input id="vDni" value="12345678A" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="cNom">Nombre completo comprador</label><input id="cNom" value="María Martínez Ruiz" oninput="gen()"></div>
          <div><label for="cDni">DNI / NIE comprador</label><input id="cDni" value="87654321B" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="vehMod">Marca y modelo</label><input id="vehMod" value="SEAT León 1.5 TSI" oninput="gen()"></div>
          <div><label for="vehMat">Matrícula</label><input id="vehMat" value="1234 LMN" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="vehBast">Número de bastidor (VIN)</label><input id="vehBast" value="VSSZZZ5FZLR000000" oninput="gen()"></div>
          <div><label for="vehKm">Kilómetros actuales</label><input id="vehKm" value="84.500" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="vehPrecio">Precio acordado (€)</label><input id="vehPrecio" value="12.500" oninput="gen()"></div>
          <div><label for="vehCiudad">Ciudad y fecha/hora de entrega</label><input id="vehCiudad" value="Madrid, a 22 de diciembre de 2026 (18:00h)" oninput="gen()"></div>
        </div>
      </section>
      <section class="card">
        <h2>Documento listo para firmar</h2>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;">
          <button id="btnCopyC" type="button" onclick="copiarDoc('docOut','btnCopyC')" style="background:#0F172A;color:#fff;border:none;border-radius:10px;padding:10px 14px;font-weight:700;cursor:pointer;">📋 Copiar texto</button>
          <button type="button" onclick="imprimirDoc('docOut','Contrato_Compraventa_Vehiculo')" style="background:#1D4ED8;color:#fff;border:none;border-radius:10px;padding:10px 14px;font-weight:700;cursor:pointer;">🖨️ Imprimir / Guardar PDF</button>
        </div>
        <pre id="docOut" style="white-space:pre-wrap;font-family:Georgia,serif;font-size:0.84rem;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:16px;max-height:460px;overflow:auto;margin:0;"></pre>
        <div class="cta-banner">
          <h3>¿Cuánto cuesta cambiar el coche de nombre en tu comunidad?</h3>
          <p>Calcula al instante el ITP autonómico y la tasa oficial de la DGT (55,70 €) antes de firmar.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-transferencia-coche">Calculadora Transferencia Coche →</a>
            <a class="btn-ghost" href="/comprobador-etiqueta-dgt-zbe">Comprobar etiqueta DGT</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = PRINT_HELPER_JS + """
    function val(id){return (document.getElementById(id).value||'').trim()||'____________';}
    function gen(){
      const txt=`CONTRATO DE COMPRAVENTA DE VEHÍCULO ENTRE PARTICULARES

En ${val('vehCiudad')}.

REUNIDOS

De una parte, como VENDEDOR: D./Dña. ${val('vNom')}, mayor de edad, con DNI/NIE ${val('vDni')}.
De otra parte, como COMPRADOR: D./Dña. ${val('cNom')}, mayor de edad, con DNI/NIE ${val('cDni')}.

EXPONEN

Que el VENDEDOR es propietario del vehículo marca y modelo ${val('vehMod')}, con matrícula ${val('vehMat')}, número de bastidor ${val('vehBast')} y ${val('vehKm')} kilómetros declarados, libre de cargas, embargos y precintos.

ACUERDAN

PRIMERA.- El VENDEDOR vende y entrega en este acto al COMPRADOR el vehículo descrito, en el estado físico y mecánico en que se encuentra, que el COMPRADOR declara conocer y aceptar.

SEGUNDA.- El precio de la compraventa se fija en ${val('vehPrecio')} euros, que el COMPRADOR abona al VENDEDOR en este acto, sirviendo el presente documento como carta de pago.

TERCERA.- A partir de la fecha y hora exactas indicadas en el encabezamiento, el COMPRADOR asume toda responsabilidad civil, administrativa, multas, sanciones e impuestos derivados del uso y tenencia del vehículo.

CUARTA.- El COMPRADOR se compromete a realizar el cambio de titularidad ante la Dirección General de Tráfico (DGT) y la liquidación del ITP (Modelo 620) en el plazo máximo de 30 días naturales.

QUINTA.- Para lo no previsto en este contrato se estará a lo dispuesto en el Código Civil (arts. 1445 y siguientes).

Y en prueba de conformidad, firman por duplicado en el lugar y fecha indicados.


Fdo. EL VENDEDOR                                Fdo. EL COMPRADOR
${val('vNom')}                                  ${val('cNom')}`;
      document.getElementById('docOut').textContent=txt;
    }
    gen();
    """
    return _wrap_page(
        "contrato-compraventa-coche",
        "Generador de Contrato de Compraventa de Coche entre Particulares (PDF Gratis 2026) | RadarAlertas",
        "Crea gratis en 30 segundos tu contrato de compraventa de coche entre particulares en España listo para imprimir o guardar en PDF, con fecha y hora exacta de entrega.",
        "DOCUMENTO GRATIS · VEHÍCULOS",
        "Generador de Contrato de Compraventa de Coche entre Particulares",
        "Rellena los datos del vendedor, comprador y vehículo, y descarga o imprime al instante un contrato completo listo para firmar.",
        body, js,
        [
            ("¿Por qué es importante poner la hora exacta de entrega?", "Para que el vendedor quede cubierto frente a posibles multas de radar o incidencias ocurridas minutos después de entregar las llaves."),
            ("¿Qué plazo tiene el comprador para hacer la transferencia en la DGT?", "El comprador dispone de 30 días naturales para liquidar el ITP en su Comunidad Autónoma y tramitar el cambio de titularidad en la DGT."),
        ],
    )


def _build_contrato_arras() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos de la vivienda y arras</h2>
        <div class="form-row">
          <div><label for="aVnom">Vendedor (nombre completo)</label><input id="aVnom" value="Carlos López Serrano" oninput="gen()"></div>
          <div><label for="aVdni">DNI / NIE vendedor</label><input id="aVdni" value="11223344C" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="aCnom">Comprador (nombre completo)</label><input id="aCnom" value="Ana Torres Gómez" oninput="gen()"></div>
          <div><label for="aCdni">DNI / NIE comprador</label><input id="aCdni" value="44332211D" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="aDir">Dirección completa del inmueble</label><input id="aDir" value="C/ Mayor 24, 3º B, Madrid" oninput="gen()"></div>
          <div><label for="aCat">Referencia Catastral</label><input id="aCat" value="1234567VK4713S0001AB" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="aPrecio">Precio total pactado (€)</label><input id="aPrecio" value="240.000" oninput="gen()"></div>
          <div><label for="aSenal">Importe de las arras / señal (€)</label><input id="aSenal" value="24.000" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="aPlazo">Fecha límite escritura pública</label><input id="aPlazo" value="31 de marzo de 2027" oninput="gen()"></div>
          <div><label for="aCiudad">Ciudad y fecha</label><input id="aCiudad" value="Madrid, a 22 de diciembre de 2026" oninput="gen()"></div>
        </div>
      </section>
      <section class="card">
        <h2>Contrato de arras penitenciales listo</h2>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;">
          <button id="btnCopyA" type="button" onclick="copiarDoc('docOut','btnCopyA')" style="background:#0F172A;color:#fff;border:none;border-radius:10px;padding:10px 14px;font-weight:700;cursor:pointer;">📋 Copiar texto</button>
          <button type="button" onclick="imprimirDoc('docOut','Contrato_Arras_Penitenciales')" style="background:#1D4ED8;color:#fff;border:none;border-radius:10px;padding:10px 14px;font-weight:700;cursor:pointer;">🖨️ Imprimir / Guardar PDF</button>
        </div>
        <pre id="docOut" style="white-space:pre-wrap;font-family:Georgia,serif;font-size:0.84rem;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:16px;max-height:460px;overflow:auto;margin:0;"></pre>
        <div class="cta-banner">
          <h3>Calcula antes los impuestos y gastos exactos de tu compra</h3>
          <p>Comprueba tu ITP por Comunidad Autónoma y la cuota de hipoteca antes de firmar las arras.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-inmobiliaria">Calculadora ITP por CCAA →</a>
            <a class="btn-ghost" href="/calculadora-hipoteca">Simulador de Hipoteca</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = PRINT_HELPER_JS + """
    function val(id){return (document.getElementById(id).value||'').trim()||'____________';}
    function gen(){
      const txt=`CONTRATO PRIVADO DE ARRAS PENITENCIALES (ART. 1454 CÓDIGO CIVIL)

En ${val('aCiudad')}.

REUNIDOS

De una parte, como PARTE VENDEDORA: D./Dña. ${val('aVnom')}, con DNI/NIE ${val('aVdni')}.
De otra parte, como PARTE COMPRADORA: D./Dña. ${val('aCnom')}, con DNI/NIE ${val('aCdni')}.

EXPONEN

Que la PARTE VENDEDORA es propietaria del inmueble sito en ${val('aDir')}, con Referencia Catastral ${val('aCat')}, libre de cargas, arrendatarios y ocupantes, y al corriente en el pago de IBI y gastos de Comunidad de Propietarios.

ESTIPULACIONES

PRIMERA.- La PARTE VENDEDORA se compromete a vender y la PARTE COMPRADORA a adquirir el inmueble descrito por un precio total de ${val('aPrecio')} euros.

SEGUNDA.- En este acto, la PARTE COMPRADORA entrega la cantidad de ${val('aSenal')} euros en concepto de ARRAS PENITENCIALES, que se descontarán del precio final en el momento de la escritura pública.

TERCERA.- La escritura pública de compraventa se otorgará ante el Notario que designe la parte compradora como fecha límite el día ${val('aPlazo')}.

CUARTA (ART. 1454 DEL CÓDIGO CIVIL).- Las arras entregadas tienen expresamente carácter penitencial: si la PARTE COMPRADORA desistiese del contrato perderá la cantidad entregada; si desistiese la PARTE VENDEDORA deberá devolverlas duplicadas.

QUINTA.- Los gastos de escritura pública, Registro e ITP serán de cuenta de la parte compradora, y la Plusvalía Municipal (IIVTNU) de cuenta de la parte vendedora, conforme a ley.

Leído y conforme, firman por duplicado en el lugar y fecha señalados.


Fdo. PARTE VENDEDORA                            Fdo. PARTE COMPRADORA
${val('aVnom')}                                 ${val('aCnom')}`;
      document.getElementById('docOut').textContent=txt;
    }
    gen();
    """
    return _wrap_page(
        "contrato-arras-vivienda",
        "Generador de Contrato de Arras Penitenciales 2026 (Art. 1454 CC · PDF Gratis) | RadarAlertas",
        "Genera gratis en segundos un modelo de contrato de arras penitenciales para compraventa de vivienda en España conforme al artículo 1454 del Código Civil.",
        "DOCUMENTO GRATIS · VIVIENDA",
        "Generador de Contrato de Arras Penitenciales de Vivienda (2026)",
        "Personaliza los datos de comprador, vendedor, vivienda y señal, y copia o imprime en PDF un modelo conforme al art. 1454 del Código Civil.",
        body, js,
        [
            ("¿Qué diferencia hay entre arras penitenciales y confirmatorias?", "Solo las arras penitenciales (art. 1454 CC) permiten echarse atrás perdiendo la señal (comprador) o devolviéndola duplicada (vendedor). Es imprescindible citar expresamente el art. 1454 CC."),
            ("¿Qué porcentaje suele entregarse de arras?", "En España lo habitual es pactar un 10% del precio total de compraventa, con un plazo de 60 a 90 días para firmar ante notario."),
        ],
    )


def _build_escrito_subasta() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos del procedimiento judicial BOE</h2>
        <div class="form-row">
          <div>
            <label for="eTipo">Tipo de escrito al Juzgado (LAJ)</label>
            <select id="eTipo" onchange="gen()">
              <option value="deposito">1. Solicitar devolución de depósito (reserva postura · Art. 652 LEC)</option>
              <option value="posesion">2. Solicitar posesión / lanzamiento ocupantes (Art. 675 LEC)</option>
            </select>
          </div>
          <div><label for="eJuz">Juzgado / Autoridad Gestora</label><input id="eJuz" value="Juzgado de Primera Instancia nº 4 de Valencia" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="eProc">Nº Procedimiento / Ejecución</label><input id="eProc" value="Ejecución Hipotecaria 412/2025" oninput="gen()"></div>
          <div><label for="eSub">Código Subasta BOE</label><input id="eSub" value="SUB-JA-2026-269103" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="eNom">Tu nombre completo</label><input id="eNom" value="David Ribas" oninput="gen()"></div>
          <div><label for="eDni">Tu DNI / NIE</label><input id="eDni" value="12345678A" oninput="gen()"></div>
        </div>
        <div class="form-row">
          <div><label for="eImp">Importe depósito / fecha Decreto</label><input id="eImp" value="15.000 € (constituido el 10/08/2026)" oninput="gen()"></div>
          <div><label for="eEmail">Teléfono y correo de notificaciones</label><input id="eEmail" value="600 000 000 · tu@email.com" oninput="gen()"></div>
        </div>
      </section>
      <section class="card">
        <h2>Escrito listo para Sede Judicial / Registro</h2>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;">
          <button id="btnCopyE" type="button" onclick="copiarDoc('docOut','btnCopyE')" style="background:#0F172A;color:#fff;border:none;border-radius:10px;padding:10px 14px;font-weight:700;cursor:pointer;">📋 Copiar texto</button>
          <button type="button" onclick="imprimirDoc('docOut','Escrito_Juzgado_Subasta_BOE')" style="background:#1D4ED8;color:#fff;border:none;border-radius:10px;padding:10px 14px;font-weight:700;cursor:pointer;">🖨️ Imprimir / Guardar PDF</button>
        </div>
        <pre id="docOut" style="white-space:pre-wrap;font-family:Georgia,serif;font-size:0.84rem;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:16px;max-height:460px;overflow:auto;margin:0;"></pre>
        <div class="cta-banner">
          <h3>¿Quieres dominar los plazos y trámites de subastas BOE?</h3>
          <p>Consulta gratis nuestro Curso de Subastas Judiciales y la Guía LEC / LO 1/2025.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/curso">Curso Gratis Subastas BOE →</a>
            <a class="btn-ghost" href="/observatorio">Ver Observatorio BOE</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = PRINT_HELPER_JS + """
    function val(id){return (document.getElementById(id).value||'').trim()||'____________';}
    function gen(){
      const tipo=document.getElementById('eTipo').value;
      const cuerpo=tipo==='deposito'
        ? `EXPONE:

PRIMERO.- Que el compareciente participó como postor en la subasta electrónica ${val('eSub')} celebrada en el Portal de Subastas del BOE dentro del procedimiento ${val('eProc')}, constituyendo depósito con reserva de postura por importe de ${val('eImp')}.

SEGUNDO.- Que habiendo concluido la subasta sin haber resultado adjudicatario, y habiendo transcurrido sobradamente el plazo legal sin que conste comunicada la finalización definitiva en el Portal de Subastas del BOE para la devolución automática del depósito conforme al artículo 652 de la LEC,

SUPLICA AL LETRADO DE LA ADMINISTRACIÓN DE JUSTICIA:

Que tenga por presentado este escrito y acuerde comunicar de inmediato al Portal de Subastas del BOE la finalización de la subasta para la liberación y devolución automática del depósito constituido por el compareciente, o en su caso informe del estado procesal de la aprobación del remate.`
        : `EXPONE:

PRIMERO.- Que el compareciente ha resultado adjudicatario del inmueble subastado en el expediente ${val('eSub')} dentro del procedimiento ${val('eProc')}, según Decreto de Adjudicación (${val('eImp')}).

SEGUNDO.- Que dentro del plazo legal de un año establecido en el artículo 675 de la Ley de Enjuiciamiento Civil, interesa la puesta en posesión judicial del inmueble adjudicado y, en caso de existir ocupantes sin título suficiente que legitime su permanencia, se acuerde el lanzamiento conforme a lo previsto en los apartados 2 y 3 del citado artículo 675 LEC.

SUPLICA AL JUZGADO / LETRADO DE LA ADMINISTRACIÓN DE JUSTICIA:

Que teniendo por presentado este escrito, acuerde señalar fecha para la entrega de posesión del inmueble adjudicado y requerir a los eventuales ocupantes conforme al art. 675 LEC.`;

      const txt=`AL ${val('eJuz').toUpperCase()}
Procedimiento: ${val('eProc')}
Subasta BOE: ${val('eSub')}

D./Dña. ${val('eNom')}, mayor de edad, con DNI/NIE ${val('eDni')}, y a efectos de notificaciones en ${val('eEmail')}, ante este Juzgado comparece y como mejor proceda en Derecho,

${cuerpo}

En ____________, a ____ de ____________ de 202__.


Fdo.: ${val('eNom')}`;
      document.getElementById('docOut').textContent=txt;
    }
    gen();
    """
    return _wrap_page(
        "escrito-juzgado-subasta-boe",
        "Generador de Escrito al Juzgado para Subastas BOE (Devolución Depósito / Posesión Art. 675) | RadarAlertas",
        "Genera gratis tu escrito al Letrado de la Administración de Justicia (LAJ) para reclamar la devolución de depósito con reserva de postura (Art. 652 LEC) o pedir posesión (Art. 675 LEC).",
        "ESCRITO JUDICIAL · SUBASTAS BOE",
        "Generador de Escrito al Juzgado para Subastas del BOE",
        "Crea en 30 segundos un escrito limpio dirigido al Letrado de la Administración de Justicia para desbloquear tu depósito o solicitar la posesión del inmueble.",
        body, js,
        [
            ("¿Dónde presento este escrito si el juzgado no coge el teléfono?", "Puedes presentarlo online mediante la Sede Judicial Electrónica de tu comunidad con certificado digital o Cl@ve, o presencialmente en la oficina de registro del juzgado."),
            ("¿Necesito abogado o procurador para pedir la devolución del depósito?", "Como postor no personado, un escrito simple de solicitud de liberación de depósito por art. 652 LEC suele admitirse directamente; para incidentes complejos de lanzamiento con ocupantes sí es recomendable asistencia letrada."),
        ],
    )


def _build_etiqueta_dgt() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos de tu vehículo</h2>
        <div class="form-row">
          <div>
            <label for="dComb">Combustible / Tecnología</label>
            <select id="dComb" onchange="calc()">
              <option value="elec">100% Eléctrico (BEV) / Hidrógeno</option>
              <option value="phev40">Híbrido enchufable (PHEV ≥ 40 km autonomía)</option>
              <option value="eco">Híbrido no enchufable (HEV) / Gas (GLP / GNC)</option>
              <option value="gasolina" selected>Gasolina</option>
              <option value="diesel">Diésel</option>
            </select>
          </div>
          <div><label for="dAnio">Año de primera matriculación</label><input type="number" id="dAnio" value="2012" min="1985" max="2026" oninput="calc()"></div>
        </div>
        <div class="note-box">Criterio oficial DGT por normativa Euro: Gasolina (Euro 3 desde 2001 = B; Euro 4/5/6 desde 2006 = C) · Diésel (Euro 4/5 desde 2006 = B; Euro 6 desde sept. 2015 / 2016 = C).</div>
      </section>
      <section class="card">
        <h2>Tu distintivo DGT y acceso ZBE 2026</h2>
        <div class="kpi-grid">
          <div class="kpi highlight" id="boxTag"><div class="kpi-lbl">Etiqueta Ambiental DGT</div><div class="kpi-val" id="kTag">-</div></div>
          <div class="kpi" id="boxMulta"><div class="kpi-lbl">Riesgo multa ZBE (200 €)</div><div class="kpi-val" id="kRiesgo">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Madrid ZBE / Distrito Centro</td><td id="zMad">-</td></tr>
          <tr><td>Barcelona (ZBE Rondes)</td><td id="zBcn">-</td></tr>
          <tr><td>Valencia / Sevilla / Málaga / Bilbao</td><td id="zRest">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Vas a comprar o transferir un coche usado?</h3>
          <p>Calcula cuánto cuesta el cambio de nombre en tu comunidad o mira vehículos de subasta oficial.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-transferencia-coche">Calculadora Transferencia Coche →</a>
            <a class="btn-ghost" href="/contrato-compraventa-coche">Contrato Compraventa Coche</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    function calc(){
      const c=document.getElementById('dComb').value;
      const y=+document.getElementById('dAnio').value||2012;
      let tag='SIN ETIQUETA (A)', cls='red', riesgo='🔴 ALTO (Restringido)', mad='❌ Prohibido (salvo empadronados/excepciones)', bcn='❌ Prohibido L-V 7h–20h', rest='❌ Restricciones activas ZBE';
      if(c==='elec'||c==='phev40'){
        tag='🔵 ETIQUETA 0 EMISIONES'; cls='green'; riesgo='🟢 NULO (Acceso libre)'; mad='✅ Libre acceso y aparcamiento SER gratis'; bcn='✅ Libre acceso 24/7'; rest='✅ Libre acceso en todas las ZBE';
      }else if(c==='eco'){
        tag='🟢🔵 ETIQUETA ECO'; cls='green'; riesgo='🟢 NULO (Acceso libre)'; mad='✅ Libre acceso + bonificación SER'; bcn='✅ Libre acceso 24/7'; rest='✅ Libre acceso en todas las ZBE';
      }else if((c==='gasolina'&&y>=2006)||(c==='diesel'&&y>=2015)){
        tag='🟢 ETIQUETA C'; cls='green'; riesgo='🟢 BAJO'; mad='✅ Acceso libre (en Distrito Centro requiere parking)'; bcn='✅ Libre acceso'; rest='✅ Libre acceso en ZBE actuales';
      }else if((c==='gasolina'&&y>=2001)||(c==='diesel'&&y>=2006)){
        tag='🟡 ETIQUETA B'; cls='amber'; riesgo='🟡 MEDIO (Ojo ZBE 2026–2028)'; mad='⚠️ Acceso ZBE general; Distrito Centro solo parking'; bcn='⚠️ Restricciones en episodios / calendario 2026+'; rest='⚠️ Restricciones progresivas en varias ciudades (ej. Bilbao)';
      }
      document.getElementById('kTag').textContent=tag;
      document.getElementById('kRiesgo').textContent=riesgo;
      document.getElementById('boxMulta').className='kpi '+cls;
      document.getElementById('zMad').textContent=mad;
      document.getElementById('zBcn').textContent=bcn;
      document.getElementById('zRest').textContent=rest;
    }
    calc();
    """
    return _wrap_page(
        "comprobador-etiqueta-dgt-zbe",
        "Comprobador de Etiqueta DGT y Restricciones ZBE 2026 (Madrid, Barcelona, Valencia, Bilbao) | RadarAlertas",
        "Comprueba gratis qué etiqueta ambiental de la DGT corresponde a tu coche (0, ECO, C, B o Sin Etiqueta) y en qué Zonas de Bajas Emisiones (ZBE) puedes circular en 2026 sin multa de 200 €.",
        "DGT Y ZBE ESPAÑA 2026",
        "Comprobador de Etiqueta DGT y Zonas de Bajas Emisiones (ZBE 2026)",
        "Introduce el combustible y el año de matriculación para saber qué distintivo ambiental DGT te corresponde y dónde puedes circular sin multa.",
        body, js,
        [
            ("¿Cuál es la multa por entrar en una ZBE sin etiqueta permitida?", "Acceder indebidamente a una Zona de Bajas Emisiones es infracción grave de tráfico sancionada con 200 € (100 € por pronto pago), sin retirada de puntos."),
            ("¿Pueden entrar los coches con etiqueta B en 2026?", "Depende de la ordenanza de cada ayuntamiento: en Madrid Centro deben aparcar en parking público, y ciudades como Bilbao o Cataluña ya aplican restricciones progresivas a la etiqueta B."),
        ],
    )


def _build_dias_habiles() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Configura tu plazo oficial</h2>
        <div class="form-row">
          <div><label for="dInicio">Fecha de notificación / inicio</label><input type="date" id="dInicio" value="2026-12-22" onchange="calc()"></div>
          <div><label for="dDias">Número de días hábiles</label><input type="number" id="dDias" value="20" min="1" max="365" oninput="calc()"></div>
        </div>
        <div class="form-row">
          <div>
            <label for="dVia">Tipo de plazo</label>
            <select id="dVia" onchange="calc()">
              <option value="judicial">Judicial (excluye sábados, domingos, festivos nacionales y agosto)</option>
              <option value="admin">Administrativo / Tributario (excluye sábados, domingos y festivos nacionales)</option>
            </select>
          </div>
          <div>
            <label>Atajos frecuentes</label>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button type="button" onclick="preset(20,'judicial')" style="padding:7px 10px;border-radius:8px;border:1px solid #CBD5E1;background:#F1F5F9;font-weight:700;font-size:0.78rem;cursor:pointer;">20d BOE LO 1/2025</button>
              <button type="button" onclick="preset(30,'admin')" style="padding:7px 10px;border-radius:8px;border:1px solid #CBD5E1;background:#F1F5F9;font-weight:700;font-size:0.78rem;cursor:pointer;">30d ITP Mod.600</button>
              <button type="button" onclick="preset(40,'judicial')" style="padding:7px 10px;border-radius:8px;border:1px solid #CBD5E1;background:#F1F5F9;font-weight:700;font-size:0.78rem;cursor:pointer;">40d BOE Pre-2025</button>
            </div>
          </div>
        </div>
        <div class="note-box">Incluye festivos nacionales de España 2026–2027. Recuerda sumar posibles festivos autonómicos o locales de tu municipio si el último día cae en festivo local.</div>
      </section>
      <section class="card">
        <h2>Fecha límite de vencimiento</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Último día de plazo</div><div class="kpi-val" id="kFin">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Días naturales totales</div><div class="kpi-val" id="kNat">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Día de la semana del vencimiento</td><td id="bDow">-</td></tr>
          <tr><td>Sábados y domingos excluidos</td><td id="bWknd">-</td></tr>
          <tr><td>Festivos nacionales / agosto excluidos</td><td id="bFest">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Controlando plazos de subastas, oposiciones o licitaciones?</h3>
          <p>Activa alertas gratuitas en RadarAlertas para enterarte el primer día de cada convocatoria.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/">Subastas BOE →</a>
            <a class="btn-ghost" href="/empleo">Empleo Público</a>
            <a class="btn-ghost" href="/licitaciones">Licitaciones</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    const FESTIVOS=new Set([
      '2026-01-01','2026-01-06','2026-04-03','2026-05-01','2026-08-15','2026-10-12','2026-11-01','2026-12-06','2026-12-08','2026-12-25',
      '2027-01-01','2027-01-06','2027-03-26','2027-05-01','2027-08-15','2027-10-12','2027-11-01','2027-12-06','2027-12-08','2027-12-25'
    ]);
    const DIAS=['Domingo','Lunes','Martes','Miércoles','Jueves','Viernes','Sábado'];
    function preset(n,via){document.getElementById('dDias').value=n;document.getElementById('dVia').value=via;calc();}
    function iso(d){return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');}
    function calc(){
      const raw=document.getElementById('dInicio').value;
      const target=Math.max(1,Math.min(365,+document.getElementById('dDias').value||20));
      const via=document.getElementById('dVia').value;
      if(!raw)return;
      const start=new Date(raw+'T12:00:00');
      let cur=new Date(start);
      let hab=0, wknd=0, fest=0, nat=0;
      while(hab<target && nat<1000){
        cur.setDate(cur.getDate()+1);
        nat++;
        const dw=cur.getDay();
        const isWk=(dw===0||dw===6);
        const isFest=FESTIVOS.has(iso(cur))||(via==='judicial'&&cur.getMonth()===7);
        if(isWk){wknd++;}
        else if(isFest){fest++;}
        else{hab++;}
      }
      document.getElementById('kFin').textContent=cur.toLocaleDateString('es-ES',{day:'2-digit',month:'2-digit',year:'numeric'});
      document.getElementById('kNat').textContent=nat+' días';
      document.getElementById('bDow').textContent=DIAS[cur.getDay()];
      document.getElementById('bWknd').textContent=wknd+' días';
      document.getElementById('bFest').textContent=fest+' días';
    }
    calc();
    """
    return _wrap_page(
        "calculadora-dias-habiles",
        "Calculadora de Días Hábiles España 2026–2027 (Judiciales y Administrativos) | RadarAlertas",
        "Calcula exactamente cuándo vence un plazo de 20, 30 o 40 días hábiles en España (subastas BOE LO 1/2025, liquidación ITP Modelo 600, oposiciones y licitaciones).",
        "PLAZOS OFICIALES · ESPAÑA 2026",
        "Calculadora de Días Hábiles en España (Judiciales y Administrativos)",
        "Calcula la fecha exacta de vencimiento de tus plazos oficiales excluyendo sábados, domingos, festivos nacionales y el mes de agosto en vía judicial.",
        body, js,
        [
            ("¿Cuándo empieza a contar un plazo en días hábiles?", "Según la Ley 39/2015 y la LEC, el cómputo comienza a partir del día siguiente al de la notificación o publicación oficial."),
            ("¿Agosto es inhábil en subastas judiciales y juzgados?", "Sí, en la jurisdicción civil ordinaria (art. 130 LEC) el mes de agosto es inhábil a efectos de plazos procesales, mientras que en vía administrativa/tributaria (Hacienda/ITP) agosto sí es hábil."),
        ],
    )


def _build_sueldo_neto() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Datos de tu nómina en España (2026)</h2>
        <div class="form-row">
          <div><label for="sBruto">Salario bruto anual (€)</label><input type="number" id="sBruto" value="30000" step="1000" oninput="calc()"></div>
          <div>
            <label for="sPagas">Número de pagas</label>
            <select id="sPagas" onchange="calc()">
              <option value="12" selected>12 pagas (prorrateadas)</option>
              <option value="14">14 pagas (12 + 2 extras)</option>
            </select>
          </div>
        </div>
        <div class="form-row">
          <div>
            <label for="sSit">Situación personal / hijos</label>
            <select id="sSit" onchange="calc()">
              <option value="0" selected>Soltero/a sin hijos</option>
              <option value="1">Con 1 hijo a cargo</option>
              <option value="2">Con 2 o más hijos a cargo</option>
            </select>
          </div>
          <div>
            <label for="sCont">Tipo de contrato</label>
            <select id="sCont" onchange="calc()">
              <option value="indef" selected>Indefinido (SS trabajador 6,48%)</option>
              <option value="temp">Temporal (SS trabajador 6,53%)</option>
            </select>
          </div>
        </div>
        <div class="note-box">Incluye cotización a la Seguridad Social (Contingencias Comunes + Desempleo + FP + MEI 2026) y escala general del IRPF orientativa con mínimo personal y familiar.</div>
      </section>
      <section class="card">
        <h2>Tu salario neto y capacidad de hipoteca</h2>
        <div class="kpi-grid">
          <div class="kpi highlight"><div class="kpi-lbl">Sueldo neto mensual</div><div class="kpi-val" id="kMes">-</div></div>
          <div class="kpi green"><div class="kpi-lbl">Sueldo neto anual</div><div class="kpi-val" id="kAnio">-</div></div>
          <div class="kpi amber"><div class="kpi-lbl">Retención IRPF efectiva</div><div class="kpi-val" id="kIrpf">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Cuota hipoteca máx. (35%)</div><div class="kpi-val" id="kHipo">-</div></div>
        </div>
        <table class="breakdown">
          <tr><td>Cotización Seguridad Social anual (tope base máx.)</td><td id="bSs">-</td></tr>
          <tr><td>IRPF anual estimado</td><td id="bIrpf">-</td></tr>
          <tr class="total"><td>Total retenciones anuales</td><td id="bTot">-</td></tr>
        </table>
        <div class="cta-banner">
          <h3>¿Quieres saber qué vivienda puedes comprar con tu sueldo?</h3>
          <p>Simula tu hipoteca exacta o consulta oposiciones públicas abiertas hoy si buscas mejorar salario y estabilidad.</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/calculadora-hipoteca">Simular mi Hipoteca →</a>
            <a class="btn-ghost" href="/empleo">Ver Empleo Público BOE</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    const TRAMOS=[[12450,0.19],[20200,0.24],[35200,0.30],[60000,0.37],[300000,0.45],[1e12,0.47]];
    function cuotaIrpf(b){let p=0,t=0;for(const [l,r] of TRAMOS){if(b>p){t+=(Math.min(b,l)-p)*r;p=l;}}return t;}
    function fmt(n){return Math.round(n).toLocaleString('es-ES')+' €';}
    function calc(){
      const bruto=Math.max(0,+document.getElementById('sBruto').value||0);
      const pagas=+document.getElementById('sPagas').value||12;
      const hijos=+document.getElementById('sSit').value||0;
      const ssPct=document.getElementById('sCont').value==='temp'?0.0653:0.0648;
      const baseSs=Math.min(bruto,58914);
      const ss=baseSs*ssPct;
      const gastosDed=2000;
      const baseLiq=Math.max(0,bruto-ss-gastosDed);
      const minPers=5550+(hijos===1?2400:(hijos>=2?5100:0));
      const irpf=Math.max(0,cuotaIrpf(baseLiq)-cuotaIrpf(minPers));
      const netoA=Math.max(0,bruto-ss-irpf);
      const netoM=netoA/pagas;
      const irpfPct=bruto>0?(irpf/bruto)*100:0;
      const cuotaMax=(netoA/12)*0.35;
      document.getElementById('kMes').textContent=fmt(netoM)+'/mes';
      document.getElementById('kAnio').textContent=fmt(netoA);
      document.getElementById('kIrpf').textContent=irpfPct.toFixed(1)+'%';
      document.getElementById('kHipo').textContent=fmt(cuotaMax)+'/mes';
      document.getElementById('bSs').textContent='-'+fmt(ss);
      document.getElementById('bIrpf').textContent='-'+fmt(irpf);
      document.getElementById('bTot').textContent='-'+fmt(ss+irpf);
    }
    calc();
    """
    return _wrap_page(
        "calculadora-sueldo-neto",
        "Calculadora de Sueldo Neto 2026 en España (IRPF y Seguridad Social) | RadarAlertas",
        "Calcula gratis tu sueldo neto mensual y anual en España en 2026 (12 o 14 pagas), retención de IRPF, Seguridad Social y la cuota máxima de hipoteca que te aprobaría un banco.",
        "NÓMINA E IRPF 2026",
        "Calculadora de Sueldo Neto e IRPF en España (2026)",
        "Introduce tu salario bruto anual y descubre al instante cuánto te llega limpio cada mes, tu IRPF real y qué hipoteca te puedes permitir.",
        body, js,
        [
            ("¿Qué cotización a la Seguridad Social paga el trabajador en 2026?", "En un contrato indefinido el trabajador cotiza aproximadamente un 6,48% sobre su base (contingencias comunes 4,70%, desempleo 1,55%, formación profesional 0,10% y MEI 0,13%)."),
            ("¿Cobra más dinero anual quien tiene 14 pagas o 12 pagas?", "El salario neto anual es exactamente el mismo: en 12 pagas las dos extras van prorrateadas cada mes, mientras que en 14 pagas cobras algo menos al mes y dos pagas dobles en verano y Navidad."),
        ],
    )


def _build_test_riesgo_subasta() -> str:
    body = """
    <div class="grid-main">
      <section class="card">
        <h2>Responde estas 7 comprobaciones clave</h2>
        <div style="display:flex;flex-direction:column;gap:12px;">
          <div>
            <label for="q1">1. ¿Has comprobado la Certificación de Cargas / Nota Simple actualizada?</label>
            <select id="q1" onchange="evalTest()"><option value="0">Sí, sin cargas anteriores o ya descontadas</option><option value="25">Aún no la he revisado (solo miré el anuncio)</option><option value="30">Tiene hipoteca/embargo anterior que no sé cuánto debe</option></select>
          </div>
          <div>
            <label for="q2">2. ¿Cuál es la situación posesoria del inmueble?</label>
            <select id="q2" onchange="evalTest()"><option value="0">Libre / desocupada</option><option value="15">Ocupada por el propietario ejecutado</option><option value="25">Con inquilino con contrato anterior o sin información</option><option value="20">Ocupantes sin título (okupas)</option></select>
          </div>
          <div>
            <label for="q3">3. ¿Sabes si aplica la nueva ley LO 1/2025 (depósito 20% + puja secreta)?</label>
            <select id="q3" onchange="evalTest()"><option value="0">Sí, tengo el régimen y depósito verificados</option><option value="10">No estoy seguro de si es 5% o 20%</option></select>
          </div>
          <div>
            <label for="q4">4. ¿Dispones de liquidez propia (sin depender de hipoteca rápida)?</label>
            <select id="q4" onchange="evalTest()"><option value="0">Sí, tengo el 100% del capital disponible</option><option value="20">Necesito pedir hipoteca en 20–40 días tras ganar</option></select>
          </div>
          <div>
            <label for="q5">5. ¿Has comprobado el Valor de Referencia Catastral (VRC) para el ITP?</label>
            <select id="q5" onchange="evalTest()"><option value="0">Sí, calculé el ITP sobre el mayor entre puja y VRC</option><option value="10">No, calculé el ITP solo sobre mi puja</option></select>
          </div>
          <div>
            <label for="q6">6. ¿Has incluido 4 años de IBI + 4 años de Comunidad + reforma integral?</label>
            <select id="q6" onchange="evalTest()"><option value="0">Sí, todo metido en mi puja máxima</option><option value="10">Todavía no lo he sumado</option></select>
          </div>
          <div>
            <label for="q7">7. ¿Has visitado el exterior del edificio / hablado con vecinos o administrador?</label>
            <select id="q7" onchange="evalTest()"><option value="0">Sí, comprobado in situ</option><option value="5">No, solo visto por internet</option></select>
          </div>
        </div>
      </section>
      <section class="card">
        <h2>Diagnóstico de riesgo antes de pujar</h2>
        <div class="kpi-grid">
          <div class="kpi highlight" id="boxSem"><div class="kpi-lbl">Semáforo de riesgo</div><div class="kpi-val" id="kSem">-</div></div>
          <div class="kpi"><div class="kpi-lbl">Índice de riesgo</div><div class="kpi-val" id="kPts">-</div></div>
        </div>
        <div class="note-box" id="kRec"></div>
        <div class="cta-banner">
          <h3>¿Quieres auditar tu expediente real del BOE en 10 segundos?</h3>
          <p>Introduce tu código SUB-... en nuestro auditor en vivo o reclama 1 año de Plan PRO 100% gratis (ronda limitada de 45 plazas sin tarjeta).</p>
          <div class="cta-actions">
            <a class="btn-primary" href="/analizar">Auditar expediente BOE →</a>
            <a class="btn-ghost" href="/#planes">Reclamar 1 año PRO gratis</a>
          </div>
        </div>
      </section>
    </div>
    """
    js = """
    function evalTest(){
      let pts=0;
      for(let i=1;i<=7;i++){pts+=(+document.getElementById('q'+i).value||0);}
      pts=Math.min(100,pts);
      let sem='🟢 RIESGO BAJO', cls='green', rec='Vas muy bien preparado: tienes los puntos críticos controlados (cargas, liquidez, VRC y posesión). Verifica tu puja máxima en la calculadora BOE y revisa cierres recientes de tu provincia antes de pujar.';
      if(pts>=55){
        sem='🔴 RIESGO ALTO (NO PUJES AÚN)'; cls='red';
        rec='¡Para antes de consignar el depósito! Te faltan comprobaciones críticas (cargas anteriores, financiación o posesión) que pueden hacerte perder el depósito o asumir deudas ocultas. Revisa el expediente en nuestro Auditor BOE y el Curso Gratis.';
      }else if(pts>=25){
        sem='🟡 RIESGO MEDIO (REVISAR)'; cls='amber';
        rec='Tienes buena base, pero aún quedan 1 o 2 flecos importantes (como VRC, IBI/comunidad o estado posesorio) que conviene cerrar antes de pulsar el botón de puja.';
      }
      document.getElementById('kSem').textContent=sem;
      document.getElementById('kPts').textContent=pts+' / 100';
      document.getElementById('boxSem').className='kpi '+cls;
      document.getElementById('kRec').textContent=rec;
    }
    evalTest();
    """
    return _wrap_page(
        "test-riesgo-subasta",
        "Test de Riesgo de Subasta BOE en 30 Segundos (Checklist Gratis 2026) | RadarAlertas",
        "Comprueba gratis en 30 segundos si es seguro pujar por un piso en subasta judicial del BOE: cargas anteriores, ocupación, LO 1/2025, VRC y liquidez.",
        "CHECKLIST INTERACTIVO · BOE",
        "Test en 30 segundos: ¿Es segura esta subasta del BOE?",
        "Responde 7 preguntas clave antes de consignar el depósito del 5% o 20% y obtén tu semáforo de riesgo al instante.",
        body, js,
        [
            ("¿Qué pasa si gano una subasta y luego no puedo pagar el resto?", "Se produce la quiebra de la subasta (art. 653 LEC) y pierdes íntegramente el depósito consignado (5% o 20% bajo la LO 1/2025)."),
            ("¿Puedo ver el piso por dentro antes de pujar?", "En la gran mayoría de subastas judiciales no se puede visitar el interior; por eso es fundamental comprobar cargas, Catastro, IBI, comunidad y estado posesorio antes de pujar."),
        ],
    )


def generar_herramientas_utiles() -> int:
    pages = {
        "contrato-compraventa-coche": _build_contrato_coche(),
        "contrato-arras-vivienda": _build_contrato_arras(),
        "escrito-juzgado-subasta-boe": _build_escrito_subasta(),
        "comprobador-etiqueta-dgt-zbe": _build_etiqueta_dgt(),
        "calculadora-dias-habiles": _build_dias_habiles(),
        "calculadora-sueldo-neto": _build_sueldo_neto(),
        "test-riesgo-subasta": _build_test_riesgo_subasta(),
    }
    for slug, content in pages.items():
        d = DOCS_DIR / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(content, encoding="utf-8")
    print(f"Generadas {len(pages)} herramientas estrella SEO en {DOCS_DIR}")
    return len(pages)


if __name__ == "__main__":
    generar_herramientas_utiles()
