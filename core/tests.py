import hashlib
import hmac
import json
from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from .models import Comercio, ItemPedido, Pago, Pedido, Producto


class PagoWebhookTest(TestCase):
    def setUp(self):
        # Esto se ejecuta antes de cada prueba para crear datos de ejemplo
        self.user = User.objects.create_user(username="comercio1", password="123")
        self.comercio = Comercio.objects.create(nombre="Burger Test", usuario=self.user)
        self.producto = Producto.objects.create(
            comercio=self.comercio,
            nombre="Hamburguesa",
            precio_usd=Decimal("10.00"),
        )
        self.pedido = Pedido.objects.create(
            comercio=self.comercio,
            cliente_nombre="Juan",
            cliente_telefono="04141234567",
        )
        ItemPedido.objects.create(
            pedido=self.pedido,
            producto=self.producto,
            cantidad=2,
            precio_unitario_usd=Decimal("10.00"),
        )
        self.pedido.recalcular_total()  # Total = 20.00

    def crear_firma(self, cuerpo_bytes):
        # Función auxiliar para generar una firma válida en las pruebas
        secreto = settings.PAYMENT_WEBHOOK_SECRET.encode("utf-8")
        return hmac.new(secreto, cuerpo_bytes, hashlib.sha256).hexdigest()

    def test_pago_con_firma_valida(self):
        datos = json.dumps({
            "pedido": self.pedido.codigo,
            "referencia": "REF-100",
            "monto": "20.00",
        }).encode("utf-8")

        respuesta = self.client.post(
            "/api/pagos/notificacion",
            data=datos,
            content_type="application/json",
            HTTP_X_FIRMA=self.crear_firma(datos),
        )

        self.assertEqual(respuesta.status_code, 200)
        self.pedido.refresh_from_db()
        self.assertTrue(self.pedido.pagado)

    def test_pago_con_firma_invalida(self):
        datos = json.dumps({
            "pedido": self.pedido.codigo,
            "referencia": "REF-200",
            "monto": "20.00",
        }).encode("utf-8")

        respuesta = self.client.post(
            "/api/pagos/notificacion",
            data=datos,
            content_type="application/json",
            HTTP_X_FIRMA="firma-inventada-123",
        )

        self.assertEqual(respuesta.status_code, 401)
        self.pedido.refresh_from_db()
        self.assertFalse(self.pedido.pagado)

    def test_pago_repetido_no_duplica(self):
        datos = json.dumps({
            "pedido": self.pedido.codigo,
            "referencia": "REF-300",
            "monto": "20.00",
        }).encode("utf-8")
        firma = self.crear_firma(datos)

        # Enviamos la misma notificación dos veces
        res1 = self.client.post(
            "/api/pagos/notificacion",
            data=datos,
            content_type="application/json",
            HTTP_X_FIRMA=firma,
        )
        res2 = self.client.post(
            "/api/pagos/notificacion",
            data=datos,
            content_type="application/json",
            HTTP_X_FIRMA=firma,
        )

        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(Pago.objects.filter(referencia="REF-300").count(), 1)