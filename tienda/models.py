from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Avg
from django.urls import reverse
from django.utils.text import slugify


class Cliente(models.Model):
    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='cliente',
        verbose_name='usuario',
    )
    telefono = models.CharField('teléfono', max_length=15)
    direccion = models.CharField('dirección', max_length=255, blank=True)
    ciudad = models.CharField('ciudad', max_length=80, blank=True)
    codigo_postal = models.CharField('código postal', max_length=10, blank=True)
    fecha_registro = models.DateTimeField('fecha de registro', auto_now_add=True)

    class Meta:
        ordering = ['-fecha_registro']
        verbose_name = 'cliente'
        verbose_name_plural = 'clientes'

    def __str__(self):
        return self.usuario.get_full_name().strip() or self.usuario.username


class Empleado(models.Model):
    PUESTOS = [
        ('gerente', 'Gerente'),
        ('ventas', 'Ventas'),
        ('almacen', 'Almacén'),
        ('atencion', 'Atención al cliente'),
    ]

    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='empleado',
        verbose_name='usuario',
    )
    puesto = models.CharField('puesto', max_length=20, choices=PUESTOS, default='ventas')
    telefono = models.CharField('teléfono', max_length=15)
    salario = models.DecimalField('salario', max_digits=10, decimal_places=2, default=0)
    fecha_contratacion = models.DateField('fecha de contratación')
    activo = models.BooleanField('activo', default=True)

    class Meta:
        ordering = ['usuario__username']
        verbose_name = 'empleado'
        verbose_name_plural = 'empleados'

    def __str__(self):
        nombre = self.usuario.get_full_name().strip() or self.usuario.username
        return f'{nombre} ({self.get_puesto_display()})'


class Producto(models.Model):
    GENEROS = [
        ('H', 'Hombre'),
        ('M', 'Mujer'),
        ('U', 'Unisex'),
    ]
    CATEGORIAS = [
        ('camiseta', 'Camiseta'),
        ('camisa', 'Camisa'),
        ('hoodie', 'Hoodie'),
        ('sudadera', 'Sudadera'),
        ('jogger', 'Jogger'),
        ('leggings', 'Leggings'),
        ('top', 'Top'),
        ('vestido', 'Vestido'),
    ]

    nombre = models.CharField('nombre', max_length=120)
    slug = models.SlugField('slug', max_length=140, unique=True, blank=True)
    descripcion = models.TextField('descripción', blank=True)
    precio = models.DecimalField('precio', max_digits=8, decimal_places=2)
    genero = models.CharField('género', max_length=1, choices=GENEROS, default='U')
    categoria = models.CharField('categoría', max_length=20, choices=CATEGORIAS, default='camiseta')
    imagen_url = models.URLField('URL de imagen', max_length=500)
    tallas = models.CharField('tallas disponibles', max_length=50, default='S,M,L,XL')
    stock = models.PositiveIntegerField('stock', default=0)
    destacado = models.BooleanField('destacado', default=False)
    activo = models.BooleanField('activo', default=True)
    creado = models.DateTimeField('creado', auto_now_add=True)

    class Meta:
        ordering = ['-creado']
        verbose_name = 'producto'
        verbose_name_plural = 'productos'

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.nombre) or 'producto'
            slug_candidato = base
            contador = 2
            while Producto.objects.filter(slug=slug_candidato).exclude(pk=self.pk).exists():
                slug_candidato = f'{base}-{contador}'
                contador += 1
            self.slug = slug_candidato
        super().save(*args, **kwargs)

    def lista_tallas(self):
        return [t.strip() for t in self.tallas.split(',') if t.strip()]

    def calificacion_promedio(self):
        res = self.resenas.filter(aprobada=True).aggregate(prom=Avg('calificacion'))['prom']
        if res is None:
            return None
        return round(res, 1)

    def get_absolute_url(self):
        return reverse('producto_detalle', args=[self.slug])


class Pedido(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('en_proceso', 'En proceso'),
        ('enviado', 'Enviado'),
        ('entregado', 'Entregado'),
        ('cancelado', 'Cancelado'),
    ]

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name='pedidos',
        verbose_name='cliente',
    )
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pedidos_atendidos',
        verbose_name='empleado',
    )
    fecha = models.DateTimeField('fecha', auto_now_add=True)
    estado = models.CharField('estado', max_length=20, choices=ESTADOS, default='pendiente')
    direccion_envio = models.CharField('dirección de envío', max_length=255)
    telefono_whatsapp = models.CharField('WhatsApp destino', max_length=20, blank=True, default='528311005278')
    notas = models.TextField('notas', blank=True)
    total = models.DecimalField('total', max_digits=10, decimal_places=2, default=0)
    notificado = models.BooleanField('notificado', default=False)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'pedido'
        verbose_name_plural = 'pedidos'

    def __str__(self):
        return f'Pedido #{self.pk} - {self.cliente}'

    def recalcular_total(self):
        total = sum((d.subtotal for d in self.detalles.all()), Decimal('0.00'))
        self.total = total
        Pedido.objects.filter(pk=self.pk).update(total=total)
        return total

    def save(self, *args, **kwargs):
        estado_anterior = None
        update_fields = kwargs.get('update_fields')
        verificar_estado = self.pk is not None and (update_fields is None or 'estado' in update_fields)
        if verificar_estado:
            estado_anterior = Pedido.objects.filter(pk=self.pk).values_list('estado', flat=True).first()

        with transaction.atomic():
            super().save(*args, **kwargs)
            if verificar_estado and estado_anterior is not None and estado_anterior != self.estado:
                if estado_anterior != 'cancelado' and self.estado == 'cancelado':
                    for detalle in self.detalles.select_related('producto').all():
                        prod = Producto.objects.select_for_update().get(pk=detalle.producto_id)
                        prod.stock += detalle.cantidad
                        prod.save(update_fields=['stock'])
                elif estado_anterior == 'cancelado' and self.estado != 'cancelado':
                    for detalle in self.detalles.select_related('producto').all():
                        prod = Producto.objects.select_for_update().get(pk=detalle.producto_id)
                        prod.stock = max(0, prod.stock - detalle.cantidad)
                        prod.save(update_fields=['stock'])


class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name='detalles',
        verbose_name='pedido',
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        verbose_name='producto',
    )
    talla = models.CharField('talla', max_length=5)
    cantidad = models.PositiveIntegerField('cantidad', default=1, validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField('precio unitario', max_digits=8, decimal_places=2, blank=True)

    class Meta:
        verbose_name = 'detalle de pedido'
        verbose_name_plural = 'detalles de pedido'

    def __str__(self):
        return f'{self.cantidad}x {self.producto.nombre} ({self.talla})'

    @property
    def subtotal(self):
        precio = self.precio_unitario if self.precio_unitario is not None else Decimal('0.00')
        return precio * self.cantidad

    def save(self, *args, **kwargs):
        if self.precio_unitario is None:
            self.precio_unitario = self.producto.precio
        super().save(*args, **kwargs)
        self.pedido.recalcular_total()

    def delete(self, *args, **kwargs):
        pedido = self.pedido
        resultado = super().delete(*args, **kwargs)
        pedido.recalcular_total()
        return resultado


class Resena(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name='resenas',
        verbose_name='producto',
    )
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.CASCADE,
        related_name='resenas',
        verbose_name='cliente',
    )
    calificacion = models.PositiveSmallIntegerField(
        'calificación',
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comentario = models.TextField('comentario')
    fecha = models.DateTimeField('fecha', auto_now_add=True)
    aprobada = models.BooleanField('aprobada', default=True)

    class Meta:
        unique_together = ('producto', 'cliente')
        ordering = ['-fecha']
        verbose_name = 'reseña'
        verbose_name_plural = 'reseñas'

    def __str__(self):
        return f'{self.producto.nombre} - {self.calificacion}/5'

    @property
    def estrellas(self):
        return '★' * self.calificacion + '☆' * (5 - self.calificacion)


class MensajeContacto(models.Model):
    nombre = models.CharField('nombre', max_length=120)
    correo = models.EmailField('correo electrónico')
    mensaje = models.TextField('mensaje')
    fecha = models.DateTimeField('fecha', auto_now_add=True)
    leido = models.BooleanField('leído', default=False)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'mensaje de contacto'
        verbose_name_plural = 'mensajes de contacto'

    def __str__(self):
        return f'{self.nombre} ({self.correo})'
