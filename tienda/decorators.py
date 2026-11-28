from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def es_personal(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    try:
        return bool(user.empleado and user.empleado.activo)
    except Exception:
        return False


def es_cliente_activo(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    try:
        return bool(user.cliente)
    except Exception:
        return False


def empleado_requerido(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not es_personal(request.user):
            raise PermissionDenied('Se requiere perfil de empleado o superusuario.')
        return view_func(request, *args, **kwargs)

    return _wrapped
