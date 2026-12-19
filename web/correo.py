"""Envío de correos con la API de Brevo (solo texto + HTML, sin adjuntos).

Sin BREVO_API_KEY (desarrollo) no envía nada: escribe el mensaje en el log.
"""

import html
import json
import logging
import urllib.error
import urllib.request
from email.utils import parseaddr

import os

BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
# Solo la dirección: si el secreto trae "Nombre <correo>", el nombre se ignora y el remitente
# siempre se muestra con el nombre descriptivo del portal.
BREVO_REMITENTE = parseaddr(os.getenv("BREVO_REMITENTE", "").strip())[1]
NOMBRE_REMITENTE = "Calidad de afiliaciones"
# URL pública para armar enlaces; en producción llega desde GitHub (workflow).
URL_PUBLICA = os.getenv("URL_PUBLICA", "http://127.0.0.1:8000").rstrip("/")

logger = logging.getLogger("calidad.correo")


# Paleta del sitio (static/css/acceso.css): el correo se ve como la aplicación.
_C = {
    "fondo": "#FAF8F5", "superficie": "#FFFFFF", "borde": "#E7E1D8", "texto": "#1C1917",
    "suave": "#6B635A", "acento": "#F29111", "cabecera": "#FFF3E2", "cabecera_texto": "#1C1917",
}
_FUENTE = "Inter,system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif"


_MONO = "ui-monospace,'SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"


def _texto_sobre(color: str) -> str:
    """Blanco o tinta según el brillo del color, para que el texto del botón siempre se lea."""
    r, g, b = (int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return "#111827" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#FFFFFF"


# ── Componentes del cuerpo (todo texto de personas se escapa antes de llegar aquí) ──

def titulo(texto: str) -> str:
    return (f'<h1 style="margin:0 0 12px;font-family:{_FUENTE};font-size:22px;line-height:1.3;'
            f'font-weight:700;color:{_C["texto"]};">{html.escape(texto)}</h1>')


def parrafo(contenido_html: str) -> str:
    return f'<p style="margin:0 0 14px;font-size:15px;line-height:1.6;color:{_C["texto"]};">{contenido_html}</p>'


def codigo(valor: str, minutos: int) -> str:
    """Código de un solo uso en grande, con su vencimiento."""
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:6px 0 18px;">'
        f'<tr><td align="center" style="padding:22px 16px;background:{_C["fondo"]};border:1px solid {_C["borde"]};'
        f'border-radius:12px;">'
        f'<div style="font-family:{_MONO};font-size:34px;line-height:1.1;font-weight:700;letter-spacing:10px;'
        f'color:{_C["texto"]};padding-left:10px;">{html.escape(valor)}</div>'
        f'<div style="margin-top:10px;font-size:12px;line-height:1.4;color:{_C["suave"]};">'
        f'Vence en {minutos} minutos &middot; sirve una sola vez</div></td></tr></table>'
    )


def boton(texto: str, url: str) -> str:
    """Botón que respetan Gmail, Outlook y Apple Mail, con el enlace en texto por si el botón no abre."""
    u = html.escape(url, quote=True)
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 14px;"><tr>'
        f'<td style="border-radius:8px;background:{_C["acento"]};">'
        f'<a href="{u}" style="display:inline-block;padding:12px 24px;font-family:{_FUENTE};font-size:15px;'
        f'font-weight:600;line-height:1.2;color:{_texto_sobre(_C["acento"])};text-decoration:none;border-radius:8px;">'
        f'{html.escape(texto)}</a></td></tr></table>'
        f'<p style="margin:0 0 16px;font-size:12px;line-height:1.5;color:{_C["suave"]};word-break:break-all;">'
        f'Si el botón no abre, copia este enlace en el navegador:<br><a href="{u}" style="color:{_C["suave"]};">{u}</a></p>'
    )


def aviso(contenido_html: str) -> str:
    """Recuadro de seguridad (ámbar)."""
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:4px 0 6px;">'
        '<tr><td style="padding:12px 14px;background:#FFF8EB;border-left:3px solid #D97706;border-radius:6px;'
        f'font-size:13px;line-height:1.55;color:{_C["texto"]};">&#128274; {contenido_html}</td></tr></table>'
    )


def documento(asunto: str, contenido: str, previa: str = "") -> str:
    """Marco del correo: vista previa oculta, cabecera con logo y marca, tarjeta y pie con enlace al portal."""
    c = _C
    oculto = (f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">'
              f'{html.escape(previa)}{"&#8204;&nbsp;" * 40}</div>') if previa else ""
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light">'
        f"<title>{html.escape(asunto)}</title></head>"
        f'<body style="margin:0;padding:0;background:{c["fondo"]};-webkit-text-size-adjust:100%;">{oculto}'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{c["fondo"]};padding:32px 12px;">'
        '<tr><td align="center">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:580px;background:{c["superficie"]};'
        f'border:1px solid {c["borde"]};border-radius:14px;overflow:hidden;font-family:{_FUENTE};color:{c["texto"]};'
        'box-shadow:0 1px 2px rgba(16,24,40,.04),0 8px 24px rgba(16,24,40,.06);">'
        f'<tr><td style="height:4px;line-height:4px;font-size:0;background:{c["acento"]};">&nbsp;</td></tr>'
        f'<tr><td style="background:{c["cabecera"]};padding:20px 32px;">'
        f'<img src="{URL_PUBLICA}/static/iconos/apple-touch-icon.png" width="36" height="36" alt="" style="vertical-align:middle;border:0;border-radius:8px;margin-right:12px;">'
        f'<span style="vertical-align:middle;font-size:17px;font-weight:700;letter-spacing:-0.01em;color:{c["cabecera_texto"]};">{NOMBRE_REMITENTE}</span>'
        '</td></tr>'
        f'<tr><td style="padding:30px 32px 14px;font-size:15px;line-height:1.6;color:{c["texto"]};">{contenido}</td></tr>'
        f'<tr><td style="padding:18px 32px 24px;border-top:1px solid {c["borde"]};font-size:12px;line-height:1.6;color:{c["suave"]};">'
        f'Correo automático de <a href="{URL_PUBLICA}" style="color:{c["suave"]};font-weight:600;">{NOMBRE_REMITENTE}</a>. '
        'No respondas a este mensaje. Si no esperabas este correo, puedes ignorarlo con tranquilidad.</td></tr>'
        "</table></td></tr></table></body></html>"
    )


def _previa(texto: str) -> str:
    """Vista previa de la bandeja: el primer párrafo después del saludo."""
    partes = [p.strip() for p in texto.split("\n\n") if p.strip()]
    linea = partes[1] if len(partes) > 1 and partes[0].lower().startswith("hola") else (partes[0] if partes else "")
    return " ".join(linea.split())[:140]


def enviar(destino: str, nombre: str, asunto: str, texto: str, html: str) -> bool:
    if not BREVO_API_KEY or not BREVO_REMITENTE:
        logger.info("[correo local] Para %s | %s\n%s", destino, asunto, texto)
        return False
    cuerpo = json.dumps({
        "sender": {"email": BREVO_REMITENTE, "name": NOMBRE_REMITENTE},
        # Brevo responde 400 si "name" va vacío: sin nombre, solo se manda el correo.
        "to": [{"email": destino, "name": nombre.strip()} if nombre and nombre.strip() else {"email": destino}],
        "subject": asunto,
        "textContent": texto,
        "htmlContent": documento(asunto, html, _previa(texto)),
    }).encode("utf-8")
    pedido = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=cuerpo,
        headers={"api-key": BREVO_API_KEY, "content-type": "application/json", "accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=20) as respuesta:
            return 200 <= respuesta.status < 300
    except urllib.error.HTTPError as e:  # el motivo exacto que da Brevo queda en el log
        try:
            motivo = e.read().decode("utf-8", "replace")[:500]
        except Exception:
            motivo = ""
        logger.error("Brevo no aceptó el correo (HTTP %s): %s", e.code, motivo)
        return False
    except Exception:  # el usuario recibe la misma respuesta genérica igual
        logger.exception("Brevo no aceptó el correo")
        return False
