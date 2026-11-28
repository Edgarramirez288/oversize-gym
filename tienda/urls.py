from django.urls import path
from django.views.generic import RedirectView

from . import views, views_panel

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('catalogo/', views.catalogo, name='catalogo'),
    path('catalogo/hombre/', views.catalogo, {'genero': 'H'}, name='catalogo_hombre'),
    path('catalogo/mujer/', views.catalogo, {'genero': 'M'}, name='catalogo_mujer'),
    path('producto/<slug:slug>/', views.producto_detalle, name='producto_detalle'),
    path('contacto/', views.contacto, name='contacto'),
    path('nosotros/', views.nosotros, name='nosotros'),
    path('resenas/', views.resenas, name='resenas'),
    path('registro/', views.registro, name='registro'),
    path('login/', views.TiendaLoginView.as_view(), name='login'),
    path('logout/', views.TiendaLogoutView.as_view(), name='logout'),
    path('carrito/', views.carrito, name='carrito'),
    path('pedidos/', views.pedidos, name='pedidos'),
    path('pedidos/<int:pk>/', views.pedidos, name='pedido_detalle'),
    path('pedidos/<int:pk>/cancelar/', views.cancelar_pedido, name='cancelar_pedido'),
    path('cuenta/', RedirectView.as_view(pattern_name='pedidos'), name='cuenta'),
    # Panel administrativo
    path('panel/', views_panel.dashboard, name='panel_dashboard'),
    path('panel/pedidos/<int:pk>/', views_panel.pedido_detalle, name='panel_pedido_detalle'),
    path('panel/pedidos/<int:pk>/notificar/', views_panel.reenviar_notificacion, name='panel_reenviar_notificacion'),
    path('panel/<slug:slug>/', views_panel.lista, name='panel_lista'),
    path('panel/<slug:slug>/nuevo/', views_panel.crear, name='panel_crear'),
    path('panel/<slug:slug>/<int:pk>/editar/', views_panel.editar, name='panel_editar'),
    path('panel/<slug:slug>/<int:pk>/eliminar/', views_panel.eliminar, name='panel_eliminar'),
]
