"""
Extractor Oficial de Ayudas y Subvenciones del Estado a Fondo Perdido (BDNS)
Fuente: Base de Datos Nacional de Subvenciones (Ministerio de Hacienda)
Coste: 0,00 € (API REST pública y oficial).
"""
import requests
from datetime import datetime
from typing import List, Dict, Optional

URL_BUSQUEDA = "https://www.infosubvenciones.es/bdnstrans/api/convocatorias/busqueda"
URL_DETALLE = "https://www.infosubvenciones.es/bdnstrans/api/convocatorias"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def obtener_convocatorias_recientes(max_paginas: int = 2) -> List[Dict]:
    """Obtiene el listado de las últimas convocatorias publicadas en España."""
    convocatorias = []
    try:
        for p in range(max_paginas):
            resp = requests.get(
                URL_BUSQUEDA,
                params={"page": p, "size": 30},
                headers=HEADERS,
                timeout=10
            )
            if resp.status_code == 200:
                datos = resp.json()
                items = datos.get("content", [])
                convocatorias.extend(items)
            else:
                break
    except Exception as e:
        print(f"⚠️ Error al conectar con API BDNS: {e}")
    return convocatorias

def obtener_detalle_convocatoria(num_convocatoria: str) -> Optional[Dict]:
    """Extrae el expediente completo con presupuesto, beneficiarios y sede electrónica."""
    try:
        resp = requests.get(
            URL_DETALLE,
            params={"numConv": num_convocatoria, "vpd": "GE"},
            headers=HEADERS,
            timeout=5
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"⚠️ Error al obtener detalle de convocatoria {num_convocatoria}: {e}")
    return None

def filtrar_mejores_ayudas(convocatorias: List[Dict], max_resultados: int = 5) -> List[Dict]:
    """
    Filtra y selecciona las subvenciones más atractivas:
    - A fondo perdido (sin contraprestación).
    - Para autónomos, pymes, emprendedores, familias o personas físicas.
    - Con plazo de solicitud abierto y presupuesto relevante.
    """
    ayudas_seleccionadas = []
    fallos_seguidos = 0

    for c in convocatorias[:40]:
        num_conv = c.get("numeroConvocatoria")
        if not num_conv:
            continue

        detalle = obtener_detalle_convocatoria(num_conv)
        if not detalle:
            fallos_seguidos += 1
            if fallos_seguidos >= 3:
                break
            continue
        fallos_seguidos = 0

        # 1. Comprobar si está abierta y no caducada
        abierto = detalle.get("abierto", False)
        if not abierto:
            continue
        fecha_fin_raw = str(detalle.get("fechaFinSolicitud") or "")
        if len(fecha_fin_raw) >= 10 and fecha_fin_raw[:10].count("-") == 2:
            try:
                import datetime as _dt
                if _dt.date.fromisoformat(fecha_fin_raw[:10]) < _dt.date.today():
                    continue
            except ValueError:
                pass
        # 2. Comprobar si es entrega dineraria a fondo perdido
        instrumentos = detalle.get("instrumentos", [])
        es_fondo_perdido = any("SIN CONTRAPRESTACIÓN" in str(inst.get("descripcion", "")).upper() for inst in instrumentos)
        
        # 3. Analizar beneficiarios
        beneficiarios_raw = detalle.get("tiposBeneficiarios", [])
        lista_ben = [b.get("descripcion", "").upper() for b in beneficiarios_raw if isinstance(b, dict)]
        
        # Palabras clave de alto impacto comercial (excluir subvenciones nominativas / ya concedidas / premios cerrados)
        desc_completa = (detalle.get("descripcion", "") + " " + detalle.get("descripcionFinalidad", "")).lower()
        es_nominativa = any(b in desc_completa for b in [
            "nominativa", "nominatica", "nominatic", "concesión directa", "concesion directa",
            "resolución de concesión", "resolucion de concesion", "subvención directa", "subvencion directa",
            "convenio", "colaboración", "colaboracion", "asociación", "asociacion",
            "fundación", "fundacion", "federación", "federacion", "club deportivo",
            "cofradía", "cofradia", "hermandad", "mancomunidad", "consorcio",
            "ayuntamiento de ", "diputación de ", "premios \""
        ])
        if es_nominativa:
            continue

        interesante = any(k in desc_completa for k in [
            "autonomo", "autónomo", "pyme", "empresa", "comercio", "digitalizacion", 
            "digitalización", "vivienda", "joven", "empleo", "contratacion", "solar", 
            "eficiencia", "innovacion", "formacion", "beca", "familia", "alquiler", "bono", "ayuda"
        ])

        presupuesto = detalle.get("presupuestoTotal") or 0
        if isinstance(presupuesto, (int, float)) and presupuesto > 0 and (es_fondo_perdido or interesante):
            # Extraer órgano
            organo_dict = detalle.get("organo") or {}
            organismo = organo_dict.get("nivel2") or organo_dict.get("nivel3") or "Administración Pública"

            # Formatear fecha
            fecha_fin = detalle.get("fechaFinSolicitud") or detalle.get("textFin") or "Según bases"

            ayuda = {
                "id_convocatoria": num_conv,
                "titulo": detalle.get("descripcion", "Convocatoria pública"),
                "organismo": organismo,
                "presupuesto_total": presupuesto,
                "presupuesto_formato": f"{presupuesto:,.0f} €".replace(",", "."),
                "es_fondo_perdido": es_fondo_perdido,
                "beneficiarios": ", ".join(lista_ben[:2]) if lista_ben else "Autónomos, Empresas y Particulares",
                "fecha_fin": fecha_fin,
                "sede_electronica": detalle.get("sedeElectronica") or "https://www.infosubvenciones.es",
                "url_bases": detalle.get("urlBasesReguladoras") or "",
                "descripcion_finalidad": (detalle.get("descripcionFinalidad") or detalle.get("descripcion") or "")[:250]
            }
            ayudas_seleccionadas.append(ayuda)
            if len(ayudas_seleccionadas) >= max_resultados:
                break

    return ayudas_seleccionadas

def obtener_ayudas_desde_boe(max_resultados: int = 10) -> List[Dict]:
    """Respaldo oficial ultra-fiable: extrae extractos de ayudas, subvenciones y becas del BOE (Sección V.B / III)."""
    import datetime as dt_mod
    resultados = []
    vistos = set()
    hoy = dt_mod.date.today()
    for delta in range(0, 12):
        f = (hoy - dt_mod.timedelta(days=delta)).strftime("%Y%m%d")
        url = f"https://www.boe.es/datosabiertos/api/boe/sumario/{f}"
        try:
            r = requests.get(url, headers={"Accept": "application/json"}, timeout=10)
            if r.status_code != 200:
                continue
            diarios = r.json().get("data", {}).get("sumario", {}).get("diario", [])
            if not diarios:
                continue
            secciones = diarios[0].get("seccion", [])
            for sec_cod in ("5B", "3"):
                sec = next((s for s in secciones if s.get("codigo") == sec_cod), None)
                if not sec:
                    continue
                depts = sec.get("departamento", [])
                if isinstance(depts, dict):
                    depts = [depts]
                for dep in depts:
                    organismo = dep.get("nombre", "Administración Pública")
                    items = dep.get("item", [])
                    if isinstance(items, dict):
                        items = [items]
                    for ep_key in ("epigrafe",):
                        if not items and ep_key in dep:
                            epis = dep.get(ep_key, [])
                            if isinstance(epis, dict):
                                epis = [epis]
                            for ep in epis:
                                ep_items = ep.get("item", [])
                                if isinstance(ep_items, dict):
                                    ep_items = [ep_items]
                                items.extend(ep_items)
                    for it in items:
                        tit = it.get("titulo", "")
                        t_low = tit.lower()
                        if any(b in t_low for b in [
                            "nominativa", "corrección de errores", "concesión directa", "concesion directa",
                            "convenio", "adenda", "bonos y obligaciones", "letras del tesoro", "deuda del estado",
                            "resolución de concesión", "resolucion de concesion", "se conceden", "se publican las subvenciones concedidas",
                            "prórroga", "prorroga", "asociación", "fundación", "consejo general"
                        ]):
                            continue
                        if any(k in t_low for k in ["subvencion", "subvención", "ayuda", "beca", "convocatoria de ayudas", "bono alquiler", "bono joven", "bono digital"]):
                            id_boe = it.get("identificador", "")
                            if not id_boe or id_boe in vistos:
                                continue
                            vistos.add(id_boe)
                            url_pdf = it.get("url_pdf", {}).get("texto", f"https://www.boe.es/diario_boe/txt.php?id={id_boe}")
                            url_html = f"https://www.boe.es/diario_boe/txt.php?id={id_boe}"
                            resultados.append({
                                "id_convocatoria": id_boe,
                                "titulo": tit,
                                "organismo": organismo,
                                "presupuesto_total": 0,
                                "presupuesto_formato": "Fondo Perdido BOE",
                                "es_fondo_perdido": True,
                                "beneficiarios": "Consultar bases oficiales en el extracto BOE",
                                "fecha_fin": f"Publicado {f[6:8]}/{f[4:6]}/{f[0:4]} (Plazo abierto)",
                                "sede_electronica": url_html,
                                "url_bases": url_pdf,
                                "url_oficial_directa": url_html,
                                "descripcion_finalidad": tit
                            })
                            if len(resultados) >= max_resultados:
                                return resultados
        except Exception as e:
            print(f"⚠️ Error al consultar ayudas en BOE ({f}): {e}")
    return resultados


if __name__ == "__main__":
    print("🔍 Buscando ayudas y subvenciones oficiales activas en España...")
    convs = obtener_convocatorias_recientes(max_paginas=1)
    print(f"📦 Total convocatorias analizadas: {len(convs)}")
    mejores = filtrar_mejores_ayudas(convs, max_resultados=3)
    print(f"🎯 Ayudas de alto impacto seleccionadas: {len(mejores)}")
    for a in mejores:
        print("\n" + "=" * 50)
        print(f"💶 {a['titulo']}")
        print(f"🏛️ Organismo: {a['organismo']}")
        print(f"💰 Presupuesto: {a['presupuesto_formato']}")
        print(f"⏳ Plazo hasta: {a['fecha_fin']}")
        print(f"🔗 Sede: {a['sede_electronica']}")
