from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from tienda.models import Cliente, DetallePedido, Empleado, Producto, Resena

PRODUCTOS_INICIALES = [
    # Camisetas (8)
    {
        'nombre': 'Black Pump Oversize',
        'precio': Decimal('450.00'),
        'genero': 'U',
        'categoria': 'camiseta',
        'imagen_url': 'https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': True,
        'descripcion': 'Camiseta oversize negra con estampado minimalista para entrenamiento diario.',
    },
    {
        'nombre': 'White Ghost Oversize',
        'precio': Decimal('450.00'),
        'genero': 'U',
        'categoria': 'camiseta',
        'imagen_url': 'https://imgs.search.brave.com/Y0ceAZh4A5M21c70oVSXTaVTU4Fu9tjmNWiMa0r5e9M/rs:fit:860:0:0:0/g:ce/aHR0cHM6Ly9pbWFn/ZS5obS5jb20vYXNz/ZXRzL2htL2RmLzE2/L2RmMTZhMjliMGZl/NjRiOTg0ZWMyMjU4/ZTgwOGE0Mzk4MjE4/ZDM0MjYuanBn',
        'tallas': 'S,M,L,XL',
        'destacado': True,
        'descripcion': 'Camiseta oversize blanca de corte amplio y algodón transpirable.',
    },
    {
        'nombre': 'Steel Grey Oversize',
        'precio': Decimal('480.00'),
        'genero': 'U',
        'categoria': 'camiseta',
        'imagen_url': 'https://imgs.search.brave.com/bU7LCwCvNiKzzlHakGxT0gLiwBgX186sVzJEl_nlOLA/rs:fit:860:0:0:0/g:ce/aHR0cHM6Ly9pbWFn/ZS5obS5jb20vYXNz/ZXRzL2htLzE1Lzhl/LzE1OGU3YWRkOTA3/Y2E3ZDY0ZjUyMDU1/ZmZjODlmOWZhNDk0/ZjYzNTcuanBn',
        'tallas': 'S,M,L,XL',
        'destacado': True,
        'descripcion': 'Camiseta gris acero de algodón pesado con caída estructurada.',
    },
    {
        'nombre': 'Relaxed Fit Tee — Negro',
        'precio': Decimal('349.00'),
        'genero': 'H',
        'categoria': 'camiseta',
        'imagen_url': 'https://images.unsplash.com/photo-1618354691373-d851c5c3a990?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L,XL',
        'destacado': False,
        'descripcion': 'Camiseta negra de corte relajado con detalle discreto en el pecho.',
    },
    {
        'nombre': 'Graphic Print Tee — Negro',
        'precio': Decimal('399.00'),
        'genero': 'H',
        'categoria': 'camiseta',
        'imagen_url': 'https://images.unsplash.com/photo-1503341504253-dff4815485f1?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Camiseta negra con estampado gráfico frontal y ajuste amplio.',
    },
    {
        'nombre': 'Oversized Tee — Blanco',
        'precio': Decimal('379.00'),
        'genero': 'H',
        'categoria': 'camiseta',
        'imagen_url': 'https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL,XXL',
        'destacado': False,
        'descripcion': 'Camiseta blanca lisa de cuello redondo reforzado.',
    },
    {
        'nombre': 'Minimal Print Tee — Blanco',
        'precio': Decimal('369.00'),
        'genero': 'U',
        'categoria': 'camiseta',
        'imagen_url': 'https://images.unsplash.com/photo-1529374255404-311a2a4f1fd9?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L,XL',
        'destacado': False,
        'descripcion': 'Camiseta blanca de algodón suave con estampado tipográfico mínimo.',
    },
    {
        'nombre': 'Graphic Print Tee — Crema',
        'precio': Decimal('399.00'),
        'genero': 'U',
        'categoria': 'camiseta',
        'imagen_url': 'https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Camiseta en tono crema con estampado gráfico azul y corte holgado.',
    },
    # Camisas (4)
    {
        'nombre': 'Boxy Oversize Shirt — Negro',
        'precio': Decimal('579.00'),
        'genero': 'H',
        'categoria': 'camisa',
        'imagen_url': 'https://imgs.search.brave.com/Ay5ZNk-_qV9KUIJmcsTYN6ItumY6JdqVbzHZywhDhG4/rs:fit:860:0:0:0/g:ce/aHR0cHM6Ly9pbWFn/ZS5obS5jb20vYXNz/ZXRzL2htL2YwLzE1/L2YwMTU0YTVlOGY4/NzY3NDE4MzJlOWJm/ZjlhZmEzMzVjZjQ3/M2FiN2MuanBn',
        'tallas': 'S,M,L,XL',
        'destacado': True,
        'descripcion': 'Camisa negra de manga corta, botones frontales y corte cuadrado oversize.',
    },
    {
        'nombre': 'Linen Blend Shirt — Azul Gris',
        'precio': Decimal('599.00'),
        'genero': 'H',
        'categoria': 'camisa',
        'imagen_url': 'https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Camisa de manga larga en tono azul grisáceo con textura ligera.',
    },
    {
        'nombre': 'Oversized Blouse — Blanca Floral',
        'precio': Decimal('429.00'),
        'genero': 'M',
        'categoria': 'camisa',
        'imagen_url': 'https://images.unsplash.com/photo-1564257631407-4deb1f99d992?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L,XL',
        'destacado': False,
        'descripcion': 'Blusa blanca de manga corta con botones y delicado bordado floral.',
    },
    {
        'nombre': 'Relaxed Short Shirt — Casual',
        'precio': Decimal('529.00'),
        'genero': 'H',
        'categoria': 'camisa',
        'imagen_url': 'https://cdn.dummyjson.com/product-images/mens-shirts/man-short-sleeve-shirt/1.webp',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Camisa casual de manga corta y caída relajada para clima cálido.',
    },
    # Hoodies (3)
    {
        'nombre': 'Heavyweight Hoodie — Arena',
        'precio': Decimal('799.00'),
        'genero': 'U',
        'categoria': 'hoodie',
        'imagen_url': 'https://images.unsplash.com/photo-1578768079052-aa76e52ff62e?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': True,
        'descripcion': 'Hoodie unisex de felpa pesada en tono arena con capucha y bolsillo canguro.',
    },
    {
        'nombre': 'Cropped Gym Hoodie — Amarillo',
        'precio': Decimal('689.00'),
        'genero': 'M',
        'categoria': 'hoodie',
        'imagen_url': 'https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Hoodie corto deportivo en amarillo mostaza de corte amplio.',
    },
    {
        'nombre': 'Essential Zip Jacket — Terracota',
        'precio': Decimal('769.00'),
        'genero': 'U',
        'categoria': 'hoodie',
        'imagen_url': 'https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Chamarra bomber deportiva ligera con cierre completo en tono terracota.',
    },
    # Sudaderas (3)
    {
        'nombre': 'Drop Shoulder Sweatshirt — Blanco',
        'precio': Decimal('639.00'),
        'genero': 'U',
        'categoria': 'sudadera',
        'imagen_url': 'https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L,XL',
        'destacado': True,
        'descripcion': 'Sudadera blanca cuello redondo de felpa suave y corte oversize.',
    },
    {
        'nombre': 'French Terry Crewneck — Gris Salvia',
        'precio': Decimal('619.00'),
        'genero': 'H',
        'categoria': 'sudadera',
        'imagen_url': 'https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Sudadera de algodón french terry transpirable en tono gris salvia.',
    },
    {
        'nombre': 'Crewneck Essential — Colores Básicos',
        'precio': Decimal('629.00'),
        'genero': 'U',
        'categoria': 'sudadera',
        'imagen_url': 'https://images.unsplash.com/photo-1562157873-818bc0726f68?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Sudadera clásica de algodón pesado disponible en tonos neutros.',
    },
    # Joggers (3)
    {
        'nombre': 'Heavy Fleece Jogger — Gris Azul',
        'precio': Decimal('679.00'),
        'genero': 'U',
        'categoria': 'jogger',
        'imagen_url': 'https://images.unsplash.com/photo-1506629082955-511b1aa562c8?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Jogger de felpa gruesa en tono gris azulado con cintura elástica y bolsillos.',
    },
    {
        'nombre': 'Relaxed Track Pant — Gris',
        'precio': Decimal('629.00'),
        'genero': 'H',
        'categoria': 'jogger',
        'imagen_url': 'https://images.unsplash.com/photo-1544441893-675973e31985?w=600&h=750&fit=crop',
        'tallas': 'S,M,L,XL',
        'destacado': False,
        'descripcion': 'Pantalón deportivo gris de corte recto y tela ligera.',
    },
    {
        'nombre': 'Urban Tapered Pant — Mezclilla',
        'precio': Decimal('649.00'),
        'genero': 'U',
        'categoria': 'jogger',
        'imagen_url': 'https://images.unsplash.com/photo-1541099649105-f69ad21f3246?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Pantalón urbano de mezclilla con ajuste cónico para uso diario.',
    },
    # Leggings (3)
    {
        'nombre': 'Seamless Leggings — Negro',
        'precio': Decimal('499.00'),
        'genero': 'M',
        'categoria': 'leggings',
        'imagen_url': 'https://images.unsplash.com/photo-1607914660217-754fdd90041d?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L,XL',
        'destacado': False,
        'descripcion': 'Leggings negros sin costuras de cintura alta para yoga y gimnasio.',
    },
    {
        'nombre': 'Sculpt High-Waist Leggings — Carbón',
        'precio': Decimal('529.00'),
        'genero': 'M',
        'categoria': 'leggings',
        'imagen_url': 'https://images.unsplash.com/photo-1518310383802-640c2de311b2?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Leggings deportivos oscuros de tiro alto con compresión media.',
    },
    {
        'nombre': 'Motion Compression Leggings — Coral',
        'precio': Decimal('519.00'),
        'genero': 'M',
        'categoria': 'leggings',
        'imagen_url': 'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L,XL',
        'destacado': False,
        'descripcion': 'Leggings deportivos en tono coral elásticos para entrenamiento de alta intensidad.',
    },
    # Tops (4)
    {
        'nombre': 'Sports Bra Top — Rosa Lila',
        'precio': Decimal('349.00'),
        'genero': 'M',
        'categoria': 'top',
        'imagen_url': 'https://images.unsplash.com/photo-1706550632537-075814d09db1?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Top deportivo rosa lila de secado rápido y soporte medio.',
    },
    {
        'nombre': 'Active Longline Top — Blanco',
        'precio': Decimal('359.00'),
        'genero': 'M',
        'categoria': 'top',
        'imagen_url': 'https://images.unsplash.com/photo-1570814711460-37751a607241?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Top deportivo blanco de tirantes ligeros ideal para entrenamiento.',
    },
    {
        'nombre': 'Ribbed Crop Top — Negro',
        'precio': Decimal('299.00'),
        'genero': 'M',
        'categoria': 'top',
        'imagen_url': 'https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Crop top negro de corte relajado con estampado gráfico.',
    },
    {
        'nombre': 'Seamless Tank Top — Rojo',
        'precio': Decimal('329.00'),
        'genero': 'M',
        'categoria': 'top',
        'imagen_url': 'https://images.unsplash.com/photo-1518611012118-696072aa579a?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Tank top deportivo rojo ligero y cómodo para estudio o gimnasio.',
    },
    # Vestidos (4)
    {
        'nombre': 'Summer Mini Dress — Blanco',
        'precio': Decimal('649.00'),
        'genero': 'M',
        'categoria': 'vestido',
        'imagen_url': 'https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Vestido corto blanco fresco de hombros descubiertos y caída ligera.',
    },
    {
        'nombre': 'Flowy Maxi Dress — Rojo',
        'precio': Decimal('699.00'),
        'genero': 'M',
        'categoria': 'vestido',
        'imagen_url': 'https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L,XL',
        'destacado': False,
        'descripcion': 'Vestido largo rojo de tela fluida y silueta estilizada.',
    },
    {
        'nombre': 'Relaxed Floral Dress — Crema',
        'precio': Decimal('629.00'),
        'genero': 'M',
        'categoria': 'vestido',
        'imagen_url': 'https://images.unsplash.com/photo-1496747611176-843222e1e57c?w=600&h=750&fit=crop',
        'tallas': 'XS,S,M,L',
        'destacado': False,
        'descripcion': 'Vestido casual en tono crema con estampado floral.',
    },
    {
        'nombre': 'Relaxed Cotton Dress — Gris',
        'precio': Decimal('599.00'),
        'genero': 'M',
        'categoria': 'vestido',
        'imagen_url': 'https://cdn.dummyjson.com/product-images/tops/gray-dress/1.webp',
        'tallas': 'XS,S,M,L,XL',
        'destacado': False,
        'descripcion': 'Vestido casual gris de algodón suave y corte relajado.',
    },
]


class Command(BaseCommand):
    help = 'Carga productos iniciales, usuarios de demostración y reseñas de ejemplo.'

    def handle(self, *args, **options):
        productos_creados = {}
        slugs_vigentes = set()
        for item in PRODUCTOS_INICIALES:
            slug = slugify(item['nombre'])
            slugs_vigentes.add(slug)
            producto, _ = Producto.objects.update_or_create(
                slug=slug,
                defaults={
                    'nombre': item['nombre'],
                    'descripcion': item['descripcion'],
                    'precio': item['precio'],
                    'genero': item['genero'],
                    'categoria': item['categoria'],
                    'imagen_url': item['imagen_url'],
                    'tallas': item['tallas'],
                    'stock': 25,
                    'destacado': item['destacado'],
                    'activo': True,
                },
            )
            productos_creados[slug] = producto

        # Limpiar productos anteriores sin pedidos que ya no forman parte del catálogo demo
        obsoletos = Producto.objects.exclude(slug__in=slugs_vigentes)
        for prod in obsoletos:
            if DetallePedido.objects.filter(producto=prod).exists():
                prod.activo = False
                prod.destacado = False
                prod.save(update_fields=['activo', 'destacado'])
            else:
                prod.delete()

        clave_demo = 'Qwaszx'

        admin_user, _ = User.objects.update_or_create(
            username='admin',
            defaults={
                'first_name': 'Administrador',
                'last_name': 'Oversize',
                'email': 'admin@oversizegym.local',
                'is_superuser': True,
                'is_staff': True,
            },
        )
        admin_user.set_password(clave_demo)
        admin_user.save()

        empleados_demo = [
            {
                'username': 'edgar_admin',
                'first_name': 'Edgar',
                'last_name': 'Ramírez',
                'email': 'edgar@oversizegym.local',
                'es_admin': True,
                'puesto': 'gerente',
                'telefono': '8311000010',
                'salario': Decimal('18500.00'),
                'fecha_contratacion': date(2025, 6, 1),
            },
            {
                'username': 'sofia_admin',
                'first_name': 'Sofía',
                'last_name': 'Navarro',
                'email': 'sofia@oversizegym.local',
                'es_admin': True,
                'puesto': 'gerente',
                'telefono': '8311000011',
                'salario': Decimal('17000.00'),
                'fecha_contratacion': date(2025, 8, 15),
            },
            {
                'username': 'empleado1',
                'first_name': 'Carlos',
                'last_name': 'Mendoza',
                'email': 'empleado1@oversizegym.local',
                'es_admin': False,
                'puesto': 'ventas',
                'telefono': '8311000001',
                'salario': Decimal('9500.00'),
                'fecha_contratacion': date(2026, 1, 15),
            },
            {
                'username': 'diego_almacen',
                'first_name': 'Diego',
                'last_name': 'Herrera',
                'email': 'diego@oversizegym.local',
                'es_admin': False,
                'puesto': 'almacen',
                'telefono': '8311000012',
                'salario': Decimal('9000.00'),
                'fecha_contratacion': date(2026, 2, 1),
            },
            {
                'username': 'valeria_atencion',
                'first_name': 'Valeria',
                'last_name': 'Cruz',
                'email': 'valeria@oversizegym.local',
                'es_admin': False,
                'puesto': 'atencion',
                'telefono': '8311000013',
                'salario': Decimal('9200.00'),
                'fecha_contratacion': date(2026, 3, 10),
            },
        ]

        for emp in empleados_demo:
            emp_user, _ = User.objects.update_or_create(
                username=emp['username'],
                defaults={
                    'first_name': emp['first_name'],
                    'last_name': emp['last_name'],
                    'email': emp['email'],
                    'is_superuser': emp['es_admin'],
                    'is_staff': emp['es_admin'],
                },
            )
            emp_user.set_password(clave_demo)
            emp_user.save()
            Empleado.objects.update_or_create(
                usuario=emp_user,
                defaults={
                    'puesto': emp['puesto'],
                    'telefono': emp['telefono'],
                    'salario': emp['salario'],
                    'fecha_contratacion': emp['fecha_contratacion'],
                    'activo': True,
                },
            )

        clientes_demo = [
            {
                'username': 'cliente1',
                'first_name': 'Ana',
                'last_name': 'López',
                'email': 'cliente1@oversizegym.local',
                'telefono': '8311000002',
                'direccion': 'Av. Hidalgo 120',
                'ciudad': 'Ciudad Mante',
                'codigo_postal': '89800',
            },
            {
                'username': 'miguel_torres',
                'first_name': 'Miguel',
                'last_name': 'Torres',
                'email': 'miguel@oversizegym.local',
                'telefono': '8331000021',
                'direccion': 'Blvd. Adolfo López Mateos 410',
                'ciudad': 'Tampico',
                'codigo_postal': '89140',
            },
            {
                'username': 'fernanda_ruiz',
                'first_name': 'Fernanda',
                'last_name': 'Ruiz',
                'email': 'fernanda@oversizegym.local',
                'telefono': '8341000022',
                'direccion': 'Calle 17 Juárez 205',
                'ciudad': 'Ciudad Victoria',
                'codigo_postal': '87000',
            },
            {
                'username': 'jorge_salas',
                'first_name': 'Jorge',
                'last_name': 'Salas',
                'email': 'jorge@oversizegym.local',
                'telefono': '8991000023',
                'direccion': 'Av. Morelos 88',
                'ciudad': 'Reynosa',
                'codigo_postal': '88500',
            },
            {
                'username': 'camila_vega',
                'first_name': 'Camila',
                'last_name': 'Vega',
                'email': 'camila@oversizegym.local',
                'telefono': '8111000024',
                'direccion': 'Av. Universidad 502',
                'ciudad': 'Monterrey',
                'codigo_postal': '64450',
            },
        ]

        clientes_creados = {}
        for cli in clientes_demo:
            cli_user, _ = User.objects.update_or_create(
                username=cli['username'],
                defaults={
                    'first_name': cli['first_name'],
                    'last_name': cli['last_name'],
                    'email': cli['email'],
                },
            )
            cli_user.set_password(clave_demo)
            cli_user.save()
            cliente_obj, _ = Cliente.objects.update_or_create(
                usuario=cli_user,
                defaults={
                    'telefono': cli['telefono'],
                    'direccion': cli['direccion'],
                    'ciudad': cli['ciudad'],
                    'codigo_postal': cli['codigo_postal'],
                },
            )
            clientes_creados[cli['username']] = cliente_obj

        resenas_demo = [
            ('black-pump-oversize', 'cliente1', 5, 'Tela gruesa, muy cómoda para entrenar y el corte oversize queda perfecto.'),
            ('relaxed-fit-tee-negro', 'cliente1', 4, 'Buena calidad y talla exacta según la guía.'),
            ('heavyweight-hoodie-arena', 'miguel_torres', 5, 'Excelente peso de la tela, abriga bien sin sentirse incómoda.'),
            ('seamless-leggings-negro', 'fernanda_ruiz', 5, 'Ajuste firme y no se transparenta al entrenar pierna.'),
            ('heavy-fleece-jogger-gris-azul', 'jorge_salas', 4, 'Muy cómodo para entrenar y salir, el corte se ve limpio.'),
        ]
        for slug_prod, user_cli, calif, texto in resenas_demo:
            prod = productos_creados.get(slug_prod)
            cli_obj = clientes_creados.get(user_cli)
            if prod and cli_obj:
                Resena.objects.get_or_create(
                    producto=prod,
                    cliente=cli_obj,
                    defaults={
                        'calificacion': calif,
                        'comentario': texto,
                        'aprobada': True,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Datos cargados correctamente ({len(productos_creados)} productos, '
                f'{len(empleados_demo)} empleados, {len(clientes_demo)} clientes).'
            )
        )
