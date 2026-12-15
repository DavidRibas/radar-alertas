"""
Motor Híbrido de Auditoría IA de Cargas + Semáforo de Riesgo Gratuito + Seguridad Stripe HMAC (Sprint 4)
========================================================================================================
- `verificar_firma_stripe`: valida criptográficamente `Stripe-Signature` (HMAC-SHA256 + ventana ±300s).
- `generar_access_token` / `hash_access_token`: genera enlaces permanentes firmados por expediente.
- `construir_semaforo_riesgo_gratuito`: resumen de riesgo visible gratis (gancho de conversión) sin
  exponer el desglose cronológico ni citas literales de pago.
- `generar_auditoria_ia_estructurada`: caché compartida 30 días en Neon (`auditorias_ia_cache`, coste
  marginal 0 €), lectura `pypdf` gratuita + enriquecimiento JSON Schema con Gemini 2.5 Flash si
  `GEMINI_API_KEY` está configurada.
"""
import hashlib
import hmac
import json
import os
import time
from typing import Dict, List, Optional

import requests

DISCLAIMER_LEGAL_IA = (
    "Herramienta de apoyo técnico automatizada basada en datos públicos del BOE y Catastro. "
    "No constituye asesoramiento jurídico vinculante; verifica siempre la Certificación de Cargas "
    "y la Nota Simple oficial antes de consignar el depósito."
)


def verificar_firma_stripe(
    raw_body: bytes,
    sig_header: str,
    webhook_secret: str,
    tolerancia_seg: int = 300,
    ahora_ts: Optional[int] = None,
) -> bool:
    """Valida la cabecera Stripe-Signature con HMAC-SHA256 y protección anti-replay (±300s)."""
    if not webhook_secret or not sig_header or raw_body is None:
        return False
    partes = {}
    firmas_v1: List[str] = []
    for item in str(sig_header).split(","):
        k, _, v = item.strip().partition("=")
        if k == "t":
            partes["t"] = v
        elif k == "v1" and v:
            firmas_v1.append(v)

    ts_str = partes.get("t", "")
    if not ts_str.isdigit() or not firmas_v1:
        return False
    ts = int(ts_str)
    now = int(ahora_ts if ahora_ts is not None else time.time())
    if abs(now - ts) > tolerancia_seg:
        return False

    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    esperada = hmac.new(webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(esperada, f) for f in firmas_v1)


def generar_access_token(email: str, id_subasta: str, session_id: str = "") -> str:
    """Genera un token firmado HMAC-SHA256 para acceso permanente sin contraseña al dossier."""
    secret = (os.getenv("AUDIT_TOKEN_SECRET") or os.getenv("STRIPE_WEBHOOK_SECRET") or "radar_audit_v2_2026").encode("utf-8")
    msg = f"{email.strip().lower()}|{id_subasta.strip().upper()}|{session_id}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()[:36]


def hash_access_token(token: str) -> str:
    return hashlib.sha256(str(token or "").encode("utf-8")).hexdigest()


def construir_semaforo_riesgo_gratuito(item: Dict) -> Dict:
    """
    Construye el Semáforo de Riesgo Gratuito visible en ficha y `/analizar` como gancho
    de conversión antes del paywall (3,90 € / Pack 5 12,90 € / PRO 14,90 €/mes).
    """
    d = item.get("dossier") or {}
    reg = item.get("regimenLegal") or d.get("regimenLegal") or {}
    sit = str(d.get("situacionPosesoria") or "").lower()
    der = str(d.get("derechoTipo") or item.get("derechoTipo") or "").lower()
    aud = d.get("auditoriaPdf") or {}

    alertas: List[str] = []
    nivel = "BAJO"

    if der in ("indiviso", "nuda_propiedad", "usufructo"):
        alertas.append("Derecho limitado (indiviso / nuda propiedad)")
        nivel = "ALTO"
    if any(k in sit for k in ("arrendad", "inquilino", "okupa")):
        alertas.append("Riesgo posesorio alto (inquilino/ocupación)")
        nivel = "ALTO"
    elif "ocupad" in sit and not any(k in sit for k in ("libre", "desocupad", "vacia", "vacía")):
        alertas.append("Inmueble ocupado (posesión judicial Art. 675 LEC)")
        if nivel != "ALTO":
            nivel = "MEDIO"
    elif "no especificad" in sit or "no consta" in sit:
        alertas.append("Situación posesoria no detallada en ficha")
        if nivel == "BAJO":
            nivel = "MEDIO"

    if reg.get("codigo") == "LO_1_2025":
        alertas.append(f"Régimen LO 1/2025: depósito {reg.get('depositoPct', 20)}% y puja secreta")
        if nivel == "BAJO":
            nivel = "MEDIO"

    n_hallazgos = len(aud.get("hallazgosPdf") or [])
    if aud.get("semaforo") == "rojo":
        nivel = "ALTO"
        alertas.append("Certificación de cargas con alerta crítica en PDF")
    elif n_hallazgos > 0:
        alertas.append(f"{n_hallazgos} menciones jurídicas detectadas en PDFs oficiales")

    if not alertas:
        alertas.append("Sin alertas críticas preliminares en ficha BOE (revisar Nota Simple)")

    etiqueta = {
        "BAJO": "🟢 Riesgo Preliminar Bajo · Revisar cargas en PDF",
        "MEDIO": f"🟡 {len(alertas)} punto(s) a auditar antes de pujar",
        "ALTO": f"🔴 Riesgo Alto ({len(alertas)} alertas detectadas)",
    }[nivel]

    return {
        "nivel": nivel,
        "etiqueta": etiqueta,
        "numAlertas": len(alertas),
        "alertasVisibles": alertas[:3],
        "pdfsDetectados": int(aud.get("pdfsAnalizados") or len(aud.get("documentos") or [])),
    }


def _llamar_gemini_cargas_json(id_subasta: str, resumen_texto: str) -> Optional[Dict]:
    """Llama a Gemini 2.5 Flash con salida JSON estricta si GEMINI_API_KEY está configurada."""
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key or not resumen_texto.strip():
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    prompt = (
        "Eres un abogado especialista en subastas judiciales españolas (LEC Art. 657, 670, 674 y LO 1/2025). "
        f"Analiza el siguiente extracto de documentos oficiales del BOE para el expediente {id_subasta} "
        "y devuelve EXCLUSIVAMENTE un JSON con las claves:\n"
        "- riesgo_global: 'BAJO' | 'MEDIO' | 'ALTO' | 'CRITICO'\n"
        "- carga_heredada_est: numero (euros estimados de cargas anteriores que sobreviven; 0 si no consta)\n"
        "- resumen_ejecutivo: string (max 420 caracteres, directo y accionable para el inversor)\n"
        "- cargas_timeline: lista de objetos {orden: int, tipo: string, descripcion: string, sobrevive_art674: bool, importe_est: number, cita_literal: string}\n\n"
        f"EXTRACTO:\n{resumen_texto[:12000]}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }
    try:
        r = requests.post(url, json=payload, timeout=(6, 18))
        if r.status_code != 200:
            return None
        data = r.json()
        txt = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(txt)
        if isinstance(parsed, dict) and "riesgo_global" in parsed:
            return parsed
    except Exception:
        pass
    return None


def generar_auditoria_ia_estructurada(
    id_subasta: str,
    datos_boe: Optional[Dict] = None,
    forzar_refresco: bool = False,
) -> Dict:
    """
    Ejecuta el Motor Híbrido de Auditoría IA con caché compartida 30 días en Neon (`auditorias_ia_cache`):
    1. Si existe en caché (y no forzar_refresco), devuelve al instante a coste 0,00 €.
    2. Si es cache miss, extrae hallazgos de PDFs oficiales (`boe_pdf_auditor`) y los enriquece
       con Gemini 2.5 Flash JSON Schema si `GEMINI_API_KEY` está configurada.
    3. Guarda en `auditorias_ia_cache` y devuelve el dict estructurado + disclaimer legal.
    """
    from src.telegram_bot.database import guardar_auditoria_ia_cache, obtener_auditoria_ia_cache

    sid = str(id_subasta or "").strip().upper()
    if not forzar_refresco:
        try:
            cached = obtener_auditoria_ia_cache(sid)
            if cached:
                cached["disclaimer_legal"] = DISCLAIMER_LEGAL_IA
                return cached
        except Exception:
            pass

    d_item = datos_boe or {}
    dos = d_item.get("dossier") or {}
    regimen = d_item.get("regimenLegal") or dos.get("regimenLegal") or {}
    aud_pdf = dos.get("auditoriaPdf")

    if not aud_pdf:
        try:
            from src.extractores.boe_pdf_auditor import auditar_pdfs_subasta

            aud_pdf = auditar_pdfs_subasta(sid)
        except Exception:
            aud_pdf = {}

    hallazgos = (aud_pdf or {}).get("hallazgosPdf") or []
    docs = (aud_pdf or {}).get("documentos") or []
    semaforo_pdf = (aud_pdf or {}).get("semaforo") or "amarillo"

    # Construir texto compacto para Gemini Flash
    bloques_txt = [
        f"Expediente: {sid}",
        f"Régimen: {json.dumps(regimen, ensure_ascii=False)}",
        f"Situación posesoria: {dos.get('situacionPosesoria', '')}",
        f"Derecho: {dos.get('derechoBadge', '')}",
        f"Resumen PDF: {(aud_pdf or {}).get('cargasResumen', '')}",
    ]
    for h in hallazgos[:12]:
        bloques_txt.append(f"[{h.get('fuente', 'PDF')}] {h.get('titulo', '')}: {h.get('extracto', '')}")
    texto_modelo = "\n".join(bloques_txt)

    ia_res = _llamar_gemini_cargas_json(sid, texto_modelo)
    if ia_res:
        modelo_usado = "gemini-2.5-flash"
        coste_est = 0.012
        riesgo_global = str(ia_res.get("riesgo_global") or "MEDIO").upper()
        carga_heredada = float(ia_res.get("carga_heredada_est") or 0)
        resumen_ej = str(ia_res.get("resumen_ejecutivo") or "")
        timeline = ia_res.get("cargas_timeline") if isinstance(ia_res.get("cargas_timeline"), list) else []
    else:
        modelo_usado = "hibrido-pypdf-reglas"
        coste_est = 0.0
        riesgo_global = "ALTO" if semaforo_pdf == "rojo" else ("BAJO" if semaforo_pdf == "verde" else "MEDIO")
        carga_heredada = 0.0
        resumen_ej = (
            (aud_pdf or {}).get("cargasResumen")
            or "Auditoría documental completada sobre edictos oficiales del BOE. Revisa los asientos anteriores a la carga ejecutada y solicita Nota Simple actualizada antes de pujar."
        )
        timeline = [
            {
                "orden": idx + 1,
                "tipo": h.get("titulo") or "Asiento / Hallazgo PDF",
                "descripcion": h.get("fuente") or "Documento BOE",
                "sobrevive_art674": h.get("nivel") == "danger",
                "importe_est": 0.0,
                "cita_literal": h.get("extracto") or "",
            }
            for idx, h in enumerate(hallazgos[:10])
        ]

    resultado = {
        "id_subasta": sid,
        "schema_version": "v2.0",
        "regimen": regimen,
        "cargas_timeline": timeline,
        "riesgo_global": riesgo_global,
        "carga_heredada_est": round(carga_heredada, 2),
        "resumen_ejecutivo": resumen_ej,
        "pdfs_leidos": [
            {"titulo": doc.get("titulo", "PDF"), "url": doc.get("url", ""), "paginas": doc.get("paginas", 0)}
            for doc in docs[:6]
        ],
        "modelo_ia": modelo_usado,
        "coste_est_eur": coste_est,
        "from_cache": False,
        "disclaimer_legal": DISCLAIMER_LEGAL_IA,
    }

    try:
        guardar_auditoria_ia_cache(resultado, ttl_dias=30)
    except Exception:
        pass

    return resultado
