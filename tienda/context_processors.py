from .decorators import es_cliente_activo, es_personal


def rol_usuario(request):
    user = getattr(request, 'user', None)
    return {
        'es_personal': es_personal(user),
        'es_cliente': es_cliente_activo(user),
    }
