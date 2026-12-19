from django.urls import path
from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("c/<int:comercio_id>/", views.menu_comercio, name="menu_comercio"),
    path("pedido/<str:codigo>/", views.estado_pedido, name="estado_pedido"),
    path("api/pedido/<str:codigo>/estado/", views.api_estado_pedido, name="api_estado_pedido"),
]