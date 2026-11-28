from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import ProtectedError, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import empleado_requerido
from .forms import PedidoEstadoForm
from .models import Cliente, Pedido, Producto, Resena
from .notificaciones import enlace_whatsapp, enviar_notificacion_pedido
from .panel_config import MODELOS, puede, valor_columna


def _menu_panel(user):
    items = []
    for slug, cfg in MODELOS.items():
        if puede(user, slug, 'ver'):
            items.append({'slug': slug, 'titulo': cfg['titulo']})
    return items


def _obtener_config_o_404(slug):
    if slug not in MODELOS:
        raise Http404('Sección no encontrada.')
    return MODELOS[slug]


@empleado_requerido
def dashboard(request):
    ahora = timezone.localtime(timezone.now())
    pedidos_mes = Pedido.objects.filter(
        fecha__year=ahora.year,
        fecha__month=ahora.month,
    ).exclude(estado='cancelado')
    ventas_mes = pedidos_mes.aggregate(total=Sum('total'))['total'] or Decimal('0.00')

    context = {
        'menu_panel': _menu_panel(request.user),
        'seccion_activa': 'dashboard',
        'pedidos_pendientes': Pedido.objects.filter(estado='pendiente').count(),
        'ventas_mes': ventas_mes,
        'total_clientes': Cliente.objects.count(),
        'stock_bajo': Producto.objects.filter(stock__lt=5, activo=True).count(),
        'ultimos_pedidos': Pedido.objects.select_related('cliente__usuario', 'empleado__usuario')[:8],
        'ultimas_resenas': Resena.objects.select_related('producto', 'cliente__usuario')[:5],
    }
    return render(request, 'panel/dashboard.html', context)


@empleado_requerido
def lista(request, slug):
    cfg = _obtener_config_o_404(slug)
    if not puede(request.user, slug, 'ver'):
        raise PermissionDenied('No tienes permiso para ver esta sección.')

    qs = cfg['modelo'].objects.all()
    q = request.GET.get('q', '').strip()
    if q and cfg['busqueda']:
        filtro = Q()
        for campo in cfg['busqueda']:
            if campo == 'id':
                if q.isdigit():
                    filtro |= Q(id=int(q))
            else:
                filtro |= Q(**{f'{campo}__icontains': q})
        qs = qs.filter(filtro)

    paginador = Paginator(qs, 20)
    pagina = paginador.get_page(request.GET.get('page'))

    filas = [
        {
            'obj': obj,
            'valores': [valor_columna(obj, ruta) for _, ruta in cfg['columnas']],
        }
        for obj in pagina.object_list
    ]

    context = {
        'menu_panel': _menu_panel(request.user),
        'seccion_activa': slug,
        'slug': slug,
        'titulo': cfg['titulo'],
        'encabezados': [etiqueta for etiqueta, _ in cfg['columnas']],
        'filas': filas,
        'pagina': pagina,
        'q': q,
        'puede_crear': puede(request.user, slug, 'crear'),
        'puede_editar': puede(request.user, slug, 'editar'),
        'puede_eliminar': puede(request.user, slug, 'eliminar'),
    }
    return render(request, 'panel/lista.html', context)


@empleado_requerido
def crear(request, slug):
    cfg = _obtener_config_o_404(slug)
    if not puede(request.user, slug, 'crear'):
        raise PermissionDenied('No tienes permiso para crear registros en esta sección.')

    form_cls = cfg['form']
    if request.method == 'POST':
        form = form_cls(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'{cfg["titulo"]}: registro creado.')
            return redirect('panel_lista', slug=slug)
    else:
        form = form_cls()

    return render(
        request,
        'panel/form.html',
        {
            'menu_panel': _menu_panel(request.user),
            'seccion_activa': slug,
            'slug': slug,
            'titulo': f'Nuevo registro — {cfg["titulo"]}',
            'form': form,
        },
    )


@empleado_requerido
def editar(request, slug, pk):
    cfg = _obtener_config_o_404(slug)
    if not puede(request.user, slug, 'editar'):
        raise PermissionDenied('No tienes permiso para editar registros en esta sección.')

    obj = get_object_or_404(cfg['modelo'], pk=pk)
    form_cls = cfg['form']
    if request.method == 'POST':
        form = form_cls(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, f'{cfg["titulo"]}: registro actualizado.')
            return redirect('panel_lista', slug=slug)
    else:
        form = form_cls(instance=obj)

    return render(
        request,
        'panel/form.html',
        {
            'menu_panel': _menu_panel(request.user),
            'seccion_activa': slug,
            'slug': slug,
            'titulo': f'Editar — {cfg["titulo"]}',
            'form': form,
            'obj': obj,
        },
    )


@empleado_requerido
def eliminar(request, slug, pk):
    cfg = _obtener_config_o_404(slug)
    if not puede(request.user, slug, 'eliminar'):
        raise PermissionDenied('No tienes permiso para eliminar registros en esta sección.')

    obj = get_object_or_404(cfg['modelo'], pk=pk)
    if request.method == 'POST':
        try:
            if hasattr(obj, 'usuario') and obj.usuario_id:
                obj.usuario.delete()
            else:
                obj.delete()
            messages.success(request, 'Registro eliminado.')
        except ProtectedError:
            messages.error(request, 'No se puede eliminar: tiene registros relacionados.')
        return redirect('panel_lista', slug=slug)

    return render(
        request,
        'panel/confirmar_eliminar.html',
        {
            'menu_panel': _menu_panel(request.user),
            'seccion_activa': slug,
            'slug': slug,
            'titulo': f'Eliminar — {cfg["titulo"]}',
            'obj': obj,
        },
    )


@empleado_requerido
def pedido_detalle(request, pk):
    if not puede(request.user, 'pedidos', 'ver'):
        raise PermissionDenied('No tienes permiso para ver pedidos.')

    pedido = get_object_or_404(
        Pedido.objects.select_related('cliente__usuario', 'empleado__usuario').prefetch_related('detalles__producto'),
        pk=pk,
    )
    puede_editar = puede(request.user, 'pedidos', 'editar')
    form = None

    if puede_editar:
        if request.method == 'POST':
            form = PedidoEstadoForm(request.POST, instance=pedido)
            if form.is_valid():
                form.save()
                messages.success(request, f'Pedido #{pedido.pk} actualizado.')
                return redirect('panel_pedido_detalle', pk=pedido.pk)
        else:
            form = PedidoEstadoForm(instance=pedido)

    return render(
        request,
        'panel/pedido_detalle.html',
        {
            'menu_panel': _menu_panel(request.user),
            'seccion_activa': 'pedidos',
            'pedido': pedido,
            'form': form,
            'puede_editar': puede_editar,
            'whatsapp_url': enlace_whatsapp(pedido),
            'es_superusuario': request.user.is_superuser,
        },
    )


@empleado_requerido
@require_POST
def reenviar_notificacion(request, pk):
    if not puede(request.user, 'pedidos', 'editar'):
        raise PermissionDenied('No tienes permiso para notificar pedidos.')
    pedido = get_object_or_404(Pedido, pk=pk)
    enviado = enviar_notificacion_pedido(pedido)
    if enviado:
        messages.success(request, f'Notificación enviada para el pedido #{pedido.pk}.')
    else:
        messages.warning(
            request,
            'Sin credenciales Twilio activas; se registró en notificaciones.log. Usa el botón de WhatsApp si deseas enviarlo manualmente.',
        )
    return redirect('panel_pedido_detalle', pk=pedido.pk)
