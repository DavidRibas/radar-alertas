"""
Motor AVM Propio (0 €), Índice de Riesgo Posesorio (Art. 675 LEC) y Ficha Técnico-Fiscal Vehículos
==================================================================================================
Completa los bloques 1.3 (AVM orientativo), 1.4 (Coste financiero y plazo de desalojo Art. 675)
y 2.5 (Ficha técnico-fiscal automática de vehículos por matrícula española) sin APIs de pago.
"""
import re
from typing import Dict, Optional

# Precio medio orientativo €/m² vivienda usada por provincia (referencia estadística Registradores/MITMA 2025-2026)
EUR_M2_PROVINCIA = {
    "madrid": 3850, "barcelona": 3450, "baleares": 4200, "guipuzcoa": 3650, "vizcaya": 2950,
    "malaga": 3350, "alava": 2550, "girona": 2550, "alicante": 2250, "tenerife": 2450,
    "las-palmas": 2350, "valencia": 2150, "navarra": 2100, "sevilla": 1950, "cadiz": 1950,
    "tarragona": 1850, "cantabria": 1900, "granada": 1750, "zaragoza": 1750, "pontevedra": 1750,
    "a-coruna": 1700, "asturias": 1550, "valladolid": 1650, "salamanca": 1650, "huelva": 1450,
    "almeria": 1450, "cordoba": 1450, "murcia": 1400, "castellon": 1400, "lleida": 1350,
    "la-rioja": 1450, "burgos": 1550, "segovia": 1500, "huesca": 1450, "toledo": 1250,
    "guadalajara": 1400, "albacete": 1300, "leon": 1250, "badajoz": 1150, "caceres": 1150,
    "lugo": 1150, "ourense": 1200, "palencia": 1200, "avila": 1150, "zamora": 1100,
    "soria": 1200, "teruel": 1100, "cuenca": 1050, "ciudad-real": 950, "jaen": 1000,
    "ceuta": 1850, "melilla": 1750, "nacional": 2050,
}

# Provincias con mayor congestión media en juzgados de primera instancia (meses extra estimados)
PROVINCIAS_CONGESTION_ALTA = {"madrid", "barcelona", "malaga", "valencia", "alicante", "sevilla", "baleares", "las-palmas"}

# Mapa de primera letra de matrícula española moderna (formato 0000 BBB) -> año aproximado
_MATRICULA_LETRA_ANIO = [
    ("B", 2000), ("C", 2002), ("D", 2004), ("F", 2006), ("G", 2008),
    ("H", 2010), ("J", 2014), ("K", 2017), ("L", 2019), ("M", 2022), ("N", 2025),
]


def estimar_avm_inmueble(
    provincia: str = "nacional",
    subtipo: str = "vivienda",
    superficie_m2: Optional[float] = None,
    anio_construccion: Optional[int] = None,
    tasacion_boe: float = 0.0,
) -> Dict:
    """
    Estima un rango orientativo de valor de mercado (AVM 0 €) cruzando €/m² medio provincial,
    superficie oficial del Catastro, antigüedad y tasación BOE.
    """
    prov = (provincia or "nacional").strip().lower()
    sub = (subtipo or "vivienda").strip().lower()
    base_m2 = float(EUR_M2_PROVINCIA.get(prov, EUR_M2_PROVINCIA["nacional"]))

    # Factor por tipología
    factor_sub = {
        "vivienda": 1.0,
        "local": 0.78,
        "oficina": 0.85,
        "nave": 0.42,
        "garaje": 0.65,
        "trastero": 0.45,
        "terreno": 0.25,
    }.get(sub, 0.90)

    # Ajuste por antigüedad catastral
    factor_edad = 1.0
    if anio_construccion:
        if anio_construccion >= 2015:
            factor_edad = 1.12
        elif anio_construccion >= 2000:
            factor_edad = 1.03
        elif anio_construccion < 1975:
            factor_edad = 0.88

    eur_m2_ajustado = round(base_m2 * factor_sub * factor_edad)
    sup = float(superficie_m2) if (superficie_m2 and float(superficie_m2) > 0) else None

    if sup and sup >= 8:
        valor_cat_m2 = sup * eur_m2_ajustado
        if tasacion_boe > 0:
            # Media ponderada 65% Catastro €/m² + 35% Tasación BOE para evitar outliers extremos
            central = round(valor_cat_m2 * 0.65 + tasacion_boe * 0.35, -2)
            fuente = f"Catastro ({round(sup)} m² × {eur_m2_ajustado:,} €/m²) + Tasación BOE".replace(",", ".")
            confianza = "MEDIA-ALTA"
        else:
            central = round(valor_cat_m2, -2)
            fuente = f"Catastro ({round(sup)} m² × {eur_m2_ajustado:,} €/m²)".replace(",", ".")
            confianza = "MEDIA"
    elif tasacion_boe > 0:
        central = round(tasacion_boe, -2)
        fuente = "Referencia tasación BOE (sin m² catastrales)"
        confianza = "BAJA"
    else:
        return {"disponible": False}

    return {
        "disponible": True,
        "valorMin": round(central * 0.88),
        "valorCentral": round(central),
        "valorMax": round(central * 1.12),
        "eurM2Ref": eur_m2_ajustado,
        "confianza": confianza,
        "fuente": fuente,
    }


def calcular_riesgo_posesorio(
    situacion_posesoria: str = "",
    vivienda_habitual: str = "",
    provincia: str = "nacional",
    valor_inversion: float = 0.0,
) -> Dict:
    """
    Calcula el Índice de Riesgo Posesorio (Art. 675 LEC), plazo estimado de entrega de llaves
    en meses y coste financiero/legal de espera.
    """
    sit = (situacion_posesoria or "").lower()
    vh = (vivienda_habitual or "").lower() in ("sí", "si", "yes", "true")
    extra_juzgado = 2 if (provincia or "").lower() in PROVINCIAS_CONGESTION_ALTA else 0

    if any(k in sit for k in ("libre", "desocupad", "vacía", "vacia")):
        nivel = "BAJO"
        meses_min, meses_max = 1, 3
        coste_legal = 450
        resumen = "Inmueble libre/desocupado: toma de posesión rápida tras Decreto de Adjudicación."
    elif any(k in sit for k in ("arrendam", "arrendad", "inquilino", "alquiler")):
        nivel = "ALTO"
        meses_min, meses_max = 12 + extra_juzgado, 24 + extra_juzgado
        coste_legal = 2400
        resumen = "Arrendamiento previo detectado: revisar fecha de contrato e inscripción registral (LAU / Art. 661 LEC)."
    elif "okupa" in sit or ("ocupad" in sit and "ejecutad" not in sit):
        nivel = "ALTO"
        meses_min, meses_max = 10 + extra_juzgado, 20 + extra_juzgado
        coste_legal = 2600
        resumen = "Ocupación por terceros: requiere incidente posesorio Art. 675 LEC y posible vulnerabilidad social."
    elif "ejecutad" in sit or "demandad" in sit:
        nivel = "MEDIO"
        meses_min, meses_max = 6 + extra_juzgado, 12 + extra_juzgado
        coste_legal = 1500
        resumen = "Ocupada por el ejecutado: lanzamiento ordinario en el mismo procedimiento (Art. 675 LEC)."
    else:
        nivel = "MEDIO"
        meses_min, meses_max = 4 + extra_juzgado, 10 + extra_juzgado
        coste_legal = 1200
        resumen = "Situación posesoria no detallada en edicto: visitar fachada y consultar en el Juzgado antes de pujar."

    if vh and nivel != "BAJO":
        meses_max += 3

    meses_medio = round((meses_min + meses_max) / 2.0)
    # Coste financiero de capital inmovilizado (5% anual) + gastos corrientes (90 €/mes)
    inv = max(0.0, float(valor_inversion or 0.0))
    coste_capital = round(inv * 0.05 * (meses_medio / 12.0))
    coste_suministros = meses_medio * 90
    coste_total_espera = round(coste_legal + coste_capital + coste_suministros)

    return {
        "nivel": nivel,
        "mesesMin": meses_min,
        "mesesMax": meses_max,
        "mesesMedio": meses_medio,
        "costeLegalEst": coste_legal,
        "costeCapitalEst": coste_capital,
        "costeTotalEsperaEst": coste_total_espera,
        "resumen": resumen,
    }


def estimar_anio_por_matricula(matricula: str) -> Optional[int]:
    """Estima el año de matriculación en España a partir del formato moderno 0000 BBB."""
    m = re.search(r"\b\d{4}[\s\-]?([B-DF-HJ-NP-TV-Z]{3})\b", str(matricula or "").upper())
    if not m:
        return None
    primera = m.group(1)[0]
    for letra, anio in _MATRICULA_LETRA_ANIO:
        if primera == letra:
            return anio
    return None


def enriquecer_vehiculo_fiscal_tecnico(item: Dict) -> Dict:
    """
    Calcula la ficha técnico-fiscal automática de un vehículo en subasta BOE:
      - Año estimado desde matrícula española
      - ITP vehículos (4% base / 5% media CCAA) + Tasa DGT (55,70 €) + ITV/grúa orientativa
      - Enlace directo al Informe Oficial DGT (8,67 €)
    """
    dos = item.get("dossier") or {}
    mat = str(dos.get("matricula") or "")
    salida = float(dos.get("salidaNum") or 0)
    tas = float(dos.get("tasacionNum") or 0)
    base_itp = salida if salida > 0 else tas * 0.5
    itp_est = round(base_itp * 0.05)
    tasa_dgt = 56
    itv_grua = 250
    anio_mat = estimar_anio_por_matricula(mat)

    ficha = {
        "anioEstimadoMatricula": anio_mat,
        "itpVehiculoEst": itp_est,
        "tasaTransferenciaDgt": tasa_dgt,
        "cancelacionPrecintosDgt": 0,
        "itvGruaEst": itv_grua,
        "costeTransferenciaTotal": itp_est + tasa_dgt + itv_grua,
        "urlInformeDgt": "https://sede.dgt.gob.es/es/vehiculos/informacion-de-vehiculos/informe-de-un-vehiculo/",
    }
    if isinstance(item.get("dossier"), dict):
        item["dossier"]["fichaVehiculoFiscal"] = ficha
    return ficha


def enriquecer_catalogo_avm_y_posesion(items: list) -> Dict:
    """Inyecta AVM orientativo + Riesgo Posesorio en inmuebles y Ficha Técnico-Fiscal en vehículos."""
    n_inm = 0
    n_veh = 0
    for it in items:
        dos = it.get("dossier")
        if not isinstance(dos, dict):
            continue
        if it.get("tipo") == "inmueble":
            cat = dos.get("catastro") or {}
            dos["avmEst"] = estimar_avm_inmueble(
                provincia=str(it.get("provincia") or "nacional"),
                subtipo=str(dos.get("subtipo") or it.get("subtipo") or "vivienda"),
                superficie_m2=cat.get("superficieM2"),
                anio_construccion=cat.get("anioConstruccion"),
                tasacion_boe=float(dos.get("tasacionNum") or 0),
            )
            dos["riesgoPosesorioEst"] = calcular_riesgo_posesorio(
                situacion_posesoria=str(dos.get("situacionPosesoria") or ""),
                vivienda_habitual=str(dos.get("viviendaHabitual") or ""),
                provincia=str(it.get("provincia") or "nacional"),
                valor_inversion=float(dos.get("salidaNum") or dos.get("tasacionNum") or 0),
            )
            n_inm += 1
        elif it.get("tipo") == "vehiculo":
            enriquecer_vehiculo_fiscal_tecnico(it)
            n_veh += 1
    return {"inmuebles_avm_posesion": n_inm, "vehiculos_fiscal": n_veh}
