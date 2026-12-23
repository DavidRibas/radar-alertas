# -*- coding: utf-8 -*-
"""
Motor de Alertas Diarias por Email (Resend API Free: 3.000 emails/mes a 0 €).
- Confirmación instantánea al registrar una alerta con email en radaralertas.com.
- Resumen diario automático (09:30 Madrid) con las oportunidades nuevas del BOE
  que coinciden con la provincia, tipo y presupuesto máximo de cada suscriptor.
- Enlace de baja en 1 clic firmado con HMAC (cumplimiento RGPD).
"""
import os
import json
import hmac
import hashlib
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

RESEND_API_URL = "https://api.resend.com/emails"
BASE_WEB = "https://radaralertas.com"
BASE_API = "https://radar-alertas-bot.onrender.com"


def _secret_baja() -> str:
    return (os.getenv("RESEND_API_KEY") or os.getenv("TELEGRAM_BOT_TOKEN") or "radar_rgpd_2026_secret")[:48]


def generar_token_baja(alerta_id: int, email: str) -> str:
    msg = f"{alerta_id}:{(email or '').strip().lower()}".encode("utf-8")
    return hmac.new(_secret_baja().encode("utf-8"), msg, hashlib.sha256).hexdigest()[:24]


def validar_token_baja(alerta_id: int, email: str, token: str) -> bool:
    esperado = generar_token_baja(alerta_id, email)
    return hmac.compare_digest(esperado, (token or "").strip())


def resend_configurado() -> bool:
    return bool((os.getenv("RESEND_API_KEY") or "").strip())


def _from_address() -> str:
    # Si el usuario verifica radaralertas.com en Resend, puede usar alertas@radaralertas.com.
    # Por defecto soporta RESEND_FROM o el remitente verificado por defecto de Resend.
    custom = (os.getenv("RESEND_FROM") or "").strip()
    if custom:
        return custom
    return "RadarAlertas BOE <onboarding@resend.dev>"


def enviar_email_resend(destinatario: str, asunto: str, html_body: str) -> Dict:
    """Envía un correo HTML mediante Resend REST API (con respaldo automático a onboarding@resend.dev si el dominio propio aún no está verificado)."""
    api_key = (os.getenv("RESEND_API_KEY") or "").strip()
    if not api_key:
        return {"ok": False, "motivo": "RESEND_API_KEY no configurada"}
    dest = (destinatario or "").strip().lower()
    if not dest or "@" not in dest or "." not in dest.split("@")[-1]:
        return {"ok": False, "motivo": "Email inválido"}

    remitentes = [_from_address()]
    if "onboarding@resend.dev" not in remitentes[0]:
        remitentes.append("RadarAlertas BOE <onboarding@resend.dev>")

    ultimo_err = {"ok": False, "motivo": "Error desconocido"}
    for remitente in remitentes:
        payload = json.dumps({
            "from": remitente,
            "to": [dest],
            "subject": asunto,
            "html": html_body,
        }).encode("utf-8")

        req = urllib.request.Request(
            RESEND_API_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "RadarAlertas-Mailer/4.1",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                body = json.loads(resp.read().decode("utf-8", errors="ignore") or "{}")
                return {"ok": True, "id": body.get("id", ""), "status": resp.status, "from": remitente}
        except urllib.error.HTTPError as e:
            err_txt = e.read().decode("utf-8", errors="ignore")[:300]
            ultimo_err = {"ok": False, "status": e.code, "motivo": err_txt}
            if e.code == 403 and "domain" in err_txt.lower():
                continue
            return ultimo_err
        except Exception as e:
            return {"ok": False, "motivo": str(e)}
    return ultimo_err


def filtrar_coincidencias_catalogo(
    catalogo: List[Dict],
    provincia: str = "todas",
    tipo: str = "all",
    presupuesto_max: int = 0,
    max_items: int = 8,
) -> List[Dict]:
    prov = (provincia or "todas").strip().lower()
    tip = (tipo or "all").strip().lower()
    pmax = int(presupuesto_max or 0)

    out = []
    for it in catalogo:
        it_tipo = str(it.get("tipo") or "").lower()
        it_prov = str(it.get("provincia") or "").lower()
        if tip in ("", "all", "todo"):
            # Alerta genérica de portada: solo subastas (inmueble/vehiculo), no mezclar empleo/ayudas
            ok_t = it_tipo not in ("empleo", "licitacion", "ayuda")
        else:
            ok_t = (it_tipo == tip)
        if prov in ("", "todas", "all", "nacional"):
            ok_p = True
        elif tip == "empleo":
            ok_p = (it_prov == prov) or (it_prov in ("nacional", "espana", "todas", ""))
        else:
            ok_p = (it_prov == prov)
        sal = float((it.get("dossier") or {}).get("salidaNum") or 0)
        ok_pr = (pmax <= 0) or (sal <= pmax)
        if ok_p and ok_t and ok_pr:
            out.append(it)
    out.sort(key=lambda x: (-(x.get("ahorroNum") or 0), float((x.get("dossier") or {}).get("salidaNum") or 9e9)))
    return out[:max_items]


def render_email_alerta_html(
    alerta_id: int,
    email: str,
    provincia: str,
    tipo: str,
    presupuesto_max: int,
    items: List[Dict],
    es_confirmacion: bool = False,
) -> str:
    tip_norm = (tipo or "all").strip().lower()
    prov_lbl = "Toda España" if provincia in ("", "todas", "all", "nacional") else provincia.replace("-", " ").title()
    pres_lbl = f"hasta {presupuesto_max:,} €".replace(",", ".") if presupuesto_max > 0 else "sin tope"
    token = generar_token_baja(alerta_id, email)
    url_baja = f"{BASE_API}/api/alertas/baja?id={alerta_id}&token={token}"
    if tip_norm == "empleo":
        url_prov = f"{BASE_WEB}/empleo/{provincia}" if provincia not in ("", "todas", "all", "nacional") else f"{BASE_WEB}/empleo"
        etiqueta_portal = "EMPLEO PÚBLICO BOE"
    elif tip_norm == "licitacion":
        url_prov = f"{BASE_WEB}/licitaciones"
        etiqueta_portal = "LICITACIONES Y CONCURSOS"
    elif tip_norm == "ayuda":
        url_prov = f"{BASE_WEB}/ayudas"
        etiqueta_portal = "AYUDAS Y SUBVENCIONES BDNS"
    else:
        url_prov = f"{BASE_WEB}/subastas/{provincia}" if provincia not in ("", "todas", "all") else f"{BASE_WEB}/"
        etiqueta_portal = "MONITOR BOE OFICIAL"
    url_tg = f"https://t.me/RadarAletasSubastas_bot?start=alerta_{provincia or 'todas'}_{int(presupuesto_max or 0)}"

    titulo_cab = (
        f"✅ Alerta activada en {prov_lbl}"
        if es_confirmacion
        else f"🔔 {len(items)} oportunidades activas hoy en {prov_lbl}"
    )

    filas_html = ""
    for it in items:
        it_tipo = str(it.get("tipo") or "").lower()
        exp = it.get("expedienteReal") or ""
        if it_tipo in ("empleo", "licitacion", "ayuda"):
            url_exp = it.get("urlOficial") or url_prov
            meta_txt = it.get("metaResumen") or it.get("precioMercado") or "Convocatoria oficial abierta"
            cta_txt = "📄 Ver convocatoria oficial →"
            filas_html += f"""
        <tr>
          <td style="padding:14px 16px; border-bottom:1px solid #1e293b;">
            <div style="font-size:12px; color:#38bdf8; font-weight:700; margin-bottom:4px;">📍 {it.get('ubicacion','España')} · {it.get('derechoBadge','Oficial')}</div>
            <div style="font-size:15px; color:#f8fafc; font-weight:800; margin-bottom:6px;">{it.get('titulo','Convocatoria oficial')}</div>
            <div style="font-size:13px; color:#cbd5e1; margin-bottom:10px;">{meta_txt}</div>
            <a href="{url_exp}" style="display:inline-block;padding:8px 14px;background:#059669;color:#ffffff;text-decoration:none;border-radius:8px;font-size:12.5px;font-weight:700;">
              {cta_txt}
            </a>
          </td>
        </tr>
        """
            continue

        url_exp = f"{BASE_WEB}/analizar?id={exp}" if exp.startswith("SUB-") else url_prov
        ahorro = it.get("ahorro") or ""
        derecho = it.get("derechoBadge") or ""
        filas_html += f"""
        <tr>
          <td style="padding:14px 16px; border-bottom:1px solid #1e293b;">
            <div style="font-size:12px; color:#38bdf8; font-weight:700; margin-bottom:4px;">📍 {it.get('ubicacion','España')} · {derecho}</div>
            <div style="font-size:15px; color:#f8fafc; font-weight:800; margin-bottom:6px;">{it.get('titulo','Oportunidad BOE')}</div>
            <div style="font-size:13px; color:#cbd5e1; margin-bottom:10px;">
              Salida BOE: <strong style="color:#34d399;">{it.get('precioBoe','-')}</strong>
              &nbsp;|&nbsp; Valor: <strong>{it.get('precioMercado','-')}</strong>
              {f'&nbsp;|&nbsp; <span style="color:#fbbf24;font-weight:800;">{ahorro}</span>' if ahorro else ''}
            </div>
            <a href="{url_exp}" style="display:inline-block;padding:8px 14px;background:#2563eb;color:#ffffff;text-decoration:none;border-radius:8px;font-size:12.5px;font-weight:700;">
              🔎 Auditar Ficha + PDF del BOE →
            </a>
          </td>
        </tr>
        """

    if not filas_html:
        filas_html = f"""
        <tr>
          <td style="padding:18px 16px; color:#cbd5e1; font-size:14px;">
            Hoy no ha salido ninguna convocatoria nueva que cumpla exactamente <strong>{prov_lbl} ({pres_lbl})</strong>.
            En cuanto el BOE publique una que encaje, te avisaremos automáticamente a las 09:30 h.
          </td>
        </tr>
        """

    return f"""<!DOCTYPE html>
<html lang="es">
<body style="margin:0;padding:24px 12px;background:#060913;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#f8fafc;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px;margin:0 auto;background:#0f172a;border:1px solid #1e293b;border-radius:16px;overflow:hidden;">
    <tr>
      <td style="padding:22px 20px;background:linear-gradient(135deg,#0f172a,#1e293b);border-bottom:1px solid #1e293b;">
        <div style="font-size:12px;color:#34d399;font-weight:800;letter-spacing:0.6px;text-transform:uppercase;">⚡ RADARALERTAS · {etiqueta_portal}</div>
        <h1 style="margin:8px 0 6px;font-size:21px;color:#ffffff;line-height:1.25;">{titulo_cab}</h1>
        <div style="font-size:13px;color:#94a3b8;">Filtro guardado: <strong style="color:#e2e8f0;">{prov_lbl}</strong> · Presupuesto: <strong style="color:#e2e8f0;">{pres_lbl}</strong></div>
      </td>
    </tr>
    {filas_html}
    <tr>
      <td style="padding:18px 20px;text-align:center;background:#0b1222;">
        <a href="{url_prov}" style="display:inline-block;padding:11px 20px;background:#10b981;color:#052e16;text-decoration:none;border-radius:10px;font-weight:800;font-size:13.5px;margin:4px;">
          ⚡ Ver todas en {prov_lbl}
        </a>
        <a href="{url_tg}" style="display:inline-block;padding:11px 18px;background:#1e293b;color:#38bdf8;text-decoration:none;border-radius:10px;font-weight:700;font-size:13px;margin:4px;border:1px solid #334155;">
          ✈️ Activar también en Telegram
        </a>
      </td>
    </tr>
    <tr>
      <td style="padding:14px 20px;font-size:11.5px;color:#64748b;text-align:center;border-top:1px solid #1e293b;">
        Recibes este aviso gratuito porque creaste una alerta en <a href="{BASE_WEB}" style="color:#94a3b8;">radaralertas.com</a>.<br>
        <a href="{url_baja}" style="color:#94a3b8;text-decoration:underline;">Darse de baja de esta alerta en 1 clic (RGPD)</a>
      </td>
    </tr>
  </table>
</body>
</html>"""


def cargar_catalogo_local() -> List[Dict]:
    data_dir = Path(__file__).resolve().parent.parent.parent / "docs" / "data"
    items: List[Dict] = []

    # 1. Subastas (oportunidades.json)
    cat_path = data_dir / "oportunidades.json"
    if cat_path.exists():
        try:
            items.extend(json.loads(cat_path.read_text(encoding="utf-8")))
        except Exception:
            pass

    # 2. Empleo Público (empleo.json)
    emp_path = data_dir / "empleo.json"
    if emp_path.exists():
        try:
            for e in json.loads(emp_path.read_text(encoding="utf-8")):
                prov = str(e.get("provincia_slug") or e.get("provincia") or "nacional").strip().lower()
                items.append({
                    "tipo": "empleo",
                    "provincia": prov,
                    "ubicacion": e.get("organismo") or prov.title(),
                    "derechoBadge": e.get("grupo") or "Empleo Público BOE",
                    "titulo": str(e.get("titulo_limpio") or e.get("titulo") or "Convocatoria Empleo BOE")[:180],
                    "metaResumen": f"Plazas: {e.get('plazas', 'Ver bases')} · Titulación: {e.get('titulacion', 'Ver convocatoria')}",
                    "urlOficial": e.get("url_pdf") or e.get("url_html") or f"{BASE_WEB}/empleo",
                    "ahorroNum": 0,
                    "dossier": {"salidaNum": 0},
                })
        except Exception:
            pass

    # 3. Licitaciones (licitaciones.json)
    lic_path = data_dir / "licitaciones.json"
    if lic_path.exists():
        try:
            for l in json.loads(lic_path.read_text(encoding="utf-8")):
                items.append({
                    "tipo": "licitacion",
                    "provincia": str(l.get("provincia_slug") or l.get("provincia") or "todas").strip().lower(),
                    "ubicacion": l.get("organismo") or "España",
                    "derechoBadge": "Licitación Pública",
                    "titulo": str(l.get("titulo_limpio") or l.get("titulo") or "Licitación BOE")[:180],
                    "metaResumen": f"Expediente: {l.get('id_licitacion', '')} · Fecha: {l.get('fecha_publicacion', '')}",
                    "urlOficial": l.get("url_html") or l.get("url_pdf") or f"{BASE_WEB}/licitaciones",
                    "ahorroNum": 0,
                    "dossier": {"salidaNum": 0},
                })
        except Exception:
            pass

    # 4. Ayudas y Subvenciones (ayudas.json)
    ayu_path = data_dir / "ayudas.json"
    if ayu_path.exists():
        try:
            for a in json.loads(ayu_path.read_text(encoding="utf-8")):
                items.append({
                    "tipo": "ayuda",
                    "provincia": str(a.get("provincia_slug") or "todas").strip().lower(),
                    "ubicacion": a.get("organismo") or "España",
                    "derechoBadge": a.get("perfil_label") or "Subvención BDNS",
                    "titulo": str(a.get("titulo_limpio") or a.get("titulo") or "Ayuda Pública BDNS")[:180],
                    "metaResumen": f"Presupuesto: {a.get('presupuesto_fmt', 'Ver convocatoria')} · Plazo: {a.get('fecha_fin', 'Abierta')}",
                    "urlOficial": a.get("url_oficial") or f"{BASE_WEB}/ayudas",
                    "ahorroNum": 0,
                    "dossier": {"salidaNum": 0},
                })
        except Exception:
            pass

    return items
