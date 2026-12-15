"""
Generador Automático de Guiones Cortos (Reels / TikTok / Facebook / Shorts)
basados en los Cierres Reales del Observatorio de RadarAlertas (`benchmarks_cierre.json`).
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def _fmt_eur(num) -> str:
    try:
        return f"{round(float(num or 0)):,} €".replace(",", ".")
    except Exception:
        return "0 €"


def generar_guiones_desde_benchmarks(bench: Dict) -> str:
    """Construye 3 guiones virales de 20–30 segundos con datos reales verificables del BOE."""
    ultimos = bench.get("ultimos_cierres") or []
    fecha = datetime.now().strftime("%d/%m/%Y")

    # 1. Buscar ejemplo LO 1/2025 real (o el mayor descuento con puja)
    con_puja = [c for c in ultimos if not c.get("quedo_desierta") and c.get("pct_adjudicacion") and float(c["pct_adjudicacion"]) > 0]
    lo25_list = [c for c in con_puja if c.get("regimen_legal") == "LO_1_2025"]
    ejemplo_lo = lo25_list[0] if lo25_list else (min(con_puja, key=lambda x: float(x["pct_adjudicacion"])) if con_puja else None)

    # 2. Mayor chollo vs mayor guerra de pujas
    chollo = min(con_puja, key=lambda x: float(x["pct_adjudicacion"])) if con_puja else None
    guerra = max(con_puja, key=lambda x: float(x["pct_adjudicacion"])) if con_puja else None

    # 3. Subasta desierta (0 pujas)
    desiertas = [c for c in ultimos if c.get("quedo_desierta")]
    des = desiertas[0] if desiertas else None

    lines = [
        f"# 🎬 Guiones Virales Observatorio BOE — Generados el {fecha}",
        "",
        "> Basados en cierres reales verificados en `subastas.boe.es` y publicados en `https://radaralertas.com/observatorio`.",
        "",
    ]

    if ejemplo_lo:
        val_s = _fmt_eur(ejemplo_lo.get("valor_subasta"))
        puj_s = _fmt_eur(ejemplo_lo.get("mejor_postura_final"))
        pct_s = f"{float(ejemplo_lo.get('pct_adjudicacion') or 0):.1f}%"
        loc_s = ejemplo_lo.get("localidad") or ejemplo_lo.get("provincia", "España").title()
        sid = ejemplo_lo.get("id_subasta", "")
        lines += [
            "## Guión 1 · El efecto LO 1/2025 (Puja Secreta = Menos Competencia) — 25s",
            f"- **Dato real:** `{sid}` en **{loc_s}** · Valor subasta **{val_s}** → Adjudicada por **{puj_s} ({pct_s})**.",
            f"- **HOOK (0–3s, texto grande en pantalla):** *«Este piso de {val_s} acaba de cerrarse en el BOE por {puj_s}. ¿Cómo es posible?»*",
            "- **DESARROLLO (3–18s):** *«Con la nueva ley LO 1/2025, en muchas subastas el depósito subió al 20% y las pujas ahora son SECRETAS y sin prórroga. Eso ha expulsado a los curiosos y las guerras de última hora.»*",
            "- **PRUEBA (18–22s):** *Mostrar captura de `radaralertas.com/observatorio` señalando el expediente y el badge `LO 1/2025 · 20% Secreta`.*",
            "- **CTA (22–25s):** *«En radaralertas.com/observatorio publicamos cada día a qué precio real cierran las subastas en tu provincia. Link en bio.»*",
            "",
        ]

    if chollo and guerra:
        lines += [
            "## Guión 2 · Mito vs Realidad en Subastas del BOE (31% vs 200%) — 25s",
            f"- **Chollo real:** `{chollo.get('id_subasta')}` ({chollo.get('localidad')}) → **{_fmt_eur(chollo.get('mejor_postura_final'))}** sobre {_fmt_eur(chollo.get('valor_subasta'))} (**{float(chollo.get('pct_adjudicacion')):.1f}%**).",
            f"- **Guerra de pujas real:** `{guerra.get('id_subasta')}` ({guerra.get('localidad')}) → **{_fmt_eur(guerra.get('mejor_postura_final'))}** sobre {_fmt_eur(guerra.get('valor_subasta'))} (**{float(guerra.get('pct_adjudicacion')):.1f}%**).",
            "- **HOOK (0–3s):** *«Nadie te enseña a qué precio acaban de verdad las subastas del BOE. Mira estos 2 cierres de esta semana.»*",
            f"- **DESARROLLO (3–19s):** *«En {guerra.get('localidad')}, el piso subió hasta el {float(guerra.get('pct_adjudicacion')):.0f}% por puja pública. Pero en {chollo.get('localidad')}, otro inmueble cerró al {float(chollo.get('pct_adjudicacion')):.0f}% del valor de subasta.»*",
            "- **CTA (19–25s):** *«Antes de consignar un euro, mira los precios reales de cierre de tu provincia gratis en radaralertas.com/observatorio.»*",
            "",
        ]

    if des:
        lines += [
            "## Guión 3 · Subastas que nadie puja (0 postores = Desiertas) — 22s",
            f"- **Dato real:** `{des.get('id_subasta')}` en **{des.get('localidad')}** · Valor **{_fmt_eur(des.get('valor_subasta'))}** → **0 pujas (Desierta)**.",
            f"- **HOOK (0–3s):** *«Un inmueble de {_fmt_eur(des.get('valor_subasta'))} en {des.get('localidad')} ha cerrado hoy en el BOE con CERO pujas.»*",
            "- **DESARROLLO (3–16s):** *«Mucha gente cree que todas las subastas están llenas de fondos, pero un porcentaje relevante queda desierto cada semana por falta de análisis rápido de cargas y Catastro.»*",
            "- **CTA (16–22s):** *«Activa las alertas gratis de tu provincia en radaralertas.com y audita cualquier expediente antes de que cierre.»*",
            "",
        ]

    return "\n".join(lines).strip() + "\n"


def main() -> Path:
    bench_path = BASE_DIR / "docs" / "data" / "benchmarks_cierre.json"
    bench = json.loads(bench_path.read_text(encoding="utf-8")) if bench_path.exists() else {}
    md = generar_guiones_desde_benchmarks(bench)
    out = BASE_DIR / "data" / "guiones_observatorio.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"🎬 Guiones del Observatorio generados en {out}")
    return out


if __name__ == "__main__":
    main()
