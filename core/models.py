import uuid
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User


class Comercio(models.Model):
    nombre = models.CharField(max_length=120)
    usuario = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="comercio"
    )
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    comercio = models.ForeignKey(
        Comercio, on_delete=models.CASCADE, related_name="productos"
    )
    nombre = models.CharField(max_length=150)
    precio_usd = models.DecimalField(max_digits=10, decimal_places=2)
    foto = models.ImageField(upload_to="productos/", blank=True, null=True)
    disponible = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} (${self.precio_usd})"


class Pedido(models.Model):
    class Estado(models.TextChoices):
        RECIBIDO = "recibido", "Recibido"
        EN_PREPARACION = "en_preparacion", "En preparación"
        LISTO = "listo", "Listo"
        ENTREGADO = "entregado", "Entregado"

    comercio = models.ForeignKey(
        Comercio, on_delete=models.CASCADE, related_name="pedidos"
    )
    codigo = models.CharField(max_length=12, unique=True, editable=False)
    cliente_nombre = models.CharField(max_length=120)
    cliente_telefono = models.CharField(max_length=30)
    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.RECIBIDO
    )
    pagado = models.BooleanField(default=False)
    total_usd = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]

    def save(self, *args, **kwargs):
        if not self.codigo:
            self.codigo = f"PED-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

    def recalcular_total(self):
        total = sum(
            (item.subtotal_usd for item in self.items.all()), Decimal("0.00")
        )
        self.total_usd = total
        self.save(update_fields=["total_usd"])

    def __str__(self):
        return f"{self.codigo} - {self.comercio.nombre}"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name="items"
    )
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario_usd = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def subtotal_usd(self):
        return self.precio_unitario_usd * self.cantidad

    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre}"


class Pago(models.Model):
    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name="pagos"
    )
    referencia = models.CharField(max_length=100, unique=True)
    monto_usd = models.DecimalField(max_digits=10, decimal_places=2)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pago {self.referencia} - {self.pedido.codigo}"
    