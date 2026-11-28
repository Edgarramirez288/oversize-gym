import json
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .decorators import es_cliente_activo, es_personal
from .forms import (
    CheckoutForm,
    ContactoForm,
    PerfilClienteForm,
    RegistroForm,
    ResenaForm,
    ResenaPublicaForm,
)
from .models import DetallePedido, Pedido, Producto, Resena
from .notificaciones import enlace_whatsapp, enviar_notificacion_pedido


def inicio(request):
    productos = Producto.objects.filter(activo=True, destacado=True)[:6]
    resenas = (
        Resena.objects.filter(aprobada=True)
        .select_related('producto', 'cliente__usuario')[:3]
    )
    return render(
        request,
        'tienda/inicio.html',
        {
            'productos': productos,
            'resenas': resenas,
        },
    )


def catalogo(request, genero=None):
    productos = Producto.objects.filter(activo=True)
    if genero == 'H':
        productos = productos.filter(genero__in=['H', 'U'])
        titulo = 'Catálogo Hombre'
    elif genero == 'M':
        productos = productos.filter(genero__in=['M', 'U'])
        titulo = 'Catálogo Mujer'
    else:
        titulo = 'Catálogo Completo'

    categoria = request.GET.get('categoria', '').strip()
    categorias_validas = {c[0] for c in Producto.CATEGORIAS}
    if categoria in categorias_validas:
        productos = productos.filter(categoria=categoria)
    else:
        categoria = ''

    return render(
        request,
        'tienda/catalogo.html',
        {
            'productos': productos,
            'titulo': titulo,
            'genero_actual': genero or 'T',
            'categoria_actual': categoria,
            'categorias': Producto.CATEGORIAS,
        },
    )


def producto_detalle(request, slug):
    producto = get_object_or_404(Producto, slug=slug, activo=True)
    resenas = producto.resenas.filter(aprobada=True).select_related('cliente__usuario')
    es_cliente = es_cliente_activo(request.user)
    form_resena = None

    if es_cliente:
        existente = Resena.objects.filter(producto=producto, cliente=request.user.cliente).first()
        if request.method == 'POST':
            form_resena = ResenaForm(request.POST, instance=existente)
            if form_resena.is_valid():
                Resena.objects.update_or_create(
                    producto=producto,
                    cliente=request.user.cliente,
                    defaults={
                        'calificacion': form_resena.cleaned_data['calificacion'],
                        'comentario': form_resena.cleaned_data['comentario'],
                        'aprobada': True,
                    },
                )
                messages.success(request, 'Reseña guardada.')
                return redirect('producto_detalle', slug=producto.slug)
        else:
            form_resena = ResenaForm(instance=existente)

    return render(
        request,
        'tienda/producto.html',
        {
            'producto': producto,
            'resenas': resenas,
            'form_resena': form_resena,
            'promedio': producto.calificacion_promedio(),
        },
    )


def contacto(request):
    if request.method == 'POST':
        form = ContactoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Mensaje enviado.')
            return redirect('contacto')
    else:
        form = ContactoForm()
    return render(request, 'tienda/contacto.html', {'form': form})


def registro(request):
    if request.user.is_authenticated:
        return redirect('inicio')
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Cuenta creada correctamente.')
            return redirect(next_url or 'pedidos')
    else:
        form = RegistroForm()
    return render(
        request,
        'tienda/acceso.html',
        {
            'form_registro': form,
            'form_login': AuthenticationForm(request),
            'next': next_url,
        },
    )


class TiendaLoginView(LoginView):
    template_name = 'tienda/acceso.html'
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_login'] = context['form']
        context['form_registro'] = RegistroForm()
        context['next'] = self.get_redirect_url()
        return context

    def get_success_url(self):
        redir = self.get_redirect_url()
        if redir:
            return redir
        if es_personal(self.request.user):
            return reverse('panel_dashboard')
        return reverse('pedidos')


class TiendaLogoutView(LogoutView):
    next_page = 'inicio'


def carrito(request):
    es_cliente = es_cliente_activo(request.user)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect(f"{reverse('login')}?next={reverse('carrito')}")
        if not es_cliente:
            messages.error(request, 'Solo clientes pueden comprar.')
            return redirect('carrito')

        form = CheckoutForm(request.POST)
        if not form.is_valid():
            messages.error(request, 'Revisa los datos de envío y tu carrito.')
            return render(request, 'tienda/carrito.html', {'form': form})

        try:
            items_crudos = json.loads(form.cleaned_data['carrito_json'])
        except (TypeError, ValueError):
            messages.error(request, 'El contenido del carrito no es válido.')
            return redirect('carrito')

        if not isinstance(items_crudos, list) or not items_crudos:
            messages.error(request, 'Tu carrito está vacío.')
            return redirect('carrito')

        lineas_agrupadas = defaultdict(int)
        cantidad_por_producto = defaultdict(int)
        for item in items_crudos:
            if not isinstance(item, dict):
                messages.error(request, 'Formato de artículo inválido.')
                return redirect('carrito')
            try:
                prod_id = int(item.get('id'))
                cantidad = int(item.get('cantidad'))
            except (TypeError, ValueError):
                messages.error(request, 'Cantidad o producto inválido en el carrito.')
                return redirect('carrito')
            talla = str(item.get('talla', '')).strip()
            if cantidad < 1 or cantidad > 20 or not talla:
                messages.error(request, 'Cada artículo debe tener talla válida y cantidad entre 1 y 20.')
                return redirect('carrito')
            lineas_agrupadas[(prod_id, talla)] += cantidad
            cantidad_por_producto[prod_id] += cantidad

        with transaction.atomic():
            productos_db = {
                p.id: p
                for p in Producto.objects.select_for_update().filter(
                    id__in=cantidad_por_producto.keys(),
                    activo=True,
                )
            }

            if len(productos_db) != len(cantidad_por_producto):
                messages.error(request, 'Uno o más productos ya no están disponibles.')
                return redirect('carrito')

            for (prod_id, talla), cant in lineas_agrupadas.items():
                producto = productos_db[prod_id]
                if talla not in producto.lista_tallas():
                    messages.error(request, f'Talla {talla} no disponible para {producto.nombre}.')
                    return redirect('carrito')

            for prod_id, cant_total in cantidad_por_producto.items():
                producto = productos_db[prod_id]
                if producto.stock < cant_total:
                    messages.error(
                        request,
                        f'Stock insuficiente para {producto.nombre} (disponible: {producto.stock}).',
                    )
                    return redirect('carrito')

            pedido = Pedido.objects.create(
                cliente=request.user.cliente,
                direccion_envio=form.cleaned_data['direccion_envio'].strip(),
                telefono_whatsapp=form.cleaned_data['telefono_whatsapp'],
                notas=form.cleaned_data.get('notas', '').strip(),
            )

            for (prod_id, talla), cant in lineas_agrupadas.items():
                producto = productos_db[prod_id]
                DetallePedido.objects.create(
                    pedido=pedido,
                    producto=producto,
                    talla=talla,
                    cantidad=cant,
                    precio_unitario=producto.precio,
                )
                producto.stock -= cant
                producto.save(update_fields=['stock'])

            pedido.recalcular_total()
            transaction.on_commit(lambda: enviar_notificacion_pedido(pedido))

        return redirect(f"{reverse('pedido_detalle', args=[pedido.pk])}?nuevo=1")

    inicial = {}
    if es_cliente:
        c = request.user.cliente
        partes_dir = [p for p in [c.direccion, c.ciudad, c.codigo_postal] if p]
        inicial['direccion_envio'] = ', '.join(partes_dir)
    form = CheckoutForm(initial=inicial) if es_cliente else None
    return render(request, 'tienda/carrito.html', {'form': form})


def nosotros(request):
    return render(request, 'tienda/nosotros.html')


def resenas(request):
    base = Resena.objects.filter(aprobada=True).select_related('producto', 'cliente__usuario')

    total = base.count()
    promedio = base.aggregate(prom=Avg('calificacion'))['prom']
    promedio = round(promedio, 1) if promedio is not None else None
    conteos = {fila['calificacion']: fila['n'] for fila in base.values('calificacion').annotate(n=Count('id'))}
    distribucion = [
        {
            'estrellas': e,
            'cantidad': conteos.get(e, 0),
            'porcentaje': round(conteos.get(e, 0) * 100 / total) if total else 0,
        }
        for e in range(5, 0, -1)
    ]

    qs = base
    producto_slug = request.GET.get('producto', '').strip()
    if producto_slug and Producto.objects.filter(slug=producto_slug, activo=True).exists():
        qs = qs.filter(producto__slug=producto_slug)
    else:
        producto_slug = ''
    calificacion = request.GET.get('calificacion', '').strip()
    if calificacion in {'1', '2', '3', '4', '5'}:
        qs = qs.filter(calificacion=int(calificacion))
    else:
        calificacion = ''

    pagina = Paginator(qs, 12).get_page(request.GET.get('page'))

    form = None
    if es_cliente_activo(request.user):
        if request.method == 'POST':
            form = ResenaPublicaForm(request.POST)
            if form.is_valid():
                Resena.objects.update_or_create(
                    producto=form.cleaned_data['producto'],
                    cliente=request.user.cliente,
                    defaults={
                        'calificacion': form.cleaned_data['calificacion'],
                        'comentario': form.cleaned_data['comentario'],
                        'aprobada': True,
                    },
                )
                messages.success(request, 'Reseña guardada.')
                return redirect('resenas')
        else:
            inicial = {}
            if producto_slug:
                inicial['producto'] = Producto.objects.filter(slug=producto_slug).first()
            form = ResenaPublicaForm(initial=inicial)

    filtros_extra = ''
    if producto_slug:
        filtros_extra += f'&producto={producto_slug}'
    if calificacion:
        filtros_extra += f'&calificacion={calificacion}'

    return render(
        request,
        'tienda/resenas.html',
        {
            'pagina': pagina,
            'total': total,
            'promedio': promedio,
            'distribucion': distribucion,
            'productos': Producto.objects.filter(activo=True).order_by('nombre'),
            'producto_actual': producto_slug,
            'calificacion_actual': calificacion,
            'filtros_extra': filtros_extra,
            'form': form,
        },
    )


@login_required
def pedidos(request, pk=None):
    if not es_cliente_activo(request.user):
        if es_personal(request.user):
            if pk is not None:
                return redirect('panel_pedido_detalle', pk=pk)
            return redirect('panel_dashboard')
        return redirect('inicio')

    cliente = request.user.cliente
    if request.method == 'POST':
        form = PerfilClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, 'Datos actualizados.')
            return redirect(request.path)
    else:
        form = PerfilClienteForm(instance=cliente)

    lista_pedidos = cliente.pedidos.prefetch_related('detalles__producto').all()
    pedido_sel = None
    whatsapp_url = None
    if pk is not None:
        pedido_sel = get_object_or_404(
            cliente.pedidos.prefetch_related('detalles__producto'),
            pk=pk,
        )
        whatsapp_url = enlace_whatsapp(pedido_sel)

    return render(
        request,
        'tienda/pedidos.html',
        {
            'form': form,
            'pedidos': lista_pedidos,
            'pedido_sel': pedido_sel,
            'whatsapp_url': whatsapp_url,
            'nuevo': request.GET.get('nuevo') == '1',
        },
    )


@login_required
@require_POST
def cancelar_pedido(request, pk):
    if not es_cliente_activo(request.user):
        raise Http404('No encontrado.')
    pedido = get_object_or_404(Pedido, pk=pk, cliente=request.user.cliente)
    if pedido.estado != 'pendiente':
        messages.error(request, 'Solo se pueden cancelar pedidos pendientes.')
    else:
        pedido.estado = 'cancelado'
        pedido.save()
        messages.success(request, f'Pedido #{pedido.pk} cancelado.')
    return redirect('pedido_detalle', pk=pedido.pk)
