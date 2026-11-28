import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from tienda.models import Cliente, DetallePedido, Empleado, Pedido, Producto, Resena
from tienda.notificaciones import enviar_notificacion_pedido


class TiendaFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.producto = Producto.objects.create(
            nombre='Camisa Test Oversize',
            precio=Decimal('450.00'),
            genero='U',
            categoria='camiseta',
            imagen_url='https://example.com/camisa.jpg',
            tallas='S,M,L,XL',
            stock=10,
            destacado=True,
            activo=True,
        )

        cls.superuser = User.objects.create_superuser(
            username='supertest',
            email='super@test.com',
            password='Password123!',
        )

        cls.emp_user = User.objects.create_user(
            username='emptest',
            email='emp@test.com',
            password='Password123!',
        )
        cls.empleado = Empleado.objects.create(
            usuario=cls.emp_user,
            puesto='ventas',
            telefono='8310000001',
            salario=Decimal('8000.00'),
            fecha_contratacion=date(2026, 1, 10),
            activo=True,
        )

        cls.cli_user = User.objects.create_user(
            username='clitest',
            email='cli@test.com',
            password='Password123!',
            first_name='Luis',
            last_name='Pérez',
        )
        cls.cliente = Cliente.objects.create(
            usuario=cls.cli_user,
            telefono='8310000002',
            direccion='Calle 1 #100',
            ciudad='Mante',
            codigo_postal='89800',
        )

    def test_paginas_publicas_devuelven_200(self):
        urls = [
            reverse('inicio'),
            reverse('catalogo'),
            reverse('catalogo_hombre'),
            reverse('catalogo_mujer'),
            reverse('producto_detalle', args=[self.producto.slug]),
            reverse('resenas'),
            reverse('nosotros'),
            reverse('contacto'),
            reverse('login'),
            reverse('registro'),
            reverse('carrito'),
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f'Falló URL {url}')

    def test_hay_exactamente_nueve_documentos_html(self):
        carpeta = Path(__file__).resolve().parent / 'templates' / 'tienda'
        documentos = sorted(p.name for p in carpeta.glob('*.html'))
        self.assertEqual(len(documentos), 9, documentos)

    def test_pagina_pedidos_permisos(self):
        resp_anon = self.client.get(reverse('pedidos'))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn(reverse('login'), resp_anon.url)

        pedido = Pedido.objects.create(cliente=self.cliente, direccion_envio='Calle 1')
        otro_user = User.objects.create_user(username='otro', password='Password123!')
        otro_cliente = Cliente.objects.create(usuario=otro_user, telefono='8310000099')
        pedido_ajeno = Pedido.objects.create(cliente=otro_cliente, direccion_envio='Calle 2')

        self.client.force_login(self.cli_user)
        self.assertEqual(self.client.get(reverse('pedidos')).status_code, 200)
        self.assertEqual(self.client.get(reverse('pedido_detalle', args=[pedido.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('pedido_detalle', args=[pedido_ajeno.pk])).status_code, 404)

        self.client.force_login(self.emp_user)
        resp_emp = self.client.get(reverse('pedidos'))
        self.assertRedirects(resp_emp, reverse('panel_dashboard'))

    def test_cuenta_redirige_a_pedidos(self):
        resp = self.client.get('/cuenta/')
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse('pedidos'))

    def test_cliente_publica_resena_desde_pagina_resenas(self):
        self.client.force_login(self.cli_user)
        resp = self.client.post(
            reverse('resenas'),
            {'producto': self.producto.pk, 'calificacion': 4, 'comentario': 'Muy buena tela.'},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Resena.objects.filter(producto=self.producto, cliente=self.cliente, calificacion=4).exists())

    def test_registro_crea_user_y_cliente_e_inicia_sesion(self):
        resp = self.client.post(
            reverse('registro'),
            {
                'username': 'nuevo_cliente',
                'first_name': 'María',
                'last_name': 'Gómez',
                'email': 'maria@test.com',
                'telefono': '8315551234',
                'direccion': 'Av. Juárez 45',
                'ciudad': 'Mante',
                'codigo_postal': '89800',
                'password1': 'ClaveSegura99!',
                'password2': 'ClaveSegura99!',
            },
        )
        self.assertEqual(resp.status_code, 302)
        usuario = User.objects.get(username='nuevo_cliente')
        self.assertTrue(Cliente.objects.filter(usuario=usuario).exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_checkout_valido_calcula_total_bd_descuenta_stock_y_notifica(self):
        self.client.force_login(self.cli_user)
        carrito_manipulado = json.dumps([
            {'id': self.producto.id, 'talla': 'M', 'cantidad': 2, 'precio': 1.00},
        ])
        with mock.patch('tienda.views.enviar_notificacion_pedido', return_value=False) as mock_notif:
            with self.captureOnCommitCallbacks(execute=True):
                resp = self.client.post(
                    reverse('carrito'),
                    {
                        'direccion_envio': 'Calle Nueva 202',
                        'telefono_whatsapp': '8331234567',
                        'notas': 'Entregar por la tarde',
                        'carrito_json': carrito_manipulado,
                    },
                )
        self.assertEqual(resp.status_code, 302)
        pedido = Pedido.objects.get(cliente=self.cliente)
        self.assertEqual(resp.url, reverse('pedido_detalle', args=[pedido.pk]) + '?nuevo=1')
        self.assertEqual(pedido.telefono_whatsapp, '528331234567')
        self.assertEqual(pedido.total, Decimal('900.00'))
        self.assertEqual(pedido.detalles.count(), 1)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 8)
        mock_notif.assert_called_once_with(pedido)
        resp_detalle = self.client.get(resp.url)
        self.assertContains(resp_detalle, 'https://wa.me/528331234567?text=')

    def test_checkout_sin_stock_suficiente_no_crea_pedido(self):
        self.client.force_login(self.cli_user)
        carrito_excedido = json.dumps([
            {'id': self.producto.id, 'talla': 'L', 'cantidad': 20},
        ])
        resp = self.client.post(
            reverse('carrito'),
            {
                'direccion_envio': 'Calle Nueva 202',
                'notas': '',
                'carrito_json': carrito_excedido,
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Pedido.objects.filter(cliente=self.cliente).count(), 0)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 10)

    def test_cancelar_pedido_pendiente_devuelve_stock(self):
        pedido = Pedido.objects.create(
            cliente=self.cliente,
            direccion_envio='Calle 1 #100',
            estado='pendiente',
        )
        DetallePedido.objects.create(
            pedido=pedido,
            producto=self.producto,
            talla='M',
            cantidad=3,
            precio_unitario=self.producto.precio,
        )
        self.producto.stock -= 3
        self.producto.save(update_fields=['stock'])

        self.client.force_login(self.cli_user)
        resp = self.client.post(reverse('cancelar_pedido', args=[pedido.pk]))
        self.assertEqual(resp.status_code, 302)
        pedido.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(pedido.estado, 'cancelado')
        self.assertEqual(self.producto.stock, 10)

    def test_permisos_panel_empleado_y_anonimo(self):
        resp_anon = self.client.get(reverse('panel_lista', args=['pedidos']))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn(reverse('login'), resp_anon.url)

        self.client.force_login(self.emp_user)
        resp_emp_forbidden = self.client.get(reverse('panel_lista', args=['empleados']))
        self.assertEqual(resp_emp_forbidden.status_code, 403)

        resp_emp_pedidos = self.client.get(reverse('panel_lista', args=['pedidos']))
        self.assertEqual(resp_emp_pedidos.status_code, 200)

    def test_superusuario_crea_y_elimina_producto_en_panel(self):
        self.client.force_login(self.superuser)
        resp_crear = self.client.post(
            reverse('panel_crear', args=['productos']),
            {
                'nombre': 'Hoodie Superuser',
                'descripcion': 'Prueba CRUD',
                'precio': '699.00',
                'genero': 'H',
                'categoria': 'hoodie',
                'imagen_url': 'https://example.com/hoodie.jpg',
                'tallas': 'M,L',
                'stock': 15,
                'destacado': False,
                'activo': True,
            },
        )
        self.assertEqual(resp_crear.status_code, 302)
        nuevo = Producto.objects.get(nombre='Hoodie Superuser')

        resp_eliminar = self.client.post(reverse('panel_eliminar', args=['productos', nuevo.pk]))
        self.assertEqual(resp_eliminar.status_code, 302)
        self.assertFalse(Producto.objects.filter(pk=nuevo.pk).exists())

    @override_settings(TWILIO_ACCOUNT_SID='', TWILIO_AUTH_TOKEN='', TWILIO_FROM='')
    def test_notificacion_sin_credenciales_retorna_false_sin_excepcion(self):
        pedido = Pedido.objects.create(
            cliente=self.cliente,
            direccion_envio='Calle 1 #100',
            total=Decimal('450.00'),
        )
        DetallePedido.objects.create(
            pedido=pedido,
            producto=self.producto,
            talla='M',
            cantidad=1,
            precio_unitario=self.producto.precio,
        )
        resultado = enviar_notificacion_pedido(pedido)
        self.assertFalse(resultado)
