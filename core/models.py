import uuid
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User

#--------------------------------
#CLASE COMERCIO
#--------------------------------
class Comercio(models.Model):
    nombre = models.CharField(max_length=120)
    usuario = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="comercio"
    )
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre

#--------------------------------
#CLASE DE PEDIDOS
#--------------------------------
class Pedido(models.Model):
    class Estado(models.TextChoices):
        RECIBIDO = "recibido", "Recibido"
        EN_PREPARACION = "en_preparacion", "En preparación"
        LISTO = "listo", "Listo"
        ENTREGADO = "entregado", "Entregado"

    comercio = models.ForeignKey(
        Comercio, on_delete=models.CASCADE, related_name="pedidos"
    )
    cliente_nombre = models.CharField(max_length=120)
    cliente_telefono = models.CharField(max_length=20)
    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.RECIBIDO
    )
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pedido {self.id} - {self.cliente_nombre} - {self.estado}"

#--------------------------------
#CLASE DE PRODUCTOS
#--------------------------------

class Producto(models.Model):
    comercio = models.ForeignKey(
        Comercio, on_delete=models.CASCADE, related_name="productos"
    )
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    imagen = models.ImageField(upload_to="productos/", blank=True, null=True)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre



#--------------------------------
#CLASE DE ITEM DEL PEDIDO
#--------------------------------

class ItemPedido(models.Model):
    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name="items"
    )
    producto = models.ForeignKey(
        Producto, on_delete=models.CASCADE, related_name="items_pedido"
    )
    cantidad = models.PositiveIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def save(self, *args, **kwargs):
        self.subtotal = self.producto.precio * self.cantidad
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre} - Subtotal: {self.subtotal}"

