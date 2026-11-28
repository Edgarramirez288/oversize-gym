from datetime import date, datetime

from django.utils import timezone

from .forms import (
    ClientePanelForm,
    DetallePedidoForm,
    EmpleadoPanelForm,
    MensajePanelForm,
    PedidoPanelForm,
    ProductoForm,
    ResenaPanelForm,
)
from .models import (
    Cliente,
    DetallePedido,
    Empleado,
    MensajeContacto,
    Pedido,
    Producto,
    Resena,
)

TODAS_ACCIONES = {'ver', 'crear', 'editar', 'eliminar'}

MODELOS = {
    'productos': {
        'modelo': Producto,
        'form': ProductoForm,
        'titulo': 'Productos',
        'columnas': [
            ('Nombre', 'nombre'),
            ('Género', 'genero'),
            ('Categoría', 'categoria'),
            ('Precio', 'precio'),
            ('Stock', 'stock'),
            ('Activo', 'activo'),
        ],
        'busqueda': ['nombre', 'categoria', 'descripcion'],
        'permisos_empleado': {'ver', 'editar'},
    },
    'pedidos': {
        'modelo': Pedido,
        'form': PedidoPanelForm,
        'titulo': 'Pedidos',
        'columnas': [
            ('ID', 'id'),
            ('Cliente', 'cliente'),
            ('Fecha', 'fecha'),
            ('Estado', 'estado'),
            ('Total', 'total'),
            ('Empleado', 'empleado'),
            ('Notificado', 'notificado'),
        ],
        'busqueda': ['id', 'cliente__usuario__username', 'cliente__usuario__first_name', 'direccion_envio'],
        'permisos_empleado': {'ver', 'editar'},
    },
    'detalles': {
        'modelo': DetallePedido,
        'form': DetallePedidoForm,
        'titulo': 'Detalles de pedido',
        'columnas': [
            ('Pedido', 'pedido'),
            ('Producto', 'producto'),
            ('Talla', 'talla'),
            ('Cantidad', 'cantidad'),
            ('Precio unitario', 'precio_unitario'),
        ],
        'busqueda': ['pedido__id', 'producto__nombre', 'talla'],
        'permisos_empleado': {'ver'},
    },
    'clientes': {
        'modelo': Cliente,
        'form': ClientePanelForm,
        'titulo': 'Clientes',
        'columnas': [
            ('Usuario', 'usuario.username'),
            ('Correo', 'usuario.email'),
            ('Teléfono', 'telefono'),
            ('Ciudad', 'ciudad'),
            ('Registro', 'fecha_registro'),
        ],
        'busqueda': ['usuario__username', 'usuario__first_name', 'usuario__email', 'telefono', 'ciudad'],
        'permisos_empleado': {'ver'},
    },
    'empleados': {
        'modelo': Empleado,
        'form': EmpleadoPanelForm,
        'titulo': 'Empleados',
        'columnas': [
            ('Usuario', 'usuario.username'),
            ('Puesto', 'puesto'),
            ('Teléfono', 'telefono'),
            ('Contratación', 'fecha_contratacion'),
            ('Activo', 'activo'),
        ],
        'busqueda': ['usuario__username', 'usuario__first_name', 'puesto', 'telefono'],
        'permisos_empleado': set(),
    },
    'resenas': {
        'modelo': Resena,
        'form': ResenaPanelForm,
        'titulo': 'Reseñas',
        'columnas': [
            ('Producto', 'producto'),
            ('Cliente', 'cliente'),
            ('Calificación', 'calificacion'),
            ('Fecha', 'fecha'),
            ('Aprobada', 'aprobada'),
        ],
        'busqueda': ['producto__nombre', 'cliente__usuario__username', 'comentario'],
        'permisos_empleado': {'ver', 'editar', 'eliminar'},
    },
    'mensajes': {
        'modelo': MensajeContacto,
        'form': MensajePanelForm,
        'titulo': 'Mensajes',
        'columnas': [
            ('Nombre', 'nombre'),
            ('Correo', 'correo'),
            ('Fecha', 'fecha'),
            ('Leído', 'leido'),
        ],
        'busqueda': ['nombre', 'correo', 'mensaje'],
        'permisos_empleado': {'ver', 'editar'},
    },
}


def puede(user, slug: str, accion: str) -> bool:
    if slug not in MODELOS or not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return accion in TODAS_ACCIONES
    try:
        if user.empleado and user.empleado.activo:
            return accion in MODELOS[slug]['permisos_empleado']
    except Exception:
        return False
    return False


def valor_columna(obj, ruta: str) -> str:
    actual = obj
    partes = ruta.split('.')
    for idx, parte in enumerate(partes):
        if actual is None:
            return '—'
        display_fn = getattr(actual, f'get_{parte}_display', None)
        if idx == len(partes) - 1 and callable(display_fn):
            actual = display_fn()
        else:
            actual = getattr(actual, parte, None)
            if callable(actual):
                actual = actual()
    if actual is None or actual == '':
        return '—'
    if isinstance(actual, bool):
        return 'Sí' if actual else 'No'
    if isinstance(actual, datetime):
        return timezone.localtime(actual).strftime('%d/%m/%Y %H:%M')
    if isinstance(actual, date):
        return actual.strftime('%d/%m/%Y')
    return str(actual)
