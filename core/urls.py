from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("c/<int:comercio_id>/", views.menu_comercio, name="menu_comercio"),
    path("pedido/<str:codigo>/", views.estado_pedido, name="estado_pedido"),
    path("api/pedido/<str:codigo>/estado/", views.api_estado_pedido, name="api_estado_pedido"),
    path("api/pagos/notificacion", views.notificacion_pago, name="notificacion_pago"),


    path("panel/login/",auth_views.LoginView.as_view(template_name="core/panel_login.html"),name="panel_login",),
    path("panel/logout/", auth_views.LogoutView.as_view(), name="panel_logout"),
    path("panel/", views.panel_comercio, name="panel_comercio"),
    path("panel/pedido/<int:pedido_id>/estado/",views.cambiar_estado_pedido,name="cambiar_estado_pedido",),
]