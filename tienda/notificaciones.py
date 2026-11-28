import base64
import logging
import urllib.parse
import urllib.request

from django.conf import settings

logger = logging.getLogger('tienda.notificaciones')


def construir_mensaje(pedido) -> str:
    cliente = pedido.cliente
    nombre_cliente = str(cliente)
    lineas = [
        f'Nuevo pedido #{pedido.pk}',
        f'Cliente: {nombre_cliente} ({cliente.telefono})',
        f'Dirección: {pedido.direccion_envio}',
    ]
    for detalle in pedido.detalles.select_related('producto').all():
        lineas.append(
            f'- {detalle.cantidad}x {detalle.producto.nombre} ({detalle.talla}) ${detalle.subtotal:.2f}'
        )
    lineas.append(f'Total: ${pedido.total:.2f} MXN')
    return '\n'.join(lineas)


def normalizar_telefono(numero: str) -> str:
    digitos = ''.join(c for c in (numero or '') if c.isdigit())
    if not digitos:
        digitos = ''.join(c for c in getattr(settings, 'NOTIFICACION_TELEFONO', '+528311005278') if c.isdigit())
    if len(digitos) == 10:
        digitos = '52' + digitos
    return digitos


def enlace_whatsapp(pedido, telefono: str = '') -> str:
    destino = normalizar_telefono(telefono or getattr(pedido, 'telefono_whatsapp', ''))
    texto = urllib.parse.quote(construir_mensaje(pedido))
    return f'https://wa.me/{destino}?text={texto}'


def enviar_notificacion_pedido(pedido) -> bool:
    try:
        mensaje = construir_mensaje(pedido)
        sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '')
        token = getattr(settings, 'TWILIO_AUTH_TOKEN', '')
        origen = getattr(settings, 'TWILIO_FROM', '')
        destino = getattr(settings, 'NOTIFICACION_TELEFONO', '+528311005278')
        canal = getattr(settings, 'NOTIFICACION_CANAL', 'whatsapp').lower()

        if not (sid and token and origen):
            logger.info('Credenciales Twilio no configuradas. Pedido #%s:\n%s', pedido.pk, mensaje)
            return False

        to_value = f'whatsapp:{destino}' if canal == 'whatsapp' and not destino.startswith('whatsapp:') else destino
        url = f'https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json'
        payload = urllib.parse.urlencode({
            'From': origen,
            'To': to_value,
            'Body': mensaje,
        }).encode('utf-8')

        credenciales = base64.b64encode(f'{sid}:{token}'.encode('utf-8')).decode('ascii')
        req = urllib.request.Request(
            url,
            data=payload,
            method='POST',
            headers={
                'Authorization': f'Basic {credenciales}',
                'Content-Type': 'application/x-www-form-urlencoded',
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            if 200 <= resp.status < 300:
                pedido.notificado = True
                pedido.save(update_fields=['notificado'])
                logger.info('Notificación enviada (%s) para pedido #%s.', canal, pedido.pk)
                return True
            logger.warning('Respuesta inesperada de Twilio (%s) para pedido #%s.', resp.status, pedido.pk)
            return False
    except Exception as exc:
        logger.warning('Error al notificar pedido #%s: %s', getattr(pedido, 'pk', '?'), exc)
        return False
