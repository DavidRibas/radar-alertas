"""
Detector Determinista de Régimen Legal de Subastas BOE (LO 1/2025 vs Pre-2025 vs AEAT vs Notarial)
==================================================================================================
A partir del 3 de abril de 2025 (entrada en vigor de la LO 1/2025 de eficiencia del Servicio
Público de Justicia), las nuevas ejecuciones judiciales de inmuebles cambian radicalmente:
  - Depósito obligatorio: 20% del valor de subasta (antes 5%); muebles/vehículos: 10% (antes 5%).
  - Pujas secretas durante todo el plazo (no se ve la puja más alta vigente).
  - Sin prórroga automática de última hora (cierre improrrogable).
  - Plazo para pagar el remate: 20 días hábiles (antes 40 días).

Sin embargo, las ejecuciones incoadas antes del 03/04/2025 siguen publicándose bajo el régimen
anterior (5%, puja pública, prórroga hasta 24h, 40 días). Este módulo clasifica cada expediente
de forma determinista para evitar errores graves de liquidez y estrategia de puja.
"""
import re
from typing import Dict, List, Optional


_REGEX_LO_1_2025 = re.compile(
    r"LO\s*1/2025|Ley\s+Org[aá]nica\s+1/2025|car[aá]cter\s+secreto|"
    r"pujas\s+(?:son|han\s+sido|ser[aá]n)\s+secretas|"
    r"no\s+se\s+informar[aá].{0,45}pujas|"
    r"no\s+(?:existe|ha\s+existido)\s+posibilidad\s+de\s+pr[oó]rroga|"
    r"plazo\s+improrrogable",
    re.IGNORECASE | re.DOTALL,
)

_REGEX_PRE_2025 = re.compile(
    r"puja\s+m[aá]s\s+alta\s+realizada\s+(?:es|ha\s+sido)\s+p[uú]blica|"
    r"pr[oó]rroga\s+hasta\s+un\s+m[aá]ximo\s+de\s+24\s+horas",
    re.IGNORECASE | re.DOTALL,
)


def _construir_resultado(
    codigo: str,
    etiqueta: str,
    etiqueta_corta: str,
    puja_secreta: Optional[bool],
    deposito_pct: Optional[int],
    dias_pago_remate: Optional[int],
    prorrogable: Optional[bool],
    confianza: str,
    resumen_reglas: str,
    motivo: str,
) -> Dict:
    return {
        "codigo": codigo,
        "etiqueta": etiqueta,
        "etiquetaCorta": etiqueta_corta,
        "pujaSecreta": puja_secreta,
        "depositoPct": deposito_pct,
        "diasPagoRemate": dias_pago_remate,
        "prorrogable": prorrogable,
        "confianza": confianza,
        "resumenReglas": resumen_reglas,
        "motivo": motivo,
    }


def detectar_regimen_legal(
    id_subasta: str = "",
    tipo: str = "inmueble",
    valor_subasta: float = 0.0,
    deposito_num: float = 0.0,
    tipo_subasta: str = "",
    texto_condiciones: str = "",
    fecha_inicio_iso: str = "",
) -> Dict:
    """
    Clasifica deterministamente el régimen legal de una subasta BOE siguiendo la prioridad
    definida en architecture-v2.md §3.3.
    """
    sid = str(id_subasta or "").strip().upper()
    tipo_norm = "vehiculo" if str(tipo or "").strip().lower() in ("vehiculo", "vehículo", "mueble") else "inmueble"
    tipo_sub_low = str(tipo_subasta or "").strip().lower()
    txt = str(texto_condiciones or "")
    val = float(valor_subasta or 0.0)
    dep = float(deposito_num or 0.0)
    ratio_dep = (dep / val) if (val > 0 and dep > 0) else 0.0

    # 1. Subasta Administrativa de la Agencia Tributaria (AEAT)
    if sid.startswith("SUB-AT-") or "agencia tributaria" in tipo_sub_low:
        return _construir_resultado(
            codigo="ADMINISTRATIVA_AEAT",
            etiqueta="Subasta AEAT · 5% Pública (RGR)",
            etiqueta_corta="AEAT · 5% Pública",
            puja_secreta=False,
            deposito_pct=5,
            dias_pago_remate=15,
            prorrogable=False,
            confianza="ALTA",
            resumen_reglas="Subasta administrativa de la Agencia Tributaria (Reglamento General de Recaudación): depósito 5%, pujas en sobre/portal y 15 días hábiles para ingreso del remate.",
            motivo="prefijo_o_tipo_aeat",
        )

    # 2. Subasta Notarial (SUB-NV-* / SUB-NE-* / SUB-NH-* / SUB-NN-*)
    if any(sid.startswith(p) for p in ("SUB-NV-", "SUB-NE-", "SUB-NH-", "SUB-NN-")) or "notarial" in tipo_sub_low:
        return _construir_resultado(
            codigo="NOTARIAL",
            etiqueta="Subasta Notarial · 5% (Ley Notariado)",
            etiqueta_corta="Notarial · 5%",
            puja_secreta=False,
            deposito_pct=5,
            dias_pago_remate=20,
            prorrogable=True,
            confianza="ALTA",
            resumen_reglas="Venta extrajudicial ante Notario (Ley del Notariado): depósito 5% y adjudicación conforme a escritura de hipoteca y art. 129 LH.",
            motivo="prefijo_o_tipo_notarial",
        )

    # 3. Subasta Judicial (SUB-JA-*, SUB-JV-*, SUB-RC-*)
    # 3a. Texto explícito del BOE / Edicto indicando régimen LO 1/2025
    if txt and _REGEX_LO_1_2025.search(txt):
        dep_pct = 10 if tipo_norm == "vehiculo" else 20
        dias_pago = 10 if tipo_norm == "vehiculo" else 20
        return _construir_resultado(
            codigo="LO_1_2025",
            etiqueta=f"Puja Secreta · {dep_pct}% (LO 1/2025)",
            etiqueta_corta=f"LO 1/2025 · {dep_pct}% Secreta",
            puja_secreta=True,
            deposito_pct=dep_pct,
            dias_pago_remate=dias_pago,
            prorrogable=False,
            confianza="ALTA",
            resumen_reglas=f"Régimen LO 1/2025: pujas secretas (no ves si compites), depósito del {dep_pct}%, cierre improrrogable y {dias_pago} días hábiles para abonar el remate.",
            motivo="texto_explicito_lo_1_2025",
        )

    # 3b. Ratio de depósito inequívoco LO 1/2025 (>=17.5% inmuebles / >=8.5% vehículos)
    if tipo_norm == "inmueble" and ratio_dep >= 0.175:
        return _construir_resultado(
            codigo="LO_1_2025",
            etiqueta="Puja Secreta · 20% (LO 1/2025)",
            etiqueta_corta="LO 1/2025 · 20% Secreta",
            puja_secreta=True,
            deposito_pct=20,
            dias_pago_remate=20,
            prorrogable=False,
            confianza="ALTA",
            resumen_reglas="Régimen LO 1/2025 detectado por depósito del 20%: pujas secretas (a ciegas), sin prórroga final y 20 días hábiles para pagar el remate.",
            motivo=f"ratio_deposito_inmueble_{ratio_dep:.3f}",
        )

    if tipo_norm == "vehiculo" and ratio_dep >= 0.085:
        return _construir_resultado(
            codigo="LO_1_2025",
            etiqueta="Puja Secreta · 10% (LO 1/2025)",
            etiqueta_corta="LO 1/2025 · 10% Secreta",
            puja_secreta=True,
            deposito_pct=10,
            dias_pago_remate=10,
            prorrogable=False,
            confianza="ALTA",
            resumen_reglas="Régimen LO 1/2025 (bienes muebles/vehículos): depósito del 10%, pujas secretas, cierre improrrogable y 10 días hábiles para pagar el remate.",
            motivo=f"ratio_deposito_vehiculo_{ratio_dep:.3f}",
        )

    # 3c. Texto explícito o ratio 5% del régimen anterior (PRE_2025)
    if (txt and _REGEX_PRE_2025.search(txt)) or (0.01 <= ratio_dep <= 0.065):
        dias_pago = 10 if tipo_norm == "vehiculo" else 40
        return _construir_resultado(
            codigo="PRE_2025",
            etiqueta="Puja Pública · 5% (Pre-2025)",
            etiqueta_corta="Pre-2025 · 5% Pública",
            puja_secreta=False,
            deposito_pct=5,
            dias_pago_remate=dias_pago,
            prorrogable=True,
            confianza="ALTA",
            resumen_reglas=f"Régimen LEC anterior a LO 1/2025: depósito del 5%, puja más alta visible en directo, prórroga automática hasta 24h y {dias_pago} días hábiles para pagar el remate.",
            motivo="texto_o_ratio_5pct_pre_2025",
        )

    # 3d. Heurística por fecha de inicio posterior al 03/04/2025 (solo si no había depósito/texto concluyente)
    fecha_clean = str(fecha_inicio_iso or "").strip()[:10]
    if fecha_clean >= "2025-04-03" and (sid.startswith("SUB-JA-") or "judicial" in tipo_sub_low):
        dep_pct = 10 if tipo_norm == "vehiculo" else 20
        dias_pago = 10 if tipo_norm == "vehiculo" else 20
        return _construir_resultado(
            codigo="LO_1_2025",
            etiqueta=f"Probable LO 1/2025 · {dep_pct}% (Verificar)",
            etiqueta_corta=f"LO 1/2025 · {dep_pct}%*",
            puja_secreta=True,
            deposito_pct=dep_pct,
            dias_pago_remate=dias_pago,
            prorrogable=False,
            confianza="MEDIA",
            resumen_reglas=f"Subasta judicial iniciada tras el 03/04/2025 sin depósito desglosado en ficha general (habitual en multi-lote): confirma en pestaña Lotes si aplica depósito del {dep_pct}% y puja secreta.",
            motivo="fecha_inicio_post_abril_2025",
        )

    # 3e. Fallback seguro
    return _construir_resultado(
        codigo="VERIFICAR_CONDICIONES",
        etiqueta="Verificar Régimen en BOE",
        etiqueta_corta="Verificar Régimen",
        puja_secreta=None,
        deposito_pct=None,
        dias_pago_remate=None,
        prorrogable=None,
        confianza="BAJA",
        resumen_reglas="No constan depósito ni aviso de régimen en la cabecera (frecuente en subastas por lotes). Revisa el anuncio BOE y la pestaña Lotes antes de consignar.",
        motivo="datos_insuficientes",
    )


def evaluar_semaforo_art670(puja: float, valor_subasta: float, es_vivienda_habitual: bool = False) -> Dict:
    """
    Evalúa el tramo legal del Art. 670 LEC según el porcentaje que representa la puja
    sobre el valor de subasta.
    """
    val = float(valor_subasta or 0.0)
    p = float(puja or 0.0)
    if val <= 0 or p <= 0:
        return {
            "nivel": "neutral",
            "pct_valor_subasta": 0.0,
            "etiqueta": "Introduce un valor de subasta válido",
            "articulo": "Art. 670 LEC",
        }
    pct = round((p / val) * 100.0, 1)
    if pct >= 70.0:
        return {
            "nivel": "ok",
            "pct_valor_subasta": pct,
            "etiqueta": f"Aprobación directa de remate ({pct:.1f}% >= 70%)",
            "articulo": "Art. 670.1 LEC",
        }
    if pct >= 50.0:
        nota_vh = " (vivienda habitual: el ejecutante puede adjudicársela al 70% o 60% según deuda)" if es_vivienda_habitual else ""
        return {
            "nivel": "warn",
            "pct_valor_subasta": pct,
            "etiqueta": f"Tramo 50%–70% ({pct:.1f}%): el ejecutado tiene 10 días para mejorar postura{nota_vh}",
            "articulo": "Art. 670.4 LEC",
        }
    return {
        "nivel": "danger",
        "pct_valor_subasta": pct,
        "etiqueta": f"Bajo 50% ({pct:.1f}%): alto riesgo de no aprobación salvo cobertura de deuda",
        "articulo": "Art. 670.4 LEC",
    }


def calcular_puja_maxima_inversa(
    modo: str = "flip",
    valor_mercado: float = 0.0,
    alquiler_mensual: float = 0.0,
    tasa_itp: float = 0.08,
    vrc: float = 0.0,
    costes_ocultos: float = 0.0,
    margen_obj: float = 0.20,
    gastos_venta: float = 0.04,
    yield_neto_obj: float = 0.07,
) -> Dict:
    """
    Despeje inverso de 2 pasos para la puja máxima rentable contemplando la no-linealidad
    fiscal de la Ley 11/2021: base_itp = max(puja, VRC).
    """
    t = max(0.0, float(tasa_itp or 0.0))
    vrc_n = max(0.0, float(vrc or 0.0))
    ocultos = max(0.0, float(costes_ocultos or 0.0))

    if modo == "alquiler":
        r = max(0.01, float(yield_neto_obj or 0.07))
        ingreso_neto_anual = max(0.0, float(alquiler_mensual or 0.0)) * 12.0 * 0.82
        presupuesto_total = ingreso_neto_anual / r
    else:
        vm = max(0.0, float(valor_mercado or 0.0))
        presupuesto_total = vm * max(0.0, 1.0 - float(margen_obj or 0.0) - float(gastos_venta or 0.0))

    # Caso A: puja <= VRC (ITP fijo = VRC * t)
    puja_a = presupuesto_total - ocultos - (vrc_n * t)
    # Caso B: puja > VRC (ITP proporcional = puja * t)
    puja_b = (presupuesto_total - ocultos) / (1.0 + t)

    if vrc_n > 0 and puja_a <= vrc_n:
        puja_max = max(0.0, puja_a)
    else:
        puja_max = max(0.0, puja_b)

    base_itp = max(puja_max, vrc_n) if puja_max > 0 else vrc_n
    itp_real = round(base_itp * t, 2)
    coste_total = round(puja_max + itp_real + ocultos, 2)
    alerta_vrc = bool(vrc_n > 0 and puja_max > 0 and vrc_n > puja_max)

    return {
        "modo": modo,
        "puja_maxima": round(puja_max),
        "base_itp": round(base_itp),
        "itp_real": round(itp_real),
        "coste_total": round(coste_total),
        "alerta_vrc": alerta_vrc,
    }


def enriquecer_item_catalogo_regimen(item: Dict) -> Dict:
    """Inyecta `regimenLegal` en un ítem de `oportunidades.json` (y en su `dossier`) sin mutar el resto."""
    dos = item.get("dossier") or {}
    id_sub = str(item.get("expedienteReal") or item.get("id_subasta") or "")
    tipo = str(item.get("tipo") or "inmueble")
    tasacion = float(dos.get("tasacionNum") or item.get("valor_referencia") or 0)
    deposito = float(dos.get("depositoNum") or item.get("deposito_num") or 0)
    tipo_sub = str(dos.get("tipoSubasta") or item.get("tipo_subasta") or "")
    texto_cond = " ".join(
        str(x) for x in (dos.get("avisosRegimen", ""), dos.get("descripcion", ""), item.get("legal", "")) if x
    )
    reg = detectar_regimen_legal(
        id_subasta=id_sub,
        tipo=tipo,
        valor_subasta=tasacion,
        deposito_num=deposito,
        tipo_subasta=tipo_sub,
        texto_condiciones=texto_cond,
    )
    item["regimenLegal"] = reg
    if isinstance(item.get("dossier"), dict):
        item["dossier"]["regimenLegal"] = reg
    return reg
