from django.contrib import admin

from .models import (
    Cliente,
    DetallePedido,
    Empleado,
    MensajeContacto,
    Pedido,
    Producto,
    Resena,
)


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'telefono', 'ciudad', 'fecha_registro')
    search_fields = ('usuario__username', 'usuario__first_name', 'usuario__last_name', 'usuario__email', 'telefono')


@admin.register(Empleado)
class EmpleadoAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'puesto', 'telefono', 'salario', 'fecha_contratacion', 'activo')
    list_filter = ('puesto', 'activo')
    search_fields = ('usuario__username', 'usuario__first_name', 'usuario__last_name', 'telefono')


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'genero', 'categoria', 'precio', 'stock', 'destacado', 'activo')
    list_filter = ('genero', 'categoria', 'destacado', 'activo')
    search_fields = ('nombre', 'slug', 'descripcion')
    prepopulated_fields = {'slug': ('nombre',)}


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'empleado', 'estado', 'total', 'notificado', 'fecha')
    list_filter = ('estado', 'notificado')
    search_fields = ('id', 'cliente__usuario__username', 'cliente__usuario__first_name', 'direccion_envio')
    inlines = [DetallePedidoInline]


@admin.register(DetallePedido)
class DetallePedidoAdmin(admin.ModelAdmin):
    list_display = ('pedido', 'producto', 'talla', 'cantidad', 'precio_unitario')
    search_fields = ('pedido__id', 'producto__nombre')


@admin.register(Resena)
class ResenaAdmin(admin.ModelAdmin):
    list_display = ('producto', 'cliente', 'calificacion', 'aprobada', 'fecha')
    list_filter = ('calificacion', 'aprobada')
    search_fields = ('producto__nombre', 'cliente__usuario__username', 'comentario')


@admin.register(MensajeContacto)
class MensajeContactoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'correo', 'leido', 'fecha')
    list_filter = ('leido',)
    search_fields = ('nombre', 'correo', 'mensaje')
